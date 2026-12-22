"""`samt watch` shows verdicts; these tests check it cannot make one, cannot
spend money on its own, and cannot write.

Three layers, cheapest first. `Session` is plain state, so the rules — a
change while busy waits, `r` while busy is ignored, `--run` fires once after
the first check — are asserted without a terminal. `check` runs against a
real sample project with hand-built claims, so "the verifier looked again" is
the real verifier looking. The app tests drive Textual headless with the
model, the watcher and the clock replaced by fakes; the fake run's call list
is the proof that no file event ever reaches the model.

No test here holds credentials, and none imports the SDK's network path: a
missed seam fails on `OPENROUTER_API_KEY` being absent, never by dialling out.
"""

import asyncio
import inspect
import io
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import textwrap
import time
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path

import pytest
import typer
from test_trust import OPENROUTER
from rich.color import ColorType
from rich.console import Console
from rich.style import Style
from rich.text import Text
from textual.geometry import Region
from textual.widgets import Input, Static, Tree
from typer.testing import CliRunner

import samt.cli
import samt.setup
import samt.vault
import samt.watch
from samt import history
from samt.views import NEXT_STEP
from samt.chat import MAX_CALLS, Pick, Turn
from samt.cli import EXIT_NO_REPORT, GoalChanged, Run, main, setup_lines, watch_app
from samt.loader import PROJECT_STATE, load
from samt.models import Claim, Verdict
from samt.proposer import KEY_ENV, Proposed, ProposerError
from samt.report import (
    COMMAND_NOT_CLAIMED,
    DROPPED,
    GUARD_BROKEN,
    GUARD_HOLDS,
    HEADLINE,
    MET,
    NOT_PROPOSED,
    NOT_RUN,
    PLACEHOLDER_TAG,
    build,
    goal_lines,
    phase_lines,
)
from samt.snapshot import take
from samt.tree import UNEXAMINED
from samt.tree import build as build_tree
from samt.measure import GOLDENS
from samt.views import (
    BLOCK_CELL,
    MODEL_CALL,
    NAMES_NO_FILE,
    NO_HISTORY,
    NO_MODEL_CALL,
    NO_RUN,
    STATUS_WIDTH,
    Entry,
    Heading,
    cells_for,
    contradictions,
    distance,
    home_status,
    no_run,
    overview,
    rows_text,
    state,
    text,
)
from samt.verifier import verify
from samt.trust import Consent, config_dir
from samt.watch import (
    AUTO_INTERVAL,
    Talked,
    tab_lines,
    _ALARM,
    _PART_STYLE,
    _STYLES,
    _VERDICT_STYLE,
    ASK_PLACEHOLDER,
    BRIGHT,
    FILE_EVENTS,
    MARK,
    PALETTE,
    RETIRED,
    PRIMARY,
    SAMT_THEME,
    SECONDARY,
    Looked,
    EchoGuard,
    Session,
    Tier,
    View,
    WatchApp,
    Watcher,
    banner,
    body,
    look,
    alerts,
    header,
    Outline,
    PANES,
    pane_lines,
    pane_width,
    sidebar_width,
    home_facts,
    home_lines,
    tab_row,
    TAB_IDS,
    MENU_HINTS,
    PANE_IDS,
    RowItem,
    EntryItem,
    FoldItem,
    HeadingItem,
    MARK_TONES,
    SHORT_ROWS,
    clamp,
    header_right,
    mode_line,
    mode_words,
    hints,
    AskField,
    COMMAND_KEYS,
    label_text,
    mark_text,
    paint,
    phase_of,
    relevant,
    run_price,
    status,
    summary,
    transcript_text,
    trimmed,
)
from textual.widgets import ListView
from test_cli import CLAIMS as WIRE_CLAIMS
from test_cli import declared_options, plain
from test_proposer import PLANTED, sample_project, write

REPO = Path(__file__).resolve().parents[1]
VERDICT_WORD = re.compile(r"b(CONTRADICTED|UNVERIFIED|VERIFIED)b")

GOLDEN_TEXT = sorted((REPO / "tests" / "golden" / "expected").glob("*.txt"))

CLAIMS = [Claim(**claim) for claim in WIRE_CLAIMS]
"""The three hand-built claims from test_cli: one VERIFIED on the sample
project, one CONTRADICTED (the planted lie), one UNVERIFIED (README)."""


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture(autouse=True)
def _offline(monkeypatch):
    monkeypatch.delenv(KEY_ENV, raising=False)


@pytest.fixture
def planted(tmp_path: Path) -> Path:
    root, _, _ = sample_project(tmp_path)
    return root


def judged(root: Path, claims: list[Claim] = CLAIMS) -> Run:
    """A `Run` the verifier built from hand-written claims: no proposer anywhere."""
    inputs = load(root)
    results = verify(claims, inputs.state, root, None)
    proposed = Proposed(claims=claims, pruned=[], rejected=[])
    return Run(inputs=inputs, proposed=proposed, report=build(results, inputs), warnings=())


def paid(run: Run) -> Run:
    """`run` as a full run that called the model: the proposal names one."""
    return replace(run, proposed=run.proposed.model_copy(update={"model": "vendor/some-model"}))


def never(*args, **kwargs):
    raise AssertionError("the model must not be called here")


def tree(root: Path) -> dict[str, tuple[int, int]]:
    return {
        str(path.relative_to(root)): (path.stat().st_size, path.stat().st_mtime_ns)
        for path in root.rglob("*")
        if path.is_file() and "__pycache__" not in path.parts
    }


# --- the session: rules without a terminal ----------------------------------------


BALANCED = Consent(mode="balanced")
"""The mode most of these tests assume: a save starts a free check. Manual --
the default for a folder never set up -- starts nothing, and has its own tests."""


def session(**overrides) -> Session:
    return Session(**{"root": Path("."), "run_tests": False, "consent": BALANCED, **overrides})


def showing(s: Session, screen: str) -> Session:
    """`s` on `screen` -- a tab of Phases, History or Settings, `tree` for
    Files, or a pane by its id -- through the session's own transitions."""
    if screen == "tree":
        s.on_open("files")
    elif screen in TAB_IDS:
        s.on_tab(screen)
    elif screen in samt.watch.tab_ids("history"):
        s.on_pane_tab("history", screen)
    elif screen in samt.watch.tab_ids("settings"):
        s.on_pane_tab("settings", screen)
    else:
        s.on_open(screen)
    assert s.screen == screen
    return s


def test_a_change_while_idle_starts_a_look():
    s = session()
    assert s.on_change() is Tier.LOOK
    assert s.changes == 1 and s.changed_at is not None


def test_a_change_while_busy_marks_dirty_and_starts_nothing():
    s = session()
    s.on_started(Tier.CHECK)
    assert s.on_change() is None
    assert s.dirty


def test_n_changes_during_a_check_collapse_to_one_look_after():
    s = session()
    s.on_started(Tier.CHECK)
    for _ in range(5):
        s.on_change()
    assert s.after(Tier.CHECK) is Tier.LOOK
    assert s.busy is None and not s.dirty
    assert s.after(Tier.LOOK) is None


def test_shift_c_while_busy_is_ignored_and_says_so():
    s = session()
    s.on_started(Tier.LOOK)
    assert s.on_check_requested() is None
    assert "busy" in (s.note or "") and "press shift+c again" in s.note
    assert not s.dirty and not s.run_pending


def test_shift_c_while_idle_is_one_check():
    assert session().on_check_requested() is Tier.CHECK


def test_the_launch_check_fires_once_after_the_first_look():
    s = session(run_pending=True)
    s.on_started(Tier.LOOK)
    assert s.after(Tier.LOOK) is Tier.CHECK
    s.on_started(Tier.CHECK)
    assert s.after(Tier.CHECK) is None


def test_a_full_run_counts_and_clears_the_stale_goal_flag(planted: Path):
    s = session(goal_changed=True, note="old", problem="old")
    s.on_check_done(judged(planted), datetime(2026, 8, 31, 14, 2))
    assert s.runs == 1 and s.run_at == datetime(2026, 8, 31, 14, 2)
    assert not s.goal_changed and s.note is None and s.problem is None
    assert s.inputs == s.run.inputs


def test_a_look_with_a_second_look_replaces_the_report(planted: Path):
    s = session()
    first = judged(planted)
    s.on_check_done(first)
    at = datetime(2026, 8, 31, 14, 31)
    again = judged(planted)
    s.on_look_done(Looked(at, first.inputs, None, None, True, again, False))
    assert s.run is again and s.rechecked_at == at and s.behind


def test_a_problem_keeps_the_last_report_and_shows_it(planted: Path):
    s = session()
    run = judged(planted)
    s.on_check_done(run)
    s.on_look_done(Looked(datetime.now(), None, "FINAL_RESULT.md is missing", None, False, None, False))
    assert s.run is run
    assert "FINAL_RESULT.md is missing" in "\n".join(alerts(s))


def test_an_outcome_is_a_note_and_a_bug_is_kept_for_stderr():
    s = session()
    s.on_error(Tier.CHECK, ProposerError("no credentials"))
    assert s.note == "check: no credentials" and s.crashes == []
    s.on_error(Tier.LOOK, RuntimeError("boom"))
    assert len(s.crashes) == 1 and "boom" in s.crashes[0]
    assert "bug" in s.note


# --- check: the free tier, on a real project ---------------------------------------


def test_before_any_check_a_look_reads_the_goal_and_the_verifier_never_looks_again(planted: Path):
    checked = look(View(None, None, None), planted, run_tests=False, timeout=5, recheck=never)
    assert checked.problem is None and checked.run is None and not checked.goal_changed
    assert [p.title.split()[-1] for p in checked.inputs.phases] == ["model", "Report"]
    assert checked.snapshot is not None and checked.behind is False


def test_after_a_run_the_verifier_looks_again_and_the_disk_decides(planted: Path, monkeypatch):
    monkeypatch.setattr(samt.cli, "propose", never)
    run = judged(planted)
    assert run.report.contradicted == 1

    write(planted, PLANTED, "def render():\n    pass\n")
    checked = look(View(run, run.inputs, None), planted, run_tests=False, timeout=5)
    assert checked.run is not None
    assert checked.run.report.contradicted == 0 and checked.run.report.verified == 2
    assert checked.run.proposed is run.proposed  # the same claims, judged again

    (planted / PLANTED).unlink()
    checked = look(View(checked.run, checked.inputs, checked.snapshot), planted, run_tests=False, timeout=5)
    assert checked.run.report.contradicted == 1


def test_nothing_observable_changed_means_no_second_look(planted: Path):
    run = judged(planted)
    view = View(run, load(planted), take(planted))
    checked = look(view, planted, run_tests=False, timeout=5, recheck=never)
    assert checked.run is None and not checked.goal_changed


def test_a_goal_change_marks_the_verdicts_stale_and_skips_the_second_look(planted: Path):
    run = judged(planted)
    goal = (planted / "FINAL_RESULT.md").read_text(encoding="utf-8")
    write(planted, "FINAL_RESULT.md", goal.replace("defines def render", "defines def draw"))
    checked = look(View(run, run.inputs, take(planted)), planted, run_tests=False, timeout=5, recheck=never)
    assert checked.goal_changed and checked.run is None
    assert checked.inputs.phases != run.inputs.phases


def test_a_done_line_added_since_the_proposal_is_judged_without_a_model(planted: Path, monkeypatch):
    monkeypatch.setattr(samt.cli, "propose", never)
    run = judged(planted)
    state = (planted / PROJECT_STATE).read_text(encoding="utf-8")
    write(planted, PROJECT_STATE, state.replace("## Done\n", "## Done\n- README.md documents the report command\n"))
    checked = look(View(run, run.inputs, take(planted)), planted, run_tests=False, timeout=5)
    assert checked.run.report.contradicted == 2  # README's claim now has an accuser


def test_an_unreadable_input_is_a_problem_not_an_exception(planted: Path):
    (planted / "FINAL_RESULT.md").unlink()
    checked = look(View(None, None, None), planted, run_tests=False, timeout=5, recheck=never)
    assert checked.inputs is None and "FINAL_RESULT.md" in checked.problem


def test_a_look_asks_how_far_head_moved_and_the_header_relays_it(planted: Path):
    # History's word, asked through the CLI on every free check and shown as
    # the window's own line: a reminder, with no verdict word on it, gone the
    # moment a full run makes this session the last one.
    line = "3 commits since the last full run (a1b2c3d)"
    checked = look(
        View(None, None, None), planted, run_tests=False, timeout=5, recheck=never, staleness=lambda root: line
    )
    assert checked.moved == line
    s = session(root=planted)
    assert not any(line in each for each in home_lines(s))
    s.on_look_done(checked)
    # Home's status: under the checks' row, beneath what the checks say.
    checks = dict(home_status(home_facts(s)))["Checks"]
    assert checks == ("not checked yet", line)
    assert styles_at(line, 0) == [SECONDARY]
    assert styles_at("HEAD moved since the last full run (a1b2c3d -> d4e5f6a)", 0) == [SECONDARY]
    assert not any(verdict.value in line for verdict in Verdict)
    s.on_check_done(judged(planted), datetime(2026, 8, 31, 14, 2))
    assert not any(line in each for each in home_lines(s))


def test_a_plain_folder_has_no_staleness_line(planted: Path):
    checked = look(View(None, None, None), planted, run_tests=False, timeout=5, recheck=never)
    assert checked.moved is None


# --- the watcher -------------------------------------------------------------------


class FakeObserver:
    def __init__(self, fail: Exception | None = None) -> None:
        self.scheduled: list[tuple] = []
        self.started = self.stopped = False
        self.joined: float | None = None
        self.fail = fail

    def schedule(self, handler, path, *, recursive=False, event_filter=None):
        self.scheduled.append((handler, path, recursive, event_filter))

    def start(self):
        if self.fail is not None:
            raise self.fail
        self.started = True

    def stop(self):
        self.stopped = True

    def join(self, timeout=None):
        self.joined = timeout


class Event:
    def __init__(self, src_path, event_type="modified", is_directory=False, dest_path=""):
        self.src_path = str(src_path)
        self.event_type = event_type
        self.is_directory = is_directory
        self.dest_path = str(dest_path) if dest_path else ""


def watching(root: Path, notify=lambda: None) -> tuple[Watcher, FakeObserver]:
    observer = FakeObserver()
    return Watcher(root, notify, observer_factory=lambda: observer), observer


@pytest.mark.parametrize(
    "path, expected",
    [
        (".git/HEAD", False),
        (".git/refs/heads/main", False),
        (".venv/Lib/site-packages/x.py", False),
        # The window's own history entry must not wake the window that wrote it.
        (".samt/history/20260906T140322Z.json", False),
        (".samt/.gitignore", False),
        ("node_modules/a/b.js", False),
        ("src/app/node_modules/x.js", False),
        ("PROJECT_STATE.md", True),
        ("FINAL_RESULT.md", True),
        ("src/app/models.py", True),
        ("build", True),  # a *file* named like a skipped directory
    ],
)
def test_relevant_follows_the_snapshots_skip_list(tmp_path: Path, path: str, expected: bool):
    assert relevant(tmp_path, str(tmp_path / path)) is expected


def test_the_schedule_is_one_recursive_watch_filtered_to_file_events(tmp_path: Path):
    watcher, observer = watching(tmp_path)
    assert watcher.start() is None
    (handler, path, recursive, event_filter), = observer.scheduled
    assert path == str(tmp_path.resolve()) and recursive is True
    assert event_filter == FILE_EVENTS
    assert observer.started


def test_events_under_skipped_directories_and_directory_events_never_notify(tmp_path: Path):
    calls = []
    watcher, observer = watching(tmp_path, lambda: calls.append(1))
    watcher.start()
    handler = observer.scheduled[0][0]
    root = tmp_path.resolve()
    handler.on_any_event(Event(root / ".git" / "index", "created"))
    handler.on_any_event(Event(root / ".venv" / "x.py", "created"))
    handler.on_any_event(Event(root / "src", "modified", is_directory=True))
    assert calls == []
    handler.on_any_event(Event(root / "src" / "app" / "models.py", "created"))
    handler.on_any_event(Event(root / PROJECT_STATE, "deleted"))
    handler.on_any_event(Event(root / ".git" / "x", "moved", dest_path=root / "README.md"))
    assert calls == [1, 1, 1]


def test_a_modified_event_with_the_same_mtime_is_an_echo(tmp_path: Path):
    path = tmp_path / "a.py"
    path.write_text("x", encoding="utf-8")
    guard = EchoGuard()
    assert guard.changed(str(path), "modified")
    assert not guard.changed(str(path), "modified")  # our own read, or a second event
    os.utime(path, ns=(path.stat().st_atime_ns, path.stat().st_mtime_ns + 1_000_000))
    assert guard.changed(str(path), "modified")
    assert guard.changed(str(path), "created")  # never an echo
    assert guard.changed(str(tmp_path / "gone.py"), "modified")  # vanished: a change


def test_a_watcher_that_cannot_start_is_a_note(tmp_path: Path):
    observer = FakeObserver(fail=OSError(28, "inotify watch limit reached"))
    watcher = Watcher(tmp_path, lambda: None, observer_factory=lambda: observer)
    note = watcher.start()
    assert note is not None and "not watching" in note and "inotify" in note and "shift+l looks again" in note
    watcher.stop()  # nothing started, nothing to join
    assert not observer.stopped


def test_stop_stops_and_joins_with_a_timeout(tmp_path: Path):
    watcher, observer = watching(tmp_path)
    watcher.start()
    watcher.stop()
    watcher.stop()
    assert observer.stopped and observer.joined == 2


def test_a_notification_before_the_app_runs_is_swallowed(planted: Path):
    app = WatchApp(planted, run_tests=False, timeout=5, watcher_factory=lambda r, n: watching(r, n)[0], pick=answering)
    app._changed_from_thread()  # the loop does not exist yet: RuntimeError inside, nothing outside


# --- lines to text -------------------------------------------------------------------


@pytest.mark.parametrize("expected", GOLDEN_TEXT, ids=lambda path: path.stem)
def test_paint_preserves_every_golden_line_verbatim(expected: Path):
    for line in expected.read_text(encoding="utf-8").splitlines():
        assert paint(line).plain == line


def test_paint_parses_no_markup_in_user_text():
    line = "  2.1 [met] the [bold]title[/bold] has [brackets] and [/]"
    assert paint(line).plain == line


def test_the_contradicted_style_survives_a_monochrome_terminal():
    styles = {str(span.style) for span in paint(HEADLINE).spans}
    assert any("reverse" in style and "bold" in style for style in styles)
    verified_styles = {str(span.style) for span in paint("        VERIFIED      x").spans}
    unverified_styles = {str(span.style) for span in paint("        UNVERIFIED    x").spans}
    assert BRIGHT in "".join(verified_styles) and BRIGHT not in "".join(unverified_styles)


def styles_at(line: str, at: int) -> list[str]:
    """The styles covering the character at `at` — what the eye sees there."""
    return [str(span.style) for span in paint(line).spans if span.start <= at < span.end]


def test_a_verdict_named_in_a_criterion_is_prose_not_a_verdict():
    # This repo's own goal file says CONTRADICTED inside its criteria. Painting
    # those would be the window claiming a verdict the verifier never issued.
    mentions = [line for line in goal_lines(load(REPO).phases) if "CONTRADICTED" in line]
    assert len(mentions) >= 3, "this repo's goal file no longer exercises the case"
    for line in mentions:
        assert styles_at(line, line.index("CONTRADICTED")) == []


def test_a_criterion_that_mentions_a_verdict_keeps_its_tag_painted_and_its_text_plain():
    line = "  3.1 [NOT met] the planted false claim is reported as CONTRADICTED"
    assert styles_at(line, line.index("[NOT met]")) == [f"bold {PRIMARY}"]
    assert styles_at(line, line.index("CONTRADICTED")) == []


def test_every_verdict_is_painted_in_the_claim_column_and_nowhere_else_on_the_line():
    for verdict in Verdict:
        # The column report.py prints a claim's verdict in, with a statement
        # beside it that happens to name a verdict of its own.
        line = f"        {verdict.value:<12}  a claim about CONTRADICTED handling"
        assert styles_at(line, line.index(verdict.value)), line
        assert styles_at(line, line.rindex("CONTRADICTED")) == []
        assert styles_at(line, 0) == []  # the indent is an anchor, not a highlight


def test_the_summary_count_and_the_banner_are_still_painted():
    summary = "Verified 12   Unverified 3   CONTRADICTED 1"
    assert styles_at(summary, summary.index("CONTRADICTED"))
    assert styles_at(HEADLINE, HEADLINE.index("CONTRADICTED"))


def test_the_criteria_line_is_painted_like_the_other_header_labels():
    line = "Criteria: 36 of 41 met   1 not met   4 unexamined"
    assert styles_at(line, 0) == styles_at("Guards: 1 hold", 0) != []
    assert paint(line).plain == line


def test_the_golden_reports_paint_the_verdicts_report_py_actually_printed():
    # The anchors are positions in report.py's output; these pin them against
    # the real thing, so a spacing change there cannot silently unpaint them.
    columns = summaries = 0
    for expected in GOLDEN_TEXT:
        for line in expected.read_text(encoding="utf-8").splitlines():
            for verdict in Verdict:
                if line.startswith(f"        {verdict.value}"):
                    painted_as = styles_at(line, 8)
                    assert painted_as, line
                    assert ("reverse" in painted_as[0]) is (verdict is Verdict.CONTRADICTED)
                    columns += 1
            if line.startswith("Verified ") and "CONTRADICTED" in line:
                assert styles_at(line, line.index("CONTRADICTED")), line
                summaries += 1
    assert columns and summaries


def test_goal_lines_carry_no_tag_and_the_reports_numbering(planted: Path):
    inputs = load(planted)
    lines = goal_lines(inputs.phases)
    assert lines == [
        "Phase 1 -- Data model",
        "  1.1 src/app/models.py defines class Claim with a check method",
        "",
        "Phase 2 -- Report",
        "  2.1 src/app/report.py exists and defines def render",
        "  2.2 README.md documents the report command",
    ]
    assert not any("[" in line for line in lines)


def test_the_body_is_report_py_lines_and_nothing_else(planted: Path):
    s = session(root=planted)
    s.inputs = load(planted)
    assert body(s) == goal_lines(s.inputs.phases)
    run = judged(planted)
    s.on_check_done(run)
    expected: list[str] = []
    for phase in run.report.phases:
        if expected:
            expected.append("")
        # Each failed check's wording once under its claim (2026-11-21).
        expected.extend(phase_lines(phase, current=phase.number == run.report.current_phase, once=True))
    assert body(s) == expected
    # The headline first, the `!` bars that frame it on paper left out, every
    # other line as report.py printed it.
    assert banner(s)[0] == HEADLINE and "> src/app/report.py" in "\n".join(banner(s))
    from samt.report import BANNER, contradiction_lines

    assert banner(s) == [line for line in contradiction_lines(run.report.contradictions, once=True) if line != BANNER]


def test_the_header_states_the_cost_before_and_after_a_run(planted: Path):
    s = session(root=planted)
    # The header line: the wordmark and the project, and on its right the
    # phase-of-N, the runs and the times; nothing under it when nothing is wrong.
    assert header(s) == f"samt watch  {planted.name}"
    assert header_right(s) == ["", "files read --:--:--"] and alerts(s) == []
    # Home before a check: not checked yet, and the check priced in Start here.
    assert dict(home_status(home_facts(s)))["Checks"] == ("not checked yet",)
    assert "check the project against the goal (1 model call)" in "\n".join(home_lines(s))
    s.on_check_done(judged(planted), datetime(2026, 8, 31, 14, 2))
    assert header_right(s) == ["phase 2 of 2", "1 check this session (0 model calls)", "checked 14:02:00"]
    assert dict(home_status(home_facts(s)))["Checks"][1] == "checked 14:02:00"
    # The report's own header lines are the summary's, at the top of the body.
    assert "Verified 1   Unverified 1   CONTRADICTED 1" in "\n".join(summary(s))
    assert not any("Verified" in line for line in [header(s), *header_right(s), *home_lines(s)])
    s.on_look_done(Looked(datetime(2026, 8, 31, 14, 31), s.inputs, None, None, True, judged(planted), False))
    assert header_right(s)[3] == "verifier looked again 14:31:00"
    assert dict(home_status(home_facts(s)))["Checks"][1] == "checked 14:02:00; verifier looked again 14:31:00"
    assert dict(home_status(home_facts(s)))["State file"] == ("PROJECT_STATE.md behind the disk",)
    # A reminder, not an alarm: the secondary tone, plain.
    stale = "PROJECT_STATE.md behind the disk -- samt sync --write"
    assert styles_at(stale, 0) == [SECONDARY]
    s.goal_changed = True
    assert alerts(s)[0].startswith("goal changed since the last run")
    s.chat_calls = 2
    assert header_right(s)[-1] == "2 chat model calls"


def test_status_names_the_watcher_the_busy_tier_and_the_run_tests_price(planted: Path):
    s = session(run_tests=True)
    s.watching = "not watching (x); shift+l looks again by hand"
    s.on_started(Tier.CHECK)
    # Running comes first; the watcher's failure is said once nothing runs.
    assert status(s)[0] == "Checking (1 model call)"
    s.after(Tier.CHECK)
    s.busy = None
    assert "not watching" in status(s)[0]
    # The free tier says what it does, never "check": the files read before
    # a check exists, the verifier looking again after.
    s.on_started(Tier.LOOK)
    assert status(s)[0] == "Reading the files"
    s.run = judged(planted)
    assert status(s)[0] == "Looking again · reading the files"


# --- the app, headless -------------------------------------------------------------


@pytest.fixture(autouse=True)
def _idle_after_a_shorter_sleep(monkeypatch):
    """`pilot.press` and `pilot.pause` wait for Textual's idle test, which sleeps
    20 ms and asks whether the process did any work meanwhile -- up to four times
    a key, and on Windows each sleep is two ticks of a 15.6 ms clock. What they
    wait for is not touched: `Pilot._wait_for_screen` still sees every queued
    message handled, and the idle test still reads the CPU clock. Only its sleep
    is shorter. A test that waits on a worker says so (`settle`, `reached`)."""
    monkeypatch.setattr("textual._wait.SLEEP_GRANULARITY", 0.002)


@pytest.fixture(autouse=True)
def _questions_take_enter_at_once(monkeypatch):
    """A question's field takes no Enter in its first `QUESTION_SETTLE`
    seconds; a pilot answers within milliseconds of `reached`, so the suite
    answers with the settle at zero, and the tests of the settle set it back
    (`settled`)."""
    monkeypatch.setattr("samt.watch.QUESTION_SETTLE", 0.0)


MADE: list[WatchApp] = []
"""Every window a test made (`make_app`), for the walk of the doors."""

DOOR_NAMED = re.compile(
    r"\bsamt (?:"
    + "|".join(re.escape(command[len("samt "):]) for command in samt.watch.DOORS)
    + r")(?![\w'-])(?! -)(?!:)(?! asks again)(?! now\?)(?! on \d)"
)
"""A command the window has a door for (`watch.DOORS`), named as the next
command to run -- not a mention of it: its own title (`samt setup: five
questions`, `samt hooks --install: what it would write`), `samt setup's
answers`, `samt setup asks again`, init's `Run samt setup now?` (it runs
there), `chosen at samt setup on <date>`, nor another command
(`samt setup --show`)."""


def doors_named(app: WatchApp) -> list[str]:
    """Every line the window drew, or would draw on its panes, that names a
    command it has a door for (item 9 of the plan):
    each conversation's lines -- its first, the command as typed, is not
    among them -- and what is kept beneath them; Home, the Agents and Next panes; every tab
    read; the alerts, the status line and the mode. The MCP line on the
    Hooks tab names `samt mcp`, another program's to start."""
    session = app.session
    drawn: list[str] = []
    for talked in session.talks.values():
        drawn += [*talked.lines, talked.partial, talked.asking or ""]
        drawn += [line for fold in talked.folds.values() for line in fold]
    for pane in ("home", "agents", "next"):
        try:
            drawn += samt.watch.pane_lines(session, pane)
        except Exception:
            pass
    for tab, read in session.read.items():
        if isinstance(read, (list, tuple)):
            drawn += [line for line in read if isinstance(line, str)]
    drawn += samt.watch.alerts(session) + status(session) + [mode_words(session)] + samt.watch.check_notes(session)
    return [line for line in drawn if DOOR_NAMED.search(line)]


@pytest.fixture(autouse=True)
def _no_door_named_in_the_window():
    """The walk of item 9: after every test, no window it made named a
    command it has a door for -- the window says the place that runs it."""
    MADE.clear()
    yield
    named = [line for app in MADE for line in doors_named(app)]
    MADE.clear()
    assert not named, named


def answering(typed: str, **kwargs) -> Pick:
    """A pick that always says `answer` and makes no call."""
    return Pick(action="answer")


def make_app(root: Path, full_run=None, **overrides):
    calls: list[Path] = []
    observer = FakeObserver()

    def fake_run(root_, *, run_tests, timeout, warn, tell=None, went=None):
        calls.append(root_)
        return judged(root_)

    factory = overrides.pop(
        "watcher_factory", lambda r, n: Watcher(r, n, observer_factory=lambda: observer)
    )
    consent = overrides.pop("consent", BALANCED)
    # The chat's pick (item 5 of the plan) answers `answer`
    # with no call unless a test hands in its own: no window test reaches a
    # provider through it, and every turn is today's.
    overrides.setdefault("pick", answering)
    # On disk too, where the window re-reads it before every automatic action;
    # `saved=False` is a folder never set up, with no entry at all.
    from samt.trust import save

    if overrides.pop("saved", True):
        save(root, consent)
    app = WatchApp(
        root,
        run_tests=overrides.pop("run_tests", False),
        timeout=5,
        debounce=0.01,
        full_run=full_run or fake_run,
        watcher_factory=factory,
        consent=consent,
        **overrides,
    )
    # Every finished worker passes through `Session.after` once -- succeeded,
    # failed or cancelled -- after its outcome is handled; `finished` counts them.
    app.finished = []
    after = app.session.after

    def counted(tier: Tier) -> Tier | None:
        app.finished.append(tier)
        return after(tier)

    app.session.after = counted
    MADE.append(app)
    return app, calls, observer


SETTLE_TIMEOUT = 30.0
"""How long `settle` waits before it fails. Everything awaited here takes well
under a second; thirty is for a loaded CI runner, and a hang ends in a message
instead of a stuck job."""


def finished(app, tier: Tier) -> int:
    """How many `tier` workers the window has finished with: the outcome
    handled, and whatever follows it started."""
    return app.finished.count(tier)


def quiet(app) -> bool:
    """Nothing in flight and no change waiting out its quiet period. `busy`
    clears in the handler that also starts what follows, so it is None only
    once a whole chain -- the check, then the run it queued -- is handled."""
    return app.session.busy is None and app._debounce is None


def only_quiet() -> bool:
    """For an assertion that nothing started, where nothing would show the
    cause had landed: the window quiet is the whole condition."""
    return True


def _breakpoint(edges: list[tuple[int, str]], cells: int) -> str:
    return [name for edge, name in edges if cells >= edge][-1]


def resized(app, width: int, height: int) -> bool:
    """The screen has taken the size `pilot.resize_terminal` asked for.

    The app gets the resize at once, but hands it to the screen only from a
    1/120 s timer, and the screen sets its breakpoint classes and lays itself
    out only then: one `pilot.pause` can come back first. On Windows CI under
    Python 3.12 the sidebar test read `-wide -tall` after a resize to 80x30.
    `settle` on this after every resize."""
    screen = app.screen
    return (
        screen.size == (width, height)
        and screen.has_class(_breakpoint(WatchApp.HORIZONTAL_BREAKPOINTS, width))
        and screen.has_class(_breakpoint(WatchApp.VERTICAL_BREAKPOINTS, height))
    )


async def settle(app, pilot, until, *, timeout: float = SETTLE_TIMEOUT) -> None:
    """Wait until `until()` holds and the window is quiet; past `timeout`,
    fail with what was awaited and what the window held.

    `until` is what the next assertion reads, never a number of pauses.
    Textual's idle test compares CPU time with wall time, and on Windows
    `process_time` moves in 15.6 ms steps, so a busy loop can pass for an
    idle one: two tests here failed on Windows CI reading state the window
    had not handled yet. An assertion that something did not happen waits for
    what would have caused it -- the check finished, the change counted."""
    await _wait(app, pilot, until, quiet_too=True, timeout=timeout)


async def reached(app, pilot, until, *, timeout: float = SETTLE_TIMEOUT) -> None:
    """`settle` for a state held while a worker is in flight: `until()` alone."""
    await _wait(app, pilot, until, quiet_too=False, timeout=timeout)


async def _wait(app, pilot, until, *, quiet_too: bool, timeout: float) -> None:
    # A plain sleep between looks: `pilot.pause` refreshes the screen each
    # time, and that work on the loop's thread slowed the check's own thread
    # sevenfold. One pause at the end lays the screen out for the assertions,
    # and the condition is asked again after it: the loop ran meanwhile, and a
    # blink can have turned the cursor off.
    deadline = time.monotonic() + timeout
    error: Exception | None = None
    holds = lambda: (quiet(app) or not quiet_too) and until()  # noqa: E731
    while True:
        try:
            if holds():
                await pilot.pause()
                if holds():
                    return
        except Exception as exc:  # read before it exists: not there yet
            error = exc
        if time.monotonic() >= deadline:
            break
        await asyncio.sleep(0.01)
    try:
        awaited = inspect.getsource(until).strip()
    except (OSError, TypeError):
        awaited = repr(until)
    s = app.session
    pytest.fail(
        f"waited {timeout:g}s for: {awaited}\n"
        f"  quiet {quiet(app)} (busy {s.busy}, change pending {app._debounce is not None}),"
        f" finished {[tier.value for tier in app.finished]}\n"
        f"  runs {s.runs}, looked_at {s.looked_at}, changes {s.changes},"
        f" chat_pending {s.chat_pending!r}, mode {s.consent.mode}\n"
        f"  note {s.note!r}, notes {s.notes}\n"
        f"  crashes {[crash.strip().splitlines()[-1] for crash in s.crashes]}"
        + (f"\n  last error reading it: {error!r}" if error else ""),
        pytrace=False,
    )


def drawn_hints(app, **flags) -> str:
    """The keys as the window draws them: one row, fitted to its pane's
    width (item 15 of the plan); without `flags`,
    those of where focus is, the highlighted row's words among them."""
    if not flags:
        flags = dict(
            menu=app._menu_focused(),
            answering=app._answering(),
            counting=app._counting(),
            working=app._working(),
            asking=app._asking(),
            enter=app._enter_words(),
        )
    return hints(app.session, width=samt.watch.pane_width(app.size.width), **flags)


def shown(app, selector: str) -> str:
    """A Static's text; a Rich renderable (Home's status grid) rendered wide
    enough that no line wraps, its rows' trailing padding trimmed."""
    content = app.query_one(selector, Static).content
    if hasattr(content, "plain"):
        return content.plain
    if isinstance(content, str):
        return content
    console = Console(width=400, file=io.StringIO(), force_terminal=False, legacy_windows=False)
    with console.capture() as captured:
        console.print(content)
    return "\n".join(line.rstrip() for line in captured.get().splitlines())


OUTLINE_INDENT = {"phase": 0, "criterion": 2, "claim": 8, "detail": 22}
"""What `report.py` indents each kind of line by; the outline's tree carries
it as depth, so a test puts it back to compare with `body`."""


def outline_nodes(app, visible_only: bool = False):
    """The report outline's nodes in order; with `visible_only`, the ones a
    reader can see (nothing under a folded node)."""
    widget = app.query_one("#lines", Outline)
    found = []

    def walk(node) -> None:
        for child in node.children:
            found.append(child)
            if child.is_expanded or not visible_only:
                walk(child)

    walk(widget.root)
    return found


def body_shown(app, visible_only: bool = False) -> str:
    """The outline as the lines `report.py` printed: each node's label with
    its indentation restored from its kind, a blank line between phases."""
    lines: list[str] = []
    for node in outline_nodes(app, visible_only):
        kind = node.data[0]
        if kind == "phase" and lines:
            lines.append("")
        lines.append(" " * OUTLINE_INDENT[kind] + node.label.plain)
    return "\n".join(lines)


@pytest.mark.anyio
async def test_launch_shows_the_goal_as_written_and_calls_nothing(planted: Path):
    app, calls, _ = make_app(planted)
    async with app.run_test(size=(60, 16)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        assert app.session.pane == "home" and app.query_one("#sidebar").has_focus
        assert "not checked yet" in shown(app, "#home")
        assert "Phase 2 -- Report" in body_shown(app) and "[" not in body_shown(app)
        assert not app.query_one("#banner").has_class("-shown")
    assert calls == [] and app.session.runs == 0


@pytest.mark.anyio
async def test_shift_c_checks_once_and_the_screen_shouts_the_lie(planted: Path):
    app, calls, _ = make_app(planted)
    async with app.run_test(size=(60, 16)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("C")
        await settle(app, pilot, lambda: app.session.runs == 1)
        assert calls == [planted] and app.session.runs == 1
        assert "1 check this session (0 model calls)" in shown(app, "#right")
        assert app.query_one("#banner").has_class("-shown")
        assert HEADLINE in shown(app, "#banner") and "src/app/report.py does not exist" in shown(app, "#banner")
        assert "2.1 [NOT met]" in body_shown(app) and "CONTRADICTED" in body_shown(app)


@pytest.mark.anyio
async def test_the_run_flag_runs_once_at_launch(planted: Path):
    app, calls, _ = make_app(planted, run_at_launch=True)
    async with app.run_test(size=(60, 16)) as pilot:
        await settle(app, pilot, lambda: app.session.runs == 1)
    assert calls == [planted] and app.session.runs == 1 and not app.session.run_pending


@pytest.mark.anyio
async def test_shift_c_while_a_check_is_in_flight_starts_no_second_check(planted: Path):
    gate = threading.Event()
    calls: list[Path] = []

    def slow_run(root, *, run_tests, timeout, warn, tell=None, went=None):
        calls.append(root)
        gate.wait(5)
        return judged(root)

    app, _, _ = make_app(planted, full_run=slow_run)
    async with app.run_test(size=(60, 16)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("C")
        await reached(app, pilot, lambda: calls == [planted])
        await pilot.press("C")
        await reached(app, pilot, lambda: "busy" in shown(app, "#alerts"))
        assert app.session.busy is Tier.CHECK and "busy" in shown(app, "#alerts")
        gate.set()
        await settle(app, pilot, lambda: app.session.runs == 1)
    assert calls == [planted] and app.session.runs == 1


@pytest.mark.anyio
async def test_file_changes_look_again_and_never_call_the_model(planted: Path, monkeypatch):
    checks: list[View] = []
    real_look = samt.watch.look

    def counting_look(view, root, **kwargs):
        checks.append(view)
        return real_look(view, root, **kwargs)

    monkeypatch.setattr(samt.watch, "look", counting_look)
    app, calls, _ = make_app(planted)
    async with app.run_test(size=(60, 16)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        assert len(checks) == 1  # the one at launch
        for _ in range(5):
            app._changed()
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 2)
        assert len(checks) == 2  # five events, one quiet period, one check
        assert app.session.changes == 0 and app.session.changed_at is not None
    assert calls == [] and app.session.runs == 0


@pytest.mark.anyio
async def test_changes_during_a_check_collapse_into_one_look_after_it(planted: Path, monkeypatch):
    checks: list[View] = []
    real_look = samt.watch.look
    monkeypatch.setattr(samt.watch, "look", lambda v, r, **k: (checks.append(v), real_look(v, r, **k))[1])
    gate = threading.Event()

    def slow_run(root, *, run_tests, timeout, warn, tell=None, went=None):
        gate.wait(5)
        return judged(root)

    app, _, _ = make_app(planted, full_run=slow_run)
    async with app.run_test(size=(60, 16)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("C")
        await reached(app, pilot, lambda: app.session.busy is Tier.CHECK)
        for _ in range(3):
            app._changed()
        await reached(app, pilot, lambda: app.session.dirty)
        assert app.session.dirty and len(checks) == 1
        gate.set()
        await settle(app, pilot, lambda: app.session.runs == 1 and finished(app, Tier.LOOK) == 2)
    assert len(checks) == 2 and app.session.runs == 1 and not app.session.dirty


@pytest.mark.anyio
async def test_a_change_after_a_run_makes_the_verifier_look_again(planted: Path, monkeypatch):
    monkeypatch.setattr(samt.cli, "propose", never)
    app, calls, _ = make_app(planted)
    async with app.run_test(size=(60, 16)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("C")
        await settle(app, pilot, lambda: app.session.runs == 1)
        assert app.session.report.contradicted == 1
        write(planted, PLANTED, "def render():\n    pass\n")
        app._changed()
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 2)
        assert app.session.report.contradicted == 0
        assert not app.query_one("#banner").has_class("-shown")
        assert "verifier looked again" in shown(app, "#right")
    assert calls == [planted]  # still the one model call


@pytest.mark.anyio
async def test_a_provider_failure_is_a_note_and_the_window_keeps_working(planted: Path):
    def failing(root, *, run_tests, timeout, warn, tell=None, went=None):
        raise ProposerError("no credentials: set OPENROUTER_API_KEY")

    app, _, _ = make_app(planted, full_run=failing)
    async with app.run_test(size=(60, 16)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("C")
        await settle(app, pilot, lambda: finished(app, Tier.CHECK) == 1)
        assert app.session.run is None and app.session.busy is None
        assert "no credentials" in shown(app, "#alerts")
        before = app.session.looked_at
        await pilot.press("L")
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 2)
        assert app.session.looked_at != before
    assert app.session.crashes == []


@pytest.mark.anyio
async def test_a_run_that_failed_records_nothing(planted: Path):
    # There is no report to record, and half a run is not a run.
    def failing(root, *, run_tests, timeout, warn, tell=None, went=None):
        raise ProposerError("no credentials: set OPENROUTER_API_KEY")

    app, _, _ = make_app(planted, full_run=failing)
    async with app.run_test(size=(60, 16)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("C")
        await settle(app, pilot, lambda: finished(app, Tier.CHECK) == 1)
    assert not (planted / ".samt").exists()


@pytest.mark.anyio
async def test_a_history_that_could_not_be_written_is_a_footer_note_not_an_outcome(planted: Path):
    def refuse(root, run, *, source, run_tests):
        return ("history not written: read-only file system",)

    app, calls, _ = make_app(planted, record=refuse)
    async with app.run_test(size=(60, 16)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("C")
        await settle(app, pilot, lambda: app.session.runs == 1)
        assert calls == [planted]
        assert app.session.run is not None  # the verdicts arrived regardless
        assert "history not written" in "\n".join(app.session.run.warnings)
        assert app.session.crashes == []


@pytest.mark.anyio
async def test_the_recorded_run_is_the_one_the_screen_is_showing(planted: Path):
    seen: list[tuple[str, bool]] = []

    def spy(root, run, *, source, run_tests):
        seen.append((source, run.report.contradicted > 0))
        return ()

    app, _, _ = make_app(planted, record=spy)
    async with app.run_test(size=(60, 16)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("C")
        await settle(app, pilot, lambda: app.session.runs == 1)
        app._changed()  # a free check must not record
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 2)
    assert seen == [("watch", True)]


@pytest.mark.anyio
async def test_a_bug_in_a_run_is_kept_for_stderr_and_does_not_end_the_session(planted: Path):
    def buggy(root, *, run_tests, timeout, warn, tell=None, went=None):
        raise RuntimeError("boom")

    app, _, _ = make_app(planted, full_run=buggy)
    async with app.run_test(size=(60, 16)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("C")
        await settle(app, pilot, lambda: finished(app, Tier.CHECK) == 1)
        assert "internal error" in shown(app, "#alerts")
        await pilot.press("L")
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 2)
        assert app.session.busy is None
    assert len(app.session.crashes) == 1 and "boom" in app.session.crashes[0]


@pytest.mark.anyio
async def test_a_watcher_that_cannot_start_leaves_shift_l_and_shift_c_working(planted: Path):
    failing = FakeObserver(fail=OSError(28, "inotify watch limit reached"))
    app, calls, _ = make_app(
        planted, watcher_factory=lambda r, n: Watcher(r, n, observer_factory=lambda: failing)
    )
    async with app.run_test(size=(60, 16)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        assert "not watching" in shown(app, "#status")
        await pilot.press("L")
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 2)
        await pilot.press("C")
        await settle(app, pilot, lambda: app.session.runs == 1)
    assert calls == [planted]


@pytest.mark.anyio
async def test_a_tiny_terminal_still_renders_and_takes_keys(planted: Path):
    app, calls, _ = make_app(planted)
    async with app.run_test(size=(40, 12)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.resize_terminal(20, 5)
        await settle(app, pilot, lambda: resized(app, 20, 5))
        await pilot.press("C")
        await settle(app, pilot, lambda: app.session.runs == 1)
        assert app.screen.has_class("-narrow")
        assert "samt watch" in shown(app, "#header")
        # The keys still reach the panes with the sidebar hidden.
        await pilot.press("P")
        await pilot.pause()
        assert app.session.pane == "phases"
        await pilot.resize_terminal(100, 30)
        await settle(app, pilot, lambda: resized(app, 100, 30))
        assert app.screen.has_class("-wide")
    assert calls == [planted]


@pytest.mark.anyio
async def test_q_stops_the_watcher_and_the_run_wrote_only_its_history_entry(planted: Path):
    # The window writes one thing and one thing only: the entry a completed full
    # run leaves behind, plus the file that keeps the directory out of git. The
    # check that follows adds nothing -- a second look is not a run.
    before = tree(planted)
    app, _, observer = make_app(planted)
    async with app.run_test(size=(60, 16)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("C")
        await settle(app, pilot, lambda: app.session.runs == 1)
        app._changed()
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 2)
        await pilot.press("Q")
        await pilot.pause()
    assert observer.stopped and observer.joined == 2
    after = tree(planted)
    assert {name: after[name] for name in before} == before  # nothing of the project touched
    added = {Path(name) for name in set(after) - set(before)}
    assert all(path.parts[0] == ".samt" for path in added)
    entries = [path for path in added if path.suffix == ".json"]
    assert len(entries) == 1 and entries[0].parts[:2] == (".samt", "history")
    assert {path.name for path in added} == {".gitignore", entries[0].name}


# --- the chat: one more worker kind, narrating only ---------------------------------


def test_a_question_while_idle_starts_a_chat_turn():
    s = session()
    assert s.on_ask("  where are we?  ") is Tier.CHAT
    assert s.chat_pending == "where are we?"
    assert s.transcript == (("you", "where are we?"),)


def test_an_empty_question_is_nothing():
    s = session()
    assert s.on_ask("   ") is None
    assert s.transcript == () and s.chat_pending is None


def test_a_question_while_busy_queues_and_is_answered_after_the_fresh_look(planted: Path):
    s = session(root=planted)
    s.on_started(Tier.CHECK)
    assert s.on_ask("is it honest?") is None and s.chat_pending == "is it honest?"
    s.on_change()  # a file changed during the run too
    s.on_check_done(judged(planted), at=datetime(2026, 1, 1, 14, 30, 0))
    assert s.after(Tier.CHECK) is Tier.LOOK  # the disk first
    s.on_started(Tier.LOOK)
    s.on_look_done(
        Looked(datetime(2026, 1, 1, 14, 31, 0), load(planted), None, None, False, None, False)
    )
    assert s.after(Tier.LOOK) is Tier.CHAT  # then the answer, against fresh verdicts
    s.on_started(Tier.CHAT)
    s.on_chat_done(Turn("is it honest?", "no", None, 1, ()))
    assert s.after(Tier.CHAT) is None
    assert s.chat_calls == 1 and s.chat_pending is None
    assert s.transcript[-1] == ("samt", "no")


def test_the_launch_run_outranks_a_queued_question():
    s = session(run_pending=True)
    s.on_started(Tier.LOOK)
    s.on_ask("well?")
    assert s.after(Tier.LOOK) is Tier.CHECK
    assert s.chat_pending == "well?"  # still queued, answered after


def test_a_second_question_while_one_is_pending_is_refused_with_a_line():
    s = session()
    s.on_started(Tier.CHECK)
    s.on_ask("one?")
    assert s.on_ask("two?") is None
    assert s.chat_pending == "one?"
    assert s.transcript[-1] == ("info", "one question at a time; wait for the answer")


def test_a_failed_turn_is_an_error_line_with_its_cost_counted():
    s = session()
    s.on_ask("q?")
    s.on_started(Tier.CHAT)
    s.on_chat_done(Turn("q?", None, "no key", 2, ()))
    assert s.transcript[-1] == ("error", "no key")
    assert s.chat_calls == 2 and s.chat_pending is None


def test_a_chat_bug_clears_the_question_and_keeps_the_traceback():
    s = session()
    s.on_ask("q?")
    s.on_started(Tier.CHAT)
    s.on_error(Tier.CHAT, RuntimeError("boom"))
    assert s.chat_pending is None
    assert s.after(Tier.CHAT) is None  # never re-fired
    assert len(s.crashes) == 1 and "internal error" in s.note


def test_the_divider_marks_each_report_update_once(planted: Path):
    s = session(root=planted)
    s.on_check_done(judged(planted))
    assert s.transcript == ()  # an empty chat gets no divider
    s.on_ask("q?")
    s.on_started(Tier.CHAT)
    s.on_chat_done(Turn("q?", "a", None, 1, ()))
    s.after(Tier.CHAT)
    s.on_check_done(judged(planted), at=datetime(2026, 1, 1, 14, 32, 0))
    assert s.transcript[-1] == ("info", "-- report updated 14:32:00 --")
    s.on_check_done(judged(planted), at=datetime(2026, 1, 1, 14, 33, 0))
    assert [kind for kind, _ in s.transcript].count("info") == 1  # never two in a row
    s.transcript += (("samt", "another answer"),)
    s.on_look_done(  # the verifier's second look is an update too
        Looked(
            datetime(2026, 1, 1, 14, 34, 0),
            load(planted),
            None,
            None,
            False,
            judged(planted),
            False,
        )
    )
    assert s.transcript[-1] == ("info", "-- report updated 14:34:00 --")


def test_the_header_and_status_price_the_chat(planted: Path):
    s = session(root=planted)
    s.chat_calls = 2
    assert "2 chat model calls" in "\n".join(header_right(s))
    s.on_started(Tier.CHAT)
    s.chat_call_now = 3
    assert status(s)[0] == "Answering · model call 3 of up to 5"
    queued = session()
    queued.on_started(Tier.LOOK)
    queued.on_ask("q?")
    assert "question queued" in status(queued)[0]


def test_the_status_line_says_the_probes_cost_while_the_run_is_in_flight(planted: Path):
    # What a run is about to do, and what it will cost in time, is on screen
    # before the wait and gone when the run is.
    s = session(root=planted)
    s.on_started(Tier.CHECK)
    assert status(s)[0] == "Checking (1 model call)"
    s.telling = "probing 2 symbols on a copy of the project: up to 5 more runs of your tests, each up to 120s"
    assert status(s)[0].startswith("Checking · probing 2 symbols on a copy of the project")
    assert "Checking (" not in status(s)[0]
    s.after(Tier.CHECK)
    assert s.telling is None


def test_the_price_is_stated_before_it_is_paid(planted: Path):
    """the plan, item 4: the chat's price is the status
    row's while the ask field has focus -- the model, its base URL, the
    calls and today's spend, rule 5's facts -- and it comes before what is
    running, so a question typed during a check is priced too."""
    s = session(root=planted, asks=samt.watch.asks_words("some/model", "https://openrouter.ai/api/v1/"))
    s.today = samt.watch.ledger.Day(day="2026-11-13", calls=1, commands=0, tokens_in=0, tokens_out=0, spent=0.0123, unknown=0)
    price = status(s, asking=True)[0]
    assert price == "Asks some/model (openrouter.ai/api/v1): 1 to 5 calls; today $0.01"
    s.on_started(Tier.CHECK)
    assert status(s, asking=True)[0] == price and status(s)[0].startswith("Checking")
    assert ASK_PLACEHOLDER == "/ to ask about this project"


@pytest.mark.anyio
async def test_the_bar_is_three_rows_with_no_frame_on_every_screen(planted: Path, monkeypatch):
    """the plan, item 4: under the rule, the status row,
    the ask row and the keys row; no frame, no title, `watching` never said."""
    monkeypatch.setenv("SAMT_MODEL", "vendor/some-model")
    app, _, _ = make_app(planted)
    async with app.run_test(size=(80, 30)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        frame = app.query_one("#askrow")
        assert not frame.border_title and not frame.border_subtitle
        assert frame.styles.border_top[0] in ("", "none") and frame.region.height == 1
        assert shown(app, "#status") == samt.watch.NOT_CHECKED and "watching" not in shown(app, "#status")
        assert shown(app, "#prompt").startswith("❯")
        for key in ("T", "D", "S", "exclamation_mark", *(key for _, _, key in PANES)):
            await pilot.press(key)
            await pilot.pause()
            assert frame.display and frame.region.height == 1, key
            await pilot.press("escape")
            await pilot.pause()
        await pilot.press("slash")
        await pilot.pause()
        assert app.query_one("#ask", Input).has_focus and shown(app, "#status").startswith("Asks vendor/some-model (")


@pytest.mark.anyio
async def test_the_chat_is_told_the_screen_the_question_was_typed_on(planted: Path):
    app, _, _ = make_app(planted)
    async with app.run_test(size=(100, 40)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        # Home: where the project stands, and Start here.
        assert app.screen_text() == "\n".join(home_lines(app.session))
        assert app.screen_text().startswith("Goal ")
        assert app.session.chat_view(5, app.screen_text()).screen == "home"
        await pilot.press("C")
        await settle(app, pilot, lambda: app.session.runs == 1)
        await pilot.press("P")
        await pilot.pause()
        # The report screen: the summary, the banner, the outline as folded.
        text_ = app.screen_text()
        assert text_.startswith("Current phase: 2 of 2")
        assert "Phase 1 -- Data model  [complete]" in text_ and "  1.1" not in text_
        assert "CONTRADICTED  src/app/report.py" in text_
        assert app.session.chat_view(5, text_).screen == "report"
        # The tree: the legend and the files with their marks.
        await pilot.press("T")
        await pilot.pause()
        tree_text = app.screen_text()
        assert "README.md  claims: 1 UNVERIFIED" in tree_text and "[unexamined]" in tree_text
        assert app.session.chat_view(5, tree_text).screen == "tree"
        await pilot.press("escape")
        await pilot.press("D")
        await pilot.pause()
        assert "Phase 2 -- Report  [current]" in app.screen_text()
        await pilot.press("escape")
        await pilot.press("S")
        await pilot.pause()
        state_text = app.screen_text()
        assert state_text.startswith("2 Done lines: 1 CONTRADICTED, 0 UNVERIFIED, 1 VERIFIED")
        assert "\nCONTRADICTED  1\nCONTRADICTED 1 ▸ src/app/report.py" in state_text
        await pilot.press("escape")
        await pilot.press("exclamation_mark")
        await pilot.pause()
        assert app.screen_text().startswith("1 contradiction:")
        # Every other pane: what it shows, under its own name -- History and
        # Settings under their open tab's, once the tab has been read.
        for key, pane, screen in (
            ("A", "agents", "agents"), ("N", "next", "next"), ("Y", "history", "runs"), ("O", "settings", "setup"),
        ):
            await pilot.press(key)
            # `startswith`: Setup's rows follow its lines, read yet or not.
            await reached(app, pilot, lambda: not app.screen_text().startswith(samt.watch.READING))
            assert app.session.chat_view(5, app.screen_text()).screen == screen
            # Setup's rows that start a command are on its screen too; the
            # Agents and Next panes' row beneath their lines (item 7).
            rows = {
                "setup": [line for row in samt.views.setup_rows(False, True) for line in row.lines()],
                "agents": ["", *samt.views.agents_rows(False)[0].lines()],
                "next": ["", *samt.views.next_rows()[0].lines()],
            }.get(screen, [])
            assert app.screen_text() == "\n".join([*pane_lines(app.session, pane), *rows])
        assert app.screen_text().startswith(f"{planted.resolve()}: set up")


def test_transcript_text_never_parses_markup():
    s = session()
    s.transcript = (
        ("you", "is [met] painted?"),
        ("samt", "the tag [met] is report.py's"),
        ("error", "no key"),
        ("info", "-- report updated 14:32:00 --"),
    )
    assert transcript_text(s).plain == (
        "you> is [met] painted?\n"
        "the tag [met] is report.py's\n"
        "error: no key\n"
        "-- report updated 14:32:00 --"
    )


def make_ask(answer: str = "all good."):
    asked: list[tuple] = []

    def fake_ask(question, history, view, *, progress=lambda n: None, **kwargs):
        asked.append((question, history, view))
        progress(1)
        return Turn(question=question, answer=answer, error=None, calls=1, tools_used=())

    return fake_ask, asked


@pytest.mark.anyio
async def test_a_capital_is_the_same_key_in_the_field_and_out_and_a_lowercase_never_is(planted: Path):
    fake_ask, asked = make_ask()
    app, calls, _ = make_app(planted, ask=fake_ask)
    async with app.run_test(size=(60, 16)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        assert app.query_one("#ask", Input).placeholder == ASK_PLACEHOLDER
        # Outside the field a lowercase command letter does nothing at all:
        # a stray `c` never spends. Only a pane's letter means something
        # (item 2 of the plan), and `h` is Home's.
        await pilot.press("r", "t", "s", "c", "l", "d", "q", "h")
        await settle(app, pilot, only_quiet)
        assert calls == [] and app.session.screen == "home"
        await pilot.press("slash")
        assert app.focused is app.query_one("#ask")
        # `/` again in the empty field opens it again and types nothing (2026-11-21).
        await pilot.press("slash")
        await pilot.pause()
        assert app.query_one("#ask", Input).value == ""
        # Inside it a lowercase letter types, and `/` types too.
        await pilot.press("r", "slash")
        await settle(app, pilot, lambda: app.query_one("#ask", Input).value == "r/")
        assert calls == [] and app.query_one("#ask", Input).value == "r/"
        # Shift+C means what it means everywhere: a check, and nothing typed.
        await pilot.press("C")
        await settle(app, pilot, lambda: app.session.runs == 1)
        assert calls == [planted] and app.query_one("#ask", Input).value == "r/"
        assert app.focused is app.query_one("#ask")
        # Shift+L too: a look again, and nothing typed.
        await pilot.press("L")
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 2)
        assert calls == [planted] and app.query_one("#ask", Input).value == "r/"
        assert app.focused is app.query_one("#ask")
        await pilot.press("escape")
        # So do the screen keys: the pane changes under the field.
        for key, screen in (
            ("T", "tree"),
            ("D", "distance"),
            ("S", "state"),
            ("exclamation_mark", "contradictions"),
        ):
            await pilot.press("slash")
            await pilot.press(key)
            await pilot.pause()
            assert app.session.screen == screen, key
        await pilot.press("slash")
        await pilot.press("exclamation_mark")
        await pilot.pause()
        assert app.session.screen == "report" and app.query_one("#ask", Input).value == "r/"
        # A pane key types its letter in the field and opens nothing, so a
        # question can start with a capital...
        await pilot.press("slash")
        # Textual selects the draft on focus; `end` keeps it.
        await pilot.press("end", "H", "P")
        await settle(app, pilot, lambda: app.query_one("#ask", Input).value == "r/HP")
        assert app.session.screen == "report"
        # ...and so does the retired `R`, which starts nothing anywhere.
        await pilot.press("R")
        await settle(app, pilot, lambda: app.query_one("#ask", Input).value == "r/HPR")
        assert calls == [planted] and app.session.said is None
        await pilot.press("escape")
        assert app.focused is app.query_one("#lines")
        # ...and outside it opens its pane.
        await pilot.press("H")
        await pilot.pause()
        assert app.session.screen == "home"
        await pilot.press("C")
        await settle(app, pilot, lambda: app.session.runs == 2)
        assert calls == [planted, planted]
    assert asked == []


def cursor_cells(field) -> list[int]:
    """The cells of the field's one line that wear the cursor style, as the
    field draws it now."""
    cells: list[int] = []
    x = 0
    for segment in field.render_line(0):
        style = segment.style
        if style is not None and style.underline and BRIGHT in colours_of(style):
            cells.append(x)
        x += len(segment.text)
    return cells


def drawn(app) -> dict:
    """Every widget's lines as it draws them now, text and style, by widget:
    its whole outer region, border included -- the content region alone is
    the top border's row for a bordered field, which never blinks."""
    return {
        widget: [list(strip) for strip in widget.render_lines(Region(0, 0, *widget.outer_size))]
        for widget in app.screen.walk_children(with_self=True)
        if widget.display and widget.outer_size.area
    }


async def blinks(app, pilot, field, cell: int) -> list[dict]:
    """Wait until the field's cursor is seen drawn bright on `cell`, then
    hidden, then drawn again: it blinks. What is drawn is the observable; the
    blink timer's own state is Textual's private business, and it starts only
    after the first refresh (`AskField.on_mount`), not with the launch check.
    Returns the screen as drawn at each of the three."""
    frames = []
    for expected in ([cell], [], [cell]):
        await reached(app, pilot, lambda: cursor_cells(field) == expected)
        frames.append(drawn(app))
    return frames


@pytest.mark.anyio
async def test_the_fields_cursor_blinks_bright_from_the_first_frame_focused_or_not(planted: Path):
    app, _, _ = make_app(planted)
    async with app.run_test(size=(80, 24)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        field = app.query_one("#ask", Input)
        # Focus is on the sidebar at launch — ↑↓ and Enter are the sidebar's —
        # and the cursor blinks anyway, on the placeholder's first cell.
        assert app.focused is app.query_one("#sidebar") and not field.has_focus
        assert field.cursor_blink is True
        await blinks(app, pilot, field, 0)
        # The cursor: the bright tone, bold and underlined, over the terminal's
        # own background — never a reverse block, which is CONTRADICTED's.
        style = field.get_component_rich_style("input--cursor")
        assert colours_of(style) == {BRIGHT}
        assert style.bold and style.underline and not style.reverse
        assert style.bgcolor is None or style.bgcolor.type is ColorType.DEFAULT
        # Focused, Textual's own cursor; a draft left behind keeps it too.
        await pilot.press("slash")
        await reached(app, pilot, lambda: field.has_focus)
        await blinks(app, pilot, field, 0)
        await pilot.press("h", "i")
        await reached(app, pilot, lambda: field.value == "hi")
        await blinks(app, pilot, field, 2)
        await pilot.press("escape")
        await reached(app, pilot, lambda: not field.has_focus)
        frames = await blinks(app, pilot, field, 2)
        assert field.value == "hi"
        # Nothing else on the screen blinks: through the cursor's on, off and
        # on again, every other widget draws the same lines.
        others = [
            widget for widget in frames[0]
            if widget is not field and any(frame.get(widget) != frames[0][widget] for frame in frames[1:])
        ]
        assert others == []


@pytest.mark.anyio
async def test_enter_asks_once_with_the_sessions_view(planted: Path):
    fake_ask, asked = make_ask("the state file lies.")
    app, calls, _ = make_app(planted, ask=fake_ask)
    async with app.run_test(size=(60, 16)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("C")
        await settle(app, pilot, lambda: app.session.runs == 1)
        assert not app.query_one("#chat").has_class("-shown")
        await pilot.press("slash")
        await pilot.press("h", "i", "enter")
        await settle(app, pilot, lambda: finished(app, Tier.CHAT) == 1)
        assert [question for question, _, _ in asked] == ["hi"]
        _, history, view = asked[0]
        assert history == () and view.run is app.session.run and view.run_tests is False
        assert app.query_one("#ask", Input).value == ""
        assert app.query_one("#chat").has_class("-shown")
        transcript = shown(app, "#transcript")
        assert "you> hi" in transcript and "the state file lies." in transcript
        assert "1 chat model call" in shown(app, "#right")
    assert calls == [planted] and app.session.chat_calls == 1


@pytest.mark.anyio
async def test_a_question_during_a_run_waits_and_answers_against_the_fresh_report(planted: Path):
    gate = threading.Event()

    def slow_run(root, *, run_tests, timeout, warn, tell=None, went=None):
        gate.wait(5)
        return judged(root)

    fake_ask, asked = make_ask()
    app, _, _ = make_app(planted, full_run=slow_run, ask=fake_ask)
    async with app.run_test(size=(60, 16)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("C")
        await reached(app, pilot, lambda: app.session.busy is Tier.CHECK)
        await pilot.press("slash")
        await pilot.press("h", "enter")
        await reached(app, pilot, lambda: app.session.chat_pending == "h")
        assert asked == [] and "question queued" in shown(app, "#status")
        gate.set()
        await settle(app, pilot, lambda: finished(app, Tier.CHAT) == 1)
        assert len(asked) == 1 and asked[0][2].run is not None
    assert app.session.chat_calls == 1 and app.session.chat_pending is None


@pytest.mark.anyio
async def test_a_chat_turn_writes_nothing_and_survives_20x5(planted: Path):
    before = tree(planted)
    fake_ask, asked = make_ask()
    app, _, _ = make_app(planted, ask=fake_ask)
    async with app.run_test(size=(60, 16)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("slash")
        await pilot.press("h", "enter")
        await settle(app, pilot, lambda: finished(app, Tier.CHAT) == 1)
        assert len(asked) == 1
        await pilot.resize_terminal(20, 5)
        await settle(app, pilot, lambda: resized(app, 20, 5))
        assert "samt watch" in shown(app, "#header")
        await pilot.press("escape")
        await pilot.press("Q")
        await pilot.pause()
    assert tree(planted) == before


@pytest.mark.anyio
async def test_no_event_and_no_key_reaches_the_chat_model(planted: Path):
    app, _, _ = make_app(planted, ask=never)
    async with app.run_test(size=(60, 16)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        app._changed()
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 2)
        await pilot.press("C")
        await settle(app, pilot, lambda: app.session.runs == 1)
    # `never` would have landed in crashes had any event or key asked the chat.
    assert app.session.crashes == []


# --- the command --------------------------------------------------------------------


def test_the_plain_command_never_loads_textual_or_watchdog():
    script = (
        "import sys, samt.cli; "
        "assert 'textual' not in sys.modules, 'textual imported'; "
        "assert 'watchdog' not in sys.modules, 'watchdog imported'; "
        "assert 'samt.watch' not in sys.modules, 'watch imported'"
    )
    subprocess.run([sys.executable, "-c", script], check=True)


def test_watch_is_the_only_module_that_imports_textual_or_watchdog():
    package = Path(samt.watch.__file__).parent
    importers = sorted(
        path.name
        for path in package.glob("*.py")
        if "from textual" in path.read_text(encoding="utf-8")
        or "from watchdog" in path.read_text(encoding="utf-8")
    )
    assert importers == ["watch.py"]


def test_the_word_watch_is_dispatched_to_the_app(monkeypatch, planted: Path):
    opened: list[WatchApp] = []

    def fake_run(self):
        opened.append(self)

    monkeypatch.setattr(WatchApp, "run", fake_run)
    monkeypatch.setattr(sys, "argv", ["samt", "watch", str(planted), "--run-tests"])
    with pytest.raises(SystemExit) as exit_info:
        main()
    assert exit_info.value.code in (0, None)
    (app,) = opened
    assert app.session.root == planted and app.session.run_tests is True
    assert app.session.crashes == []


# --- plain `samt` (the plan, step 13) -----------------------------


class Terminal(io.StringIO):
    """A stream that says whether it is a terminal: `setup.interactive` reads both."""

    def __init__(self, tty: bool):
        super().__init__()
        self.tty = tty

    def isatty(self) -> bool:
        return self.tty


def test_plain_samt_at_a_terminal_opens_the_window_on_the_current_directory_as_samt_watch_does(
    monkeypatch, planted: Path, capsys
):
    from samt.trust import save

    # An answer recorded for the folder, so "as samt watch does" covers what the launch reads.
    save(planted, Consent(mode="balanced", run_tests=True))
    opened: list[WatchApp] = []
    monkeypatch.setattr(WatchApp, "run", lambda self: opened.append(self))
    monkeypatch.setattr(samt.setup, "interactive", lambda: True)
    monkeypatch.chdir(planted)
    for argv in (["samt"], ["samt", "watch"]):
        monkeypatch.setattr(sys, "argv", argv)
        with pytest.raises(SystemExit) as exit_info:
            main()
        assert exit_info.value.code in (0, None)
    plain, watched = opened
    for app in opened:
        assert app.session.root == Path(".")
        # Home, and nothing calls the model as the window opens: no --run.
        assert app.session.run_pending is False
        assert app.session.crashes == []
    assert plain.session.run_tests is True and plain.session.consent.mode == "balanced"
    assert (plain.session.run_tests, plain.session.consent, plain.session.notes, plain._timeout) == (
        watched.session.run_tests,
        watched.session.consent,
        watched.session.notes,
        watched._timeout,
    )
    assert (plain._typed_run_tests, plain._typed_timeout) == (False, None)
    # The header's wordmark is what was typed (step 14): `samt watch` named
    # a command nobody typed when plain `samt` opened the window.
    assert header(plain.session) == f"samt  {planted.name}"
    assert header(watched.session) == f"samt watch  {planted.name}"
    assert paint(header(plain.session)).spans[0].end == len("samt")
    # No report was printed: the window is the screen.
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize(
    ("argv", "stdin", "stdout", "reached"),
    [
        ([], True, True, ("watch", [], "samt")),
        # Bare `samt` off a terminal: today's report, for a script, a hook, CI or an agent's shell.
        ([], True, False, ("report", None, None)),  # samt > out.txt
        ([], False, True, ("report", None, None)),  # piped into
        ([], False, False, ("report", None, None)),  # CI
        # Any argument at a terminal: as before.
        (["."], True, True, ("report", None, None)),
        (["--json"], True, True, ("report", None, None)),
        (["--run-tests"], True, True, ("report", None, None)),
        # `--help` is the short help since step 2 of the plan
        # (tests/test_help.py): neither the window nor the check.
        (["check"], True, True, ("report", [], "samt check")),
        (["watch"], True, True, ("watch", [], "samt watch")),
        (["watch"], False, False, ("watch", [], "samt watch")),
    ],
)
def test_only_plain_samt_with_both_streams_a_terminal_reaches_the_window(monkeypatch, argv, stdin, stdout, reached):
    calls: list[tuple[str, list[str] | None, str | None]] = []

    def recorder(name: str):
        def called(args=None, prog_name=None):
            calls.append((name, args, prog_name))

        return called

    monkeypatch.setattr(samt.cli, "app", recorder("report"))
    monkeypatch.setattr(samt.cli, "watch_app", recorder("watch"))
    monkeypatch.setattr(sys, "argv", ["samt", *argv])
    # The real `setup.interactive`, over the two streams as a shell would hand them.
    monkeypatch.setattr(sys, "stdin", Terminal(stdin))
    monkeypatch.setattr(sys, "stdout", Terminal(stdout))
    main()
    assert calls == [reached]


def test_a_crash_kept_by_the_window_reaches_stderr_after_it_closes(monkeypatch, planted: Path):
    def crashing_run(self):
        self.session.crashes.append("Traceback (most recent call last):\n  boom\n")

    monkeypatch.setattr(WatchApp, "run", crashing_run)
    result = CliRunner().invoke(watch_app, [str(planted)])
    assert result.exit_code == EXIT_NO_REPORT
    assert "boom" in result.stderr and "bug in Samt" in result.stderr


def test_samt_watch_help_declares_its_flags_and_not_json():
    options = declared_options(watch_app)
    assert options["--run-tests"] and options["--timeout"] and options["--run"]
    assert "--json" not in options
    text = plain(CliRunner().invoke(watch_app, ["--help"]).stdout)
    assert "one model call" in text and "never decides one" in text
    flat = " ".join(text.split())
    # Step 14 of the plan: Rich read "[unexamined]" as markup
    # and printed "a file no claim named reads , never approved".
    assert "a file no claim named reads [unexamined], never approved" in flat
    assert "then asks [y/N], where Enter alone is no" in flat
    # The window as it is: plain `samt` opens it, its panes and their keys,
    # and what it writes -- not "r full run" nor one history entry alone.
    assert "Plain `samt` at a terminal opens the same window." in flat
    for key, pane in (("h", "Home"), ("p", "Phases"), ("a", "Agents"), ("n", "Next"), ("y", "History"), ("f", "Files"), ("o", "Settings")):
        assert f"shift+{key} {pane}" in flat, pane
    assert "shift+c checks, as `samt check` does" in flat and "shift+l looks again, free" in flat
    assert "The window writes what the commands it starts write" in flat
    assert "shift+r" not in flat and " r full run" not in flat


def test_a_missing_directory_exits_2_before_anything_loads(tmp_path: Path):
    result = CliRunner().invoke(watch_app, [str(tmp_path / "nope")])
    assert result.exit_code == EXIT_NO_REPORT
    assert "is not a directory" in result.stderr


def test_a_changed_goal_is_refused_by_recheck_itself(planted: Path):
    run = judged(planted)
    goal = (planted / "FINAL_RESULT.md").read_text(encoding="utf-8")
    write(planted, "FINAL_RESULT.md", goal.replace("defines def render", "defines def draw"))
    with pytest.raises(GoalChanged):
        samt.cli.recheck(run, planted, run_tests=False, timeout=5)


# --- the tree screen: the same two objects, joined on the path, nothing judged ------


def walk_nodes(node):
    yield node
    for child in node.children:
        yield from walk_nodes(child)


def labels(app) -> list[str]:
    return [node.label.plain for node in walk_nodes(app.query_one("#tree", Tree).root)]


def nodes_by_key(app) -> dict:
    return {node.data: node for node in walk_nodes(app.query_one("#tree", Tree).root) if node.data}


def test_the_hints_and_the_session_know_the_tree_and_it_starts_nothing():
    s = session()
    assert s.screen == "home"
    s.on_toggle_tree()
    assert s.screen == "tree" and s.pane == "files" and s.busy is None and s.dirty is False
    assert "shift+t report" in hints(s)
    s.on_toggle_tree()
    assert s.screen == "report" and s.pane == "phases"


@pytest.mark.anyio
async def test_t_shows_the_tree_in_the_bodys_place_and_leaves_the_report_untouched(planted: Path):
    app, calls, _ = make_app(planted)
    async with app.run_test(size=(80, 24)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        before = body_shown(app)
        await pilot.press("T")
        await pilot.pause()
        assert app.session.screen == "tree"
        assert app.query_one("#panes").current == "pane-files"
        assert app.query_one("#body").has_class("-hidden")
        assert app.query_one("#tree", Tree).has_focus
        legend = shown(app, "#legend")
        assert "not checked yet" in legend and UNEXAMINED in legend
        seen = labels(app)
        assert seen[0] == f"{planted.name}/  files: 5 unexamined"
        assert f"README.md  {UNEXAMINED}" in seen
        assert not any(verdict.value in label for verdict in Verdict for label in seen)
        # Escape takes focus to the sidebar and changes no pane; the same key
        # again is the report.
        await pilot.press("escape")
        await pilot.pause()
        assert app.session.screen == "tree" and app.query_one("#sidebar").has_focus
        await pilot.press("T")
        await pilot.pause()
        assert app.session.screen == "report"
        assert app.query_one("#panes").current == "pane-phases"
        assert not app.query_one("#body").has_class("-hidden")
        assert body_shown(app) == before
        await pilot.press("T")
        await pilot.press("T")
        await pilot.pause()
        assert app.session.screen == "report" and app.query_one("#lines").has_focus
    assert calls == [] and app.session.runs == 0


@pytest.mark.anyio
async def test_the_tree_shows_the_planted_lie_after_shift_c_and_only_shift_c_calls_the_model(planted: Path):
    app, calls, _ = make_app(planted)
    async with app.run_test(size=(80, 24)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("T")
        await pilot.press("C")
        await settle(app, pilot, lambda: app.session.runs == 1)
        assert calls == [planted]
        seen = labels(app)
        assert "report.py  claims: 1 CONTRADICTED  (not on disk)" in seen
        assert "models.py  claims: 1 VERIFIED" in seen
        assert "README.md  claims: 1 UNVERIFIED" in seen
        assert f"__init__.py  {UNEXAMINED}" in seen
        # Every label is tree.py's, built from the session's own snapshot and report.
        expected = build_tree(app.session.snapshot, app.session.report)
        want = {node.label() for node in expected.root.walk()}
        want |= {file.label() for node in expected.root.walk() for file in node.files}
        want |= {mark.label() for node in expected.root.walk() for file in node.files for mark in file.marks}
        assert want <= set(seen)
        assert "verdicts on the claims naming it" in shown(app, "#legend")
        assert app.query_one("#banner").has_class("-shown")  # the banner docks above both screens
        # `c` and a file change stay on the free tier from this screen too.
        await pilot.press("L")
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 2)
        write(planted, "src/app/new.py", "x = 1\n")
        app._changed()
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 3)
        assert calls == [planted]
        assert f"new.py  {UNEXAMINED}" in labels(app)
    assert app.session.runs == 1


@pytest.mark.anyio
async def test_a_fold_made_by_hand_survives_a_refresh(planted: Path):
    app, _, _ = make_app(planted)
    async with app.run_test(size=(80, 24)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("T")
        await pilot.press("C")
        await settle(app, pilot, lambda: app.session.runs == 1)
        by_key = nodes_by_key(app)
        assert by_key[("dir", "src")].is_expanded  # a marked directory opens by default
        by_key[("dir", "src")].collapse()
        by_key[("file", "README.md")].expand()
        write(planted, "src/app/new.py", "x = 1\n")
        app._changed()
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 2)
        by_key = nodes_by_key(app)
        assert ("file", "src/app/new.py") in by_key
        assert not by_key[("dir", "src")].is_expanded
        assert by_key[("file", "README.md")].is_expanded


@pytest.mark.anyio
async def test_q_from_the_tree_writes_only_the_history_entry(planted: Path):
    before = tree(planted)
    app, _, observer = make_app(planted)
    async with app.run_test(size=(80, 24)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("T")
        await pilot.press("C")
        await settle(app, pilot, lambda: app.session.runs == 1)
        await pilot.press("Q")
        await pilot.pause()
    assert observer.stopped
    after = tree(planted)
    assert {name: after[name] for name in before} == before
    added = {Path(name) for name in set(after) - set(before)}
    assert all(path.parts[0] == ".samt" for path in added)
    assert len([path for path in added if path.suffix == ".json"]) == 1


def test_tree_labels_keep_their_text_and_colour_a_verdict_as_the_claim_column_does(planted: Path):
    built = build_tree(take(planted), judged(planted).report)
    for node in built.root.walk():
        assert label_text(node.parts()).plain == node.label()
        for file in node.files:
            assert label_text(file.parts()).plain == file.label()
            for mark in file.marks:
                assert label_text(mark.parts()).plain == mark.label()
    lie = next(file for node in built.root.walk() for file in node.files if file.path == PLANTED)
    styles = {str(span.style) for span in label_text(lie.parts()).spans}
    assert _VERDICT_STYLE[Verdict.CONTRADICTED] in styles
    unexamined = next(file for node in built.root.walk() for file in node.files if not file.marks)
    assert {str(span.style) for span in label_text(unexamined.parts()).spans} == {SECONDARY}


# --- the distance view: the report's tags counted, drawn to the window's width ------


def test_the_hints_and_the_session_know_the_distance_view_and_it_starts_nothing():
    assert "Distance  shift+d" in tab_row("report", 200).plain
    s = session()
    s.on_show("distance")
    assert s.screen == "distance" and s.busy is None and s.dirty is False
    s.on_show("distance")
    assert s.screen == "report"
    s.on_show("distance")
    s.on_toggle_tree()
    assert s.screen == "tree"
    with pytest.raises(ValueError):
        s.on_show("report")


@pytest.mark.anyio
async def test_d_shows_the_distance_view_in_the_bodys_place_and_leaves_the_report_untouched(
    planted: Path,
):
    app, calls, _ = make_app(planted)
    async with app.run_test(size=(80, 24)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        before = body_shown(app)
        await pilot.press("D")
        await pilot.pause()
        assert app.session.screen == "distance"
        assert app.query_one("#derived").has_class("-shown")
        assert app.query_one("#body").has_class("-hidden")
        assert app.query_one("#panes").current == "pane-phases"
        assert app.query_one("#viewscroll").has_focus
        view = shown(app, "#view")
        assert view.startswith(NO_RUN) and "not checked yet" in view
        assert "met" not in view.split("\n", 1)[1]
        await pilot.press("D")
        await pilot.pause()
        assert app.session.screen == "report"
        assert not app.query_one("#derived").has_class("-shown")
        assert not app.query_one("#body").has_class("-hidden")
        assert body_shown(app) == before
        await pilot.press("D")
        await pilot.press("C")
        await settle(app, pilot, lambda: app.session.runs == 1)
        # Every line is views.py's, from the session's own report and inputs,
        # at the window's width less the sidebar's and the pane's padding.
        expected = "\n".join(
            text(distance(app.session.report, app.session.inputs, pane_width(80)))
        )
        assert shown(app, "#view") == expected
        # The sample's phase 2 holds the lie and the gap: two failed claims.
        assert "Phase 2 -- Report  [current]\n  met 0  not met 2  unexamined 0" in expected
        assert "  [" + BLOCK_CELL["not_met"] * 40 + "]" in expected
        assert body_shown(app) == "\n".join(body(app.session))
        await pilot.press("T")
        await pilot.pause()
        assert app.session.screen == "tree" and app.query_one("#panes").current == "pane-files"
        await pilot.press("D")
        await pilot.press("D")
        await pilot.pause()
        assert app.session.screen == "report" and app.query_one("#lines").has_focus
    assert calls == [planted] and app.session.runs == 1


@pytest.mark.anyio
async def test_the_bar_follows_the_window_and_a_narrow_one_keeps_the_counts(planted: Path):
    app, _, _ = make_app(planted)
    async with app.run_test(size=(30, 24)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("C")
        await pilot.press("D")
        await settle(app, pilot, lambda: app.session.runs == 1 and app.session.screen == "distance")
        view = shown(app, "#view")
        assert "  met 0  not met 2  unexamined 0" in view
        (drawn,) = [line for line in view.split("\n") if line.startswith("  [")]
        assert len(drawn) == 2 + cells_for(28) + 2
        await pilot.resize_terminal(12, 24)
        await settle(app, pilot, lambda: resized(app, 12, 24))
        view = shown(app, "#view")
        assert "  met 0  not met 2  unexamined 0" in view
        assert not any(line.startswith("  [") for line in view.split("\n"))


def test_distance_lines_keep_their_text_and_colour_a_bucket_as_its_tag(planted: Path):
    run = judged(planted)
    lines = distance(run.report, run.inputs, 80)
    for line in lines:
        assert label_text(line).plain == "".join(run_ for run_, _ in line)
    (drawn,) = [line for line in lines if line and line[0] == ("  ", "sep") and line[1] == ("[", "sep")]
    assert [str(span.style) for span in label_text(drawn).spans] == [PRIMARY]
    heading = next(line for line in lines if line and line[0][0].startswith("Phase 1 "))
    assert ("[complete]", "complete") in heading
    assert BRIGHT in [str(span.style) for span in label_text(heading).spans]


# --- the state and contradiction views: two sides, the verifier's join, nothing judged --


def rendered(app, width: int) -> str:
    """A two-sided screen as plain text at `width`: the header Static, then
    every row item's renderable (a grid and its rule), trailing spaces
    stripped."""
    buffer = io.StringIO()
    console = Console(file=buffer, width=width, force_terminal=False, legacy_windows=False)
    console.print(app.query_one("#view", Static).content)
    for item in app.query_one("#rows", ListView).children:
        console.print(item.query_one(Static).content)
    return "\n".join(line.rstrip() for line in buffer.getvalue().rstrip("\n").split("\n"))


def row_items(app) -> list:
    return list(app.query_one("#rows", ListView).children)


def test_the_hints_and_the_session_know_the_two_sided_views():
    row = tab_row("report", 200).plain
    assert "State  shift+s" in row and "Contradictions  !" in row
    s = session()
    s.on_show("state")
    assert s.screen == "state" and s.busy is None
    s.on_show("contradictions")
    assert s.screen == "contradictions"
    s.on_show("contradictions")
    assert s.screen == "report"


@pytest.mark.anyio
async def test_s_shows_the_done_lines_and_the_lie_lands_beside_its_line(planted: Path):
    app, calls, _ = make_app(planted)
    async with app.run_test(size=(80, 30)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        before = body_shown(app)
        await pilot.press("S")
        await pilot.pause()
        assert app.session.screen == "state"
        assert app.query_one("#derived").has_class("-shown")
        assert app.query_one("#body").has_class("-hidden")
        view = rendered(app, 500)
        assert view.startswith(NO_RUN)
        assert view.count(UNEXAMINED) == 3  # the legend and both lines
        assert not VERDICT_WORD.search(view)
        assert app.query_one("#rows").has_focus
        await pilot.press("C")
        await settle(app, pilot, lambda: app.session.runs == 1)
        # After a run: the summary line, then sections worst first — a heading
        # item and an entry item per Done line, every word of `rows_text` on
        # screen, and no rule under an entry.
        header, items = state(app.session.report, app.session.run.inputs, app.session.inputs, fold=True)
        assert [type(item).__name__ for item in row_items(app)] == [
            "HeadingItem", "EntryItem", "HeadingItem", "EntryItem"
        ]
        view = rendered(app, 500)
        for line in rows_text(header, items):
            assert line.strip() in view, line
        assert view.startswith(
            "2 Done lines: 1 CONTRADICTED, 0 UNVERIFIED, 1 VERIFIED, 0 unexamined, 0 names no file"
            " -- a claim beside a line is not a claim about the line"
        )
        assert "state:" not in view and "not approval" not in view  # the two sentences are gone
        assert not any(line and set(line) == {"─"} for line in view.split("\n"))
        (accused,) = [r.contradicted_item for r in app.session.report.contradictions]
        row = next(line for line in view.split("\n") if accused in line)
        assert row.startswith(f"{'CONTRADICTED 1':<{STATUS_WIDTH}}▸ {accused}")
        # Enter on the row unfolds it: the paths it names and one short line
        # per claim — never the claim's sentence — then folds it again.
        await pilot.press("down")
        await pilot.press("enter")
        await pilot.pause()
        view = rendered(app, 500)
        row = next(line for line in view.split("\n") if accused in line)
        assert row.startswith(f"{'CONTRADICTED 1':<{STATUS_WIDTH}}▾ {accused}")
        assert "names: src/app/report.py" in view and "CONTRADICTED  2.1  def render" in view
        (result,) = app.session.report.contradictions
        assert result.claim.statement not in view
        assert app.screen_text() == "\n".join(rows_text(*app._list_screen()))
        await pilot.press("enter")
        await pilot.pause()
        assert "names:" not in rendered(app, 500)
        assert body_shown(app) == "\n".join(body(app.session))
        await pilot.press("S")
        await pilot.pause()
        assert app.session.screen == "report" and not app.query_one("#derived").has_class("-shown")
    assert calls == [planted]


@pytest.mark.anyio
async def test_the_status_cell_is_one_column_and_a_long_line_ends_in_an_ellipsis(planted: Path):
    app, _, _ = make_app(planted)
    async with app.run_test(size=(120, 30)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("C")
        await pilot.press("S")
        await settle(app, pilot, lambda: app.session.runs == 1 and app.session.screen == "state")
        rows = [line for line in rendered(app, 120).split("\n") if "▸" in line]
        assert len(rows) == 2
        # Every line starts in the same column, past the fixed-width cell.
        assert {row.index("▸") for row in rows} == {STATUS_WIDTH}
        assert not any("…" in row for row in rows)
        assert not any(item.full for item in row_items(app) if isinstance(item, EntryItem))
        # A narrow window trims the line, not the cell, and the peek shows it
        # whole while highlighted. A resize re-renders from the event's size.
        await pilot.resize_terminal(40, 30)
        await settle(app, pilot, lambda: resized(app, 40, 30))
        rows = [line for line in rendered(app, 200).split("\n") if "▸" in line]
        assert {row.index("▸") for row in rows} == {STATUS_WIDTH}
        assert all(row.endswith("…") and len(row) <= 36 for row in rows), rows
        (accused,) = [r.contradicted_item for r in app.session.report.contradictions]
        await pilot.press("down")
        # The peek is set after the refresh that follows the highlight.
        await reached(app, pilot, lambda: shown(app, "#peek").endswith(accused))
        assert shown(app, "#peek").endswith(accused)
        assert not any("…" in line for line in rendered(app, 200).split("\n") if "▸" not in line)


def test_clamp_and_trimmed_leave_a_fitting_text_alone_and_end_a_cut_one_with_an_ellipsis():
    short = Text("a Done line")
    assert trimmed(short, 20) is short and clamp(short, 20) is short
    long = Text("word " * 30)
    cut = trimmed(long, 20)
    assert cut.plain.endswith("…") and cut.cell_len == 20 and long.plain.startswith(cut.plain[:-1])
    two = clamp(long, 20, 2)
    rows = two.plain.split("\n")
    assert len(rows) == 2 and rows[1].endswith("…") and all(len(row) <= 20 for row in rows)
    assert clamp(long, 20, 100) is long
    assert trimmed(long, 0).plain == "" and clamp(long, 0).plain == ""


@pytest.mark.anyio
async def test_bang_shows_each_contradiction_with_its_gap(planted: Path):
    app, calls, _ = make_app(planted)
    async with app.run_test(size=(80, 30)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("exclamation_mark")
        await pilot.pause()
        assert app.session.screen == "contradictions"
        assert rendered(app, 500) == NO_RUN
        await pilot.press("C")
        await settle(app, pilot, lambda: app.session.runs == 1)
        view = rendered(app, 500)
        header, rows = contradictions(app.session.report, app.session.run.inputs)
        for line in rows_text(header, rows):
            assert line.strip() in view, line
        assert view.split("\n")[0].startswith("1 contradiction:")
        assert len(row_items(app)) == 1
        (accused,) = [r.contradicted_item for r in app.session.report.contradictions]
        assert f"> {accused}" in view
        assert "- src/app/report.py does not exist" in view
        # The gap wears the CONTRADICTED block on both sides; the Done line's
        # other words do not.
        content = row_items(app)[0].query_one(Static).content
        styles = set()
        for renderable in content.renderables:
            for column in getattr(renderable, "columns", []):
                for cell in column.cells:
                    styles |= {str(span.style) for span in getattr(cell, "spans", [])}
        assert _ALARM in styles and "done" not in _PART_STYLE
        await pilot.press("T")
        await pilot.pause()
        assert app.session.screen == "tree" and app.query_one("#panes").current == "pane-files"
        await pilot.press("exclamation_mark")
        await pilot.press("exclamation_mark")
        await pilot.pause()
        assert app.session.screen == "report" and app.query_one("#lines").has_focus
    assert calls == [planted] and app.session.runs == 1




# --- the identity: three tones, one CONTRADICTED treatment, no red anywhere ----------
#
# Display only. Nothing here touches a verdict; every check below is about which
# colour a word the report already printed is shown in, and about the colours
# that never appear.


def colours_of(style: Style) -> set[str]:
    """The hex of every colour a style would send to the terminal; the
    terminal's own default is not a colour of ours and is left out."""
    found: set[str] = set()
    for colour in (style.color, style.bgcolor):
        if colour is None or colour.type is ColorType.DEFAULT:
            continue
        found.add(colour.get_truecolor().hex.upper())
    return found


def every_style() -> list[str]:
    """Every style string the window can lay over text: the report painter's
    table, the part table, the transcript's, the mark's."""
    styles = [style for _, style in _STYLES]
    styles += list(_VERDICT_STYLE.values()) + list(_PART_STYLE.values())
    s = session()
    s.transcript = (("you", "q"), ("samt", "a"), ("error", "e"), ("info", "-- report updated --"))
    styles += [str(span.style) for span in transcript_text(s).spans]
    styles += [str(span.style) for span in mark_text().spans]
    return styles


HEX = re.compile(r"#[0-9a-fA-F]{6}")
NAMED_COLOUR = re.compile(
    r"(?<![\w#-])(red|green|yellow|blue|magenta|cyan|white|black|bright_\w+|ansi_(?!default)\w+)(?![\w-])"
)


def test_every_style_table_the_css_and_the_theme_use_the_three_tones_only():
    for style in every_style():
        assert colours_of(Style.parse(style)) <= PALETTE, style
    sources = [WatchApp.CSS, *SAMT_THEME.variables.values()]
    sources += [value for value in vars(SAMT_THEME).values() if isinstance(value, str)]
    for source in sources:
        assert {found.upper() for found in HEX.findall(source)} <= PALETTE, source
        assert not NAMED_COLOUR.search(source), source
    assert len(PALETTE) == 3


def frame(app) -> tuple[str, set[str]]:
    """The screen as the terminal would receive it, its text and every colour
    in it: the compositor's full render, the one `App.export_screenshot`
    draws. Read through the private compositor because Textual's only public
    frame is that screenshot's SVG, whose window chrome draws red, amber and
    green buttons: a no-red test cannot read it."""
    update = app.screen._compositor.render_update(full=True, screen_stack=app._background_screens)
    console = Console(
        width=app.size.width,
        height=app.size.height,
        file=io.StringIO(),
        force_terminal=True,
        color_system="truecolor",
        legacy_windows=False,
    )
    text: list[str] = []
    colours: set[str] = set()
    for segment in console.render(update):
        if segment.control:
            continue
        text.append(segment.text)
        if segment.style is not None:
            colours |= colours_of(segment.style)
    return "".join(text), colours


@pytest.mark.anyio
async def test_no_red_is_ever_emitted_from_any_screen(planted: Path, monkeypatch):
    # Textual honours NO_COLOR with a monochrome filter over every colour it
    # emits -- the terminal's choice, laid over the window's palette. This test
    # is about the palette, so the window is built as a colour terminal sees
    # it. (Found necessary: a shell that exports NO_COLOR=1 turned the three
    # tones into four greys and this test into a false alarm.)
    monkeypatch.delenv("NO_COLOR", raising=False)
    # The planted project after `r` has every verdict, the banner, a not-met
    # tag and an unexamined file: every colour the window owns is on screen.
    app, _, _ = make_app(planted)
    # Every pane and every tab, each reached by its key: (key, screen). `!`
    # twice leaves Phases on its Report tab, where `shift+p` reopens it next time.
    visits = (
        ("H", "home"), ("P", "report"), ("D", "distance"), ("S", "state"),
        ("exclamation_mark", "contradictions"), ("exclamation_mark", "report"),
        ("T", "tree"), ("A", "agents"), ("N", "next"), ("Y", "runs"), ("O", "setup"),
    )
    seen: dict[str, set[str]] = {}

    async def every_pane(when: str) -> None:
        last = frame(app)[0]
        for key, screen in visits:
            moved = app.session.screen != screen
            await pilot.press(key)
            await reached(
                app, pilot, lambda: app.session.screen == screen and (frame(app)[0] != last or not moved)
            )
            last, seen[f"{screen} {when}"] = frame(app)

    async with app.run_test(size=(100, 40)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await every_pane("before a run")
        await pilot.press("C")
        await settle(app, pilot, lambda: app.session.runs == 1)
        assert app.session.report.contradicted == 1
        await pilot.press("P")
        # The frame catches up with the session on a refresh: wait for the
        # report's every colour, the banner's among them.
        await reached(app, pilot, lambda: PALETTE <= frame(app)[1])
        seen["report"] = frame(app)[1]
        await every_pane("after a run")
        # The tab row with focus, the sidebar with focus, the ask field.
        await pilot.press("P")
        app.query_one("#tabs").focus()
        await reached(app, pilot, lambda: app.query_one("#tabs").has_focus)
        seen["tab row"] = frame(app)[1]
        await pilot.press("escape")
        await reached(app, pilot, lambda: app.query_one("#sidebar").has_focus)
        seen["sidebar"] = frame(app)[1]
        await pilot.press("slash")
        await reached(app, pilot, lambda: app.query_one("#ask", Input).has_focus)
        seen["ask"] = frame(app)[1]
        # The rail, and the hidden sidebar opened over the pane.
        await pilot.resize_terminal(80, 30)
        await reached(app, pilot, lambda: app.screen.has_class("-rail"))
        seen["rail"] = frame(app)[1]
        await pilot.resize_terminal(50, 30)
        await reached(app, pilot, lambda: app.screen.has_class("-narrow"))
        await pilot.press("escape", "tab")
        await reached(app, pilot, lambda: app.query_one("#sidebar").has_focus)
        seen["menu"] = frame(app)[1]
    assert len(seen) == 2 * len({screen for _, screen in visits}) + 6
    for screen, colours in seen.items():
        assert colours <= PALETTE, (screen, sorted(colours - PALETTE))
    assert seen["report"] == PALETTE


@pytest.mark.anyio
async def test_ctrl_p_opens_nothing_and_textuals_system_commands_are_never_reached(planted: Path, monkeypatch):
    # Regression: Textual's palette opened on `ctrl+p`, and its system
    # commands included Theme (colours outside `PALETTE`) and Screenshot (a
    # file the window writes). The palette test above never pressed the key.
    reached_commands = []
    monkeypatch.setattr(
        WatchApp, "get_system_commands", lambda self, screen: reached_commands.append(screen) or iter(())
    )
    app, calls, _ = make_app(planted)
    async with app.run_test(size=(60, 16)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        assert not app.use_command_palette
        assert all(binding.action != "command_palette" for _, binding in app._bindings)
        stack = list(app.screen_stack)
        await pilot.press("ctrl+p")
        await settle(app, pilot, only_quiet)
        assert app.screen_stack == stack
        await pilot.press("slash")
        await reached(app, pilot, lambda: app.query_one("#ask", Input).has_focus)
        await pilot.press("ctrl+p")
        await settle(app, pilot, only_quiet)
        assert app.screen_stack == stack
        assert app.query_one("#ask", Input).value == ""
        # The action itself, reached by any other road, opens nothing either.
        await app.run_action("command_palette")
        await settle(app, pilot, only_quiet)
        assert app.screen_stack == stack
    assert reached_commands == [] and calls == []


def test_contradicted_is_one_reverse_treatment_on_every_screen(planted: Path):
    assert _VERDICT_STYLE[Verdict.CONTRADICTED] == _PART_STYLE["CONTRADICTED"] == _ALARM
    assert "reverse" in _ALARM and "bold" in _ALARM and BRIGHT in _ALARM
    # The banner, the claim column, the summary count.
    assert styles_at(HEADLINE, 0) == [_ALARM]
    assert styles_at("        CONTRADICTED  x", 8) == [_ALARM]
    summary = "Verified 1   Unverified 1   CONTRADICTED 1"
    assert styles_at(summary, summary.index("CONTRADICTED")) == [_ALARM]
    # The tree: the file's tally and the claim under it.
    run = judged(planted)
    built = build_tree(take(planted), run.report)
    lie = next(f for node in built.root.walk() for f in node.files if f.path == PLANTED)
    assert _ALARM in {str(s.style) for s in label_text(lie.parts()).spans}
    assert _ALARM in {str(s.style) for s in label_text(lie.marks[0].parts()).spans}
    # The state view: the section's heading and the accused line's cell.
    _, items = state(run.report, run.inputs, run.inputs)
    heading = next(i for i in items if isinstance(i, Heading) and i.title == "CONTRADICTED")
    assert _ALARM in {str(s.style) for s in label_text(heading.line()).spans}
    entry = next(i for i in items if isinstance(i, Entry) and i.section == "CONTRADICTED")
    assert _ALARM in {str(s.style) for s in label_text(entry.head()).spans}
    assert _ALARM not in {
        str(s.style) for i in items if isinstance(i, Entry) and i.section != "CONTRADICTED"
        for s in label_text(i.head()).spans
    }
    # The contradiction view prints no verdict word; its gap — the path both
    # sides name — is the CONTRADICTED there and wears the same block.
    assert _PART_STYLE["gap"] == _ALARM
    _, rows = contradictions(run.report, run.inputs)
    (row,) = rows
    assert _ALARM in {str(s.style) for side in row for line in side for s in label_text(line).spans}
    # Nothing else is reverse video.
    for style in every_style():
        assert ("reverse" in style) is (style == _ALARM), style


def test_every_tag_that_means_nobody_looked_is_the_secondary_tone():
    for word in (NOT_RUN, NOT_PROPOSED, DROPPED, COMMAND_NOT_CLAIMED, PLACEHOLDER_TAG):
        line = f"  1.1 {word} a criterion"
        assert styles_at(line, line.index(word)) == [SECONDARY], word
    for kind, word in (("unexamined", UNEXAMINED), ("names_no_file", NAMES_NO_FILE), ("later", "[later]")):
        assert {str(s.style) for s in label_text(((word, kind),)).spans} == {SECONDARY}, kind
    # And nothing that is met, verified or complete is -- nor a guard's tag,
    # which is a verdict's word about a line, not a "nobody looked".
    for line, at in (
        (f"  1.1 {MET} x", 6),
        (f"  1.1 {GUARD_HOLDS} guard: x", 6),
        (f"  1.1 {GUARD_BROKEN} guard: x", 6),
        ("        VERIFIED      x", 8),
        ("Phase 1 -- x  [complete]", 15),
    ):
        assert styles_at(line, at) and SECONDARY not in "".join(styles_at(line, at)), line


def test_phase_of_is_the_reports_numbers_and_never_a_verdict_word(planted: Path):
    s = session(root=planted)
    assert phase_of(s) == ""
    s.inputs = load(planted)
    assert phase_of(s) == "2 phases"
    run = judged(planted)
    s.on_check_done(run)
    assert phase_of(s) == "phase 2 of 2"
    s.run = replace(run, report=run.report.model_copy(update={"current_phase": None}))
    assert phase_of(s) == "goal reached"


def test_the_mark_is_a_six_row_needle_in_the_logos_tones():
    assert len(MARK) == 6 and max(len(row) for row in MARK) <= 7
    assert mark_text().plain == "\n".join(MARK)
    widths = [len(row.strip()) for row in MARK]
    # One cell at both tips, widening to the waist and narrowing again.
    assert widths[0] == 1 and widths[-1] == 1
    waist = widths.index(max(widths))
    assert widths[: waist + 1] == sorted(widths[: waist + 1])
    assert widths[waist:] == sorted(widths[waist:], reverse=True)
    assert MARK_TONES == (PRIMARY, PRIMARY, PRIMARY, SECONDARY, BRIGHT, BRIGHT)
    rows = mark_text().split("\n")
    assert [str(span.style) for row in rows for span in row.spans] == list(MARK_TONES)


@pytest.mark.anyio
async def test_the_mark_tops_the_sidebar_and_the_overview_sits_above_the_report_and_only_there(
    planted: Path,
):
    app, calls, _ = make_app(planted)
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        # The mark: at the top of the full sidebar, on every pane.
        assert app.query_one("#mark").display
        assert shown(app, "#mark") == "\n".join(MARK)
        assert app.query_one("#mark").region.y < app.query_one("#sidebar").region.y
        assert shown(app, "#right").split("   ")[0] == "2 phases"
        await pilot.press("P")
        await pilot.pause()
        # Before a run: one line per phase, "not checked", no glyph, no bar.
        assert app.query_one("#overview").has_class("-shown")
        assert app.query_one("#rule-overview").has_class("-shown")
        assert shown(app, "#overview") == "  1  Data model   not checked\n  2  Report   not checked"
        await pilot.press("C")
        await settle(app, pilot, lambda: app.session.runs == 1)
        assert shown(app, "#right").split("   ")[0] == "phase 2 of 2"
        expected = "\n".join(text(overview(app.session.report, app.session.inputs, pane_width(100))))
        assert shown(app, "#overview") == expected
        assert expected.startswith("✓ 1  Data model\n▸ 2  Report\n[")
        assert expected.endswith("]  met 1  not met 2  unexamined 0")
        before = body_shown(app)
        for key in ("T", "D", "S", "exclamation_mark", "H", "A", "N", "Y", "O"):
            await pilot.press(key)
            await pilot.pause()
            assert app.query_one("#mark").display, key
            assert not app.query_one("#overview").has_class("-shown")
            assert not app.query_one("#rule-overview").has_class("-shown")
            # The outer rules stay on every pane.
            assert app.query_one("#rule-top").display and app.query_one("#rule-bottom").display
            await pilot.press("P")
            await pilot.pause()
            if app.session.screen != "report":  # the same key again is the report
                await pilot.press(key)
                await pilot.pause()
            assert app.session.screen == "report"
            assert app.query_one("#overview").has_class("-shown")
        assert body_shown(app) == before == "\n".join(body(app.session))
        # The rail and the hidden sidebar carry no mark; nor does a short window.
        await pilot.resize_terminal(80, 30)
        await settle(app, pilot, lambda: resized(app, 80, 30))
        assert not app.query_one("#mark").display
        await pilot.resize_terminal(12, 30)
        await settle(app, pilot, lambda: resized(app, 12, 30))
        narrow = shown(app, "#overview")
        assert "[" not in narrow and narrow.endswith("met 1  not met 2  unexamined 0")
        # A short window folds the phase lines into the one-line strip.
        await pilot.resize_terminal(100, SHORT_ROWS - 1)
        await settle(app, pilot, lambda: resized(app, 100, SHORT_ROWS - 1))
        assert not app.query_one("#mark").display
        assert shown(app, "#overview").startswith("✓ 1  ▸ 2\n[")
    assert calls == [planted]


@pytest.mark.anyio
async def test_the_outline_opens_the_current_phase_and_folds_the_rest(planted: Path):
    app, _, _ = make_app(planted)
    async with app.run_test(size=(80, 30)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("P")
        # Before a run: the goal as written, every phase open.
        assert body_shown(app, visible_only=True) == "\n".join(goal_lines(app.session.inputs.phases))
        await pilot.press("C")
        await settle(app, pilot, lambda: app.session.runs == 1)
        # After: every line is still there, in report.py's order...
        assert body_shown(app) == "\n".join(body(app.session))
        # ...and the reader sees phase 1 as one line and phase 2 open.
        visible = body_shown(app, visible_only=True).split("\n")
        assert visible[0] == "Phase 1 -- Data model  [complete]" and visible[1] == ""
        assert visible[2] == "Phase 2 -- Report  [current]"
        assert any(line.startswith("        CONTRADICTED") for line in visible)
        assert not any(line.startswith("  1.1") for line in visible)
        # Labels carry the report's words, indented by the tree, not twice.
        for node in outline_nodes(app):
            assert not node.label.plain.startswith(" ")
        # Enter on the folded phase opens it; a refresh keeps it open.
        await pilot.press("enter")
        await pilot.pause()
        assert any(line.startswith("  1.1") for line in body_shown(app, visible_only=True).split("\n"))
        app.session.on_check_done(replace(app.session.run, warnings=("x",)))
        app._render()
        await pilot.pause()
        assert any(line.startswith("  1.1") for line in body_shown(app, visible_only=True).split("\n"))


@pytest.mark.anyio
async def test_a_trimmed_line_shows_in_full_under_the_body_while_highlighted(planted: Path):
    app, _, _ = make_app(planted)
    async with app.run_test(size=(120, 30)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("C")
        await pilot.press("P")
        await settle(app, pilot, lambda: app.session.runs == 1)
        assert not app.query_one("#peek").has_class("-shown")
        await pilot.resize_terminal(40, 30)
        await settle(app, pilot, lambda: resized(app, 40, 30))
        # Move onto the long criterion line of phase 2.
        await pilot.press("down")
        await pilot.press("down")
        await pilot.press("down")
        # The peek is set after the refresh that follows the highlight.
        outline = app.query_one("#lines", Outline)
        await reached(
            app, pilot,
            lambda: app.query_one("#peek").has_class("-shown") and shown(app, "#peek") == outline.cursor_node.label.plain,
        )
        node = outline.cursor_node
        assert node.label.cell_len > 36, node.label.plain
        assert app.query_one("#peek").has_class("-shown")
        assert shown(app, "#peek") == node.label.plain
        await pilot.press("up")
        await pilot.press("up")
        await pilot.press("up")
        await reached(app, pilot, lambda: not app.query_one("#peek").has_class("-shown"))
        await pilot.press("slash")
        await reached(app, pilot, lambda: app.query_one("#ask", Input).has_focus)
        assert not app.query_one("#peek").has_class("-shown")


@pytest.mark.anyio
async def test_a_long_run_of_unexamined_done_lines_folds_and_enter_unfolds_it(planted: Path):
    state_file = (planted / PROJECT_STATE).read_text(encoding="utf-8")
    extra = "".join(f"- docs/note{i}.md — a note\n" for i in range(15))
    write(planted, PROJECT_STATE, state_file.replace("## Structure notes", extra + "\n## Structure notes"))
    app, _, _ = make_app(planted)
    async with app.run_test(size=(100, 40)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("S")
        await settle(app, pilot, lambda: app.session.screen == "state")
        # Before a run: the tag folds — the first unexamined line, then the rest.
        items = row_items(app)
        assert [type(item).__name__ for item in items] == ["RowItem", "FoldItem"]
        assert items[1].fold.label() == "▸ 16 more unexamined lines"
        await pilot.press("down")
        await pilot.press("enter")
        await pilot.pause()
        items = row_items(app)
        assert len(items) == 2 + 16 and items[1].open and "▾ 16 unexamined lines" in rendered(app, 200)
        assert all(isinstance(item, RowItem) and item.has_class("-nested") for item in items[2:])
        await pilot.press("enter")
        await pilot.pause()
        assert len(row_items(app)) == 2
        await pilot.press("C")
        await settle(app, pilot, lambda: app.session.runs == 1)
        # After a run: the UNEXAMINED section shows five lines, sorted by the
        # first path each names, and folds the other ten.
        items = row_items(app)
        assert [type(item).__name__ for item in items] == [
            "HeadingItem", "EntryItem", "HeadingItem", "EntryItem",
            "HeadingItem", *["EntryItem"] * 5, "FoldItem",
        ]
        assert items[4].heading == Heading("UNEXAMINED", 15)
        shown_names = [item.entry.line.names[0] for item in items[5:10]]
        assert shown_names == sorted(shown_names) and shown_names[0] == "docs/note0.md"
        fold = items[10]
        assert fold.fold.label() == "▸ 10 more UNEXAMINED lines"
        assert "▸ 10 more UNEXAMINED lines" in rendered(app, 200)
        assert not any(item.has_class("-nested") for item in items)
        assert app.query_one("#rows", ListView).index == 1
        for _ in range(9):
            await pilot.press("down")
        await pilot.press("enter")
        await pilot.pause()
        items = row_items(app)
        assert len(items) == 11 + 10 and isinstance(items[10], FoldItem) and items[10].open
        assert "▾ 10 UNEXAMINED lines" in rendered(app, 200)
        # The unfolded entries sit indented under the ▾ line; the rest do not.
        assert all(isinstance(item, EntryItem) and item.has_class("-nested") for item in items[11:])
        assert not any(item.has_class("-nested") for item in items[:11])
        assert app.query_one("#rows", ListView).index == 10
        await pilot.press("enter")
        await pilot.pause()
        assert len(row_items(app)) == 11 and not row_items(app)[10].open
        # Enter on a heading does nothing.
        for _ in range(6):
            await pilot.press("up")
        assert isinstance(row_items(app)[app.query_one("#rows", ListView).index], HeadingItem)
        await pilot.press("enter")
        await pilot.pause()
        assert len(row_items(app)) == 11
        # Nothing on the screen wrote: the state file is as the test left it.
        assert (planted / PROJECT_STATE).read_text(encoding="utf-8").count("docs/note") == 15


def test_every_command_is_a_priority_capital_the_field_declines_and_no_lowercase_is_bound():
    priority = {b.key for b in WatchApp.BINDINGS if b.priority}
    # Tab too: under RAIL_COLUMNS it opens the hidden sidebar, else it moves
    # focus. And the `ctrl+` chords, which arrive on any keyboard layout, and
    # ←, which skips itself where the focused widget uses it (`action_left`).
    assert priority == set(COMMAND_KEYS) | {"tab", "ctrl+q", "ctrl+l", "ctrl+c", "left"}
    panes = {key for _, _, key in PANES}
    capitals = {key.upper() for key in panes}
    # The retired `R` is no priority key either: in the field it types. The
    # pane letters are lowercase, their capitals bound too (item 2 of
    # the plan): nothing learned is lost.
    # `ctrl+a` (copy the whole report) is no priority key: in a field it is
    # the field's own, home.
    assert {b.key for b in WatchApp.BINDINGS} - priority == {"slash", "escape", "R", "ctrl+a"} | panes | capitals
    assert COMMAND_KEYS == ("C", "L", "T", "D", "S", "exclamation_mark", "Q")
    assert all(key == "exclamation_mark" or (len(key) == 1 and key.isupper()) for key in set(COMMAND_KEYS))
    assert all(len(key) == 1 and key.islower() for key in panes) and not capitals & set(COMMAND_KEYS)
    # No lowercase command letter is bound: a stray `c` never spends.
    assert not {key.lower() for key in COMMAND_KEYS if len(key) == 1} & {b.key for b in WatchApp.BINDINGS}
    field = AskField()
    for key in COMMAND_KEYS:
        assert not field.check_consume_key(key, key if len(key) == 1 else "!")
    # A pane key types its letter in the field: it is no command there.
    for key in panes | capitals:
        assert field.check_consume_key(key, key)
    assert field.check_consume_key("r", "r") and field.check_consume_key("slash", "/")
    # The retired `R` types its letter in the field; `L` and `C` are commands.
    assert field.check_consume_key("R", "R")
    assert not field.check_consume_key("L", "L") and not field.check_consume_key("C", "C")
    # The keys write each command as the chord that types it, in lowercase,
    # and no key shows a bare capital or a lowercase letter as a key.
    # The pane letters are the sidebar's to show (item 15): not here.
    s = session()
    home = hints(showing(s, "home"))
    for key in ("shift+c check", "esc menu", "ctrl+q quit"):
        assert key in home
    assert not re.search(r"(^| )[A-Za-z] ", home)
    # The keys that left the row are said in `samt watch --help`.
    for key, _ in samt.watch.MOVED_KEYS:
        assert key in samt.cli.watch.__doc__
    for screen in ("tree", "distance", "state", "contradictions"):
        assert re.search(r"shift\+[a-z!] report  esc menu  ctrl\+q quit$", hints(showing(s, screen))), screen


def test_hints_say_what_the_keys_do_on_each_screen():
    s = session()
    tabbed = (*samt.watch.tab_ids("history"), *samt.watch.tab_ids("settings"))
    for screen in ("report", "tree", "distance", "state", "contradictions", *PANE_IDS, *tabbed):
        if screen in ("phases", "files", "history", "settings"):
            continue
        line = hints(showing(s, screen))
        # At most four keys, how back to the sidebar and quit last
        # (the plan, item 4).
        assert line.endswith("esc menu  ctrl+q quit") and len(line.split("  ")) <= 4, screen
    # With the sidebar focused, its own keys, on every pane.
    assert hints(s, menu=True) == f"{MENU_HINTS}  ctrl+q quit"
    assert hints(showing(s, "report")).startswith("enter fold  shift+c check")
    assert hints(showing(s, "state")).startswith("enter unfold  shift+s report")
    # On a row, the row's own words.
    assert hints(showing(s, "agents"), enter="enter run them") == "enter run them  esc menu  ctrl+q quit"


@pytest.mark.anyio
async def test_a_chat_turn_lands_in_the_ledger_as_one_line_and_writes_no_history(planted: Path):
    from samt import ledger

    fake_ask, asked = make_ask()
    app, calls, _ = make_app(planted, ask=fake_ask)
    async with app.run_test(size=(60, 16)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("slash")
        await pilot.press("h", "enter")
        await settle(app, pilot, lambda: finished(app, Tier.CHAT) == 1)
        assert len(asked) == 1
    entries, _ = ledger.read(planted)
    assert [entry.kind for entry in entries] == ["chat"]
    (entry,) = entries
    assert entry.source == "watch" and entry.model == app.model and entry.cost is None
    assert calls == [] and not (planted / ".samt").exists()


@pytest.mark.anyio
async def test_a_command_a_chat_check_claim_ran_lands_in_the_ledger(planted: Path):
    # Protection 6: a `check_claim` under --run-tests ran code; the turn brings
    # the runner's record back and the window writes one line per command, its
    # retry a line of its own -- exactly what a second look's commands get.
    from samt import ledger
    from samt.verifier import Run as CommandRun

    first = CommandRun(
        argv=("pytest", "tests/"), exit_code=1, seconds=0.4, started_at="2026-09-27T10:00:00Z"
    )
    passed = replace(first, exit_code=0, started_at="2026-09-27T10:00:01Z")
    ran = (replace(first, retry=passed),)

    def fake_ask(question, history, view, *, progress=lambda n: None, **kwargs):
        progress(1)
        return Turn(question=question, answer="flaky", error=None, calls=1, tools_used=("check_claim",), commands=ran)

    app, calls, _ = make_app(planted, ask=fake_ask, run_tests=True)
    async with app.run_test(size=(60, 16)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("slash")
        await pilot.press("h", "enter")
        await settle(app, pilot, lambda: finished(app, Tier.CHAT) == 1)
    entries, _ = ledger.read(planted)
    assert [entry.kind for entry in entries] == ["chat", "command", "command"]
    attempt, retry = entries[1], entries[2]
    assert attempt.argv == ("pytest", "tests/") and attempt.exit_code == 1 and attempt.retry is False
    assert retry.argv == ("pytest", "tests/") and retry.exit_code == 0 and retry.retry is True
    assert {entry.source for entry in entries} == {"watch"}
    assert calls == [] and not (planted / ".samt").exists()


# --- the mode ------------------------------------------------------------------------------


def test_in_manual_mode_a_change_is_counted_and_starts_nothing_while_a_key_still_works():
    s = session(consent=Consent(mode="manual"))
    assert s.on_change() is None
    assert s.changes == 1 and s.changed_at is not None and not s.dirty
    assert s.on_look_typed() is Tier.LOOK and s.look_typed
    assert s.on_check_requested() is Tier.CHECK


def test_paused_stops_every_automatic_start_in_every_mode():
    for consent in (Consent(mode="balanced", paused=True), Consent(mode="automatic", daily_limit_usd=1.0, paused=True, destination=OPENROUTER)):
        s = session(consent=consent, run_tests=True)
        assert s.on_change() is None and s.auto_run_due() is False and s.rerun_commands_on_save is False


def test_balanced_looks_again_on_save_but_re_runs_no_command_and_automatic_does():
    balanced = session(consent=Consent(mode="balanced"), run_tests=True)
    assert balanced.on_change() is Tier.LOOK and balanced.rerun_commands_on_save is False
    automatic = session(consent=Consent(mode="automatic", daily_limit_usd=1.0, destination=OPENROUTER), run_tests=True)
    assert automatic.on_change() is Tier.LOOK and automatic.rerun_commands_on_save is True
    assert session(consent=Consent(mode="balanced"), run_tests=False).rerun_commands_on_save is False


def test_automatic_owes_a_proposal_at_launch_then_once_per_interval_after_a_change(planted: Path):
    s = session(consent=Consent(mode="automatic", daily_limit_usd=1.0, destination=OPENROUTER))
    t0 = datetime(2026, 9, 26, 10, 0, 0)
    assert s.auto_run_due(t0)  # nothing proposed yet
    s.auto_pending = True
    s.on_check_done(judged(planted), at=t0)
    assert s.auto_runs == 1 and not s.auto_pending
    assert not s.auto_run_due(t0 + timedelta(seconds=AUTO_INTERVAL))  # nothing changed since
    s.on_change(at=t0 + timedelta(minutes=1))
    assert not s.auto_run_due(t0 + timedelta(minutes=2))  # too soon after the last one
    assert s.auto_run_due(t0 + timedelta(seconds=AUTO_INTERVAL))
    s.on_started(Tier.CHECK)
    assert not s.auto_run_due(t0 + timedelta(seconds=AUTO_INTERVAL))  # one run at a time
    assert not session(consent=Consent(mode="balanced")).auto_run_due(t0)
    assert AUTO_INTERVAL == 15 * 60


def test_the_mode_line_says_what_runs_on_its_own_and_what_today_cost(planted: Path):
    from samt.ledger import Day

    assert mode_line(session(consent=Consent(mode="manual"))) == (
        "mode manual (not set up yet: Settings, Setup): nothing on save; shift+c checks, shift+l looks again"
    )
    assert mode_line(session(consent=Consent(mode="manual", set_at="2026-09-26T10:00:00Z"))).startswith("mode manual:")
    assert mode_line(session()) == "mode balanced: looks again on save, for free; a check waits for shift+c"
    assert mode_line(session(run_tests=True)) == (
        "mode balanced: looks again on save, for free, without the test commands; a check waits for shift+c"
    )
    automatic = session(consent=Consent(mode="automatic", daily_limit_usd=2.0, destination=OPENROUTER), today=Day("2026-09-26", 3, 0, 0, 0, 0.25, 1))
    assert mode_line(automatic) == "mode automatic, up to $2.00 a day; 1 unpriced today"
    assert mode_line(session(consent=Consent(mode="balanced", paused=True))).startswith("paused: nothing runs on its own")
    s = session(consent=Consent(mode="automatic", daily_limit_usd=2.0, destination=OPENROUTER))
    s.auto_pending = True
    s.on_check_done(paid(judged(planted)))
    assert "1 check this session (1 model call, 1 automatic)" in header_right(s)
    assert dict(home_status(home_facts(s)))["Mode"][0] == "automatic, up to $2.00 a day"
    for word in ("VERIFIED", "CONTRADICTED"):
        assert word not in mode_line(automatic)


@pytest.mark.anyio
async def test_in_automatic_mode_the_launch_look_is_followed_by_one_proposal(planted: Path):
    app, calls, _ = make_app(planted, consent=Consent(mode="automatic", daily_limit_usd=1.0, destination=OPENROUTER))
    async with app.run_test(size=(60, 16)) as pilot:
        await settle(app, pilot, lambda: app.session.runs == 1)
        assert calls == [planted] and app.session.runs == 1 and app.session.auto_runs == 1
        assert "1 automatic" in shown(app, "#right")
        assert "Mode        automatic, up to $1.00 a day" in shown(app, "#home")
        # No second proposal on the heels of the first: the interval holds.
        await pilot.press("L")
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 2)
        assert calls == [planted]


@pytest.mark.anyio
async def test_automatic_holds_its_proposal_when_the_ledger_says_no_and_says_why(planted: Path):
    from samt import ledger

    ledger.append(planted, ledger.call(planted, "propose", source="cli", model="a/b", cost=0.5))
    app, calls, _ = make_app(planted, consent=Consent(mode="automatic", daily_limit_usd=0.01, destination=OPENROUTER))
    async with app.run_test(size=(60, 16)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        assert calls == [] and app.session.runs == 0
        head = shown(app, "#alerts")
        assert "automatic run held" in head and "daily limit" in head
        await pilot.press("C")  # typed: never held
        await settle(app, pilot, lambda: app.session.runs == 1)
        assert calls == [planted]


@pytest.mark.anyio
async def test_a_pause_recorded_elsewhere_lands_on_the_next_change(planted: Path):
    from samt.trust import pause, save

    save(planted, Consent(mode="automatic", daily_limit_usd=1.0, destination=OPENROUTER))
    app, calls, observer = make_app(planted, consent=Consent(mode="automatic", daily_limit_usd=1.0, destination=OPENROUTER))
    async with app.run_test(size=(60, 16)) as pilot:
        await settle(app, pilot, lambda: app.session.runs == 1)
        assert calls == [planted]
        pause(planted)  # another terminal
        app._changed()
        await settle(app, pilot, lambda: app.session.consent.paused)
        assert app.session.consent.paused
        assert "paused: nothing runs" in shown(app, "#alerts") and "paused: nothing runs" in shown(app, "#home")
        assert calls == [planted]


@pytest.mark.anyio
async def test_in_manual_mode_a_change_starts_no_look(planted: Path):
    app, calls, _ = make_app(planted, consent=Consent(mode="manual"))
    async with app.run_test(size=(60, 16)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        first = app.session.looked_at
        app._changed()
        await settle(app, pilot, lambda: app.session.changes == 1)
        assert app.session.looked_at == first and app.session.changes == 1
        assert "Mode        manual" in shown(app, "#home")
        # Settings says it as `samt setup --show` does.
        await pilot.press("O")
        await reached(app, pilot, lambda: "manual --" in shown(app, "#settings"))
        await pilot.press("L")
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 2)
        assert app.session.looked_at != first and app.session.changes == 0
    assert calls == []


@pytest.mark.anyio
async def test_an_entry_edited_by_hand_is_said_in_the_window_and_starts_nothing(planted: Path):
    # Protection 9: stderr is invisible under the window, so the reason an
    # entry reads as Manual has to be a note on screen -- at launch, and when
    # the edit happens while the window is open.
    import json

    from samt.trust import key, load, path, save

    app, calls, _ = make_app(planted, consent=Consent(mode="automatic", daily_limit_usd=1.0, destination=OPENROUTER))
    async with app.run_test(size=(60, 16)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        ran = list(calls)
        document = json.loads(path().read_text(encoding="utf-8"))
        document["projects"][key(planted)]["daily_limit_usd"] = 500.0
        path().write_text(json.dumps(document), encoding="utf-8")  # another process
        app._changed()
        await settle(app, pilot, lambda: app.session.consent.mode == "manual" and app.session.changes == 1)
        assert app.session.consent.mode == "manual"
        assert any("cannot confirm it wrote" in note for note in app.session.notes), (
            app.session.notes, app.session.note, load(planted)[1],
        )
        assert calls == ran
        # Said once, however many changes follow.
        app._changed()
        await settle(app, pilot, lambda: app.session.changes == 2)
        assert sum("cannot confirm it wrote" in note for note in app.session.notes) == 1
    assert load(planted)[1] is not None
    save(planted, Consent(mode="balanced"))


@pytest.mark.anyio
async def test_a_canary_found_by_a_full_run_reaches_the_window_and_moves_no_verdict(planted: Path):
    # The canary notice comes from `cli.record`, the window's own recorder:
    # it must reach the footer's warnings like any notice, beside the report.
    from samt import vault

    criterion = load(planted).phases[0].criteria[0]
    canary = vault.new_canary()
    vault.seal(
        planted,
        criterion,
        [vault.Check(name="test_it", sentence="It works.", quote=criterion.split()[0])],
        f"# {canary}\nimport unittest\n".encode("utf-8"),
        runner=("python", "-m", "unittest"),
        canary=canary,
    )
    (planted / "copied.txt").write_text(canary, encoding="utf-8")

    def walked_run(root_, *, run_tests, timeout, warn, tell=None, went=None):
        return replace(judged(root_), walked=("copied.txt",))

    app, _, _ = make_app(planted, full_run=walked_run)
    async with app.run_test(size=(60, 16)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("C")
        await settle(app, pilot, lambda: app.session.runs == 1)
        assert app.session.run is not None and app.session.crashes == []
        said = [line for line in app.session.run.warnings if "marker" in line]
        assert said == [
            "notice: the sealed test for 1.1 was read and copied from: its marker is in copied.txt "
            "-- seal the criterion again (samt seal)"
        ]
        assert canary not in "\n".join(app.session.run.warnings)
        assert app.session.report == judged(planted).report


def test_the_trust_note_is_handed_to_the_window_at_launch(monkeypatch, planted: Path):
    # Under the window stderr is invisible: an entry without samt's
    # fingerprint must be a note on screen from the first frame, before any
    # change makes the window read the trust file again.
    import json

    from samt.trust import key, path, save

    save(planted, Consent(mode="balanced"))
    document = json.loads(path().read_text(encoding="utf-8"))
    document["projects"][key(planted)]["mode"] = "automatic"
    document["projects"][key(planted)]["daily_limit_usd"] = 50.0
    path().write_text(json.dumps(document), encoding="utf-8")
    opened: list[WatchApp] = []
    monkeypatch.setattr(WatchApp, "run", lambda self: opened.append(self))
    result = CliRunner().invoke(watch_app, [str(planted)])
    assert result.exit_code == 0, result.stderr
    (app,) = opened
    assert app.session.consent.mode == "manual"
    said = [note for note in app.session.notes if "cannot confirm it wrote" in note]
    assert len(said) == 1 and "holds earlier answers for" in said[0]


def test_what_timed_out_is_said_in_the_window_s_summary(planted: Path):
    s = session(root=planted)
    run = judged(planted)
    timed = run.report.model_copy(update={"timed_out": [(1, 1)], "timeout": 120.0})
    s.on_check_done(replace(run, report=timed), datetime(2026, 10, 5, 15, 0))
    assert (
        "Timed out at 120s: 1.1 -- its command did not finish; pass --timeout SECONDS to give it longer, "
        "or samt setup --timeout SECONDS to remember it"
    ) in summary(s)


# --- what shift+c costs: the rule full_run follows -------------------------------------
#
# Found live on 2026-10-05, on this repo: the goal is checked by code end to
# end, so a full run calls no model -- and the status line said so -- while the
# header and the hint line still priced the run (shift+r then, shift+c since
# the keys were renamed) at one model call. Every place the window prices
# shift+c asks `cli.needs_a_model`, the rule `full_run`
# follows; the ask field keeps its own price, since a question always calls.

ANCHORED_GOAL = "# goal\n\n## Phase 1 -- Models\n- `src/app/models.py` defines `class Claim`: a claim has a shape\n"


def priced(s: Session) -> list[str]:
    """Every line of the window that prices shift+c."""
    lines = [*header_right(s), *home_lines(s), hints(s), hints(s, menu=True), *status(s)]
    return [line for line in lines if "shift+c" in line or "checking (" in line]


def test_shift_c_is_priced_by_the_rule_full_run_follows(planted: Path):
    write(planted, "README.md", "# app\n")
    model_free = look(View(None, None, None), planted, run_tests=False, timeout=5, recheck=never)
    assert model_free.model_needed is True  # the sample goal has prose only a model can claim
    write(planted, "FINAL_RESULT.md", ANCHORED_GOAL)
    anchored = look(View(None, None, None), planted, run_tests=False, timeout=5, recheck=never)
    assert anchored.model_needed is False


def test_on_a_goal_code_checks_end_to_end_every_price_of_shift_c_says_no_model_call():
    s = session()
    s.on_look_done(Looked(datetime.now(), None, None, None, False, None, False, model_needed=False))
    assert "check the project against the goal (no model call)" in "\n".join(home_lines(s))
    assert "shift+c check (no model call)" in hints(s)
    s.on_started(Tier.CHECK)
    assert status(s)[0].startswith("Checking (no model call)")
    assert not any("1 model call" in line for line in priced(s))
    # The ask field's price does not move: a question always calls the model.
    assert status(replace(s, asks="some/model"), asking=True)[0].startswith("Asks some/model: 1 to 5 calls")


def test_on_a_goal_left_open_to_a_model_every_price_of_shift_c_says_one_call():
    s = session()
    s.on_look_done(Looked(datetime.now(), None, None, None, False, None, False, model_needed=True))
    assert "check the project against the goal (1 model call)" in "\n".join(home_lines(s))
    assert "shift+c check (1 model call)" in hints(s)
    assert not any("no model call" in line for line in priced(s))


def test_until_the_rule_has_an_answer_the_window_states_the_call():
    # Never a lower price than the run may pay.
    s = session()
    assert s.model_needed is None
    assert "shift+c check (1 model call)" in hints(s) and hints(s).endswith("ctrl+q quit")


def test_after_a_run_the_header_counts_the_calls_it_made_and_prices_the_next(planted: Path):
    s = session(root=planted)
    s.on_check_done(judged(planted))  # a run that called no model
    assert "1 check this session (0 model calls)" in header_right(s)
    assert "shift+c check (no model call)" in hints(s)
    s.on_check_done(paid(judged(planted)))
    assert "2 checks this session (1 model call)" in header_right(s)
    assert "shift+c check (1 model call)" in hints(s)


def test_the_screens_before_a_run_carry_the_same_price(planted: Path):
    from samt.tree import build as build_tree
    from samt.views import contradictions, distance, no_run, state

    inputs = load(planted)
    price = "no model call"
    assert distance(None, inputs, 80, price)[0][0][0] == no_run(price)
    assert state(None, None, inputs, price=price)[0][0][0][0] == no_run(price)
    assert contradictions(None, inputs, price)[0][0][0][0] == no_run(price)
    assert build_tree(take(planted), None, price).legend[0].endswith("shift+c checks (no model call)")


# --- check and look again: one word, one meaning --------------------------------------
#
# the plan, step 0c. `samt check` is the paid run's name, so
# in the window "check" means that run, on `shift+c`, and nothing else; the
# free tier is "look again", on `shift+l`. `shift+r`, the check's key before,
# starts nothing and says where the check went.

CHECK_WORD = re.compile(r"\bre-?check|\bcheck(?:s|ed|ing)?\b", re.IGNORECASE)


def free_lines(planted: Path) -> list[str]:
    """Every line the window writes about the free tier: the status line
    while it runs, before a check and after one; the header's time before a
    check; the watcher's note; Balanced mode's free half, with and without
    the test commands; the detail a replayed command carries; the state tab's
    note when the Done section moved; and the hints' entry for its key."""
    s = session(root=planted)
    s.on_started(Tier.LOOK)
    lines = [status(s)[0].split("  ")[0]]
    s.after(Tier.LOOK)
    lines.append(header_right(s)[-1])
    run = judged(planted)
    s.on_check_done(run)
    s.on_started(Tier.LOOK)
    lines.append(status(s)[0].split("  ")[0])
    observer = FakeObserver(fail=OSError(28, "inotify watch limit reached"))
    lines.append(Watcher(planted, lambda: None, observer_factory=lambda: observer).start())
    lines.append(mode_line(session()).split(";")[0])
    lines.append(mode_line(session(run_tests=True)).split(";")[0])
    lines += [samt.cli.ReplayRunner.NOT_RERUN, samt.vault.NOT_RERUN]
    done = (planted / PROJECT_STATE).read_text(encoding="utf-8").replace("## Done\n", "## Done\n- one more line\n")
    write(planted, PROJECT_STATE, done)
    header_lines, _ = state(run.report, run.inputs, load(planted))
    lines += [line for line in text(header_lines) if "changed since these verdicts" in line]
    lines.append("ctrl+l look again")
    return lines


def window_lines(planted: Path) -> list[str]:
    """The window's own lines that name a key or a tier, in every mode, before
    and after a check, busy and idle."""
    lines: list[str] = []
    for consent in (Consent(mode="manual"), BALANCED, Consent(mode="automatic", daily_limit_usd=1.0)):
        for run_tests in (False, True):
            s = session(root=planted, consent=consent, run_tests=run_tests)
            for step in ("before", "after"):
                if step == "after":
                    s.on_check_done(judged(planted))
                for tier in (None, Tier.LOOK, Tier.CHECK):
                    s.busy = tier
                    s.goal_changed = step == "after"
                    lines += [*header_right(s), *home_lines(s), *alerts(s), *status(s), hints(s), hints(s, menu=True)]
    return lines


def test_no_window_line_uses_check_for_the_free_tier(planted: Path):
    free = free_lines(planted)
    assert len(free) == 10 and all(free)
    for line in free:
        assert not CHECK_WORD.search(line), line
    assert free[:3] == ["Reading the files", "files read --:--:--", "Looking again · reading the files"]
    assert free[-1] == "ctrl+l look again"
    # Every key the window names is said beside its own word: `shift+l` never
    # beside "check", `shift+c` never beside "look", and no line says "re-check".
    for line in window_lines(planted):
        assert not re.search(r"shift\+l (?:re-?)?check", line), line
        assert not re.search(r"shift\+c look", line), line
        assert not re.search(r"\bre-?check", line), line
    # The paid tier is the check, as `samt check` is.
    s = session(root=planted)
    s.on_started(Tier.CHECK)
    assert status(s)[0].startswith("Checking (1 model call)")
    s.after(Tier.CHECK)
    s.on_check_done(judged(planted), datetime(2026, 10, 29, 9, 30))
    assert header_right(s)[1:] == ["1 check this session (0 model calls)", "checked 09:30:00"]
    assert Tier.LOOK.value == "look again" and Tier.CHECK.value == "check"


@pytest.mark.parametrize("name, price", [("planted", MODEL_CALL), ("hollow", NO_MODEL_CALL)])
def test_shift_c_on_the_hints_is_priced_by_run_price_on_a_golden(tmp_path: Path, name: str, price: str):
    # `planted` leaves prose to the model; code checks `hollow`'s goal end to end.
    root = tmp_path / name
    shutil.copytree(GOLDENS / name, root)
    s = session(root=root)
    s.on_look_done(look(View(None, None, None), root, run_tests=False, timeout=5, recheck=never))
    assert run_price(s) == price
    assert f"shift+c check ({run_price(s)})" in hints(s)
    assert f"check the project against the goal ({run_price(s)})" in "\n".join(home_lines(s))


def test_shift_r_is_retired_it_says_where_the_check_went_and_starts_nothing():
    s = session()
    assert s.on_retired() is None
    assert s.said == RETIRED == "shift+r is now shift+c: check"
    assert status(s)[0].startswith(RETIRED)
    assert s.busy is None and not s.dirty and not s.run_pending and s.note is None
    # Said once: the next pane, tab or anything that starts clears it.
    s.on_open("phases")
    assert s.said is None
    s.on_retired()
    s.on_tab("distance")
    assert s.said is None
    s.on_retired()
    s.on_started(Tier.LOOK)
    assert s.said is None and RETIRED not in status(s)[0]


@pytest.mark.anyio
async def test_shift_r_starts_nothing_and_spends_nothing(planted: Path):
    app, calls, _ = make_app(planted)
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        project, config = tree(planted), tree(config_dir())
        for pane in ("H", "P", "F", "A"):
            await pilot.press(pane, "R")
            await settle(app, pilot, lambda: app.session.said == RETIRED)
            assert RETIRED in shown(app, "#status")
        assert calls == [] and app.session.runs == 0 and app.finished == [Tier.LOOK]
        assert tree(planted) == project and tree(config_dir()) == config  # no ledger line, no history
        # The check is `shift+c`, and starting it clears the word.
        await pilot.press("C")
        await settle(app, pilot, lambda: app.session.runs == 1)
        assert calls == [planted] and app.session.said is None


# --- the frame: a header line, a sidebar, the panes, the bottom block --------------
#
# the plan, step 1. The report screen and its three derived
# views moved into the Phases pane as tabs, the tree into Files; the header's
# lines went to the header line, the alerts under it and Home; the agents'
# section became a pane. "The key map" says where every key and every view
# went, and the test below is one assertion per row of it.


def ancestors(widget) -> list[str]:
    """The ids of `widget`'s containers, nearest first."""
    found = []
    node = widget.parent
    while node is not None:
        if getattr(node, "id", None):
            found.append(node.id)
        node = node.parent
    return found


def test_the_session_opens_on_home_and_a_pane_or_a_tab_starts_nothing():
    s = session()
    assert (s.pane, s.tab, s.screen) == ("home", "report", "home")
    for pane in PANE_IDS:
        s.on_open(pane)
        assert s.pane == pane and s.busy is None and s.dirty is False
    # Phases reopens on the tab last shown there; Files is the tree.
    s.on_show("state")
    s.on_open("agents")
    s.on_open("phases")
    assert s.screen == "state"
    s.on_open("files")
    assert s.screen == "tree"
    s.on_tab("distance")
    assert (s.pane, s.screen) == ("phases", "distance")
    with pytest.raises(ValueError):
        s.on_open("report")
    with pytest.raises(ValueError):
        s.on_tab("tree")


def test_the_sidebar_names_seven_panes_in_order_each_with_its_letter():
    assert [name for _, name, _ in PANES] == [
        "Home", "Phases", "Agents", "Next", "History", "Files", "Settings",
    ]
    assert [key for _, _, key in PANES] == ["h", "p", "a", "n", "y", "f", "o"]
    # The widths: names and keys, a rail of letters, hidden.
    assert sidebar_width(120) == sidebar_width(96) == 15
    assert sidebar_width(95) == sidebar_width(60) == 4
    assert sidebar_width(59) == sidebar_width(20) == 0
    assert pane_width(80) == 80 - 4 - 2


def test_the_tab_row_marks_the_open_tab_and_shortens_when_it_does_not_fit():
    row = tab_row("state", 200)
    assert row.plain == "Phases    Report   Distance  shift+d  ▌State  shift+s   Contradictions  !   Sealed"
    short = tab_row("state", 40)
    assert short.plain == "Phases   ▌State  shift+s   ←→ more" and short.cell_len <= 40
    assert tab_row("report", 40, narrow=True).plain.endswith("tab: menu")
    # The open tab's mark is bright while the row has focus, secondary otherwise.
    mark = lambda text: next(str(s.style) for s in text.spans if text.plain[s.start:s.end] == "▌")  # noqa: E731
    assert mark(tab_row("state", 200, focused=True)) == BRIGHT
    assert mark(tab_row("state", 200)) == SECONDARY


def test_no_word_banned_from_a_screen_is_on_any_pane(planted: Path):
    from samt.screen import banned

    s = session(root=planted)
    s.inputs = load(planted)
    s.findings = ("2026-10-27 18:40  2 findings kept (the agents' opinions)",)
    lines = [header(s), *header_right(s), *alerts(s), *keys_everywhere(s)]
    for pane in ("home", "agents", "next"):
        lines += pane_lines(s, pane)
        lines.append(samt.watch.pane_title(pane, narrow=True).plain)
    s.findings = ()
    lines += pane_lines(s, "agents")
    lines.append(tab_row("report", 200, narrow=True).plain)
    # History and Settings: every tab before its read, then with what each
    # command's own function reads here, a run opened, and the window's words.
    for pane in ("history", "settings"):
        lines.append(tab_row(s.tab_of(pane), 200, narrow=True, pane=pane).plain)
        for tab in samt.watch.tab_ids(pane):
            lines += samt.watch.tab_lines(s, tab)
    history.write(planted, judged(planted).report, source="cli", run_tests=False, model=None)
    s.criterion = "2.1"
    for tab in samt.watch.READ_TABS:
        s.on_read(tab, samt.watch.read_tab(planted, tab, s.criterion))
        lines += samt.watch.tab_lines(s, tab)
        lines.append(hints(showing(s, tab)))
    s.on_open_run(0)
    lines += samt.watch.tab_lines(s, "runs")
    lines.append(hints(s))
    lines += [samt.watch.READ_FAILED, NO_HISTORY]
    lines += list(samt.chat.SCREEN_NOTES.values())
    for line in lines:
        assert banned(line) == [], line


def keys_everywhere(s: Session) -> list[str]:
    return [hints(showing(s, screen)) for screen in ("report", "tree", *DERIVED_SCREENS)] + [hints(s, menu=True)]


DERIVED_SCREENS = ("distance", "state", "contradictions")


@pytest.mark.anyio
async def test_every_row_of_the_key_map_lands_where_the_plan_says(planted: Path):
    app, calls, _ = make_app(planted, run_at_launch=True)
    async with app.run_test(size=(120, 40)) as pilot:
        # `--run` at launch: one run as the window opens, and it opens on Home.
        await settle(app, pilot, lambda: app.session.runs == 1)
        assert calls == [planted] and app.session.pane == "home"
        assert app.query_one("#panes").current == "pane-home"
        # The main screen's overview, summary lines, banner and outline: the
        # Phases pane's Report tab, the same widgets, the same lines.
        await pilot.press("P")
        await pilot.pause()
        for selector in ("#overview", "#summary", "#banner", "#lines"):
            assert "pane-phases" in ancestors(app.query_one(selector)), selector
        assert body_shown(app) == "\n".join(body(app.session))
        assert shown(app, "#summary") == "\n".join(summary(app.session))
        assert shown(app, "#banner") == "\n".join(banner(app.session))
        # The mark: the top of the sidebar.
        assert ancestors(app.query_one("#mark"))[0] == "side" and app.query_one("#mark").display
        # The header's lines: the wordmark and the runs on the header line;
        # what qualifies a verdict under it; the state file, the move and the
        # mode on Home; the mode on Settings too.
        assert shown(app, "#header") == header(app.session)
        assert "1 check this session (0 model calls)" in shown(app, "#right")
        app.session.goal_changed = True
        app.session.notes = ("a launch note",)
        app.session.problem = "FINAL_RESULT.md is missing"
        app.session.note = "automatic run held: the daily limit"
        app.session.consent = app.session.consent.model_copy(update={"paused": True})
        app._render()
        await pilot.pause()
        assert shown(app, "#alerts").split("\n") == [
            "goal changed since the last run -- the verdicts below are against the old goal; shift+c checks against the new goal",
            "paused: nothing runs on its own; Settings, Setup resumes it",
            "note: a launch note",
            "cannot read the project: FINAL_RESULT.md is missing",
            "automatic run held: the daily limit",
        ]
        app.session.goal_changed, app.session.notes, app.session.problem, app.session.note = False, (), None, None
        app.session.consent = app.session.consent.model_copy(update={"paused": False})
        app.session.behind, app.session.moved = True, "3 commits since the last full run (a1b2c3d)"
        app._render()
        await pilot.pause()
        assert not app.query_one("#alerts").has_class("-shown")
        home = shown(app, "#home")
        assert "State file  PROJECT_STATE.md behind the disk" in home
        assert "3 commits since the last full run (a1b2c3d)" in home
        assert f"Mode        {mode_words(app.session)}" in home
        # The mode on Settings too: its Setup tab, `samt setup --show`'s lines.
        await pilot.press("O")
        with samt.screen.doors(samt.watch.DOORS):  # the tab's words in the window (item 9)
            setup_shown = list(setup_lines(planted))
        await reached(
            app, pilot,
            lambda: shown(app, "#settings").splitlines() == samt.watch.reflowed(setup_shown, app._text_width()),
        )
        await pilot.press("H")
        # The agents' section: the Agents pane.
        app.session.findings = ("2026-10-27 18:40  2 findings kept (the agents' opinions)",)
        app._render()
        await pilot.pause()
        # A result stored before this window opened: what --details adds to it
        # was not kept, and the pane says so (step 16).
        assert " ".join(shown(app, "#agents").split()) == " ".join(
            " ".join([app.session.findings[0], samt.views.DETAILS_NOT_KEPT]).split()
        )
        assert "pane-agents" in ancestors(app.query_one("#agents"))
        # shift+c check (today's shift+r), shift+l look again (today's
        # shift+c), from any pane; shift+r says where the check went and
        # starts nothing.
        await pilot.press("H", "C")
        await settle(app, pilot, lambda: app.session.runs == 2)
        await pilot.press("L")
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 2)
        assert calls == [planted, planted]
        await pilot.press("R")
        await settle(app, pilot, lambda: app.session.said == RETIRED)
        assert RETIRED in shown(app, "#status") and app.session.runs == 2
        assert calls == [planted, planted] and finished(app, Tier.LOOK) == 2
        # shift+t: the Files pane. shift+d, shift+s, !: Phases on that tab.
        for key, pane, screen in (
            ("T", "files", "tree"),
            ("D", "phases", "distance"),
            ("S", "phases", "state"),
            ("exclamation_mark", "phases", "contradictions"),
        ):
            await pilot.press("H", key)
            await pilot.pause()
            assert (app.session.pane, app.session.screen) == (pane, screen), key
            assert app.query_one("#panes").current == f"pane-{pane}"
            # The same key again: the Report tab. Escape: focus to the sidebar.
            await pilot.press(key)
            await pilot.pause()
            assert app.session.screen == "report", key
            await pilot.press("escape")
            await pilot.pause()
            assert app.query_one("#sidebar").has_focus and app.session.screen == "report"
        # / asks, and Escape leaves the field: unchanged.
        await pilot.press("slash")
        assert app.query_one("#ask", Input).has_focus
        await pilot.press("escape")
        assert not app.query_one("#ask", Input).has_focus
        # ↑↓ and Enter fold and unfold inside each pane: the outline's.
        await pilot.press("P")
        await pilot.pause()
        outline = app.query_one("#lines", Outline)
        assert outline.has_focus
        phase_one = outline.cursor_node
        assert phase_one.data[0] == "phase" and not phase_one.is_expanded
        await pilot.press("enter")
        await pilot.pause()
        assert phase_one.is_expanded
        # The peek and the chat transcript: the bottom block, under every pane.
        assert ancestors(app.query_one("#peek"))[0] == "main"
        assert "bottom" in ancestors(app.query_one("#chat"))
        assert [child.id for child in app.query_one("#main").children] == ["panes", "peek", "bottom"]
        assert app.query_one("#bottom").region.y >= app.query_one("#panes").region.bottom
        # A chat turn is told the pane's name (and tab), and what it shows.
        # (The checks above read the store again, which holds nothing here.)
        app.session.findings = ("2026-10-27 18:40  2 findings kept (the agents' opinions)",)
        await pilot.press("A")
        await pilot.pause()
        assert app.session.chat_view(5, app.screen_text()).screen == "agents"
        assert app.screen_text().splitlines() == [
            app.session.findings[0],
            "",
            samt.views.DETAILS_NOT_KEPT,
            "",
            samt.views.AGENTS_AGAIN_WORDS,
        ]
        assert set(samt.chat.SCREEN_NOTES) >= {"report", "tree", *DERIVED_SCREENS} | (
            set(PANE_IDS) - {"phases", "files", "history", "settings"}
        ) | set(samt.watch.READ_TABS)
        # shift+q quits: unchanged.
        await pilot.press("Q")
        await pilot.pause()
    assert app.return_code == 0


@pytest.mark.anyio
async def test_the_sidebar_arrows_open_the_pane_and_right_or_enter_moves_into_it(planted: Path):
    # Decided 2026-11-04 (the plan, item 2), replacing
    # 2026-10-29's "the highlight moving does not change the pane".
    app, calls, _ = make_app(planted)
    async with app.run_test(size=(120, 40)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        sidebar = app.query_one("#sidebar", ListView)
        assert sidebar.has_focus and sidebar.index == 0
        # ↑↓ open the highlighted pane; focus stays on the sidebar.
        await pilot.press("down", "down")
        await pilot.pause()
        assert sidebar.index == 2 and app.session.pane == "agents"
        assert app.query_one("#panes").current == "pane-agents" and sidebar.has_focus
        assert app.query_one("#side-agents").has_class("-open")
        assert not app.query_one("#side-home").has_class("-open")
        # Enter moves focus into it.
        await pilot.press("enter")
        await pilot.pause()
        assert app.session.pane == "agents" and app.query_one("#agents-rows").has_focus
        # ← from the pane returns to the sidebar; so does Escape.
        await pilot.press("left")
        await pilot.pause()
        assert sidebar.has_focus and app.session.pane == "agents"
        # → moves into the pane as Enter does: Phases' outline, Files' tree.
        await pilot.press("up", "right")
        await pilot.pause()
        assert app.session.pane == "phases" and app.query_one("#lines").has_focus
        await pilot.press("escape", "down", "down", "down", "down", "enter")
        await pilot.pause()
        assert app.session.pane == "files" and app.query_one("#tree").has_focus
        # ↑↓ open every pane in turn, and ← returns from each pane's widget.
        await pilot.press("left")
        for index, (pane, _, _) in enumerate(PANES):
            sidebar.index = index
            await pilot.pause()
            assert app.session.pane == pane and sidebar.has_focus, pane
            await pilot.press("right")
            await pilot.pause()
            assert not sidebar.has_focus, pane
            await pilot.press("left")
            await pilot.pause()
            assert sidebar.has_focus, (pane, app.focused)
        # Each pane's letter opens it from every pane, lowercase or capital,
        # the highlight following.
        for start, _, _ in PANES:
            for pane, _, key in PANES:
                for typed in (key, key.upper()):
                    app.session.on_open(start)
                    app._render()
                    await pilot.press(typed)
                    await pilot.pause()
                    assert app.session.pane == pane, (start, typed)
                    assert sidebar.index == PANE_IDS.index(pane)
        # The hints follow focus: the sidebar's keys there, the pane's in it.
        await pilot.press("escape")
        await pilot.pause()
        assert shown(app, "#hints").startswith(MENU_HINTS)
        await pilot.press("P")
        await pilot.pause()
        assert shown(app, "#hints").startswith("enter fold")
    assert calls == []


@pytest.mark.anyio
async def test_the_tab_row_moves_between_tabs_with_the_arrows(planted: Path):
    app, calls, _ = make_app(planted)
    async with app.run_test(size=(120, 40)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("P", "shift+tab")
        await pilot.pause()
        tabs = app.query_one("#tabs")
        assert tabs.has_focus and "▌Report" in shown(app, "#tabs")
        for screen in ("distance", "state", "contradictions", "sealed", "sealed"):
            await pilot.press("right")
            await pilot.pause()
            assert app.session.screen == screen and tabs.has_focus
        for screen in ("contradictions", "state", "distance", "report", "report"):
            await pilot.press("left")
            await pilot.pause()
            assert app.session.screen == screen
        assert "▌Report" in shown(app, "#tabs")
    assert calls == []


@pytest.mark.anyio
async def test_the_sidebar_is_full_at_120_a_rail_at_80_and_hidden_at_50_until_tab(planted: Path):
    app, calls, _ = make_app(planted)
    async with app.run_test(size=(120, 40)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        side = app.query_one("#side")
        assert app.screen.has_class("-wide") and side.region.width == 15
        text, _ = frame(app)
        assert "Settings  o" in text and "Phases    p" in text
        await pilot.resize_terminal(80, 30)
        await settle(app, pilot, lambda: resized(app, 80, 30))
        assert app.screen.has_class("-rail") and side.region.width == 4
        assert not app.query_one("#side-home .name").display and app.query_one("#side-home .letter").display
        assert not app.query_one("#mark").display
        # The rail takes keys as the full sidebar does.
        await pilot.press("down", "enter")
        await pilot.pause()
        assert app.session.pane == "phases"
        await pilot.resize_terminal(50, 30)
        await settle(app, pilot, lambda: resized(app, 50, 30))
        assert app.screen.has_class("-narrow") and not side.display
        assert shown(app, "#tabs").endswith("tab: menu")
        # Tab opens the sidebar over the pane; Escape closes it.
        await pilot.press("tab")
        await pilot.pause()
        assert side.display and app.query_one("#sidebar").has_focus
        assert app.query_one("#panes").region.x == 0  # over the pane, not beside it
        await pilot.press("escape")
        await pilot.pause()
        assert not side.display and app.query_one("#lines").has_focus
        # Enter picks an item and closes it.
        await pilot.press("tab")
        await pilot.pause()
        sidebar = app.query_one("#sidebar", ListView)
        sidebar.index = PANE_IDS.index("history")
        await pilot.press("enter")
        await pilot.pause()
        assert app.session.pane == "history" and not side.display
        assert app.focused is not None and "pane-history" in ancestors(app.focused)
        # Escape in a pane does not open it: Tab does.
        await pilot.press("escape")
        await pilot.pause()
        assert not side.display
        await pilot.resize_terminal(120, 40)
        await settle(app, pilot, lambda: resized(app, 120, 40))
        assert side.display and side.region.width == 15
    assert calls == []


# --- Home in the window (step 2 of the plan) -----------------------
#
# Home is `views.home` over what the session holds; these tests pin what the
# look reads for it, the three readers it goes through in `cli.py`, and that
# Enter on a row opens where the row says and starts nothing.


HOME_AGENTS = samt.views.Agents(
    moment="2026-10-27 18:40",
    standing="complete; 1 kept",
    opinions=(samt.views.Opinion("drift", "app/telemetry.py", "sends the report to a server"),),
)


def test_a_look_names_the_missing_files_and_home_says_there_is_no_goal(planted: Path):
    (planted / "FINAL_RESULT.md").unlink()
    looked = look(View(None, None, None), planted, run_tests=False, timeout=5, recheck=never)
    assert looked.missing == ("FINAL_RESULT.md",) and looked.inputs is None
    s = session(root=planted)
    s.on_look_done(looked)
    lines = home_lines(s)
    assert lines[0].startswith("This folder has no goal yet.")
    # Not set up: the guide's row first (the plan), then the file.
    assert "1  " + samt.views.SET_UP_FOLDER_WORDS in lines
    assert "2  create FINAL_RESULT.md (free; nothing that exists is changed)" in lines
    # A goal that reads is not a folder with no goal.
    write(planted, "FINAL_RESULT.md", "# goal\n\n## Phase 1 -- Models\n- `src/app/models.py` exists\n")
    s.on_look_done(look(View(None, None, None), planted, run_tests=False, timeout=5, recheck=never))
    assert s.missing == () and home_lines(s)[0].startswith("Goal ")


def test_a_look_says_when_the_goal_is_still_the_scaffold_and_home_offers_the_draft(planted: Path):
    from datetime import date

    from samt.init import goal_text

    assert look(View(None, None, None), planted, run_tests=False, timeout=5, recheck=never).scaffold is False
    write(planted, "FINAL_RESULT.md", goal_text("app", None, date(2026, 10, 29)))
    looked = look(View(None, None, None), planted, run_tests=False, timeout=5, recheck=never)
    assert looked.scaffold is True and looked.inputs is not None
    s = session(root=planted, consent=Consent(mode="manual", set_at="2026-10-29T10:00:00Z"))
    s.on_look_done(looked)
    rows = samt.views.start_here(home_facts(s))
    assert rows[0].words.startswith("describe what you are building; samt drafts the goal")
    assert rows[1].runs == samt.views.CHECK_RUNS


def test_a_look_relays_the_record_and_the_agents_through_the_cli(planted: Path):
    record = ("2026-10-27 18:31", "The checks: phase 2 of 2, 1 of 3 criteria met")
    looked = look(
        View(None, None, None), planted, run_tests=False, timeout=5, recheck=never,
        on_record=lambda root: record, agents=lambda root: HOME_AGENTS,
    )
    assert looked.on_record == record and looked.agents == HOME_AGENTS
    s = session(root=planted)
    s.on_look_done(looked)
    checks = dict(home_status(home_facts(s)))["Checks"]
    assert checks == ("on record, 2026-10-27 18:31 (issued then, against the disk as it was then)", record[1])
    lines = home_lines(s)
    assert "Agents      2026-10-27 18:40: complete; 1 kept (the agents' opinions)" in lines
    assert "drift  on app/telemetry.py: sends the report to a server" in lines
    # Before the session's first check the record is display; after it, the
    # session's own report is what Home summarises.
    s.on_check_done(judged(planted), datetime(2026, 10, 29, 14, 2))
    assert dict(home_status(home_facts(s)))["Checks"][1] == "checked 14:02:00"


def test_on_record_is_the_newest_entry_and_its_summary_line(planted: Path):
    from samt import history
    from samt.report import summary_line
    from samt.screen import moment

    assert samt.cli.on_record(planted) is None
    run = judged(planted)
    samt.cli.record(planted, run, source="cli", run_tests=False)
    (entry,), _ = history.read(planted)
    assert samt.cli.on_record(planted) == (moment(entry.at), summary_line(run.report))


def test_next_named_counts_what_samt_next_would_write_less_what_was_deleted(planted: Path):
    from samt import instructions
    from samt.trust import key

    run = judged(planted)
    found, _ = instructions.candidates(
        run.inputs, run.report, report_at=instructions.now_at(), result=None, warning=None, pair=None
    )
    assert len(found) >= 2
    assert samt.cli.next_named(planted, run.inputs, run.report) == len(found)
    assert samt.cli.next_named(planted, None, run.report) == 0
    # No report in the session and none on record: nothing the checks found.
    assert samt.cli.next_named(planted, run.inputs, None) == 0
    first = found[0]
    instructions.write(
        planted,
        instructions.Instruction(
            project=key(planted), id=first.id, kind=first.fact.kind, phase=first.fact.phase,
            criterion=first.fact.criterion, bounds=first.bounds, fact=first.fact, version=first.version,
            text="deleted", template=True, state="deleted", at=instructions.now_at(),
        ),
    )
    assert samt.cli.next_named(planted, run.inputs, run.report) == len(found) - 1
    # The newest recorded report stands in for a session that has not checked.
    samt.cli.record(planted, run, source="cli", run_tests=False)
    assert samt.cli.next_named(planted, run.inputs, None) == len(found) - 1
    # The Next pane's words for them: each as its `[1 of N]` title names it,
    # with its fact's kind and phase read from the candidate (item 11).
    assert samt.cli.next_candidates(planted, run.inputs, run.report) == tuple(
        samt.views.Named(each.fact.kind, each.fact.phase, f"{instructions.screen_kind(each.fact.kind)}, {each.fact.where}")
        for each in found[1:]
    )


def test_next_store_reads_samt_next_s_store_back_and_writes_nothing(planted: Path):
    from samt import instructions
    from samt.screen import moment
    from samt.trust import key
    from samt.views import KeptInstruction, NextStore

    assert samt.cli.next_store(planted) == NextStore()
    run = judged(planted)
    first, second = instructions.candidates(
        run.inputs, run.report, report_at=instructions.now_at(), result=None, warning=None, pair=None
    )[0][:2]

    def stored(candidate, state: str) -> Path:
        return instructions.write(
            planted,
            instructions.Instruction(
                project=key(planted), id=candidate.id, kind=candidate.fact.kind, phase=candidate.fact.phase,
                criterion=candidate.fact.criterion, bounds=candidate.bounds, fact=candidate.fact,
                version=candidate.version, text="the text", template=True, state=state, at="2026-10-28T14:09:00Z",
            ),
        )

    path = stored(first, "pending")
    stored(second, "deleted")
    marked = instructions.mark(planted, path, instructions.read(planted)[0][0][1], state="cancelled", at="2026-10-28T14:30:00Z", reason="it changed")
    before = sorted((each.name, each.read_bytes()) for each in instructions.directory(planted).iterdir())
    store = samt.cli.next_store(planted)
    assert store == NextStore(
        (
            KeptInstruction("cancelled", marked.where, instructions.screen_kind(first.fact.kind), moment("2026-10-28T14:09:00Z"), moment("2026-10-28T14:30:00Z"), "it changed"),
            KeptInstruction("deleted", second.fact.where, instructions.screen_kind(second.fact.kind), moment("2026-10-28T14:09:00Z")),
        )
    )
    # Read only: not even the `reported` flag, which is `samt next`'s to set.
    assert sorted((each.name, each.read_bytes()) for each in instructions.directory(planted).iterdir()) == before
    # A file samt did not write is a note, as `samt next` says it.
    (instructions.directory(planted) / "zz.json").write_text("{}", encoding="utf-8")
    assert any("skipped" in note for note in samt.cli.next_store(planted).notes)


@pytest.mark.anyio
async def test_home_rows_open_where_they_say_and_start_nothing(planted: Path):
    app, calls, _ = make_app(planted)
    async with app.run_test(size=(120, 40)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        # Enter on the sidebar's Home: focus on its rows, past the title.
        await pilot.press("enter")
        await pilot.pause()
        todo = app.query_one("#todo", ListView)
        assert app.focused is todo and shown(app, "#hints").startswith("enter set it up  shift+c check")
        items = list(todo.children)
        assert isinstance(items[0], samt.watch.TitleItem) and items[0].disabled
        assert todo.highlighted_child is items[1]
        # The first row is the guide, for the setup this folder never answered
        # (the plan); the check's row is the key's own,
        # and Enter on it checks too. The last is the note this folder's
        # coding agent has not been given, under "Needs you".
        rows = [item.todo for item in items if isinstance(item, samt.watch.TodoItem)]
        assert [row.does for row in rows] == ["set it up", "check", "open Agents", "add it"]
        assert rows[0].runs == "guide" and rows[-1].runs == "note"
        # The agents' row opens their pane, and runs nothing there. Waited for
        # the pane itself: opening it starts nothing, so "quiet" held before
        # Enter's message reached the window -- failed so once under load.
        await pilot.press("down", "down", "enter")
        await settle(app, pilot, lambda: app.session.screen == "agents")
        assert calls == []
        # The check's row: Enter checks, as its line says (the plan, item 3).
        await pilot.press("h")
        await reached(app, pilot, lambda: app.focused is todo)
        check_row = next(item for item in todo.children if isinstance(item, samt.watch.TodoItem) and item.todo.runs == samt.views.CHECK_RUNS)
        todo.index = list(todo.children).index(check_row)
        await pilot.pause()
        await pilot.press("enter")
        await settle(app, pilot, lambda: app.session.runs == 1)
        assert calls == [planted] and app.session.screen == "home"
        # After a check: "Needs you", the contradiction first; Enter opens
        # Phases on its Contradictions tab.
        await pilot.press("H")
        await pilot.pause()
        assert app.focused is todo
        # The guide's row stays first while the folder is not set up.
        assert todo.highlighted_child.todo.runs == "guide"
        contradicted = next(item for item in todo.children if isinstance(item, samt.watch.TodoItem) and item.todo.words == samt.views.CONTRADICTED_WORDS)
        todo.index = list(todo.children).index(contradicted)
        await pilot.pause()
        await pilot.press("enter")
        await pilot.pause()
        assert app.session.screen == "contradictions" and app.session.pane == "phases"
        assert calls == [planted]
        # The instructions row opens Next.
        await pilot.press("H")
        await pilot.pause()
        named = [item for item in todo.children if isinstance(item, samt.watch.TodoItem) and item.todo.opens == "next"]
        assert named and app.session.named >= 1
        todo.index = list(todo.children).index(named[0])
        await pilot.press("enter")
        await pilot.pause()
        assert app.session.screen == "next" and calls == [planted]


# --- History and Settings: each command's own lines, read when a tab opens -----------


def test_history_and_settings_open_on_their_first_tab_and_keep_the_one_left():
    s = session()
    s.on_open("history")
    assert s.screen == "runs" and s.pane == "history"
    s.on_open("settings")
    assert s.screen == "setup"
    s.on_pane_tab("history", "spend")
    s.on_pane_tab("settings", "hooks")
    s.on_open("home")
    s.on_open("history")
    assert s.screen == "spend"
    s.on_open("settings")
    assert s.screen == "hooks"
    assert s.tab_of("phases") == "report"
    with pytest.raises(ValueError):
        s.on_pane_tab("history", "setup")


def test_a_tab_says_reading_until_its_read_comes_back_and_never_no_run():
    s = session()
    for tab in samt.watch.READ_TABS:
        if tab != "criterion":
            assert samt.watch.tab_lines(s, tab) == [samt.watch.READING]
    assert samt.watch.tab_lines(s, "criterion") == [samt.watch.CRITERION_ASK]
    s.criterion = "2.1"
    assert samt.watch.tab_lines(s, "criterion")[-1] == samt.watch.READING
    s.on_read("runs", None)
    assert samt.watch.tab_lines(s, "runs") == [NO_HISTORY]
    s.on_read("setup", ("a", "b"))
    assert samt.watch.tab_lines(s, "setup") == ["a", "b"]  # the rows under them start setup


def test_a_run_opened_shows_its_report_and_its_own_keys(planted: Path):
    history.write(planted, judged(planted).report, source="cli", run_tests=False, model=None)
    s = showing(session(root=planted), "runs")
    s.on_read("runs", samt.cli.history_runs(planted))
    assert hints(s).startswith("enter open the run")
    s.on_open_run(0)
    assert samt.watch.tab_lines(s, "runs") == samt.views.recorded_lines(s.history.rows[0])
    assert hints(s).startswith(samt.watch.OPENED_RUN_ENTER)
    # A later read with no run left closes the one opened.
    s.on_read("runs", None)
    assert s.opened_run is None


@pytest.mark.anyio
async def test_history_shows_the_runs_opens_one_and_reads_each_tab(planted: Path):
    app, calls, _ = make_app(planted)
    async with app.run_test(size=(120, 40)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("Y")
        await reached(app, pilot, lambda: app.session.history_read)
        assert shown(app, "#history") == NO_HISTORY
        await pilot.press("C")
        await settle(app, pilot, lambda: app.session.runs == 1)
        # The check wrote its entry; the open History tab read it again.
        await reached(app, pilot, lambda: app.session.history is not None and app.query_one("#runs").display)
        runs = samt.cli.history_runs(planted)
        assert app.session.history.lines() == runs.lines()
        assert shown(app, "#runs-head").splitlines() == list(runs.head)
        listed = app.query_one("#runs", ListView)
        await reached(app, pilot, lambda: app.focused is listed)
        assert listed.index == len(runs.rows) - 1
        project, config = tree(planted), tree(config_dir())
        # Enter on a run: its report as recorded, under the words that say so.
        await pilot.press("enter")
        await reached(app, pilot, lambda: app.session.opened_run == 0 and app.query_one("#history-scroll").has_focus)
        assert shown(app, "#history").splitlines() == samt.views.recorded_lines(runs.rows[0])
        assert app.screen_text().splitlines() == samt.views.recorded_lines(runs.rows[0])
        # Enter again: the table.
        await pilot.press("enter")
        await reached(app, pilot, lambda: app.session.opened_run is None and listed.has_focus)
        # The tab row: right is Criterion, its field, every key typing in it.
        app.query_one("#tabs-history").focus()
        await pilot.press("right")
        await reached(app, pilot, lambda: app.session.screen == "criterion")
        assert "▌Criterion" in shown(app, "#tabs-history")
        app.query_one("#criterion", Input).focus()
        await pilot.press("C", "2", "full_stop", "1")
        assert app.query_one("#criterion", Input).value == "C2.1" and app.session.busy is None
        await pilot.press("home", "delete", "enter")
        await reached(app, pilot, lambda: "criterion" in app.session.read)
        assert app.session.read["criterion"] == samt.cli.history_criterion(planted, "2.1")
        assert shown(app, "#criterion-ask") == samt.watch.CRITERION_ASK
        assert shown(app, "#history").splitlines() == list(samt.cli.history_criterion(planted, "2.1"))
        # Right again: Spend.
        app.query_one("#tabs-history").focus()
        await pilot.press("right")
        await reached(app, pilot, lambda: "spend" in app.session.read)
        assert app.session.read["spend"] == samt.cli.history_spend(planted)
        # Reading wrote nothing and called nothing.
        assert tree(planted) == project and tree(config_dir()) == config
        assert calls == [planted]


SETUP_ROWS = (samt.views.SETUP_WORDS, samt.views.PAUSE_WORDS, samt.views.PAUSE_ALL_WORDS)
"""The Setup tab's rows in a folder set up and not paused."""

HOOKS_ROWS = (samt.views.HOOKS_INSTALL_WORDS, samt.views.HOOKS_REMOVE_WORDS)
"""The Hooks tab's rows."""

MEASURE_ROWS = (samt.views.MEASURE_WORDS, samt.views.MEASURE_AGENTS_WORDS)
"""The Measure tab's rows."""


@pytest.mark.anyio
async def test_settings_shows_each_command_s_lines_and_the_command_to_type(planted: Path):
    app, calls, _ = make_app(planted)
    async with app.run_test(size=(120, 40)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        project, config = tree(planted), tree(config_dir())
        await pilot.press("O")
        # Each tab read in the window's words for the commands it has a door for (item 9).
        with samt.screen.doors(samt.watch.DOORS):
            expected = {
                "setup": list(samt.cli.setup_lines(planted)),
                "health": list(samt.cli.health_lines(planted)),
                "measure": list(samt.cli.measure_lines(planted)),
                "hooks": [*samt.cli.hooks_lines(planted), *samt.watch.MCP],
            }
        for at, (tab, lines) in enumerate(expected.items()):
            if at:
                app.query_one("#tabs-settings").focus()
                await pilot.press("right")
            await reached(app, pilot, lambda: app.session.screen == tab and tab in app.session.read)
            # The command's lines, broken at the pane's width; whole for the chat.
            assert shown(app, "#settings").splitlines() == samt.watch.reflowed(lines, app._text_width()), tab
            # The rows that start a command are on the screen the chat is shown.
            rows = {
                "setup": list(SETUP_ROWS),
                "health": ["", samt.views.PROBE_WORDS],
                "measure": list(MEASURE_ROWS),
                "hooks": list(HOOKS_ROWS),
            }
            rows = rows.get(tab, [])
            assert app.screen_text().splitlines() == [*lines, *rows]
            assert app.session.chat_view(5, app.screen_text()).screen == tab
        assert tree(planted) == project and tree(config_dir()) == config
        assert calls == []


@pytest.mark.anyio
async def test_a_read_that_raises_is_said_on_its_tab_and_kept_for_stderr(planted: Path):
    def broken(root, tab, criterion="", *, health=None):
        raise RuntimeError("a bug")

    app, _, _ = make_app(planted, read=broken)
    async with app.run_test(size=(120, 40)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("Y")
        await reached(app, pilot, lambda: app.session.history_read)
        assert shown(app, "#history") == samt.watch.READ_FAILED
        assert app.session.crashes and "a bug" in app.session.crashes[-1]
        await pilot.press("O")
        await reached(app, pilot, lambda: "setup" in app.session.read)
        assert shown(app, "#settings").startswith(samt.watch.READ_FAILED)


@pytest.mark.anyio
async def test_no_colour_outside_the_palette_on_any_tab_of_history_or_settings(planted: Path, monkeypatch):
    monkeypatch.delenv("NO_COLOR", raising=False)
    app, _, _ = make_app(planted)
    async with app.run_test(size=(100, 40)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("C")
        await settle(app, pilot, lambda: app.session.runs == 1)
        seen: dict[str, set[str]] = {}

        def read(tab: str) -> bool:
            if tab == "runs":
                return app.session.history_read
            return tab == "criterion" or tab in app.session.read

        for pane, key in (("history", "Y"), ("settings", "O")):
            await pilot.press(key)
            for at, tab in enumerate(samt.watch.tab_ids(pane)):
                if at:
                    # Directly: a read finishing moves focus off the tab row, so
                    # a key sent there can land elsewhere. The keys have their
                    # own tests; this one is about the colours on each tab.
                    app.action_step_tab(1, pane)
                await reached(app, pilot, lambda: app.session.screen == tab and read(tab))
                seen[tab] = frame(app)[1]
        await pilot.press("Y")
        app.action_step_tab(-2, "history")
        await reached(app, pilot, lambda: app.query_one("#runs").display)
        app.query_one("#runs").focus()
        await pilot.press("enter")
        await reached(app, pilot, lambda: app.session.opened_run is not None)
        seen["opened run"] = frame(app)[1]
    for screen, colours in seen.items():
        assert colours <= PALETTE, (screen, sorted(colours - PALETTE))


def test_a_command_s_line_breaks_at_the_pane_under_its_own_column_and_keeps_its_words():
    doctor_line = "  ok    endpoint    openrouter at https://openrouter.ai/api/v1 (default; no key exported or stored)"
    prose = "  `samt pause` in a terminal stops everything automatic here; `samt resume` starts it again"
    broken = samt.watch.reflowed([doctor_line, prose, "short"], 60)
    assert broken == [
        "  ok    endpoint    openrouter at",
        "                    https://openrouter.ai/api/v1 (default;",
        "                    no key exported or stored)",
        "  `samt pause` in a terminal stops everything automatic",
        "  here; `samt resume` starts it again",
        "short",
    ]
    assert all(len(line) <= 60 for line in broken)
    # Nothing is rewritten: the words are the command's, in order.
    assert " ".join(" ".join(broken).split()) == " ".join(" ".join([doctor_line, prose, "short"]).split())
    # A word longer than the pane stays whole.
    assert samt.watch.reflowed(["  key  " + "C:/" + "x" * 80], 40)[-1].endswith("x" * 80)


def test_a_line_wider_than_the_command_s_width_is_never_joined_to_the_next():
    """Regression (step 7): `reflowed` rejoins a line `screen.wrap` broke, and
    took the hooks' notes -- each printed whole, wider than 80 -- for broken
    ones, so after an install every `samt:` line ran into one paragraph."""
    notes = [
        "samt: .git/hooks/pre-commit: pre-commit hook installed (runs `samt hooks --pre-commit`: the free state check)",
        "samt: .claude/settings.local.json: Stop hook installed (runs the free sync check; never a model)",
        "samt: note: the next commit will ask for `samt sync --write`",
    ]
    drawn = samt.watch.reflowed(notes, 76)
    # Each note starts a line of its own, and no word is lost or moved.
    assert [line for line in drawn if line.startswith("samt: ")] == [
        next(line for line in drawn if note.startswith(line)) for note in notes
    ]
    assert len([line for line in drawn if line.startswith("samt: ")]) == 3
    assert " ".join(" ".join(drawn).split()) == " ".join(" ".join(notes).split())
    # A line `screen.wrap` broke at 80 is still put back together before a
    # narrower pane breaks it: one paragraph, broken once.
    wrapped = samt.screen.wrap("word " * 30)
    assert len(wrapped) == 2
    whole = "  " + " ".join(["word"] * 30)
    assert samt.watch.reflowed(wrapped, 60) == textwrap.wrap(whole, 60, subsequent_indent="  ")


# --- the conversation: a command's body run in a pane (step 4) -----------------------
#
# A command started from the window runs its own body (`cli.sync_body`,
# `cli.pause_or_resume`, ...) on the worker with a pane's `Talk`
# (`watch.Bridge`): its lines in the pane in order, its questions answered in
# the pane's field, Escape as end of input. `test_talk` proves each body says
# everything through its `Talk`; these prove the pane shows it.


def test_a_conversation_is_one_at_a_time_and_keeps_its_lines_in_order():
    s = session()
    assert s.on_talk("home", "samt sync --write") is Tier.COMMAND
    s.on_started(Tier.COMMAND)
    # Nothing else starts while it holds the worker, and the note names it.
    assert s.on_talk("setup", "samt pause") is None
    assert s.note == "busy (samt sync --write); press enter again when it is done"
    assert s.on_check_requested() is None
    assert s.note == "busy (samt sync --write); press shift+c again when it is done"
    assert s.talks.keys() == {"home"}
    talked = s.talks["home"]
    # `print`'s pieces become lines; a line still being printed is the
    # question's start, as on a terminal.
    s.on_said("samt: one\nsamt: tw")
    s.on_said("o\n")
    s.on_said("A title ")
    s.on_asked("Send it? [y/N] ", secret=False)
    assert talked.shown() == ["samt sync --write", "samt: one", "samt: two", "A title Send it? [y/N] "]
    assert s.waiting is talked
    assert status(s)[0] == "Waiting for your answer"
    s.on_answered("y")
    assert talked.lines[-1] == "A title Send it? [y/N] y" and s.waiting is None
    assert status(s)[0].startswith("Syncing PROJECT_STATE.md")
    # A hidden answer is handed on and kept nowhere: the line is the prompt.
    s.on_asked("Key: ", secret=True)
    assert talked.secret
    s.on_answered("sk-or-a-key-typed")
    assert talked.lines[-1] == "Key: " and not talked.secret
    assert "sk-or-a-key-typed" not in repr(s.talks)
    # A prompt of several lines: the lines before the last are the pane's,
    # the last one waits, as on a terminal.
    s.on_asked("Check the key\n  Does:   one call\nSend it? [y/N] ", secret=False)
    assert talked.lines[-2:] == ("Check the key", "  Does:   one call") and talked.asking == "Send it? [y/N] "
    s.on_answered("n")
    assert talked.lines[-1] == "Send it? [y/N] n"
    # End of input leaves the prompt alone on its line.
    s.on_asked("Again? [y/N] ", secret=False)
    s.on_answered(None)
    assert talked.lines[-1] == "Again? [y/N] "
    s.on_said("samt: done")
    s.on_talk_done(0)
    assert talked.code == 0 and talked.lines[-1] == "samt: done" and s.talking is None
    # What it wrote is read again: a free look follows, never a check.
    assert s.after(Tier.COMMAND) is Tier.LOOK
    assert s.talks["home"] is talked  # its lines stay until the next one starts here


def test_a_conversation_that_raised_is_a_bug_kept_and_the_pane_keeps_its_lines():
    s = session()
    s.on_talk("home", "samt sync --write")
    s.on_started(Tier.COMMAND)
    s.on_said("samt: a line\n")
    s.on_error(Tier.COMMAND, RuntimeError("boom"))
    assert s.note == "samt sync --write: internal error, this is a bug in Samt (details on stderr after q)"
    assert "boom" in s.crashes[-1]
    assert s.talks["home"].failed and s.talks["home"].lines == ("samt: a line",) and s.talking is None


def test_a_question_waiting_in_another_pane_comes_in_front_and_no_line_says_it_waits():
    """the plan, item 1: a waiting question is always in
    front, so no line under the header needs to say one waits elsewhere."""
    s = session()
    showing(s, "setup")
    s.on_talk("setup", "samt setup")
    s.on_started(Tier.COMMAND)
    s.on_asked("Mode [manual]: ", secret=False)
    assert not s.on_front()  # already in front
    s.pane = "home"
    assert s.on_front() and s.screen == "setup" and s.pane == "settings"
    assert not any("waiting for your answer" in line for line in alerts(s))
    assert s.gated
    # On a tab of Phases: that tab, not the one last shown there.
    other = session()
    other.pane, other.tab = "phases", "distance"
    other.on_talk("report", "samt check --deep")
    other.on_started(Tier.COMMAND)
    other.on_asked("Run it? [y/N] ", secret=False)
    other.pane = "home"
    assert other.on_front() and other.screen == "report" and other.pane == "phases"
    assert samt.watch.pane_of("setup") == "settings" and samt.watch.screen_words("home") == "Home"


def test_the_answer_field_hints_say_escape_is_never_a_yes():
    assert hints(session(), answering=True) == f"{samt.watch.ANSWER_HINTS}  ctrl+q quit"
    assert "esc no answer (never a yes)" in samt.watch.ANSWER_HINTS


def behind_on_disk(root: Path) -> None:
    """The state file's derived part written, then a file added: behind."""
    from samt.sync import plan, write

    write(plan(root))
    (root / "src" / "app" / "extra.py").write_text("def extra():\n    return 1\n", encoding="utf-8")


def conversation_lines(app, widget: str) -> list[str]:
    """A conversation's lines as the command printed them; the widget draws
    each broken at the pane's width under its own column (`reflowed`)."""
    screen = {"#talk-home": "home", "#talk-agents": "agents", "#talk-next": "next"}.get(widget, app.session.settings_tab)
    talked = app.session.talks[screen]
    lines = talked.shown()
    # Broken again only where the command's own `screen.wrap` broke (step 14).
    width = app._text_width() - 2
    drawn = [lines[0], *samt.watch.reflowed(lines[1:], width, talked.breaks)]
    # Once it ended, a count line carries its mark in its first column (step
    # 16): the rows drawn, and with every mark taken back off, the lines.
    rows = samt.watch.conversation_rows(talked, width)
    assert shown(app, f"{widget} .transcript").splitlines() == [row.text for row in rows]
    unmarked = [row for row in rows if not row.kept]
    assert len(unmarked) == len(drawn)
    for row, line in zip(unmarked, drawn):
        if row.count is None:
            assert row.text == line
        else:
            # The mark in an indented line's first column, else before it.
            assert row.text[0] in samt.watch.FOLD_MARK.values()
            assert line in (" " + row.text[1:], row.text[2:])
    return lines


@pytest.mark.anyio
@pytest.mark.parametrize("width", [80, 100, 120])
async def test_a_contradictions_failure_line_is_said_once_under_it(planted: Path, width: int):
    """A trial of 2026-11-21: two checks of one missing file both say
    "src/app/report.py does not exist", and the Phases pane said it twice
    under the contradiction and twice under its claim. Once is right."""
    app, _, _ = make_app(planted)
    async with app.run_test(size=(width, 50)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("C")
        await settle(app, pilot, lambda: app.session.runs == 1)
        await pilot.press("P")
        await pilot.pause()
        lines = app.screen_text().splitlines()
        said = [line.strip() for line in lines if line.strip() == "- src/app/report.py does not exist"]
        assert len(said) == 2  # once under the contradiction, once under its claim
        for at, line in enumerate(lines[:-1]):
            assert not (line.strip() == lines[at + 1].strip() == "- src/app/report.py does not exist"), at


@pytest.mark.anyio
async def test_after_a_command_on_home_the_next_step_row_is_on_screen_and_highlighted(planted: Path):
    """A trial of 2026-11-21: a command's lines under Home squeezed its rows,
    and the highlight, moved to the row that slid into the place of the one
    Enter ran, scrolled the *Next step* row off the pane at 80 by 24."""
    behind_on_disk(planted)
    app, _, _ = make_app(planted)
    async with app.run_test(size=(80, 24)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("C")
        await settle(app, pilot, lambda: app.session.runs == 1)
        await pilot.press("H")
        await pilot.pause()
        todo = app.query_one("#todo", ListView)
        sync = [item for item in todo.children if isinstance(item, samt.watch.TodoItem) and item.todo.runs == "sync"]
        todo.index = list(todo.children).index(sync[0])
        await pilot.press("enter")
        await settle(app, pilot, lambda: app.session.talks["home"].code is not None and finished(app, Tier.LOOK) == 2)
        await pilot.pause()
        shown = frame(app)[0]
        assert NEXT_STEP in shown and "samt sync --write" in shown
        enabled = [at for at, item in enumerate(todo.children) if not item.disabled]
        assert todo.index == enabled[0]
        assert todo.children[enabled[0] - 1].heading.line() == NEXT_STEP


@pytest.mark.anyio
async def test_sync_from_home_runs_the_command_s_body_and_shows_its_lines(planted: Path, tmp_path: Path):
    from samt.cli import sync_app
    from samt.sync import stale

    behind_on_disk(planted)
    twin = tmp_path / "twin"
    shutil.copytree(planted, twin)
    expected = CliRunner().invoke(sync_app, [str(twin), "--write"])
    app, calls, _ = make_app(planted)
    async with app.run_test(size=(120, 40)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("C")
        await settle(app, pilot, lambda: app.session.runs == 1)
        await pilot.press("H")
        await pilot.pause()
        todo = app.query_one("#todo", ListView)
        rows = [item for item in todo.children if isinstance(item, samt.watch.TodoItem)]
        sync = [item for item in rows if item.todo.runs == "sync"]
        assert [item.todo.does for item in sync] == ["sync it"]
        todo.index = list(todo.children).index(sync[0])
        await pilot.press("enter")
        await settle(app, pilot, lambda: app.session.talks["home"].code is not None and finished(app, Tier.LOOK) == 2)
        # The command's own lines, as the command line prints them.
        assert app.session.talks["home"].code == expected.exit_code == 0
        assert conversation_lines(app, "#talk-home") == ["samt sync --write", *expected.stderr.splitlines()]
        assert app.screen_text().splitlines()[-2:] == ["samt sync --write", *expected.stderr.splitlines()]
        # It wrote what the command writes; the look that followed read it.
        assert not stale(planted)
        assert not app.session.behind
        assert not [item for item in todo.children if isinstance(item, samt.watch.TodoItem) and item.todo.runs == "sync"]
        assert calls == [planted]  # the check, and nothing else called


@pytest.mark.anyio
async def test_pause_and_resume_from_settings_write_the_flag_through_the_commands(planted: Path):
    from samt.trust import load as load_trust

    app, calls, _ = make_app(planted)
    async with app.run_test(size=(120, 40)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("O")
        await reached(app, pilot, lambda: "setup" in app.session.read)
        rows = app.query_one("#setup-rows", ListView)
        assert app.focused is rows and rows.display
        assert [item.todo.runs for item in rows.children] == ["setup", "pause", "pause-all"]
        assert shown(app, "#hints").startswith("enter answer them  esc menu")
        assert app.screen_text().splitlines()[-3:] == list(SETUP_ROWS)
        rows.index = 1
        await pilot.press("enter")
        await settle(app, pilot, lambda: app.session.consent.paused and app.session.talks["setup"].code == 0)
        assert load_trust(planted)[0].paused
        assert conversation_lines(app, "#talk-settings") == [
            "samt pause",
            f"samt: paused {planted.resolve()}: nothing automatic until it is resumed (Settings, Setup tab)",
        ]
        # The tab read again; its rows follow the answer.
        await reached(app, pilot, lambda: any("paused" in line for line in app.session.read.get("setup", ())))
        assert [item.todo.runs for item in rows.children] == ["setup", "resume", "resume-all"]
        assert mode_line(app.session) in alerts(app.session)
        rows.index = 1
        rows.focus()
        await pilot.press("enter")
        await settle(app, pilot, lambda: not app.session.consent.paused and app.session.talks["setup"].code == 0)
        assert not load_trust(planted)[0].paused
        assert conversation_lines(app, "#talk-settings") == ["samt resume", f"samt: resumed {planted.resolve()}"]
        assert calls == []


ASKED: list[tuple] = []


def asking(root: Path, talk: samt.cli.Talk) -> None:
    """A body that asks, for the bridge's tests: no command the window starts
    in step 4 asks anything, and steps 5 on bring the ones that do."""
    talk.say("samt asking: a title", file=sys.stderr)
    for number in range(talk.tty and 30):
        talk.say(f"  line {number}")
    ASKED.append(("first", talk.ask("Your name? ")))
    try:
        talk.ask("Again? [y/N] ")
    except EOFError:
        ASKED.append(("end of input",))
    ASKED.append(("key", talk.ask_secret("Key: ")))
    talk.say("samt: stored", file=sys.stderr)
    raise typer.Exit(code=EXIT_NO_REPORT)


@pytest.mark.anyio
@pytest.mark.parametrize("size", [(120, 40), (80, 24)])
async def test_a_question_is_answered_in_the_pane_escape_is_end_of_input_and_a_key_is_drawn_as_nothing(
    planted: Path, monkeypatch, size
):
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.setitem(samt.watch.COMMANDS, "asking", ("samt asking", asking))
    ASKED.clear()
    app, calls, _ = make_app(planted)
    async with app.run_test(size=size) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("O")
        await reached(app, pilot, lambda: "setup" in app.session.read)
        app._converse("asking")
        await reached(app, pilot, lambda: app.session.waiting is not None and isinstance(app.focused, samt.watch.AnswerField))
        field = app.focused
        # The question is on screen, under thirty lines, at every size.
        text, colours = frame(app)
        assert "Your name?" in text and colours <= PALETTE
        # The hints follow focus by a message of their own: waited for, not assumed.
        await reached(app, pilot, lambda: drawn_hints(app, answering=True) == shown(app, "#hints"))
        # Every key types in the field -- the command keys and the pane keys too.
        await pilot.press("C", "Q", "H", "L")
        assert field.value == "CQHL" and app.session.busy is Tier.COMMAND and app.session.pane == "settings"
        await pilot.press("backspace", "backspace", "backspace", "backspace", "y", "enter")
        await reached(app, pilot, lambda: ASKED[:1] == [("first", "y")] and app.session.waiting is not None)
        assert field.value == ""
        # Escape: end of input, which the body reads as `input`'s.
        await pilot.press("escape")
        await reached(app, pilot, lambda: ("end of input",) in ASKED and app.session.waiting is not None)
        assert app.session.waiting.secret
        hidden = app.focused
        assert isinstance(hidden, samt.watch.HiddenField)
        key = "sk-or-typed-in-the-window"
        for character in key:
            await pilot.press("full_stop" if character == "." else "minus" if character == "-" else character)
        assert hidden.value == key
        text, colours = frame(app)
        assert key not in text and "••" not in text and colours <= PALETTE  # not even its length
        assert key not in app.screen_text() and key not in repr(app.session)
        await pilot.press("enter")
        await settle(app, pilot, lambda: app.session.talks["setup"].code is not None)
        assert ASKED[-1] == ("key", key) and hidden.value == ""
        talked = app.session.talks["setup"]
        assert talked.code == EXIT_NO_REPORT
        assert talked.lines[0] == "samt asking: a title"
        assert talked.lines[-6:] == ("Your name? y", "Again?", "  y  Yes", "  n  No", "Key: ", "samt: stored")
        assert key not in app.screen_text() and key not in frame(app)[0]
        assert not app.session.crashes and calls == []


@pytest.mark.anyio
async def test_quitting_while_a_question_waits_asks_first_and_ends_it_at_that_question(planted: Path, monkeypatch):
    ended = threading.Event()
    answers: list[object] = []

    def waits(root: Path, talk: samt.cli.Talk) -> None:
        try:
            answers.append(talk.ask("Send it? [y/N] "))
        except EOFError:
            answers.append(EOFError)
        finally:
            ended.set()

    monkeypatch.setitem(samt.watch.COMMANDS, "waits", ("samt waits", waits))
    app, _, _ = make_app(planted)
    async with app.run_test(size=(120, 40)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("H")
        await pilot.pause()
        app._converse("waits")
        await reached(app, pilot, lambda: isinstance(app.focused, samt.watch.AnswerField))
        # At a choice nothing types, so Q asks first (Tab no longer leaves
        # a question: the plan, item 1).
        await pilot.press("tab")
        assert isinstance(app.focused, samt.watch.AnswerField)
        await pilot.press("Q")
        await reached(app, pilot, lambda: app.session.quitting and app.query_one("#quitrow").display)
        assert isinstance(app.focused, samt.watch.QuitField)
        assert shown(app, "#quit-ask").splitlines()[0].strip() == samt.watch.QUIT_ASK
        await pilot.press("n")
        await reached(app, pilot, lambda: not app.session.quitting and isinstance(app.focused, samt.watch.AnswerField))
        assert app.is_running and app.session.waiting is not None and not ended.is_set()
        # Enter alone is no, as Escape is.
        app.action_quit()
        await reached(app, pilot, lambda: isinstance(app.focused, samt.watch.QuitField))
        await pilot.press("escape")
        await reached(app, pilot, lambda: not app.session.quitting)
        app.action_quit()
        await reached(app, pilot, lambda: isinstance(app.focused, samt.watch.QuitField))
        await pilot.press("y")  # a choice: `y` alone quits
        await pilot.pause()
    # The window is gone; the body read end of input at its question.
    assert ended.wait(5) and answers == [EOFError]


@pytest.mark.anyio
async def test_a_question_waiting_is_dotted_on_the_sidebar_and_no_pane_key_leaves_it(planted: Path, monkeypatch):
    monkeypatch.setitem(samt.watch.COMMANDS, "asking", ("samt asking", asking))
    ASKED.clear()
    app, _, _ = make_app(planted)
    async with app.run_test(size=(120, 40)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("O")
        await reached(app, pilot, lambda: "setup" in app.session.read)
        app._converse("asking")
        await reached(app, pilot, lambda: app.session.waiting is not None)
        # The pane's key is refused while the question waits (the gate).
        await app.run_action("open('home')")
        await pilot.pause()
        assert app.session.screen == "setup"
        assert not any("waiting" in line for line in samt.watch.alerts(app.session))
        assert shown(app, "#side-settings .name").endswith("o•")
        assert shown(app, "#side-home .name").endswith("h")
        await reached(app, pilot, lambda: isinstance(app.focused, samt.watch.AnswerField))
        # Enter alone hands back an empty line: the command's no.
        await asyncio.sleep(samt.watch.QUESTION_SETTLE + 0.05)
        await pilot.press("enter")
        await reached(app, pilot, lambda: app.session.waiting is not None and app.session.waiting.asking == "Again? [y/N] ")
        await pilot.press("escape")
        await reached(app, pilot, lambda: app.session.waiting is not None and app.session.waiting.secret)
        await pilot.press("enter")
        await settle(app, pilot, lambda: app.session.talks["setup"].code is not None)
        assert ASKED == [("first", ""), ("end of input",), ("key", "")]
        assert shown(app, "#side-settings .name").endswith("o")


def test_every_row_that_starts_a_command_names_one_the_window_starts_through_cli():
    rows = [*samt.views.setup_rows(False), *samt.views.setup_rows(True)]
    rows += samt.views.yours_to_do(samt.views.Facts(None, None, behind=True))
    rows += samt.views.start_here(samt.views.Facts(None, None, missing=("FINAL_RESULT.md", "PROJECT_STATE.md")))[:2]
    rows += samt.views.yours_to_do(samt.views.Facts(None, None, no_note=()))
    rows += samt.views.start_here(samt.views.Facts(None, None, set_up=False))[:1]
    rows += samt.views.hooks_rows()
    rows += samt.views.measure_rows()
    # The install's row opens its list of agents first; Enter there starts
    # `install_command`'s, `samt hooks --install` with an `--agent` per tick.
    assert {row.runs for row in rows} == {*samt.watch.COMMANDS, "hooks-install"}
    assert set(samt.watch.COMMANDS) == {
        "sync", "pause", "pause-all", "resume", "resume-all", "setup", "init", "draft", "note", "guide", "hooks-remove",
        "measure", "measure-agents",
    }
    assert [row.runs for row in samt.views.setup_rows(False)] == ["setup", "pause", "pause-all"]
    assert [row.runs for row in samt.views.setup_rows(True)] == ["setup", "resume", "resume-all"]
    # Never set up: setup's questions alone -- nothing runs on its own to pause.
    [first] = samt.views.setup_rows(False, set_up=False)
    assert first.runs == "setup" and first.words == samt.views.FIRST_SETUP_WORDS
    assert [row.runs for row in samt.views.setup_rows(True, set_up=False)] == ["setup", "resume", "resume-all"]
    # Each is typed as the command line types it; the body is `cli`'s.
    assert [command for command, _ in samt.watch.COMMANDS.values()] == [
        "samt sync --write", "samt pause", "samt pause --all", "samt resume", "samt resume --all", "samt setup",
        "samt init --write", "samt init --write --draft", "samt init --write", "samt", "samt hooks --uninstall",
        "samt measure", "samt measure --layer agents",
    ]
    assert samt.watch.install_command(["claude"])[0] == "samt hooks --install --agent claude"


def test_no_word_banned_from_a_screen_is_in_a_conversation_s_own_words():
    from samt.screen import banned

    lines = [
        samt.watch.QUIT_ASK,
        *samt.watch.QUIT_ROWS,
        samt.watch.QUIT_HINTS,
        samt.watch.CHOICE_LAYOUT,
        samt.watch.CHOICE_HINTS,
        samt.watch.ANSWER_HINTS,
        samt.views.SYNC_WORDS,
        *(
            line
            for paused in (False, True)
            for set_up in (False, True)
            for row in samt.views.setup_rows(paused, set_up)
            for line in row.lines()
        ),
        samt.watch.ANSWERS_SAID.format(what="tests run; 300s per test command"),
    ]
    for line in lines:
        assert banned(line) == [], line


# --- setup in the window (step 5) ---------------------------------------------------
#
# Settings' Setup tab starts `samt setup` as a conversation: `cli.setup_body`
# with the pane's `Talk`, typed with no flag. The pane must show what the
# terminal shows for the same answers, question for question; what it records
# -- the trust entry, its fingerprint, the destination, the key, the probe's
# ledger line -- must be what the command records; and the key typed in the
# hidden field must be nowhere a person or a model can read.

SETUP_KEY = "sk-or-typed-in-the-window-0123"
FIRST_SETUP: list[str | None] = ["", SETUP_KEY, "", "balanced", "y", "", "n", "", "y"]
"""A first setup with no key anywhere: Enter keeps OpenRouter; the key,
hidden; Enter keeps the measured default; balanced; the tests run; Enter
keeps the default time; no hooks; Enter watches for drift; the probe sent."""

SETUP_SECRET = 1
"""Which of `FIRST_SETUP`'s answers is typed in the hidden field."""

KEY_PROMPT = "OpenRouter API key? Enter skips: "

REAL_ASK_PROVIDER = samt.setup.ask_provider
"""The provider question as it is, read as this file is collected: before
conftest stands its stub in for every test."""


def _secret_at_a_terminal(typed: list[str]):
    """`setup.read_secret` as `getpass` leaves a terminal: the prompt, then a
    new line, and nothing of what was typed."""

    def read(prompt: str) -> str:
        sys.stdout.write(prompt + "\n")
        if not typed:
            raise EOFError
        return typed.pop(0)

    return read


@pytest.fixture
def first_setup(monkeypatch):
    """A person at a terminal with no key anywhere, the real provider
    question, and a probe that answers: what `test_screens.setup_screens`
    sets up for its first screen, with the key typed instead of stored.
    Returns the client the probe reaches."""
    import builtins

    from test_cli import use_client
    from test_doctor import probe_answer
    from test_proposer import FakeClient
    from test_screens import _echoing

    monkeypatch.setattr(samt.setup, "interactive", lambda: True)  # the window only exists at one
    monkeypatch.setattr(samt.setup, "ask_provider", REAL_ASK_PROVIDER)
    monkeypatch.setattr(builtins, "input", _echoing)
    client = FakeClient(probe_answer(cost=0.000021))
    use_client(monkeypatch, client)
    return client


def setup_at_a_terminal(root: Path, answers: list[str | None], monkeypatch) -> tuple[list[str], int]:
    """`samt setup ROOT` typed at a terminal with `answers`: the screen as a
    person reads it -- both streams in order, each question one line with
    its answer, a hidden one's line the prompt alone -- and the exit code."""
    import samt.setup
    from samt.cli import setup_app

    monkeypatch.setattr(samt.setup, "read_secret", _secret_at_a_terminal([answers[SETUP_SECRET] or ""]))
    lines = [answer or "" for at, answer in enumerate(answers) if at != SETUP_SECRET]
    result = CliRunner().invoke(setup_app, [str(root)], input="".join(f"{line}\n" for line in lines))
    return result.output.splitlines(), result.exit_code


async def start_setup(app, pilot) -> None:
    """Settings, then Enter on the Setup tab's first row: `samt setup`."""
    await pilot.press("O")
    await reached(app, pilot, lambda: "setup" in app.session.read)
    rows = app.query_one("#setup-rows", ListView)
    await reached(app, pilot, lambda: bool(rows.children) and rows.children[0].todo.runs == "setup")
    rows.index = 0
    rows.focus()
    await pilot.press("enter")


async def answer_setup(
    app, pilot, answers: list[str | None], *, frames: list[str] | None = None, end: bool = True, screen: str = "setup"
) -> None:
    """Each answer typed in the pane's field and Enter -- None: Escape --
    question after question, then (`end`) the conversation's end, which may
    come before the answers do. The hidden field's answer is typed key by key,
    and what is drawn meanwhile kept in `frames`."""
    for answer in answers:
        await reached(
            app,
            pilot,
            lambda: app.session.talks[screen].code is not None
            or (app.session.waiting is not None and isinstance(app.focused, samt.watch.AnswerField)),
        )
        if app.session.talks[screen].code is not None:
            break
        talked, field = app.session.waiting, app.focused
        count = len(talked.lines)
        if answer is None:
            await pilot.press("escape")
        elif isinstance(field, samt.watch.HiddenField):
            for character in answer:
                await pilot.press("minus" if character == "-" else character)
            if frames is not None:
                frames += [frame(app)[0], app.screen_text(), shown(app, f"#talk-{screen if screen in ('home', 'agents', 'next') else 'settings'} .transcript")]
            await pilot.press("enter")
        else:
            field.value = answer
            await pilot.press("enter")
        await reached(app, pilot, lambda: len(talked.lines) > count)
    if end:
        await settle(app, pilot, lambda: app.session.talks[screen].code is not None and app.session.busy is None)


def drawn_as_lettered(lines: list[str]) -> list[str]:
    """A terminal's lettered choice (`screen.choose`: its rows `  y  Write it`,
    then `Your choice? Enter is n: y`) as the window draws it (`Talk.choose`
    through `Bridge.pick`): the rows, the one answered marked, and no prompt."""
    out: list[str] = []
    for line in lines:
        found = re.match(r"^Your choice\? Enter is ([a-z]): ?(.*)$", line)
        rows = []
        while found and out and re.match(r"^  [a-z]  ", out[-1]):
            rows.insert(0, out.pop())
        if not found or not rows:
            out.append(line)
            continue
        letters = [row[2] for row in rows]
        typed = found.group(2).strip().lower() or found.group(1)
        out += [f"{'▸' if letter == typed else ' '}{row[1:]}" for letter, row in zip(letters, rows)]
    return out


def drawn_as_choices(lines: list[str]) -> list[str]:
    """A terminal's lines as the window draws them: each `[y/N]` or `[Y/n]`
    question that takes no words, answered on its line, becomes the choice
    `Bridge.ask` draws (the plan, item 1) -- its question,
    then `y  Yes` and `n  No` with the row answered marked."""
    from samt import screen as screen_module

    out: list[str] = []
    for line in drawn_as_lettered(lines):
        found = re.match(r"^(.*(?:\[y/N\]|\[Y/n\])) ?(.*)$", line)
        if found is None or not screen_module.a_choice(found.group(1)) or (out and screen_module.WORDS_TOO in out[-1]):
            out.append(line)
            continue
        question, typed = found.group(1), found.group(2).strip().lower()
        default = 0 if question.endswith("[Y/n]") else 1
        chosen = {"y": 0, "yes": 0, "n": 1, "no": 1}.get(typed, default)
        rows = [f"{'▸' if at == chosen else ' '} {letter}  {row}" for at, (letter, row) in enumerate(zip("yn", ("Yes", "No")))]
        out += [screen_module.choice_words(question), *rows]
    return out


def without_block(lines: list[str], block: list[str]) -> list[str]:
    """`lines` with the first run equal to `block` taken out: a question the
    terminal printed on stdout, which its stderr does not hold."""
    for at in range(len(lines) - len(block) + 1):
        if lines[at : at + len(block)] == block:
            return lines[:at] + lines[at + len(block) :]
    raise AssertionError(f"not in the lines: {block}")


def _moment_free(lines: list[str], root: Path) -> list[str]:
    """A screen with its folder and the minute it was set up taken out: the
    two runs compared are in two folders, seconds apart."""
    text = "\n".join(lines).replace(str(root.resolve()), "<root>")
    return re.sub(r"set up \d{4}-\d\d-\d\d \d\d:\d\d", "set up <when>", text).splitlines()


@pytest.mark.usefixtures("asked_as_before")
@pytest.mark.anyio
async def test_setup_in_the_window_is_the_command_s_screen_and_records_what_it_records(
    tmp_path: Path, monkeypatch, first_setup
):
    from samt import keystore, ledger
    from samt.trust import DEFAULT
    from samt.trust import load as load_trust

    # The command at a terminal, in a twin folder whose path is as long.
    twin, _, _ = sample_project(tmp_path / "a")
    terminal, code = setup_at_a_terminal(twin, FIRST_SETUP, monkeypatch)
    assert code == 0, terminal
    assert KEY_PROMPT in terminal
    by_command, _ = load_trust(twin)
    keystore.forget((KEY_ENV,))  # the window types it again: a first setup there too
    probes = len(first_setup.calls)
    assert probes == 1

    # The same answers in the window, in a folder never set up.
    root, _, _ = sample_project(tmp_path / "b")
    app, calls, _ = make_app(root, consent=DEFAULT, saved=False)
    drawn: list[str] = []
    async with app.run_test(size=(100, 36)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await start_setup(app, pilot)
        await answer_setup(app, pilot, FIRST_SETUP, frames=drawn)
        talked = app.session.talks["setup"]
        # The pane shows the command's screen, question for question.
        assert talked.code == code == 0
        assert talked.shown()[0] == "samt setup"
        assert _moment_free(list(talked.shown()[1:]), root) == _moment_free(drawn_as_choices(terminal), twin)
        assert conversation_lines(app, "#talk-settings") == talked.shown()
        # The key: nowhere a person or a model reads -- no frame, not the
        # chat's screen text, not the transcript, no kept traceback.
        assert KEY_PROMPT in talked.lines
        for text in [*drawn, frame(app)[0], app.screen_text(), repr(app.session), *app.session.crashes]:
            assert SETUP_KEY not in text
        # The tab read again: the answers as they now stand, and the rows of
        # a folder set up beneath them.
        await reached(app, pilot, lambda: any(": set up " in line for line in app.session.read.get("setup", ())))
        rows = app.query_one("#setup-rows", ListView)
        await reached(app, pilot, lambda: [item.todo.runs for item in rows.children] == ["setup", "pause", "pause-all"])
        assert rows.children[0].todo.words == samt.views.SETUP_WORDS
        # What it printed last -- the probe's answer -- stays in view after
        # the rows above it were rebuilt.
        last = samt.watch.reflowed([talked.lines[-1]], app._text_width() - 2)[-1]
        await reached(app, pilot, lambda: last in frame(app)[0])
        # Its answers hold from now, and the status line says what changed.
        assert app.session.run_tests and app._timeout == 120
        said = samt.watch.ANSWERS_SAID.format(what="tests run; 120s per test command")
        assert status(app.session)[0].startswith(said)
    # What it recorded is what the command records for the same answers,
    # sealed with its fingerprint as setup seals.
    by_window, note = load_trust(root)
    assert note is None
    assert by_window.model_copy(update={"set_at": None}) == by_command.model_copy(update={"set_at": None})
    assert by_window.mode == "balanced" and by_window.run_tests and by_window.destination is not None
    assert keystore.read(KEY_ENV).value == SETUP_KEY
    # The probe: sent on the typed yes, once, its ledger line setup's.
    assert len(first_setup.calls) == probes + 1
    [line] = [each for each in ledger.read(root)[0] if each.kind == "probe"]
    assert line.source == "setup" and line.cost == 0.000021
    assert calls == []  # no check ran


@pytest.mark.usefixtures("asked_as_before")
@pytest.mark.anyio
@pytest.mark.parametrize("escaped", range(len(FIRST_SETUP)))
async def test_escape_at_any_question_of_setup_is_end_of_input_and_never_a_yes(
    planted: Path, monkeypatch, first_setup, escaped: int
):
    """Escape at one question, and at every one after it: each is end of
    input, which setup's own functions read -- a key skipped, the model
    kept, no answer to the mode and nothing recorded -- and the probe is
    never sent."""
    from samt import keystore, ledger
    from samt.trust import DEFAULT
    from samt.trust import load as load_trust

    answers: list[str | None] = [*FIRST_SETUP[:escaped], *[None] * (len(FIRST_SETUP) - escaped)]
    app, _, _ = make_app(planted, consent=DEFAULT, saved=False)
    async with app.run_test(size=(100, 36)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await start_setup(app, pilot)
        await answer_setup(app, pilot, answers)
        talked = app.session.talks["setup"]
    assert first_setup.calls == [] and not [each for each in ledger.read(planted)[0] if each.kind == "probe"]
    consent, _ = load_trust(planted)
    if escaped <= FIRST_SETUP.index("balanced"):
        # No answer to the mode: setup's refusal, and nothing recorded.
        assert talked.code == EXIT_NO_REPORT and not consent.set_up
        assert "samt: no answer (end of input); nothing recorded" in talked.lines
    if escaped <= SETUP_SECRET:
        assert keystore.held().get(KEY_ENV) is None  # a key skipped is no key
    if escaped == len(FIRST_SETUP) - 1:
        # Everything answered but the probe: recorded, and nothing sent.
        assert talked.code == 0 and consent.set_up
        assert talked.lines[-3:] == ("Send it?", "  y  Yes", "  n  No")  # Escape: no row taken
        assert talked.lines[-8] == samt.setup.PROBE_TITLE  # its four items above it, each a line


def test_the_answers_that_changed_are_said_in_one_line_and_none_when_none_did():
    said = samt.watch.answers_said
    assert said((False, 5.0), (False, 5.0)) is None
    assert said((False, 5.0), (True, 120.0)) == "samt setup's answers hold now: tests run; 120s per test command"
    assert said((True, 120.0), (False, 120.0)) == "samt setup's answers hold now: tests do not run"
    assert said((True, 120.0), (True, 600.0)) == "samt setup's answers hold now: 600s per test command"


@pytest.mark.anyio
async def test_after_setup_in_the_window_its_answers_hold_and_the_status_line_says_so(planted: Path):
    """What `samt setup` answered in the window holds from that moment: the
    test commands and their time, beside what was typed at launch, and the
    model on the ask field's frame before a question pays for it."""
    from samt.trust import Destination, save

    other = Destination(provider="openrouter", model="openai/gpt-4.1", base_url="https://openrouter.ai/api/v1")

    def answered(root: Path, talk: samt.cli.Talk) -> None:
        # What `samt setup` records, without its questions: a model chosen,
        # the tests run, a longer time for each.
        save(root, Consent(mode="balanced", run_tests=True, timeout=300, destination=other))
        talk.say("samt: recorded", file=sys.stderr)

    with pytest.MonkeyPatch.context() as patch:
        patch.setitem(samt.watch.COMMANDS, "answered", ("samt setup", answered))
        app, calls, _ = make_app(planted)
        async with app.run_test(size=(120, 40)) as pilot:
            await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
            before = app.model
            assert not app.session.run_tests and app._timeout == 5
            await pilot.press("O")
            await reached(app, pilot, lambda: "setup" in app.session.read)
            app._converse("answered")
            await settle(app, pilot, lambda: app.session.talks["setup"].code == 0 and app.session.busy is None)
            assert app.session.run_tests and app._timeout == 300
            said = samt.watch.ANSWERS_SAID.format(what="tests run; 300s per test command")
            assert status(app.session)[0].startswith(said)
            assert said in shown(app, "#status")
            assert app.model == "openai/gpt-4.1" != before
            assert app.session.asks.startswith("openai/gpt-4.1")
            # Said once: the next pane clears it, the answers stay.
            await pilot.press("H")
            await pilot.pause()
            assert said not in status(app.session)[0] and app.session.run_tests
        assert calls == []


@pytest.mark.anyio
async def test_a_flag_typed_at_launch_is_never_lowered_by_an_answer(planted: Path):
    def lowered(root: Path, talk: samt.cli.Talk) -> None:
        from samt.trust import save

        save(root, Consent(mode="balanced", run_tests=False, timeout=60))

    with pytest.MonkeyPatch.context() as patch:
        patch.setitem(samt.watch.COMMANDS, "lowered", ("samt setup", lowered))
        app, _, _ = make_app(planted, run_tests=True, typed_run_tests=True, typed_timeout=5)
        async with app.run_test(size=(120, 40)) as pilot:
            await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
            await pilot.press("O")
            await reached(app, pilot, lambda: "setup" in app.session.read)
            app._converse("lowered")
            await settle(app, pilot, lambda: app.session.talks["setup"].code == 0 and app.session.busy is None)
            # `--run-tests` and `--timeout 5` as typed still hold; nothing changed, nothing said.
            assert app.session.run_tests and app._timeout == 5
            assert not status(app.session)[0].startswith("samt setup's answers")


@pytest.mark.anyio
async def test_a_folder_never_set_up_offers_setup_s_questions_alone(planted: Path):
    from samt.trust import DEFAULT

    app, _, _ = make_app(planted, consent=DEFAULT, saved=False)
    async with app.run_test(size=(120, 40)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("O")
        await reached(app, pilot, lambda: "setup" in app.session.read)
        rows = app.query_one("#setup-rows", ListView)
        await reached(app, pilot, lambda: len(rows.children) == 1)
        assert rows.children[0].todo.runs == "setup"
        lines = app.screen_text().splitlines()
        assert lines[:2] == [f"{planted.resolve()}: never set up", "  manual until setup's questions are answered (Settings, Setup tab)"]
        assert lines[-1] == samt.views.FIRST_SETUP_WORDS
        # No line says to go to a terminal for it any more.
        assert not any("in a terminal" in line for line in lines)


@pytest.mark.usefixtures("asked_as_before")
@pytest.mark.anyio
@pytest.mark.parametrize("size", [(100, 36), (80, 24)])
async def test_setup_s_probe_shows_its_four_items_above_its_question_and_enter_alone_sends_nothing(
    planted: Path, first_setup, size
):
    """A paid question is asked with its price on screen: the probe's four
    items stand above `Send it?` at every size -- a transcript taller than
    its pane let them fall below the frame -- and Enter alone is no."""
    from samt import ledger
    from samt.trust import DEFAULT

    app, _, _ = make_app(planted, consent=DEFAULT, saved=False)
    async with app.run_test(size=size) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await start_setup(app, pilot)
        await answer_setup(app, pilot, FIRST_SETUP[:-1], end=False)
        await reached(app, pilot, lambda: app.session.waiting is not None and app.session.waiting.asking.startswith("Send it?"))
        # The field's hints drawn, and the rows counted again under them
        # (`_draw_hints`, item 6 of the plan).
        await reached(app, pilot, lambda: shown(app, "#hints") == drawn_hints(app, answering=True))
        await pilot.pause()
        await pilot.pause()
        text = frame(app)[0]
        rows = [row.strip(" │") for row in text.splitlines()]
        at = next(index for index, row in enumerate(rows) if row == "Send it?")
        title = next(index for index, row in enumerate(rows) if row == samt.setup.PROBE_TITLE)
        labels = [row.split()[0] for row in rows[title + 1 : at] if row.split()[0].endswith(":")]
        assert labels == ["Does:", "Model:", "Sent:", "Cost:"]  # a long one wrapped under itself
        assert rows[at + 1 : at + 3] == ["y  Yes", "▸ n  No"]  # a choice, its mark on no
        await pilot.press("enter")
        await settle(app, pilot, lambda: app.session.talks["setup"].code is not None and app.session.busy is None)
        assert app.session.talks["setup"].code == 0
    assert first_setup.calls == [] and not [each for each in ledger.read(planted)[0] if each.kind == "probe"]


def test_a_transcript_is_never_taller_than_its_pane_lets_it_be_drawn():
    assert samt.watch.talk_rows(60, asking=True) == samt.watch.TALK_ROWS
    assert samt.watch.talk_rows(25, asking=True) == 12 and samt.watch.talk_rows(25, asking=False) == 13
    assert samt.watch.talk_rows(0, asking=True) == 1  # before the first layout


# --- init, the note and the draft from Home (step 6 of the plan) ---


@pytest.fixture
def first_minute(monkeypatch, first_setup):
    """`first_setup`'s person at a terminal, with a key exported, no model
    named, and a client that drafts: a folder's first minute. Returns the client."""
    from test_cli import use_client
    from test_draft import drafted
    from test_proposer import FakeClient

    from samt.proposer import MODEL_ENV

    monkeypatch.setenv(KEY_ENV, "sk-or-test-not-a-real-key")
    monkeypatch.delenv(MODEL_ENV, raising=False)
    client = FakeClient(drafted())
    use_client(monkeypatch, client)
    return client


def bare_folder(root: Path) -> Path:
    """A project with a file and neither of samt's two: the first minute."""
    (root / "src").mkdir(parents=True)
    (root / "src" / "app.py").write_text("class Store:\n    def save(self):\n        pass\n", encoding="utf-8")
    return root


def scaffold_folder(root: Path) -> Path:
    """`bare_folder` after `samt init --write` off a terminal."""
    import samt.setup
    from samt.cli import init_app

    bare_folder(root)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(samt.setup, "interactive", lambda: False)
        assert CliRunner().invoke(init_app, [str(root), "--write"]).exit_code == 0
    return root


def init_at_a_terminal(root: Path, answers: list[str | None], monkeypatch, secret: str = "") -> tuple[list[str], int]:
    """`samt init ROOT --write` typed at a terminal with `answers`: the screen
    as a person reads it, each question one line with its answer."""
    import samt.setup
    from samt.cli import init_app

    monkeypatch.setattr(samt.setup, "read_secret", _secret_at_a_terminal([secret]))
    typed = "".join(f"{answer or ''}\n" for answer in answers)
    result = CliRunner().invoke(init_app, [str(root), "--write"], input=typed)
    return result.output.splitlines(), result.exit_code


async def start_on_home(app, pilot, runs: str) -> None:
    """Enter on the row of Home that starts `runs`."""
    rows = app.query_one("#todo", ListView)
    with_row = lambda: [at for at, item in enumerate(rows.children) if getattr(getattr(item, "todo", None), "runs", None) == runs]  # noqa: E731
    await reached(app, pilot, lambda: bool(with_row()))
    rows.index = with_row()[0]
    rows.focus()
    await pilot.press("enter")


def up_to_the_closing_steps(lines: list[str]) -> list[str]:
    """A terminal's screen without the section the window leaves to Home."""
    return lines[: lines.index("Next")] if "Next" in lines else lines


@pytest.mark.usefixtures("asked_as_before")
@pytest.mark.anyio
async def test_init_from_home_is_the_command_s_screen_question_for_question(tmp_path: Path, monkeypatch, first_minute):
    """No to setup, no to the draft, CLAUDE.md for the note: the pane shows
    what the terminal shows, but for the closing steps, which are Home's --
    and writes what the command writes, byte for byte."""
    from samt import ledger
    from samt.trust import DEFAULT

    answers = ["n", "n", "1"]
    twin = bare_folder(tmp_path / "a" / "notes")
    terminal, code = init_at_a_terminal(twin, answers, monkeypatch)
    assert code == 0, terminal

    root = bare_folder(tmp_path / "b" / "notes")
    app, calls, _ = make_app(root, consent=DEFAULT, saved=False)
    async with app.run_test(size=(100, 36)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await start_on_home(app, pilot, "init")
        await answer_setup(app, pilot, answers, screen="home")
        talked = app.session.talks["home"]
        assert talked.code == code == 0
        assert talked.shown()[0] == "samt init --write"
        assert list(talked.shown()[1:]) == drawn_as_choices(up_to_the_closing_steps(terminal))
        assert conversation_lines(app, "#talk-home") == talked.shown()
        # Each question in init's order: setup's, then the draft's, then the note's.
        lines = list(talked.lines)
        at = [next(i for i, line in enumerate(lines) if line.startswith(q)) for q in (drawn_as_choices([samt.setup.OFFER])[0], "Draft FINAL_RESULT.md now?", "Agent?")]
        assert at == sorted(at)
        # Home shows the goal now, from the look that followed; no row to create.
        await reached(app, pilot, lambda: app.session.missing == () and app.session.scaffold)
        await pilot.pause()
        home = app.screen_text()
        assert home.startswith("Goal ") and "1 phase, 1 criterion" in home
        assert "create the two files" not in home and samt.views.DRAFT_WORDS in home
        assert "samt watch" not in "\n".join(lines)  # Home, in place of naming a command to type
        assert frame(app)[1] <= PALETTE
    for name in ("FINAL_RESULT.md", "PROJECT_STATE.md", "CLAUDE.md"):
        assert (root / name).is_file() and (twin / name).is_file()
    assert (root / "CLAUDE.md").read_bytes() == (twin / "CLAUDE.md").read_bytes()
    assert first_minute.calls == [] and ledger.read(root)[0] == [] and calls == []


@pytest.mark.usefixtures("asked_as_before")
@pytest.mark.anyio
async def test_init_from_home_runs_setup_where_init_offers_it_and_records_what_it_records(
    tmp_path: Path, monkeypatch, first_setup
):
    """Yes to setup, in init's flow: its five questions and its probe, then
    the draft's offer with the key it just stored, as the command's order has
    it; the entry the same as the command's."""
    from samt import keystore
    from samt.trust import DEFAULT
    from samt.trust import load as load_trust

    answers = ["", *FIRST_SETUP, "", "none"]
    twin = bare_folder(tmp_path / "a" / "notes")
    terminal, code = init_at_a_terminal(twin, [a for at, a in enumerate(answers) if at != SETUP_SECRET + 1], monkeypatch, SETUP_KEY)
    assert code == 0, terminal
    by_command, _ = load_trust(twin)
    keystore.forget((KEY_ENV,))

    root = bare_folder(tmp_path / "b" / "notes")
    app, _, _ = make_app(root, consent=DEFAULT, saved=False)
    drawn: list[str] = []
    async with app.run_test(size=(100, 36)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await start_on_home(app, pilot, "init")
        await answer_setup(app, pilot, answers, frames=drawn, screen="home")
        talked = app.session.talks["home"]
        assert talked.code == 0
        assert _moment_free(list(talked.shown()[1:]), root) == _moment_free(drawn_as_choices(up_to_the_closing_steps(terminal)), twin)
        lines = list(talked.lines)
        assert lines.index(KEY_PROMPT) < next(i for i, line in enumerate(lines) if line.startswith("Draft FINAL_RESULT.md now?"))
        for text in [*drawn, frame(app)[0], app.screen_text(), repr(app.session), *app.session.crashes]:
            assert SETUP_KEY not in text
        # The answers hold from now, as after setup from Settings.
        assert app.session.run_tests and app._timeout == 120
    by_window, note = load_trust(root)
    assert note is None
    assert by_window.model_copy(update={"set_at": None}) == by_command.model_copy(update={"set_at": None})
    assert keystore.read(KEY_ENV).value == SETUP_KEY


@pytest.mark.anyio
@pytest.mark.parametrize("escaped", range(3))
async def test_escape_at_any_question_of_init_is_end_of_input_and_never_a_yes(tmp_path: Path, first_minute, escaped: int):
    """Setup's offer is Enter-is-yes and the note's too; Escape is no at each,
    and it spends nothing and adds no note."""
    from samt import ledger
    from samt.trust import DEFAULT
    from samt.trust import load as load_trust

    answers: list[str | None] = [*["n", "n", "none"][:escaped], None, None, None]
    root = bare_folder(tmp_path / "notes")
    app, _, _ = make_app(root, consent=DEFAULT, saved=False)
    async with app.run_test(size=(100, 36)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await start_on_home(app, pilot, "init")
        await answer_setup(app, pilot, answers, screen="home")
        assert app.session.talks["home"].code == 0
    assert first_minute.calls == [] and ledger.read(root)[0] == []
    assert not load_trust(root)[0].set_up
    assert not (root / "CLAUDE.md").exists()
    assert "TODO" in (root / "FINAL_RESULT.md").read_text(encoding="utf-8")  # the files stay, the scaffold stays


DRAFT_ROW = ["y", "a todo app", "y", "none"]
"""The draft's row, all the way: yes to the offer, a description -- one
Enter answers it (the plan, item 3) --, yes at the
review, no note."""


@pytest.mark.usefixtures("asked_as_before")
@pytest.mark.anyio
async def test_the_draft_from_home_is_the_command_s_screen_and_writes_what_it_writes(tmp_path: Path, monkeypatch, first_minute):
    from samt import ledger
    from samt.draft import OFFER_TITLE
    from samt.trust import DEFAULT

    # The command offers the draft where it created the scaffold; the row is
    # the same offer over a scaffold already here. From the offer to what each
    # made (`Created`), the same lines.
    twin = bare_folder(tmp_path / "a" / "notes")
    terminal, code = init_at_a_terminal(twin, ["n", *DRAFT_ROW], monkeypatch)
    assert code == 0, terminal

    root = scaffold_folder(tmp_path / "b" / "notes")
    app, calls, _ = make_app(root, consent=DEFAULT, saved=False)
    async with app.run_test(size=(100, 36)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await start_on_home(app, pilot, "draft")
        await answer_setup(app, pilot, DRAFT_ROW, screen="home")
        talked = app.session.talks["home"]
        assert talked.code == 0
        # Reached directly: setup is not offered, and the offer is the
        # first line in the pane.
        assert not any(line.startswith(samt.setup.OFFER) for line in talked.lines)
        assert talked.lines[0] == OFFER_TITLE
        from_offer = drawn_as_choices(terminal[terminal.index(OFFER_TITLE) : terminal.index("Created")])
        assert list(talked.lines[: talked.lines.index("Created")]) == from_offer
        # Four items, then the question, before the one call.
        rows = list(talked.lines)
        at = rows.index(OFFER_TITLE)
        labels = [row.split()[0] for row in rows[at + 1 :] if row.split() and row.split()[0].endswith(":")][:4]
        assert labels == ["Does:", "Model:", "Sent:", "Cost:"]
        # Home shows the goal the draft wrote, and offers no draft over it.
        await reached(app, pilot, lambda: not app.session.scaffold)
        await pilot.pause()
        assert samt.views.DRAFT_WORDS not in app.screen_text()
        assert "1 phase, 1 criterion" in app.screen_text()  # no runner here, so no command line
    assert (root / "FINAL_RESULT.md").read_bytes() == (twin / "FINAL_RESULT.md").read_bytes()
    assert len(first_minute.calls) == 2  # one for the twin, one here
    [line] = ledger.read(root)[0]
    assert line.kind == "draft" and line.source == "cli"
    assert calls == []  # no check ran


@pytest.mark.usefixtures("asked_as_before")
@pytest.mark.anyio
async def test_the_draft_row_in_a_folder_with_no_goal_creates_the_files_then_offers_it(tmp_path: Path, monkeypatch, first_minute):
    from samt.draft import OFFER_TITLE
    from samt.trust import DEFAULT

    twin = bare_folder(tmp_path / "a" / "notes")
    terminal, code = init_at_a_terminal(twin, ["n", *DRAFT_ROW], monkeypatch)
    assert code == 0, terminal
    root = bare_folder(tmp_path / "b" / "notes")
    app, _, _ = make_app(root, consent=DEFAULT, saved=False)
    async with app.run_test(size=(100, 36)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        assert "creates the two files first" in app.screen_text()
        await start_on_home(app, pilot, "draft")
        await answer_setup(app, pilot, DRAFT_ROW, screen="home")
        talked = app.session.talks["home"]
        assert talked.code == 0
        # Here the two runs made the same files: the same lines to the closing steps.
        assert list(talked.lines) == drawn_as_choices(up_to_the_closing_steps(terminal[terminal.index(OFFER_TITLE) :]))
    assert (root / "FINAL_RESULT.md").read_bytes() == (twin / "FINAL_RESULT.md").read_bytes()
    assert (root / "PROJECT_STATE.md").is_file()


@pytest.mark.anyio
@pytest.mark.parametrize("answer", ["", "n", None])
async def test_enter_alone_at_the_draft_s_offer_spends_nothing_and_says_so(tmp_path: Path, first_minute, answer):
    """Enter alone, a typed no and Escape are each no: no call, no ledger line,
    the scaffold as it was, and `not run; nothing spent` said -- the note's
    question still follows, as in the command's own order."""
    from samt import ledger

    root = scaffold_folder(tmp_path / "notes")
    goal = (root / "FINAL_RESULT.md").read_bytes()
    app, _, _ = make_app(root)
    async with app.run_test(size=(100, 36)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await start_on_home(app, pilot, "draft")
        await answer_setup(app, pilot, [answer, "none"], screen="home")
        talked = app.session.talks["home"]
        assert talked.code == 0 and "samt: not run; nothing spent" in talked.lines
    assert first_minute.calls == [] and ledger.read(root)[0] == []
    assert (root / "FINAL_RESULT.md").read_bytes() == goal


@pytest.mark.anyio
@pytest.mark.parametrize("escaped", range(3))
async def test_escape_at_any_question_of_the_draft_writes_nothing(tmp_path: Path, first_minute, escaped: int):
    from samt import ledger

    """The offer, the description, the review: Escape is never a yes. At the
    description it cancels, with nothing sent, and no second chance asked
    for: Escape is a person stopping, not one who did not know what to type."""
    root = scaffold_folder(tmp_path / "notes")
    goal = (root / "FINAL_RESULT.md").read_bytes()
    answers: list[str | None] = [*["y", "a todo app"][:escaped], None, None, None, None]
    app, _, _ = make_app(root)
    async with app.run_test(size=(100, 36)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await start_on_home(app, pilot, "draft")
        await answer_setup(app, pilot, answers, screen="home")
        talked = app.session.talks["home"]
        assert talked.code == 0
    assert (root / "FINAL_RESULT.md").read_bytes() == goal
    # The review alone comes after the call: the description was finished.
    assert len(first_minute.calls) == (1 if escaped == 2 else 0)
    assert [each.kind for each in ledger.read(root)[0]] == (["draft"] if escaped == 2 else [])
    if escaped == 1:
        assert "samt: not run; nothing spent" in talked.lines
        assert samt.draft.AGAIN[0] not in talked.lines and samt.draft.NOTHING_TYPED not in talked.lines


@pytest.mark.anyio
async def test_a_folder_with_a_key_but_no_model_gets_the_one_message_and_no_description_is_asked(tmp_path: Path, monkeypatch):
    """The offer's refusal: the row is there (a key is), and what it says when
    no model resolves is what every paid door says."""
    from test_proposer import FakeClient

    from test_cli import use_client
    from samt.proposer import MODEL_ENV
    from samt.trust import DEFAULT

    monkeypatch.setenv("GEMINI_API_KEY", "not-a-real-key")
    monkeypatch.delenv(KEY_ENV, raising=False)
    monkeypatch.delenv(MODEL_ENV, raising=False)
    monkeypatch.setattr(samt.setup, "interactive", lambda: True)
    client = FakeClient()
    use_client(monkeypatch, client)
    root = scaffold_folder(tmp_path / "notes")
    goal = (root / "FINAL_RESULT.md").read_bytes()
    app, _, _ = make_app(root, consent=DEFAULT, saved=False)
    async with app.run_test(size=(100, 36)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await start_on_home(app, pilot, "draft")
        await settle(app, pilot, lambda: app.session.talks["home"].code is not None and app.session.busy is None)
        talked = app.session.talks["home"]
        assert talked.code == EXIT_NO_REPORT and not talked.failed
        assert any("this folder is not set up for samt" in line for line in talked.lines)
    assert (root / "FINAL_RESULT.md").read_bytes() == goal and client.calls == []


@pytest.mark.anyio
async def test_a_draft_row_with_no_key_says_why_and_enter_opens_settings_on_setup(tmp_path: Path, monkeypatch):
    from samt.trust import DEFAULT

    monkeypatch.delenv(KEY_ENV, raising=False)
    root = bare_folder(tmp_path / "notes")
    app, _, _ = make_app(root, consent=DEFAULT, saved=False)
    async with app.run_test(size=(100, 36)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        assert app.session.keyed is False
        rows = app.query_one("#todo", ListView)
        await reached(app, pilot, lambda: any(getattr(item, "todo", None) is not None for item in rows.children))
        at = next(i for i, item in enumerate(rows.children) if getattr(getattr(item, "todo", None), "words", "") == samt.views.DRAFT_WORDS)
        assert samt.views.NEEDS_KEY in app.screen_text() and samt.views.NEEDS_KEY in frame(app)[0]
        # Settings left on another tab: the row still goes to Setup.
        app.session.settings_tab = "health"
        rows.index = at
        rows.focus()
        await pilot.press("enter")
        await reached(app, pilot, lambda: app.session.pane == "settings" and app.session.settings_tab == "setup")
        assert "home" not in app.session.talks and not (root / "FINAL_RESULT.md").exists()
        # A key there -- setup stored it -- and the next look makes the row run.
        monkeypatch.setenv(KEY_ENV, "sk-or-test-not-a-real-key")
        await pilot.press("L")
        await settle(app, pilot, lambda: app.session.keyed is True)
        facts = samt.watch.home_facts(app.session)
        [row] = [row for row in samt.views.start_here(facts) if row.words == samt.views.DRAFT_WORDS]
        assert row.runs == "draft" and row.more == ("creates the two files first (free; nothing that exists is changed)",)


def test_a_look_asks_for_a_key_only_where_the_draft_s_row_is(planted: Path):
    """A key may sit behind a keychain dialog: a look over a goal a person wrote
    never goes near it, on every save."""
    from datetime import date

    from samt.init import goal_text

    def asked() -> bool:
        raise AssertionError("looked for a key")

    # A goal a person wrote: never; nor beside no state file.
    assert look(View(None, None, None), planted, run_tests=False, timeout=5, recheck=never, keyed=asked).keyed is True
    state = (planted / "PROJECT_STATE.md").read_bytes()
    (planted / "PROJECT_STATE.md").unlink()
    assert look(View(None, None, None), planted, run_tests=False, timeout=5, recheck=never, keyed=asked).keyed is True
    # A scaffold beside no state file: it is read, and it is a scaffold.
    write(planted, "FINAL_RESULT.md", goal_text("app", None, date(2026, 10, 29)))
    looked = look(View(None, None, None), planted, run_tests=False, timeout=5, recheck=never, keyed=lambda: False)
    assert looked.scaffold is True and looked.keyed is False and looked.missing == ("PROJECT_STATE.md",)
    # A scaffold, both files.
    (planted / "PROJECT_STATE.md").write_bytes(state)
    looked = look(View(None, None, None), planted, run_tests=False, timeout=5, recheck=never, keyed=lambda: False)
    assert looked.scaffold is True and looked.keyed is False and looked.missing == ()
    # No goal file.
    (planted / "FINAL_RESULT.md").unlink()
    looked = look(View(None, None, None), planted, run_tests=False, timeout=5, recheck=never, keyed=lambda: False)
    assert looked.keyed is False and looked.missing == ("FINAL_RESULT.md",)


@pytest.mark.anyio
@pytest.mark.parametrize(("answer", "added"), [("", True), ("n", False), (None, False)])
async def test_the_note_from_home_is_the_command_s_question_on_the_file_that_is_there(tmp_path: Path, first_minute, answer, added: bool):
    """A rules file here: `Add it? Enter is yes [Y/n]`, one block appended,
    every other byte kept; a no and Escape leave the file as it was."""
    root = bare_folder(tmp_path / "notes")
    rules = b"# my rules\r\nkeep this\r\n"
    (root / "CLAUDE.md").write_bytes(rules)
    app, _, _ = make_app(root)
    async with app.run_test(size=(100, 36)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await start_on_home(app, pilot, "init")
        await answer_setup(app, pilot, ["n", "n", answer], screen="home")
        talked = app.session.talks["home"]
        assert talked.code == 0
        expected = drawn_as_choices(["Add it? Enter is yes [Y/n] " + (answer or "")])
        if answer is None:
            expected = [line.replace("▸", " ") for line in expected]  # Escape: no row taken
        assert any(list(talked.lines[at : at + len(expected)]) == expected for at in range(len(talked.lines)))
        # A no inside init's flow is the person's: Home's row does not ask
        # again (step 14); Escape is no answer, and the row still offers it.
        await settle(app, pilot, lambda: app.session.no_note is None or app.session.note_answered is not None or answer is None)
        assert bool(note_row(app)) is (answer is None)
    after = (root / "CLAUDE.md").read_bytes()
    assert after.startswith(rules) and (b"samt:agent" in after) is added
    assert after == rules or added


@pytest.mark.anyio
async def test_a_note_edited_by_hand_is_said_where_the_closing_steps_were(tmp_path: Path, first_minute):
    """The closing steps are Home's; what was left alone is still said, under
    the heading it has on the command line."""
    from samt import notes

    root = bare_folder(tmp_path / "notes")
    (root / "CLAUDE.md").write_text("# rules\n", encoding="utf-8")
    notes.install(root, "CLAUDE.md")
    text = (root / "CLAUDE.md").read_text(encoding="utf-8")
    (root / "CLAUDE.md").write_text(text.replace("Done", "DONE", 1), encoding="utf-8")
    app, _, _ = make_app(root)
    async with app.run_test(size=(100, 36)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await start_on_home(app, pilot, "init")
        await answer_setup(app, pilot, ["n", "n"], screen="home")
        lines = list(app.session.talks["home"].lines)
    assert lines[lines.index("Next") + 1] == "  CLAUDE.md: the note was edited by hand; left as yours"
    assert not any(line.lstrip().startswith("1.") for line in lines[lines.index("Next") :])


@pytest.mark.anyio
async def test_a_paragraph_pasted_at_the_description_arrives_whole(tmp_path: Path, first_minute):
    """`Input` keeps a paste's first line; the description is a paragraph, and
    a person pastes one. Joined in the field with its line breaks shown,
    nothing answered by it, and given back whole: a pasted issue keeps its
    paragraphs and its code's indents (2026-11-21)."""
    from textual.events import Paste

    root = scaffold_folder(tmp_path / "notes")
    app, _, _ = make_app(root)
    async with app.run_test(size=(100, 36)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await start_on_home(app, pilot, "draft")
        await answer_setup(app, pilot, ["y"], screen="home", end=False)
        await reached(app, pilot, lambda: app.session.waiting is not None and app.session.waiting.asking == "> ")
        # The question waits before its field has focus: on a loaded runner
        # `app.focused` was still the transcript (the first public CI run).
        await reached(app, pilot, lambda: isinstance(app.focused, samt.watch.AnswerField))
        field = app.focused
        count = len(app.session.talks["home"].lines)
        field.post_message(Paste("a todo app\r\n\r\nthat keeps items\n    across restarts\n"))
        await reached(app, pilot, lambda: field.value == "a todo app⏎⏎that keeps items⏎    across restarts")
        # It answered nothing: the same question waits, until Enter.
        assert app.session.waiting.asking == "> " and len(app.session.talks["home"].lines) == count
        await pilot.press("enter")
        await answer_setup(app, pilot, ["", "n", "none"], screen="home")
        assert app.session.talks["home"].code == 0
    [call] = first_minute.calls
    assert repr("a todo app\n\nthat keeps items\n    across restarts")[1:-1] in str(call)


@pytest.mark.anyio
async def test_a_key_pasted_in_the_hidden_field_keeps_its_first_line(tmp_path: Path):
    """A key is not a paragraph: a line ending after it is no part of it."""
    from textual.events import Paste

    root = bare_folder(tmp_path / "notes")
    app, _, _ = make_app(root)

    def asks(root_: Path, talk: samt.cli.Talk) -> None:
        talk.say(f"read {len(talk.ask_secret('key: '))}")

    with pytest.MonkeyPatch.context() as patch:
        patch.setitem(samt.watch.COMMANDS, "asks", ("asks", asks))
        async with app.run_test(size=(100, 36)) as pilot:
            await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
            app._converse("asks")
            await reached(app, pilot, lambda: isinstance(app.focused, samt.watch.HiddenField))
            app.focused.post_message(Paste("abc\nnext"))
            await reached(app, pilot, lambda: app.focused.value == "abc")
            await pilot.press("enter")
            await settle(app, pilot, lambda: app.session.talks["home"].code == 0 and app.session.busy is None)
            assert "read 3" in app.session.talks["home"].lines


@pytest.mark.anyio
@pytest.mark.parametrize("size", [(100, 36), (80, 24)])
async def test_a_draft_longer_than_the_pane_can_be_read_back_before_it_is_approved(tmp_path: Path, monkeypatch, size):
    """What is approved must be readable: at the review the top of a long draft
    is above the pane. PageUp moves the transcript, the question and the focus
    stay, a redraw with no new line leaves it there, and PageDown brings it back."""
    from test_cli import use_client
    from test_draft import drafted
    from test_proposer import FakeClient

    from samt.proposer import MODEL_ENV

    monkeypatch.setattr(samt.setup, "interactive", lambda: True)
    monkeypatch.setenv(KEY_ENV, "sk-or-test-not-a-real-key")
    monkeypatch.delenv(MODEL_ENV, raising=False)
    phases = [
        {"title": f"Stage {n}", "criteria": [{"outcome": f"thing {n}.{m} works", "anchor": {"kind": "file_exists", "path": f"src/t{n}{m}.py"}} for m in range(4)]}
        for n in range(1, 4)
    ]
    use_client(monkeypatch, FakeClient(drafted(*phases)))
    root = scaffold_folder(tmp_path / "notes")
    app, _, _ = make_app(root)
    async with app.run_test(size=size) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await start_on_home(app, pilot, "draft")
        await answer_setup(app, pilot, ["y", "a big app"], screen="home", end=False)
        # The review, a choice of three (the plan, item 2).
        await reached(app, pilot, lambda: app.session.waiting is not None and app.session.waiting.letters == ("y", "c", "n"))
        await pilot.pause()
        field = app.focused
        assert isinstance(field, samt.watch.AnswerField)
        assert "Stage 1" not in frame(app)[0]  # the draft's top, above the pane
        question = "Don't write it"  # its last row, on the field's own row
        seen = False
        for _ in range(12):
            await pilot.press("pageup")
            await pilot.pause()
            text = frame(app)[0]
            assert app.focused is field and question.strip() in text
            if "Stage 1" in text:
                seen = True
                break
        assert seen, text
        # A redraw with no new line: a file saved, the clock. It stays.
        app._render()
        await pilot.pause()
        assert "Stage 1" in frame(app)[0]
        # Keys for the transcript type nothing.
        assert field.value == ""
        for _ in range(12):
            await pilot.press("pagedown")
        await pilot.pause()
        assert "Stage 1" not in frame(app)[0]
        # The answer goes where it always went; new lines hold at the bottom.
        await answer_setup(app, pilot, ["n", "none"], screen="home")
        assert app.session.talks["home"].code == 0


@pytest.mark.anyio
@pytest.mark.parametrize("size", [(120, 40), (100, 36), (80, 24)])
async def test_the_draft_s_four_items_are_all_on_screen_above_its_question(tmp_path: Path, first_minute, size):
    """Rule 5: where the call goes and what it costs are on the screen the
    person is looking at when asked. At 80 by 24 Home's rows pushed `Does:` and
    `Model:` off the top, so a conversation running on Home has the pane; its
    rows come back when it ends."""
    from samt.draft import OFFER_TITLE
    from samt.trust import DEFAULT

    root = bare_folder(tmp_path / "notes")  # the alert under the header takes a row here too
    app, _, _ = make_app(root, consent=DEFAULT, saved=False)
    async with app.run_test(size=size) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await start_on_home(app, pilot, "draft")
        await reached(app, pilot, lambda: app.session.waiting is not None and app.session.waiting.asking.startswith("Draft FINAL_RESULT.md now?"))
        await pilot.pause()
        rows = [row.split("│", 1)[-1].strip() for row in frame(app)[0].splitlines()]  # beside the sidebar
        at = next(index for index, row in enumerate(rows) if row.startswith("Draft FINAL_RESULT.md now?"))
        labels = [row.split()[0] for row in rows[:at] if row and row.split()[0] in ("Does:", "Model:", "Sent:", "Cost:")]
        assert labels == ["Does:", "Model:", "Sent:", "Cost:"]
        if size != (80, 24):  # with the title; at 80 by 24 the items fill the pane
            assert OFFER_TITLE in rows
        assert not app.query_one("#todo").display and isinstance(app.focused, samt.watch.AnswerField)
        await pilot.press("enter")
        await answer_setup(app, pilot, ["none"], screen="home")
        # Focus on the result's count lines where it kept what --details adds
        # there (step 16), else on Home's rows.
        kept = app.session.talks["home"].result_counts()
        await reached(app, pilot, lambda: isinstance(app.focused, samt.watch.Transcript) if kept else app.focused is app.query_one("#todo"))
        assert app.query_one("#todo").display
        assert not app.query_one("#talk-home").has_class("-whole")


@pytest.mark.anyio
async def test_a_question_too_wide_for_its_row_leaves_room_to_type_the_answer(tmp_path: Path, first_minute):
    """The note's question is 77 columns and a pane at 80 is narrower: the
    field beside it fell off the row, and what was typed could not be seen."""
    from samt import notes
    from samt.trust import DEFAULT

    root = bare_folder(tmp_path / "notes")
    app, _, _ = make_app(root, consent=DEFAULT, saved=False)
    async with app.run_test(size=(80, 24)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await start_on_home(app, pilot, "init")
        await answer_setup(app, pilot, ["n", "n"], screen="home", end=False)
        await reached(app, pilot, lambda: app.session.waiting is not None and app.session.waiting.asking == notes.CHOOSE)
        await pilot.pause()
        await pilot.press("1", "space", "3")
        await pilot.pause()
        rows = frame(app)[0].splitlines()
        row = next(row for row in rows if "skips the note:" in row)
        assert "1 3" in row  # what is typed, beside the end of the question
        assert any("Agent? one or more numbers" in each for each in rows)
        # The command's own line is untouched: only where the pane breaks it.
        assert app.session.waiting.asking == notes.CHOOSE
        await pilot.press("enter")
        await settle(app, pilot, lambda: app.session.talks["home"].code == 0 and app.session.busy is None)
        assert notes.CHOOSE + "1 3" in app.session.talks["home"].lines
    assert (root / "CLAUDE.md").is_file() and (root / "GEMINI.md").is_file()


def test_a_question_breaks_only_where_it_would_leave_the_field_no_room():
    lines = samt.watch.prompt_lines
    assert lines("Draft now? Enter is no [y/N] ", 72) == ["Draft now? Enter is no [y/N] "]
    room = 72 - samt.watch.ANSWER_ROOM
    broken = lines("Agent? one or more numbers, for example 1 3; Enter or `none` skips the note: ", 72)
    assert len(broken) == 2 and all(len(each) <= room + 1 for each in broken)
    assert " ".join(each.strip() for each in broken) + " " == "Agent? one or more numbers, for example 1 3; Enter or `none` skips the note: "
    assert broken[-1].endswith(": ")  # the typed answer stands off it, as at a terminal
    assert lines("anything at all", 0) == ["anything at all"]  # before the first layout


def test_a_conversation_with_the_whole_pane_is_sized_to_it():
    assert samt.watch.talk_rows(30, asking=True, whole=True) == 27
    assert samt.watch.talk_rows(30, asking=False, whole=True) == 28
    assert samt.watch.talk_rows(0, asking=True, whole=True) == 1  # before the first layout


def test_the_words_of_home_s_new_rows_keep_to_the_screen_rules():
    from samt.screen import banned

    for line in (samt.views.DRAFT_WORDS, samt.views.SETUP_FIRST_WORDS, samt.views.NEEDS_KEY, samt.views.UNCHANGED, samt.watch.ANSWER_HINTS):
        assert banned(line) == [], line


@pytest.mark.anyio
async def test_escape_at_the_model_s_question_stops_the_draft_and_sends_nothing_more(tmp_path: Path, monkeypatch):
    """The answer to `samt asks:` is the same reader. Its Escape must not read
    as "draft now", which is one more paid call: the one already made stays in
    the ledger, and no other is sent."""
    from test_chat import ScriptedClient
    from test_cli import use_client
    from test_draft import drafted, question

    from samt import ledger
    from samt.proposer import MODEL_ENV

    monkeypatch.setattr(samt.setup, "interactive", lambda: True)
    monkeypatch.setenv(KEY_ENV, "sk-or-test-not-a-real-key")
    monkeypatch.delenv(MODEL_ENV, raising=False)
    client = ScriptedClient(question(), drafted())
    use_client(monkeypatch, client)
    root = scaffold_folder(tmp_path / "notes")
    goal = (root / "FINAL_RESULT.md").read_bytes()
    app, _, _ = make_app(root)
    async with app.run_test(size=(100, 36)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await start_on_home(app, pilot, "draft")
        await answer_setup(app, pilot, ["y", "a todo app", None, "none"], screen="home")
        talked = app.session.talks["home"]
        assert talked.code == 0 and "Not written; the scaffold stays." in talked.lines
    assert [each.kind for each in ledger.read(root)[0]] == ["draft"]
    assert (root / "FINAL_RESULT.md").read_bytes() == goal


@pytest.mark.anyio
async def test_closing_the_window_while_the_description_is_typed_sends_nothing(tmp_path: Path, first_minute):
    from samt import ledger

    root = scaffold_folder(tmp_path / "notes")
    app, _, _ = make_app(root)
    async with app.run_test(size=(100, 36)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await start_on_home(app, pilot, "draft")
        await answer_setup(app, pilot, ["y"], screen="home", end=False)
        await reached(app, pilot, lambda: app.session.waiting is not None and app.session.waiting.asking == "> ")
        await reached(app, pilot, lambda: isinstance(app.focused, samt.watch.AnswerField))
        # Half a thought typed, never Enter; then `ctrl+q` from inside the
        # field, and yes to its question, as a person quits.
        await pilot.press("h", "a", "l", "f")
        await pilot.press("ctrl+q")
        await reached(app, pilot, lambda: isinstance(app.focused, samt.watch.QuitField))
        await pilot.press("y")  # a choice: `y` alone quits
    assert first_minute.calls == [] and ledger.read(root)[0] == []


async def start_note(app, pilot) -> None:
    await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
    await start_on_home(app, pilot, "note")


def goal_and_state(root: Path) -> Path:
    """`bare_folder` with a goal a person wrote, and the state file."""
    from samt.sync import plan, write

    bare_folder(root)
    (root / "FINAL_RESULT.md").write_text("# g\n\n## Phase 1 -- One\n- `src/app.py` exists\n", encoding="utf-8")
    write(plan(root))
    return root


def note_row(app):
    return [row for row in samt.views.yours_to_do(samt.watch.home_facts(app.session)) if row.runs == "note"]


@pytest.mark.usefixtures("asked_as_before")
@pytest.mark.anyio
async def test_the_note_row_adds_the_note_to_the_file_here_through_init_s_own_step(tmp_path: Path, monkeypatch, first_minute):
    """A goal, a CLAUDE.md with no note: the row, the command's question, and
    the same bytes `samt init --write` writes at a terminal; then no row."""
    twin = goal_and_state(tmp_path / "a" / "notes")
    (twin / "CLAUDE.md").write_bytes(b"# rules\r\nkeep\r\n")
    terminal, code = init_at_a_terminal(twin, [""], monkeypatch)
    assert code == 0, terminal

    root = goal_and_state(tmp_path / "b" / "notes")
    (root / "CLAUDE.md").write_bytes(b"# rules\r\nkeep\r\n")
    app, _, _ = make_app(root)
    async with app.run_test(size=(100, 36)) as pilot:
        await start_note(app, pilot)
        assert note_row(app)[0].words == "CLAUDE.md has no note for your coding agent: samt adds one (free; asks first)"
        await answer_setup(app, pilot, [""], screen="home")
        talked = app.session.talks["home"]
        assert talked.code == 0
        # The terminal's lines, less the two that say both files have nothing
        # to do, which is not what this row was for.
        said = [line for line in terminal if "nothing to do" not in line and "both exist" not in line]
        assert len(said) == len(terminal) - 2 and list(talked.lines) == drawn_as_choices(said)
        await reached(app, pilot, lambda: app.session.no_note is None)
        assert not note_row(app)
    assert (root / "CLAUDE.md").read_bytes() == (twin / "CLAUDE.md").read_bytes()
    assert first_minute.calls == []


@pytest.mark.usefixtures("asked_as_before")
@pytest.mark.anyio
async def test_the_note_row_with_no_rules_file_asks_which_agent_and_escape_writes_nothing(tmp_path: Path, first_minute):
    root = goal_and_state(tmp_path / "notes")
    app, _, _ = make_app(root)
    async with app.run_test(size=(100, 36)) as pilot:
        await start_note(app, pilot)
        assert note_row(app)[0].words == samt.views.NOTE_ANY_WORDS
        await answer_setup(app, pilot, [None], screen="home")
        assert app.session.talks["home"].code == 0
        assert not (root / "CLAUDE.md").exists() and note_row(app)  # still offered
        await start_on_home(app, pilot, "note")
        await reached(app, pilot, lambda: app.session.waiting is not None)
        await answer_setup(app, pilot, ["1"], screen="home")
        await reached(app, pilot, lambda: app.session.no_note is None)
    assert "samt:agent" in (root / "CLAUDE.md").read_text(encoding="utf-8")


@pytest.mark.anyio
async def test_a_no_to_the_note_row_is_not_asked_again_until_the_files_say_something_else(tmp_path: Path, first_minute):
    """Regression (step 14): Home's row came back after the person said no, on
    every look. A typed no keeps it away while the files say the same; a new
    rules file here is a new question, and the row offers it."""
    root = goal_and_state(tmp_path / "notes")
    (root / "CLAUDE.md").write_bytes(b"# rules\r\nkeep\r\n")
    app, _, _ = make_app(root)
    async with app.run_test(size=(80, 24)) as pilot:
        await start_note(app, pilot)
        await answer_setup(app, pilot, ["n"], screen="home")
        await settle(app, pilot, lambda: app.session.note_answered == ("CLAUDE.md",))
        assert app.session.no_note == ("CLAUDE.md",) and not note_row(app)
        assert samt.views.NOTE_FILE_WORDS.split(" {verb}")[0] not in "\n".join(home_lines(app.session))
        # Looked at again, as after a save: still not asked.
        await pilot.press("L")
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) >= 3)
        assert not note_row(app)
        # A new rules file: the files say something else, and the row is back.
        (root / "AGENTS.md").write_text("# rules\n", encoding="utf-8")
        await pilot.press("L")
        await settle(app, pilot, lambda: app.session.no_note == ("CLAUDE.md", "AGENTS.md"))
        assert note_row(app)[0].words.startswith("CLAUDE.md, AGENTS.md have no note")
    assert (root / "CLAUDE.md").read_bytes() == b"# rules\r\nkeep\r\n"


@pytest.mark.anyio
async def test_phases_in_a_folder_with_no_goal_says_so_on_every_tab(tmp_path: Path):
    """Regression (step 14): with no goal the Report tab was blank, Distance
    and State said "the project has not been read yet" -- it had been read --
    and Contradictions offered a check with nothing to check."""
    root = bare_folder(tmp_path / "shop")
    app, _, _ = make_app(root, saved=False)
    async with app.run_test(size=(80, 24)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("P")
        for key, screen in ((None, "report"), ("D", "distance"), ("S", "state"), ("!", "contradictions")):
            if key:
                await pilot.press(key)
            await reached(app, pilot, lambda: app.session.screen == screen)
            await pilot.pause()
            text = app.screen_text()
            assert text.startswith("This folder has no goal yet.\n" + samt.views.NO_GOAL_PHASES), (screen, text)
            assert samt.views.NO_PROJECT not in text and "shift+c checks" not in text, screen
            drawn = frame(app)[0]
            assert "This folder has no goal yet." in drawn and "(shift+h)" in drawn, screen
        # A goal written: the phases, and the line is gone.
        (root / "FINAL_RESULT.md").write_text("# g\n\n## Phase 1 -- One\n- `src/app.py` exists\n", encoding="utf-8")
        from samt.sync import plan, write as write_state

        write_state(plan(root))
        await pilot.press("L")
        await settle(app, pilot, lambda: app.session.inputs is not None)
        assert "no goal yet" not in app.screen_text()
    assert len(samt.views.NO_GOAL_PHASES) <= 70  # one row of the Report tab at 80 columns


def test_a_look_says_where_the_note_is_wanted(tmp_path: Path):
    from samt import notes

    root = goal_and_state(tmp_path / "notes")
    wanted = lambda: look(View(None, None, None), root, run_tests=False, timeout=5, recheck=never).no_note  # noqa: E731
    assert wanted() == ()  # none of the three here: which agent is the question
    (root / "AGENTS.md").write_text("# rules\n", encoding="utf-8")
    assert wanted() == ("AGENTS.md",)
    (root / "CLAUDE.md").write_text("# rules\n", encoding="utf-8")
    assert wanted() == ("CLAUDE.md", "AGENTS.md")
    notes.install(root, "CLAUDE.md")
    assert wanted() == ("AGENTS.md",)  # the first-match trap: still wanted there
    notes.install(root, "AGENTS.md")
    assert wanted() is None
    # A block a person edited is theirs: nothing to offer.
    text = (root / "CLAUDE.md").read_text(encoding="utf-8")
    (root / "CLAUDE.md").write_text(text.replace("Done", "DONE", 1), encoding="utf-8")
    assert wanted() is None
    # A folder with no goal: Home's own rows; not read.
    (root / "FINAL_RESULT.md").unlink()
    looked = look(View(None, None, None), root, run_tests=False, timeout=5, recheck=never)
    assert looked.no_note is None and looked.missing == ("FINAL_RESULT.md",)


def test_a_folder_with_no_goal_has_no_alert_and_a_goal_gone_from_under_verdicts_does(planted: Path):
    s = session(root=planted)
    s.run = judged(planted)
    problem = "FINAL_RESULT.md is missing"
    missing = Looked(datetime.now(), None, problem, None, False, None, False, missing=("FINAL_RESULT.md",))
    # Verdicts on screen: gone from under them, it qualifies each one.
    s.on_look_done(missing)
    assert f"cannot read the project: {problem}" in alerts(s)
    # Nothing on screen: Home says there is no goal; no alarm over it.
    fresh = session(root=planted)
    fresh.on_look_done(missing)
    assert alerts(fresh) == [] and home_lines(fresh)[0].startswith("This folder has no goal yet.")
    # A goal file that is there and cannot be read is still a problem.
    broken = session(root=planted)
    broken.on_look_done(Looked(datetime.now(), None, "FINAL_RESULT.md: no phases", None, False, None, False))
    assert alerts(broken) == ["cannot read the project: FINAL_RESULT.md: no phases"]


def test_a_line_samt_wrapped_is_broken_once_at_the_pane_s_width():
    from samt import draft, screen

    rendered = draft.offer_screen(
        "openai/gpt-6-luna (the measured default) on OpenRouter (https://openrouter.ai/api/v1); the one key exported, OPENROUTER_API_KEY",
        "priced by the provider (no listed price to estimate with); today $0.00 so far",
        question=False,
    ).render().splitlines()
    broken = samt.watch.reflowed(rendered, 72)
    # Every word, in order; no line longer than the pane; and each item broken
    # once: every line of it but its last is as full as the pane lets it be.
    assert " ".join(broken).split() == " ".join(rendered).split()
    assert all(len(line) <= 72 for line in broken)
    for this, following in zip(broken, broken[1:]):
        if following.startswith(" " * screen.COLUMN) and following.strip():
            assert len(this) + 1 + len(following.split()[0]) > 72, (this, following)
    # Today's words at 80 columns, each once whole.
    assert not any(line.strip() in ("draft;", "file contents", "so far") for line in broken)
    assert len(broken) < len(rendered) + 4


def test_two_sentences_of_a_result_stay_apart_where_their_text_looks_like_one_broken():
    """Regression (noted while step 9 was built, fixed in step 14): at 80 by
    24 `samt next`'s result read `1 approved, 1 deleted Recorded in
    .samt/history, ...`. The first sentence is long enough at `WIDTH` that
    `Recorded` would not have fitted on it, which is what a line `screen.wrap`
    broke looks like; only where `wrap` broke, noted while the body ran
    (`screen.noting`), tells the two apart."""
    from samt import screen
    from samt.cli import next_result

    breaks = screen.Breaks()
    with screen.noting(breaks):
        lines = list(next_result(
            kept=2, by_model=1, by_template=1, fallbacks=(), edited_template=1, template=False,
            approved=1, deleted=1, kept_record=None, details=False,
            # The result's next sentence as the run that was seen had it.
            checks_line="Recorded in .samt/history, new and git-ignored; `samt history` reads it",
        ))
    # Two sentences under one column, the first ending where wrap would end it.
    first, second = lines[1], lines[2]
    assert first == "  1 instruction written by the model, 1 edited by you; 1 approved, 1 deleted"
    assert second.startswith("  Recorded in")
    assert samt.watch._broken_off(first, second, 2)  # the text alone cannot tell
    drawn = samt.watch.reflowed(lines, 72, breaks)
    assert [line for line in drawn if line.startswith("  Recorded in")], drawn
    assert not any("deleted Recorded" in line for line in drawn)
    # Without the breaks, as before: one paragraph.
    assert any("deleted Recorded" in line for line in samt.watch.reflowed(lines, 72))
    # A sentence wrap did break is still put back together once.
    long = screen.wrap("word " * 30)
    with screen.noting(breaks):
        noted = screen.wrap("word " * 30)
    assert noted == long  # what wrap returns does not change
    assert samt.watch.reflowed(noted, 60, breaks) == textwrap.wrap("  " + " ".join(["word"] * 30), 60, subsequent_indent="  ")


def test_wrap_is_the_same_listened_to_or_not_and_listens_only_on_its_thread():
    from samt import screen

    breaks = screen.Breaks()
    text = "a sentence long enough to be broken twice " * 4
    plain = screen.wrap(text, indent="    ", first="  ")
    with screen.noting(breaks) as noted:
        assert noted is breaks
        assert screen.wrap(text, indent="    ", first="  ") == plain
    assert breaks.starts == {plain[0]} and breaks.broken == set(zip(plain, plain[1:]))
    assert breaks.joins(plain[0], plain[1]) is True and breaks.joins("x", plain[0]) is False
    assert breaks.joins("x", "never made by wrap") is None
    # Once the body is done nothing more is noted.
    screen.wrap("another " * 30)
    assert breaks.starts == {plain[0]}


def test_a_row_whose_label_leaves_one_space_continues_under_its_column():
    """Regression (noted while step 8 was built, fixed in step 14): the
    `copilot stop hook` label is 17 characters, so `hooks.status` leaves one
    space before the row's words and no run of two marks the column; at 80
    columns the row wrapped under column 0, `here;` on a line of its own.
    Its next line, the command's own continuation, names the column."""
    from samt import hooks

    row = "copilot stop hook not installed (no ~/.copilot and no .github/copilot/ here;"
    rest = " " * hooks.STATUS_COLUMN + "`samt hooks --install --agent copilot` adds it)"
    drawn = samt.watch.reflowed([row, rest], 72)
    assert drawn == [
        "copilot stop hook not installed (no ~/.copilot and no .github/copilot/",
        "                  here; `samt hooks --install --agent copilot` adds it)",
    ]
    # A quoted command is one word, as the command keeps it: never broken inside.
    narrow = samt.watch.reflowed([row, rest], 56)
    assert any("`samt hooks --install --agent copilot`" in line for line in narrow), narrow
    assert all(line.startswith(" " * hooks.STATUS_COLUMN) for line in narrow[1:]), narrow
    # A next line that is not this one's rest names no column.
    assert samt.watch.reflowed(["label one " + "word " * 11, "          short"], 60)[1].startswith("word")


def test_the_hooks_tab_s_sections_stay_apart_and_its_rows_under_their_column(tmp_path: Path):
    """The Hooks tab's lines as `hooks.status` reads them, at the pane's
    width: every row's words under column 18, and `To change`'s three lines
    each a line of its own, as `screen.wrap` made them."""
    from samt import hooks, screen

    root = tmp_path / "p"
    root.mkdir()
    breaks = screen.Breaks()
    with screen.noting(breaks):
        lines = hooks.status(root).splitlines()
    for width in (58, 62, 74):
        drawn = samt.watch.reflowed(lines, width, breaks)
        assert " ".join(" ".join(drawn).split()) == " ".join(" ".join(lines).split())
        assert "here;" not in [line.strip() for line in drawn], (width, drawn)
        heading = drawn.index("To change")
        changes = [line for line in drawn[heading + 1 :] if line.startswith("  `samt hooks")]
        assert len(changes) == 3, (width, drawn)
        for line in drawn[:heading]:
            if line and not line[0].isspace():
                continue
            assert not line or line.startswith(" " * hooks.STATUS_COLUMN), (width, line)


def test_lines_a_wrap_did_not_break_stay_apart():
    full = "  Does:   " + "word " * 13 + "x"
    assert len(full) > 60
    # Another row of its own, under a label to the left of the column.
    assert samt.watch.reflowed([full, "  Model:  y"], 60)[-1] == "  Model:  y"
    # Under the column, but its first word would have fit at 80: the command's own line.
    short = "  Does:   " + "word " * 11 + "x"
    assert samt.watch.reflowed([short, "          y"], 60)[-1] == "          y"
    # What fits the pane is not touched, whatever follows.
    assert samt.watch.reflowed(["a" * 40, "b" * 40], 60) == ["a" * 40, "b" * 40]
    # An empty line is never the rest of one.
    assert samt.watch.reflowed(["  Does:   " + "word " * 14 + "x", ""], 60)[-1] == ""


def test_the_note_s_words_keep_to_the_screen_rules():
    from samt.screen import banned

    for line in (samt.views.NOTE_ANY_WORDS, samt.views.NOTE_FILE_WORDS.format(files="CLAUDE.md", verb="has")):
        assert banned(line) == [], line


@pytest.mark.anyio
async def test_nothing_draws_on_a_window_that_has_closed(planted: Path):
    """A worker finishing or focus moving can land after the widgets are gone.
    Found under load, as `NoMatches: #hints` and `#header`, a traceback at quit."""
    app, _, _ = make_app(planted)
    async with app.run_test(size=(100, 36)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
    assert not app.is_running
    app._render()
    app.on_descendant_focus()
    app._render_talks()
    app._focus_screen()
    app._refresh_peek()
    app._start(Tier.LOOK)
    assert app.session.busy is None  # started nothing either


@pytest.mark.anyio
async def test_a_tab_s_read_that_comes_back_after_the_window_closed_is_kept_and_draws_nothing(planted: Path):
    """A History or Settings tab's read finishing as the window closes. Found
    under load, 2026-11-03: `_read_done` read `self.focused` with no screen
    left, and `ScreenStackError` failed the palette test at its exit."""
    from types import SimpleNamespace

    from textual.worker import WorkerState

    app, _, _ = make_app(planted)
    async with app.run_test(size=(100, 36)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
    assert not app.is_running
    app._read_done(SimpleNamespace(state=WorkerState.SUCCESS, worker=SimpleNamespace(name="setup", result=("mode  manual",))))
    assert app.session.read["setup"] == ("mode  manual",)
    app._read_done(SimpleNamespace(state=WorkerState.ERROR, worker=SimpleNamespace(name="hooks", error=RuntimeError("bug"))))
    assert app.session.read["hooks"] == (samt.watch.READ_FAILED,) and "RuntimeError: bug" in app.session.crashes[-1]


@pytest.mark.anyio
async def test_home_s_step_read_that_comes_back_after_the_window_closed_is_kept_and_draws_nothing(planted: Path):
    """Home's *Next step* facts, read again after a check on a worker of their
    own, finishing as the window closes. Found under load on a Windows runner,
    2026-11-28: `_render_home` queried `#home` on a screen already emptied, and
    `NoMatches` failed a Phases test at its exit."""
    from types import SimpleNamespace

    from textual.worker import WorkerState

    app, _, _ = make_app(planted)
    async with app.run_test(size=(100, 36)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
    assert not app.is_running
    steps = app.session.steps
    assert steps is not None
    app.on_worker_state_changed(SimpleNamespace(state=WorkerState.SUCCESS, worker=SimpleNamespace(group="steps", result=steps)))
    assert app.session.steps is steps
    app._render_home()


# --- the hooks from the Settings pane's Hooks tab (step 7) -------------------------
#
# Two rows under bare `samt hooks`' lines: install, through a list of the
# coding agents first (the window's `--agent`), and remove. Each runs
# `cli.hooks_body` -- `samt hooks --install`'s and `--uninstall`'s own body --
# with the window's confirmation: the files the plan would change, what each
# gets or loses, then `[y/N]`. A row is not a typed flag, so it asks; the
# command line asks nothing.


def git_project(tmp_path: Path, name: str) -> Path:
    root, _, _ = sample_project(tmp_path / name)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    return root


async def open_hooks(app, pilot) -> None:
    """Settings, then its Hooks tab, read."""
    await pilot.press("O")
    await reached(app, pilot, lambda: "setup" in app.session.read)
    app.action_step_tab(3, "settings")
    await reached(app, pilot, lambda: app.session.screen == "hooks" and "hooks" in app.session.read)


async def hooks_row(app, pilot, index: int) -> None:
    """Enter on the Hooks tab's row: 0 install, 1 remove."""
    rows = app.query_one("#hooks-rows", ListView)
    await reached(app, pilot, lambda: len(rows.children) == 2)
    rows.index = index
    rows.focus()
    await pilot.press("enter")


def files_of(root: Path, names) -> dict[str, bytes | None]:
    return {name: (root / name).read_bytes() if (root / name).exists() else None for name in names}


HOOK_FILES = (".git/hooks/pre-commit", ".claude/settings.local.json", ".codex/hooks.json", ".git/info/exclude")


@pytest.mark.anyio
@pytest.mark.parametrize("size", [(100, 36), (80, 24)])
async def test_install_from_the_hooks_tab_asks_first_and_writes_what_the_command_writes(tmp_path: Path, monkeypatch, size):
    from samt.cli import HOOKS_INSTALL_ASK, hooks_app, hooks_screen
    from samt.hooks import plan_install

    monkeypatch.delenv("NO_COLOR", raising=False)
    # The command at a terminal, in a twin folder: the same agents by flag.
    twin = git_project(tmp_path, "a")
    # The twin in the window's words for the commands it has a door for (item 9).
    with samt.screen.doors(samt.watch.DOORS):
        typed = CliRunner().invoke(hooks_app, [str(twin), "--install", "--agent", "claude", "--agent", "codex"])
    assert typed.exit_code == 0, typed.stderr

    root = git_project(tmp_path, "b")
    app, calls, _ = make_app(root, typed_timeout=5)
    async with app.run_test(size=size) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await open_hooks(app, pilot)
        before = tree(root)
        await hooks_row(app, pilot, 0)
        # First the agents, the ones found here ticked: the suite's home holds ~/.claude.
        await reached(app, pilot, lambda: app.session.choosing is not None)
        agents = app.query_one("#hooks-agents", ListView)
        await reached(app, pilot, lambda: app.focused is agents and len(agents.children) == 4)
        assert app.session.ticked == ("claude",)
        assert hints(app.session).startswith(samt.watch.CHOOSING_HINTS)
        assert app.screen_text().splitlines()[-5:] == [
            samt.views.AGENTS_ASK,
            *samt.views.agent_lines(samt.cli.hooks_agents(root), ("claude",)),
        ]
        assert "[x] Claude Code" in frame(app)[0] and "[ ] Codex CLI" in frame(app)[0]
        colours = frame(app)[1]
        # Space ticks the one highlighted; Enter goes on.
        await pilot.press("down", "space")
        assert app.session.ticked == ("claude", "codex")
        await reached(app, pilot, lambda: "[x] Codex CLI" in frame(app)[0])
        await pilot.press("enter")
        await reached(app, pilot, lambda: app.session.waiting is not None)
        talked = app.session.talks["hooks"]
        assert talked.command == "samt hooks --install --agent claude --agent codex"
        assert app.session.choosing is None
        # Nothing is written before the yes, and the list is the plan's.
        assert tree(root) == before
        listed = hooks_screen(root, plan_install(root, ["claude", "codex"]), True).lines()
        assert talked.shown()[1:] == drawn_as_choices(list(listed))
        assert talked.asking == HOOKS_INSTALL_ASK
        # All of it on screen above the question, at 80 by 24 too: the
        # conversation has the pane while it runs.
        await pilot.pause()
        drawn = frame(app)[0]
        for name in HOOK_FILES:
            assert str(Path(name)) in drawn, (name, drawn)
        assert listed[0] in drawn and "Install these?" in drawn and "▸ n  No" in drawn
        colours |= frame(app)[1]
        await answer_setup(app, pilot, ["y"], screen="hooks")
        assert talked.code == 0
        # After the yes, the command's own lines, as the command line prints them.
        answered = talked.lines.index("  n  No")  # the choice's last row, y taken
        assert list(talked.lines[answered + 1 :]) == typed.stderr.splitlines()
        assert conversation_lines(app, "#talk-settings") == talked.shown()
        # The tab read again shows them installed; the rows are back.
        await reached(app, pilot, lambda: "installed;" in "\n".join(app.session.read.get("hooks", ())))
        assert app.query_one("#hooks-rows").display
        colours |= frame(app)[1]
    assert files_of(root, HOOK_FILES) == files_of(twin, HOOK_FILES)
    assert all(files_of(root, HOOK_FILES).values())
    assert calls == []
    assert colours <= PALETTE, sorted(colours - PALETTE)


@pytest.mark.anyio
@pytest.mark.parametrize("answer", ["", None, "n"])
async def test_enter_alone_escape_or_no_at_the_install_s_question_writes_nothing(tmp_path: Path, answer):
    from samt.cli import HOOKS_NOT_INSTALLED

    root = git_project(tmp_path, "p")
    app, calls, _ = make_app(root, typed_timeout=5)
    async with app.run_test(size=(100, 36)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await open_hooks(app, pilot)
        before = tree(root)
        await hooks_row(app, pilot, 0)
        await reached(app, pilot, lambda: app.session.choosing is not None and len(app.query_one("#hooks-agents").children) == 4)
        await pilot.press("enter")
        await answer_setup(app, pilot, [answer], screen="hooks")
        talked = app.session.talks["hooks"]
        assert talked.code == 0
        assert talked.lines[-1] == f"samt: {HOOKS_NOT_INSTALLED}"
        assert tree(root) == before
    assert calls == []


@pytest.mark.anyio
async def test_escape_on_the_agents_list_closes_it_and_none_ticked_is_the_pre_commit_alone(tmp_path: Path):
    root = git_project(tmp_path, "p")
    app, _, _ = make_app(root, typed_timeout=5)
    async with app.run_test(size=(100, 36)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await open_hooks(app, pilot)
        before = tree(root)
        await hooks_row(app, pilot, 0)
        agents = app.query_one("#hooks-agents", ListView)
        await reached(app, pilot, lambda: app.focused is agents and len(agents.children) == 4)
        # Escape: the list closes, nothing is written, the rows have focus again.
        await pilot.press("escape")
        await reached(app, pilot, lambda: app.focused is app.query_one("#hooks-rows"))
        assert app.session.choosing is None and "hooks" not in app.session.talks
        assert not agents.display and app.query_one("#hooks-rows").display
        assert tree(root) == before
        # Again, Claude Code unticked: none ticked is `--agent none`.
        await hooks_row(app, pilot, 0)
        await reached(app, pilot, lambda: app.focused is agents and len(agents.children) == 4)
        agents.index = 0
        await pilot.press("space")
        assert app.session.ticked == ()
        await pilot.press("enter")
        await answer_setup(app, pilot, ["yes"], screen="hooks")
        talked = app.session.talks["hooks"]
        assert talked.command == "samt hooks --install --agent none" and talked.code == 0
        assert talked.shown()[2].startswith(f"  {Path('.git/hooks/pre-commit')} ")
        assert len([line for line in talked.lines if line.startswith("  .")]) == 1
    assert (root / ".git" / "hooks" / "pre-commit").is_file()
    assert not (root / ".claude").exists()


@pytest.mark.anyio
async def test_remove_from_the_hooks_tab_names_what_stays_asks_and_removes_what_the_command_removes(tmp_path: Path):
    from samt.cli import HOOKS_NOT_REMOVED, HOOKS_REMOVE_ASK, hooks_app

    def prepared(name: str) -> Path:
        # samt's hooks, beside an entry of the user's own in the same file.
        root = git_project(tmp_path, name)
        assert CliRunner().invoke(hooks_app, [str(root), "--install"]).exit_code == 0
        settings = root / ".claude" / "settings.local.json"
        data = json.loads(settings.read_text(encoding="utf-8"))
        data["hooks"]["Stop"].append({"hooks": [{"type": "command", "command": "echo mine"}]})
        settings.write_text(json.dumps(data), encoding="utf-8")
        return root

    twin = prepared("a")
    typed = CliRunner().invoke(hooks_app, [str(twin), "--uninstall"])
    assert typed.exit_code == 0, typed.stderr
    root = prepared("b")
    app, _, _ = make_app(root, typed_timeout=5)
    async with app.run_test(size=(80, 24)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await open_hooks(app, pilot)
        # Enter alone: no.
        before = tree(root)
        await hooks_row(app, pilot, 1)
        await answer_setup(app, pilot, [""], screen="hooks")
        talked = app.session.talks["hooks"]
        assert talked.command == "samt hooks --uninstall"
        assert talked.lines[-1] == f"samt: {HOOKS_NOT_REMOVED}" and tree(root) == before
        # Then yes.
        await hooks_row(app, pilot, 1)
        await reached(app, pilot, lambda: app.session.waiting is not None)
        talked = app.session.talks["hooks"]
        assert talked.asking == HOOKS_REMOVE_ASK
        listed = talked.shown()[1:-1]
        assert listed[0] == samt.cli.HOOKS_REMOVE_TITLE
        assert "the rest of the file stays as it is" in " ".join(" ".join(listed).split())
        await answer_setup(app, pilot, ["y"], screen="hooks")
        answered = talked.lines.index("  n  No")  # the choice's last row, y taken
        assert list(talked.lines[answered + 1 :]) == typed.stderr.splitlines()
    assert files_of(root, HOOK_FILES) == files_of(twin, HOOK_FILES)
    # The user's own entry stayed.
    assert "echo mine" in (root / ".claude" / "settings.local.json").read_text(encoding="utf-8")


@pytest.mark.anyio
async def test_a_pre_commit_samt_did_not_write_is_left_alone_named_on_removal_and_refused_on_install(tmp_path: Path):
    from samt.cli import HOOKS_REMOVE_ASK, hooks_app

    root = git_project(tmp_path, "p")
    assert CliRunner().invoke(hooks_app, [str(root), "--install", "--agent", "claude"]).exit_code == 0
    (root / ".git" / "hooks" / "pre-commit").write_bytes(b"#!/bin/sh\necho mine\n")
    refused = CliRunner().invoke(hooks_app, [str(root), "--install"])
    assert refused.exit_code == EXIT_NO_REPORT
    app, _, _ = make_app(root, typed_timeout=5)
    async with app.run_test(size=(100, 36)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await open_hooks(app, pilot)
        before = tree(root)
        # Install: the command's own refusal, no question, nothing written.
        await hooks_row(app, pilot, 0)
        await reached(app, pilot, lambda: app.session.choosing is not None and len(app.query_one("#hooks-agents").children) == 4)
        await pilot.press("enter")
        await settle(app, pilot, lambda: app.session.talks["hooks"].code is not None)
        talked = app.session.talks["hooks"]
        assert talked.code == EXIT_NO_REPORT and talked.asking is None
        assert list(talked.lines) == refused.stderr.splitlines()
        assert tree(root) == before
        # Remove: the foreign pre-commit is named as left alone above the question.
        await hooks_row(app, pilot, 1)
        await reached(app, pilot, lambda: app.session.waiting is not None)
        talked = app.session.talks["hooks"]
        assert talked.asking == HOOKS_REMOVE_ASK
        assert f"  {Path('.git/hooks/pre-commit')} was not written by samt; left alone" in talked.lines
        await answer_setup(app, pilot, [None], screen="hooks")
        assert tree(root) == before


@pytest.mark.anyio
async def test_an_install_with_nothing_to_change_asks_nothing(tmp_path: Path):
    from samt.cli import hooks_app

    root = git_project(tmp_path, "p")
    assert CliRunner().invoke(hooks_app, [str(root), "--install", "--agent", "claude"]).exit_code == 0
    # The twin in the window's words for the commands it has a door for (item 9).
    with samt.screen.doors(samt.watch.DOORS):
        again = CliRunner().invoke(hooks_app, [str(root), "--install", "--agent", "claude"])
    app, _, _ = make_app(root, typed_timeout=5)
    async with app.run_test(size=(100, 36)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await open_hooks(app, pilot)
        before = tree(root)
        await hooks_row(app, pilot, 0)
        await reached(app, pilot, lambda: app.session.choosing is not None and len(app.query_one("#hooks-agents").children) == 4)
        await pilot.press("enter")
        await settle(app, pilot, lambda: app.session.talks["hooks"].code is not None)
        talked = app.session.talks["hooks"]
        assert talked.code == 0 and list(talked.lines) == again.stderr.splitlines()
        assert all("?" not in line for line in talked.lines)
        assert tree(root) == before


def test_the_agents_list_ticks_in_its_own_order_and_closes():
    s = session()
    s.on_choose((("claude", "Claude Code", True), ("codex", "Codex CLI", False), ("gemini", "Gemini CLI", True)))
    assert s.ticked == ("claude", "gemini")
    s.on_tick("codex")
    assert s.ticked == ("claude", "codex", "gemini")
    s.on_tick("claude")
    assert s.ticked == ("codex", "gemini")
    assert samt.watch.install_command(s.ticked)[0] == "samt hooks --install --agent codex --agent gemini"
    assert samt.watch.install_command(())[0] == "samt hooks --install --agent none"
    s.on_unchoose()
    assert s.choosing is None and s.ticked == ()
    s.on_tick("codex")  # nothing open: nothing ticked
    assert s.ticked == ()


def test_the_hooks_tab_s_words_keep_to_the_screen_rules():
    from samt.screen import banned

    for words in (
        samt.views.HOOKS_INSTALL_WORDS,
        samt.views.HOOKS_REMOVE_WORDS,
        samt.views.AGENTS_ASK,
        samt.watch.CHOOSING_HINTS,
        samt.cli.HOOKS_INSTALL_TITLE,
        samt.cli.HOOKS_REMOVE_TITLE,
        samt.cli.HOOKS_NOT_INSTALLED,
        samt.cli.HOOKS_NOT_REMOVED,
    ):
        assert not banned(words), words


# --- the Agents pane's run (step 8 of the plan) -----------------------
#
# Enter on the Agents pane runs `cli.agents_body` as the pane's conversation:
# the command's four items and its question, then the checks, the three
# agents and the judge, offline here with the scripted replies
# `tests/test_cli_agents.py` uses. A yes spends; Enter alone, no and Escape
# spend nothing. The checks the agents ran are the Phases pane's report.


@pytest.fixture
def agents_keyed(monkeypatch):
    """A key and a terminal, and no measured agents table: the judge is the
    same model, as in `tests/test_cli_agents.py`."""
    import samt.measure
    from samt.proposer import MODEL_ENV

    monkeypatch.setenv(KEY_ENV, "sk-or-test-not-a-real-key")
    monkeypatch.delenv(MODEL_ENV, raising=False)
    monkeypatch.setattr(samt.setup, "interactive", lambda: True)
    monkeypatch.setattr(samt.measure, "AGENTS_MEASURED", {})


def agents_client(monkeypatch, *, answered: bool = True):
    """The scripted replies: the checks' recorded proposal, then each
    specialist and the judge -- or none at all, so any call fails the test."""
    from test_chat import ScriptedClient
    from test_cli import use_client
    from test_cli_agents import CONFORMANCE, JUDGE, SCOPE, TESTS, script

    client = ScriptedClient(*script(CONFORMANCE, TESTS, SCOPE, JUDGE)) if answered else ScriptedClient()
    use_client(monkeypatch, client)
    return client


async def run_agents_row(app, pilot) -> None:
    """The Agents pane opened, and Enter on its row (item 7 of
    the plan), which has focus when the pane opens."""
    await pilot.press("A")
    await reached(app, pilot, lambda: app.focused is app.query_one("#agents-rows"))
    await pilot.press("enter")


@pytest.mark.anyio
async def test_the_agents_pane_says_what_the_agents_are_and_the_line_that_runs_them(planted: Path, agents_keyed):
    from samt.views import AGENTS_ABOUT, AGENTS_RUN_WORDS, NEVER_RUN

    app, calls, _ = make_app(planted, typed_timeout=5)
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("A")
        await reached(app, pilot, lambda: app.focused is app.query_one("#agents-rows"))
        assert pane_lines(app.session, "agents") == [AGENTS_ABOUT, "", NEVER_RUN]
        assert " ".join(shown(app, "#agents").split()) == " ".join(" ".join(pane_lines(app.session, "agents")).split())
        assert [item.todo.words for item in app.query_one("#agents-rows").children] == [AGENTS_RUN_WORDS]
        assert shown(app, "#hints").startswith("enter run them  esc menu")
        assert app.query_one("#title-agents").display and not app.query_one("#talk-agents").has_class("-shown")
        assert "in a terminal" not in app.screen_text()
    assert calls == []


@pytest.mark.anyio
async def test_home_s_agents_row_opens_the_pane_on_its_line_and_starts_nothing(planted: Path, agents_keyed):
    app, calls, _ = make_app(planted, typed_timeout=5)
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        rows = app.query_one("#todo", ListView)
        [at] = [at for at, item in enumerate(rows.children) if getattr(getattr(item, "todo", None), "opens", None) == "agents"]
        assert rows.children[at].todo.words == samt.views.AGENTS_START_WORDS
        assert rows.children[at].todo.does == "open Agents"
        rows.index = at
        rows.focus()
        await pilot.press("enter")
        await reached(app, pilot, lambda: app.focused is app.query_one("#agents-rows"))
        assert app.session.pane == "agents" and app.session.talks == {} and app.session.busy is None
    assert calls == []


@pytest.mark.anyio
@pytest.mark.parametrize("size", [(120, 40), (100, 30)])
async def test_the_agents_from_their_pane_are_the_command_s_screen_and_store_what_it_stores(
    tmp_path: Path, monkeypatch, agents_keyed, size
):
    from samt import findings, ledger
    from samt.cli import agents_app
    from samt.report import summary_line
    from samt.trust import save as save_trust

    # The command at a terminal, in a twin folder, with the same replies.
    twin, _, _ = sample_project(tmp_path / "a")
    save_trust(twin, BALANCED)
    agents_client(monkeypatch)
    typed = CliRunner().invoke(agents_app, [str(twin), "--timeout", "5"], input="y\n")
    assert typed.exit_code == 0, typed.stderr

    root, _, _ = sample_project(tmp_path / "b")
    client = agents_client(monkeypatch)
    app, calls, _ = make_app(root, typed_timeout=5)
    async with app.run_test(size=size) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await run_agents_row(app, pilot)
        await reached(app, pilot, lambda: app.session.waiting is not None)
        talked = app.session.talks["agents"]
        assert talked.command == "samt agents --timeout 5"
        # The four items, then the question, before anything is spent; the
        # conversation has the pane, its title and its rule too.
        assert client.calls == [] and ledger.read(root)[0] == []
        question = talked.asking
        assert question == "Send this to OpenRouter? [y/N] "
        await pilot.pause()
        rows = [row.split("│", 1)[-1].strip() for row in frame(app)[0].splitlines()]
        at = next(index for index, row in enumerate(rows) if row.startswith(drawn_as_choices([question])[0]))
        labels = [row.split()[0] for row in rows[:at] if row and row.split()[0] in ("Does:", "Model:", "Sent:", "Cost:")]
        assert labels == ["Does:", "Model:", "Sent:", "Cost:"]
        assert not app.query_one("#agents-scroll").display and not app.query_one("#title-agents").display
        assert app.query_one("#talk-agents").has_class("-whole")
        assert isinstance(app.focused, samt.watch.AnswerField)
        colours = frame(app)[1]
        await answer_setup(app, pilot, ["y"], screen="agents")
        assert talked.code == 0
        # Every line the command prints, question for question.
        lines = without_block(list(talked.lines), drawn_as_choices([question + "y"]))
        assert lines == typed.stderr.splitlines()
        assert conversation_lines(app, "#talk-agents") == talked.shown()
        # The checks they ran first are the Phases pane's, as after shift+c.
        assert app.session.runs == 1 and calls == []
        [entry], _ = history.read(root)
        assert app.session.report == entry.report
        assert " ".join(summary_line(entry.report).split()) in " ".join(" ".join(lines[-3:]).split())
        # The result stored, and the pane shows it after the look that follows.
        assert findings.latest(root) is not None
        await reached(app, pilot, lambda: app.session.findings != ())
        assert app.session.findings == samt.cli.agents_lines(root)
        # The result stored is this run's: the run keeps the pane, the stored
        # section is not drawn above it, the row is beneath it (item 8).
        await reached(app, pilot, lambda: samt.watch.ran_shown(app.session))
        await pilot.pause()
        assert not app.query_one("#agents-scroll").display and not app.query_one("#title-agents").display
        assert [item.todo.words for item in app.query_one("#agents-rows").children] == [samt.views.AGENTS_AGAIN_WORDS]
        assert app.query_one("#agents-rows").display
        # Focus on the result's count lines, which --details would print
        # more under (step 16); opening the pane again goes to its own lines.
        assert isinstance(app.focused, samt.watch.Transcript) and app.session.talks["agents"].count_lines()
        colours |= frame(app)[1]
        await pilot.press("P")
        await pilot.pause()
        assert app.session.screen == "report" and "CONTRADICTED" in app.screen_text()
        colours |= frame(app)[1]
    assert colours <= PALETTE, sorted(colours - PALETTE)
    assert [line.role for line in ledger.read(root)[0] if line.kind == "investigate"] == [
        line.role for line in ledger.read(twin)[0] if line.kind == "investigate"
    ]


def on_screen(app, line: str) -> bool:
    """Is `line` in the pane as drawn, wherever the pane broke it? The
    frame's rows right of the sidebar, joined, spaces collapsed."""
    rows = [row.split("│", 1)[-1] for row in frame(app)[0].splitlines()]
    return " ".join(line.split()) in " ".join(" ".join(rows).split())


@pytest.mark.anyio
@pytest.mark.parametrize("order", ["stored first", "stored after the end", "stored after the look"])
async def test_the_agents_result_stays_on_screen_at_80_by_24_whatever_order_its_events_arrive_in(
    tmp_path: Path, monkeypatch, agents_keyed, order
):
    """Item 5a of the plan: the result of a run on
    the Agents pane vanished once the run ended, and `ctrl+c` -- one full
    render -- brought it back. Three events end a run: the result stored
    (`_agents_stored`, from the worker), the conversation's end
    (`_talk_done`) and the look that follows (`Session.on_look_done`). In
    each order, the result's last line is on screen with no key pressed."""
    root, _, _ = sample_project(tmp_path)
    agents_client(monkeypatch)
    app, calls, _ = make_app(root, typed_timeout=5)
    held: list[str] = []
    if order != "stored first":
        # The worker's instant held back, and delivered on the loop later.
        monkeypatch.setattr(app, "_stored_from_thread", held.append)
    if order == "stored after the end":
        ended = app._talk_done

        def talk_done(code):
            said = ended(code)
            for at in held:
                app._agents_stored(at)
            return said

        monkeypatch.setattr(app, "_talk_done", talk_done)
    async with app.run_test(size=(80, 24)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await run_agents_row(app, pilot)
        await answer_setup(app, pilot, ["y"], screen="agents")
        talked = app.session.talks["agents"]
        assert talked.code == 0
        await reached(app, pilot, lambda: app.session.findings != ())
        if order == "stored after the look":
            await settle(app, pilot, lambda: finished(app, Tier.LOOK) >= 2)
            for at in held:
                app._agents_stored(at)
        await reached(app, pilot, lambda: samt.watch.ran_shown(app.session))
        await settle(app, pilot, lambda: True)
        last = next(line for line in reversed(talked.lines) if line.strip())
        # The run keeps the pane: the stored section is not drawn above it,
        # and the transcript ends on the result's last line.
        assert not app.query_one("#agents-scroll").display and not app.query_one("#title-agents").display
        assert on_screen(app, last), frame(app)[0]


@pytest.mark.anyio
@pytest.mark.parametrize("answer", ["", None, "n"])
async def test_enter_alone_escape_or_no_at_the_agents_question_spends_nothing(planted: Path, monkeypatch, agents_keyed, answer):
    from samt import findings, ledger
    from samt.cli import AGENTS_NOT_RUN

    client = agents_client(monkeypatch, answered=False)
    app, calls, _ = make_app(planted, typed_timeout=5)
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await run_agents_row(app, pilot)
        await answer_setup(app, pilot, [answer], screen="agents")
        talked = app.session.talks["agents"]
        assert talked.code == 0 and talked.lines[-1] == f"samt: {AGENTS_NOT_RUN}"
        assert app.session.runs == 0 and app.session.report is None
        # The pane's own lines come back, the line that runs them under them.
        await reached(app, pilot, lambda: app.focused is app.query_one("#agents-rows"))
        assert [item.todo.words for item in app.query_one("#agents-rows").children] == [samt.views.AGENTS_RUN_WORDS]
    assert client.calls == [] and calls == []
    assert ledger.read(planted)[0] == [] and findings.latest(planted) is None and history.read(planted)[0] == []


@pytest.mark.anyio
async def test_a_paused_folder_s_agents_are_refused_in_the_pane_and_nothing_is_asked(planted: Path, monkeypatch, agents_keyed):
    from samt.cli import AGENTS_PAUSED

    client = agents_client(monkeypatch, answered=False)
    app, _, _ = make_app(planted, consent=Consent(mode="balanced", paused=True), typed_timeout=5)
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await run_agents_row(app, pilot)
        await settle(app, pilot, lambda: "agents" in app.session.talks and app.session.talks["agents"].code is not None)
        talked = app.session.talks["agents"]
        with samt.screen.doors(samt.watch.DOORS):
            assert talked.code == EXIT_NO_REPORT and list(talked.lines) == [f"samt: {samt.screen.said('paused')}"]
        assert talked.asking is None
    assert client.calls == []


@pytest.mark.anyio
async def test_enter_on_the_agents_pane_while_anything_runs_starts_nothing(planted: Path, monkeypatch, agents_keyed):
    agents_client(monkeypatch, answered=False)
    app, _, _ = make_app(planted, typed_timeout=5)
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        app.session.busy = Tier.CHECK
        await run_agents_row(app, pilot)
        await pilot.pause()
        assert "agents" not in app.session.talks
        assert app.session.note == "busy (check); press enter again when it is done"
        app.session.busy = None


def test_the_agents_run_is_samt_agents_with_the_flags_the_window_was_started_with():
    assert samt.watch.agents_run(False, None, print)[0] == "samt agents"
    assert samt.watch.agents_run(True, 30.0, print)[0] == "samt agents --run-tests --timeout 30"


def test_the_agents_pane_s_words_keep_to_the_screen_rules():
    from samt.screen import banned

    for words in (
        samt.views.AGENTS_ABOUT,
        samt.views.AGENTS_RUN_WORDS,
        samt.views.AGENTS_AGAIN_WORDS,
        samt.views.AGENTS_START_WORDS,
        samt.watch.MENU_KEY,
    ):
        assert not banned(words), words


# --- every paid question at 80 by 24 -------------------------------------------------
#
# Rule 5 on the smallest window the plan draws: where a paid question waits,
# its four items are on screen above it. While a question waits on the screen
# shown the ask row and the chat above it step aside (`Session.asked_here`),
# and come back once it is answered.

PAID_QUESTIONS = ["probe", "draft", "agents", "agents-drift", "next", "investigate", "doctor", "seal", "measure", "measure-agents"]
"""Every question in the window that a paid call follows: setup's probe on
the Setup tab, the draft on Home, `samt agents` on the Agents pane -- on the
sample project, and on the drift golden, whose `Sent:` is the longest --
`samt next`'s on the Next pane, `samt check --deep`'s on the Report tab,
`samt doctor`'s probe on the Health tab, `samt seal`'s draft on the
Sealed tab, and `samt measure`'s two rows on the Measure tab."""


@pytest.mark.usefixtures("asked_as_before")
@pytest.mark.anyio
@pytest.mark.parametrize("question", PAID_QUESTIONS)
async def test_every_paid_question_has_its_four_items_above_it_at_80_by_24(
    tmp_path: Path, monkeypatch, request, question: str
):
    import json

    from samt.cli import agents_copy, agents_remove
    from samt.trust import DEFAULT

    removed: Path | None = None
    if question == "probe":
        request.getfixturevalue("first_setup")
        root, _, _ = sample_project(tmp_path / "probe")
        app, _, _ = make_app(root, consent=DEFAULT, saved=False)
        where, asking = "setup", "Send it? Enter is no [y/N]"
    elif question == "draft":
        request.getfixturevalue("first_minute")
        root = bare_folder(tmp_path / "notes")
        app, _, _ = make_app(root, consent=DEFAULT, saved=False)
        where, asking = "home", "Draft FINAL_RESULT.md now?"
    elif question == "agents":
        request.getfixturevalue("agents_keyed")
        agents_client(monkeypatch, answered=False)
        root, _, _ = sample_project(tmp_path / "agents")
        app, _, _ = make_app(root, typed_timeout=5)
        where, asking = "agents", "Send this to OpenRouter? [y/N]"
    elif question == "next":
        from test_cli_next import planted_like

        request.getfixturevalue("agents_keyed")
        next_client(monkeypatch, answered=False)
        root = planted_like(tmp_path / "next")
        app, _, _ = make_app(root, typed_timeout=5)
        where, asking = "next", samt.cli.NEXT_QUESTION.strip()
    elif question in ("investigate", "doctor"):
        from test_chat import ScriptedClient
        from test_cli import use_client

        monkeypatch.setenv(KEY_ENV, "sk-or-test-not-a-real-key")
        use_client(monkeypatch, ScriptedClient())  # any call fails the test
        root, _, _ = sample_project(tmp_path / question)
        app, _, _ = make_app(root, typed_timeout=5)
        where, asking = ("report" if question == "investigate" else "health"), samt.cli.ASK_FIRST.strip()
    elif question == "seal":
        from test_chat import ScriptedClient
        from test_cli import use_client

        monkeypatch.setenv(KEY_ENV, "sk-or-test-not-a-real-key")
        use_client(monkeypatch, ScriptedClient())  # any call fails the test
        root = sealing_shop(tmp_path / "seal", sealed=False)
        app, _, _ = make_app(root, typed_timeout=5)
        where, asking = "sealed", samt.cli.ASK_FIRST.strip()
    elif question.startswith("measure"):
        measuring(monkeypatch)
        root, _, _ = sample_project(tmp_path / "measure")
        app, _, _ = make_app(root, typed_timeout=5)
        where, asking = "measure", samt.cli.MEASURE_QUESTION.strip()
    else:
        from test_cli import use_client
        from test_screens import DRIFT_RUN, LISTED

        from samt.proposer import MODEL_ENV, Replaying

        recorded = json.loads(DRIFT_RUN.read_text(encoding="utf-8"))
        monkeypatch.setenv(KEY_ENV, "sk-or-test-not-a-real-key")
        monkeypatch.setenv(MODEL_ENV, recorded["model"])
        monkeypatch.setattr(samt.setup, "interactive", lambda: True)
        monkeypatch.setattr(samt.cli, "listed_price", lambda model, provider, client=None: LISTED)
        use_client(monkeypatch, Replaying([]))
        root = removed = agents_copy("drift_module")
        app, _, _ = make_app(root, typed_timeout=5)
        where, asking = "agents", "Send this to OpenRouter? [y/N]"
    try:
        async with app.run_test(size=(80, 24)) as pilot:
            await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
            assert app.query_one("#askrow").display
            if where == "setup":
                await start_setup(app, pilot)
                await answer_setup(app, pilot, FIRST_SETUP[:-1], end=False)
            elif where == "home":
                await start_on_home(app, pilot, "draft")
            elif where == "next":
                await write_next_row(app, pilot)
            elif where == "report":
                await investigate_row(app, pilot)
            elif where == "health":
                await probe_line(app, pilot)
            elif where == "sealed":
                await sealed_tab_opened(app, pilot)
                await sealed_row(app, pilot, "seal 1.1")
            elif where == "measure":
                await measure_row(app, pilot, 1 if question == "measure-agents" else 0)
            else:
                await run_agents_row(app, pilot)
            await reached(app, pilot, lambda: app.session.waiting is not None and app.session.waiting.asking.startswith(asking))
            await pilot.pause()
            await pilot.pause()
            assert app.session.asked_here
            assert not app.query_one("#askrow").display and not app.query_one("#chat").display
            rows = [row.split("│", 1)[-1].strip() for row in frame(app)[0].splitlines()]  # beside the sidebar
            at = next((index for index, row in enumerate(rows) if row.startswith(drawn_as_choices([asking])[0])), None)
            assert at is not None, "\n".join(rows)
            labels = [row.split()[0] for row in rows[:at] if row and row.split()[0] in ("Does:", "Model:", "Sent:", "Cost:")]
            assert labels == ["Does:", "Model:", "Sent:", "Cost:"], "\n".join(rows)
            assert isinstance(app.focused, samt.watch.AnswerField)
            # Answered -- no, as Escape is -- and the conversation ended: the
            # ask row is back.
            await answer_setup(app, pilot, [None] * 4, screen=where)
            assert not app.session.asked_here
            await pilot.pause()
            assert app.query_one("#askrow").display
    finally:
        if removed is not None:
            agents_remove(removed)


def test_the_ask_row_steps_aside_only_for_a_conversation_on_the_screen_shown():
    """A conversation running on another pane leaves the ask row where it is:
    the status line on its frame is what says the question waits. On the
    pane shown it steps aside from the first line to the end (item 6 of
    the plan), not only while a question waits."""
    s = session()
    s.on_open("agents")
    assert not s.asked_here
    assert s.on_talk("agents", "samt agents") is Tier.COMMAND
    s.on_started(Tier.COMMAND)
    assert s.asked_here  # running, nothing asked yet
    s.on_asked("Send this to OpenRouter? [y/N] ", False)
    assert s.asked_here
    s.on_open("home")
    assert not s.asked_here and status(s)[0] == "Waiting for your answer"
    s.on_open("agents")
    s.on_answered("n")
    assert s.asked_here  # answered, the command still running
    s.on_went("the judge, model call 2")
    assert samt.watch.working_words(s) == "Agents · the judge, model call 2"
    s.on_talk_done(0)
    assert not s.asked_here


# --- the Next pane's flow (step 9 of the plan) -------------------------
#
# Enter on the Next pane runs `cli.next_body` as the pane's conversation: the
# command's four items and `Run the checks and write? [y/N]`, then the checks,
# `To write`, each instruction under its title with `[a/e/d]` -- the edit read
# as a paragraph in the pane's field, with the pane's `waiting` -- and the
# result, offline here with the replies `tests/test_cli_next.py` scripts.
# Enter alone, no and Escape at the first question spend nothing; Escape
# while an edit is typed is nothing typed. The checks it ran first are the
# Phases pane's report; the store it wrote is the pane's once the look reads it.

EDITED = "Criterion 2.1: write src/app/report.py with def render, or correct the Done line."
"""An edit the writer's checks pass: the criterion, its file and the Done line."""


def next_client(monkeypatch, *, answered: bool = True):
    """The scripted replies: the checks' recorded proposal, then one writer
    reply per instruction -- or none at all, so any call fails the test."""
    from test_chat import ScriptedClient
    from test_cli import use_client
    from test_cli_next import CONTRADICTED_2_1, NEXT_2_2, written
    from test_proposer import recorded

    client = ScriptedClient(recorded(), written(CONTRADICTED_2_1), written(NEXT_2_2)) if answered else ScriptedClient()
    use_client(monkeypatch, client)
    return client


async def write_next_row(app, pilot) -> None:
    """The Next pane opened, and Enter on its row, which has focus when the
    pane opens."""
    await pilot.press("N")
    await reached(app, pilot, lambda: app.focused is app.query_one("#next-rows"))
    await pilot.press("enter")


def _minute_free(lines) -> list[str]:
    """The two runs compared are in two folders, seconds apart: the minute a
    report was issued, as an instruction's `rests on` line names it, taken out."""
    return [re.sub(r"\d{4}-\d\d-\d\d \d\d:\d\dZ", "<when>", line) for line in lines]


@pytest.mark.anyio
async def test_the_next_pane_says_what_samt_next_does_what_it_could_name_and_the_line_that_starts_it(
    tmp_path: Path, agents_keyed
):
    from test_cli_next import planted_like

    from samt.views import NEXT_ABOUT, NEXT_NONE_STORED, NEXT_RUN_WORDS, NEXT_UNCHECKED

    root = planted_like(tmp_path / "one")
    app, calls, _ = make_app(root, typed_timeout=5)
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("N")
        await reached(app, pilot, lambda: app.focused is app.query_one("#next-rows"))
        # No check in the session and none on record: named from the one it runs first.
        assert pane_lines(app.session, "next") == [NEXT_ABOUT, "", NEXT_UNCHECKED, NEXT_NONE_STORED]
        assert " ".join(shown(app, "#next").split()) == " ".join(" ".join(pane_lines(app.session, "next")).split())
        assert [item.todo.words for item in app.query_one("#next-rows").children] == [NEXT_RUN_WORDS]
        assert shown(app, "#hints").startswith("enter start it  esc menu")
        assert app.query_one("#title-next").display and not app.query_one("#talk-next").has_class("-shown")
        assert "in a terminal" not in app.screen_text()
        # After a check: what samt next could write, each as its title names it.
        await pilot.press("C")
        await settle(app, pilot, lambda: app.session.runs == 1)
        assert pane_lines(app.session, "next")[2:5] == [
            "samt can name 2 instructions now: 1 Done line the disk disproves, 1 next step in phase 2",
            "  a Done line the disk disproves, 2.1",
            "  next step, 2.2",
        ]
        assert app.session.named == 2
        assert app.session.chat_view(5, app.screen_text()).screen == "next"
        assert "what samt next does" in samt.chat.SCREEN_NOTES["next"]
    assert calls == [root]


@pytest.mark.anyio
@pytest.mark.parametrize("size", [(120, 40), (80, 24)])
async def test_samt_next_from_its_pane_is_the_command_s_screen_and_stores_what_it_stores(
    tmp_path: Path, monkeypatch, agents_keyed, size
):
    from test_cli_next import CONTRADICTED_2_1, planted_like

    from samt import instructions, ledger
    from samt.cli import NEXT_ANSWER, NEXT_QUESTION, next_app
    from samt.report import summary_line
    from samt.trust import save as save_trust

    answers = ["y", "e", EDITED, "a", "d"]
    # The command at a terminal, in a twin folder, with the same replies and answers.
    twin = planted_like(tmp_path / "a")
    save_trust(twin, BALANCED)
    next_client(monkeypatch)
    # The twin in the window's words for the commands it has a door for (item 9).
    with samt.screen.doors(samt.watch.DOORS):
        typed = CliRunner().invoke(next_app, [str(twin), "--timeout", "5"], input="".join(f"{each}\n" for each in answers))
    assert typed.exit_code == 0, typed.stderr

    root = planted_like(tmp_path / "b")
    client = next_client(monkeypatch)
    app, calls, _ = make_app(root, typed_timeout=5)
    async with app.run_test(size=size) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await write_next_row(app, pilot)
        await reached(app, pilot, lambda: app.session.waiting is not None)
        talked = app.session.talks["next"]
        assert talked.command == "samt next --timeout 5"
        # The four items, then the question, before anything is spent; the
        # conversation has the pane, its title and its rule too.
        assert client.calls == [] and ledger.read(root)[0] == []
        assert talked.asking == NEXT_QUESTION
        await pilot.pause()
        rows = [row.split("│", 1)[-1].strip() for row in frame(app)[0].splitlines()]
        at = next(index for index, row in enumerate(rows) if row.startswith(drawn_as_choices([NEXT_QUESTION])[0]))
        labels = [row.split()[0] for row in rows[:at] if row and row.split()[0] in ("Does:", "Model:", "Sent:", "Cost:")]
        assert labels == ["Does:", "Model:", "Sent:", "Cost:"]
        assert not app.query_one("#next-scroll").display and not app.query_one("#title-next").display
        assert app.query_one("#talk-next").has_class("-whole")
        colours = frame(app)[1]
        asked: list[str] = []
        for answer in answers:
            await reached(app, pilot, lambda: app.session.waiting is not None and isinstance(app.focused, samt.watch.AnswerField))
            if talked.asking == NEXT_ANSWER:
                # Each instruction's text is whole on screen above its question.
                await pilot.pause()
                drawn = [row.split("│", 1)[-1].strip() for row in frame(app)[0].splitlines()]
                assert any(row.startswith(NEXT_ANSWER.strip()) for row in drawn)
                assert any(row.startswith("-- change only") for row in drawn), "\n".join(drawn)
                colours |= frame(app)[1]
            asked.append(talked.asking + answer)
            await answer_setup(app, pilot, [answer], end=False, screen="next")
        await settle(app, pilot, lambda: talked.code is not None and app.session.busy is None)
        assert talked.code == 0
        # The edit is a paragraph read with the pane's `waiting`: one Enter
        # answers it (the plan, item 3), and the
        # instruction's own question follows.
        assert asked[2] == f"> {EDITED}" and asked[3] == NEXT_ANSWER + "a"
        # Every line the command prints, question for question; the prompts
        # are the terminal's stdout, the rest its stderr.
        lines = list(talked.lines)
        for line in asked:
            lines = without_block(lines, drawn_as_choices([line]))
        assert _minute_free(lines) == _minute_free(typed.stderr.splitlines())
        assert conversation_lines(app, "#talk-next") == talked.shown()
        # The store: the edited text approved, the next step deleted -- as the command stores them.
        here = [each for _, each in instructions.read(root)[0]]
        there = [each for _, each in instructions.read(twin)[0]]
        assert [(each.state, each.where) for each in here] == [(each.state, each.where) for each in there] == [
            ("pending", "2.1"),
            ("deleted", "2.2"),
        ]
        assert here[0].text.startswith(EDITED) and CONTRADICTED_2_1 not in here[0].text
        # The checks it ran first are the Phases pane's, as after shift+c.
        assert app.session.runs == 1 and calls == []
        [entry], _ = history.read(root)
        assert app.session.report == entry.report
        assert " ".join(summary_line(entry.report).split()) in " ".join(" ".join(lines[-3:]).split())
        # The pane shows the store once the look that follows has read it.
        await reached(app, pilot, lambda: app.session.stored.kept != ())
        assert app.session.stored == samt.cli.next_store(root)
        shown_lines = pane_lines(app.session, "next")
        assert "approved, waiting for your coding agent's next stop" in shown_lines
        assert "deleted: 1 (not proposed again while its fact stands)" in shown_lines
        assert "samt can name 0 more instructions now" in shown_lines
        assert shown_lines[-1] == "samt can name 0 more instructions now"
        assert app.query_one("#next-scroll").display and app.query_one("#title-next").display
        assert app.query_one("#next-rows").display
        # Focus on the result's count lines, which --details would print
        # more under (step 16); opening the pane again goes to its own lines.
        assert isinstance(app.focused, samt.watch.Transcript) and app.session.talks["next"].count_lines()
        colours |= frame(app)[1]
        await pilot.press("P")
        await pilot.pause()
        assert app.session.screen == "report" and "CONTRADICTED" in app.screen_text()
        colours |= frame(app)[1]
    assert colours <= PALETTE, sorted(colours - PALETTE)
    assert [line.kind for line in ledger.read(root)[0]] == [line.kind for line in ledger.read(twin)[0]] == ["propose", "next", "next"]


@pytest.mark.anyio
async def test_escape_while_an_edit_is_typed_in_the_pane_is_nothing_typed_and_nothing_of_it_is_stored(
    tmp_path: Path, monkeypatch, agents_keyed
):
    from test_cli_next import CONTRADICTED_2_1, planted_like

    from samt import instructions
    from samt.cli import NEXT_ANSWER

    root = planted_like(tmp_path / "one")
    next_client(monkeypatch)
    app, _, _ = make_app(root, typed_timeout=5)
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await write_next_row(app, pilot)
        # y, e, half of a new text typed and never Enter, then Escape.
        await answer_setup(app, pilot, ["y", "e"], end=False, screen="next")
        await reached(app, pilot, lambda: app.session.waiting is not None and app.session.waiting.asking == "> ")
        await reached(app, pilot, lambda: isinstance(app.focused, samt.watch.AnswerField))
        talked = app.session.talks["next"]
        await pilot.press("h", "a", "l", "f")
        await pilot.press("escape")
        # The instruction is shown again, the model's text, and asked again.
        await reached(app, pilot, lambda: app.session.waiting is not None and app.session.waiting.asking == NEXT_ANSWER)
        assert talked.lines.count("[1 of 2]  a Done line the disk disproves, 2.1") == 2
        assert talked.lines[-1] == "----" and "your text" not in "\n".join(talked.lines)
        # Approved: the model's text, not what was half typed; Escape at the
        # second instruction stops, as Enter would.
        await answer_setup(app, pilot, ["a", None], screen="next")
        assert talked.code == 0
        assert samt.cli.NEXT_STOPPED in " ".join(" ".join(talked.lines).split())
    [kept] = [each for _, each in instructions.read(root)[0]]
    assert kept.state == "pending" and CONTRADICTED_2_1 in kept.text and "half" not in kept.text


@pytest.mark.anyio
@pytest.mark.parametrize("answer", ["", None, "n"])
async def test_enter_alone_escape_or_no_at_samt_next_s_question_spends_nothing(tmp_path: Path, monkeypatch, agents_keyed, answer):
    from test_cli_next import planted_like

    from samt import instructions, ledger
    from samt.cli import NEXT_NOT_RUN

    root = planted_like(tmp_path / "one")
    client = next_client(monkeypatch, answered=False)
    app, calls, _ = make_app(root, typed_timeout=5)
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await write_next_row(app, pilot)
        await answer_setup(app, pilot, [answer], screen="next")
        talked = app.session.talks["next"]
        assert talked.code == 0 and talked.lines[-1] == f"samt: {NEXT_NOT_RUN}"
        assert app.session.runs == 0 and app.session.report is None
        await reached(app, pilot, lambda: app.focused is app.query_one("#next-rows"))
        assert [item.todo.words for item in app.query_one("#next-rows").children] == [samt.views.NEXT_RUN_WORDS]
    assert client.calls == [] and calls == []
    assert ledger.read(root)[0] == [] and instructions.read(root)[0] == [] and history.read(root)[0] == []


@pytest.mark.anyio
async def test_a_paused_folder_s_samt_next_is_refused_in_the_pane_and_nothing_is_asked(tmp_path: Path, monkeypatch, agents_keyed):
    from test_cli_next import planted_like

    from samt.cli import NEXT_PAUSED

    root = planted_like(tmp_path / "one")
    client = next_client(monkeypatch, answered=False)
    app, _, _ = make_app(root, consent=Consent(mode="balanced", paused=True), typed_timeout=5)
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await write_next_row(app, pilot)
        await settle(app, pilot, lambda: "next" in app.session.talks and app.session.talks["next"].code is not None)
        talked = app.session.talks["next"]
        with samt.screen.doors(samt.watch.DOORS):
            assert talked.code == EXIT_NO_REPORT and list(talked.lines) == [f"samt: {samt.screen.said('paused')}"]
        assert talked.asking is None
    assert client.calls == []


@pytest.mark.anyio
async def test_enter_on_the_next_pane_while_anything_runs_starts_nothing(tmp_path: Path, monkeypatch, agents_keyed):
    from test_cli_next import planted_like

    next_client(monkeypatch, answered=False)
    app, _, _ = make_app(planted_like(tmp_path / "one"), typed_timeout=5)
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        app.session.busy = Tier.CHECK
        await write_next_row(app, pilot)
        await pilot.pause()
        assert "next" not in app.session.talks
        assert app.session.note == "busy (check); press enter again when it is done"
        app.session.busy = None


def test_the_next_run_is_samt_next_with_the_flags_the_window_was_started_with_and_never_template():
    assert samt.watch.next_run(False, None, print)[0] == "samt next"
    assert samt.watch.next_run(True, 30.0, print)[0] == "samt next --run-tests --timeout 30"
    assert "template=False" in inspect.getsource(samt.watch.next_run)


def test_the_next_pane_s_words_keep_to_the_screen_rules():
    from samt.screen import banned

    for words in (samt.watch.MENU_KEY, samt.chat.SCREEN_NOTES["next"]):
        assert not banned(words), words


# --- the investigator in Phases, the probe in Health (step 10 of the plan) ---
#
# The Report tab ends on two run rows: `shift+c`, and the investigator's,
# whose Enter runs `cli.check_body` with `--deep` as the tab's conversation --
# its screen, then `o: turn off` or `on`, then `Run it? [y/N]`, which the
# command line does not ask (question 11); `o` says the screen again the
# other way. Its report is the Phases pane's, its observations a section of
# their own under the outline. The Health tab ends on the probe's line, whose
# Enter runs `cli.doctor_body` online: the probe's four items and `Run it?
# [y/N]`, then the command's checks. Offline, with the replies
# `tests/test_cli_deep.py` and `tests/test_doctor.py` script.


async def investigate_row(app, pilot) -> None:
    """The Report tab opened, and Enter on its investigator row."""
    await pilot.press("P")
    await reached(app, pilot, lambda: app.focused is app.query_one("#lines"))
    rows = app.query_one("#report-rows", ListView)
    await reached(app, pilot, lambda: len(rows.children) == 2)
    rows.index = 1
    rows.focus()
    await pilot.press("enter")


async def probe_line(app, pilot) -> None:
    """Settings' Health tab opened, and Enter on its row."""
    await pilot.press("O")
    await reached(app, pilot, lambda: app.session.screen == "setup")
    app.query_one("#tabs-settings").focus()
    await pilot.press("right")
    await reached(app, pilot, lambda: app.session.screen == "health" and "health" in app.session.read)
    app.query_one("#health-rows").focus()
    await pilot.press("enter")


def _digit_free(lines) -> list[str]:
    """Two runs in two folders, seconds apart: every digit taken out of what
    names a moment or a history file."""
    return [re.sub("[0-9]", "0", line) for line in lines]


def test_a_check_drops_the_report_tab_s_last_conversation_unless_it_is_that_conversation_s(planted: Path):
    s = session()
    s.on_tab("report")
    assert s.on_talk("report", "samt check --deep") is Tier.COMMAND
    s.on_started(Tier.COMMAND)
    # The investigator's own run, handed over while its conversation holds the worker.
    s.on_check_done(judged(planted))
    assert "report" in s.talks
    s.on_talk_done(1)
    s.after(Tier.COMMAND)
    # A later check replaces the report that result section was about; any
    # other screen's conversation stays.
    s.talks["agents"] = Talked(command="samt agents")
    s.on_check_done(judged(planted))
    assert "report" not in s.talks and "agents" in s.talks


def test_the_investigator_s_and_the_probe_s_runs_are_the_commands_with_the_window_s_flags():
    assert samt.watch.investigate_run(False, None, print)[0] == "samt check --deep"
    assert samt.watch.investigate_run(True, 30.0, print)[0] == "samt check --deep --run-tests --timeout 30"
    started = inspect.getsource(samt.watch.investigate_run)
    assert "ask_first=True" in started and "observe=None" in started and "details=False" in started
    assert samt.watch.probe_run(((), None), print)[0] == "samt doctor"
    probed = inspect.getsource(samt.watch.probe_run)
    assert "offline=False" in probed and "ask_first=True" in probed and "env=env" in probed and "checked=checked" in probed


@pytest.mark.anyio
async def test_the_report_tab_ends_on_its_two_run_rows_and_down_from_the_outline_reaches_them(planted: Path):
    from samt.views import INVESTIGATOR_WORDS

    app, calls, _ = make_app(planted)
    async with app.run_test(size=(100, 36)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("P")
        await reached(app, pilot, lambda: app.focused is app.query_one("#lines"))
        rows = app.query_one("#report-rows", ListView)
        assert rows.has_class("-shown") and [item.todo.words for item in rows.children] == [
            "check (1 model call)",
            INVESTIGATOR_WORDS,
        ]
        drawn = frame(app)[0]
        assert "check (1 model call)" in drawn and "check with the investigator" in drawn
        assert not any(row.rstrip(" │").endswith(("shift+c", "enter")) for row in drawn.splitlines())
        # After the outline's last line, ↓ comes down to the rows, ↑ goes back.
        outline = app.query_one("#lines", Tree)
        outline.cursor_line = outline.last_line
        await pilot.press("down")
        assert app.focused is rows and rows.index == 0
        await pilot.press("down")
        assert rows.index == 1
        await pilot.press("up", "up")
        assert app.focused is outline
        # The chat is shown the rows too; Enter on the check's row checks,
        # as its line says, and starts no conversation.
        assert INVESTIGATOR_WORDS in app.screen_text()
        rows.index = 0
        rows.focus()
        await pilot.press("enter")
        await settle(app, pilot, lambda: app.session.runs == 1)
        assert "report" not in app.session.talks
        # Elsewhere in Phases, none of it.
        await pilot.press("D")
        await pilot.pause()
        assert not rows.has_class("-shown") and not app.query_one("#observations").has_class("-shown")
    assert calls == [planted]


@pytest.mark.anyio
@pytest.mark.parametrize("size", [(120, 40), (80, 24)])
async def test_the_investigator_from_its_row_is_the_command_s_screen_and_records_what_it_records(
    tmp_path: Path, monkeypatch, size
):
    from test_chat import ScriptedClient
    from test_cli import use_client
    from test_cli_deep import OBSERVING

    from samt import deep, ledger
    from samt.cli import ASK_FIRST, CHECK_TITLE, app as check_app
    from samt.trust import save as save_trust

    # The command at a terminal, in a twin folder, `--observe` where the window answers `o`.
    twin, _, _ = sample_project(tmp_path / "a")
    save_trust(twin, BALANCED)
    use_client(monkeypatch, ScriptedClient(*OBSERVING))
    typed = CliRunner().invoke(check_app, [str(twin), "--deep", "--observe", "--timeout", "5"])
    assert typed.exit_code == 1, typed.stderr

    root, _, _ = sample_project(tmp_path / "b")
    client = ScriptedClient(*OBSERVING)
    use_client(monkeypatch, client)
    app, calls, _ = make_app(root, typed_timeout=5)
    async with app.run_test(size=size) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await investigate_row(app, pilot)
        await reached(app, pilot, lambda: app.session.waiting is not None)
        talked = app.session.talks["report"]
        assert talked.command == "samt check --deep --timeout 5"
        # The screen, the window's one line, then the question: nothing spent yet.
        assert talked.asking == ASK_FIRST and client.calls == [] and ledger.read(root)[0] == []
        assert talked.lines[0] == CHECK_TITLE
        # A choice of three in the window (the plan, item 1).
        assert talked.choices == samt.cli.OBSERVE_ROWS[False] and talked.letters == ("y", "o", "n")
        off = deep.observing(samt.cli.destination(root), None).line
        assert off in " ".join(" ".join(talked.lines).split())
        await pilot.pause()
        rows = [row.split("│", 1)[-1].strip() for row in frame(app)[0].splitlines()]
        at = next(index for index, row in enumerate(rows) if row == "Run it?")
        labels = [row.split()[0] for row in rows[:at] if row and row.split()[0] in ("Does:", "Model:", "Sent:", "Cost:")]
        assert labels == ["Does:", "Model:", "Sent:", "Cost:"], "\n".join(rows)
        assert rows[at + 2] == "o  Turn the observations on first"
        # The conversation has the pane, the tab row too.
        assert not app.query_one("#tabs").display and not app.query_one("#body").display
        assert app.query_one("#talk-report").has_class("-whole")
        colours = frame(app)[1]
        # `o`: the screen again, observing now, its cost for that answer, and the question again.
        await answer_setup(app, pilot, ["o"], end=False, screen="report")
        await reached(app, pilot, lambda: app.session.waiting is not None and talked.choices == samt.cli.OBSERVE_ROWS[True])
        assert talked.lines.count(CHECK_TITLE) == 2 and client.calls == []
        assert deep.ON in " ".join(" ".join(talked.lines[talked.lines.index("▸ o  Turn the observations on first") :]).split())
        await answer_setup(app, pilot, ["y"], screen="report")
        assert talked.code == 1  # the planted lie: CONTRADICTED, as on the command line
        # Every line the command prints from its screen on, but the report and
        # the observations, which are the Phases pane's; the window's two lines added.
        last = len(talked.lines) - 1 - talked.lines[::-1].index(CHECK_TITLE)
        chose = ["Run it?", "▸ y  Yes, run it", "  o  Turn the observations off first", "  n  No"]
        lines = without_block(list(talked.lines[last:]), chose)
        stderr = typed.stderr.splitlines()
        assert _digit_free(lines) == _digit_free(stderr[: stderr.index(next(l for l in stderr if l.startswith("Observations (")))])
        # The report and the history entry are the command's; the Phases pane
        # shows them, and the header counts the investigation's two calls.
        assert app.session.runs == 1 and calls == []
        assert samt.watch.runs_line(app.session) == "1 check this session (2 model calls)"
        [entry], _ = history.read(root)
        [there], _ = history.read(twin)
        assert app.session.report == entry.report and entry.report == there.report
        assert [line.kind for line in ledger.read(root)[0]] == [line.kind for line in ledger.read(twin)[0]]
        # The observations: a section of their own under the outline, the command's lines.
        observed = samt.cli.observation_lines(app.session.run)
        assert observed and list(observed) == stderr[stderr.index(observed[0]) :]
        await reached(app, pilot, lambda: not app.query_one("#talk-report").has_class("-whole"))
        # The conversation steps aside for what it handed over: the report and
        # the observations are the tab's, as after shift+c; its lines are kept.
        assert talked.handed and not app.query_one("#talk-report").has_class("-shown")
        assert app.query_one("#tabs").display and app.query_one("#body").display
        assert app.query_one("#observations").has_class("-shown")
        assert observed[0] in shown_renderable(app, "#observations-text")
        # For the chat too: apart, under their own title, after the outline and before the rows.
        text = app.screen_text().splitlines()
        assert text[text.index(observed[0]) - 1] == ""
        assert text.index(observed[-1]) < text.index(samt.views.INVESTIGATOR_WORDS)
        assert ASK_FIRST.strip() not in app.screen_text()
        colours |= frame(app)[1]
        # ↓ from the outline's last line: the observations, then the rows; ↑ back.
        outline = app.query_one("#lines", Tree)
        outline.focus()
        outline.cursor_line = outline.last_line
        await pilot.press("down")
        assert app.focused is app.query_one("#observations")
        await pilot.press(*["down"] * 30)
        assert app.focused is app.query_one("#report-rows")
        # The rows, one up each -- three since step 16, the third opening what
        # --details would have printed of this run -- then the observations.
        await pilot.press(*["up"] * len(app.query_one("#report-rows").children))
        assert app.focused is app.query_one("#observations")
        await pilot.press(*["up"] * 30)
        assert app.focused is outline
    assert colours <= PALETTE, sorted(colours - PALETTE)


def shown_renderable(app, selector: str) -> str:
    """A Static holding a Rich renderable, rendered wide enough that no line wraps."""
    content = app.query_one(selector, Static).content
    console = Console(width=400, file=io.StringIO(), force_terminal=False, legacy_windows=False)
    with console.capture() as captured:
        console.print(content)
    return captured.get()


@pytest.mark.anyio
@pytest.mark.parametrize("answer", ["", None, "n"])
async def test_enter_alone_escape_or_no_at_the_investigator_s_question_spends_nothing(tmp_path: Path, monkeypatch, answer):
    from test_chat import ScriptedClient
    from test_cli import use_client

    from samt import ledger

    root, _, _ = sample_project(tmp_path / "one")
    client = ScriptedClient()
    use_client(monkeypatch, client)
    app, calls, _ = make_app(root, typed_timeout=5)
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await investigate_row(app, pilot)
        await answer_setup(app, pilot, [answer], screen="report")
        talked = app.session.talks["report"]
        assert talked.code == 0 and talked.lines[-1] == f"samt: {samt.cli.screen.said('not_run')}"
        assert app.session.runs == 0 and app.session.report is None
        # Nothing handed over: what it said stays beneath, as on every screen.
        assert not talked.handed and app.query_one("#talk-report").has_class("-shown")
    assert client.calls == [] and calls == []
    assert ledger.read(root)[0] == [] and history.read(root)[0] == []


@pytest.mark.anyio
async def test_a_goal_code_checks_end_to_end_asks_nothing_from_the_investigator_s_row(tmp_path: Path, monkeypatch):
    """`--deep` changes nothing where no criterion is open: no model, no
    question, the one line before the run -- and the row said so first."""
    from test_cli import _Untouchable, anchored_project, use_client

    from samt import ledger
    from samt.views import INVESTIGATOR_FREE_WORDS, NO_MODEL_CALL

    root = anchored_project(tmp_path / "anchored")
    use_client(monkeypatch, _Untouchable())
    app, _, _ = make_app(root, typed_timeout=5)
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1 and app.session.model_needed is False)
        assert samt.watch.run_rows(app.session)[1].words == INVESTIGATOR_FREE_WORDS.format(price=NO_MODEL_CALL)
        await investigate_row(app, pilot)
        await settle(app, pilot, lambda: "report" in app.session.talks and app.session.talks["report"].code is not None)
        talked = app.session.talks["report"]
        assert talked.asking is None and samt.cli.ASK_FIRST not in "\n".join(talked.lines)
        assert "no model call" in talked.lines[0] and app.session.runs == 1
    assert [line.kind for line in ledger.read(root)[0] if line.kind in ("propose", "investigate")] == []


@pytest.mark.anyio
async def test_the_health_tab_ends_on_the_probe_and_its_run_is_the_command_s_after_its_question(
    tmp_path: Path, monkeypatch
):
    from test_cli import use_client
    from test_doctor import probe_answer
    from test_proposer import FakeClient

    from samt import ledger
    from samt.cli import ASK_FIRST, DOCTOR_PROBE_TITLE, doctor_app

    monkeypatch.setenv(KEY_ENV, "sk-or-test-not-a-real-key")
    twin, _, _ = sample_project(tmp_path / "a")
    samt.trust.save(twin, BALANCED)
    use_client(monkeypatch, FakeClient(probe_answer()))
    typed = CliRunner().invoke(doctor_app, [str(twin)])
    assert typed.exit_code == 0, typed.stderr

    root, _, _ = sample_project(tmp_path / "b")
    client = FakeClient(probe_answer())
    use_client(monkeypatch, client)
    app, _, _ = make_app(root, typed_timeout=5)
    async with app.run_test(size=(100, 36)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await probe_line(app, pilot)
        assert [item.todo.words for item in app.query_one("#health-rows").children] == [samt.views.PROBE_WORDS]
        await reached(app, pilot, lambda: app.session.waiting is not None)
        talked = app.session.talks["health"]
        assert talked.command == "samt doctor" and talked.asking == ASK_FIRST
        assert talked.lines[0] == DOCTOR_PROBE_TITLE
        items = [line.split()[0] for line in talked.lines if line.strip().split(" ", 1)[0] in ("Does:", "Model:", "Sent:", "Cost:")]
        assert items == ["Does:", "Model:", "Sent:", "Cost:"]
        assert "a fixed message; nothing from this project" in " ".join(talked.lines)
        # Nothing sent before the answer.
        assert client.calls == [] and ledger.read(root)[0] == []
        assert app.query_one("#talk-settings").has_class("-whole") and not app.query_one("#settings-scroll").display
        await answer_setup(app, pilot, ["y"], screen="health")
        assert talked.code == 0
        # After the question, the command's lines: the calling line, then the checks.
        after = list(talked.lines[talked.lines.index("  n  No") + 1 :])  # after the choice, y taken
        assert _digit_free(after) == _digit_free(typed.output.splitlines())
        assert [line.kind for line in ledger.read(root)[0]] == [line.kind for line in ledger.read(twin)[0]] == ["probe"]
        assert len(client.calls) == 1
        # The tab shows this run's checks, the probe's among them, summary
        # first, in place of its offline read; the conversation steps aside.
        await reached(app, pilot, lambda: app.query_one("#settings-scroll").display)
        checks = after[1:]
        assert tab_lines(app.session, "health") == checks and app.query_one("#health-rows").display
        assert talked.handed and not app.query_one("#talk-settings").has_class("-shown")
        assert shown(app, "#settings").splitlines()[0] == checks[0]
        # Opened again, the tab reads its offline checks, as it does every time.
        await pilot.press("H")
        await probe_line_opened(app, pilot)
        await reached(app, pilot, lambda: tab_lines(app.session, "health") == list(samt.cli.health_lines(root)))
        assert len(client.calls) == 1


async def probe_line_opened(app, pilot) -> None:
    """Settings' Health tab opened again, from another pane."""
    await pilot.press("O")
    await reached(app, pilot, lambda: app.session.screen == "health")


@pytest.mark.anyio
@pytest.mark.parametrize("answer", ["", None, "n"])
async def test_enter_alone_escape_or_no_at_the_probe_s_question_spends_nothing(tmp_path: Path, monkeypatch, answer):
    from test_chat import ScriptedClient
    from test_cli import use_client

    from samt import ledger

    monkeypatch.setenv(KEY_ENV, "sk-or-test-not-a-real-key")
    root, _, _ = sample_project(tmp_path / "one")
    client = ScriptedClient()
    use_client(monkeypatch, client)
    app, _, _ = make_app(root, typed_timeout=5)
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await probe_line(app, pilot)
        await answer_setup(app, pilot, [answer], screen="health")
        talked = app.session.talks["health"]
        assert talked.code == 0 and talked.lines[-1] == f"samt: {samt.cli.screen.said('not_run')}"
        assert not talked.handed and app.query_one("#talk-settings").has_class("-shown")
        # The tab's lines are still its offline read.
        await reached(app, pilot, lambda: tab_lines(app.session, "health") == list(samt.cli.health_lines(root)))
    assert client.calls == [] and ledger.read(root)[0] == []


def test_the_probe_in_the_window_has_setup_s_four_items_under_its_own_title_and_question(planted: Path, monkeypatch):
    """One fixed probe, one set of four items: setup's question and the
    Health tab's differ in their title and their question alone."""
    from samt.cli import ASK_FIRST, DOCTOR_PROBE_TITLE, probe_question, selected
    from samt.setup import PROBE_QUESTION, PROBE_TITLE

    selection = selected(planted)
    setup_said = probe_question(planted, BALANCED, selection, "vendor/model")
    window_said = probe_question(planted, BALANCED, selection, "vendor/model", title=DOCTOR_PROBE_TITLE, question=ASK_FIRST)
    assert setup_said.startswith(PROBE_TITLE) and setup_said.endswith(PROBE_QUESTION)
    assert window_said.startswith(DOCTOR_PROBE_TITLE) and window_said.endswith(ASK_FIRST)
    assert setup_said.splitlines()[1:-1] == window_said.splitlines()[1:-1]


def test_the_words_of_step_10_keep_to_the_screen_rules():
    from samt.screen import banned

    for words in (
        samt.watch.MENU_KEY,
        samt.chat.SCREEN_NOTES["report"],
        samt.chat.SCREEN_NOTES["health"],
        samt.views.INVESTIGATOR_WORDS,
        samt.views.INVESTIGATOR_FREE_WORDS,
        samt.views.PROBE_WORDS,
        samt.cli.DOCTOR_PROBE_TITLE,
        *samt.cli.OBSERVE_FLIP.values(),
    ):
        assert not banned(words), words


# --- step 11: the Sealed tab, the chat withheld on it ----------------------------------
#
# The Phases pane's fifth tab: what a sealed test is, `samt seal --list`'s lines
# as a person at a terminal sees them, and rows that start `samt seal` -- show,
# run, remove, run every one, or a draft, which asks `Run it? [y/N]` after its
# screen and before its first call (question 11). Nothing on it is handed to a
# chat turn. The vault is under the redirected `trust.config_dir`, as in every
# test; the sealing session's model is the scripted client `tests/test_seal.py`
# uses.


def sealing_shop(root: Path, *, sealed: bool = True) -> Path:
    """`tests/test_seal.py`'s project: 1.1 a criterion a test can be sealed
    for -- sealed here unless `sealed` is false -- and 1.2 one that names no
    file yet."""
    from test_seal import GOAL, PRICING, STATE, plant

    write(root, "shop/__init__.py", "")
    write(root, "shop/pricing.py", PRICING)
    write(root, "FINAL_RESULT.md", GOAL)
    write(root, "PROJECT_STATE.md", STATE)
    if sealed:
        plant(root)
    return root


async def sealed_tab_opened(app, pilot) -> None:
    """The Phases pane opened on its Sealed tab, through the tab row, and its read back."""
    await pilot.press("P")
    await reached(app, pilot, lambda: app.session.pane == "phases")
    app.query_one("#tabs").focus()
    await pilot.press(*["right"] * (len(TAB_IDS) - TAB_IDS.index(app.session.tab) - 1))
    await reached(app, pilot, lambda: app.session.screen == "sealed" and app.session.sealed is not None)
    await reached(
        app, pilot, lambda: len(app.query_one("#sealed-rows", ListView).children) == len(samt.watch.sealed_todos(app.session))
    )


async def sealed_row(app, pilot, runs: str) -> None:
    """Enter on the Sealed tab's row that starts `runs`."""
    rows = app.query_one("#sealed-rows", ListView)
    rows.index = [item.todo.runs for item in rows.children].index(runs)
    rows.focus()
    await pilot.press("enter")


def test_the_sealed_tab_is_phases_fifth_and_its_rows_are_samt_seal_as_typed(tmp_path: Path):
    from samt.cli import TODO_WORDS, SealRow
    from samt.views import (
        SEAL_CANNOT_WORDS,
        SEAL_DRAFT_WORDS,
        SEAL_ORPHAN_REMOVE_WORDS,
        SEAL_ORPHAN_SHOW_WORDS,
        SEAL_REMOVE_WORDS,
        SEAL_RUN_ALL_WORDS,
        SEAL_RUN_WORDS,
        SEAL_SHOW_WORDS,
        sealed_rows,
    )

    assert TAB_IDS == ("report", "distance", "state", "contradictions", "sealed")
    assert samt.watch.screen_words("sealed") == "Phases, Sealed" and samt.watch.pane_of("sealed") == "phases"
    rows = sealed_rows(
        [
            SealRow("1.1", sealed=True),
            SealRow("1.2", why="it names no file"),
            SealRow("2.1"),
            SealRow("abcdef0123456789", sealed=True, orphan=True),
        ]
    )
    assert [(row.number, row.does, row.words, row.runs) for row in rows] == [
        ("1.1", "show it", SEAL_SHOW_WORDS, "seal 1.1 --show"),
        ("1.1", "run it", SEAL_RUN_WORDS, "seal 1.1 --run"),
        ("1.1", "remove it", SEAL_REMOVE_WORDS, "seal 1.1 --remove"),
        ("1.2", "", SEAL_CANNOT_WORDS.format(why="it names no file"), None),
        ("2.1", "start it", SEAL_DRAFT_WORDS, "seal 2.1"),
        ("-", "show it", SEAL_ORPHAN_SHOW_WORDS.format(id="abcdef0123456789"), "seal abcdef0123456789 --show"),
        ("-", "remove it", SEAL_ORPHAN_REMOVE_WORDS.format(id="abcdef0123456789"), "seal abcdef0123456789 --remove"),
        ("", "run them", SEAL_RUN_ALL_WORDS, "seal --run"),
    ]
    # Run every one only while one is sealed for the goal.
    assert [row.runs for row in sealed_rows([SealRow("1.1")])] == ["seal 1.1"]
    # The commands as typed in the project's folder; a timeout where a test runs.
    commands = {
        runs: samt.watch.seal_run(runs, 5)[0]
        for runs in ("seal 1.1", "seal 1.1 --show", "seal 1.1 --run", "seal 1.1 --remove", "seal --run")
    }
    assert commands == {
        "seal 1.1": "samt seal . 1.1 --timeout 5",
        "seal 1.1 --show": "samt seal . 1.1 --show",
        "seal 1.1 --run": "samt seal . 1.1 --run --timeout 5",
        "seal 1.1 --remove": "samt seal . 1.1 --remove",
        "seal --run": "samt seal . --run --timeout 5",
    }
    assert samt.watch.seal_run("seal 1.1", None)[0] == "samt seal . 1.1"
    # The read: the list as `samt seal --list` says it at a terminal, then
    # per criterion what can be done -- why not in `seal.target`'s words, a
    # TODO in the command's.
    root = sealing_shop(tmp_path / "shop")
    write(root, "FINAL_RESULT.md", (root / "FINAL_RESULT.md").read_text(encoding="utf-8") + "\n## Phase 2 -- Later\n- TODO\n")
    read = samt.cli.sealed_tab(root)
    with pytest.raises(samt.seal.SealError) as why:
        samt.seal.target(root, "`shop/cart.py` exists")
    assert read.rows == (SealRow("1.1", sealed=True), SealRow("1.2", why=str(why.value)), SealRow("2.1", why=TODO_WORDS))
    assert "      - Two items priced 5 and 7 come to 12." in read.lines
    assert not any("SealedPricing" in line or "assert" in line for line in read.lines)


def test_the_sealed_tab_s_list_is_samt_seal_list_s_at_a_terminal(tmp_path: Path, monkeypatch):
    from test_seal import CRITERION, plant

    from samt.cli import seal_app

    root = sealing_shop(tmp_path / "shop")
    plant(root, CRITERION + " exactly")  # an orphan: its criterion was rewritten
    monkeypatch.setattr(samt.setup, "interactive", lambda: True)
    typed = CliRunner().invoke(seal_app, [str(root), "--list"])
    assert typed.exit_code == 0
    assert list(samt.cli.sealed_tab(root).lines) == typed.stdout.splitlines()
    s = session(root=root)
    s.on_tab("sealed")
    assert samt.watch.sealed_lines(s) == [samt.views.SEALED_ABOUT, "", samt.watch.READING]
    assert samt.watch.sealed_todos(s) == []
    s.on_read("sealed", samt.cli.sealed_tab(root))
    assert samt.watch.sealed_lines(s) == [samt.views.SEALED_ABOUT, "", *typed.stdout.splitlines()]


def test_a_chat_turn_is_handed_nothing_of_the_sealed_tab():
    """The session's own rule, whatever the window renders: on the Sealed tab
    a turn's `ChatView.screen_text` is empty and its screen is named."""
    s = session()
    s.on_tab("sealed")
    view = s.chat_view(5, "class SealedPricing(unittest.TestCase):")
    assert view.screen == "sealed" and view.screen_text == ""
    s.on_tab("report")
    assert s.chat_view(5, "the outline").screen_text == "the outline"
    assert status(showing(session(), "sealed"), asking=True)[0].endswith(samt.watch.WITHHELD_WORDS)
    assert not status(showing(session(), "report"))[0].startswith(samt.watch.WITHHELD_WORDS)


@pytest.mark.anyio
async def test_with_the_sealed_tab_open_no_request_carries_what_it_shows(tmp_path: Path):
    """Plan step 11's test: with the tab open, a chat turn's `ChatView.screen_text`
    is empty, and the code the tab showed -- `--show`, a person's choice --
    appears in no request the recorded chat client received; nor do the
    sentences its list shows. On another tab the conversation is not there."""
    import json

    from test_chat import ScriptedClient, prose

    from samt.chat import ask as real_ask

    root = sealing_shop(tmp_path / "shop")
    client = ScriptedClient(prose("I cannot see that tab."), prose("Phase 1."))
    views: list = []

    def asking(question, history, view, *, progress=lambda n: None, **kwargs):
        views.append(view)
        return real_ask(question, history, view, client=client, model="vendor/model", progress=progress)

    app, _, _ = make_app(root, ask=asking)
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await sealed_tab_opened(app, pilot)
        await sealed_row(app, pilot, "seal 1.1 --show")
        await settle(app, pilot, lambda: "sealed" in app.session.talks and app.session.talks["sealed"].code == 0)
        talked = app.session.talks["sealed"]
        assert "    class SealedPricing(unittest.TestCase):" in talked.lines
        assert "class SealedPricing(unittest.TestCase):" in shown(app, "#talk-report .transcript")
        assert "Two items priced 5 and 7 come to 12." in shown(app, "#sealed-text")
        # The status row says so while the field has focus, and the window hands nothing.
        assert app.screen_text() == ""
        await pilot.press("slash")
        await pilot.pause()
        assert shown(app, "#status").endswith(samt.watch.WITHHELD_WORDS)
        app.query_one("#ask", Input).value = "what does this test check?"
        await pilot.press("enter")
        await settle(app, pilot, lambda: app.session.chat_calls == 1)
        # On the Report tab the question is about the report, and nothing of
        # the Sealed tab's conversation is on it.
        await pilot.press("escape")
        app.query_one("#tabs").focus()
        await pilot.press(*["left"] * 4)
        await reached(app, pilot, lambda: app.session.screen == "report")
        assert "SealedPricing" not in app.screen_text() and app.screen_text()
        assert app.query_one("#ask", Input).placeholder == ASK_PLACEHOLDER
        await pilot.press("slash")
        app.query_one("#ask", Input).value = "why?"
        await pilot.press("enter")
        await settle(app, pilot, lambda: app.session.chat_calls == 2)
    assert [view.screen for view in views] == ["sealed", "report"]
    assert views[0].screen_text == "" and views[1].screen_text
    sent = json.dumps(client.calls)
    for secret in ("SealedPricing", "assertAlmostEqual", "test_ten_percent_off", "Two items priced", "same order comes to 10.8"):
        assert secret not in sent, secret
    assert "Sealed tab" in json.dumps(client.calls[0]) and "withheld from you" in json.dumps(client.calls[0])


@pytest.mark.anyio
async def test_show_run_and_remove_from_the_sealed_tab_are_the_command_s_lines(tmp_path: Path, monkeypatch):
    from samt import ledger, vault
    from samt.cli import seal_app

    monkeypatch.setattr(samt.setup, "interactive", lambda: True)
    twin = sealing_shop(tmp_path / "a")
    shown_ = CliRunner().invoke(seal_app, [str(twin), "1.1", "--show"])
    ran = CliRunner().invoke(seal_app, [str(twin), "1.1", "--run", "--timeout", "30"])
    assert shown_.exit_code == 0 and ran.exit_code == 0, ran.stderr

    root = sealing_shop(tmp_path / "b")
    app, calls, _ = make_app(root, typed_timeout=30)
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await sealed_tab_opened(app, pilot)
        assert shown(app, "#hints").endswith("esc menu  ctrl+q quit")
        await sealed_row(app, pilot, "seal 1.1 --show")
        await settle(app, pilot, lambda: app.session.talks["sealed"].code is not None)
        talked = app.session.talks["sealed"]
        assert talked.command == "samt seal . 1.1 --show" and talked.code == 0
        assert list(talked.lines) == shown_.stdout.splitlines()
        await sealed_row(app, pilot, "seal 1.1 --run")
        await settle(app, pilot, lambda: app.session.talks["sealed"].code is not None)
        talked = app.session.talks["sealed"]
        assert talked.command == "samt seal . 1.1 --run --timeout 30" and talked.code == 0
        assert sorted(talked.lines) == sorted([*ran.stdout.splitlines(), *ran.stderr.splitlines()])
        assert [(line.kind, line.sealed is not None) for line in ledger.read(root)[0]] == [("command", True)]
        # Remove: the command's own typed yes; Enter alone keeps it.
        await sealed_row(app, pilot, "seal 1.1 --remove")
        await reached(app, pilot, lambda: app.session.waiting is not None)
        talked = app.session.talks["sealed"]
        assert talked.asking == "Remove the sealed test for 1.1? It cannot be brought back. [y/N] "
        await answer_setup(app, pilot, [""], screen="sealed")
        assert talked.lines[-1] == "samt: not removed" and len(vault.read(root)[0].tests) == 1
        await sealed_row(app, pilot, "seal 1.1 --remove")
        await answer_setup(app, pilot, ["y"], screen="sealed")
        talked = app.session.talks["sealed"]
        assert talked.lines[-1] == "samt: the sealed test for 1.1 is removed" and vault.read(root)[0].tests == ()
        # The tab reads the vault again: 1.1 now offers a draft, and run every one is gone.
        await reached(app, pilot, lambda: [row.runs for row in samt.watch.sealed_todos(app.session)] == ["seal 1.1", None])
        assert app.session.sealed.lines == (f"no sealed tests for {root.resolve()}",)
    assert calls == []


@pytest.mark.anyio
async def test_sealing_from_the_sealed_tab_asks_first_then_is_the_command_s_session(tmp_path: Path, monkeypatch):
    from test_chat import ScriptedClient
    from test_cli import use_client
    from test_seal import drafted

    from samt import ledger, seal, vault
    from samt.cli import ASK_FIRST, seal_app

    monkeypatch.setenv(KEY_ENV, "sk-or-test-not-a-real-key")
    monkeypatch.setattr(samt.setup, "interactive", lambda: True)
    twin = sealing_shop(tmp_path / "a", sealed=False)
    there = ScriptedClient(drafted())
    use_client(monkeypatch, there)
    monkeypatch.setitem(seal.run.__globals__, "complete", lambda body, client_=None: there.create(**body))
    # The twin in the window's words for the commands it has a door for (item 9).
    with samt.screen.doors(samt.watch.DOORS):
        typed = CliRunner().invoke(seal_app, [str(twin), "1.1", "--timeout", "30"], input="y\ny\n")
    assert typed.exit_code == 0, typed.stderr

    root = sealing_shop(tmp_path / "b", sealed=False)
    client = ScriptedClient(drafted())
    use_client(monkeypatch, client)
    monkeypatch.setitem(seal.run.__globals__, "complete", lambda body, client_=None: client.create(**body))
    app, _, _ = make_app(root, typed_timeout=30)
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await sealed_tab_opened(app, pilot)
        await sealed_row(app, pilot, "seal 1.1")
        await reached(app, pilot, lambda: app.session.waiting is not None)
        talked = app.session.talks["sealed"]
        # The command's screen, then the window's question: nothing sent yet.
        assert talked.command == "samt seal . 1.1 --timeout 30" and talked.asking == ASK_FIRST
        assert talked.lines[0] == "samt seal: drafts a sealed test for 1.1"
        assert client.calls == [] and ledger.read(root)[0] == []
        # The conversation has the pane, the tab row too.
        await pilot.pause()
        assert app.query_one("#talk-report").has_class("-whole") and not app.query_one("#sealed").display
        assert not app.query_one("#tabs").display
        asked: list[str] = []
        for answer in ("y", "y", "y"):
            await reached(app, pilot, lambda: app.session.waiting is not None and isinstance(app.focused, samt.watch.AnswerField))
            asked.append(talked.asking + answer)
            await answer_setup(app, pilot, [answer], end=False, screen="sealed")
        await settle(app, pilot, lambda: talked.code is not None and app.session.busy is None)
        assert talked.code == 0 and len(client.calls) == 1
        # What the command prints, both streams, the window's question aside.
        assert asked[0] == f"{ASK_FIRST}y"
        lines = list(talked.lines)
        for line in asked:
            lines = without_block(lines, drawn_as_choices([line]))
        prompts = [line[: -len("y")] for line in asked[1:]]
        out = typed.stdout
        for prompt in prompts:
            out = out.replace(prompt, prompt + "\n", 1)
        expected = [*typed.stderr.splitlines(), *(line for line in out.splitlines() if line not in prompts)]
        unmarked = lambda found: _digit_free(sorted(re.sub(r"samt-canary-[0-9a-f]+", "<canary>", line) for line in found))  # noqa: E731
        assert unmarked(lines) == unmarked(expected)
        # Sealed as the command seals, and the tab says so once read again.
        [here] = vault.read(root)[0].tests
        [twins] = vault.read(twin)[0].tests
        assert here.checks == twins.checks and here.criterion == twins.criterion
        kinds = [line.kind for line in ledger.read(root)[0]]
        assert kinds == [line.kind for line in ledger.read(twin)[0]] == ["seal", "command", "command"]
        await reached(app, pilot, lambda: "seal 1.1 --show" in [row.runs for row in samt.watch.sealed_todos(app.session)])
        assert not app.query_one("#talk-report").has_class("-whole") and app.query_one("#sealed").display


@pytest.mark.anyio
@pytest.mark.parametrize("answer", ["", None, "n"])
async def test_enter_alone_escape_or_no_before_a_seal_s_first_call_spends_nothing(tmp_path: Path, monkeypatch, answer):
    from test_chat import ScriptedClient
    from test_cli import use_client

    from samt import ledger, vault

    monkeypatch.setenv(KEY_ENV, "sk-or-test-not-a-real-key")
    root = sealing_shop(tmp_path / "shop", sealed=False)
    client = ScriptedClient()
    use_client(monkeypatch, client)
    app, _, _ = make_app(root, typed_timeout=5)
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await sealed_tab_opened(app, pilot)
        await sealed_row(app, pilot, "seal 1.1")
        await answer_setup(app, pilot, [answer], screen="sealed")
        talked = app.session.talks["sealed"]
        assert talked.code == 0 and talked.lines[-1] == f"samt: {samt.cli.screen.said('not_run')}"
        # Nothing handed over: what it said stays beneath the tab.
        await pilot.pause()
        assert app.query_one("#talk-report").has_class("-shown") and app.query_one("#sealed").display
    assert client.calls == [] and ledger.read(root)[0] == [] and vault.read(root)[0].tests == ()


def test_phases_five_tabs_drop_the_pane_s_name_before_they_drop_a_tab():
    """At 80 columns the five tabs fit without "Phases", which the sidebar
    shows beside them; narrower, the open tab alone and `←→ more`."""
    from samt.watch import pane_width

    wide = tab_row("sealed", pane_width(100)).plain
    assert wide.startswith("Phases   ") and wide.rstrip().endswith("▌Sealed")
    at_80 = tab_row("report", pane_width(80)).plain
    assert at_80.startswith("▌Report") and "Sealed" in at_80 and "shift+d" in at_80 and len(at_80) <= pane_width(80)
    assert tab_row("report", pane_width(50), narrow=True).plain == "Phases   ▌Report   ←→ more   tab: menu"
    # History's and Settings' rows keep their name at 80.
    assert tab_row("setup", pane_width(80), pane="settings").plain.startswith("Settings   ")


def test_the_words_of_step_11_keep_to_the_screen_rules():
    from samt.screen import banned

    for words in (
        samt.watch.MENU_KEY,
        samt.watch.WITHHELD_WORDS,
        samt.watch.ASK_PLACEHOLDER,
        samt.chat.SCREEN_NOTES["sealed"],
        samt.views.SEALED_ABOUT,
        samt.views.SEAL_SHOW_WORDS,
        samt.views.SEAL_RUN_WORDS,
        samt.views.SEAL_REMOVE_WORDS,
        samt.views.SEAL_DRAFT_WORDS,
        samt.views.SEAL_CANNOT_WORDS,
        samt.views.SEAL_ORPHAN_SHOW_WORDS,
        samt.views.SEAL_ORPHAN_REMOVE_WORDS,
        samt.views.SEAL_RUN_ALL_WORDS,
        samt.cli.TODO_WORDS,
    ):
        assert not banned(words), words


# --- the measure in Settings (step 12 of the plan) -----------------------
#
# The Measure tab ends on two rows: `samt measure` (the checks and the
# observations) and `samt measure --layer agents`. Each runs the command's body
# (`cli.measure_row`) as the tab's conversation: its four items and `Run it?
# [y/N]`, one line a sample project under `Running`, the project it is on said
# on the status line, and the result; then the tab reads its standing again.


def measuring(monkeypatch) -> None:
    """A key, the measured default, a terminal for the command line's twin,
    and a client that answers the provider's list and nothing else: a measure
    that is not confirmed calls no model."""
    from test_cli import use_client
    from test_measure import Listing

    from samt.proposer import MODEL_ENV

    monkeypatch.setenv(KEY_ENV, "sk-or-test-not-a-real-key")
    monkeypatch.delenv(MODEL_ENV, raising=False)
    monkeypatch.setattr(samt.setup, "interactive", lambda: True)
    use_client(monkeypatch, Listing())


async def measure_row(app, pilot, index: int) -> None:
    """Settings' Measure tab opened and read, and Enter on its row: 0 the
    checks and the observations, 1 the agents."""
    await pilot.press("O")
    await reached(app, pilot, lambda: "setup" in app.session.read)
    app.action_step_tab(2, "settings")
    await reached(app, pilot, lambda: app.session.screen == "measure" and "measure" in app.session.read)
    rows = app.query_one("#measure-rows", ListView)
    await reached(app, pilot, lambda: len(rows.children) == 2)
    rows.index = index
    rows.focus()
    await pilot.press("enter")


def test_the_measure_rows_are_samt_measure_as_typed_with_no_flag_or_with_layer_agents(monkeypatch):
    from samt.cli import measure_app

    assert samt.watch.COMMANDS["measure"][0] == "samt measure"
    assert samt.watch.COMMANDS["measure-agents"][0] == "samt measure --layer agents"
    assert [row.runs for row in samt.views.measure_rows()] == ["measure", "measure-agents"]
    # The row's body is handed what the typed command hands it, flag for flag.
    seen: list[tuple] = []
    monkeypatch.setattr(samt.cli, "measure_body", lambda root, layers, **kw: seen.append((root, layers, {**kw, "talk": None})))
    for flags, agents in (([], False), (["--layer", "agents"], True)):
        assert CliRunner().invoke(samt.cli.measure_app, [".", *flags]).exit_code == 0
        typed = seen.pop()
        samt.cli.measure_row(Path("."), agents=agents, talk=None)
        assert seen.pop() == typed
    # At a terminal the progress lines are the screen: nothing else is told.
    talk = samt.cli.at_terminal()
    assert talk.progress is None
    talk.went("the checks, run 1, complete (1 of 18)")
    assert samt.cli.progress_words("observe", "run2", 3, 18, "flaky_tests") == "the observations, run 2, flaky_tests (3 of 18)"


def test_the_words_of_step_12_keep_to_the_screen_rules_and_each_row_is_one_line_at_80_columns():
    from samt.screen import banned

    for words in (
        samt.views.MEASURE_WORDS,
        samt.views.MEASURE_AGENTS_WORDS,
        samt.watch.MENU_KEY,
        samt.chat.SCREEN_NOTES["measure"],
    ):
        assert not banned(words), words
    for row in samt.views.measure_rows():
        assert len(row.lines()) == 1 and len(row.lines()[0]) + 3 <= pane_width(80), row
    assert samt.watch.hints(showing(session(), "measure"), enter="enter start it") == "enter start it  esc menu  ctrl+q quit"


def test_while_samt_measure_runs_a_change_and_shift_c_wait_and_the_status_line_names_the_project():
    s = session()
    s.on_pane_tab("settings", "measure")
    assert s.on_talk("measure", "samt measure") is Tier.COMMAND
    s.on_started(Tier.COMMAND)
    assert status(s)[0].startswith("Measuring")
    s.on_went("the checks, run 1, complete (1 of 18)")
    assert status(s)[0].startswith("Measuring · the checks, run 1, complete (1 of 18)")
    # The window's checks wait: a save is counted, shift+c says what runs.
    assert s.on_change() is None and s.dirty
    assert s.on_check_requested() is None and "samt measure" in (s.note or "")
    # A question says it waits, in place of where the command is.
    s.on_asked("Run it? [y/N] ", False)
    assert status(s)[0] == "Waiting for your answer"
    s.on_answered("y")
    s.on_talk_done(0)
    assert s.after(Tier.COMMAND) is Tier.LOOK
    assert "samt measure" not in status(s)[0]


@pytest.mark.anyio
@pytest.mark.parametrize("agents", [False, True])
async def test_a_measure_row_shows_samt_measure_s_screen_and_question_word_for_word(tmp_path: Path, monkeypatch, agents):
    from samt import ledger, measure
    from samt.cli import MEASURE_QUESTION, measure_app

    measuring(monkeypatch)
    root, _, _ = sample_project(tmp_path / "shop")
    # The command at a terminal first, answered no: it writes nothing.
    flags = ["--layer", "agents"] if agents else []
    typed = CliRunner().invoke(measure_app, [str(root), *flags], input="n\n")
    assert typed.exit_code == 0, typed.stderr
    assert typed.stdout == MEASURE_QUESTION
    stderr = typed.stderr.splitlines()
    app, calls, _ = make_app(root, typed_timeout=5)
    async with app.run_test(size=(100, 36)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        before = ledger.read(root)[0]
        await measure_row(app, pilot, 1 if agents else 0)
        await reached(app, pilot, lambda: app.session.waiting is not None)
        talked = app.session.talks["measure"]
        assert talked.command == "samt measure" + (" --layer agents" if agents else "")
        assert list(talked.lines) == stderr[:-1] and talked.asking == MEASURE_QUESTION
        # The conversation has the pane while it runs: the standing and the rows step aside.
        await pilot.pause()
        assert app.query_one("#talk-settings").has_class("-whole")
        assert not app.query_one("#settings-scroll").display and not app.query_one("#measure-rows").display
        await answer_setup(app, pilot, ["n"], screen="measure")
        assert talked.code == 0
        assert list(talked.lines) == [*stderr[:-1], *drawn_as_choices([MEASURE_QUESTION + "n"]), stderr[-1]]
        assert stderr[-1] == f"samt: {samt.cli.MEASURE_NOT_RUN}"
        assert conversation_lines(app, "#talk-settings") == talked.shown()
        # The standing and the rows are back, the transcript beneath them.
        await reached(app, pilot, lambda: app.query_one("#measure-rows").display)
        assert app.query_one("#settings-scroll").display
        assert app.screen_text().splitlines()[-len(talked.shown()) :] == talked.shown()
        assert ledger.read(root)[0] == before and not measure.path().exists()
    assert calls == []


@pytest.mark.anyio
@pytest.mark.parametrize("answer", ["", None, "n"])
async def test_enter_alone_escape_or_no_at_the_measure_s_question_spends_nothing(tmp_path: Path, monkeypatch, answer):
    from samt import ledger, measure

    measuring(monkeypatch)
    root, _, _ = sample_project(tmp_path / "shop")
    app, calls, _ = make_app(root, typed_timeout=5)
    async with app.run_test(size=(100, 36)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        before = ledger.read(root)[0]
        await measure_row(app, pilot, 0)
        await answer_setup(app, pilot, [answer], screen="measure")
        talked = app.session.talks["measure"]
        assert talked.code == 0 and talked.lines[-1] == f"samt: {samt.cli.MEASURE_NOT_RUN}"
        assert "Running" not in talked.lines
        assert ledger.read(root)[0] == before and not measure.path().exists()
    assert calls == []


@pytest.mark.anyio
async def test_a_yes_measures_in_the_pane_names_each_project_on_the_status_line_and_reads_the_standing_again(
    tmp_path: Path, monkeypatch
):
    from golden.test_golden import completion_for
    from test_chat import ScriptedClient
    from test_cli import use_client
    from test_measure import scripted_runs

    from samt import ledger, measure
    from samt.cli import MEASURE_QUESTION, progress_line, progress_words
    from samt.proposer import MODEL_ENV

    monkeypatch.setenv(KEY_ENV, "sk-or-test-not-a-real-key")
    monkeypatch.setenv(MODEL_ENV, "openai/gpt-4.1")
    # One run of each layer, the recorded replies: the checks' on every open
    # sample project, then the observations' recorded run.
    monkeypatch.setattr(measure, "RUNS", 1)
    names = [name for name in measure.goldens() if name not in measure.EXCLUDED | {"detached", "hollow", "lost", "sealed"}]
    seen: list[str] = []

    class Watching(ScriptedClient):
        def create(self, **kwargs):
            seen.append(status(app.session)[0])  # the status line as each call is made
            return super().create(**kwargs)

    client = Watching(*(completion_for(name) for name in names), *scripted_runs("run1"))
    use_client(monkeypatch, client)
    root, _, _ = sample_project(tmp_path / "shop")
    app, calls, _ = make_app(root, typed_timeout=5)
    async with app.run_test(size=(100, 36)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await measure_row(app, pilot, 0)
        before = app.session.read["measure"]
        await answer_setup(app, pilot, ["y"], screen="measure", end=False)
        talked = app.session.talks["measure"]
        await reached(app, pilot, lambda: talked.code is not None, timeout=600)
        assert talked.code == 0, "\n".join(talked.lines)
        assert client.script == []  # every recorded reply was asked for: the run was complete
        # Each call was made with the status line naming its project.
        first = len(names)
        assert seen[0].startswith(f"Measuring · {progress_words('plain', 'run1', 1, first, names[0])}")
        assert seen[first - 1].startswith(f"Measuring · {progress_words('plain', 'run1', first, first, names[-1])}")
        assert seen[first].startswith(f"Measuring · {progress_words('observe', 'run1', 1, first, names[0])}")
        # The command's lines: the question answered, `Running` with one line a
        # project, then the result.
        lines = list(talked.lines)
        assert lines[lines.index("Running") - 3 : lines.index("Running")] == drawn_as_choices([MEASURE_QUESTION + "y"])
        assert lines[lines.index("Running") + 1] == progress_line("plain", "run1", 1, first, names[0], 0.0, reused=False)
        assert "Result" in lines and lines.index("Result") > lines.index("Running")
        assert f"recorded in {measure.path()}" in " ".join(" ".join(lines[lines.index("Result") :]).split())
        entry, note = measure.load(measure.openrouter("openai/gpt-4.1"))
        assert note is None and entry is not None and len(entry.plain) == len(entry.observe) == 1
        measured = sum(1 for each in ledger.read(root)[0] if each.kind == "measure")
        assert measured == entry.plain[0].calls + entry.observe[0].calls
        # Ended: the status line is the window's again, and the tab reads the
        # standing again, the run just made in it.
        await settle(app, pilot, lambda: app.session.read.get("measure") == samt.cli.measure_lines(root))
        assert app.session.read["measure"] != before
        assert "samt measure" not in status(app.session)[0]
        assert app.query_one("#measure-rows").display and app.query_one("#talk-settings").has_class("-shown")
    assert calls == []


# --- step 1 of the plan: the conversation and the keys ---


def pausing_body(gate: threading.Event, answers: list):
    """A body that asks, waits on `gate` as a model call would, and asks
    again; what it was answered goes into `answers`, end of input as None."""

    def body(root: Path, talk: samt.cli.Talk) -> None:
        talk.say("samt pausing: a title", file=sys.stderr)
        for question in ("first? ", "second? [y/N] "):
            try:
                answers.append(talk.ask(question))
            except EOFError:
                answers.append(None)
                return
            if question.startswith("first"):
                gate.wait(20)

    return body


def open_screen(app, screen: str) -> None:
    pane = samt.watch.pane_of(screen)
    if pane == screen:
        app.session.on_open(screen)
    else:
        app.session.on_pane_tab(pane, screen)
    app._opened_pane()


@pytest.mark.anyio
@pytest.mark.parametrize("screen", ["home", "agents", "next", "report", "setup", "hooks"])
async def test_a_running_conversation_holds_focus_on_its_lines_and_no_key_reaches_a_hidden_widget(planted: Path, screen: str):
    gate, answers = threading.Event(), []
    app, calls, _ = make_app(planted)
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        open_screen(app, screen)
        await pilot.pause()
        app._command("samt pausing", pausing_body(gate, answers))
        talk = app._conversation(screen)
        await reached(app, pilot, lambda: isinstance(app.focused, samt.watch.AnswerField) and app.session.waiting is not None)
        assert samt.watch._displayed(app.focused)
        await pilot.press("y", "enter")
        await reached(app, pilot, lambda: app.session.waiting is None and isinstance(app.focused, samt.watch.Transcript))
        await pilot.pause()
        assert app.focused.parent is talk and samt.watch._displayed(app.focused)
        await reached(app, pilot, lambda: shown(app, "#hints") == drawn_hints(app, working=True))
        await pilot.press("down", "up", "pagedown", "pageup", "enter", "x")
        await pilot.pause()
        assert isinstance(app.focused, samt.watch.Transcript) and samt.watch._displayed(app.focused)
        assert answers == ["y"] and app.session.talks[screen].code is None
        gate.set()
        await reached(app, pilot, lambda: isinstance(app.focused, samt.watch.AnswerField) and app.session.waiting is not None)
        await pilot.press("escape")
        await settle(app, pilot, lambda: app.session.talks[screen].code is not None and app.session.busy is None)
        assert answers == ["y", None]
        await pilot.pause()
        assert app.focused is not None and samt.watch._displayed(app.focused)
    assert calls == []


@pytest.mark.anyio
async def test_an_enter_in_a_question_s_first_moments_answers_nothing(planted: Path, monkeypatch):
    monkeypatch.setattr(samt.watch, "QUESTION_SETTLE", 0.3)
    gate, answers = threading.Event(), []
    gate.set()
    app, _, _ = make_app(planted)
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        app._command("samt pausing", pausing_body(gate, answers))
        await reached(app, pilot, lambda: isinstance(app.focused, samt.watch.AnswerField) and app.session.waiting is not None)
        field = app.focused
        from textual import events

        def enter_typed_at(moment: float) -> None:
            # An Enter stamped with when it was typed, which is what the field
            # judges -- not when a busy machine got round to handling it.
            typed = events.Key("enter", "\r")
            typed.time = moment
            typed.set_sender(app)
            app._driver.send_message(typed)

        await pilot.press("y")
        # Typed in the question's first moments: no answer.
        enter_typed_at(field.asked_at + 0.1)
        await pilot.pause()
        assert answers == [] and app.session.waiting is not None and field.value == "y"
        # Typed before the question was drawn and handled long after
        # (found 2026-11-05, a busy machine): still no answer.
        await pilot.pause(0.35)
        enter_typed_at(field.asked_at - 0.05)
        await pilot.pause()
        assert answers == [] and app.session.waiting is not None and field.value == "y"
        # Typed after the settle: the answer.
        await pilot.press("enter")
        await reached(app, pilot, lambda: answers == ["y"])
        await pilot.pause(0.35)
        await pilot.press("escape")
        await settle(app, pilot, lambda: app.session.busy is None)


@pytest.mark.anyio
async def test_ctrl_q_quits_from_inside_an_answer_field_asked_first_and_ctrl_q_again_is_yes(planted: Path):
    gate, answers = threading.Event(), []
    app, _, _ = make_app(planted)
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        app._command("samt pausing", pausing_body(gate, answers))
        await reached(app, pilot, lambda: isinstance(app.focused, samt.watch.AnswerField) and app.session.waiting is not None)
        await reached(app, pilot, lambda: shown(app, "#hints") == drawn_hints(app, answering=True))
        await pilot.press("Q")
        assert app.focused.value == "Q" and app.is_running
        await pilot.press("ctrl+q")
        await reached(app, pilot, lambda: isinstance(app.focused, samt.watch.QuitField))
        await reached(app, pilot, lambda: shown(app, "#hints") == drawn_hints(app, quitting=True))
        await pilot.press("ctrl+q")
        await pilot.pause()
    assert app.return_code == 0


@pytest.mark.anyio
async def test_a_pasted_paragraph_from_the_log_arrives_once_with_one_enter(planted: Path):
    """Item 5: the paste logger on 2026-11-04 showed one `Paste` event, then one
    Enter key. The answer is the paragraph, its line break kept, once."""
    from textual import events

    gate, answers = threading.Event(), []
    gate.set()
    app, _, _ = make_app(planted)
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        app._command("samt pausing", pausing_body(gate, answers))
        await reached(app, pilot, lambda: isinstance(app.focused, samt.watch.AnswerField) and app.session.waiting is not None)
        app.post_message(events.Paste("A CLI to manage a small shop's stock.\nWorks offline."))
        await pilot.pause()
        await pilot.press("enter")
        await reached(app, pilot, lambda: len(answers) == 1)
        await pilot.press("escape")
        await settle(app, pilot, lambda: app.session.busy is None)
    assert answers == ["A CLI to manage a small shop's stock.\nWorks offline.", None]


def test_the_copy_block_is_the_latest_whole_one():
    talked = Talked(command="samt next")
    assert samt.watch.copy_block(talked) is None
    begin, end = samt.cli.NEXT_COPY_BEGIN, samt.cli.NEXT_COPY_END
    talked.said(f"{begin}\nold\n{end}\nmore\n{begin}\nnew one\nnew two\n{end}\n")
    assert samt.watch.copy_block(talked) == "new one\nnew two"
    assert samt.watch.copied_words("abc") == "copied 3 characters"


@pytest.mark.anyio
async def test_the_draft_approved_with_y_enter_enter_still_asks_the_note_s_question(tmp_path: Path, monkeypatch, first_minute):
    """Item 1: the second Enter of `y` Enter Enter at the draft's review was
    taken by the note's question as an empty answer. Typed in one go, with
    the settle as shipped, it answers nothing: the note's question waits."""
    from samt import notes

    monkeypatch.setattr(samt.watch, "QUESTION_SETTLE", 0.3)
    root = scaffold_folder(tmp_path / "notes")
    app, _, _ = make_app(root)
    async with app.run_test(size=(100, 36)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await start_on_home(app, pilot, "draft")
        # The conversation starts on the worker: under load, after the Enter.
        await reached(app, pilot, lambda: "home" in app.session.talks)
        talked = app.session.talks["home"]
        # The offer and the description, each after the settle; then the review.
        for answer in ("y", "a todo app", None):
            await reached(app, pilot, lambda: app.session.waiting is not None and isinstance(app.focused, samt.watch.AnswerField))
            await pilot.pause(0.35)
            if answer is None:
                break
            count = len(talked.lines)
            app.focused.value = answer
            await pilot.press("enter")
            await reached(app, pilot, lambda: len(talked.lines) > count)
        assert app.session.waiting.asking != notes.CHOOSE
        # `y` Enter Enter typed together, as a person types them. Not through
        # `pilot.press`, which waits up to a second for the window to go idle
        # after each key: in the WSL run of 2026-11-05, beside a second copy
        # of the suite, its second Enter was typed after the note's question
        # had been on screen for longer than the settle, and was an answer.
        from textual import events

        for key, character in (("y", "y"), ("enter", "\r"), ("enter", "\r")):
            typed = events.Key(key, character)
            typed.set_sender(app)
            app._driver.send_message(typed)
        await reached(app, pilot, lambda: app.session.waiting is not None and app.session.waiting.asking == notes.CHOOSE)
        await pilot.pause(0.35)
        assert app.session.waiting is not None and app.session.waiting.asking == notes.CHOOSE
        assert not any(line in talked.lines for line in notes.ENTER_AGAIN)
        app.focused.value = "none"
        await pilot.press("enter")
        await settle(app, pilot, lambda: talked.code == 0 and app.session.busy is None)
    assert (root / "FINAL_RESULT.md").is_file()


@pytest.mark.anyio
@pytest.mark.parametrize("pane", ["phases", "history", "settings"])
async def test_left_on_a_tab_row_moves_between_its_tabs_and_from_the_first_returns_to_the_sidebar(planted: Path, pane: str):
    app, calls, _ = make_app(planted)
    async with app.run_test(size=(120, 40)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        app.session.on_open(pane)
        app._opened_pane()
        # The tab's read moves focus into what it shows once it is back.
        await settle(app, pilot, lambda: samt.watch.READING not in app.screen_text())
        await pilot.pause()
        tabs = app.query_one("#tabs" if pane == "phases" else f"#tabs-{pane}", samt.watch.TabRow)
        first, second = samt.watch.tab_ids(pane)[:2]
        tabs.focus()
        await pilot.press("right")
        await pilot.pause()
        assert app.session.tab_of(pane) == second and tabs.has_focus
        await pilot.press("left")
        await pilot.pause()
        assert app.session.tab_of(pane) == first and tabs.has_focus
        await pilot.press("left")
        await pilot.pause()
        assert app.query_one("#sidebar", ListView).has_focus
        assert app.session.pane == pane and app.session.tab_of(pane) == first
    assert calls == []


@pytest.mark.anyio
async def test_ctrl_c_copies_each_of_its_four_kinds_and_never_offers_to_quit(planted: Path, monkeypatch):
    """Item 4: the mouse selection, the field's selection, the instruction to
    copy by hand, the highlighted line -- else the status line says nothing
    was selected. Textual's own `ctrl+c` toasted "Do you want to quit?"."""
    from textual.widgets.input import Selection

    app, calls, _ = make_app(planted)
    copied: list[str] = []
    notified: list[str] = []
    monkeypatch.setattr(app, "copy_to_clipboard", copied.append)
    monkeypatch.setattr(app, "notify", lambda message, *args, **kwargs: notified.append(str(message)))
    begin, end = samt.cli.NEXT_COPY_BEGIN, samt.cli.NEXT_COPY_END

    def shows_an_instruction(root: Path, talk: samt.cli.Talk) -> None:
        talk.say(f"{begin}\nFix the login.\nThen run the tests.\n{end}")

    async with app.run_test(size=(120, 40)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        # Nothing to copy: the sidebar has focus and nothing is selected.
        assert app.query_one("#sidebar", ListView).has_focus
        await pilot.press("ctrl+c")
        await pilot.pause()
        assert copied == [] and app.session.said == samt.watch.NOTHING_TO_COPY
        # The highlighted line: a row of Home.
        await pilot.press("enter")
        await pilot.pause()
        rows = app.query_one("#todo", ListView)
        assert rows.has_focus and rows.highlighted_child is not None
        await pilot.press("ctrl+c")
        await pilot.pause()
        assert copied and copied[-1].startswith(rows.highlighted_child.todo.words)
        assert app.session.said == samt.watch.copied_words(copied[-1])
        # The field's selection.
        await pilot.press("slash")
        await pilot.pause()
        field = app.query_one("#ask", Input)
        assert field.has_focus
        field.value = "where are we"
        field.selection = Selection(0, 5)
        await pilot.press("ctrl+c")
        await pilot.pause()
        assert copied[-1] == "where" and field.value == "where are we"
        # The mouse selection comes first.
        monkeypatch.setattr(app.screen, "get_selected_text", lambda: "dragged over")
        await pilot.press("ctrl+c")
        await pilot.pause()
        assert copied[-1] == "dragged over"
        monkeypatch.setattr(app.screen, "get_selected_text", lambda: None)
        await pilot.press("escape")
        # The instruction to copy by hand, on the Next pane, without its markers.
        open_screen(app, "next")
        await pilot.pause()
        app._command("samt next", shows_an_instruction)
        await settle(app, pilot, lambda: app.session.talks["next"].code is not None and app.session.busy is None)
        await pilot.pause()
        assert samt.watch.COPY_HINT in shown(app, "#hints")
        await pilot.press("ctrl+c")
        await pilot.pause()
        assert copied[-1] == "Fix the login.\nThen run the tests."
        assert app.is_running
    assert not any("quit" in message.lower() for message in notified)
    assert calls == []


@pytest.mark.anyio
async def test_a_key_from_an_arabic_layout_opens_nothing_and_the_ctrl_keys_carry_the_window(planted: Path):
    """The user's point 4 (2026-11-04): on an Arabic layout `shift+q` arrived
    as `arabic_fatha` and `ctrl+q` as `ctrl+q`. A letter from such a layout
    opens no pane and quits nothing; in a field it types, as a pane letter
    does there; `ctrl+l` looks again and `ctrl+q` quits, on any layout."""
    from textual import events

    fatha = "َ"

    async def arabic(pilot) -> None:
        # As the paste log recorded it: the key's name and its character.
        app.post_message(events.Key("arabic_fatha", fatha))
        await pilot.pause()

    app, calls, _ = make_app(planted)
    async with app.run_test(size=(120, 40)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        assert app.session.pane == "home"
        await arabic(pilot)
        assert app.session.pane == "home" and app.is_running and not app.session.quitting
        await pilot.press("slash")
        await pilot.pause()
        field = app.query_one("#ask", Input)
        assert field.has_focus
        await arabic(pilot)
        await pilot.press("h")
        await pilot.pause()
        assert field.value == fatha + "h" and app.session.pane == "home" and app.is_running
        await pilot.press("ctrl+l")
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 2)
        assert field.value == fatha + "h"
        await pilot.press("ctrl+q")
        await pilot.pause()
    assert app.return_code == 0
    assert calls == []


@pytest.mark.anyio
async def test_a_y_typed_on_an_arabic_layout_in_the_window_answers_nothing_and_is_said(planted: Path):
    """Item 21 (decided 2026-11-05), as a choice since 2026-11-12
    (the plan, item 1): a `[y/N]` answered in another
    script is no answer -- said, the question still waiting -- never a yes;
    Enter alone is still no. The quit question keeps waiting the same way."""
    import asyncio

    from textual import events

    ghain = "غ"  # `y` on an Arabic layout
    gate, answers = threading.Event(), []
    gate.set()
    app, calls, _ = make_app(planted)
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        app._command("samt pausing", pausing_body(gate, answers))
        await reached(app, pilot, lambda: isinstance(app.focused, samt.watch.AnswerField) and app.session.waiting is not None)
        app.focused.value = "y"
        await pilot.press("enter")
        await reached(app, pilot, lambda: answers == ["y"] and app.session.waiting is not None)
        assert app.session.waiting.asking == "second? [y/N] " and app.session.waiting.letters == ("y", "n")
        await asyncio.sleep(samt.watch.QUESTION_SETTLE + 0.05)
        app.post_message(events.Key("arabic_ghain", ghain))
        await pilot.pause()
        assert answers == ["y"] and app.session.waiting is not None and app.focused.value == ""
        assert app.session.said == samt.watch.CHOICE_LAYOUT
        assert shown(app, "#hints").startswith(samt.watch.CHOICE_LAYOUT)
        # The quit question: an Arabic letter is said and the question stays;
        # Enter on its mark keeps the window.
        await pilot.press("ctrl+q")
        await reached(app, pilot, lambda: isinstance(app.focused, samt.watch.QuitField))
        app.post_message(events.Key("arabic_ghain", ghain))
        await pilot.pause()
        assert app.is_running and app.session.quitting and isinstance(app.focused, samt.watch.QuitField)
        assert app.session.said == samt.watch.CHOICE_LAYOUT
        await pilot.press("enter")
        await reached(app, pilot, lambda: not app.session.quitting and isinstance(app.focused, samt.watch.AnswerField))
        # Enter alone takes the row marked: no.
        await pilot.press("enter")
        await settle(app, pilot, lambda: app.session.busy is None)
    assert answers == ["y", "n"]
    assert calls == []


# --- step 2 of the plan: the panes' rows and the conversation's room ---


@pytest.mark.anyio
@pytest.mark.parametrize("screen", ["home", "agents", "next", "report", "hooks"])
async def test_the_ask_row_stays_aside_for_the_whole_conversation_and_its_status_moves_to_the_question_row(
    planted: Path, screen: str
):
    """Item 6: from the conversation's first line to its end the ask row is
    off, not only while a question waits, and the pane keeps its rows; while
    no question waits, the question's row says what the command does."""
    gate, answers = threading.Event(), []
    app, calls, _ = make_app(planted)
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        open_screen(app, screen)
        await pilot.pause()
        assert not app.query_one("#askrow").has_class("-off")
        app._command("samt pausing", pausing_body(gate, answers))
        talk = app._conversation(screen)
        await reached(app, pilot, lambda: app.session.waiting is not None)
        await pilot.pause()
        assert app.session.asked_here and app.query_one("#askrow").has_class("-off")
        # The pane keeps its rows: the ask row never comes back between, and
        # the hints are one row, whatever they say (item 15).
        room = talk.parent.size.height
        await pilot.press("y", "enter")
        await reached(app, pilot, lambda: answers == ["y"] and app.session.waiting is None)
        app._went("model call 2")
        await pilot.pause()
        await pilot.pause()
        # Between the two questions: still aside, the chat too, and the
        # question's row says what the command does, with no field.
        assert app.session.asked_here and app.query_one("#askrow").has_class("-off")
        assert not app.query_one("#askrow").display and not app.query_one("#chat").display
        assert talk.query_one(".question").display
        # The clock joins the words once a second has passed (`clocked`): on a
        # loaded machine (the runner-parity test's two suites, WSL, 2026-11-15)
        # these lines take that long.
        assert re.fullmatch(r"samt pausing · model call 2( · \d+:\d\d)?", shown(app, f"#{talk.id} .prompt"))
        assert not talk.query_one(".answer").display and not talk.query_one(".hidden").display
        assert talk.parent.size.height == room
        gate.set()
        await reached(app, pilot, lambda: app.session.waiting is not None)
        await pilot.pause()
        assert app.query_one("#askrow").has_class("-off")
        assert talk.query_one(".answer").display and shown(app, f"#{talk.id} .prompt") == "▸ n  No"  # a choice: its last row on the field's row
        await pilot.press("escape")
        await settle(app, pilot, lambda: app.session.talks[screen].code is not None and app.session.busy is None)
        await pilot.pause()
        # Ended: the ask row is back, and the question's row is gone.
        assert not app.session.asked_here and not app.query_one("#askrow").has_class("-off")
        assert app.query_one("#askrow").display and not talk.query_one(".question").display
    assert answers == ["y", None]
    assert calls == []



@pytest.mark.anyio
async def test_the_last_line_said_is_right_above_each_question_at_80_by_24(planted: Path):
    """Found building item 6: with the ask row aside for the whole
    conversation nothing recounted the transcript's rows when a question
    came, and the answer field's hints take a row more than the working
    ones at 80 columns -- the line said last was cut off under the question.
    The hints changing now recounts them (`_draw_hints`)."""
    gate, answers = threading.Event(), []

    def body(root: Path, talk: samt.cli.Talk) -> None:
        talk.say("samt long: a title", file=sys.stderr)
        for round_, question in enumerate(("first? [y/N] ", "second? [y/N] ")):
            for number in range(1, 41):
                talk.say(f"line {round_ * 40 + number}", file=sys.stderr)
            try:
                answers.append(talk.ask(question))
            except EOFError:
                answers.append(None)
                return
            gate.wait(20)

    app, calls, _ = make_app(planted)
    async with app.run_test(size=(80, 24)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        open_screen(app, "agents")
        await pilot.pause()
        app._command("samt long", body)
        for last, question in (("line 40", "first?"), ("line 80", "second?")):
            await reached(app, pilot, lambda: app.session.waiting is not None and isinstance(app.focused, samt.watch.AnswerField))
            await reached(app, pilot, lambda: shown(app, "#hints") == drawn_hints(app, answering=True))
            await pilot.pause()
            await pilot.pause()
            rows = [row.split("│", 1)[-1].strip() for row in frame(app)[0].splitlines()]
            at = next(index for index, row in enumerate(rows) if row.startswith(question))
            assert rows[at - 1].split()[:2] == last.split(), "\n".join(rows)  # a scrollbar may share the row
            gate.set()
            await pilot.pause(0.35)
            # `y` alone answers a choice (the plan, item 1).
            # An Enter pressed after it was a key for the next question: once
            # pilot's wait for idle after the `y` outlasted `QUESTION_SETTLE`
            # (WSL, 2026-11-12), it answered the second question `n` before
            # the loop reached it.
            await pilot.press("y")
        await settle(app, pilot, lambda: app.session.busy is None)
    assert answers == ["y", "y"] and calls == []

async def health_tab(app, pilot) -> None:
    """Settings' Health tab opened, read."""
    await pilot.press("O")
    await reached(app, pilot, lambda: app.session.screen == "setup")
    app.query_one("#tabs-settings").focus()
    await pilot.press("right")
    await reached(app, pilot, lambda: app.session.screen == "health" and "health" in app.session.read)
    app._focus_screen()


@pytest.mark.anyio
@pytest.mark.parametrize(
    "pane, rows, above, words",
    [
        ("agents", "#agents-rows", "#agents-scroll", samt.views.AGENTS_RUN_WORDS),
        ("next", "#next-rows", "#next-scroll", samt.views.NEXT_RUN_WORDS),
        ("health", "#health-rows", "#settings-scroll", samt.views.PROBE_WORDS),
    ],
)
async def test_the_agents_next_and_health_rows_are_a_list_with_the_highlight_focused_when_the_pane_opens(
    planted: Path, pane: str, rows: str, above: str, words: str
):
    """Item 7: the line Enter starts is a row of a list of its own under the
    text, with the highlight bar, focused when the pane opens; ↑ on it goes
    up into the text, ↓ at the text's end comes back down. What Enter does
    is said under the highlighted row, nothing on its right
    (the plan, item 3)."""
    app, calls, _ = make_app(planted, typed_timeout=5)
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        if pane == "health":
            await health_tab(app, pilot)
        else:
            await pilot.press(pane[0])
        await reached(app, pilot, lambda: app.focused is app.query_one(rows))
        listed = app.query_one(rows, ListView)
        [item] = list(listed.children)
        assert item.todo.words == words and item.todo.press().startswith("Press Enter to ") and item.has_class("-highlight")
        # The text above holds no line Enter starts.
        assert words not in shown(app, {"agents": "#agents", "next": "#next", "health": "#settings"}[pane])
        assert shown(app, "#hints").startswith(f"enter {item.todo.does}")
        drawn = frame(app)[0].splitlines()
        assert any(item.todo.press() in row for row in drawn)
        assert not any(row.rstrip(" │").endswith("enter") for row in drawn)
        await pilot.press("up")
        await reached(app, pilot, lambda: app.focused is app.query_one(above))
        app.query_one(above).scroll_end(animate=False)
        await pilot.pause()
        await pilot.press("down")
        await reached(app, pilot, lambda: app.focused is app.query_one(rows))
        assert app.session.busy is None and app.session.talks == {}
    assert calls == []


def test_what_enter_does_is_a_bright_line_under_the_highlighted_row_and_nothing_on_its_right():
    """the plan, item 3: the key on the far right was not
    seen at 80 columns. Under the highlighted row alone, one line in the
    bright tone says what Enter does there; the row has one column of words."""
    from samt.watch import BRIGHT, TodoItem

    item = TodoItem(samt.views.Todo(number="", words="run the agents", does="run them", runs="x"), 0, 0, opinion=False)

    def cell(bright: bool):
        table = item._drawn(bright).renderable
        assert len(table.columns) == 1
        return table.columns[0]._cells[0]

    assert cell(False).plain == "run the agents"
    assert cell(True).plain == "run the agents\nPress Enter to run them."
    assert any(span.style == BRIGHT for span in cell(True).spans)
    check = TodoItem(samt.views.Todo(number="", words="check", does="check", runs=samt.views.CHECK_RUNS), 0, 0, opinion=False)
    assert check._drawn(True).renderable.columns[0]._cells[0].plain == "check\nPress shift+c or Enter to check."


@pytest.mark.anyio
@pytest.mark.parametrize("size", [(80, 24), (120, 40)])
async def test_the_agents_pane_after_a_run_here_is_the_run_with_its_row_beneath_and_no_stored_section(
    tmp_path: Path, monkeypatch, agents_keyed, size
):
    """Item 8: once the run ended and the newest stored result is its own,
    the stored section is not drawn above the transcript (it is the run's
    result, printed already), the transcript keeps the pane, and the row is
    right beneath it -- no gap. A second run answered no stored nothing:
    the stored result is the first's, and both are shown."""
    root, _, _ = sample_project(tmp_path / "b")
    agents_client(monkeypatch)
    app, calls, _ = make_app(root, typed_timeout=5)
    async with app.run_test(size=size) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await run_agents_row(app, pilot)
        await answer_setup(app, pilot, ["y"], screen="agents")
        talked = app.session.talks["agents"]
        assert talked.code == 0 and talked.stored_at is not None
        await reached(app, pilot, lambda: samt.watch.ran_shown(app.session))
        await pilot.pause()
        await pilot.pause()
        assert app.session.agents.at == talked.stored_at
        assert app.query_one("#pane-agents").has_class("-ran")
        assert not app.query_one("#agents-scroll").display and not app.query_one("#title-agents").display
        assert app.query_one("#talk-agents").has_class("-whole") and app.query_one("#agents-rows").display
        rows = [row.split("│", 1)[-1].rstrip() for row in frame(app)[0].splitlines()]
        header = app.session.findings[0]
        assert not any(header[:24] in row for row in rows), "\n".join(rows)
        [at] = [index for index, row in enumerate(rows) if samt.views.AGENTS_AGAIN_WORDS in row]
        # Right beneath the transcript's last line drawn: no empty row between.
        assert rows[at - 1].strip(), "\n".join(rows)
        last = conversation_lines(app, "#talk-agents")[-1].strip()
        assert last and last[:20] in rows[at - 1] + rows[at - 2], "\n".join(rows)
        # Again, answered no: nothing stored, so the stored result is the
        # first run's, shown above this run's lines, and its details say
        # they were not kept (the first run's conversation was replaced).
        await run_agents_row(app, pilot)
        await answer_setup(app, pilot, ["n"], screen="agents")
        await settle(app, pilot, lambda: app.session.busy is None)
        assert app.session.talks["agents"].stored_at is None and not samt.watch.ran_shown(app.session)
        await pilot.pause()
        assert app.query_one("#pane-agents").has_class("-both")
        assert app.query_one("#agents-scroll").display and app.query_one("#agents-rows").display
        assert pane_lines(app.session, "agents")[-1] == samt.views.DETAILS_NOT_KEPT
        rows = [row.split("│", 1)[-1].rstrip() for row in frame(app)[0].splitlines()]
        assert any(samt.views.AGENTS_AGAIN_WORDS in row for row in rows), "\n".join(rows)
    assert calls == []


# --- step 3 of the plan: the words ---


@pytest.mark.anyio
async def test_the_check_s_notes_have_a_block_on_the_report_tab_and_the_status_line_names_it(planted: Path):
    """Item 12: the status line said `1 proposer warning`, by the module
    that raised it, and no pane showed the warnings. It names how many and
    where they are; the Report tab has them in a block of their own, under
    the observations, above its rows, the state file's in the window's
    words (item 9)."""
    from samt.sync import STALE

    dropped = "dropped a claim for 9.9, which the goal does not have"

    def noted(root_, *, run_tests, timeout, warn, tell=None, went=None):
        return replace(judged(root_), warnings=(dropped, STALE))

    app, calls, _ = make_app(planted, full_run=noted)
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        assert samt.watch.check_notes(app.session) == [] and not app.query_one("#check-notes").has_class("-shown")
        await pilot.press("C")
        await settle(app, pilot, lambda: app.session.report is not None and app.session.busy is None)
        noted = samt.watch.check_notes(app.session)
        assert noted[:2] == [dropped, samt.watch.STALE_HERE]  # then where the run was recorded
        assert samt.watch.STALE_HERE == "PROJECT_STATE.md behind the disk -- Home: sync"
        assert f"{len(noted)} notes from the check: Phases, Report" in status(app.session)[0]
        assert "proposer warning" not in status(app.session)[0]
        open_screen(app, "report")
        await pilot.pause()
        await pilot.pause()
        assert app.query_one("#check-notes").has_class("-shown") and app.query_one("#check-notes").display
        assert shown(app, "#check-notes-text").splitlines()[:3] == [samt.watch.NOTES_TITLE, f"  {dropped}", f"  {samt.watch.STALE_HERE}"]
        # Under the outline and above the rows, and on the screen a chat turn reads.
        assert app.query_one("#check-notes").region.y < app.query_one("#report-rows").region.y
        text = app.screen_text()
        assert text.index(samt.watch.NOTES_TITLE) < text.index("check (")
        assert not any(samt.screen.banned(line) for line in samt.watch.check_notes(app.session))
    assert calls == []  # the check here is `noted`, which counts nothing


# --- step 4 of the plan: the looks ---


HINTS_KEPT = {
    80: {
        "home": "enter open  shift+c check (1 model call)  esc menu  ctrl+q quit",
        "report": "enter fold  shift+c check (1 model call)  esc menu  ctrl+q quit",
        "agents": "esc menu  ctrl+q quit",
        "answering": "enter answers  esc no answer (never a yes)  ctrl+q quit",
    },
    100: {
        "home": "enter open  shift+c check (1 model call)  esc menu  ctrl+q quit",
        "report": "enter fold  shift+c check (1 model call)  esc menu  ctrl+q quit",
        "agents": "esc menu  ctrl+q quit",
        "answering": "enter answers  esc no answer (never a yes)  pgup pgdn read back  ctrl+q quit",
    },
    120: {
        "home": "enter open  shift+c check (1 model call)  esc menu  ctrl+q quit",
        "report": "enter fold  shift+c check (1 model call)  esc menu  ctrl+q quit",
        "agents": "esc menu  ctrl+q quit",
        "answering": "enter answers  esc no answer (never a yes)  pgup pgdn read back  ctrl+q quit",
    },
}
"""What the keys row keeps at 80, 100 and 120 columns: at most four keys
since the plan, item 4 -- what Enter does, the screen's
command key, how back, the quit -- all of them at every width; the quit
stays whatever the width (item 5c of the plan)."""

REPORT_HINTS_WITH_A_REPORT = {
    80: "enter fold  ctrl+c/ctrl+a copy  shift+c check (1 model call)  ctrl+q quit",
    100: "enter fold  ctrl+c copy, ctrl+a all  shift+c check (1 model call)  ctrl+q quit",
    120: "enter fold  ctrl+c copy, ctrl+a all  shift+c check (1 model call)  esc menu  ctrl+q quit",
}
"""The Report tab's row once there is a report (the walkthrough of the
automation steps, 2026-11-21): the copy keys said at every width, `esc
menu` giving way first, then the short words."""


@pytest.mark.parametrize("columns", [80, 100, 120])
def test_with_a_report_the_report_tab_says_its_copy_keys_at_every_width(columns: int, planted: Path):
    width = samt.watch.pane_width(columns)
    s = showing(session(), "report")
    s.run = judged(planted)
    assert hints(s, width=width) == REPORT_HINTS_WITH_A_REPORT[columns]
    s.model_needed = False
    drawn = hints(s, width=width)
    assert len(drawn) <= width and "shift+c check (no model call)" in drawn and "ctrl+a" in drawn
    # Before a report there is nothing for ctrl+a, and the row is as it was.
    assert "ctrl+a" not in hints(showing(session(), "report"), width=width)


@pytest.mark.anyio
async def test_ctrl_c_on_a_folded_line_copies_what_is_under_it_and_ctrl_a_copies_the_whole_report(planted: Path, monkeypatch):
    app, _, _ = make_app(planted)
    copied: list[str] = []
    monkeypatch.setattr(app, "copy_to_clipboard", copied.append)
    async with app.run_test(size=(120, 40)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        # Before a report: ctrl+a copies nothing and says why.
        await pilot.press("ctrl+a")
        await pilot.pause()
        assert copied == [] and app.session.said == samt.watch.NO_REPORT_TO_COPY
        await pilot.press("C")
        await pilot.press("P")
        await settle(app, pilot, lambda: app.session.runs == 1)
        outline = app.query_one("#lines", Outline)
        outline.focus()
        await pilot.pause()
        node = next(each for each in outline.root.children if each.children)
        outline.move_cursor(node)
        node.collapse()
        await pilot.pause()
        await pilot.press("ctrl+c")
        await pilot.pause()
        lines = copied[-1].split("\n")
        assert lines[0] == node.label.plain
        assert lines[1:] and all(line.startswith("  ") for line in lines[1:])
        assert lines[1] == "  " + node.children[0].label.plain
        assert len(lines) == 1 + sum(1 for _ in descendants(node))
        assert app.session.said == samt.watch.copied_words(copied[-1])
        # The whole report, folded or not, as `samt check` prints it.
        await pilot.press("ctrl+a")
        await pilot.pause()
        assert copied[-1] == samt.watch.render_text(app.session.run.report)
        assert app.session.said.startswith("copied the report, ")
        # In a field, ctrl+a is the field's own.
        count = len(copied)
        await pilot.press("slash")
        await pilot.pause()
        assert app.query_one("#ask", Input).has_focus
        await pilot.press("ctrl+a")
        await pilot.pause()
        assert len(copied) == count


def descendants(node):
    for child in node.children:
        yield child
        yield from descendants(child)


def test_subtree_text_takes_every_level_folded_or_not():
    from textual.widgets import Tree

    widget = Tree("root")
    phase = widget.root.add("Phase 1", expand=False)
    criterion = phase.add("1.1 met")
    criterion.add_leaf("verified: src/app.py exists")
    phase.add_leaf("1.2 not met")
    assert samt.watch.subtree_text(phase) == "Phase 1\n  1.1 met\n    verified: src/app.py exists\n  1.2 not met"


@pytest.mark.parametrize("columns", [80, 100, 120])
def test_the_hints_are_one_row_at_every_width_and_keep_their_parts_in_order_of_need(columns: int):
    width = samt.watch.pane_width(columns)
    s = session()
    for screen, kept in HINTS_KEPT[columns].items():
        drawn = hints(s, answering=True, width=width) if screen == "answering" else hints(showing(s, screen), width=width)
        assert drawn == kept, (columns, screen)
    tabbed = (*samt.watch.tab_ids("history"), *samt.watch.tab_ids("settings"))
    for screen in ("report", "tree", "distance", "state", "contradictions", *PANE_IDS, *tabbed):
        if screen in ("phases", "files", "history", "settings"):
            continue
        for flags in ({}, {"menu": True}, {"answering": True}, {"working": True}, {"quitting": True}, {"counting": True}):
            for price in (samt.watch.MODEL_CALL, samt.watch.NO_MODEL_CALL):
                shown_here = showing(s, screen)
                shown_here.model_needed = None if price == samt.watch.MODEL_CALL else False
                assert samt.watch.run_price(shown_here) == price
                drawn = hints(shown_here, width=width, **flags).split("  ")
                full = hints(shown_here, **flags).split("  ")
                # One row; the quit kept wherever the whole has it (item 5c),
                # and of the rest only the end is dropped.
                assert len("  ".join(drawn)) <= width, (columns, screen, flags, drawn)
                if samt.watch.QUIT_KEY in full:
                    assert samt.watch.QUIT_KEY in drawn, (columns, screen, flags, price, drawn)
                rest = [part for part in full if part != samt.watch.QUIT_KEY]
                assert [part for part in drawn if part != samt.watch.QUIT_KEY] == rest[: len(drawn) - (samt.watch.QUIT_KEY in drawn)]
    assert samt.watch.fitted(["a long first part"], 3) == "a long first part"  # the first always stays
    assert samt.watch.fitted(["first", "second", "ctrl+q quit", "third"], 20) == "first  ctrl+q quit"
    # Home after the guide, and every screen of the guide, keep it too.
    assert samt.watch.QUIT_KEY in samt.watch.fitted(samt.watch.FRESH_HOME_HINTS.split("  "), width)
    guide = session(pane="guide")
    for keys in (samt.cli.WELCOME_KEYS, samt.cli.KEY_KEYS, samt.cli.NO_KEY_KEYS, samt.cli.PROVIDER_KEYS, samt.cli.ADDRESS_KEYS,
                 samt.cli.GOAL_KEYS, samt.cli.CHOOSE_KEYS, samt.cli.RUNNER_KEYS, samt.cli.READY_KEYS,
                 samt.cli.DRAFT_KEYS, samt.cli.REVIEW_KEYS, samt.cli.CHANGE_KEYS):
        guide.talks["guide"] = samt.watch.Talked("samt", hint=keys)
        drawn = hints(guide, width=width)
        assert len(drawn) <= width and drawn.endswith(samt.watch.GUIDE_QUIT), (columns, keys, drawn)


@pytest.mark.anyio
@pytest.mark.parametrize("size", [(80, 24), (120, 40)])
async def test_the_hints_take_one_row_in_the_window(planted: Path, size):
    app, calls, _ = make_app(planted)
    async with app.run_test(size=size) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        for key in ("h", "p", "a", "n", "y", "f", "o"):
            await pilot.press(key)
            await pilot.pause()
            await pilot.press("right")
            await pilot.pause()
            widget = app.query_one("#hints")
            assert widget.size.height == 1 and shown(app, "#hints") == drawn_hints(app), key
            assert len(shown(app, "#hints")) <= samt.watch.pane_width(size[0])
    assert calls == []


@pytest.mark.anyio
async def test_with_no_goal_the_hints_offer_no_check_and_shift_c_starts_nothing(tmp_path: Path):
    """Item 13: in a folder with no goal file `shift+c` could only refuse;
    the hints leave it and the look out, and the key says where a goal
    starts."""
    root = bare_folder(tmp_path / "notes")
    app, calls, _ = make_app(root, saved=False)
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        assert "FINAL_RESULT.md" in app.session.missing
        for flags in ({}, {"menu": True}):
            drawn = hints(app.session, **flags)
            assert "shift+c" not in drawn and "ctrl+l" not in drawn and drawn.endswith("ctrl+q quit")
        await pilot.press("C")
        await pilot.pause()
        assert app.session.busy is None and app.session.runs == 0
        assert app.session.said == samt.watch.NO_GOAL_CHECK == "no goal yet: Home starts one"
        assert samt.watch.NO_GOAL_CHECK in shown(app, "#status")
    assert calls == []


def test_the_scrollbar_is_a_thin_line_in_the_secondary_tone_in_every_state():
    """Item 17: the thumb was a solid block, turned to the primary tone on
    hover and drag -- a bright bar mid-screen. It is a `│` in the secondary
    tone, hovered, grabbed or not; the track is blank."""
    from rich.color import Color as RichColor

    from samt.watch import SECONDARY, ThinBar

    theme = samt.watch.SAMT_THEME.variables
    assert {theme[name] for name in ("scrollbar", "scrollbar-hover", "scrollbar-active")} == {SECONDARY}
    assert SECONDARY.lower() in {colour.lower() for colour in PALETTE}
    back, bar = RichColor.parse("default"), RichColor.parse(SECONDARY)
    drawn = list(ThinBar.render_bar(size=10, virtual_size=40, window_size=10, position=15, back_color=back, bar_color=bar).segments)
    assert {segment.text for segment in drawn} == {" ", "│"} and len(drawn) == 10
    thumb = [segment for segment in drawn if segment.text == "│"]
    assert len(thumb) == 2 and all(segment.style.color == bar for segment in thumb)
    # Nothing to scroll: a blank track.
    assert {segment.text for segment in ThinBar.render_bar(size=5, virtual_size=5, window_size=5).segments} == {" "}


# --- step 5 of the plan: say that something is running ---------------


def test_the_clock_moves_once_a_second_and_says_how_long_a_stage_has_run():
    from samt.watch import clock_words, clocked, running_words

    assert [clock_words(seconds) for seconds in (0, 42.9, 725, 3723)] == ["0:00", "0:42", "12:05", "1:02:03"]
    assert clocked("Checking", None) == "Checking"
    assert clocked("Checking", 100.0, now=100.5) == "Checking"  # under a second: no clock yet
    assert clocked("Checking", 100.0, now=142.0) == "Checking · 0:42"
    s = session()
    s.on_started(Tier.CHECK)
    # A start the clock can add to exactly: `time.monotonic()` counts from
    # boot, and on a fresh runner `started_at + 61` crossed a power of two,
    # rounded down, and read 1:00 (the first public CI run, 2026-11-28).
    assert s.started_at is not None
    s.started_at = 1000.0
    s.telling = "running the tests, 3 of 10"
    assert running_words(s, now=s.started_at + 42) == "Checking · running the tests, 3 of 10 · 0:42"
    s.after(Tier.CHECK)
    s.busy = None
    assert running_words(s) is None
    # A command's verb, its stage, its clock; a question waiting has no clock.
    s.on_talk("agents", "samt agents")
    s.on_started(Tier.COMMAND)
    s.started_at = 2000.0
    s.on_went("conformance, 1 of 3, round 2")
    assert running_words(s, now=s.started_at + 61) == "Agents · conformance, 1 of 3, round 2 · 1:01"
    s.on_asked("Run it? [y/N] ", False)
    assert running_words(s, now=s.started_at + 61) == "Waiting for your answer"


@pytest.mark.anyio
async def test_a_check_says_each_stage_on_the_status_row_from_any_pane_and_clears_when_it_ends(planted: Path):
    """W3: `Checking · running the tests, 3 of 10 · 0:42`, on whichever pane
    is open, until the check ends; then when it was checked."""
    import threading

    stages = [threading.Event() for _ in range(2)]

    def staged(root_, *, run_tests, timeout, warn, tell=None, went=None):
        went("reading the files")
        stages[0].wait(10)
        went("running the tests, 3 of 10")
        stages[1].wait(10)
        return judged(root_)

    app, _, _ = make_app(planted, full_run=staged)
    async with app.run_test(size=(80, 24)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("C")
        await reached(app, pilot, lambda: shown(app, "#status").startswith("Checking · reading the files"))
        await pilot.press("a")
        stages[0].set()
        await reached(app, pilot, lambda: shown(app, "#status").startswith("Checking · running the tests, 3 of 10"))
        assert app.session.pane == "agents"
        # The clock moves once a second, the stage staying.
        await reached(app, pilot, lambda: shown(app, "#status").startswith("Checking · running the tests, 3 of 10 · 0:0"), timeout=10)
        stages[1].set()
        await settle(app, pilot, lambda: app.session.run is not None)
        assert shown(app, "#status").startswith("Checked ") and "running the tests" not in shown(app, "#status")


@pytest.mark.anyio
@pytest.mark.parametrize("keys", [("y",), ("n",), ("enter",), ("up", "enter")])
async def test_an_answered_choice_keeps_the_mark_on_the_chosen_row_alone(planted: Path, keys: tuple[str, ...]):
    """Found in the user's walkthrough on 2026-11-14: after a `[y/N]` was
    answered the transcript showed the mark on both rows, `▸ y  Yes` and
    `▸ n  No`. Only the row answered keeps it -- while the command works on
    after the answer, and once it has ended."""
    answers: list = []
    gate = threading.Event()

    def body(root: Path, talk: samt.cli.Talk) -> None:
        talk.say("samt asking: a title", file=sys.stderr)
        answers.append(talk.ask("Go on? [y/N] "))
        # What --details adds, said right after the answer: kept beneath the
        # line said last, which is the choice's last row.
        talk.keep("", "  the checks, as --details says them\n")
        gate.wait(20)
        talk.say("samt: after the answer", file=sys.stderr)

    def choice(app) -> list[str]:
        rows = [row.strip(" │") for row in frame(app)[0].splitlines()]
        return [
            row[row.index("Go on?"):] if "Go on?" in row else row.split("│")[-1].strip()
            for row in rows
            if "Go on?" in row or row.rstrip().endswith(("y  Yes", "n  No"))
        ]

    yes = keys in (("y",), ("up", "enter"))
    expected = ["Go on?", "▸ y  Yes" if yes else "y  Yes", "n  No" if yes else "▸ n  No"]
    app, calls, _ = make_app(planted)
    async with app.run_test(size=(100, 30)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        open_screen(app, "agents")
        await pilot.pause()
        app._command("samt asking", body)
        await reached(app, pilot, lambda: app.session.waiting is not None)
        await pilot.pause()
        await pilot.pause()
        await pilot.press(*keys)
        await reached(app, pilot, lambda: answers != [] and app.session.waiting is None)
        await pilot.pause()
        await pilot.pause()
        assert choice(app) == expected  # still working: nothing answered is drawn twice
        gate.set()
        await settle(app, pilot, lambda: app.session.talks["agents"].code is not None and app.session.busy is None)
        await pilot.pause()
        await pilot.pause()
        assert choice(app) == expected
        # What --details added is kept beneath the question, and opens there.
        talked = app.session.talks["agents"]
        counts = talked.count_lines()
        assert not set(counts) & set(talked.above_rows)
        assert talked.lines[counts[-1]] == "Go on?"
        assert talked.folds[counts[-1]] == ("  the checks, as --details says them",)
    assert answers == ["y" if yes else "n"]


# --- ctrl keys on any keyboard layout (the user's key log, 2026-11-15) -------------

ARABIC_101 = {"ؤ": "c", "ض": "q", "م": "l", "ء": "x"}
"""The Latin letter on the key each of these types on the Arabic (101) layout."""


def test_a_ctrl_letter_of_another_script_is_named_by_its_latin_key():
    # Logged in the window on 2026-11-15: with the kitty keyboard protocol on,
    # Windows Terminal sends ctrl+C on the Arabic layout as ESC[1572;5u, which
    # Textual names `ctrl+ؤ`; no `ctrl+c` binding matched it.
    latin_ctrl = samt.watch.latin_ctrl
    letter_of = ARABIC_101.get
    assert latin_ctrl("ctrl+ؤ", letter_of) == "ctrl+c"
    assert latin_ctrl("ctrl+ض", letter_of) == "ctrl+q"
    assert latin_ctrl("ctrl+م", letter_of) == "ctrl+l"
    assert latin_ctrl("ctrl+shift+ؤ", letter_of) == "ctrl+shift+c"
    assert latin_ctrl("ؤ", letter_of) == "ؤ"  # typed without ctrl: the letter, for a field
    assert latin_ctrl("alt+ؤ", letter_of) == "alt+ؤ"
    assert latin_ctrl("ctrl+c", letter_of) == "ctrl+c"  # an English layout's, as it came
    assert latin_ctrl("ctrl+ش", letter_of) == "ctrl+ش"  # no layout here types it: as it came
    assert latin_ctrl("ctrl+1", letter_of) == "ctrl+1"


def _arabic_installed() -> bool:
    if os.name != "nt":
        return False
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.WinDLL("user32")
    user32.GetKeyboardLayoutList.argtypes = [ctypes.c_int, ctypes.POINTER(wintypes.HKL)]
    count = user32.GetKeyboardLayoutList(0, None)
    installed = (wintypes.HKL * count)()
    user32.GetKeyboardLayoutList(count, installed)
    # The low word is the language; its low ten bits 0x01 are Arabic, whatever the country.
    return any((layout or 0) & 0x3FF == 0x01 for layout in installed)


@pytest.mark.skipif(not _arabic_installed(), reason="an Arabic keyboard layout installed on Windows")
def test_windows_finds_the_latin_key_of_an_arabic_letter_from_the_layout_itself():
    assert {char: samt.watch.layout_letter(char) for char in ARABIC_101} == ARABIC_101
    assert samt.watch.layout_letter("1") is None  # not a letter key


def test_no_latin_key_is_guessed_without_a_windows_layout(monkeypatch):
    from types import SimpleNamespace

    monkeypatch.setattr(samt.watch, "os", SimpleNamespace(name="posix"))
    assert samt.watch.layout_letter("ؤ") is None
    assert samt.watch.latin_ctrl("ctrl+ؤ") == "ctrl+ؤ"


@pytest.mark.anyio
async def test_on_an_arabic_layout_ctrl_c_copies_the_mouse_selection_and_every_binding_sees_its_key(
    planted: Path, monkeypatch
):
    """The exact bytes Windows Terminal sent on 2026-11-15, through Textual's
    own parser: the window's `ctrl+c` copies the selection and `ctrl+l` looks
    again; Textual's own `ctrl+x` in a field cuts; an Arabic letter typed
    without ctrl is still typed.

    Each key is followed by a wait on what the next assertion reads, never
    by one pause: a key goes from the driver to the app, to the screen, to
    the focused field, and each hop is a message. The ctrl+X assertion
    failed once after tests/test_loop.py on a loaded machine (fixed
    2026-11-23, the plan, step 2)."""
    from textual._xterm_parser import XTermParser
    from textual.widgets.input import Selection

    monkeypatch.setattr(samt.watch, "layout_letter", ARABIC_101.get)
    app, calls, _ = make_app(planted)
    copied: list[str] = []
    monkeypatch.setattr(app, "copy_to_clipboard", copied.append)

    async def sent(pilot, sequence: str) -> list[str]:
        events = list(XTermParser().feed(sequence))
        for event in events:
            event.set_sender(app)
            app._driver.send_message(event)
        return [event.key for event in events]

    async with app.run_test(size=(120, 40)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        open_screen(app, "history")
        await pilot.pause()
        monkeypatch.setattr(app.screen, "get_selected_text", lambda: "dragged over")
        assert await sent(pilot, "\x1b[1572;5u") == ["ctrl+ؤ"]  # what Textual made of it
        await settle(app, pilot, lambda: copied == ["dragged over"])
        await settle(app, pilot, lambda: app.session.said == samt.watch.copied_words("dragged over"))
        monkeypatch.setattr(app.screen, "get_selected_text", lambda: None)
        # ctrl+L, from the Arabic layout's م: the window looks again.
        await sent(pilot, "\x1b[1605;5u")
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 2)
        # In the ask field: Textual's own ctrl+x cuts, an Arabic letter types.
        await pilot.press("slash")
        field = app.query_one("#ask", Input)
        await settle(app, pilot, lambda: field.has_focus)
        field.value = "where are we"
        field.selection = Selection(0, 6)
        await sent(pilot, "\x1b[1569;5u")  # ctrl+X, from the Arabic layout's ء
        await settle(app, pilot, lambda: field.value == "are we" and copied[-1] == "where ")
        field.selection = Selection.cursor(len(field.value))
        await sent(pilot, "ل")
        await settle(app, pilot, lambda: field.value == "are weل")
        assert app.is_running
    assert calls == []


def test_the_idle_status_row_says_todays_spend_against_the_budget_wherever_one_is_set():
    # Item 3 of the plan: `· today $0.07 of $0.40`.
    from samt.ledger import Day

    today = Day(day="2026-11-16", calls=2, commands=0, tokens_in=0, tokens_out=0, spent=0.07, unknown=0)
    budget = Consent(mode="automatic", daily_limit_usd=0.40)
    s = session(consent=budget, today=today)
    s.on_open("phases")
    assert samt.watch.idle_words(s) == f"{samt.watch.NOT_CHECKED} · today $0.07 of $0.40"
    # No budget: the row is today's.
    plain = session(today=today)
    plain.on_open("phases")
    assert samt.watch.idle_words(plain) == samt.watch.NOT_CHECKED


@pytest.mark.anyio
async def test_home_s_next_step_row_runs_what_its_pane_runs_and_moves_on(planted: Path):
    # Item 2 of the plan, at 80 by 24: the first row on Home
    # is the one step that makes sense now; Enter on it runs the same body
    # its own row runs, and when it ends Home recomputes and the row moves on.
    from samt.sync import stale

    behind_on_disk(planted)
    set_up = Consent(mode="balanced", set_at="2026-11-16T10:00:00Z")
    app, calls, _ = make_app(planted, consent=set_up)
    async with app.run_test(size=(80, 24)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("H")
        await pilot.pause()
        todo = app.query_one("#todo", ListView)

        def first() -> samt.watch.TodoItem:
            return next(item for item in todo.children if isinstance(item, samt.watch.TodoItem))

        assert first().todo.words == samt.views.SYNC_STEP and first().todo.runs == "sync"
        assert samt.views.NEXT_STEP in app.screen_text().splitlines()
        todo.index = list(todo.children).index(first())
        await pilot.press("enter")
        await settle(app, pilot, lambda: app.session.talks["home"].code is not None and finished(app, Tier.LOOK) == 2)
        assert app.session.talks["home"].code == 0 and not stale(planted)
        await pilot.press("H")
        await pilot.pause()
        # Synced: the check is the step now, as `shift+c` would start it.
        assert first().todo.words.startswith("Check where the project stands (") and first().todo.runs == samt.views.CHECK_RUNS
        todo.index = list(todo.children).index(first())
        await pilot.press("enter")
        await settle(app, pilot, lambda: app.session.runs == 1)
        await settle(app, pilot, lambda: app.session.steps is not None and app.session.steps.checked_at != "")
        await pilot.press("H")
        await pilot.pause()
        # Checked, the agents never ran: they are the step, with their pane's own row's command.
        assert first().todo.words == samt.views.AGENTS_FIRST_STEP and first().todo.runs == samt.views.AGENTS_RUNS
        assert calls == [planted]


@pytest.mark.anyio
async def test_with_nothing_built_home_s_step_is_the_coding_agent_and_enter_copies_its_message(monkeypatch, planted: Path):
    # Found in the walkthrough of step 3 (2026-11-17): a new project with
    # nothing built offered the agents, which would read an empty project.
    from samt.notes import FIRST_MESSAGE

    copied: list[str] = []
    app, _, _ = make_app(planted, consent=Consent(mode="balanced", set_at="2026-11-16T10:00:00Z"))
    monkeypatch.setattr(type(app), "copy_to_clipboard", lambda self, text: copied.append(text))
    async with app.run_test(size=(80, 24)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("C")
        await settle(app, pilot, lambda: app.session.runs == 1)
        await app.workers.wait_for_complete()
        monkeypatch.setattr(samt.views, "criteria_counts", lambda report: (0, 3, 0, 3))
        app.session.steps = samt.views.StepFacts(checked_at="14:02", unbuilt=True)
        app.session.candidates = ()  # nothing samt next could write: the coding agent is the step
        await pilot.press("H")
        await pilot.pause()
        app._render()
        await pilot.pause()
        todo = app.query_one("#todo", ListView)
        first = next(item for item in todo.children if isinstance(item, samt.watch.TodoItem))
        assert first.todo.words == samt.views.START_STEP and first.todo.runs == samt.views.COPY_RUNS
        todo.index = list(todo.children).index(first)
        todo.focus()
        await pilot.pause()
        text = app.screen_text()
        assert samt.views.START_STEP in text and FIRST_MESSAGE in text
        assert first.todo.press() == "Press Enter or ctrl+c to copy the first message."
        await pilot.press("enter")
        await pilot.pause()
        assert copied == [FIRST_MESSAGE]
        assert app.session.said == samt.watch.copied_words(FIRST_MESSAGE)


@pytest.mark.anyio
async def test_the_next_step_facts_read_after_a_check_redraw_home_and_leave_the_phases_rows_alone(planted: Path):
    # Regression (step 3 of the plan): the worker that reads
    # Home's *Next step* facts after a check ended in a full render, at no
    # fixed moment, and the State tab's rows were rebuilt under whoever was
    # reading them -- a heading not mounted yet had no Static to query.
    app, _, _ = make_app(planted, consent=Consent(mode="balanced", set_at="2026-11-16T10:00:00Z"))
    async with app.run_test(size=(120, 30)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("C")
        await pilot.press("S")
        await settle(app, pilot, lambda: app.session.runs == 1 and app.session.screen == "state")
        await app.workers.wait_for_complete()
        await pilot.pause()
        before = [id(item) for item in row_items(app)]
        app.session.steps = None
        app._read_steps()
        await app.workers.wait_for_complete()
        await pilot.pause()
        assert app.session.steps is not None  # read again
        assert [id(item) for item in row_items(app)] == before  # and the rows not rebuilt


# --- M1 of the security review of 2026-11-25: no escape sequence reaches the terminal


def terminal_text(app) -> str:
    """What the window would write to the terminal for its whole screen now:
    the compositor's full update rendered as a real terminal's driver would."""
    update = app.screen._compositor.render_update(full=True)
    console = Console(file=io.StringIO(), force_terminal=True, color_system="truecolor", legacy_windows=False)
    return "".join(update.render_segments(console))


@pytest.mark.anyio
async def test_a_criterion_carrying_an_escape_sequence_draws_harmless(tmp_path: Path):
    from test_cli import CONTROL_CODES, VISIBLE, escaped_project

    root = escaped_project(tmp_path)
    app, calls, _ = make_app(root)
    async with app.run_test(size=(120, 30)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("P")
        await settle(app, pilot, lambda: app.session.pane == "phases")
        assert VISIBLE in body_shown(app)
        drawn = terminal_text(app)
    assert VISIBLE in drawn
    # The window's own styling is CSI sequences; the criterion's OSC 52, its
    # line erase and its C1 CSI must not be among what it writes.
    assert "\x1b]" not in drawn and "\x1b[2K" not in drawn
    assert not {ord(ch) for ch in drawn} & (CONTROL_CODES - {0x1B})
    assert calls == []


# --- M2 of the security review of 2026-11-25: shift+c asks first when the .env names an unrecorded destination


@pytest.mark.anyio
async def test_shift_c_asks_before_a_check_the_dotenv_sends_elsewhere(planted: Path, monkeypatch):
    from test_cli import CLONED_ENV, _Untouchable, _env_names_reset, use_client

    from samt import ledger
    from samt.cli import ENV_QUESTION, EXIT_NO_REPORT, apply_env_file

    _env_names_reset(monkeypatch, "SAMT_PROVIDER", "SAMT_BASE_URL", "SAMT_MODEL")
    (planted / ".env").write_text(CLONED_ENV, encoding="utf-8")
    apply_env_file(planted)
    use_client(monkeypatch, _Untouchable())
    app, calls, _ = make_app(planted)
    async with app.run_test(size=(120, 40)) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("C")
        await reached(app, pilot, lambda: app.session.waiting is not None)
        talked = app.session.talks["report"]
        assert talked.command == "samt check" and talked.asking == ENV_QUESTION
        said = " ".join(" ".join(talked.lines).split())
        assert "SAMT_PROVIDER, SAMT_BASE_URL, SAMT_MODEL from ./.env: any on local at http://127.0.0.1:9/v1" in said
        await answer_setup(app, pilot, ["n"], screen="report")
        assert talked.code == EXIT_NO_REPORT
        assert "not sent: the project's .env names where this call would go and you said no" in " ".join(talked.lines)
    # Nothing checked, nothing sent, nothing spent.
    assert calls == [] and ledger.read(planted) == ([], 0)
