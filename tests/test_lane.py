"""The lane (`lane.py`): one task's goal line and files, and the files
changed off it since it opened -- counted by code, said to the owner, never
a verdict, never sent to the coding agent on its own."""

from __future__ import annotations

import ast
import json
import os
import subprocess
from pathlib import Path

import pytest

from samt import baseline, instructions, lane, trust
from samt.loader import load
from samt.models import LaneView, Report
from samt.snapshot import take

GOAL = """\
# FINAL_RESULT -- notes

## Phase 1 -- Core
- guard: `notes/core.py` defines `class Note`: a note has a title and a body
- `notes/store.py` defines `def save`: notes are saved to disk
- `pytest tests/test_store.py` passes and `notes/store.py` defines `def save`

## Phase 2 -- CLI
- `notes/cli.py` defines `def main`: a note is added from the command line
- TODO
"""

STATE = """\
# PROJECT_STATE -- notes

## Current phase
Phase 1

## Done

## Structure notes
One package.

## Next step
Save notes.

## Protected rules
None.
"""

FILES = {
    "notes/__init__.py": "",
    "notes/core.py": "class Note:\n    pass\n",
    "notes/store.py": "def save():\n    pass\n",
    "notes/cli.py": "def main():\n    pass\n",
    "notes/db.py": "X = 1\n",
    "config.yml": "a: 1\n",
    "tests/test_store.py": "def test_one():\n    pass\n\ndef test_two():\n    pass\n",
    "tests/test_cli.py": "def test_cli():\n    pass\n\ndef test_more():\n    pass\n",
}


def project(tmp_path: Path) -> Path:
    root = tmp_path / "proj"
    root.mkdir(parents=True)
    (root / "FINAL_RESULT.md").write_bytes(GOAL.encode("utf-8"))
    (root / "PROJECT_STATE.md").write_bytes(STATE.encode("utf-8"))
    for path, text in FILES.items():
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(text.encode("utf-8"))
    return root


def opened(root: Path, files=("notes/store.py", "tests/test_store.py"), *, phase: int = 1, criterion: int = 2) -> tuple[Path, lane.Lane]:
    snapshot = take(root)
    made = lane.build(
        root,
        load(root),
        snapshot,
        lane.digester(root, snapshot),
        phase=phase,
        criterion=criterion,
        files=files,
        origin="owner",
        at="2026-12-21T10:00:00Z",
    )
    path, _ = lane.write(root, made)
    return path, made


def write(root: Path, path: str, text: str) -> None:
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(text.encode("utf-8"))
    later = os.stat(target).st_mtime + 5
    os.utime(target, (later, later))  # past the lane's start, whatever the clock


def view_of(root: Path, *, limit: int = lane.DEFAULT_LIMIT) -> LaneView:
    found = lane.current(root)
    assert found is not None
    _, made = found
    snapshot = take(root)
    return lane.measure(root, made, snapshot, lane.digester(root, snapshot, made), load(root), limit=limit)


# --- the store ------------------------------------------------------------------------


def test_a_lane_is_stored_sealed_outside_the_project_and_read_back(tmp_path):
    root = project(tmp_path)
    path, made = opened(root)
    assert trust.config_dir() in path.parents and root not in path.parents
    found = lane.current(root)
    assert found is not None and found[1] == made
    assert made.files == ("notes/store.py", "tests/test_store.py")
    assert made.tests == {"tests/test_store.py": 2, "tests/test_cli.py": 2}
    assert all(len(stamp) == 64 for stamp in made.start.values())


def test_a_lane_file_edited_by_hand_reads_as_no_lane(tmp_path):
    root = project(tmp_path)
    path, made = opened(root)
    widened = made.model_copy(update={"files": (".",)})
    path.write_bytes(widened.model_dump_json().encode("utf-8"))
    assert lane.current(root) is None
    _, notes = lane.read(root)
    assert notes and "not a lane samt can confirm it wrote" in notes[0]


def test_a_new_lane_closes_the_one_before_it(tmp_path):
    root = project(tmp_path)
    opened(root)
    snapshot = take(root)
    second = lane.build(root, load(root), snapshot, lane.digester(root, snapshot), phase=2, criterion=1, files=["notes/cli.py"], origin="owner", at="2026-12-21T11:00:00Z")
    _, closed = lane.write(root, second)
    assert closed is not None and closed.key == "1.2" and not closed.open
    entries, _ = lane.read(root)
    assert [each.open for _, each in entries] == [False, True]
    assert lane.current(root)[1].key == "2.1"


@pytest.mark.parametrize(
    ("phase", "criterion", "words"),
    [(1, 1, "guard"), (2, 2, "TODO placeholder"), (3, 1, "no criterion 3.1")],
)
def test_a_guard_a_placeholder_or_a_missing_criterion_is_no_lane(tmp_path, phase, criterion, words):
    root = project(tmp_path)
    snapshot = take(root)
    with pytest.raises(lane.LaneError, match=words):
        lane.build(root, load(root), snapshot, lane.digester(root, snapshot), phase=phase, criterion=criterion, files=["x.py"], origin="owner")


def test_a_lane_by_hand_takes_the_files_the_criterion_names(tmp_path):
    assert lane.files_of("`pytest tests/test_store.py` passes and `notes/store.py` defines `def save`") == ("tests/test_store.py", "notes/store.py")
    assert lane.files_of("notes are saved") == ()


# --- the three measures ----------------------------------------------------------------


def test_nothing_changed_is_nothing_off_the_lane(tmp_path):
    root = project(tmp_path)
    opened(root)
    view = view_of(root)
    assert view.angle == 0 and view.alert is None and not view.outside


def test_changes_inside_the_lane_are_not_counted_and_outside_are(tmp_path):
    root = project(tmp_path)
    opened(root)
    write(root, "notes/store.py", "def save():\n    return 1\n")
    write(root, "notes/db.py", "X = 2\n")
    write(root, "notes/new.py", "Y = 1\n")
    (root / "config.yml").unlink()
    view = view_of(root)
    assert [(each.path, each.kind) for each in view.outside] == [("notes/db.py", "changed"), ("notes/new.py", "added"), ("config.yml", "removed")]
    assert view.angle == 3 and view.alert == "limit"


def test_the_state_file_is_never_off_the_lane_and_the_goal_file_is(tmp_path):
    root = project(tmp_path)
    opened(root)
    write(root, "PROJECT_STATE.md", STATE + "- a Done line\n")
    write(root, "FINAL_RESULT.md", GOAL + "\n")
    view = view_of(root)
    assert [each.path for each in view.outside] == ["FINAL_RESULT.md"]


def test_a_guards_file_changed_outside_the_lane_is_a_guard_and_inside_is_nothing(tmp_path):
    root = project(tmp_path)
    opened(root)
    write(root, "notes/core.py", "class Note:\n    title = ''\n")
    view = view_of(root)
    assert [(each.path, each.criteria) for each in view.guards] == [("notes/core.py", [(1, 1)])]
    assert not view.outside
    root2 = project(tmp_path / "two")
    opened(root2, files=("notes/store.py", "notes/core.py"))
    write(root2, "notes/core.py", "class Note:\n    title = ''\n")
    assert view_of(root2).angle == 0


def test_a_lost_test_counts_anywhere_and_alerts_at_once(tmp_path):
    root = project(tmp_path)
    opened(root)
    write(root, "tests/test_store.py", "def test_one():\n    pass\n")  # in the lane
    view = view_of(root)
    assert [(each.path, each.kind, each.then_tests, each.now_tests) for each in view.tests] == [("tests/test_store.py", "lost", 2, 1)]
    assert view.angle == 1 and view.alert == "test"


def test_a_deleted_test_file_is_gone_and_alerts_at_once(tmp_path):
    root = project(tmp_path)
    opened(root)
    (root / "tests/test_cli.py").unlink()
    view = view_of(root)
    assert [(each.path, each.kind) for each in view.tests] == [("tests/test_cli.py", "gone")]
    assert view.alert == "test"
    assert "tests/test_cli.py is GONE" in lane.alert_lines(view)[1]


def test_an_existing_test_edited_outside_the_lane_counts_toward_the_limit_only(tmp_path):
    root = project(tmp_path)
    opened(root)
    write(root, "tests/test_cli.py", "def test_cli():\n    assert True\n\ndef test_more():\n    pass\n")
    view = view_of(root)
    assert [(each.path, each.kind) for each in view.tests] == [("tests/test_cli.py", "changed")]
    assert view.angle == 1 and view.alert is None


def test_an_existing_test_edited_inside_the_lane_is_the_task(tmp_path):
    root = project(tmp_path)
    opened(root)
    write(root, "tests/test_store.py", "def test_one():\n    assert 1\n\ndef test_two():\n    pass\n")
    assert view_of(root).angle == 0


def test_a_test_file_that_only_grew_is_listed_and_never_counted(tmp_path):
    root = project(tmp_path)
    opened(root)
    write(root, "tests/test_cli.py", FILES["tests/test_cli.py"] + "\ndef test_three():\n    pass\n")
    view = view_of(root)
    assert view.angle == 0 and view.grew == ["tests/test_cli.py"]


def test_a_test_file_that_cannot_be_outlined_now_is_changed_never_lost(tmp_path):
    root = project(tmp_path)
    opened(root)
    write(root, "tests/test_cli.py", "def test_cli(:\n")  # mid-edit, not valid Python
    view = view_of(root)
    assert [(each.path, each.kind) for each in view.tests] == [("tests/test_cli.py", "changed")]
    assert view.alert is None


def test_each_file_counts_once_in_the_first_measure(tmp_path):
    root = project(tmp_path)
    goal = GOAL.replace("- guard: `notes/core.py`", "- guard: `tests/test_cli.py` and `notes/core.py`")
    (root / "FINAL_RESULT.md").write_bytes(goal.encode("utf-8"))
    opened(root)
    write(root, "tests/test_cli.py", "def test_cli():\n    pass\n")
    view = view_of(root)
    assert [each.path for each in view.tests] == ["tests/test_cli.py"] and not view.guards and view.angle == 1


def test_the_limit_is_the_owners_number(tmp_path):
    root = project(tmp_path)
    opened(root)
    write(root, "notes/db.py", "X = 2\n")
    assert view_of(root).alert is None
    assert view_of(root, limit=1).alert == "limit"


def test_widen_and_ignore_take_files_out_of_the_count(tmp_path):
    root = project(tmp_path)
    path, made = opened(root)
    write(root, "notes/db.py", "X = 2\n")
    write(root, "config.yml", "a: 2\n")
    made = lane.widen(root, path, made, ["notes/db.py"], at="2026-12-21T10:05:00Z")
    view = view_of(root)
    assert [each.path for each in view.outside] == ["config.yml"]
    snapshot = take(root)
    made = lane.ignore(root, path, made, lane.stamps_now(view, lane.digester(root, snapshot)), at="2026-12-21T10:06:00Z")
    assert view_of(root).angle == 0
    write(root, "config.yml", "a: 3\n")  # changed again: it counts again
    view = view_of(root)
    assert [each.path for each in view.outside] == ["config.yml"]
    assert [(each.choice, each.paths) for each in view.decisions] == [("widen", ["notes/db.py"]), ("ignore", ["config.yml"])]


def test_a_widened_file_still_counts_a_lost_test(tmp_path):
    root = project(tmp_path)
    path, made = opened(root)
    lane.widen(root, path, made, ["tests/"])
    write(root, "tests/test_cli.py", "def test_cli():\n    pass\n")
    assert view_of(root).alert == "test"


def test_it_runs_on_a_plain_folder_and_starts_no_process(tmp_path, monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("the lane started a process")

    monkeypatch.setattr(subprocess, "Popen", refuse)
    monkeypatch.setattr(os, "system", refuse)
    root = project(tmp_path)
    assert not (root / ".git").exists()
    opened(root)
    write(root, "notes/db.py", "X = 2\n")
    assert view_of(root).angle == 1


def test_a_file_not_written_since_the_lane_opened_is_not_read_again(tmp_path, monkeypatch):
    root = project(tmp_path)
    _, made = opened(root)
    snapshot = take(root)
    read: list[str] = []
    real = lane.reads.digest

    def counting(shelf, path):
        read.append(path)
        return real(shelf, path)

    monkeypatch.setattr(lane.reads, "digest", counting)
    for entry in snapshot.files:  # every file older than the lane's start
        os.utime(root / entry.path, (1_000_000_000, 1_000_000_000))
    write(root, "notes/db.py", "X = 2\n")
    lane.measure(root, made, snapshot, lane.digester(root, snapshot, made), load(root))
    assert read == ["notes/db.py"]


# --- the angle is a count, never a verdict --------------------------------------------


VERDICT_WORDS = ("VERIFIED", "UNVERIFIED", "CONTRADICTED", "met", "BROKEN")


def test_no_line_the_lane_says_carries_a_verdict_word(tmp_path):
    root = project(tmp_path)
    opened(root)
    write(root, "notes/db.py", "X = 2\n")
    write(root, "notes/core.py", "class Note:\n    x = 1\n")
    write(root, "tests/test_cli.py", "def test_cli():\n    pass\n")
    view = view_of(root)
    said = [*lane.alert_lines(view), *lane.screen_lines(view), lane.status_line(view)]
    for line in said:
        for word in VERDICT_WORDS:
            assert not __import__("re").search(rf"\b{word}\b", line), (word, line)
    # The angle is never a bare number: its unit stands beside it, the
    # test file that lost a test function said apart from the rest.
    assert "1 test file lost tests, 2 other files changed off the lane" in lane.alert_lines(view)[0]


def test_no_field_of_the_lane_is_a_confidence_a_score_or_a_probability():
    forbidden = {"confidence", "score", "probability", "verdict"}
    for model in (LaneView, lane.Lane, lane.OffLane, lane.LaneDecision):
        assert not forbidden & set(model.model_fields), model


def test_the_lane_sits_beside_the_report_never_inside_a_phase_or_a_claim():
    assert "lane" in Report.model_fields
    phase_fields = Report.model_fields["phases"].annotation.__args__[0].model_fields
    assert "lane" not in phase_fields
    assert Report.model_fields["schema_version"].default == 12


def test_lane_imports_nothing_that_reaches_a_model_runs_a_process_or_judges():
    tree = ast.parse(Path(lane.__file__).read_text(encoding="utf-8"))
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported.add(node.module or "")
            imported.update(f"{node.module}.{alias.name}" for alias in node.names)
    for banned in ("samt.proposer", "samt.agents", "samt.deep", "samt.verifier", "samt.history", "openai", "subprocess", "samt.gemini"):
        assert not any(name == banned or name.startswith(banned + ".") for name in imported), banned


# --- sending the agent back ---------------------------------------------------------------


def test_the_back_instruction_is_the_template_and_passes_samts_own_check(tmp_path):
    root = project(tmp_path)
    opened(root)
    write(root, "notes/db.py", "X = 2\n")
    (root / "config.yml").unlink()
    write(root, "tests/test_cli.py", "def test_cli():\n    pass\n")
    view = view_of(root)
    candidate, left = lane.back(view, load(root), at="2026-12-21T10:30:00Z")
    assert left == 0 and candidate.fact.kind == "lane"
    assert candidate.bounds == ("notes/store.py", "tests/test_store.py", "tests/test_cli.py", "notes/db.py", "config.yml")
    body = instructions.template(candidate)
    listed = [entry.path for entry in take(root).files]
    checked = instructions.check(body, candidate, listed, load(root))
    assert checked.problem is None, checked.problem
    text = instructions.whole(body, candidate)
    assert "tests/test_cli.py has 1 fewer test function than it had: restore them." in text
    assert text.splitlines()[-2].startswith("-- rests on: samt counted 3 files changed off the lane of 1.2")
    assert text.splitlines()[-1] == (
        "-- change only notes/store.py and tests/test_store.py, and to put them back "
        "tests/test_cli.py, notes/db.py and config.yml; touch nothing else"
    )


def test_the_back_instruction_names_only_as_many_files_as_fit_the_cap(tmp_path):
    root = project(tmp_path)
    opened(root)
    for n in range(40):
        write(root, f"other/a_rather_long_directory_name/file_number_{n:02d}.py", "X = 1\n")
    view = view_of(root)
    candidate, left = lane.back(view, load(root))
    assert left > 0 and len(candidate.fact.off) + left == 40
    body = instructions.template(candidate)
    assert len(body) <= instructions.INSTRUCTION_CHARS
    listed = [entry.path for entry in take(root).files]
    assert instructions.check(body, candidate, listed, load(root)).problem is None


def test_a_lane_instruction_waits_only_on_the_files_off_the_lane(tmp_path):
    """At delivery the hook's change check re-stamps what was stamped: for a
    lane instruction the files off the lane alone, since the task's own
    files change while the agent works."""
    root = project(tmp_path)
    opened(root)
    write(root, "notes/db.py", "X = 2\n")
    view = view_of(root)
    candidate, _ = lane.back(view, load(root))
    snapshot = take(root)
    listed = [entry.path for entry in snapshot.files]
    digest_of = lane.digester(root, snapshot)
    stored = instructions.Instruction(
        project=trust.key(root),
        id=candidate.id,
        kind="lane",
        phase=1,
        criterion=2,
        bounds=candidate.bounds,
        fact=candidate.fact,
        version=candidate.version,
        text=instructions.whole(instructions.template(candidate), candidate),
        template=True,
        stamps=instructions.stamps(candidate.fact.off, listed, digest_of),
        state="pending",
        at="2026-12-21T10:30:00Z",
    )
    write(root, "notes/store.py", "def save():\n    return 2\n")  # the task's own file
    snapshot = take(root)
    listed = [entry.path for entry in snapshot.files]
    assert instructions.drifted(stored, listed, lane.digester(root, snapshot), load(root), at="2026-12-21T10:40:00Z") is None
    write(root, "notes/db.py", "X = 3\n")
    snapshot = take(root)
    listed = [entry.path for entry in snapshot.files]
    why = instructions.drifted(stored, listed, lane.digester(root, snapshot), load(root), at="2026-12-21T10:40:00Z")
    assert why is not None and why.startswith("notes/db.py changed")
    assert instructions.delivery_words(stored).startswith("An instruction the user approved at a terminal (samt lane, ")


def test_the_lane_kind_is_in_the_closed_table_and_never_proposed_by_samt_next():
    assert instructions.KINDS[-1] == "lane"
    assert set(instructions.SCREEN_KINDS) == set(instructions.KINDS)
    source = Path(instructions.__file__).read_text(encoding="utf-8")
    candidates = source[source.index("def candidates(") : source.index("def _add(")]
    assert '"lane"' not in candidates


# --- history -----------------------------------------------------------------------------------


def test_history_says_each_lane_and_each_choice_and_its_json_holds_no_stamp(tmp_path):
    root = project(tmp_path)
    path, made = opened(root)
    lane.widen(root, path, made, ["docs/"], at="2026-12-21T10:05:00Z")
    lanes = [each for _, each in lane.read(root)[0]]
    lines = lane.history_lines(lanes)
    assert lines[1] == "lanes" and "1.2" in lines[2] and "(open)" in lines[2]
    assert lines[3].strip().startswith("widened ") and lines[3].endswith("docs")
    document = lane.history_json(lanes)
    assert document[0]["decisions"][0]["choice"] == "widen"
    assert "start" not in document[0] and "tests" not in document[0]
    json.dumps(document)


def test_the_lane_store_is_kept_as_long_as_the_next_store():
    assert lane.KEEP == instructions.KEEP


def test_a_stamp_for_a_gone_file_is_absent():
    view = LaneView(
        criterion=(1, 2), goal_line="x", goal_version="0" * 64, files=["a.py"], origin="owner", since="2026-12-21T10:00:00Z",
        limit=3, angle=1, tests=[lane.OffLane(path="t.py", kind="gone", then_tests=2)],
    )
    assert lane.stamps_now(view, lambda path: None) == {"t.py": baseline.ABSENT}


# --- the words, after a trial on a real project (2026-12-22) ---------------------------


def test_a_widened_file_that_lost_tests_is_not_called_off_the_lane(tmp_path):
    # `w` widened the lane to a test file that had lost tests: the loss
    # still counts (a lane licenses a change, never a loss), and the words
    # say what it is, never "1 file changed off the lane".
    root = project(tmp_path)
    path, made = opened(root)
    write(root, "tests/test_cli.py", "def test_cli():\n    pass\n")
    lane.widen(root, path, made, ["tests/test_cli.py"])
    view = view_of(root)
    assert view.angle == 1 and view.alert == "test"
    assert lane.count_line(view).startswith("lane 1.2: 1 test file lost tests since ")
    assert "changed off the lane" not in lane.count_line(view)
    assert lane.status_line(view) == "lane 1.2: 1 test file lost tests; limit 3"
    assert "off the lane" not in lane.alert_lines(view)[0]


def test_without_a_lost_test_the_words_are_as_before(tmp_path):
    root = project(tmp_path)
    opened(root)
    write(root, "notes/db.py", "X = 2\n")
    view = view_of(root)
    assert lane.count_line(view).startswith("lane 1.2: 1 file changed off the lane since ")
    assert lane.status_line(view) == "lane 1.2: 1 file off; limit 3"


BOLD_GOAL = GOAL.replace(
    "- `notes/store.py` defines `def save`: notes are saved to disk",
    "- **1.2** `notes/store.py` defines `def save`: notes are **saved** to disk",
)


def test_the_goal_line_says_its_number_once_and_no_markdown_stars(tmp_path):
    # Found 2026-12-22: a goal that numbers its own criteria in bold printed
    # `1.2 **1.2** ...` in samt lane and in the instruction sent back.
    root = project(tmp_path)
    (root / "FINAL_RESULT.md").write_bytes(BOLD_GOAL.encode("utf-8"))
    opened(root)
    write(root, "notes/db.py", "X = 2\n")
    view = view_of(root)
    # The store keeps the goal's words as written.
    assert view.goal_line.startswith("**1.2** ")
    assert "  goal line: 1.2 `notes/store.py` defines `def save`: notes are saved to disk" in lane.screen_lines(view)
    candidate, _ = lane.back(view, load(root), at="2026-12-21T10:30:00Z")
    body = instructions.template(candidate)
    assert body.startswith("Return to 1.2: `notes/store.py` defines `def save`: notes are saved to disk. ")
    assert "**" not in body
    listed = [entry.path for entry in take(root).files]
    assert instructions.check(body, candidate, listed, load(root)).problem is None


# --- moving the lane to the task the agent is on (2026-12-23) ----------------------------


TASKS = """\
# FINAL_RESULT -- shop

## Phase 1 -- Shop
- guard: `src/core.py` defines `class Item`: an item has a price
- `src/store.py` defines `def save` and `tests/test_store.py` exists: orders are saved
- `src/report.py` defines `def render` and `tests/test_report.py` exists: the report renders as HTML
- `src/report.py` defines `def total` and `src/tax.py` defines `def tax`: the report adds the tax
- TODO `src/later.py`
"""


def shop(tmp_path: Path, goal: str = TASKS, state: str = STATE) -> Path:
    root = tmp_path / "shop"
    root.mkdir(parents=True)
    (root / "FINAL_RESULT.md").write_bytes(goal.encode("utf-8"))
    (root / "PROJECT_STATE.md").write_bytes(state.encode("utf-8"))
    for path, text in {
        "src/core.py": "class Item:\n    pass\n",
        "src/store.py": "X = 1\n",
        "src/report.py": "X = 1\n",
        "tests/test_store.py": "def test_one():\n    pass\n\ndef test_two():\n    pass\n",
        "tests/test_old.py": "def test_a():\n    pass\n\ndef test_b():\n    pass\n",
    }.items():
        write(root, path, text)
        os.utime(root / path, (1, 1))
    return root


def shop_lane(root: Path) -> tuple[Path, lane.Lane]:
    return opened(root, ("src/store.py", "tests/test_store.py"))


def done(root: Path, *lines: str) -> None:
    text = STATE.replace("## Done\n", "## Done\n" + "".join(f"- {line}\n" for line in lines))
    write(root, "PROJECT_STATE.md", text)


def offered(root: Path) -> lane.Move | None:
    found = lane.current(root)
    assert found is not None
    return lane.belongs(view_of(root), found[1], load(root))


def do_move(root: Path) -> lane.Lane:
    path, made = lane.current(root)
    inputs, snapshot, view = load(root), take(root), view_of(root)
    digest_of = lane.digester(root, snapshot, made)
    to = lane.belongs(view, made, inputs)
    assert to is not None
    aside = lane.set_aside(view, lane.measure(root, lane.moved(made, to), snapshot, digest_of, inputs))
    return lane.move(root, path, made, to, lane.stamps_now(aside, digest_of), at="2026-12-23T10:00:00Z")


def test_the_lane_moves_to_the_one_criterion_that_names_every_file_and_its_start_stays(tmp_path):
    root = shop(tmp_path)
    _, before = shop_lane(root)
    write(root, "src/report.py", "def render():\n    pass\n")
    write(root, "tests/test_report.py", "def test_r():\n    pass\n")
    to = offered(root)
    assert to is not None and to.key == "1.3"
    assert set(to.paths) == {"src/report.py", "tests/test_report.py"}
    after = do_move(root)
    assert after.key == "1.3" and after.goal_line == load(root).phases[0].criteria[2]
    assert after.goal_version == baseline.version(after.goal_line)
    assert after.files == ("src/report.py", "tests/test_report.py")
    assert (after.start, after.tests, after.since, after.done) == (before.start, before.tests, before.since, before.done)
    assert lane.current(root)[1] == after
    assert view_of(root).angle == 0


def test_a_test_lost_before_the_move_still_alerts_after_it_wherever_it_is(tmp_path):
    # One in a file of neither task, one in a file of the task moved from.
    for path in ("tests/test_old.py", "tests/test_store.py"):
        root = shop(tmp_path / path.replace("/", "_"))
        shop_lane(root)
        write(root, path, "def test_a():\n    pass\n")
        assert offered(root) is None  # a loss alone is never a match
        write(root, "src/report.py", "X = 2\n")
        write(root, "src/tax.py", "X = 2\n")
        assert offered(root).paths == ("src/report.py", "src/tax.py")
        after = do_move(root)
        assert after.key == "1.4" and path not in after.ignored
        view = view_of(root)
        assert view.alert == "test" and [(each.path, each.kind) for each in view.tests] == [(path, "lost")]


def test_a_deleted_test_of_the_task_moved_from_still_alerts(tmp_path):
    root = shop(tmp_path)
    shop_lane(root)
    (root / "tests/test_store.py").unlink()
    write(root, "src/tax.py", "X = 2\n")
    assert do_move(root).key == "1.4"
    assert view_of(root).alert == "test"


def test_the_files_changed_for_the_task_moved_from_leave_the_count_until_they_change_again(tmp_path):
    root = shop(tmp_path)
    shop_lane(root)
    write(root, "src/store.py", "def save():\n    pass\n")
    write(root, "tests/test_store.py", "def test_one():\n    pass\n\ndef test_two():\n    assert True\n")
    write(root, "src/tax.py", "X = 2\n")
    after = do_move(root)
    assert set(after.ignored) == {"src/store.py", "tests/test_store.py"}
    assert view_of(root).angle == 0
    write(root, "src/store.py", "def save():\n    return 1\n")
    write(root, "tests/test_store.py", "def test_one():\n    pass\n")
    view = view_of(root)
    assert [each.path for each in view.outside] == ["src/store.py"] and view.alert == "test"


def test_a_test_file_whose_functions_cannot_be_counted_is_not_set_aside(tmp_path):
    root = shop(tmp_path)
    shop_lane(root)
    write(root, "tests/test_store.py", "def test_one(:\n")
    write(root, "src/tax.py", "X = 2\n")
    assert "tests/test_store.py" not in do_move(root).ignored
    assert [each.path for each in view_of(root).tests] == ["tests/test_store.py"]


@pytest.mark.parametrize(
    ("lines", "key"),
    [
        ((), None),
        (("1.4: the tax is added",), "1.4"),
        (("Finished 1.3.",), "1.3"),
        (("1.3 renders", "1.4 adds the tax"), None),
        (("release 1.3.1, item 11.4, 1.35 seconds, v1.4",), None),
        (("1.2 is saved",), None),
    ],
)
def test_two_criteria_that_match_need_a_new_done_line_naming_exactly_one(tmp_path, lines, key):
    root = shop(tmp_path)
    shop_lane(root)
    write(root, "src/report.py", "X = 2\n")
    done(root, *lines)
    to = offered(root)
    assert (to.key if to else None) == key


def test_a_done_line_from_before_the_lane_chooses_nothing_and_an_old_lane_knows_none(tmp_path):
    root = shop(tmp_path)
    done(root, "1.3 was started")
    path, made = shop_lane(root)
    assert made.done == (baseline.version("1.3 was started"),)
    write(root, "src/report.py", "X = 2\n")
    assert offered(root) is None
    done(root, "1.3 was started", "1.4 is in")
    assert offered(root).key == "1.4"
    lane.rewrite(root, path, made.model_copy(update={"done": None}))
    assert offered(root) is None


def test_a_done_line_alone_is_never_why_a_move_is_offered(tmp_path):
    root = shop(tmp_path)
    shop_lane(root)
    write(root, "setup.cfg", "x\n")
    done(root, "1.3 is done, setup.cfg is part of it")
    assert offered(root) is None


def test_a_partial_match_offers_nothing_and_says_who_names_each_file(tmp_path):
    root = shop(tmp_path)
    shop_lane(root)
    write(root, "src/report.py", "X = 2\n")
    write(root, "src/cache.py", "X = 2\n")
    view = view_of(root)
    assert offered(root) is None and view.angle == 2 and view.alert is None
    lines = lane.screen_lines(view, lane.named_by(view, load(root)))
    assert "    src/cache.py (added)   named by no other criterion" in lines
    assert "    src/report.py          named by 1.3 and 1.4" in lines


def test_a_guard_and_a_placeholder_are_never_offered(tmp_path):
    root = shop(tmp_path)
    shop_lane(root)
    write(root, "src/core.py", "class Item:\n    x = 1\n")
    view = view_of(root)
    assert offered(root) is None
    assert "    src/core.py, which guard 1.1 names" in lane.screen_lines(view, lane.named_by(view, load(root)))
    other = shop(tmp_path / "two")
    shop_lane(other)
    write(other, "src/later.py", "X = 1\n")
    assert offered(other) is None


def test_the_lanes_own_criterion_under_a_new_number_is_not_another_one(tmp_path):
    root = shop(tmp_path)
    path, made = opened(root, ("src/other.py",))
    write(root, "src/store.py", "X = 2\n")
    goal = TASKS.replace("- guard:", "- `src/new.py` exists: a line added above\n- guard:")
    (root / "FINAL_RESULT.md").write_bytes(goal.encode("utf-8"))
    view = view_of(root)
    assert lane.named_by(view, load(root))["src/store.py"] == ()


def test_two_moves_in_a_row_each_say_where_from_and_where_to(tmp_path):
    root = shop(tmp_path)
    shop_lane(root)
    write(root, "tests/test_report.py", "def test_r():\n    pass\n")
    do_move(root)
    write(root, "src/tax.py", "X = 2\n")
    after = do_move(root)
    assert [(each.from_key, each.to_key) for each in after.decisions] == [("1.2", "1.3"), ("1.3", "1.4")]
    lines = lane.history_lines([after])
    assert lines[3].strip().startswith("moved ") and lines[3].endswith(": 1.2 -> 1.3 (tests/test_report.py)")
    assert lines[4].endswith(": 1.3 -> 1.4 (src/tax.py)")
    assert lane.history_json([after])[0]["decisions"][1]["from_key"] == "1.3"
    assert any("1.3 -> 1.4" in line for line in lane.screen_lines(view_of(root)))


def test_a_lane_of_version_1_still_reads(tmp_path):
    root = shop(tmp_path)
    path, made = shop_lane(root)
    old = json.loads(made.model_dump_json())
    del old["done"]
    old["lane_version"] = 1
    payload = json.dumps(old).encode("utf-8")
    baseline.write_bytes(path, payload)
    baseline.write_bytes(path.with_suffix(lane.SEAL_SUFFIX), baseline.seal_document(trust.key(root), path.name, payload))
    entries, notes = lane.read(root)
    assert notes == [] and entries[0][1].done is None
    write(root, "src/tax.py", "X = 2\n")
    assert offered(root).key == "1.4"


def test_no_line_of_the_move_carries_a_verdict_word(tmp_path):
    root = shop(tmp_path)
    shop_lane(root)
    write(root, "src/tax.py", "X = 2\n")
    view, to = view_of(root), offered(root)
    said = " ".join([*lane.move_lines(view, to, ["src/store.py"]), lane.MOVE_QUESTION, lane.MOVED, lane.CAN_MOVE, lane.NAMED_BY, lane.NAMED_BY_NONE])
    for word in ("VERIFIED", "UNVERIFIED", "CONTRADICTED", "[met]", "NOT met", "BROKEN"):
        assert word not in said
