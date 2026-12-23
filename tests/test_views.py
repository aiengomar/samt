"""The distance view counts the report's tags and draws them; these tests check
that every count is a count of the report's own words, that the bar can never
lose a segment that exists, that a terminal too narrow for the bar keeps the
numbers, and that before a run nothing on the view reads as checked.

`views.distance` is pure, so this runs without a terminal: the planted sample
project judged from hand-written claims (test_watch's `judged`, no proposer
anywhere) and every golden project's pinned `--json` report.
"""

import re
from dataclasses import replace
from collections import Counter
import subprocess
import sys
from itertools import product
from pathlib import Path

import pytest

from samt import views as home_views
from samt.instructions import SCREEN_KINDS
from samt.loader import load
from samt.measure import GOLDENS
from samt.models import (
    Claim,
    ContainsEvidence,
    FileExistsEvidence,
    Inputs,
    Phase,
    ProjectState,
    Report,
    TestPassesEvidence,
    Verdict,
    guard,
)
from samt.tree import UNEXAMINED, Mark
from samt.verifier import joins, names
from samt.report import (
    failed_details,
    criteria_counts,
    header_lines,
    GUARD_BROKEN,
    GUARD_HOLDS,
    MET,
    NOT_MET,
    NOT_PROPOSED,
    NOT_RUN,
    PLACEHOLDER_TAG,
    goal_lines,
    phase_label,
    phase_lines,
    phase_title,
    tag,
)
from samt.report import summary_line as checks_line
from samt.views import (
    BLOCK_CELL,
    CELL,
    MAX_CELLS,
    STRIP_GLYPH,
    Fold,
    flat,
    fold_rows,
    outline,
    overall,
    overview,
    strip,
    subject_of,
    MIN_CELLS,
    NO_PROJECT,
    NAMES_NO_FILE,
    NO_RUN,
    SECTIONS,
    STATUS_WIDTH,
    UNEXAMINED_TAGS,
    Contradiction,
    Counts,
    DoneLine,
    Guards,
    guards_overall,
    Entry,
    Heading,
    section_of,
    bar,
    contradictions,
    done_lines,
    evidence_parts,
    gaps_of,
    highlight,
    rows_text,
    state,
    cells_for,
    distance,
    segments,
    text,
)
from test_proposer import sample_project
from test_watch import judged

VERDICT_WORD = re.compile(r"\b(CONTRADICTED|UNVERIFIED|VERIFIED)\b")

REPO = Path(__file__).resolve().parents[1]
GOLDEN = GOLDENS
EXPECTED = REPO / "tests" / "golden" / "expected"
GOLDEN_NAMES = sorted(path.stem for path in EXPECTED.glob("*.json"))


@pytest.fixture
def planted(tmp_path: Path) -> Path:
    root, _, _ = sample_project(tmp_path)
    return root


def golden(name: str) -> Report:
    return Report.model_validate_json(
        (EXPECTED / f"{name}.json").read_text(encoding="utf-8")
    )


# --- the counts are the report's tags ------------------------------------------------


@pytest.mark.parametrize("name", GOLDEN_NAMES)
def test_every_count_is_a_count_of_the_reports_tags(name: str):
    report = golden(name)
    for phase in report.phases:
        counts = Counts.of(phase)
        goal = [criterion for criterion in phase.criteria if not guard(criterion.text)]
        tags = [tag(criterion) for criterion in goal]
        assert counts.total == len(goal)
        assert counts.met == sum(1 for c in goal if c.met) == tags.count(MET)
        assert counts.not_met == tags.count(NOT_MET)
        assert counts.unexamined == sum(1 for t in tags if t in UNEXAMINED_TAGS)
        assert sum(count for _, count in counts.tags) == counts.unexamined
        assert all(word in UNEXAMINED_TAGS for word, _ in counts.tags)
        # Three buckets cover every tag the report can give a goal line: nothing falls between.
        assert all(t == MET or t == NOT_MET or t in UNEXAMINED_TAGS for t in tags)
        # A guard is in none of them: counted apart, by its own two tags.
        guards = Guards.of(phase)
        guard_tags = [tag(criterion) for criterion in phase.criteria if guard(criterion.text)]
        assert guards.total == len(guard_tags) == len(phase.criteria) - counts.total
        assert guards.hold == guard_tags.count(GUARD_HOLDS)
        assert guards.broken == guard_tags.count(GUARD_BROKEN)
        assert guards.unexamined == sum(1 for t in guard_tags if t in UNEXAMINED_TAGS)
        assert all(t in (GUARD_HOLDS, GUARD_BROKEN) or t in UNEXAMINED_TAGS for t in guard_tags)


@pytest.mark.parametrize("name", GOLDEN_NAMES)
def test_the_headers_criteria_line_and_the_distance_view_count_the_same_things(name: str):
    # One number, two places: the report's header and this module's goal bar.
    # `report.py` cannot import `views.py`, so each counts for itself, and
    # this is what keeps them from drifting apart.
    report = golden(name)
    counts = overall(report)
    assert criteria_counts(report) == (counts.met, counts.not_met, counts.unexamined, counts.total)
    [line] = [line for line in header_lines(report) if line.startswith("Criteria:")]
    assert line.startswith(f"Criteria: {counts.met} of {counts.total} met")
    assert (f"   {counts.not_met} not met" in line) is bool(counts.not_met)
    assert (f"   {counts.unexamined} unexamined" in line) is bool(counts.unexamined)


@pytest.mark.parametrize("name", GOLDEN_NAMES)
def test_the_label_and_the_counts_on_screen_are_the_reports(name: str):
    report = golden(name)
    lines = text(distance(report, None, 120))
    reached = report.current_phase is None
    for phase in report.phases:
        current = phase.number == report.current_phase
        label = phase_label(phase, current)
        heading = f"Phase {phase.number} -- {phase_title(phase)}"
        # The label per phase unless the goal is reached: then it is said once.
        assert (heading if reached else f"{heading}  [{label}]") in lines
        # The same label the report screen prints at the end of its heading.
        assert phase_lines(phase, current)[0].endswith(f"[{label}]")
        counts = Counts.of(phase)
        guards = Guards.of(phase)
        words = f"  met {counts.met}  not met {counts.not_met}  unexamined {counts.unexamined}"
        # A complete phase is folded to its heading; every other phase opens,
        # and so does a phase with a broken guard.
        at = lines.index(heading if reached else f"{heading}  [{label}]")
        if current or counts.not_met or counts.unexamined or guards.broken:
            assert lines[at + 1] == words
            # The guards, when there are any, on their own line under the phase: last.
            end = next((i for i in range(at + 1, len(lines)) if lines[i] == ""), len(lines))
            if guards.total:
                assert lines[end - 1] == f"  {guards.words()}"
            else:
                assert not any("guards:" in line for line in lines[at + 1 : end])
        else:
            assert at + 1 == len(lines) or lines[at + 1] == ""
    # The whole goal first: the overview's own bar and counts.
    total = overall(report)
    goal = f"met {total.met}  not met {total.not_met}  unexamined {total.unexamined}"
    if guards_overall(report).total:
        goal += f"   {guards_overall(report).words()}"
    (goal_line,) = [line for line in lines if line.startswith("[") and line.endswith(goal)]
    assert set(goal_line[1 : goal_line.index("]")]) <= set(BLOCK_CELL.values())
    if reached:
        # One phase is "1 phase", as the report's own header says it.
        noun = "phase" if len(report.phases) == 1 else "phases"
        assert lines.count(f"goal reached: all {len(report.phases)} {noun} complete") == 1
        assert not any("[complete]" in line for line in lines)
    assert not any(VERDICT_WORD.search(line) for line in lines)


def test_the_planted_lie_is_one_not_met_in_the_current_phase(planted: Path):
    run = judged(planted)
    lines = text(distance(run.report, run.inputs, 80))
    assert "Phase 1 -- Data model  [complete]" in lines
    assert "Phase 2 -- Report  [current]" in lines
    # The sample's phase 2: the lie (CONTRADICTED) and the gap (UNVERIFIED).
    assert lines[lines.index("Phase 2 -- Report  [current]") + 1] == "  met 0  not met 2  unexamined 0"
    # Phase 1 is complete: its heading and nothing under it.
    assert lines[lines.index("Phase 1 -- Data model  [complete]") + 1] == ""
    (drawn,) = [line for line in lines if line.startswith("  [")]
    assert drawn == "  [" + BLOCK_CELL["not_met"] * 40 + "]"
    # The golden planted project: one met beside the lie, two equal segments.
    lines = text(distance(golden("planted"), None, 80))
    assert "  met 1  not met 1  unexamined 0" in lines
    (drawn,) = [line for line in lines if line.startswith("  [")]
    assert drawn == "  [" + BLOCK_CELL["met"] * 20 + BLOCK_CELL["not_met"] * 20 + "]"


def test_the_unexamined_are_listed_by_the_reports_tag():
    report = golden("unverifiable")
    lines = text(distance(report, None, 80))
    assert "  unexamined: 1 [not run: pass --run-tests]" in lines
    (drawn,) = [line for line in lines if line.startswith("  [")]
    assert drawn == "  [" + BLOCK_CELL["met"] * 20 + BLOCK_CELL["unexamined"] * 20 + "]"


def test_a_claims_subject_is_its_symbol_else_its_path_else_its_command():
    contains = ContainsEvidence(type="contains", path="src/x.py", text="class Claim")
    exists = FileExistsEvidence(type="file_exists", path="src/x.py")
    command = TestPassesEvidence(type="test_passes", argv=("pytest", "-q"))

    def claim(*evidence):
        return Claim(statement="s", phase=1, criterion=1, evidence=list(evidence))

    assert subject_of(claim(exists, contains)) == "class Claim"
    assert subject_of(claim(exists)) == "src/x.py"
    assert subject_of(claim(command)) == "pytest -q"
    mark = Mark(Verdict.VERIFIED, (1, 2), "the full sentence", subject="class Claim")
    assert text([mark.short_parts()]) == ["VERIFIED  1.2  class Claim"]
    assert "sentence" not in text([mark.short_parts()])[0]


# --- the bar ---------------------------------------------------------------------------


def test_every_nonzero_segment_gets_a_cell_and_the_cells_sum_to_the_width():
    for met, not_met, unexamined in product(range(0, 7), repeat=3):
        counts = Counts(met=met, not_met=not_met, unexamined=unexamined)
        for cells in range(MIN_CELLS, MAX_CELLS + 1):
            drawn = segments(counts, cells)
            if counts.total == 0:
                assert drawn == (0, 0, 0)
                continue
            assert sum(drawn) == cells, (counts, cells, drawn)
            for value, width in zip((met, not_met, unexamined), drawn):
                assert (width >= 1) == (value >= 1), (counts, cells, drawn)
            # Proportion holds to within the one cell the floor may cost.
            for value, width in zip((met, not_met, unexamined), drawn):
                assert abs(width - value * cells / counts.total) <= 2, (counts, cells, drawn)


def test_the_bar_is_one_run_per_segment_in_its_kind():
    line = bar(Counts(met=3, not_met=1, unexamined=0), 12)
    assert line == (("[", "sep"), ("#########", "met"), ("xxx", "not_met"), ("]", "sep"))
    assert "".join(run for run, _ in line) == "[#########xxx]"


def test_the_bar_shrinks_with_the_window_and_the_counts_never_leave():
    report = golden("planted")
    assert cells_for(200) == MAX_CELLS
    assert cells_for(MAX_CELLS + 4) == MAX_CELLS
    assert cells_for(30) == 26
    assert cells_for(MIN_CELLS + 4) == MIN_CELLS
    assert cells_for(MIN_CELLS + 3) == 0
    met, not_met = BLOCK_CELL["met"], BLOCK_CELL["not_met"]
    wide = text(distance(report, None, 200))
    assert any(line == "  [" + met * 20 + not_met * 20 + "]" for line in wide)
    # The goal bar above it is the overview's picture with the counts beside it.
    total = overall(report)
    goal = f"met {total.met}  not met {total.not_met}  unexamined {total.unexamined}"
    (goal_line,) = [line for line in wide if line.startswith("[")]
    assert goal_line.endswith("]  " + goal) and len(goal_line) == 2 + MAX_CELLS + 2 + len(goal)
    narrow = text(distance(report, None, 30))
    (drawn,) = [line for line in narrow if line.startswith("  [")]
    assert len(drawn) == 2 + 26 + 2
    tiny = text(distance(report, None, 12))
    assert not any(line.startswith("  [") or line.startswith("[") for line in tiny)
    assert "  met 1  not met 1  unexamined 0" in tiny
    assert goal in tiny  # the goal's counts stand alone, the bar gone
    assert any("too narrow for a bar" in line for line in tiny)


def test_a_reached_goal_is_said_once_and_the_phases_fold_to_their_names():
    report = golden("complete")
    assert report.current_phase is None
    lines = text(distance(report, None, 80))
    assert lines[1] == "goal reached: all 2 phases complete"
    assert not any(line.startswith("  [") for line in lines)
    assert not any("[complete]" in line for line in lines)
    assert [line for line in lines if line.startswith("Phase ")] == [
        "Phase 1 -- Core",
        "Phase 2 -- Package",
    ]
    (goal,) = [line for line in lines if line.startswith("[")]
    assert goal.endswith("]  met 4  not met 0  unexamined 0") or goal.endswith("unexamined 0")


# --- before a run ----------------------------------------------------------------------


def test_before_a_run_the_goal_is_shown_with_no_count_and_no_label(planted: Path):
    lines = text(distance(None, load(planted), 80))
    assert lines[0] == NO_RUN
    assert "Phase 1 -- Data model" in lines and "Phase 2 -- Report" in lines
    assert "  1 criterion -- not checked yet" in lines
    assert "  2 criteria -- not checked yet" in lines
    assert not any("[" in line or "met" in line for line in lines)
    assert text(distance(None, None, 80)) == [NO_PROJECT]


def test_the_counts_parts_dim_a_zero_and_the_text_is_the_parts_joined():
    counts = Counts(met=2, not_met=0, unexamined=1)
    kinds = [kind for _, kind in counts.parts()]
    assert kinds == ["met", "sep", "note", "sep", "unexamined"]
    assert text([counts.parts()]) == ["met 2  not met 0  unexamined 1"]


# --- the boundary --------------------------------------------------------------------


def test_views_imports_neither_the_proposer_the_cli_nor_a_widget_library():
    script = (
        "import sys, samt.views; "
        "loaded = {name for name in sys.modules if name.startswith(('samt.', 'textual', 'watchdog', 'openai'))}; "
        "bad = loaded & {'samt.proposer', 'samt.snapshot', 'samt.cli', "
        "'samt.watch', 'samt.history', 'samt.chat', 'samt.server'} "
        "| {n for n in loaded if not n.startswith('samt.')}; "
        "assert not bad, sorted(bad)"
    )
    subprocess.run([sys.executable, "-c", script], check=True)


# --- the state view: Done lines beside the claims the verifier's join ties to them ----


def make_inputs(done: list[str], phases=None) -> Inputs:
    return Inputs(
        phases=phases or [Phase(title="Data model", criteria=["src/app/models.py exists"])],
        state=ProjectState(
            current_phase="Phase 2",
            done=done,
            structure_notes="",
            next_step="",
            protected_rules="",
        ),
    )


def golden_inputs(name: str) -> Inputs:
    return load(GOLDEN / name)


def derived_line_pairs(report: Report, done: list[str]) -> Counter:
    """(line index, verdict) straight from the report and the verifier's join:
    a CONTRADICTED on the line the report named, any other verdict on every
    line `joins` ties the claim to."""
    pairs: Counter = Counter()
    for phase in report.phases:
        for criterion in phase.criteria:
            for result in criterion.results:
                if result.verdict is Verdict.CONTRADICTED:
                    pairs[(done.index(result.contradicted_item), result.verdict)] += 1
                    continue
                for index, item in enumerate(done):
                    if names(item, result.claim):  # placement: every line naming one of its files
                        pairs[(index, result.verdict)] += 1
    return pairs


def shown_line_pairs(lines) -> Counter:
    pairs: Counter = Counter()
    for line in lines:
        for mark in line.marks:
            pairs[(line.index, mark.verdict)] += 1
    return pairs


@pytest.mark.parametrize("name", GOLDEN_NAMES)
def test_every_verdict_beside_a_done_line_is_one_the_join_ties_to_it(name: str):
    report, inputs = golden(name), golden_inputs(name)
    done = inputs.state.done
    lines = done_lines(done, report)
    assert [line.text for line in lines] == done
    assert shown_line_pairs(lines) == derived_line_pairs(report, done)
    for line in lines:
        # A tag and a verdict never share a line; the tag is why there is no verdict.
        if line.tag is not None:
            assert not line.marks
            assert not any(VERDICT_WORD.search(t) for t in text(line.right()))
        else:
            assert line.marks
    # The join agreement that makes the view honest: for every contradiction,
    # the first line `joins` ties the result to -- by a path a check failed
    # outright on, never by a path that passed or could not be looked at --
    # is the line the report accused.
    for result in report.contradictions:
        first = next(item for item in done if joins(item, result))
        assert first == result.contradicted_item


def test_the_join_agreement_holds_on_the_sample_too(planted: Path):
    run = judged(planted)
    done = run.inputs.state.done
    for result in run.report.contradictions:
        assert next(item for item in done if joins(item, result)) == result.contradicted_item
    assert shown_line_pairs(done_lines(done, run.report)) == derived_line_pairs(run.report, done)


def test_the_planted_lie_sits_beside_the_line_it_contradicts(planted: Path):
    run = judged(planted)
    (accused,) = [result.contradicted_item for result in run.report.contradictions]
    done = run.inputs.state.done
    header, items = state(run.report, run.inputs, run.inputs, opened=frozenset({("line", done.index(accused))}))
    lines = rows_text(header, items)
    # The summary: every count a count of the sections, then the one clause.
    assert lines[0] == (
        "2 Done lines: 1 CONTRADICTED, 0 UNVERIFIED, 1 VERIFIED, 0 unexamined, 0 names no file"
        " -- a claim beside a line is not a claim about the line"
    )
    # Worst first: the CONTRADICTED section, its one row opened — the status
    # cell, the glyph, the line as written, then the paths it names and one
    # short line per claim: the verdict, the criterion, the subject — never
    # the claim's sentence, and no detail lines (the `!` screen's).
    assert lines[1:3] == ["", "CONTRADICTED  1"]
    assert lines[3] == f"{'CONTRADICTED 1':<{STATUS_WIDTH}}▾ {accused}"
    assert lines[4] == "    names: src/app/report.py"
    (result,) = run.report.contradictions
    assert lines[5] == f"    CONTRADICTED  2.1  {subject_of(result.claim)}"
    assert result.claim.statement not in lines[5]
    assert lines[6:8] == ["", "VERIFIED  1"]
    assert lines[8] == f"{'VERIFIED 1':<{STATUS_WIDTH}}▸ {done[0]}"
    assert len(lines) == 9
    assert not any("confirmed" in line.lower() for line in lines)
    assert not any(line.startswith("      - ") for line in lines)
    # Closed, the row is its one line and shows no claim beneath it.
    header, items = state(run.report, run.inputs, run.inputs)
    closed = rows_text(header, items)
    assert closed[3] == f"{'CONTRADICTED 1':<{STATUS_WIDTH}}▸ {accused}"
    assert "names:" not in "\n".join(closed) and len(closed) == 7
    # The two explanatory sentences are gone after a run.
    assert not any("state:" in line or "not approval" in line for line in closed)


@pytest.mark.parametrize("name", GOLDEN_NAMES)
def test_the_sections_count_the_joins_words_and_sort_by_the_first_path(name: str):
    report, inputs = golden(name), golden_inputs(name)
    done = inputs.state.done
    lines = done_lines(done, report)
    everything = frozenset(("line", line.index) for line in lines) | frozenset(
        ("fold", line.index) for line in lines
    )
    header, items = state(report, inputs, inputs, fold=True, opened=everything)
    headings = [item for item in items if isinstance(item, Heading)]
    entries = [item for item in items if isinstance(item, Entry)]
    # Every Done line is one entry, under the heading of its section, in
    # `SECTIONS` order, and the headings' counts are counts of `section_of`.
    assert sorted(entry.line.index for entry in entries) == list(range(len(done)))
    present = [title for title in SECTIONS if any(section_of(line) == title for line in lines)]
    assert [heading.title for heading in headings] == present
    assert sum(heading.count for heading in headings) == len(done)
    current = None
    by_section: dict[str, list] = {}
    for item in items:
        if isinstance(item, Heading):
            current = item.title
            assert item.count == sum(1 for line in lines if section_of(line) == item.title)
        elif isinstance(item, Entry):
            assert item.section == current
            by_section.setdefault(current, []).append(item.line)
        else:
            assert isinstance(item, Fold) and item.tag == current
    # Within a section, rows sort by the first path the line names.
    for group in by_section.values():
        keys = [(line.names[0] if line.names else "", line.index) for line in group]
        assert keys == sorted(keys)
    # The summary line carries every count, zero or not, in the same order.
    summary = text(header)[0]
    for title in SECTIONS:
        count = sum(1 for line in lines if section_of(line) == title)
        word = title if title in {v.value for v in Verdict} else title.lower()
        assert f"{count} {word}" in summary
    assert summary.endswith("-- a claim beside a line is not a claim about the line")
    # The status cell is the worst verdict and how many claims carry it; a
    # line with no claim carries no verdict word anywhere on its row.
    for entry in entries:
        word, _ = entry.status()
        head = text([entry.head()])[0]
        assert head.startswith(word.ljust(STATUS_WIDTH))
        if entry.line.marks:
            worst = entry.line.marks[0].verdict
            assert word == f"{worst.value} {sum(1 for m in entry.line.marks if m.verdict is worst)}"
        else:
            assert not VERDICT_WORD.search(head.replace(entry.line.text, ""))
            assert not VERDICT_WORD.search("\n".join(text(entry.body())))
    # Every (line, verdict) pair the opened rows show is one `done_lines` gave
    # — the verifier's join, and nothing else.
    shown: Counter = Counter()
    for entry in entries:
        for line in entry.body():
            kind = line[0][1]
            if kind in {v.value for v in Verdict}:
                shown[(entry.line.index, Verdict(kind))] += 1
    assert shown == derived_line_pairs(report, done)


def test_a_line_naming_no_file_is_tagged_and_never_carries_a_verdict(planted: Path):
    run = judged(planted)
    inputs = make_inputs(["297 tests pass", "wrote the docs", *run.inputs.state.done])
    lines = done_lines(inputs.state.done, run.report)
    assert lines[0].names == () and lines[0].tag == NAMES_NO_FILE and not lines[0].marks
    assert lines[1].tag == NAMES_NO_FILE
    assert text(lines[0].right())[0] == NAMES_NO_FILE
    assert "can never contradict" in text(lines[0].right())[1]
    # The lie still lands on its own line, now the last.
    assert lines[3].marks and lines[3].marks[0].verdict is Verdict.CONTRADICTED


def test_a_line_no_claim_named_is_unexamined_never_blank(planted: Path):
    run = judged(planted)
    inputs = make_inputs(["docs/guide.md -- written", *run.inputs.state.done])
    (unexamined, *_) = done_lines(inputs.state.done, run.report)
    assert unexamined.names == ("docs/guide.md",)
    assert unexamined.tag == UNEXAMINED and not unexamined.marks
    right = text(unexamined.right())
    assert right[0] == UNEXAMINED and "not approval" in right[1]


def test_a_contradicted_claim_lands_only_on_the_line_the_report_accused(planted: Path):
    run = judged(planted)
    # Two lines name the lie's file; the verifier accused the first. The
    # second must not carry the accusation the report did not make.
    done = [*run.inputs.state.done, "src/app/report.py -- also mentioned here"]
    lines = done_lines(done, run.report)
    assert [m.verdict for m in lines[1].marks] == [Verdict.CONTRADICTED]
    assert lines[2].names == ("src/app/report.py",) and not lines[2].marks
    assert lines[2].tag == UNEXAMINED


def test_marks_beside_a_line_are_worst_first():
    line = DoneLine(
        index=0,
        text="x.py",
        names=("x.py",),
        marks=(
            Mark(Verdict.VERIFIED, (1, 1), "a"),
            Mark(Verdict.CONTRADICTED, (1, 2), "b", ("gone",)),
        ),
    )
    lines = done_lines(["x.py"], None)
    assert lines[0].marks == ()
    assert text(line.right())[0] == "claims: 1 CONTRADICTED, 1 VERIFIED"


def test_the_state_views_empty_states(planted: Path):
    header, rows = state(None, None, None)
    assert text(header) == [NO_PROJECT] and rows == []
    header, rows = state(None, None, make_inputs([]))
    lines = text(header)
    assert lines[0] == NO_RUN and rows == []
    assert lines[-1].startswith("Done is empty")
    header, rows = state(None, None, load(planted))
    assert text(header)[0] == NO_RUN
    assert all(text(right)[0] == UNEXAMINED for _, right in rows)
    assert not any(VERDICT_WORD.search(line) for line in rows_text(header, rows))


def test_the_state_view_says_when_the_done_section_changed_beneath_the_verdicts(planted: Path):
    run = judged(planted)
    now = make_inputs([*run.inputs.state.done, "one more line"])
    header, rows = state(run.report, run.inputs, now)
    assert any("changed since these verdicts (3 lines on disk now)" in line for line in text(header))
    assert sum(1 for item in rows if isinstance(item, Entry)) == 2  # the judged list, not the new one
    header, _ = state(run.report, run.inputs, run.inputs)
    assert not any("changed since" in line for line in text(header))


# --- the contradiction view: the line, the disk, the gap --------------------------------


def test_the_planted_contradiction_shows_the_gap_on_both_sides(planted: Path):
    run = judged(planted)
    header, rows = contradictions(run.report, run.inputs)
    assert text(header)[0].startswith("1 contradiction:")
    ((left, right),) = rows
    (accused,) = [result.contradicted_item for result in run.report.contradictions]
    assert text(left) == [
        "[2.1] PROJECT_STATE.md says done:",
        f"> {accused}",
        "names: src/app/report.py",
    ]
    assert ("src/app/report.py", "gap") in left[1]
    assert ("src/app/report.py", "gap") in left[2]
    assert text(right) == [
        "disk says:",
        "file src/app/report.py",
        "  - src/app/report.py does not exist",
        "src/app/report.py contains 'def render'",
        "  - src/app/report.py does not exist",
        "claim: src/app/report.py exists and defines def render",
    ]
    assert ("src/app/report.py", "gap") in right[1]
    assert ("src/app/report.py", "gap") in right[3]


@pytest.mark.parametrize("name", GOLDEN_NAMES)
def test_every_contradiction_row_is_the_reports_and_its_gap_is_the_joins(name: str):
    report, inputs = golden(name), golden_inputs(name)
    header, rows = contradictions(report, inputs)
    assert len(rows) == len(report.contradictions)
    for result, (left, right) in zip(report.contradictions, rows):
        assert text(left)[1] == f"> {result.contradicted_item}"
        gaps = gaps_of(result.contradicted_item, result)
        assert gaps and all(joins(gap, result) for gap in gaps)
        failed = [check.detail for check in result.checks if not check.ok]
        assert [line[4:] for line in text(right) if line.startswith("  - ")] == failed
    if not report.contradictions:
        lines = text(header)
        assert lines[0].startswith("no contradiction in this report")
        assert lines[1].startswith(f"of {len(inputs.state.done)} Done lines, ")


def test_the_contradiction_views_empty_states():
    header, rows = contradictions(None, None)
    assert text(header) == [NO_RUN] and rows == []
    report = golden("complete")
    header, rows = contradictions(report, make_inputs(["a.py -- done", "the tests pass"]))
    assert rows == []
    assert text(header)[1] == "of 2 Done lines, 1 name a file and could have been; 1 name no file and never can be"


def test_highlight_marks_every_occurrence_and_leaves_an_absent_token_plain():
    assert highlight("a.py then a.py again", ("a.py",)) == (
        ("a.py", "gap"),
        (" then ", "done"),
        ("a.py", "gap"),
        (" again", "done"),
    )
    assert highlight("src\\app\\x.py -- done", ("src/app/x.py",)) == (("src\\app\\x.py -- done", "done"),)
    assert highlight("", ()) == (("", "done"),)


def test_evidence_in_words_marks_the_path_the_join_matched():
    gaps = ("tests/test_core.py",)
    assert evidence_parts(FileExistsEvidence(type="file_exists", path="tests/test_core.py"), gaps) == (
        ("file ", "note"),
        ("tests/test_core.py", "gap"),
    )
    assert evidence_parts(ContainsEvidence(type="contains", path="src/x.py", text="def f"), gaps) == (
        ("src/x.py", "statement"),
        (" contains ", "note"),
        ("'def f'", "statement"),
    )
    command = TestPassesEvidence(type="test_passes", argv=("pytest", "-q", "tests/test_core.py"))
    assert evidence_parts(command, gaps) == (
        ("command ", "note"),
        ("pytest", "statement"),
        (" ", "sep"),
        ("-q", "statement"),
        (" ", "sep"),
        ("tests/test_core.py", "gap"),
    )


def test_rows_text_stacks_left_above_right():
    header = [(("h", "note"),)]
    rows = [(((("l1", "done"),), (("l2", "note"),)), ((("r1", "note"),),))]
    assert rows_text(header, rows) == ["h", "", "l1", "l2", "    r1"]


# --- the overview above the report: the phase strip and the goal-wide bar -----------


@pytest.mark.parametrize("name", GOLDEN_NAMES)
def test_the_overall_counts_are_the_sum_of_every_phases_tags(name: str):
    report = golden(name)
    counts = overall(report)
    tags = [
        tag(criterion)
        for phase in report.phases
        for criterion in phase.criteria
        if not guard(criterion.text)
    ]
    assert counts.total == len(tags)
    total = guards_overall(report)
    summed_guards = Guards()
    for phase in report.phases:
        summed_guards = summed_guards + Guards.of(phase)
    assert total == summed_guards
    assert total.total + counts.total == sum(len(phase.criteria) for phase in report.phases)
    assert counts.met == tags.count(MET)
    assert counts.not_met == tags.count(NOT_MET)
    assert counts.unexamined == sum(1 for t in tags if t in UNEXAMINED_TAGS)
    assert counts.tags == tuple((w, tags.count(w)) for w in UNEXAMINED_TAGS if tags.count(w))
    summed = Counts()
    for phase in report.phases:
        summed = summed + Counts.of(phase)
    assert summed == counts


@pytest.mark.parametrize("name", GOLDEN_NAMES)
def test_the_overview_lines_are_the_reports_labels_and_the_bar_its_tags(name: str):
    report = golden(name)
    runs = [part for part in strip(report) if part[1] != "sep"]
    assert len(runs) == len(report.phases)
    for phase, (word, kind) in zip(report.phases, runs):
        label = phase_label(phase, phase.number == report.current_phase)
        assert kind == label and word == f"{STRIP_GLYPH[label]} {phase.number}"
    lines = text(overview(report, None, 120))
    assert len(lines) == len(report.phases) + 1
    for phase, line in zip(report.phases, lines):
        label = phase_label(phase, phase.number == report.current_phase)
        assert line == f"{STRIP_GLYPH[label]} {phase.number}  {phase_title(phase)}"
    counts = overall(report)
    words = f"met {counts.met}  not met {counts.not_met}  unexamined {counts.unexamined}"
    if guards_overall(report).total:
        words += f"   {guards_overall(report).words()}"
    last = lines[-1]
    assert last.startswith("[") and last.endswith("]  " + words)
    drawn = last[: last.index("]") + 1]
    assert len(drawn) == 2 + cells_for(120 - len(words) - 2)
    assert set(drawn[1:-1]) <= set(BLOCK_CELL.values())
    compact = text(overview(report, None, 120, compact=True))
    assert compact == ["".join(run for run, _ in strip(report)), last]
    assert not any(VERDICT_WORD.search(line) for line in lines + compact)
    assert "%" not in "\n".join(lines)


def test_the_overview_before_a_run_says_not_checked_and_a_narrow_one_keeps_the_counts(
    planted: Path,
):
    assert overview(None, None, 80) == []
    inputs = load(planted)
    assert text(overview(None, inputs, 80)) == [
        "  1  Data model   not checked",
        "  2  Report   not checked",
    ]
    assert text(overview(None, inputs, 80, compact=True)) == ["1  2   not checked"]
    run = judged(planted)
    narrow = text(overview(run.report, run.inputs, 20))
    assert narrow == ["✓ 1  Data model", "▸ 2  Report", "met 1  not met 2  unexamined 0"]


# --- the outline behind the report body ---------------------------------------------


@pytest.mark.parametrize("name", GOLDEN_NAMES)
def test_the_outline_is_the_reports_lines_nested_and_only_the_current_phase_open(name: str):
    report = golden(name)
    nodes = outline(report, None)
    expected: list[str] = []
    for phase in report.phases:
        if expected:
            expected.append("")
        expected.extend(phase_lines(phase, phase.number == report.current_phase, once=True))
    assert flat(nodes) == expected
    for node, phase in zip(nodes, report.phases):
        assert node.key == ("phase", phase.number)
        assert node.open is (phase.number == report.current_phase)
        assert len(node.children) == len(phase.criteria)
        for c, (child, criterion) in enumerate(zip(node.children, phase.criteria), start=1):
            assert child.key == ("criterion", phase.number, c) and child.open
            assert len(child.children) == len(criterion.results)
            for k, (claim, result) in enumerate(zip(child.children, criterion.results)):
                assert claim.key == ("claim", phase.number, c, k)
                assert len(claim.children) == len(failed_details(result))
    assert sum(1 for node in nodes if node.open) == (0 if report.current_phase is None else 1)


def test_the_outline_before_a_run_is_the_goal_with_every_phase_open(planted: Path):
    inputs = load(planted)
    nodes = outline(None, inputs)
    assert flat(nodes) == goal_lines(inputs.phases)
    assert all(node.open for node in nodes)
    assert [child.key for child in nodes[1].children] == [("criterion", 2, 1), ("criterion", 2, 2)]
    assert outline(None, None) == []


# --- the folds on the state screen -------------------------------------------------


def test_fold_rows_folds_a_long_run_of_the_same_tag_after_its_first_line():
    def unexamined(i: int) -> DoneLine:
        return DoneLine(i, f"line {i} src/x{i}.py", (f"src/x{i}.py",))

    def no_file(i: int) -> DoneLine:
        return DoneLine(i, f"line {i}", ())

    mark = Mark(Verdict.VERIFIED, (1, 1), "s")
    claimed = DoneLine(4, "line 4 src/y.py", ("src/y.py",), (mark,))
    lines = [unexamined(0), unexamined(1), unexamined(2), unexamined(3), claimed]
    lines += [no_file(5), no_file(6), unexamined(7), unexamined(8), unexamined(9)]
    folded = fold_rows(lines)
    assert [type(entry).__name__ for entry in folded] == [
        "DoneLine", "Fold", "DoneLine", "DoneLine", "DoneLine", "DoneLine", "Fold",
    ]
    first = folded[1]
    assert isinstance(first, Fold) and first.tag == "unexamined"
    assert [line.index for line in first.lines] == [1, 2, 3]
    assert first.label() == "▸ 3 more unexamined lines"
    assert first.label(open=True) == "▾ 3 unexamined lines"
    last = folded[-1]
    assert isinstance(last, Fold) and [line.index for line in last.lines] == [8, 9]
    # A run shorter than FOLD_FROM stays as it is; a claimed line is never folded.
    assert fold_rows(lines[:2]) == lines[:2] and fold_rows([]) == []
    assert all(not line.marks for entry in folded if isinstance(entry, Fold) for line in entry.lines)
    assert rows_text([], [first]) == ["", first.label()]


def test_counts_add_merges_the_tags_in_order():
    a = Counts(met=1, not_met=0, unexamined=2, tags=((NOT_PROPOSED, 1), (PLACEHOLDER_TAG, 1)))
    b = Counts(met=0, not_met=2, unexamined=1, tags=((NOT_RUN, 1),))
    total = a + b
    assert (total.met, total.not_met, total.unexamined) == (1, 2, 3)
    assert total.tags == ((NOT_RUN, 1), (NOT_PROPOSED, 1), (PLACEHOLDER_TAG, 1))


# --- Home: where the project stands, Start here, and "Needs you" ------------------


AGENTS = home_views.Agents(
    moment="2026-10-27 18:40",
    standing="complete; 2 kept",
    opinions=(
        home_views.Opinion("drift", "app/telemetry.py", "sends the report to a server"),
        home_views.Opinion("not-as-claimed", "1.1", "the check returns True", note="on an older goal: 1.1 was reworded"),
    ),
)


def with_principles(inputs: Inputs) -> Inputs:
    return inputs.model_copy(update={"principles": ["The tool works offline", "Every report names its file"]})


def test_a_folder_with_no_goal_says_so_and_offers_the_first_steps():
    facts = home_views.Facts(None, None, missing=("FINAL_RESULT.md", "PROJECT_STATE.md"))
    words, status, items = home_views.home(facts)
    assert words[0].startswith("This folder has no goal yet. samt compares a project with a goal you write")
    assert status == [] and home_views.needs_you(facts) == []
    rows = [item for item in items if isinstance(item, home_views.Todo)]
    assert [item.words for item in items if isinstance(item, home_views.Title)] == ["Start here"]
    assert [row.number for row in rows] == ["1", "2", "3"]
    assert rows[0].words == "create the two files (free; nothing that exists is changed)"
    assert rows[1].words.startswith("describe what you are building; samt drafts the goal (paid;")
    assert rows[2].words == "choose where model calls go and store the key (free)"
    # The first two start their commands here; setup's opens Settings on its
    # tab. What Enter does is on the right, in one form (item 14).
    assert [(row.does, row.opens, row.runs) for row in rows] == [
        ("create them", None, "init"),
        ("start it", None, "draft"),
        ("open Settings", "setup", None),
    ]
    assert rows[1].more == ("creates the two files first (free; nothing that exists is changed)",)
    one = home_views.Facts(None, None, missing=("PROJECT_STATE.md",))
    assert home_views.no_goal_words(one.missing)[0].startswith("This folder has a goal but no PROJECT_STATE.md yet.")
    assert home_views.start_here(one)[0].words == "create PROJECT_STATE.md (free; nothing that exists is changed)"


def test_first_open_shows_the_goal_its_principles_and_starts_with_the_check(planted: Path):
    inputs = with_principles(load(planted))
    facts = home_views.Facts(inputs, None, price=NO_MODEL_CALL_PRICE, mode="manual: nothing on save")
    status = home_views.home_status(facts)
    assert [label for label, _ in status] == ["Goal", "Principles", "Checks", "Agents", "State file", "Mode"]
    assert dict(status)["Goal"] == ("2 phases, 3 criteria",)
    assert dict(status)["Principles"] == ("The tool works offline", "Every report names its file")
    assert dict(status)["Checks"] == ("not checked yet",)
    assert dict(status)["Agents"] == (home_views.NEVER_RUN,)
    assert dict(status)["State file"] == ("PROJECT_STATE.md in step with the disk",)
    assert dict(status)["Mode"] == ("manual: nothing on save",)
    # Set up with a goal of its own: the check and the agents fold into the
    # *Next step* row (item 2 of the plan), the check first.
    assert home_views.start_here(facts) == []
    step = home_views.next_step(facts)
    assert (step.words, step.press(), step.runs) == (
        f"Check where the project stands ({NO_MODEL_CALL_PRICE})",
        "Press shift+c or Enter to check.",
        home_views.CHECK_RUNS,
    )
    # Not set up: Start here as before.
    rows = home_views.start_here(replace(facts, set_up=False))[1:]
    assert [(row.number, row.press(), row.words) for row in rows] == [
        ("2", "Press shift+c or Enter to check.", f"check the project against the goal ({NO_MODEL_CALL_PRICE})"),
        ("3", "Press Enter to open Agents.", "the agents read the code against the goal (paid; asks first)"),
    ]
    # The check row is the key's own row: Enter on it checks, opening nothing. The
    # agents' row opens their pane, whose own line runs them (step 8), and
    # starts nothing; it no longer names a command to type in a terminal.
    assert rows[0].opens is None and rows[1].opens == "agents" and rows[1].runs is None
    # Once the guide set the folder up in this window, and until the first
    # check: Home's *Next*, the first message among it, and no row repeating
    # it (the plan, screen 5).
    guided = replace(facts, guided=True)
    assert guided.fresh and home_views.start_here(guided) == []
    words, status, _ = home_views.home(guided)
    # Three lines under one heading, and no rows under them: the status line says the setup once.
    assert words[:3] == [home_views.SET_UP_DONE, "", f"  1  {home_views.START_AGENT}"]
    assert [line[:4] for line in words if line[2:3].isdigit()] == ["  1 ", "  2 ", "  3 "]
    assert words[5].startswith("  3  Press shift+c to see where it stands (") and status == []
    titled = home_views.next_words(replace(guided, agent="claude", agent_title="Claude Code"))
    assert titled[2] == "  1  Start Claude Code here: claude"
    # Not set up: the guide's row first, which opens the guide again.
    rows = home_views.start_here(replace(facts, set_up=False))
    assert [row.does for row in rows] == ["set it up", "check", "open Agents"]
    assert rows[0].words == home_views.SET_UP_FOLDER_WORDS and rows[0].runs == "guide"
    assert home_views.needs_you(facts) == []
    # No principles: said, never a blank.
    assert dict(home_views.home_status(home_views.Facts(load(planted), None)))["Principles"] == ("none",)


def test_start_here_offers_setup_first_and_the_draft_over_a_scaffold(planted: Path):
    inputs = load(planted)
    rows = home_views.start_here(home_views.Facts(inputs, None, set_up=False, scaffold=True, agents=AGENTS))
    assert [row.words.split(";")[0].split(" (")[0] for row in rows] == [
        home_views.SET_UP_FOLDER_WORDS,
        "describe what you are building",
        "check the project against the goal",
    ]
    assert [row.number for row in rows] == ["1", "2", "3"]
    # The agents ran here, so they are not offered as a first step.
    assert not any(row.opens == "agents" for row in rows)


def test_before_the_first_check_a_run_on_record_is_labelled_as_issued_then(planted: Path):
    line = "The checks: 1 Done line contradicted (2.1); phase 2 of 2"
    facts = home_views.Facts(load(planted), None, on_record=("2026-10-27 18:31", line), moved="3 commits since the last full run (a1b2c3d)")
    assert dict(home_views.home_status(facts))["Checks"] == (
        "on record, 2026-10-27 18:31 (issued then, against the disk as it was then)",
        line,
        "3 commits since the last full run (a1b2c3d)",
    )
    # The check is still the step: the recorded run is display, never this
    # session's (since item 2 of the plan, the *Next step*
    # row, where Start here's check row stood).
    assert home_views.next_step(facts).runs == home_views.CHECK_RUNS


@pytest.mark.parametrize("name", GOLDEN_NAMES)
def test_needs_you_over_every_golden_lists_the_reports_problems_and_no_opinion_among_them(name: str):
    report = golden(name)
    inputs = load(GOLDEN / name)
    facts = home_views.Facts(inputs, report, agents=AGENTS, checked="checked 14:02:11")
    groups = home_views.needs_you(facts)
    titles = [title for title, _ in groups]
    assert titles == [title for title in (home_views.FROM_THE_CHECKS, home_views.FROM_THE_AGENTS) if title in titles]
    checks = dict(groups).get(home_views.FROM_THE_CHECKS, [])
    # Each Done line contradicted, in the report's order, then each guard broken.
    items = list(dict.fromkeys(result.contradicted_item for result in report.contradictions))
    broken = [
        f"{phase.number}.{criterion.number}"
        for phase in report.phases
        for criterion in phase.criteria
        if tag(criterion) == GUARD_BROKEN
    ]
    assert [row.more for row in checks[: len(items)]] == [(f"> {item}",) for item in items]
    assert [row.number for row in checks[len(items):]] == broken
    assert len(checks) == len(items) + len(broken)
    assert {row.opens for row in checks[: len(items)]} <= {"contradictions"}
    # No agent's finding in the checks' group; no verdict word in the agents'.
    opinions = {opinion.concern for opinion in AGENTS.opinions}
    assert not any(concern in line for row in checks for line in row.lines() for concern in opinions)
    agents = dict(groups)[home_views.FROM_THE_AGENTS]
    assert [row.number for row in agents] == ["drift", "not-as-claimed"]
    assert not any(VERDICT_WORD.search(line) for row in agents for line in row.lines())
    assert agents[1].more == ("(on an older goal: 1.1 was reworded)",)
    # The checks' status line is the report's own summary line.
    assert dict(home_views.home_status(facts))["Checks"] == (checks_line(report), "checked 14:02:11")
    # After a check, nothing to start: "Needs you" says what is next.
    assert home_views.start_here(facts) == []


def test_after_runs_the_groups_come_in_order_and_yours_names_what_to_type(planted: Path):
    run = judged(planted)
    inputs = with_principles(run.inputs)
    named = (home_views.Named("next-step", 2, "next step, 2.1"), home_views.Named("next-step", 2, "next step, 2.2"))
    facts = home_views.Facts(inputs, run.report, agents=AGENTS, behind=True, named=named)
    status = home_views.home_status(facts)
    assert [label for label, _ in status] == ["Goal", "Checks", "Agents", "State file", "Mode"]
    assert dict(status)["Goal"] == ("2 phases, 3 criteria; 2 principles",)
    assert dict(status)["Agents"] == ("2026-10-27 18:40: complete; 2 kept (the agents' opinions)",)
    assert [title for title, _ in home_views.needs_you(facts)] == [
        "From the checks",
        "From the agents (opinions, never a verdict)",
        "Yours to do",
    ]
    yours = dict(home_views.needs_you(facts))["Yours to do"]
    # The state file's row starts `samt sync --write` in the window; the
    # instructions' row opens Next.
    assert [(row.words, row.does, row.opens, row.runs) for row in yours] == [
        (
            "PROJECT_STATE.md is behind the disk: sync rewrites the part samt keeps (free)",
            "sync it",
            None,
            "sync",
        ),
        (
            "samt can write 2 instructions for your coding agent: 2 next steps in phase 2, the current phase",
            "open Next",
            "next",
            None,
        ),
    ]
    lines = home_views.home_text(facts)
    at = lines.index("Needs you")
    assert lines[at - 1] == "" and lines[at + 1] == "  From the checks"
    assert lines[at + 2] == "2.1  a Done line the disk disproves"
    assert lines[at + 3].startswith("    > src/app/report.py")


def test_a_guard_that_broke_is_in_the_checks_group_under_its_number():
    rows = home_views.from_the_checks(golden("guarded"))
    broken = [row for row in rows if row.words == home_views.BROKEN_WORDS]
    assert [(row.number, row.more, row.opens) for row in broken] == [
        ("1.2", ("guard: `notes/export.py` exists: notes export to a CSV file",), "report")
    ]


def test_the_next_pane_before_anything_is_stored_names_what_samt_next_could_write():
    from samt.views import NEXT_ABOUT, NEXT_NONE_STORED, NEXT_RUN_WORDS, NEXT_UNCHECKED, NextStore, next_pane, next_rows

    one = (home_views.Named("contradicted", 2, "a Done line the disk disproves, 2.1"),)
    # The line Enter starts it on is the pane's row, a list of its own (item 7).
    assert next_pane(NextStore(), one, True) == [
        NEXT_ABOUT, "", "samt can name 1 instruction now: a Done line the disk disproves, 2.1", NEXT_NONE_STORED
    ]
    assert [(row.words, row.does, row.runs) for row in next_rows()] == [(NEXT_RUN_WORDS, "start it", home_views.NEXT_RUNS)]
    # More than one: what they are by kind (item 11), then each.
    two = (*one, home_views.Named("next-step", 2, "next step, 2.2"))
    assert next_pane(NextStore(), two, True)[2:5] == [
        "samt can name 2 instructions now: 1 Done line the disk disproves, 1 next step in phase 2",
        "  a Done line the disk disproves, 2.1",
        "  next step, 2.2",
    ]
    # A later phase with a criterion not met: said once, under them.
    assert next_pane(NextStore(), two, True, later=True)[5] == home_views.LATER_WAIT
    # Checked and nothing to name; and before any check, in the session or on
    # record: samt next names them from the check it runs first.
    assert next_pane(NextStore(), (), True)[2] == "samt can name 0 instructions now"
    assert next_pane(NextStore(), (), False)[2] == NEXT_UNCHECKED
    # A note for a file the store skipped is said, never dropped.
    assert "x is not an instruction samt can confirm it wrote; skipped" in next_pane(
        NextStore(notes=("x is not an instruction samt can confirm it wrote; skipped",)), (), True
    )


def test_the_next_pane_after_runs_lists_the_store_by_state_and_counts_the_deleted():
    from samt.views import NEXT_ABOUT, KeptInstruction, NextStore, next_pane

    store = NextStore(
        (
            KeptInstruction("delivered", "1.1", "next step", "2026-10-27 18:31", changed="2026-10-27 19:02"),
            KeptInstruction("pending", "2.1", "a Done line the disk disproves", "2026-10-28 14:09"),
            KeptInstruction("deleted", "2.2", "next step", "2026-10-28 14:10"),
            KeptInstruction(
                "cancelled", "2.2", "next step", "2026-10-27 18:40", changed="2026-10-27 18:55",
                reason="README.md changed between approval (2026-10-27 18:40Z) and the stop (18:55Z)",
            ),
        )
    )
    assert next_pane(store, (), True) == [
        NEXT_ABOUT,
        "",
        "approved, waiting for your coding agent's next stop",
        "  2.1  a Done line the disk disproves  approved 2026-10-28 14:09",
        "delivered to your coding agent",
        "  1.1  next step                       delivered 2026-10-27 19:02",
        "cancelled before delivery and returned to you: a file or its criterion changed",
        "  2.2  next step                       cancelled 2026-10-27 18:55",
        "       README.md changed between approval (2026-10-27 18:40Z) and the stop (18:55Z)",
        "deleted: 1 (not proposed again while its fact stands)",
        "",
        "samt can name 0 more instructions now",
    ]
    # Only deleted ones: none approved, none delivered, and the count.
    only = NextStore((KeptInstruction("deleted", "2.2", "next step", "2026-10-28 14:10"),))
    assert next_pane(only, (home_views.Named("next-step", 2, "next step, 2.1"),), True)[2:] == [
        "none approved, none delivered",
        "deleted: 1 (not proposed again while its fact stands)",
        "",
        "samt can name 1 more instruction now: next step, 2.1",
    ]
    # Display: no verdict word on the pane, and the screen rules' words.
    from samt.screen import banned

    assert not any(VERDICT_WORD.search(line) for line in next_pane(store, (), True))
    for words in (home_views.NEXT_ABOUT, home_views.NEXT_RUN_WORDS, home_views.NEXT_UNCHECKED, *(h for _, h, _ in home_views.NEXT_GROUPS)):
        assert not banned(words), words


def test_the_problems_have_samt_nexts_names():
    # One problem, one name, on every screen.
    assert home_views.CONTRADICTED_WORDS == SCREEN_KINDS["contradicted"]
    assert home_views.BROKEN_WORDS == SCREEN_KINDS["guard-broken"]


NO_MODEL_CALL_PRICE = "no model call"


def test_the_draft_row_is_there_while_the_goal_is_missing_or_still_the_scaffold(planted: Path):
    inputs = load(planted)
    draft = home_views.DRAFT_WORDS
    wording = lambda facts: [row.words for row in home_views.start_here(facts)]  # noqa: E731
    # Missing, or the scaffold: there.
    assert draft in wording(home_views.Facts(None, None, missing=("FINAL_RESULT.md",)))
    assert draft in wording(home_views.Facts(None, None, missing=("PROJECT_STATE.md",), scaffold=True))
    assert draft in wording(home_views.Facts(inputs, None, scaffold=True, agents=AGENTS))
    # A goal a person wrote, beside no state file or a state file: not there,
    # as `samt init --write --draft` refuses it.
    assert draft not in wording(home_views.Facts(None, None, missing=("PROJECT_STATE.md",)))
    assert draft not in wording(home_views.Facts(inputs, None, agents=AGENTS))
    # A check on the scaffold leaves it there: it is still the way to a goal.
    report = judged(planted).report
    assert wording(home_views.Facts(inputs, report, scaffold=True, agents=AGENTS)) == [draft]
    assert wording(home_views.Facts(inputs, report, agents=AGENTS)) == []


def test_a_draft_row_without_a_key_says_why_on_its_own_line_and_goes_to_what_it_needs(planted: Path):
    for facts in (
        home_views.Facts(None, None, missing=("FINAL_RESULT.md", "PROJECT_STATE.md"), keyed=False),
        home_views.Facts(load(planted), None, scaffold=True, keyed=False),
    ):
        [row] = [row for row in home_views.start_here(facts) if row.words == home_views.DRAFT_WORDS]
        assert row.more == (home_views.NEEDS_KEY,) == ("needs a key: choose where model calls go first",)
        assert (row.runs, row.opens, row.does) == (None, "setup", "open Settings")
        assert home_views.NEEDS_KEY in home_views.home_text(facts)[-5:] or any(home_views.NEEDS_KEY in line for line in home_views.home_text(facts))


def test_the_state_file_alone_missing_beside_a_scaffold_names_that_file():
    facts = home_views.Facts(None, None, missing=("PROJECT_STATE.md",), scaffold=True)
    [create, draft, setup] = home_views.start_here(facts)
    assert create.words == "create PROJECT_STATE.md (free; nothing that exists is changed)"
    assert draft.more == ("creates PROJECT_STATE.md first (free; nothing that exists is changed)",)
    assert setup.opens == "setup"


def test_the_note_is_a_row_of_yours_to_do_once_both_files_are_here(planted: Path):
    inputs = load(planted)
    none = home_views.yours_to_do(home_views.Facts(inputs, None))
    assert none == []  # nothing wanted
    [any_file] = home_views.yours_to_do(home_views.Facts(inputs, None, no_note=()))
    assert (any_file.words, any_file.runs, any_file.does) == (home_views.NOTE_ANY_WORDS, "note", "add it")
    [two] = home_views.yours_to_do(home_views.Facts(inputs, None, no_note=("CLAUDE.md", "AGENTS.md")))
    assert two.words == "CLAUDE.md, AGENTS.md have no note for your coding agent: samt adds one (free; asks first)"
    # A folder with no goal: Home's first steps, and the note is inside init's flow.
    assert home_views.needs_you(home_views.Facts(None, None, missing=("FINAL_RESULT.md",), no_note=())) == []


def test_the_hooks_tab_s_rows_start_the_install_and_the_removal():
    rows = home_views.hooks_rows()
    assert [(row.does, row.words, row.runs) for row in rows] == [
        ("choose the coding agents", home_views.HOOKS_INSTALL_WORDS, "hooks-install"),
        ("start it", home_views.HOOKS_REMOVE_WORDS, "hooks-remove"),
    ]
    # Each says it is free and that it asks before it writes.
    assert all("free" in row.words and "then asks" in row.words for row in rows)


def test_the_agents_list_is_a_box_a_title_and_whether_it_is_found_here_in_one_column():
    choices = (("claude", "Claude Code", True), ("copilot", "GitHub Copilot CLI", False))
    assert home_views.agent_lines(choices, ("copilot",)) == [
        "[ ] Claude Code          found here",
        "[x] GitHub Copilot CLI   not found here",
    ]


def test_the_report_tab_s_rows_are_the_check_priced_and_the_investigator_which_enter_starts():
    """Step 10 of the plan: under the outline, `shift+c`
    priced as everywhere -- Enter does not start it, the key does, as on
    Home -- and the investigator's row, which Enter starts and which asks
    first. On a goal code checks end to end `--deep` changes nothing, and
    the row says so with the check's price."""
    check, deep = home_views.report_rows("1 model call", None)
    assert (check.press(), check.words, check.runs, check.opens) == (
        "Press shift+c or Enter to check.", "check (1 model call)", home_views.CHECK_RUNS, None
    )
    assert (deep.press(), deep.words, deep.runs) == ("Press Enter to start it.", home_views.INVESTIGATOR_WORDS, "investigate")
    assert "paid" in deep.words and "asks first" in deep.words and len(deep.words) <= 61
    _, free = home_views.report_rows("no model call", False)
    assert free.runs == "investigate" and free.words.endswith("(no model call here)") and "paid" not in free.words
    assert home_views.report_rows("1 model call", True)[1].words == home_views.INVESTIGATOR_WORDS
    # The probe's words on the Health tab: its price and that it asks first.
    assert "1 model call" in home_views.PROBE_WORDS and "no project content" in home_views.PROBE_WORDS
    assert "asks `Run it? [y/N]` first" in home_views.PROBE_WORDS


def test_every_row_says_what_enter_does_on_its_right_and_none_on_its_left(planted: Path):
    """Item 14 of the plan: one form for every row a
    list's Enter acts on -- the words on the left, and on the right `enter`
    where Enter starts something, `enter: <pane>` where it opens a pane,
    `shift+c` on the check's -- and items 7's rows on the Agents pane, the
    Next pane and the Health tab, each starting its command."""
    from samt.views import KEPT_RUNS

    class Row:
        def __init__(self, label: str, sealed: bool, orphan: bool = False, why: str | None = None) -> None:
            self.label, self.sealed, self.orphan, self.why = label, sealed, orphan, why

    inputs = load(planted)
    every = [
        *home_views.setup_rows(False),
        *home_views.setup_rows(True),
        *home_views.hooks_rows(),
        *home_views.measure_rows(),
        *home_views.report_rows("1 model call", None),
        home_views.kept_row(["a line"], False),
        *home_views.sealed_rows([Row("1.1", True), Row("1.2", False), Row("2.1", False, orphan=True)]),
        *home_views.agents_rows(False),
        *home_views.agents_rows(True),
        *home_views.next_rows(),
        *home_views.health_rows(),
        *home_views.start_here(home_views.Facts(None, None, missing=("FINAL_RESULT.md", "PROJECT_STATE.md"))),
        *home_views.start_here(home_views.Facts(inputs, None, price="1 model call")),
        *home_views.yours_to_do(
            home_views.Facts(inputs, None, behind=True, named=(home_views.Named("next-step", 2, "next step, 2.1"),), no_note=())
        ),
        *home_views.from_the_agents(AGENTS),
    ]
    assert not any(hasattr(row, "key") for row in every)
    for row in every:
        # What Enter does is a sentence under the highlighted row, never on
        # either side of it (the plan, item 3).
        if row.runs == home_views.CHECK_RUNS:
            assert row.press() == "Press shift+c or Enter to check.", row
        elif row.opens is not None:
            assert row.press().startswith("Press Enter to open "), row
        else:
            assert row.runs is not None and row.press().startswith("Press Enter to "), row
        assert row.press().endswith(".")
        assert not row.lines()[0].endswith(("enter", "shift+c", row.does)) and not row.lines()[0].startswith(("enter", "shift+c"))
    assert {row.runs for row in every} >= {
        home_views.AGENTS_RUNS, home_views.NEXT_RUNS, home_views.PROBE_RUNS, KEPT_RUNS, "investigate", "sync", "note"
    }
    assert [row.words for row in home_views.agents_rows(False)] == [home_views.AGENTS_RUN_WORDS]
    assert [row.words for row in home_views.agents_rows(True)] == [home_views.AGENTS_AGAIN_WORDS]
    assert [row.words for row in home_views.health_rows()] == [home_views.PROBE_WORDS]


def test_the_agents_pane_s_text_holds_no_line_enter_starts():
    """Item 7: the line Enter runs the agents on is the pane's row, not a line
    of its text; a stored result no run here made still says its details
    were not kept."""
    assert home_views.agents_pane(()) == [home_views.AGENTS_ABOUT, "", home_views.NEVER_RUN]
    stored = ("agents' findings, 2026-10-27 18:40 (complete; 1 kept)", "scope raised drift on a.py")
    assert home_views.agents_pane(stored) == [*stored, "", home_views.DETAILS_NOT_KEPT]
    assert home_views.agents_pane(stored, ran_here=True) == list(stored)


def test_a_finding_on_home_says_where_apart_from_its_concern():
    """Item 8: Home's agents' row says `on <path>: <concern>`, the path no
    longer running into the sentence."""
    rows = home_views.from_the_agents(AGENTS)
    for row, opinion in zip(rows, AGENTS.opinions):
        assert row.words == f"on {opinion.where}: {opinion.concern}"


def test_what_samt_next_could_write_is_said_by_kind_and_every_kind_has_its_words():
    """Item 11 of the plan: `samt can write 4
    instructions` beside `6 not met` said neither what the four were. The
    count is by kind, in the order samt next writes them, and next steps
    alone are the current phase's."""
    from samt import instructions
    from samt.screen import banned

    Named = home_views.Named
    steps = tuple(Named("next-step", 2, f"next step, 2.{n}") for n in range(1, 5))
    assert home_views.named_words(steps) == "4 next steps in phase 2, the current phase"
    mixed = (Named("contradicted", 2, "a Done line the disk disproves, 2.1"), *steps[:3])
    assert home_views.named_words(mixed) == "1 Done line the disk disproves, 3 next steps in phase 2"
    findings_ = (Named("drift", None, "drift from the goal (an agent's finding), app/t.py"),) * 2
    assert home_views.named_words(findings_) == "2 agents' findings of drift from the goal"
    assert set(home_views.NAMED_KINDS) == set(instructions.KINDS)
    for one, more in home_views.NAMED_KINDS.values():
        assert not banned(one) and not banned(more)


# --- Home's one step (item 2 of the plan) -----------------------------


def stepped(planted: Path, **fields) -> home_views.Facts:
    """A folder set up with a goal of its own, checked this session, the
    agents run once and nothing changed since either: no step but the line."""
    base = dict(
        inputs=load(planted),
        report=judged(planted).report,
        price=NO_MODEL_CALL_PRICE,
        agents=home_views.Agents(moment="2026-11-16 14:05", standing="1 finding"),
        steps=home_views.StepFacts(checked_at="14:02", agents_since=0, agents_at="14:05"),
    )
    base.update(fields)
    return home_views.Facts(**base)


def test_next_step_is_the_first_of_six_that_applies_in_their_order(planted: Path):
    named = (home_views.Named(kind="contradicted", phase=2, words="a Done line the disk disproves, 2.1"),)
    steps = home_views.StepFacts(since_check=4, checked_at="14:02", agents_since=7, agents_at="11:40", agents_cost="about $0.03, at most $0.11 · fits today's budget", next_cost="at most $0.01 · asks first")
    # 1: not set up, the goal missing or the scaffold, or just set up by the guide: no step.
    assert home_views.next_step(stepped(planted, set_up=False)) is None
    assert home_views.next_step(stepped(planted, scaffold=True)) is None
    assert home_views.next_step(stepped(planted, missing=("FINAL_RESULT.md",))) is None
    assert home_views.next_step(stepped(planted, guided=True, report=None)) is None
    # 2: behind, before everything else.
    every = stepped(planted, behind=True, report=None, agents=None, named=named, steps=steps)
    assert home_views.next_step(every).words == "Bring PROJECT_STATE.md up to date (free)"
    assert home_views.next_step(every).runs == "sync" and home_views.next_step(every).press() == "Press Enter to sync it."
    # 3: no check this session, then files changed since it.
    assert home_views.next_step(replace(every, behind=False)).words == "Check where the project stands (no model call)"
    again = home_views.next_step(replace(every, behind=False, report=judged(planted).report, price="1 model call"))
    assert again.words == "Check again: 4 files changed since 14:02 (1 model call)"
    assert again.press() == "Press shift+c or Enter to check."
    # 4: the agents never ran, or files changed since they last looked; their figures beneath.
    checked = replace(every, behind=False, report=judged(planted).report, steps=replace(steps, since_check=0))
    first = home_views.next_step(checked)
    assert (first.words, first.more, first.press(), first.runs) == (
        "Run the agents: they have not looked yet",
        ("  about $0.03, at most $0.11 · fits today's budget",),
        "Press Enter to run them.",
        home_views.AGENTS_RUNS,
    )
    looked = replace(checked, agents=home_views.Agents(moment="2026-11-16 11:40", standing="1 finding"))
    assert home_views.next_step(looked).words == "Run the agents: 7 files changed since they last looked"
    older = replace(looked, steps=replace(looked.steps, agents_since=None))
    assert home_views.next_step(older).words == "Run the agents: they last looked at 11:40"
    # 5: an instruction samt next could write.
    written = home_views.next_step(replace(looked, steps=replace(looked.steps, agents_since=0)))
    assert (written.words, written.more, written.press(), written.runs) == (
        "Write the next instruction for your coding agent: a Done line the disk disproves, 2.1",
        ("  at most $0.01 · asks first",),
        "Press Enter to write it.",
        home_views.NEXT_RUNS,
    )
    # 6: nothing to do, one line.
    assert home_views.next_step(stepped(planted)) == (
        "Nothing to do now: checked 14:02, the agents looked at 14:05, nothing for samt next to write."
    )


def test_with_nothing_built_the_step_is_the_coding_agent_not_the_agents(monkeypatch, planted: Path):
    # Found in the walkthrough of step 3 (2026-11-17): on a new project with
    # nothing built, the step offered the agents, which would read an empty
    # project and spend for nothing.
    unbuilt = stepped(planted, agents=None, agent="claude", agent_title="Claude Code", steps=home_views.StepFacts(checked_at="14:02", unbuilt=True))
    monkeypatch.setattr(home_views, "criteria_counts", lambda report: (0, 3, 0, 3))
    step = home_views.next_step(unbuilt)
    assert step.words == "Start your coding agent: nothing is built yet"
    assert step.more == (
        "Start Claude Code here: claude",
        "Send it this first message:",
        "  Build this project as FINAL_RESULT.md describes, phase by phase.",
        "The agents look once something has changed.",
    )
    assert step.runs == home_views.COPY_RUNS and step.press() == "Press Enter or ctrl+c to copy the first message."
    assert step.does == "copy the first message"
    # No coding agent found here: the general words.
    assert home_views.next_step(replace(unbuilt, agent=None, agent_title="")).more[0] == "Start your coding agent here"
    # samt next could write one: its first instruction instead, priced as the write row is.
    named = (home_views.Named(kind="next-step", phase=1, words="next step, 1.1"),)
    first = home_views.next_step(replace(unbuilt, named=named, steps=replace(unbuilt.steps, next_cost="at most $0.01 · asks first")))
    assert (first.words, first.more, first.runs) == (
        "Write your coding agent's first instruction: next step, 1.1",
        ("  at most $0.01 · asks first",),
        home_views.NEXT_RUNS,
    )
    # Something changed, a criterion met, or the agents already looked: the agents' row as before.
    assert home_views.next_step(replace(unbuilt, steps=replace(unbuilt.steps, unbuilt=False))).words == home_views.AGENTS_FIRST_STEP
    monkeypatch.setattr(home_views, "criteria_counts", lambda report: (1, 2, 0, 3))
    assert home_views.next_step(unbuilt).words == home_views.AGENTS_FIRST_STEP


def test_home_puts_the_step_first_and_the_chat_is_shown_it(planted: Path):
    facts = stepped(planted, behind=True)
    _, _, items = home_views.home(facts)
    assert items[0] == home_views.Title(home_views.NEXT_STEP) and items[1].words == home_views.SYNC_STEP
    text = home_views.home_text(facts)
    assert home_views.NEXT_STEP in text and home_views.SYNC_STEP in text
    # The line that there is nothing to do is a row Enter does nothing on.
    _, _, quiet = home_views.home(stepped(planted))
    assert quiet[1].runs is None and quiet[1].opens is None and quiet[1].press() == ""
