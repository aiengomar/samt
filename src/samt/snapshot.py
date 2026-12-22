"""Capture what the project actually contains: paths and symbol names.

This is the grounding half of the pipeline. Everything the model is allowed to
know about reality arrives through here, so the shape of a snapshot decides two
things at once — which claims are proposable, and what the call costs.

File contents never travel. A snapshot carries the file tree plus, for the
languages `languages.py` knows (Python, TypeScript, JavaScript, Go, Rust), the
names declared at the top level and the members of the containers among them,
each written the way the file itself writes it. Bodies would make the model
look better informed while burying the signal under thousands of tokens of
implementation — the context rot Samt exists to expose.

Size is controlled in five layers, cheapest first:

1. Never read contents. Paths and declaration heads only: a 500-line file
   becomes about ten tokens.
2. Prune directories by name *before* descending, so `node_modules` is never
   entered. That bounds wall-clock as much as it bounds tokens.
3. Walk breadth-first, so a cap eats the deepest, most peripheral part of the
   tree. Depth-first would enumerate `assets/icons/**` and never reach `src/`.
4. Cap depth, files, entries per directory, outlined files, symbols per file,
   and the size of a file worth parsing at all.
5. Say so, every time. A cap that fires appends a note that ships to the model.

Layers 4 and 5 are one idea, not two. A snapshot that quietly stopped short
would make Samt under-report progress with no way for anyone to see why, which
is the failure this product is named after.

Pruning is policy, not truncation, and is deliberately not noted per run: a
`.venv` is never the user's work, whereas a cap firing is Samt admitting it ran
out of room. Nothing here is `.gitignore`-aware either — Git is an enhancer,
never a requirement (rule 5), and a plain folder has no `.gitignore` to read.

No LLM anywhere in this module: it reads disk and returns data.
"""

from collections import Counter, deque
from collections.abc import Iterable, Mapping
from pathlib import Path, PurePosixPath

from samt import languages
from samt.models import SOURCE_KINDS, FileEntry, Limits, Snapshot, Symbol

DEFAULT_LIMITS = Limits()

# The model's snapshot is capped to keep a prompt small; a walk made to *count*
# (`samt sync`, `samt doctor`) lifts the outline caps to the walk cap. The walk
# cap itself stays: a project the snapshot cannot list is a project neither can
# describe, and the notes say so.
COUNT_LIMITS = Limits(
    max_outlined_files=DEFAULT_LIMITS.max_files,
    max_symbols_per_file=100_000,
)

# Directory names that are never the user's code: version control internals,
# dependencies, virtual environments, caches, build output, editor and agent
# state (`.claude` holds settings and hooks, not work to report on), and Samt's
# own history (`.samt` is this tool's output, never the project's work — and a
# past verdict must never reach the model that proposes the next claims).
# Matched by name and checked before descending, so a node_modules-heavy project
# costs nothing to skip rather than costing a great deal and then being dropped.
SKIP_DIRS = frozenset(
    {
        ".git",
        ".samt",
        ".hg",
        ".svn",
        ".venv",
        "venv",
        "env",
        "node_modules",
        "site-packages",
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        ".tox",
        "dist",
        "build",
        ".eggs",
        "htmlcov",
        ".idea",
        ".vscode",
        ".claude",
        "target",
        "vendor",
        ".next",
        ".nuxt",
        ".svelte-kit",
        ".turbo",
        "coverage",
    }
)

# A minified bundle fits under the byte cap and parses, and its outline would be
# a hundred one-letter names: generated output, listed but never outlined.
_MINIFIED = ".min"

# `foo.egg-info` carries a project name, so it cannot go in the set above.
_EGG_INFO = ".egg-info"


LINK = "not outlined: a symlink, listed but not read"
"""The note under a symlinked source file: it exists, and Samt did not look
through it."""

SOURCE = SOURCE_KINDS
"""The source kinds with no outline (`models.SOURCE_KINDS`, one list shared
with the report): a file of one of these kinds is listed with `NO_OUTLINE`
under it and counted once per kind in the notes."""

NO_OUTLINE = "not outlined: no outline for "
"""The note under a `SOURCE` file, followed by its extension."""

NO_OUTLINE_KIND = "not outlined: no outline for that language"
"""The end of the one note per `SOURCE` kind: `3 .scala files not outlined:
no outline for that language`."""


class SnapshotError(Exception):
    """The project root is missing, or is not a directory."""


def take(root: Path = Path("."), limits: Limits = DEFAULT_LIMITS) -> Snapshot:
    """Walk `root` and return the paths and symbol names actually found there.

    Raises `SnapshotError` only for a root that cannot be walked at all. Inside
    the walk nothing raises: an unreadable directory or an unparseable file
    becomes a note, the same posture the verifier takes toward bad evidence.
    """
    root = Path(root)
    if not root.is_dir():
        raise SnapshotError(
            f"{root} is not a directory. Point Samt at a project folder."
        )
    notes: list[str] = []
    directories, found = _walk(root, limits, notes)
    files = _outline(found, limits, notes)
    # A language Samt never outlines is the table, not this walk cut short:
    # its notes are said after `truncated` is decided, and do not move it.
    truncated = bool(notes) or any(entry.note and not entry.note.startswith(NO_OUTLINE) for entry in files)
    notes.extend(_unoutlined_kinds(files))
    return Snapshot(
        root=_name(root),
        directories=directories,
        files=files,
        truncated=truncated,
        notes=notes,
    )


def _unoutlined_kinds(files: list[FileEntry]) -> list[str]:
    """One note per `SOURCE` kind present, most common first."""
    kinds: Counter[str] = Counter(
        entry.note[len(NO_OUTLINE) :] for entry in files if entry.note and entry.note.startswith(NO_OUTLINE)
    )
    return [
        f"{count} {kind} file{'s' if count != 1 else ''} {NO_OUTLINE_KIND}"
        for kind, count in sorted(kinds.items(), key=lambda pair: (-pair[1], pair[0]))
    ]


Stamp = tuple[int, int] | None
"""(size, mtime_ns) of a path, or None where nothing is at it."""


def fingerprint(root: Path, paths: Iterable[str]) -> dict[str, Stamp]:
    """Stamp each relative path under `root`: its size and mtime, or None.

    The moving-tree check compares two of these: one taken right after the
    walk the model is shown, one after the verifier's last read (`changed`).
    Stat only, never a read: two stamps of two thousand files cost
    milliseconds, and the walk's outline is the one read a run pays for. A
    directory is stamped too, since `file_exists` accepts one.
    """
    stamps: dict[str, Stamp] = {}
    for path in paths:
        key = _posix(path)
        if key in stamps:
            continue
        try:
            info = (Path(root) / key).stat()
        except (OSError, ValueError):
            stamps[key] = None
        else:
            stamps[key] = (info.st_size, info.st_mtime_ns)
    return stamps


def changed(
    before: Mapping[str, Stamp], after: Mapping[str, Stamp], *, truncated: bool, casefold: bool = False
) -> list[str]:
    """The paths whose stamp differs between two fingerprints, sorted.

    A path only `after` knows appeared during the run -- unless the walk was
    `truncated`: then a file it never listed is unknown, not new, and only the
    paths it did list are compared. Where the disk folds case (`casefold`,
    from `loader.casefolds`), a path `after` spells in another case than `before`
    is that file, compared by its stamp: a goal that quotes `Shop/Models.py`
    over a walked `shop/models.py` once read as a file that appeared during
    every run on Windows, and so could never be checked there.
    """
    folded = {key.lower(): key for key in before} if casefold else {}
    moved: list[str] = []
    for key, stamp in after.items():
        known = key if key in before else folded.get(key.lower())
        if known is None:
            if not truncated and stamp is not None:
                moved.append(key)
        elif before[known] != stamp:
            moved.append(key)
    return sorted(moved)


def _posix(path: str) -> str:
    """One spelling per path: forward slashes, no leading `./`."""
    return PurePosixPath(path.replace("\\", "/")).as_posix()


def render(snapshot: Snapshot) -> str:
    """Format a snapshot as the compact text the proposer puts in its prompt.

    Flat, full relative paths rather than an indented tree: the model has to
    emit exact paths as evidence, and reassembling `src/samt/loader.py` out of
    indentation is a step it does not need to be asked to take.

    Symbols are written the way they appear in the file — `def load`, `export
    function login`, `func (s *Server) Start` — so a `contains` claim can copy
    one verbatim and still match.
    """
    lines = [f"# project: {snapshot.root}", "# files"]
    for entry in snapshot.files:
        lines.append(entry.path)
        lines.extend(_symbol_line(symbol) for symbol in entry.symbols)
        if entry.note:
            lines.append(f"  ({entry.note})")
    empty = _dirs_without_files(snapshot)
    if empty:
        lines.append("# directories with no files")
        lines.extend(f"{directory}/" for directory in empty)
    if snapshot.notes:
        lines.append("# notes")
        lines.extend(snapshot.notes)
    return "\n".join(lines) + "\n"


def symbols_by_path(text: str) -> dict[str, frozenset[str]]:
    """Read a rendered snapshot back: for each listed file, the symbol lines
    shown under it, stripped.

    These are the only strings the model was shown as file *content*, and so
    the only strings a `contains` claim may quote; the proposer discards any
    other. The inverse of `render` for the `# files` section: an unindented
    line is a path, an indented `(...)` line is a note, and any other indented
    line is a symbol head belonging to the current path — whatever language it
    is written in. The other sections list directories and omissions, not
    content, and are skipped. A test pins the round trip through `take` and
    `render`.
    """
    outline: dict[str, set[str]] = {}
    current: str | None = None
    in_files = False
    for line in text.splitlines():
        if line.startswith("# "):
            in_files = line == "# files"
            current = None
            continue
        if not in_files or not line.strip():
            continue
        if not line[0].isspace():
            current = line.strip()
            outline[current] = set()
            continue
        symbol = line.strip()
        if current is not None and not symbol.startswith("("):
            outline[current].add(symbol)
    return {path: frozenset(symbols) for path, symbols in outline.items()}


# --- the walk -----------------------------------------------------------------


def _walk(
    root: Path, limits: Limits, notes: list[str]
) -> tuple[list[str], list[tuple[str, Path]]]:
    """Breadth-first: return the directories, and (path, location) per file.

    Breadth-first is the whole reason a cap is survivable. Every cap below stops
    the walk at the current frontier, so what is lost is depth, and the top-level
    shape that says what kind of project this is always survives.
    """
    directories: list[str] = []
    files: list[tuple[str, Path]] = []
    queue = deque([(root, "", 0)])

    while queue:
        location, prefix, depth = queue.popleft()
        entries = _entries(location)
        if entries is None:
            notes.append(f"{prefix or '.'}: could not be listed")
            continue
        if len(entries) > limits.max_entries_per_dir:
            notes.append(
                f"{prefix or '.'}: {limits.max_entries_per_dir} of "
                f"{len(entries)} entries shown"
            )
            entries = entries[: limits.max_entries_per_dir]

        for entry in entries:
            path = f"{prefix}/{entry.name}" if prefix else entry.name
            # A symlink to a file, or a broken one, is not a directory, so it is
            # listed as a file; the outline never reads through it
            # (`_symbols`). It does exist, and saying so is more use to the
            # model than silence.
            if not entry.is_dir():
                if len(files) >= limits.max_files:
                    notes.append(
                        f"listing stopped at {limits.max_files} files; "
                        "the project holds more"
                    )
                    return directories, files
                files.append((path, entry))
                continue
            if skipped(entry.name):
                continue
            directories.append(path)
            if entry.is_symlink():
                # Not followed: a loop would never terminate, and a link out of
                # the project would report on someone else's code.
                notes.append(f"{path}: a symlink, listed but not followed")
            elif entry.is_junction():
                # Windows' other link: `is_symlink` is False for it, and until
                # 2026-10-06 the walk went through one into whatever it named.
                notes.append(f"{path}: a junction, listed but not followed")
            elif depth + 1 < limits.max_depth:
                queue.append((entry, path, depth + 1))
            else:
                notes.append(f"{path}: not descended into, depth limit reached")
    return directories, files


def _entries(directory: Path) -> list[Path] | None:
    """Everything in `directory`, name-sorted, or None if it cannot be read.

    Sorted so two runs against an unchanged project produce the same bytes:
    the tests depend on that, and prompt caching will.
    """
    try:
        return sorted(directory.iterdir(), key=lambda path: path.name)
    except OSError:
        return None


def skipped(name: str) -> bool:
    """True for a directory that is dependencies, cache, or build output."""
    return name in SKIP_DIRS or name.endswith(_EGG_INFO)


def _name(root: Path) -> str:
    """The project directory's own name, for the model's orientation."""
    try:
        resolved = root.resolve().name
    except OSError:
        resolved = ""
    return resolved or str(root)


# --- the symbol outline -------------------------------------------------------


def _outline(
    found: list[tuple[str, Path]], limits: Limits, notes: list[str]
) -> list[FileEntry]:
    """Attach an outline to each file worth parsing, in the order found.

    The outline budget is separate from the listing budget on purpose: the first
    bounds how big the prompt gets, the second bounds how long the walk takes on
    a repository nobody warned us about. Breadth-first order spends it on the
    shallowest files, which are the ones that say what the project is.
    """
    entries: list[FileEntry] = []
    parsed = 0
    announced = False
    missing: set[str] = set()
    for path, location in found:
        language = languages.for_path(path)
        if language is None:
            name = path.rsplit("/", 1)[-1]
            suffix = "." + name.rsplit(".", 1)[-1].lower() if "." in name else ""
            note = f"{NO_OUTLINE}{suffix}" if suffix in SOURCE else None
            entries.append(FileEntry(path=path, note=note))
            continue
        if path.rsplit("/", 1)[-1].rsplit(".", 1)[0].endswith(_MINIFIED):
            entries.append(FileEntry(path=path, note="not outlined: minified"))
            continue
        reason = languages.unavailable(language)
        if reason is not None:
            # Said twice on purpose: under the file, for the model reading the
            # listing, and once in the notes, with the reason, for whoever is
            # asking why a whole language went dark.
            if language.name not in missing:
                notes.append(f"{language.name} files not outlined: {reason}")
                missing.add(language.name)
            entries.append(
                FileEntry(path=path, note=f"not outlined: {language.name} parser unavailable")
            )
            continue
        if parsed >= limits.max_outlined_files:
            if not announced:
                notes.append(
                    f"symbol outline budget of {limits.max_outlined_files} "
                    "files spent; the rest are listed by name only"
                )
                announced = True
            entries.append(FileEntry(path=path, note="not outlined: budget spent"))
            continue
        parsed += 1
        symbols, note = _symbols(location, language, limits)
        entries.append(FileEntry(path=path, symbols=symbols, note=note))
    return entries


def _symbols(
    location: Path, language: languages.Language, limits: Limits
) -> tuple[list[Symbol], str | None]:
    """One file's symbols, plus the reason the list is short or empty.

    Never raises. A file Samt cannot parse is a file Samt says it cannot parse.

    A link is listed and never read: its target may be anywhere, and the
    outline goes to a model. Found on 2026-10-06 -- a symlinked file was
    outlined through, so the heads of a file outside the project (a sealed
    test included) could reach the proposer. Nor is anything that is not a
    regular file: a pipe named `x.py` would block the walk on its read.
    """
    try:
        if location.is_symlink():
            return [], LINK
        if not location.is_file():
            return [], "not outlined: not a regular file"
        size = location.stat().st_size
        # Each CRLF counts one byte less, so at most half the bytes on disk
        # go: past twice the limit no line ending brings a file under it,
        # and it is never read.
        if size <= 2 * limits.max_outline_bytes:
            size = lf_size(location.read_bytes())
    except OSError:
        return [], "not outlined: could not be read"
    if size > limits.max_outline_bytes:
        return [], f"not outlined: {size} bytes, over the outline size limit"
    try:
        # utf-8-sig for the same reason the loader uses it: a stray editor BOM
        # must not hide the first line of a file.
        text = location.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return [], "not outlined: could not be read as text"

    symbols, note = languages.outline(text, language)
    shown = limits.max_symbols_per_file
    if len(symbols) > shown:
        truncated = f"outline truncated: {shown} of {len(symbols)} symbols shown"
        note = f"{truncated}; {note}" if note else truncated
        return symbols[:shown], note
    return symbols, note


def lf_size(data: bytes) -> int:
    """A file's size with its line endings as LF: each CRLF one byte. The
    outline limit is measured so (`Limits.max_outline_bytes`), on the same
    text the outline is parsed from -- a text read turns CRLF into LF -- so
    the same file outlines alike in a CRLF checkout (Windows, `autocrlf`)
    and an LF one, and the derived block reads the same on every system."""
    return len(data) - data.count(b"\r\n")


# --- rendering ----------------------------------------------------------------


def _symbol_line(symbol: Symbol) -> str:
    """One symbol's head, verbatim, indented under its file and further under
    its container if it has one."""
    indent = "    " if symbol.parent is not None else "  "
    return f"{indent}{symbol.text}"


def _dirs_without_files(snapshot: Snapshot) -> list[str]:
    """Directories with no listed file anywhere beneath them.

    The rest are already spelled out by the file paths, so naming them again
    would be the same information twice at twice the price.
    """
    holding: set[str] = set()
    for entry in snapshot.files:
        parts = entry.path.split("/")
        for index in range(1, len(parts)):
            holding.add("/".join(parts[:index]))
    return [name for name in snapshot.directories if name not in holding]
