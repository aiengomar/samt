"""The baseline and the record of work (`baseline.py`): step 1 of
the plan. Scratch trees and the redirected config directory
(conftest); no model, no process."""

import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest
from typer.testing import CliRunner

import samt.cli
from samt import baseline, history, reads, snapshot, trust
from samt.cli import EXIT_CONTRADICTED, app, history_app
from samt.models import (
    Claim,
    ClaimResult,
    ContainsEvidence,
    CriterionReport,
    EvidenceCheck,
    FileExistsEvidence,
    Phase,
    PhaseReport,
    Report,
    SealedTestEvidence,
    TestPassesEvidence,
    Verdict,
    argv_paths,
    named_paths,
)
from samt.proposer import KEY_ENV
from test_cli import planted, use_client  # noqa: F401
from test_proposer import FakeClient, needs_fixture, recorded

runner = CliRunner()

START = datetime(2026, 10, 2, 9, 0, 0, tzinfo=timezone.utc)
SECRET = "sk-baseline-secret-0123456789"


@pytest.fixture(autouse=True)
def _offline(monkeypatch):
    monkeypatch.delenv(KEY_ENV, raising=False)


def write(root: Path, files: dict[str, str | bytes]) -> Path:
    for name, content in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))
    return root


@pytest.fixture
def project(tmp_path: Path) -> Path:
    return write(
        tmp_path / "proj",
        {
            "src/auth.py": "def login(user):\n    return token(user)\n\n\ndef token(user):\n    return 'x'\n",
            "src/shop.py": "def total(items):\n    return sum(items)\n",
            "tests/test_auth.py": "from src.auth import login\n\n\ndef test_login():\n    assert login('a')\n",
            "README.md": "# proj\n",
            ".env": f"OPENROUTER_API_KEY={SECRET}\n",
            "blob.bin": b"\x00\x01\x02",
        },
    )


def take(root: Path, at: datetime = START) -> baseline.Taken:
    return baseline.take(root, snapshot.take(root), commit=None, now=at)


def every_byte_under(path: Path) -> bytes:
    return b"".join(each.read_bytes() for each in sorted(path.rglob("*")) if each.is_file())


# --- the words a criterion names ---------------------------------------------------


def test_argv_paths_are_the_file_arguments_after_the_runner():
    assert argv_paths(("uv", "run", "pytest", "tests/test_a.py::test_x", "-q", "tests/b/")) == ["tests/test_a.py", "tests/b"]
    assert argv_paths(("rm", "-rf", "x")) == []


def test_named_paths_reads_backticked_spans_and_quoted_commands():
    text = "`uv run pytest tests/test_auth.py -q` passes and `src/auth.py` defines `def login` (see `docs/`)"
    assert named_paths(text) == ["tests/test_auth.py", "src/auth.py", "docs"]
    assert named_paths("src/auth.py exists, unquoted") == []


# --- reads.py: what is served, what is only hashed ---------------------------------


def test_a_withheld_name_is_hashed_and_never_served(project: Path):
    shelf = reads.shelf(project, snapshot.take(project))
    assert reads.served(shelf, ".env") == (None, reads.CREDENTIALS)
    digest = reads.digest(shelf, ".env")
    assert digest is not None and digest[1] == (project / ".env").stat().st_size


def test_a_file_too_large_to_serve_is_still_hashed(project: Path, monkeypatch):
    monkeypatch.setattr(reads, "MAX_FILE_BYTES", 10)
    shelf = reads.shelf(project, snapshot.take(project))
    assert reads.served(shelf, "src/shop.py") == (None, reads.TOO_LARGE)
    assert reads.digest(shelf, "src/shop.py")[1] > 10


def test_read_file_serves_what_it_served_before(project: Path):
    shelf = reads.shelf(project, snapshot.take(project))
    assert "def login" in reads.read_file(shelf, "src/auth.py").text
    assert reads.read_file(shelf, "blob.bin").refused == reads.NOT_TEXT


# --- taking ------------------------------------------------------------------------


def test_the_baseline_lives_outside_the_project(project: Path):
    taken = take(project)
    assert taken.where == trust.config_dir() / baseline.BASELINES / baseline.slug(project)
    assert not any(part == baseline.BASELINES for path in project.rglob("*") for part in path.parts)


def test_it_keeps_the_text_of_what_reads_would_serve_and_a_digest_of_the_rest(project: Path):
    states = {state.path: state for state in take(project).baseline.files}
    assert states["src/auth.py"].text and states["src/auth.py"].sha256
    assert not states[".env"].text and states[".env"].sha256 and states[".env"].why == reads.CREDENTIALS
    assert not states["blob.bin"].text and states["blob.bin"].why == reads.NOT_TEXT


def test_no_secret_leaves_the_project_for_the_config_directory(project: Path):
    take(project)
    assert SECRET.encode() not in every_byte_under(trust.config_dir())


def test_it_says_how_much_space_it_took(project: Path):
    taken = take(project)
    assert re.fullmatch(r"baseline taken for samt agents: 6 files, \d+ (bytes|kB), kept outside this project with samt's settings", baseline.taken_line(taken))
    assert taken.bytes == sum(each.stat().st_size for each in taken.where.rglob("*") if each.is_file() and each.name != baseline.SEAL)


def test_it_reads_back_as_written(project: Path):
    taken = take(project)
    assert baseline.read(project) == (taken.baseline, None)
    assert baseline.exists(project)


def test_a_project_without_one_has_none_and_no_note(project: Path):
    assert baseline.read(project) == (None, None)


def test_a_baseline_edited_by_hand_reads_as_none(project: Path):
    taken = take(project)
    index = taken.where / baseline.INDEX
    index.write_bytes(index.read_bytes().replace(b"src/shop.py", b"src/shoq.py"))
    found, note = baseline.read(project)
    assert found is None and "samt can confirm it wrote" in note


def test_a_baseline_with_no_seal_reads_as_none(project: Path):
    taken = take(project)
    (taken.where / baseline.SEAL).unlink()
    assert baseline.read(project)[0] is None


def test_another_projects_baseline_is_not_this_ones(project: Path, tmp_path: Path):
    other = write(tmp_path / "other", {"a.py": "x = 1\n"})
    take(other)
    source, target = baseline.directory(other), baseline.directory(project)
    target.parent.mkdir(parents=True, exist_ok=True)
    os.replace(source, target)
    assert baseline.read(project)[0] is None


def test_taking_again_replaces_the_old_one(project: Path):
    take(project)
    (project / "src" / "auth.py").unlink()
    taken = take(project, START + timedelta(days=1))
    assert "src/auth.py" not in {state.path for state in taken.baseline.files}
    kept = {each.name for each in (taken.where / baseline.TEXTS).iterdir()}
    assert kept == {state.sha256 for state in taken.baseline.files if state.text}


def test_a_link_is_listed_and_never_followed(project: Path, tmp_path: Path):
    outside = write(tmp_path / "outside", {"secret.py": f"KEY = '{SECRET}'\n"})
    try:
        os.symlink(outside / "secret.py", project / "src" / "linked.py")
    except (OSError, NotImplementedError):
        pytest.skip("this machine cannot make a symlink")
    states = {state.path: state for state in take(project).baseline.files}
    assert states["src/linked.py"].sha256 is None and not states["src/linked.py"].text
    assert SECRET.encode() not in every_byte_under(trust.config_dir())


# --- the diff ----------------------------------------------------------------------


def test_nothing_changed_is_no_change(project: Path):
    taken = take(project)
    changes = baseline.diff(project, snapshot.take(project), taken.baseline)
    assert changes.files == () and baseline.changed_words(changes) == "0 files changed since the baseline of 2026-10-02 (0 lines added, 0 removed)"


def test_added_removed_and_changed_files(project: Path):
    taken = take(project)
    write(project, {"src/auth.py": "def login(user):\n    return None\n\n\ndef token(user):\n    return 'x'\n", "src/new.py": "a = 1\nb = 2\n"})
    (project / "src" / "shop.py").unlink()
    changes = baseline.diff(project, snapshot.take(project), taken.baseline)
    by = {change.path: change for change in changes.files}
    assert {path: change.kind for path, change in by.items()} == {
        "src/auth.py": "changed",
        "src/new.py": "added",
        "src/shop.py": "removed",
    }
    assert by["src/auth.py"].lines == (
        "@@ -1,5 +1,5 @@",
        " def login(user):",
        "-    return token(user)",
        "+    return None",
        " ",
        " ",
        " def token(user):",
    )
    assert (by["src/auth.py"].added, by["src/auth.py"].removed) == (1, 1)
    assert by["src/new.py"].added == 2 and by["src/new.py"].lines == ()
    assert by["src/shop.py"].removed == 2
    assert changes.paths[-1] == "src/shop.py"  # the removed last
    assert baseline.changed_words(changes).startswith("3 files changed since the baseline of 2026-10-02 (3 lines added, 3 removed; ")


def test_files_only_added_are_said_in_lines_with_no_size_of_diff():
    # Found 2026-10-26: `(+50 -0 lines, 0 bytes)` read as a contradiction --
    # an added file is counted in lines and has no diff text.
    added = baseline.Changes(since="2026-10-26T18:00:00.000000Z", commit=None, files=(baseline.Change(path="app/new.py", kind="added", added=50),))
    assert baseline.changed_words(added) == "1 file changed since the baseline of 2026-10-26 (50 lines added, 0 removed)"


def test_a_changed_secret_is_said_and_never_diffed(project: Path):
    taken = take(project)
    write(project, {".env": f"OPENROUTER_API_KEY={SECRET}-rotated\n"})
    [change] = baseline.diff(project, snapshot.take(project), taken.baseline).files
    assert (change.path, change.kind, change.lines, change.why) == (".env", "changed", (), reads.CREDENTIALS)


def test_a_text_that_no_longer_matches_its_name_is_not_diffed(project: Path):
    taken = take(project)
    state = next(each for each in taken.baseline.files if each.path == "src/auth.py")
    (taken.where / baseline.TEXTS / state.sha256).write_bytes(b"forged\n")
    write(project, {"src/auth.py": "changed\n"})
    [change] = baseline.diff(project, snapshot.take(project), taken.baseline).files
    assert change.lines == () and change.why == baseline.NO_TEXT_THEN


def test_a_file_beyond_a_walk_cut_short_is_not_removed(project: Path):
    taken = take(project)
    short = snapshot.take(project, snapshot.Limits(max_files=2))
    changes = baseline.diff(project, short, taken.baseline)
    assert not [change for change in changes.files if change.kind == "removed"]


# --- the record of work ------------------------------------------------------------


def criterion(number: int, text: str, *evidence) -> CriterionReport:
    results = [
        ClaimResult(
            claim=Claim(statement="s", evidence=[each], phase=1, criterion=number),
            verdict=Verdict.UNVERIFIED,
            checks=[EvidenceCheck(evidence=each, ok=False, detail="d")],
        )
        for each in evidence
    ]
    return CriterionReport(number=number, text=text, met=False, results=results)


def report(*criteria: CriterionReport) -> Report:
    return whole([PhaseReport(number=1, title="One", complete=False, criteria=list(criteria))])


def whole(phases: list[PhaseReport]) -> Report:
    """A report around `phases`, its counts left at zero: the record reads
    criteria and evidence, never a count or a verdict."""
    return Report(
        current_phase=1,
        next_criterion=None,
        state_says_current_phase="Phase 1",
        verified=0,
        unverified=0,
        contradicted=0,
        phases=phases,
        contradictions=[],
    )


def test_attribution_is_the_named_paths_then_every_evidence_path_whatever_the_verdict():
    item = criterion(
        1,
        "`src/auth.py` defines `def login`",
        FileExistsEvidence(type="file_exists", path="README.md"),
        ContainsEvidence(type="contains", path="src/auth.py", text="def login"),
        TestPassesEvidence(type="test_passes", argv=("pytest", "tests/test_auth.py")),
        SealedTestEvidence(type="sealed_test", id="0" * 16, subjects=("src/shop.py",)),
    )
    assert baseline.attributed(item) == ["src/auth.py", "README.md", "tests/test_auth.py", "src/shop.py"]


def test_a_run_stamps_files_and_directories_and_nothing_absent_is_invented(project: Path):
    item = criterion(1, "`src/auth.py` and `tests/` and `src/gone.py`")
    walked = tuple(entry.path for entry in snapshot.take(project).files)
    line = baseline.work(project, report(item), walked, commit=None, now=START)
    stamps = line.criteria[0].stamps
    assert re.fullmatch(r"[0-9a-f]{64}", stamps["src/auth.py"])
    assert re.fullmatch(r"[0-9a-f]{64}", stamps["tests"])
    assert stamps["src/gone.py"] == baseline.ABSENT
    assert line.criteria[0].version == baseline.version(item.text)


def test_a_run_stamps_as_the_baseline_does_on_an_untouched_tree(project: Path):
    taken = take(project)
    item = criterion(1, "`src/auth.py` and `tests/`")
    walked = tuple(entry.path for entry in snapshot.take(project).files)
    stamps = baseline.work(project, report(item), walked, commit=None).criteria[0].stamps
    digests = {state.path: state.sha256 for state in taken.baseline.files}
    listing = [state.path for state in taken.baseline.files]
    for path, stamp in stamps.items():
        assert baseline.stamp_of(path, listing, digests.get) == stamp


def test_append_reads_back_and_prunes_to_keep(project: Path):
    for minute in range(4):
        baseline.append(project, baseline.Work(at=baseline.now_at(START + timedelta(minutes=minute))), keep=3)
    runs, note = baseline.record(project)
    assert note is None and [run.at[11:16] for run in runs] == ["09:01", "09:02", "09:03"]


def test_a_record_edited_by_hand_is_started_again_and_never_sealed_as_it_was(project: Path):
    baseline.append(project, baseline.Work(at=baseline.now_at(START)))
    where = baseline.record_directory(project) / baseline.WORK
    where.write_bytes(where.read_bytes() + baseline.Work(at=baseline.now_at(START - timedelta(days=9))).model_dump_json().encode() + b"\n")
    assert baseline.record(project)[0] == [] and "samt can confirm it wrote" in baseline.record(project)[1]
    notes = baseline.append(project, baseline.Work(at=baseline.now_at(START + timedelta(hours=1))))
    assert notes and notes[0].endswith("; started again")
    assert len(baseline.record(project)[0]) == 1


def test_keep_is_historys_window():
    assert baseline.KEEP == history.KEEP


# --- cli.record writes it, only with a baseline -------------------------------------


def fake_run(root: Path, *criteria: CriterionReport) -> SimpleNamespace:
    return SimpleNamespace(report=report(*criteria), walked=tuple(entry.path for entry in snapshot.take(root).files))


def test_no_baseline_no_record(project: Path):
    assert samt.cli._record_work(project, fake_run(project, criterion(1, "`src/auth.py` exists"))) == []
    assert not baseline.record_directory(project).exists()


def test_with_a_baseline_each_full_run_is_one_line(project: Path):
    taken = take(project)
    item = criterion(1, "`src/auth.py` exists")
    assert samt.cli._record_work(project, fake_run(project, item)) == []
    assert samt.cli._record_work(project, fake_run(project, item)) == []
    runs, _ = baseline.record(project)
    assert len(runs) == 2 and all(run.at > taken.baseline.at for run in runs)


def test_a_record_that_cannot_be_written_is_a_line_and_never_raises(project: Path, monkeypatch):
    take(project)

    def refuse(*args, **kwargs):
        raise OSError("read-only file system")

    monkeypatch.setattr(baseline, "append", refuse)
    assert samt.cli._record_work(project, fake_run(project, criterion(1, "x"))) == ["record of work not written: read-only file system"]


@needs_fixture
def test_a_baseline_and_a_record_change_no_byte_of_the_report(monkeypatch, planted):  # noqa: F811
    use_client(monkeypatch, FakeClient(recorded()))
    before = runner.invoke(app, [str(planted), "--json"])
    baseline.take(planted, snapshot.take(planted), commit=None)
    for _ in range(2):
        use_client(monkeypatch, FakeClient(recorded()))
        after = runner.invoke(app, [str(planted), "--json"])
        assert (after.exit_code, after.stdout) == (before.exit_code, before.stdout) == (EXIT_CONTRADICTED, before.stdout)
    runs, _ = baseline.record(planted)
    assert len(runs) == 2
    assert all(Verdict.CONTRADICTED.value not in run.model_dump_json() for run in runs)


@needs_fixture
def test_a_plain_run_without_a_baseline_writes_nothing_in_the_config_directory_for_agents(monkeypatch, planted):  # noqa: F811
    use_client(monkeypatch, FakeClient(recorded()))
    runner.invoke(app, [str(planted)])
    assert not (trust.config_dir() / baseline.BASELINES).exists()
    assert not (trust.config_dir() / baseline.RECORD).exists()


def test_samt_history_says_where_they_are_kept(project: Path):
    take(project)
    result = runner.invoke(history_app, [str(project)])
    kept = [line for line in result.stderr.splitlines() if line.startswith("samt: samt agents keeps")]
    assert kept and str(baseline.directory(project)) in kept[0] and "record of work" not in kept[0]


def test_samt_history_says_nothing_of_them_where_there_are_none(project: Path):
    result = runner.invoke(history_app, [str(project)])
    assert not [line for line in result.stderr.splitlines() if line.startswith("samt: samt agents keeps")]


# --- the untouched candidates ------------------------------------------------------


GOAL = [
    Phase(title="One", criteria=["`src/auth.py` defines `def login`", "`src/shop.py` defines `def total`"]),
    Phase(title="Two", criteria=["guard: `README.md` exists", "TODO: write this criterion"]),
]


def recorded_runs(root: Path, phases: list[Phase], at: datetime) -> baseline.Work:
    reports = whole(
        [
            PhaseReport(
                number=p,
                title=phase.title,
                complete=False,
                criteria=[criterion(c, text) for c, text in enumerate(phase.criteria, start=1)],
            )
            for p, phase in enumerate(phases, start=1)
        ]
    )
    walked = tuple(entry.path for entry in snapshot.take(root).files)
    return baseline.work(root, reports, walked, commit=None, now=at)


def candidates(root: Path, taken: baseline.Taken, runs: list[baseline.Work], phases=GOAL) -> list[tuple[int, int]]:
    changes = baseline.diff(root, snapshot.take(root), taken.baseline)
    return baseline.untouched(taken.baseline, runs, phases, changes.paths)


def test_a_criterion_no_work_went_to_while_others_changed_is_a_candidate(project: Path):
    taken = take(project)
    write(project, {"src/auth.py": "def login(user):\n    return None\n"})
    runs = [recorded_runs(project, GOAL, START + timedelta(hours=1))]
    assert candidates(project, taken, runs) == [(1, 2)]


def test_no_run_after_the_baseline_no_candidate(project: Path):
    taken = take(project)
    write(project, {"src/auth.py": "changed\n"})
    before = [recorded_runs(project, GOAL, START - timedelta(hours=1))]
    assert candidates(project, taken, before) == []


def test_nothing_changed_no_candidate(project: Path):
    taken = take(project)
    assert candidates(project, taken, [recorded_runs(project, GOAL, START + timedelta(hours=1))]) == []


def test_a_change_made_and_undone_since_the_baseline_was_work(project: Path):
    taken = take(project)
    original = (project / "src" / "shop.py").read_bytes()
    write(project, {"src/shop.py": "def total(items):\n    return 0\n", "src/auth.py": "changed\n"})
    runs = [recorded_runs(project, GOAL, START + timedelta(hours=1))]
    (project / "src" / "shop.py").write_bytes(original)
    runs.append(recorded_runs(project, GOAL, START + timedelta(hours=2)))
    assert candidates(project, taken, runs) == []


def test_guards_placeholders_and_criteria_with_no_file_are_never_candidates(project: Path):
    goal = [Phase(title="One", criteria=["`src/auth.py` defines `def login`", "the login is fast", "guard: `src/shop.py` exists", "TODO"])]
    taken = take(project)
    write(project, {"src/auth.py": "changed\n"})
    assert candidates(project, taken, [recorded_runs(project, goal, START + timedelta(hours=1))], goal) == []


def test_a_criterion_follows_its_words_not_its_number(project: Path):
    taken = take(project)
    write(project, {"src/auth.py": "changed\n"})
    runs = [recorded_runs(project, GOAL, START + timedelta(hours=1))]
    renumbered = [Phase(title="One", criteria=["a new first line about `src/new.py`", *GOAL[0].criteria])]
    assert candidates(project, taken, runs, renumbered) == [(1, 3)]
    reworded = [Phase(title="One", criteria=[GOAL[0].criteria[0], "`src/shop.py` defines `def total` and `def tax`"])]
    assert candidates(project, taken, runs, reworded) == []  # no run recorded these words


def test_an_unknown_stamp_makes_no_candidate(project: Path):
    taken = take(project)
    write(project, {"src/auth.py": "changed\n"})
    run = recorded_runs(project, GOAL, START + timedelta(hours=1))
    lines = tuple(
        line.model_copy(update={"stamps": {path: baseline.UNKNOWN for path in line.stamps}}) if line.criterion == 2 else line
        for line in run.criteria
    )
    assert candidates(project, taken, [run.model_copy(update={"criteria": lines})]) == []


def test_a_criterion_whose_only_change_is_under_its_directory_was_worked(project: Path):
    goal = [Phase(title="One", criteria=["`tests/` passes", "`src/shop.py` defines `def total`"])]
    taken = take(project)
    write(project, {"tests/test_more.py": "def test_more():\n    assert True\n"})
    assert candidates(project, taken, [recorded_runs(project, goal, START + timedelta(hours=1))], goal) == [(1, 2)]


# --- the boundary ------------------------------------------------------------------


def test_the_baseline_module_reaches_no_model_no_verifier_and_no_history():
    for name in list(sys.modules):
        if name in ("samt.baseline", "samt.proposer", "samt.verifier", "samt.history") or name == "openai" or name.startswith("openai."):
            del sys.modules[name]
    __import__("samt.baseline")
    for absent in ("openai", "samt.proposer", "samt.verifier", "samt.history"):
        assert absent not in sys.modules, absent


def test_the_baseline_module_spawns_nothing_and_opens_no_socket():
    source = Path(baseline.__file__).read_text(encoding="utf-8")
    for word in ("subprocess", "socket", "urllib", "httpx", "os.system", "Popen"):
        assert word not in source, word


def test_only_the_cli_imports_the_baseline_module():
    package = Path(baseline.__file__).resolve().parent
    importers = {
        path.name
        for path in package.glob("*.py")
        if re.search(r"from samt import [^\n]*\bbaseline\b", path.read_text(encoding="utf-8"))
        or "from samt.baseline import" in path.read_text(encoding="utf-8")
    }
    # The store of `samt agents`' results (step 3) seals its files as the
    # baseline does and keeps them under the same project slug; it is as pure.
    # So does `samt next`'s store (step 5, 2026-10-19), which also reads the
    # attributed paths and the stamps' rule for an instruction's bounds. And
    # the closed loop's count (item 4 of the plan,
    # 2026-11-17), sealed and kept under the slug the same way. And the lane
    # (2026-12-21), which seals its store the same way and stamps files by
    # the record's rule.
    assert importers == {"cli.py", "findings.py", "instructions.py", "lane.py", "loop.py"}


def test_nothing_in_the_pipeline_is_handed_the_record():
    # The record and the baseline are read by `samt agents` (step 3) and
    # said by `samt history`; the verifier, the proposer and the report
    # never see a byte of either.
    for module in ("verifier.py", "proposer.py", "report.py", "loader.py", "snapshot.py"):
        source = (Path(baseline.__file__).resolve().parent / module).read_text(encoding="utf-8")
        assert "samt.baseline" not in source and "import baseline" not in source, module


def test_the_record_holds_no_verdict_word(project: Path):
    take(project)
    item = criterion(1, "`src/auth.py` exists", FileExistsEvidence(type="file_exists", path="src/auth.py"))
    samt.cli._record_work(project, fake_run(project, item))
    raw = (baseline.record_directory(project) / baseline.WORK).read_text(encoding="utf-8")
    assert json.loads(raw.splitlines()[0])["criteria"][0]["stamps"].keys() == {"src/auth.py"}
    for word in ("VERIFIED", "CONTRADICTED", '"met"', '"verdict"', '"checks"'):
        assert word not in raw, word


# --- M3 of the security review of 2026-11-25: a file git ignores is not kept


@pytest.mark.skipif(__import__("shutil").which("git") is None, reason="git is not on PATH")
def test_the_baseline_keeps_no_text_of_a_file_git_ignores(tmp_path: Path):
    from samt import reads
    from samt.cli import with_ignores
    from test_reads import git_project

    root = git_project(tmp_path / "project")
    taken = baseline.take(root, with_ignores(root, snapshot.take(root)), commit=None)
    states = {state.path: state for state in taken.baseline.files}
    assert not states["notes/private.md"].text and states["notes/private.md"].why == reads.IGNORED
    assert not states["app.local"].text and states["src/app.py"].text
    kept = [path.read_bytes() for path in baseline.directory(root).rglob("*") if path.is_file()]
    assert not any(b"SECRET_IN_AN_IGNORED_FILE" in data for data in kept)
