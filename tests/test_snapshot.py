"""What the snapshot promises: everything real, nothing more, and never quietly.

Every test builds a throwaway project under `tmp_path` and points `take` at it.
Nothing here touches the network or an LLM, and the last test asserts that the
module could not reach one even if it wanted to.

Three groups matter more than the rest. The "no contents" pair pins the whole
reason this module exists: a body written into a file must not come back out of
`render` or the JSON. The cap tests each assert the *note*, not just the missing
entry, because a snapshot that stops short without saying so makes Samt
under-report progress with no way for anyone to see why. And
`test_every_outlined_symbol_can_be_copied_as_contains_evidence` is the join to
the verifier: an outline the proposer cannot quote verbatim is an outline that
produces evidence which fails against a file that is perfectly fine.
"""

import os
import sys
from pathlib import Path

import pytest

from samt.models import FileEntry, Limits, Snapshot
from samt.snapshot import LINK, SKIP_DIRS, SnapshotError, changed, fingerprint, lf_size, render, symbols_by_path, take

# A module with one of everything the outline has an opinion about: a plain
# function, an async one, a class with a method, a function nested inside that
# method, and a module-level constant.
SOURCE = '''\
import os


def top():
    pass


async def fetched():
    pass


class Thing:
    """A thing."""

    def method(self):
        def inner():
            return "INNER_BODY_MARKER"

        return inner


CONSTANT = "CONSTANT_BODY_MARKER"
'''


def write(root: Path, path: str, text: str = "") -> Path:
    """Create a file, and any directories above it, under `root`."""
    location = root / path
    location.parent.mkdir(parents=True, exist_ok=True)
    location.write_text(text, encoding="utf-8")
    return location


def paths(snapshot: Snapshot) -> list[str]:
    """Every file path in the snapshot, in the order it was found."""
    return [entry.path for entry in snapshot.files]


def file_entry(snapshot: Snapshot, path: str) -> FileEntry:
    """The one entry with this path."""
    return next(entry for entry in snapshot.files if entry.path == path)


def outline(snapshot: Snapshot, path: str) -> list[str]:
    """One file's symbols as `kind:name`, in order."""
    return [f"{s.kind}:{s.name}" for s in file_entry(snapshot, path).symbols]


@pytest.fixture
def project(tmp_path: Path) -> Path:
    """A small project: a package, a readme, an empty dir, and junk to prune."""
    write(tmp_path, "src/samt/loader.py", "def load():\n    return 1\n")
    models = "class Claim:\n    def check(self):\n        pass\n"
    write(tmp_path, "src/samt/models.py", models)
    write(tmp_path, "README.md", "# hi\n")
    write(tmp_path, ".gitignore", ".venv\n")
    write(tmp_path, ".venv/lib/junk.py", "def never_seen():\n    pass\n")
    write(tmp_path, "node_modules/left-pad/index.js", "module.exports = 1\n")
    (tmp_path / "tests" / "golden").mkdir(parents=True)
    return tmp_path


# --- what gets listed ---------------------------------------------------------


def test_files_are_listed_relative_to_the_root_with_forward_slashes(project: Path):
    # Forward slashes on Windows too, so snapshot paths and the paths the
    # verifier compares against are the same strings.
    found = paths(take(project))
    assert "src/samt/loader.py" in found
    assert not any("\\" in path for path in found)


def test_a_dotfile_is_listed(project: Path):
    # Only the name travels, never the contents — so listing `.env` leaks
    # nothing, and hiding it would make a true `file_exists` claim unprovable.
    assert ".gitignore" in paths(take(project))


def test_a_directory_holding_no_files_is_still_listed(project: Path):
    # The verifier accepts a directory as a `file_exists` target, so the model
    # has to be able to see an empty one.
    assert "tests/golden" in take(project).directories


def test_a_directory_holding_no_files_appears_in_the_render(project: Path):
    assert "tests/golden/" in render(take(project))


def test_a_directory_holding_files_is_not_repeated_as_empty(project: Path):
    text = render(take(project))
    assert "src/samt/" not in text.split("# directories with no files")[-1]


def test_take_accepts_a_string_path(project: Path):
    assert paths(take(str(project))) == paths(take(project))


def test_the_snapshot_is_named_after_the_project_directory(project: Path):
    assert take(project).root == project.name


# --- what gets pruned ---------------------------------------------------------


@pytest.mark.parametrize("name", sorted(SKIP_DIRS))
def test_a_denylisted_directory_is_never_walked(tmp_path: Path, name: str):
    write(tmp_path, f"{name}/buried.py", "def buried():\n    pass\n")
    write(tmp_path, "kept.py", "def kept():\n    pass\n")
    snapshot = take(tmp_path)
    assert paths(snapshot) == ["kept.py"]
    assert name not in snapshot.directories


def test_an_egg_info_directory_is_pruned(tmp_path: Path):
    # The name carries the project's own, so it cannot be a plain set member.
    write(tmp_path, "samt.egg-info/PKG-INFO", "Name: samt\n")
    write(tmp_path, "kept.py", "")
    assert paths(take(tmp_path)) == ["kept.py"]


def test_a_file_named_like_a_pruned_directory_is_still_listed(tmp_path: Path):
    # The denylist is a rule about directories. A `build` file is content.
    write(tmp_path, "build", "make all\n")
    assert paths(take(tmp_path)) == ["build"]


def test_pruning_is_not_reported_as_an_omission(project: Path):
    # Pruning is policy, not truncation: a `.venv` is never the user's work, so
    # skipping it is not Samt admitting it ran out of room.
    snapshot = take(project)
    assert snapshot.notes == []
    assert snapshot.truncated is False


# --- no file contents, ever ---------------------------------------------------


def test_a_file_body_never_reaches_the_render(tmp_path: Path):
    write(tmp_path, "app.py", SOURCE)
    text = render(take(tmp_path))
    assert "def top" in text
    assert "INNER_BODY_MARKER" not in text
    assert "CONSTANT_BODY_MARKER" not in text


def test_a_file_body_never_reaches_the_json(tmp_path: Path):
    write(tmp_path, "app.py", SOURCE)
    assert "INNER_BODY_MARKER" not in take(tmp_path).model_dump_json()
    assert "CONSTANT_BODY_MARKER" not in take(tmp_path).model_dump_json()


# --- the symbol outline -------------------------------------------------------


def test_module_level_functions_and_classes_are_outlined(tmp_path: Path):
    write(tmp_path, "app.py", SOURCE)
    assert outline(take(tmp_path), "app.py") == [
        "function:top",
        "function:fetched",
        "class:Thing",
        "method:method",
    ]


def test_a_nested_function_is_not_outlined(tmp_path: Path):
    # `tree.body`, not `ast.walk`: an inner helper is noise the model pays for.
    write(tmp_path, "app.py", SOURCE)
    assert "function:inner" not in outline(take(tmp_path), "app.py")


def test_a_module_level_constant_is_not_outlined(tmp_path: Path):
    write(tmp_path, "app.py", SOURCE)
    assert not any("CONSTANT" in symbol for symbol in outline(take(tmp_path), "app.py"))


def test_a_method_records_the_class_it_belongs_to(tmp_path: Path):
    write(tmp_path, "app.py", "class Thing:\n    def method(self):\n        pass\n")
    symbol = file_entry(take(tmp_path), "app.py").symbols[1]
    assert symbol.kind == "method"
    assert symbol.parent == "Thing"


def test_a_method_is_rendered_indented_under_its_class(tmp_path: Path):
    write(tmp_path, "app.py", "class Thing:\n    def method(self):\n        pass\n")
    assert "  class Thing\n    def method\n" in render(take(tmp_path))


def test_every_outlined_symbol_can_be_copied_as_contains_evidence(tmp_path: Path):
    # The proposer copies these lines into `contains` evidence and the verifier
    # re-reads the file looking for them. `async def fetched` has to render as
    # `def fetched` for exactly this reason: it is still a literal substring.
    write(tmp_path, "app.py", SOURCE)
    for line in render(take(tmp_path)).splitlines():
        stripped = line.strip()
        if stripped.startswith(("def ", "class ")):
            assert stripped in SOURCE


def test_a_non_python_file_is_listed_without_an_outline(project: Path):
    entry = file_entry(take(project), "README.md")
    assert entry.symbols == []
    assert entry.note is None


def test_a_python_file_with_a_syntax_error_is_listed_with_a_note(tmp_path: Path):
    write(tmp_path, "broken.py", "def (:\n")
    snapshot = take(tmp_path)
    assert paths(snapshot) == ["broken.py"]
    assert file_entry(snapshot, "broken.py").note == "not outlined: not valid Python"


def test_a_python_file_that_is_not_text_is_listed_with_a_note(tmp_path: Path):
    (tmp_path / "blob.py").write_bytes(b"\xff\xfe\x00\x01binary")
    snapshot = take(tmp_path)
    assert paths(snapshot) == ["blob.py"]
    assert "could not be read as text" in file_entry(snapshot, "blob.py").note


def test_a_byte_order_mark_does_not_hide_the_first_symbol(tmp_path: Path):
    (tmp_path / "app.py").write_bytes(b"\xef\xbb\xbfdef first():\n    pass\n")
    assert outline(take(tmp_path), "app.py") == ["function:first"]


# --- the caps, each of which says so ------------------------------------------


def test_the_file_cap_stops_the_listing_and_says_so(tmp_path: Path):
    for index in range(5):
        write(tmp_path, f"f{index}.py", "")
    snapshot = take(tmp_path, Limits(max_files=2))
    assert paths(snapshot) == ["f0.py", "f1.py"]
    assert snapshot.truncated is True
    assert "listing stopped at 2 files; the project holds more" in snapshot.notes


def test_the_per_directory_cap_shows_a_prefix_and_says_so(tmp_path: Path):
    for index in range(5):
        write(tmp_path, f"wide/f{index}.py", "")
    snapshot = take(tmp_path, Limits(max_entries_per_dir=2))
    assert paths(snapshot) == ["wide/f0.py", "wide/f1.py"]
    assert "wide: 2 of 5 entries shown" in snapshot.notes


def test_the_per_directory_cap_stops_one_folder_starving_its_siblings(tmp_path: Path):
    # Breadth-first alone does not save `src/`: same-level directories are
    # drained in name order, so `assets/` would spend the budget first.
    for index in range(10):
        write(tmp_path, f"assets/img{index}.png", "")
    write(tmp_path, "src/app.py", "def app():\n    pass\n")
    snapshot = take(tmp_path, Limits(max_entries_per_dir=2, max_files=6))
    assert "src/app.py" in paths(snapshot)


def test_the_depth_cap_stops_descending_and_says_so(tmp_path: Path):
    write(tmp_path, "top.py", "")
    write(tmp_path, "a/deep.py", "")
    snapshot = take(tmp_path, Limits(max_depth=1))
    assert paths(snapshot) == ["top.py"]
    assert "a" in snapshot.directories
    assert "a: not descended into, depth limit reached" in snapshot.notes


def test_the_symbol_cap_truncates_the_outline_and_says_so(tmp_path: Path):
    source = "".join(f"def f{index}():\n    pass\n\n\n" for index in range(5))
    write(tmp_path, "many.py", source)
    snapshot = take(tmp_path, Limits(max_symbols_per_file=2))
    assert outline(snapshot, "many.py") == ["function:f0", "function:f1"]
    entry = file_entry(snapshot, "many.py")
    assert entry.note == "outline truncated: 2 of 5 symbols shown"
    # A per-file omission still marks the whole snapshot as partial.
    assert snapshot.truncated is True


def test_a_file_over_the_outline_size_limit_is_listed_not_parsed(tmp_path: Path):
    write(tmp_path, "huge.py", "def huge():\n    pass\n")
    snapshot = take(tmp_path, Limits(max_outline_bytes=5))
    assert paths(snapshot) == ["huge.py"]
    assert outline(snapshot, "huge.py") == []
    assert "over the outline size limit" in file_entry(snapshot, "huge.py").note


# --- the outline size limit: 1 MB, counted with line endings as LF -----------------
#
# Found 2026-12-21: this repository's cli.py was 511,795 bytes as committed
# (LF) and 522,858 in a Windows checkout (CRLF), so the old 512,000 outlined
# it on Linux and not on Windows, and the derived block read differently on
# each. Bytes written with `write_bytes`: `write_text` on Windows would turn
# every LF into CRLF.


def _lines(ending: bytes, count: int = 40) -> bytes:
    return b"".join(b"def f%d():" % n + ending + b"    pass" + ending for n in range(count))


def test_the_outline_limit_is_one_megabyte():
    assert Limits().max_outline_bytes == 1_048_576


def test_a_file_between_the_old_limit_and_one_megabyte_is_outlined(tmp_path: Path):
    body = b"def big():\n    pass\n" + b"# padding\n" * 60_000  # about 620,000 bytes
    assert 512_000 < len(body) < 1_048_576
    (tmp_path / "big.py").write_bytes(body)
    snapshot = take(tmp_path)
    assert outline(snapshot, "big.py") == ["function:big"]
    assert file_entry(snapshot, "big.py").note is None


def test_lf_size_counts_each_crlf_as_one_byte_and_nothing_else():
    assert lf_size(b"") == 0
    assert lf_size(b"a\nb\n") == 4
    assert lf_size(b"a\r\nb\r\n") == 4
    assert lf_size(b"a\rb\r") == 4  # a lone CR is a line ending of its own, one byte already
    assert lf_size(b"a\r\r\nb") == 4
    assert lf_size(_lines(b"\r\n")) == len(_lines(b"\n"))


def test_a_crlf_and_an_lf_copy_of_the_same_file_get_the_same_outline_at_every_limit(tmp_path: Path):
    lf, crlf = _lines(b"\n"), _lines(b"\r\n")
    assert len(crlf) > len(lf)
    for at, data in (("lf", lf), ("crlf", crlf)):
        (tmp_path / at).mkdir()
        (tmp_path / at / "same.py").write_bytes(data)
    # Below both sizes, between the LF and the CRLF size (where the old rule
    # outlined the LF copy alone), at the LF size exactly, and above both.
    for limit in (len(lf) - 1, len(lf), (len(lf) + len(crlf)) // 2, len(crlf) + 1):
        taken = {at: take(tmp_path / at, Limits(max_outline_bytes=limit)) for at in ("lf", "crlf")}
        assert outline(taken["lf"], "same.py") == outline(taken["crlf"], "same.py"), limit
        assert file_entry(taken["lf"], "same.py").note == file_entry(taken["crlf"], "same.py").note, limit
    between = Limits(max_outline_bytes=(len(lf) + len(crlf)) // 2)
    assert outline(take(tmp_path / "crlf", between), "same.py")[:2] == ["function:f0", "function:f1"]
    over = file_entry(take(tmp_path / "crlf", Limits(max_outline_bytes=len(lf) - 1)), "same.py").note
    assert over == f"not outlined: {len(lf)} bytes, over the outline size limit"


def test_a_crlf_and_an_lf_tree_derive_the_same_block(tmp_path: Path):
    from samt.sync import derive

    for at, ending in (("lf", b"\n"), ("crlf", b"\r\n")):
        root = tmp_path / at
        (root / "src").mkdir(parents=True)
        (root / "tests").mkdir()
        (root / "src" / "app.py").write_bytes(_lines(ending))
        (root / "tests" / "test_app.py").write_bytes(b"def test_one():" + ending + b"    pass" + ending)
    lf_size_of_app = len(_lines(b"\n"))
    limits = Limits(max_outline_bytes=lf_size_of_app)  # the CRLF copy is over it on disk
    assert derive(take(tmp_path / "lf", limits)) == derive(take(tmp_path / "crlf", limits))
    assert "not outlined" not in derive(take(tmp_path / "crlf", limits))


def test_a_file_past_twice_the_limit_is_not_read(tmp_path: Path, monkeypatch):
    (tmp_path / "huge.py").write_bytes(b"x = 1\r\n" * 100)
    read: list[Path] = []
    real = Path.read_bytes

    def reading(self: Path) -> bytes:
        read.append(self)
        return real(self)

    monkeypatch.setattr(Path, "read_bytes", reading)
    snapshot = take(tmp_path, Limits(max_outline_bytes=10))
    assert read == []
    assert file_entry(snapshot, "huge.py").note == "not outlined: 700 bytes, over the outline size limit"


def test_the_outline_budget_stops_parsing_and_says_so(tmp_path: Path):
    for index in range(3):
        write(tmp_path, f"f{index}.py", f"def f{index}():\n    pass\n")
    snapshot = take(tmp_path, Limits(max_outlined_files=1))
    assert outline(snapshot, "f0.py") == ["function:f0"]
    assert outline(snapshot, "f2.py") == []
    assert file_entry(snapshot, "f2.py").note == "not outlined: budget spent"
    assert paths(snapshot) == ["f0.py", "f1.py", "f2.py"]
    assert "symbol outline budget of 1 files spent" in "\n".join(snapshot.notes)


def test_the_outline_budget_is_announced_once(tmp_path: Path):
    for index in range(4):
        write(tmp_path, f"f{index}.py", "")
    snapshot = take(tmp_path, Limits(max_outlined_files=1))
    budget_notes = [note for note in snapshot.notes if "budget" in note]
    assert len(budget_notes) == 1


# --- breadth-first is what makes a cap survivable -----------------------------


def test_the_file_cap_keeps_the_top_level_and_drops_the_depths(tmp_path: Path):
    # Depth-first would spend the entire budget inside `deep/` and never reach
    # the top-level file that says what kind of project this is.
    write(tmp_path, "deep/a/b/c/buried.py", "")
    write(tmp_path, "zzz_top.py", "")
    assert paths(take(tmp_path, Limits(max_files=1))) == ["zzz_top.py"]


# --- staying small ------------------------------------------------------------


def test_a_wide_project_renders_a_fraction_of_its_own_size(tmp_path: Path):
    body = "".join(
        f"def f{index}():\n" + "    value = 'x' * 80\n" * 20 + "    return value\n\n\n"
        for index in range(5)
    )
    for index in range(300):
        write(tmp_path, f"pkg/mod{index}.py", body)
    text = render(take(tmp_path))
    assert len(text) * 20 < len(body) * 300
    assert "value = " not in text


def test_two_runs_render_the_same_bytes(project: Path):
    # Deterministic ordering: the tests depend on it, and prompt caching will.
    assert render(take(project)) == render(take(project))


# --- reading the render back --------------------------------------------------
#
# `symbols_by_path` is the proposer's gate on `contains` evidence: the only
# strings the model was shown as file content. It has to agree with `render`
# exactly, or a claim that quotes the outline verbatim would be pruned.


def test_symbols_by_path_round_trips_the_outline(tmp_path: Path):
    write(tmp_path, "app.py", SOURCE)
    write(tmp_path, "pkg/other.py", "class Thing:\n    def method(self):\n        pass\n")
    write(tmp_path, "README.md", "# app\n")
    snapshot = take(tmp_path)
    outline = symbols_by_path(render(snapshot))
    assert set(outline) == {entry.path for entry in snapshot.files}
    for entry in snapshot.files:
        expected = {
            ("class " if symbol.kind == "class" else "def ") + symbol.name
            for symbol in entry.symbols
        }
        assert outline[entry.path] == expected
    assert "def method" in outline["pkg/other.py"]
    assert outline["README.md"] == frozenset()


def test_symbols_by_path_skips_notes_and_the_other_sections(tmp_path: Path):
    write(tmp_path, "broken.py", "def (\n")
    write(tmp_path, "app.py", SOURCE)
    (tmp_path / "empty").mkdir()
    outline = symbols_by_path(render(take(tmp_path)))
    assert outline["broken.py"] == frozenset()
    assert "empty/" not in outline and "empty" not in outline
    for symbols in outline.values():
        for symbol in symbols:
            assert symbol.startswith(("def ", "class "))


def test_symbols_by_path_on_no_snapshot_is_empty():
    assert symbols_by_path("") == {}
    assert symbols_by_path("# project: x\n# files\n") == {}


# --- a root Samt cannot walk --------------------------------------------------


def test_a_missing_root_is_an_error_naming_it(tmp_path: Path):
    missing = tmp_path / "nope"
    with pytest.raises(SnapshotError) as exc_info:
        take(missing)
    assert "nope" in str(exc_info.value)


def test_a_file_as_a_root_is_an_error(tmp_path: Path):
    location = write(tmp_path, "file.py", "")
    with pytest.raises(SnapshotError):
        take(location)


def test_a_directory_symlink_is_listed_but_not_followed(tmp_path: Path):
    write(tmp_path, "real/inside.py", "")
    try:
        (tmp_path / "link").symlink_to(tmp_path / "real", target_is_directory=True)
    except (OSError, NotImplementedError):
        if sys.platform != "win32":
            raise  # on POSIX an unprivileged symlink always works; this is a failure
        pytest.skip("Windows: creating symlinks needs a privilege this account lacks")
    snapshot = take(tmp_path)
    # Listed, because it exists; not followed, because a loop never terminates
    # and a link out of the project reports on someone else's code.
    assert "link" in snapshot.directories
    assert paths(snapshot) == ["real/inside.py"]
    assert "link: a symlink, listed but not followed" in snapshot.notes


# --- a link is listed, never read ----------------------------------------------
#
# Found on 2026-10-06: a symlinked *file* was outlined through, so the heads of
# a file outside the project -- a sealed test included -- could be shown to the
# proposer; and a Windows junction, which `is_symlink` does not see, was walked
# into. The outline goes to a model, so it reads nothing the walk did not find
# inside the project.

OUTSIDE = "def secret_outside():\n    return 'OUTSIDE_BODY_MARKER'\n"


def test_a_file_symlink_is_listed_but_never_read(tmp_path: Path):
    project = tmp_path / "project"
    write(project, "real.py", "def real():\n    pass\n")
    target = write(tmp_path / "elsewhere", "answers.py", OUTSIDE)
    try:
        (project / "link.py").symlink_to(target)
    except (OSError, NotImplementedError):
        if sys.platform != "win32":
            raise  # on POSIX an unprivileged symlink always works; this is a failure
        pytest.skip("Windows: creating symlinks needs a privilege this account lacks")
    snapshot = take(project)
    assert paths(snapshot) == ["link.py", "real.py"]
    link = next(entry for entry in snapshot.files if entry.path == "link.py")
    assert link.symbols == []
    assert link.note == LINK
    assert "secret_outside" not in render(snapshot)
    assert "secret_outside" not in snapshot.model_dump_json()


def test_a_file_the_walk_calls_a_link_is_never_opened(tmp_path: Path, monkeypatch):
    # The same rule without the privilege a real symlink needs on Windows: a
    # path that says it is a link is not read, whatever is behind it.
    write(tmp_path, "real.py", "def real():\n    pass\n")
    write(tmp_path, "link.py", OUTSIDE)
    plain_is_symlink, plain_read_text = Path.is_symlink, Path.read_text

    def is_symlink(self: Path) -> bool:
        return self.name == "link.py" or plain_is_symlink(self)

    def read_text(self: Path, *args, **kwargs) -> str:
        assert self.name != "link.py", "the outline read through a link"
        return plain_read_text(self, *args, **kwargs)

    monkeypatch.setattr(Path, "is_symlink", is_symlink)
    monkeypatch.setattr(Path, "read_text", read_text)
    snapshot = take(tmp_path)
    link = next(entry for entry in snapshot.files if entry.path == "link.py")
    assert (link.symbols, link.note) == ([], LINK)
    assert "secret_outside" not in render(snapshot)
    # A note on a file makes the snapshot say it is not the whole picture.
    assert snapshot.truncated


def test_a_link_to_a_file_with_no_outline_changes_nothing(tmp_path: Path, monkeypatch):
    # Nothing was ever read from a file no language covers, so nothing is said.
    write(tmp_path, "notes.txt", "hello")
    monkeypatch.setattr(Path, "is_symlink", lambda self: self.name == "notes.txt")
    snapshot = take(tmp_path)
    assert snapshot.files == [FileEntry(path="notes.txt")]
    assert not snapshot.truncated


@pytest.mark.skipif(sys.platform != "win32", reason="a junction is a Windows link")
def test_a_junction_is_listed_but_not_followed(tmp_path: Path):
    import _winapi

    project = tmp_path / "project"
    write(project, "real.py", "")
    write(tmp_path / "elsewhere", "answers.py", OUTSIDE)
    _winapi.CreateJunction(str(tmp_path / "elsewhere"), str(project / "link"))
    snapshot = take(project)
    assert "link" in snapshot.directories
    assert paths(snapshot) == ["real.py"]
    assert "link: a junction, listed but not followed" in snapshot.notes
    assert "secret_outside" not in render(snapshot)


# --- the boundary -------------------------------------------------------------


# --- the moving tree: a stamp before the model call, a stamp after the verifier ---
#
# A run reads the disk at two moments -- the walk the model is shown, and the
# verifier's reads minutes later, after the call and after any commands. A
# file that differs between them was read from a moving tree, and the report
# has to be able to say so. Stamps are (size, mtime_ns): stat is cheap twice
# over; the outline's read is the expensive part and stays single.


def test_fingerprint_stamps_present_files_and_marks_missing_ones_none(tmp_path: Path):
    location = write(tmp_path, "src/a.py", "x = 1\n")
    stamps = fingerprint(tmp_path, ["src/a.py", "src/gone.py", "./src/a.py"])
    assert stamps["src/gone.py"] is None
    assert stamps["src/a.py"] == (location.stat().st_size, location.stat().st_mtime_ns)
    assert list(stamps) == ["src/a.py", "src/gone.py"]  # `./src/a.py` is the same path


def test_fingerprint_stamps_a_directory_too(tmp_path: Path):
    # `file_exists` accepts a directory, so a directory that vanished mid-run
    # has to be a change as well.
    (tmp_path / "docs").mkdir()
    assert fingerprint(tmp_path, ["docs"])["docs"] is not None


def test_changed_names_the_modified_the_vanished_and_the_appeared_sorted(tmp_path: Path):
    for name in ("b.py", "a.py", "same.py"):
        write(tmp_path, name, "1\n")
    before = fingerprint(tmp_path, ["b.py", "a.py", "same.py"])
    write(tmp_path, "a.py", "22\n")  # a different size
    (tmp_path / "b.py").unlink()
    write(tmp_path, "new.py", "1\n")
    after = fingerprint(tmp_path, ["b.py", "a.py", "same.py", "new.py"])
    assert changed(before, after, truncated=False) == ["a.py", "b.py", "new.py"]


def test_changed_sees_a_rewrite_of_the_same_size_by_its_mtime(tmp_path: Path):
    location = write(tmp_path, "a.py", "x = 1\n")
    before = fingerprint(tmp_path, ["a.py"])
    later = before["a.py"][1] + 1_000_000_000
    os.utime(location, ns=(later, later))
    assert changed(before, fingerprint(tmp_path, ["a.py"]), truncated=False) == ["a.py"]


def test_a_truncated_walk_cannot_say_a_file_it_never_listed_appeared(tmp_path: Path):
    # Beyond a cap the walk did not look, so a file it never listed is
    # unknown, not new. A file it did list is still compared.
    write(tmp_path, "listed.py", "1\n")
    write(tmp_path, "beyond.py", "1\n")
    before = fingerprint(tmp_path, ["listed.py"])
    after = fingerprint(tmp_path, ["listed.py", "beyond.py"])
    assert changed(before, after, truncated=False) == ["beyond.py"]
    assert changed(before, after, truncated=True) == []
    (tmp_path / "listed.py").unlink()
    assert changed(before, fingerprint(tmp_path, ["listed.py", "beyond.py"]), truncated=True) == ["listed.py"]


def test_nothing_changed_is_an_empty_list(tmp_path: Path):
    write(tmp_path, "a.py", "1\n")
    before = fingerprint(tmp_path, ["a.py", "missing.py"])
    assert changed(before, fingerprint(tmp_path, ["a.py", "missing.py"]), truncated=False) == []


def test_importing_the_snapshot_pulls_in_no_llm_sdk():
    # Rule 1 made mechanical, one module upstream: the snapshot is what the
    # model is shown, so it must be assembled by code that cannot ask a model.
    for module in list(sys.modules):
        if module in ("openai", "samt.proposer") or module.startswith("openai."):
            del sys.modules[module]
    import samt.snapshot  # noqa: F401

    assert "openai" not in sys.modules
    assert "samt.proposer" not in sys.modules
