"""The report renders verdicts; these tests check it cannot do anything else.

Everything is hand-built: `ClaimResult`s constructed directly, and an `Inputs`
that mirrors the sample project in tests/test_proposer.py plus a third phase.
No disk, no verifier, no network — `report.py` has nothing to look at but the
results it is given, and the last test asserts its import graph agrees.

The tests that matter most pin the fold (which phase is current, when a
criterion counts as met) and the two CONTRADICTED promises: it comes before
anything else in the text, and the word is absent entirely when there was none.
"""

import json
import re
import sys
from pathlib import Path

import pytest

from samt.loader import parse_final_result
from samt.models import Claim, ClaimResult, Inputs, Phase, Probed, ProjectState, Report, Verdict
from samt.report import (
    DROPPED,
    GUARD_BROKEN,
    GUARD_HOLDS,
    MET,
    NOT_PROPOSED,
    NOT_RUN,
    build,
    command_shaped,
    criteria_counts,
    header_lines,
    render_json,
    render_text,
    tag,
)

REPO = Path(__file__).resolve().parents[1]

PHASES = [
    Phase(
        title="Phase 1 - Data model",
        criteria=["src/app/models.py defines class Claim with a check method"],
    ),
    Phase(
        title="Report",
        criteria=[
            "src/app/report.py exists and defines def render",
            "README.md documents the report command",
        ],
    ),
    Phase(title="Ship", criteria=["uvx samt prints a report"]),
]

DONE_ITEM = "src/app/report.py -- render() writes the report"


def make_inputs(phases: list[Phase] = PHASES, current_phase: str = "Phase 2") -> Inputs:
    return Inputs(
        phases=phases,
        state=ProjectState(
            current_phase=current_phase,
            done=[DONE_ITEM],
            structure_notes="",
            next_step="",
            protected_rules="",
        ),
    )


INPUTS = make_inputs()


# --- hand-built results, one per verdict ---------------------------------------


def verified(phase: int, criterion: int, path: str = "src/app/models.py") -> ClaimResult:
    return ClaimResult(
        claim=Claim(
            statement=f"{path} is there",
            evidence=[{"type": "file_exists", "path": path}],
            phase=phase,
            criterion=criterion,
        ),
        verdict=Verdict.VERIFIED,
        checks=[
            {
                "evidence": {"type": "file_exists", "path": path},
                "ok": True,
                "detail": f"{path} exists",
            }
        ],
    )


def unverified(phase: int, criterion: int, path: str = "src/app/cli.py") -> ClaimResult:
    return ClaimResult(
        claim=Claim(
            statement=f"{path} is there",
            evidence=[{"type": "file_exists", "path": path}],
            phase=phase,
            criterion=criterion,
        ),
        verdict=Verdict.UNVERIFIED,
        checks=[
            {
                "evidence": {"type": "file_exists", "path": path},
                "ok": False,
                "detail": f"{path} does not exist",
            }
        ],
    )


def contradicted(
    phase: int, criterion: int, path: str = "src/app/report.py", done_item: str = DONE_ITEM
) -> ClaimResult:
    return ClaimResult(
        claim=Claim(
            statement=f"{path} exists and defines a function render",
            evidence=[
                {"type": "file_exists", "path": path},
                {"type": "contains", "path": path, "text": "def render"},
            ],
            phase=phase,
            criterion=criterion,
        ),
        verdict=Verdict.CONTRADICTED,
        checks=[
            {
                "evidence": {"type": "file_exists", "path": path},
                "ok": False,
                "detail": f"{path} does not exist",
            },
            {
                "evidence": {"type": "contains", "path": path, "text": "def render"},
                "ok": False,
                "detail": f"{path} could not be read as text",
            },
        ],
        contradicted_item=done_item,
    )


def half_failed(phase: int, criterion: int) -> ClaimResult:
    """One passing check and one failing one under a single claim."""
    path = "src/app/models.py"
    return ClaimResult(
        claim=Claim(
            statement=f"{path} defines render",
            evidence=[
                {"type": "file_exists", "path": path},
                {"type": "contains", "path": path, "text": "def render"},
            ],
            phase=phase,
            criterion=criterion,
        ),
        verdict=Verdict.UNVERIFIED,
        checks=[
            {
                "evidence": {"type": "file_exists", "path": path},
                "ok": True,
                "detail": "PASSING-CHECK-MARKER",
            },
            {
                "evidence": {"type": "contains", "path": path, "text": "def render"},
                "ok": False,
                "detail": "FAILING-CHECK-MARKER",
            },
        ],
    )


# The sample project's story: phase 1 real, phase 2 half done with one lie,
# phase 3 never looked at.
STORY = [verified(1, 1), contradicted(2, 1), unverified(2, 2)]
EVERYTHING = [verified(1, 1), verified(2, 1), verified(2, 2), verified(3, 1)]


# --- the fold: which phase we are in --------------------------------------------


def test_current_phase_is_the_first_with_an_unmet_criterion():
    report = build(STORY, INPUTS)
    assert report.current_phase == 2
    assert [phase.complete for phase in report.phases] == [True, False, False]


def test_a_verified_claim_in_a_later_phase_does_not_move_the_current_phase():
    report = build([verified(1, 1), unverified(2, 1), verified(2, 2), verified(3, 1)], INPUTS)
    assert report.current_phase == 2
    assert report.phases[2].complete is True


def test_every_phase_complete_means_no_current_phase():
    report = build(EVERYTHING, INPUTS)
    assert report.current_phase is None
    assert report.next_criterion is None
    assert all(phase.complete for phase in report.phases)


def test_no_results_at_all_puts_us_at_phase_one_with_everything_unchecked():
    report = build([], INPUTS)
    assert report.current_phase == 1
    assert report.next_criterion == (1, 1)
    for phase in report.phases:
        assert not phase.complete
        for criterion in phase.criteria:
            assert criterion.met is False
            assert criterion.results == []


def test_a_criterion_is_met_only_when_every_claim_on_it_is_verified():
    # Conjunction, one level up from the verifier.
    report = build([verified(1, 1), unverified(1, 1)], INPUTS)
    assert report.phases[0].criteria[0].met is False
    assert build([verified(1, 1), verified(1, 1)], INPUTS).phases[0].criteria[0].met is True


def test_a_contradicted_claim_leaves_the_criterion_unmet():
    report = build([verified(1, 1), contradicted(2, 1)], INPUTS)
    assert report.phases[1].criteria[0].met is False
    assert report.current_phase == 2


def test_contradictions_are_collected_at_the_top_level_in_order():
    first = contradicted(2, 1)
    second = contradicted(2, 2, path="README.md", done_item="README.md -- documents everything")
    report = build([verified(1, 1), first, unverified(3, 1), second], INPUTS)
    assert report.contradictions == [first, second]
    assert report.contradictions[0].contradicted_item == DONE_ITEM


def test_counts_equal_the_number_of_each_verdict():
    report = build(STORY + [unverified(3, 1)], INPUTS)
    assert (report.verified, report.unverified, report.contradicted) == (1, 2, 1)


def test_results_keep_the_verifiers_order_within_a_criterion():
    a = verified(1, 1, path="a.py")
    b = unverified(1, 1, path="b.py")
    c = verified(1, 1, path="c.py")
    assert build([a, b, c], INPUTS).phases[0].criteria[0].results == [a, b, c]


def test_next_criterion_is_the_first_unmet_one_in_the_current_phase():
    report = build([verified(1, 1), verified(2, 1)], INPUTS)
    assert report.current_phase == 2
    assert report.next_criterion == (2, 2)


def test_the_state_files_current_phase_is_carried_verbatim_and_not_used():
    report = build(STORY, make_inputs(current_phase="Phase 3 (all done!)"))
    assert report.state_says_current_phase == "Phase 3 (all done!)"
    assert report.current_phase == 2


def test_a_claim_outside_the_goal_is_an_error_naming_it():
    with pytest.raises(ValueError, match=r"results\[1\] names criterion 4\.1"):
        build([verified(1, 1), verified(4, 1)], INPUTS)
    with pytest.raises(ValueError, match=r"names criterion 1\.2"):
        build([verified(1, 2)], INPUTS)


def test_build_does_not_alter_its_inputs():
    results = list(STORY)
    build(results, INPUTS)
    assert results == STORY


# --- text: CONTRADICTED is impossible to miss ----------------------------------


def test_contradicted_is_printed_before_any_phase():
    text = render_text(build(STORY, INPUTS))
    assert text.index("!!! CONTRADICTED") < text.index("\nPhase 1")


def test_the_contradicted_done_line_is_quoted_verbatim():
    text = render_text(build(STORY, INPUTS))
    assert f"> {DONE_ITEM}" in text


def test_the_contradiction_lists_what_the_disk_said():
    text = render_text(build(STORY, INPUTS))
    banner = text.split("\nPhase 1")[0]
    assert "- src/app/report.py does not exist" in banner
    assert "- src/app/report.py could not be read as text" in banner
    # The model's sentence is not on the default screen (decided 2026-10-25).
    assert "claim:" not in banner


def test_the_claim_line_of_a_contradiction_is_shown_under_details_alone():
    claim = "claim: src/app/report.py exists and defines a function render"
    assert claim in render_text(build(STORY, INPUTS), details=True).split("\nPhase 1")[0]
    assert claim not in render_text(build(STORY, INPUTS))


def test_every_verdict_line_says_what_code_checked_and_never_the_models_sentence():
    """Found 2026-10-25 on the `stub` golden: a model's sentence beside
    VERIFIED ("The invoice total is computed from each line's price ...")
    over a function that returns a constant. The line says what was checked,
    for every verdict; the sentence is under --details."""
    text = render_text(build(STORY, INPUTS))
    assert "        VERIFIED      src/app/models.py exists\n" in text
    assert "        CONTRADICTED  src/app/report.py exists; src/app/report.py contains def render\n" in text
    assert "        UNVERIFIED    src/app/cli.py exists\n" in text
    assert "is there" not in text and "defines a function render" not in text
    shown = render_text(build(STORY, INPUTS), details=True)
    assert "                      the model wrote: src/app/models.py is there\n" in shown
    assert "                      the model wrote: src/app/cli.py is there\n" in shown


def test_the_model_wrote_line_is_left_out_when_the_sentence_is_codes_words():
    code = verified(1, 1).model_copy(
        update={"claim": Claim(statement="src/app/models.py exists", evidence=[{"type": "file_exists", "path": "src/app/models.py"}], phase=1, criterion=1)}
    )
    assert "the model wrote" not in render_text(build([code], INPUTS), details=True)


def test_the_found_line_names_criteria_met_on_files_and_symbols_alone():
    from samt.report import found_line

    assert found_line(build(EVERYTHING, INPUTS)) == (
        "1.1, 2.1, 2.2, 3.1 met on files and symbols found; "
        "whether they work as the goal says is what `samt agents` reads"
    )
    assert found_line(build([verified(1, 1)], INPUTS)) == (
        "1.1 met on files and symbols found; whether it works as the goal says is what `samt agents` reads"
    )
    assert found_line(build([unverified(2, 2)], INPUTS)) is None
    ran = verified(1, 1).model_copy(
        update={"claim": Claim(statement="it runs", evidence=[{"type": "test_passes", "argv": ["pytest"]}], phase=1, criterion=1)}
    )
    assert found_line(build([ran, verified(2, 1)], INPUTS, run_enabled=True)).startswith("2.1 met on files")


def test_a_sealed_claims_verdict_line_is_the_sealed_sentence():
    from samt.models import SEALED_STATEMENT, checked_words

    claim = Claim(
        statement="anything", evidence=[{"type": "sealed_test", "id": "a" * 16, "subjects": ["src/app/models.py"]}], phase=3, criterion=1
    )
    assert checked_words(claim) == SEALED_STATEMENT.format(phase=3, criterion=1)


def test_the_word_contradicted_is_absent_when_there_was_none():
    text = render_text(build([verified(1, 1), unverified(2, 1)], INPUTS))
    assert "CONTRADICTED" not in text
    assert "!!!" not in text


def test_the_summary_line_counts_contradictions_only_when_there_are_some():
    assert "CONTRADICTED 1" in render_text(build(STORY, INPUTS))
    assert "Verified 1   Unverified 1" in render_text(build(STORY, INPUTS))


def test_every_contradiction_is_printed_not_just_the_first():
    second = contradicted(2, 2, path="README.md", done_item="README.md -- documents everything")
    text = render_text(build(STORY[:2] + [second], INPUTS))
    assert "> README.md -- documents everything" in text
    assert text.count("PROJECT_STATE.md says done:") == 2


# --- text: where we are ---------------------------------------------------------


def test_the_header_names_the_current_phase_and_quotes_the_state_file():
    text = render_text(build(STORY, INPUTS))
    assert text.startswith("Current phase: 2 of 3 -- Report")
    assert '(PROJECT_STATE.md says: "Phase 2")' in text.splitlines()[0]


def test_the_next_line_names_the_first_unmet_criterion():
    text = render_text(build(STORY, INPUTS))
    assert "Next: 2.1 src/app/report.py exists and defines def render" in text


def test_a_finished_goal_says_so_and_has_no_next_step():
    text = render_text(build(EVERYTHING, INPUTS))
    assert text.startswith("Goal reached: all 3 phases complete")
    assert "Next:" not in text


def test_every_criterion_of_every_phase_is_printed_including_ones_nobody_looked_at():
    text = render_text(build(STORY, INPUTS))
    for phase in PHASES:
        for criterion in phase.criteria:
            assert criterion in text
    assert "3.1 [not proposed] uvx samt prints a report" in text


def test_phases_are_labelled_complete_current_and_later():
    text = render_text(build(STORY, INPUTS))
    assert "Phase 1 -- Data model  [complete]" in text
    assert "Phase 2 -- Report  [current]" in text
    assert "Phase 3 -- Ship  [later]" in text


def test_criteria_are_labelled_met_and_not_met():
    text = render_text(build(STORY, INPUTS))
    assert "1.1 [met]" in text
    assert "2.1 [NOT met]" in text
    assert "2.2 [NOT met]" in text


def test_each_claim_is_listed_under_its_criterion_with_its_verdict():
    text = render_text(build(STORY, INPUTS))
    lines = text.splitlines()
    criterion = lines.index(next(line for line in lines if line.startswith("  2.2 ")))
    assert lines[criterion + 1].strip().startswith("UNVERIFIED")
    assert lines[criterion + 1].endswith("  src/app/cli.py exists")
    assert lines[criterion + 2].strip() == "- src/app/cli.py does not exist"


def test_only_failing_checks_are_printed_under_a_failed_claim():
    text = render_text(build([half_failed(1, 1)], INPUTS))
    assert "FAILING-CHECK-MARKER" in text
    assert "PASSING-CHECK-MARKER" not in text


def test_a_verified_claim_prints_no_check_details():
    text = render_text(build([verified(1, 1)], INPUTS))
    # The verdict line says what was checked; no check detail follows it.
    assert "        VERIFIED      src/app/models.py exists\n" in text
    assert "- src/app/models.py" not in text


def test_a_title_that_repeats_its_own_number_is_not_printed_twice():
    phases = [Phase(title="Phase 1 — Data model", criteria=["x"])]
    text = render_text(build([], make_inputs(phases=phases)))
    assert "Phase 1 -- Data model" in text
    assert "Phase 1 -- Phase 1" not in text


def test_a_title_with_a_different_number_is_left_alone():
    phases = [Phase(title="Phase 9 prep", criteria=["x"])]
    text = render_text(build([], make_inputs(phases=phases)))
    assert "Phase 1 -- Phase 9 prep" in text


def test_a_long_current_phase_section_is_quoted_by_its_first_line():
    inputs = make_inputs(current_phase="Phase 2\nwith a paragraph\nunder it")
    text = render_text(build(STORY, inputs))
    assert '(PROJECT_STATE.md says: "Phase 2 ...")' in text
    assert "paragraph" not in text


def test_the_reports_own_vocabulary_is_ascii():
    # User text is all ASCII in these inputs, so anything else came from us.
    for results in (STORY, EVERYTHING, []):
        assert render_text(build(results, INPUTS)).isascii()


def test_two_renders_are_identical():
    assert render_text(build(STORY, INPUTS)) == render_text(build(STORY, INPUTS))


# --- json -----------------------------------------------------------------------


def test_json_round_trips_and_carries_a_schema_version():
    data = json.loads(render_json(build(STORY, INPUTS)))
    assert data["schema_version"] == 12
    assert data["current_phase"] == 2
    assert data["next_criterion"] == [2, 1]


def test_json_verdicts_are_the_three_names_as_strings():
    data = json.loads(render_json(build(STORY, INPUTS)))
    claims = [
        result
        for phase in data["phases"]
        for criterion in phase["criteria"]
        for result in criterion["results"]
    ]
    assert [result["verdict"] for result in claims] == ["VERIFIED", "CONTRADICTED", "UNVERIFIED"]


def test_json_contradictions_carry_the_done_item_and_typed_evidence():
    data = json.loads(render_json(build(STORY, INPUTS)))
    assert len(data["contradictions"]) == 1
    lie = data["contradictions"][0]
    assert lie["contradicted_item"] == DONE_ITEM
    assert lie["claim"]["evidence"][0]["type"] == "file_exists"
    assert lie["checks"][0]["ok"] is False


def test_json_current_phase_is_null_when_the_goal_is_reached():
    data = json.loads(render_json(build(EVERYTHING, INPUTS)))
    assert data["current_phase"] is None
    assert data["next_criterion"] is None


def test_json_counts_agree_with_the_text_summary():
    report = build(STORY + [unverified(3, 1)], INPUTS)
    data = json.loads(render_json(report))
    assert (data["verified"], data["unverified"], data["contradicted"]) == (1, 2, 1)
    assert "Verified 1   Unverified 2   CONTRADICTED 1" in render_text(report)


def test_json_validates_back_into_the_report_model():
    report = build(STORY, INPUTS)
    assert Report.model_validate(json.loads(render_json(report))) == report


def test_json_is_ascii_safe_even_with_non_ascii_user_text():
    phases = [Phase(title="Phase 1 — Données", criteria=["x"])]
    assert render_json(build([], make_inputs(phases=phases))).isascii()


# --- criteria that state a command result ---------------------------------------
#
# A criterion that states a command result cannot be shown by `file_exists`
# or `contains`. Whatever the model claims about it proves something weaker,
# so it is met only by a `test_passes` that ran — and without `--run-tests`
# it is reported as not run, never as met.


def ran(phase: int, criterion: int, *argv: str) -> ClaimResult:
    """A VERIFIED result whose evidence is a command that exited 0."""
    evidence = {"type": "test_passes", "argv": list(argv) or ["pytest", "tests/"]}
    return ClaimResult(
        claim=Claim(
            statement="the tests pass", evidence=[evidence], phase=phase, criterion=criterion
        ),
        verdict=Verdict.VERIFIED,
        checks=[{"evidence": evidence, "ok": True, "detail": "`pytest tests/` exited 0"}],
    )


def samt_phases() -> list[Phase]:
    return parse_final_result((REPO / "FINAL_RESULT.md").read_text(encoding="utf-8-sig"))


COMMAND_PHASES = [
    Phase(title="Tests", criteria=["`pytest tests/` passes offline"]),
    Phase(title="Report", criteria=["src/app/report.py exists and defines def render"]),
]


@pytest.mark.parametrize("text", [c for p in samt_phases() for c in p.criteria[:-1]])
def test_this_repos_own_command_criteria_are_command_shaped(text: str):
    assert command_shaped(text)


@pytest.mark.parametrize("text", [p.criteria[-1] for p in samt_phases()])
def test_this_repos_own_file_criteria_are_not_command_shaped(text: str):
    # Each phase's last criterion names a file and a symbol beside the
    # commands above it. It must stay file-shaped: a command-shaped one would
    # be unaskable without --run-tests and could never be met on file
    # evidence, which is the whole reason it was written.
    assert not command_shaped(text)


@pytest.mark.parametrize(
    "text",
    [
        "npm test is green",
        "exit code 0 from the build",
        "Pytest passes on CI",
        "run `uv run samt` and see a report",
        "cargo test --all passes",
    ],
)
def test_command_results_are_detected(text: str):
    assert command_shaped(text)


@pytest.mark.parametrize(
    "text",
    [
        "src/app/report.py exists and defines def render",
        "make sure README documents the report command",
        "go to settings and log in",
        "pytest-cov is listed in pyproject.toml",
        "tox.ini exists at the root",
        "the endpoint /login returns a token",
    ],
)
def test_prose_paths_and_package_names_are_not_command_shaped(text: str):
    assert not command_shaped(text)


def test_every_allowed_runner_is_command_shaped():
    # The drift that matters: a command Samt would run but the report does not
    # recognise as command-shaped could be met on file evidence alone.
    from samt.models import RUNNERS, WRAPPER

    for runner in RUNNERS:
        assert command_shaped(" ".join(runner) + " passes"), runner
        assert command_shaped(" ".join(WRAPPER + runner) + " passes"), runner


def test_without_run_tests_a_command_criterion_is_never_met_whatever_its_claims_say():
    report = build([verified(1, 1), verified(1, 1)], make_inputs(phases=COMMAND_PHASES))
    criterion = report.phases[0].criteria[0]
    assert criterion.verifiable is False
    assert criterion.met is False
    assert len(criterion.results) == 2  # the claims are still there, as facts
    assert report.phases[0].complete is False
    assert report.current_phase == 1


def test_with_run_tests_file_evidence_alone_does_not_meet_a_command_criterion():
    # Both claims VERIFIED, neither ran anything: the criterion is checkable
    # now, but what was checked is weaker than what it asks.
    report = build(
        [verified(1, 1), verified(1, 1)], make_inputs(phases=COMMAND_PHASES), run_enabled=True
    )
    criterion = report.phases[0].criteria[0]
    assert criterion.verifiable is True
    assert criterion.met is False
    assert report.next_criterion == (1, 1)
    text = render_text(report)
    assert "1.1 [command not claimed] `pytest tests/` passes offline" in text
    assert "Not run" not in text
    assert (1, 1) not in report.not_proposed and (1, 1) not in report.dropped  # the model did look


def test_with_run_tests_a_command_that_ran_meets_its_criterion():
    report = build([ran(1, 1), verified(1, 1)], make_inputs(phases=COMMAND_PHASES), run_enabled=True)
    criterion = report.phases[0].criteria[0]
    assert criterion.verifiable is True and criterion.met is True
    assert report.phases[0].complete is True
    assert report.current_phase == 2
    assert "1.1 [met] `pytest tests/` passes offline" in render_text(report)


def test_a_command_that_ran_beside_a_failed_claim_does_not_meet_the_criterion():
    report = build([ran(1, 1), unverified(1, 1)], make_inputs(phases=COMMAND_PHASES), run_enabled=True)
    assert report.phases[0].criteria[0].met is False
    assert "1.1 [NOT met]" in render_text(report)


def test_run_enabled_changes_no_verdict_and_no_count():
    off = build(STORY, INPUTS)
    on = build(STORY, INPUTS, run_enabled=True)
    assert (off.verified, off.unverified, off.contradicted) == (on.verified, on.unverified, on.contradicted)
    assert off.contradictions == on.contradictions


def test_next_skips_unverifiable_criteria():
    mixed = [Phase(title="Both", criteria=["`pytest tests/` passes", "src/app/report.py exists"])]
    report = build([], make_inputs(phases=mixed))
    assert report.next_criterion == (1, 2)
    assert "Next: 1.2 src/app/report.py exists" in render_text(report)


def test_the_header_says_when_nothing_in_the_phase_could_run():
    report = build([verified(1, 1)], make_inputs(phases=COMMAND_PHASES))
    assert report.current_phase == 1
    assert report.next_criterion is None
    text = render_text(report)
    assert (
        "Next: nothing to check in this phase without --run-tests -- "
        "1.1 names a command result"
    ) in text


def test_not_run_criteria_are_labelled_and_listed_in_the_header():
    report = build([verified(1, 1)], make_inputs(phases=COMMAND_PHASES))
    text = render_text(report)
    assert "1.1 [not run: pass --run-tests] `pytest tests/` passes offline" in text
    assert "[met]" not in text
    assert "Not run (pass --run-tests): 1.1" in text
    assert "VERIFIED      src/app/models.py exists" in text


def test_the_not_run_line_is_absent_when_everything_is_checkable():
    assert "Not run" not in render_text(build(STORY, INPUTS))
    assert "Not run" not in render_text(
        build([ran(1, 1)], make_inputs(phases=COMMAND_PHASES), run_enabled=True)
    )


def test_json_carries_verifiable_and_the_schema_version():
    data = json.loads(render_json(build([], make_inputs(phases=COMMAND_PHASES))))
    assert data["schema_version"] == 12
    assert data["phases"][0]["criteria"][0]["verifiable"] is False
    assert data["phases"][1]["criteria"][0]["verifiable"] is True


def test_this_repos_goal_still_has_a_next_step_without_the_flag():
    # Samt applying its own standard to itself. Every phase puts its pytest
    # commands first and ends on a criterion naming a file and a symbol:
    # without --run-tests the commands cannot run, but the file criterion
    # can, so the report points at one instead of reporting no gap it could
    # check.
    report = build([], make_inputs(phases=samt_phases()))
    verifiable = [(p.number, c.number) for p in report.phases for c in p.criteria if c.verifiable]
    assert verifiable == [(p.number, len(p.criteria)) for p in report.phases]
    not_run = [(p.number, c.number) for p in report.phases for c in p.criteria if not c.verifiable]
    assert not_run == [(p.number, c.number) for p in report.phases for c in p.criteria[:-1]]
    assert all(len(p.criteria) >= 2 for p in report.phases)
    assert report.current_phase == 1
    assert report.next_criterion == (1, 2)
    numbers = ", ".join(f"{p}.{c}" for p, c in not_run)
    assert f"Not run (pass --run-tests): {numbers}" in render_text(report)


# --- the boundary ---------------------------------------------------------------


def test_importing_the_report_pulls_in_no_sdk_and_no_other_stage():
    # The report renders what it is given. If the verifier, the proposer or
    # the SDK appear in its import graph, it has a way to look for itself.
    unwanted = ("openai", "samt.proposer", "samt.verifier", "samt.snapshot")
    for module in list(sys.modules):
        if module == "samt.report" or module in unwanted or module.startswith("openai."):
            del sys.modules[module]
    import samt.report  # noqa: F401

    for module in unwanted:
        assert module not in sys.modules


# --- the public line lists: what `samt watch` composes ------------------------------------


def test_render_text_is_the_three_public_line_lists_joined():
    from samt.report import contradiction_lines, header_lines, phase_lines

    report = build([verified(1, 1), contradicted(2, 1), unverified(2, 2)], INPUTS)
    lines = header_lines(report)
    lines.append("")
    lines.extend(contradiction_lines(report.contradictions))
    for phase in report.phases:
        lines.append("")
        lines.extend(phase_lines(phase, current=phase.number == report.current_phase))
    assert render_text(report) == "\n".join(lines) + "\n"


def test_goal_lines_list_the_goal_with_no_tag_and_no_label():
    from samt.report import goal_lines

    assert goal_lines(PHASES) == [
        "Phase 1 -- Data model",
        "  1.1 src/app/models.py defines class Claim with a check method",
        "",
        "Phase 2 -- Report",
        "  2.1 src/app/report.py exists and defines def render",
        "  2.2 README.md documents the report command",
        "",
        "Phase 3 -- Ship",
        "  3.1 uvx samt prints a report",
    ]


def test_goal_lines_number_criteria_exactly_as_the_report_does():
    import re

    from samt.report import goal_lines

    numbers = re.compile(r"^  (\d+\.\d+) ")
    in_goal = [m.group(1) for line in goal_lines(PHASES) if (m := numbers.match(line))]
    in_report = [
        m.group(1) for line in render_text(build([], INPUTS)).splitlines() if (m := numbers.match(line))
    ]
    assert in_goal == in_report == ["1.1", "2.1", "2.2", "3.1"]


# --- coverage: what the run looked at, never a verdict -----------------------------


def test_coverage_changes_no_verdict_no_count_and_no_phase():
    # Rule 1, applied to coverage: `proposed` decides a label and one header
    # line, and nothing a hook or a verdict reads. Every combination of
    # results and proposals must fold to the same answer with it and without.
    proposals = [(), [(1, 1)], [(3, 1), (3, 1), (2, 2)], [(1, 1), (2, 1), (2, 2), (3, 1)]]
    # `changed` -- the files that moved during the run -- is display too: the
    # verifier settled its verdicts before `build` ever saw the list.
    moved = [(), ["src/app/report.py"], ["a.py", "b.py", "c.py", "d.py"]]
    for results in ([], STORY, EVERYTHING, [verified(1, 1), verified(1, 1)]):
        plain = build(results, INPUTS)
        for proposed, changed in [(p, c) for p in proposals for c in moved]:
            covered = build(results, INPUTS, proposed=proposed, changed=changed)
            for name in ("current_phase", "next_criterion", "verified", "unverified", "contradicted", "contradictions"):
                assert getattr(plain, name) == getattr(covered, name), name
            for before, after in zip(plain.phases, covered.phases):
                assert before.complete == after.complete
                assert [c.met for c in before.criteria] == [c.met for c in after.criteria]
                assert [c.results for c in before.criteria] == [c.results for c in after.criteria]


# --- the moving tree: said in the header, never a verdict ----------------------------


def test_changed_files_land_on_the_report_and_in_one_header_line():
    report = build(STORY, INPUTS, changed=["src/app/report.py"])
    assert report.changed == ["src/app/report.py"]
    assert header_lines(report)[4] == (
        "Changed during the run: 1 file -- src/app/report.py; "
        "a failing check on one is inconclusive -- run again"
    )
    assert "Changed during the run" not in render_text(build(STORY, INPUTS))


def test_the_changed_line_folds_after_three_files_and_names_no_verdict():
    files = [f"src/{i}.py" for i in range(5)]
    [line] = [line for line in header_lines(build(STORY, INPUTS, changed=files)) if line.startswith("Changed")]
    assert line.startswith("Changed during the run: 5 files -- src/0.py, src/1.py, src/2.py and 2 more;")
    assert not re.search(r"\b(VERIFIED|UNVERIFIED|CONTRADICTED)\b", line, re.IGNORECASE)
    [line] = [line for line in header_lines(build(STORY, INPUTS, changed=files[:4])) if line.startswith("Changed")]
    assert "src/2.py and 1 more;" in line


def test_json_carries_changed_and_an_older_document_without_it_still_loads():
    data = json.loads(render_json(build(STORY, INPUTS, changed=["a.py"])))
    assert data["schema_version"] == 12 and data["changed"] == ["a.py"]
    data["schema_version"] = 3
    del data["changed"]
    assert Report.model_validate(data).changed == []


# --- the probes: stated in the header, never a verdict -------------------------------


def probe(outcome: str, criterion: int = 1) -> Probed:
    return Probed(
        phase=2,
        criterion=criterion,
        argv=("pytest", "tests/test_report.py"),
        path="src/app/report.py",
        symbol="def render",
        outcome=outcome,
        detail=f"{outcome}: a detail",
    )


def test_probes_land_on_the_report_and_in_one_header_line():
    probes = [probe("load-bearing"), probe("load-bearing"), probe("hollow"), probe("not probed")]
    report = build(STORY, INPUTS, probes=probes)
    assert report.probes == probes
    assert "Probed: 2 load-bearing   1 hollow (2.1)   1 not probed (2.1)" in header_lines(report)
    assert not any(line.startswith("Probed") for line in header_lines(build(STORY, INPUTS)))


def test_the_probed_line_leaves_out_a_count_of_zero_and_names_no_verdict():
    [line] = [
        line for line in header_lines(build(STORY, INPUTS, probes=[probe("load-bearing")])) if line.startswith("Probed")
    ]
    assert line == "Probed: 1 load-bearing"
    for outcome in ("load-bearing", "hollow", "not probed"):
        assert not re.search(r"\b(VERIFIED|UNVERIFIED|CONTRADICTED)\b", outcome, re.IGNORECASE)


def test_probes_change_no_verdict_no_count_no_phase_and_no_tag():
    # The verifier discounted a hollow test before `build` ever saw the list:
    # here the outcomes are a record, copied through.
    probes = [probe("hollow"), probe("load-bearing", criterion=2), probe("not probed")]
    for results in ([], STORY, EVERYTHING):
        plain = build(results, INPUTS)
        probed = build(results, INPUTS, probes=probes)
        assert plain.model_dump(exclude={"probes"}) == probed.model_dump(exclude={"probes"})
        assert [tag(c) for p in plain.phases for c in p.criteria] == [
            tag(c) for p in probed.phases for c in p.criteria
        ]


def test_json_carries_probes_and_an_older_document_without_them_still_loads():
    data = json.loads(render_json(build(STORY, INPUTS, probes=[probe("hollow")])))
    assert data["schema_version"] == 12
    assert data["probes"][0]["outcome"] == "hollow" and data["probes"][0]["symbol"] == "def render"
    data["schema_version"] = 4
    del data["probes"]
    assert Report.model_validate(data).probes == []


def test_json_says_which_kind_of_hollow_and_a_schema_6_probe_without_it_still_loads():
    unloaded = probe("hollow").model_copy(update={"unloaded": True})
    report = build(STORY, INPUTS, probes=[probe("hollow"), unloaded, probe("load-bearing", criterion=2)])
    # Both kinds are one word in the header: either way the reader has a test to look at.
    assert "Probed: 1 load-bearing   2 hollow (2.1)" in header_lines(report)
    data = json.loads(render_json(report))
    assert [each["unloaded"] for each in data["probes"]] == [False, True, False]
    data["schema_version"] = 6
    for each in data["probes"]:
        del each["unloaded"]
    assert [each.unloaded for each in Report.model_validate(data).probes] == [False, False, False]


def test_a_probe_outcome_is_one_of_three_words():
    with pytest.raises(ValueError):
        probe("VERIFIED")


def test_a_criterion_nobody_looked_at_says_so_and_the_header_counts_it():
    report = build(STORY, INPUTS)  # nothing was proposed for 3.1
    assert report.not_proposed == [(3, 1)] and report.dropped == []
    assert report.phases[2].criteria[0].proposed == 0
    text = render_text(report)
    assert "Not proposed: 1 of 4 criteria got no claim from the model -- 3.1" in text
    assert "3.1 [not proposed] uvx samt prints a report" in text
    assert "Dropped" not in text


def test_a_criterion_the_model_proposed_and_the_gate_emptied_reads_dropped():
    report = build(STORY, INPUTS, proposed=[(1, 1), (2, 1), (2, 2), (3, 1), (3, 1)])
    assert report.not_proposed == [] and report.dropped == [(3, 1)]
    assert report.phases[2].criteria[0].proposed == 2
    text = render_text(report)
    assert "Dropped: 3.1 -- every claim failed the gate (see warnings)" in text
    assert "3.1 [dropped] uvx samt prints a report" in text
    assert "Not proposed" not in text


def test_the_next_step_says_when_nobody_looked_at_it():
    # The shape of the run that exposed this: every claim on 1.1, all of them
    # VERIFIED, nothing else. The next step is 2.1 by the arithmetic, and the
    # report must not present it as a gap this run found.
    results = [verified(1, 1), verified(1, 1), verified(1, 1)]
    report = build(results, INPUTS, proposed=[(1, 1)] * 3)
    assert report.current_phase == 2 and report.next_criterion == (2, 1)
    assert report.not_proposed == [(2, 1), (2, 2), (3, 1)]
    text = render_text(report)
    assert "Next: 2.1 src/app/report.py exists and defines def render -- not proposed this run" in text
    assert "Not proposed: 3 of 4 criteria got no claim from the model -- 2.1, 2.2, 3.1" in text
    # And the same run's verdict counts are what they were: three VERIFIED.
    assert (report.verified, report.unverified, report.contradicted) == (3, 0, 0)


def test_a_next_step_the_model_did_look_at_carries_no_note():
    text = render_text(build(STORY, INPUTS, proposed=[(1, 1), (2, 1), (2, 2)]))
    assert "Next: 2.1 src/app/report.py exists and defines def render\n" in text


def test_a_command_criterion_that_could_not_run_is_not_run_rather_than_not_proposed():
    # Without --run-tests the command criterion is already labelled as not
    # run; counting it as "not proposed" too would blame the model for the
    # user's flag. Only the file criterion is something this run could see.
    report = build([], make_inputs(phases=COMMAND_PHASES))
    assert report.not_proposed == [(2, 1)]
    text = render_text(report)
    assert "Not proposed: 1 of 1 criteria got no claim from the model -- 2.1" in text
    assert "1.1 [not run: pass --run-tests]" in text


def test_a_placeholder_is_a_placeholder_and_never_not_proposed():
    phases = [Phase(title="Phase 1", criteria=["TODO: write the first criterion"])]
    report = build([], make_inputs(phases=phases))
    assert report.not_proposed == [] and report.dropped == []
    text = render_text(report)
    assert "1.1 [placeholder] TODO: write the first criterion" in text
    assert "Not proposed" not in text


# --- a criterion that quotes a symbol is met only once that symbol was checked -------


def contains_result(
    phase: int, criterion: int, path: str, text: str, verdict: Verdict = Verdict.VERIFIED
) -> ClaimResult:
    from samt.models import ContainsEvidence, EvidenceCheck

    evidence = ContainsEvidence(type="contains", path=path, text=text)
    ok = verdict is Verdict.VERIFIED
    return ClaimResult(
        claim=Claim(statement=f"{path} contains {text}", evidence=[evidence], phase=phase, criterion=criterion),
        verdict=verdict,
        checks=[EvidenceCheck(evidence=evidence, ok=ok, detail=f"{path} {'contains' if ok else 'does not contain'} {text!r}")],
    )


SYMBOL_GOAL = [
    Phase(title="Phase 1", criteria=["`src/app/models.py` defines `class Claim`: claims exist"]),
]


def test_a_symbol_criterion_is_not_met_on_the_file_alone():
    from samt.report import SYMBOL_NOT_CLAIMED, tag, unchecked_symbols

    report = build([verified(1, 1)], make_inputs(phases=SYMBOL_GOAL))
    criterion = report.phases[0].criteria[0]
    assert criterion.met is False
    assert tag(criterion) == SYMBOL_NOT_CLAIMED
    assert unchecked_symbols(criterion.text, criterion.results) == ["class Claim"]
    assert report.current_phase == 1 and report.next_criterion == (1, 1)
    # Not a verdict: the counts are the verdicts' own, and nothing failed.
    assert (report.verified, report.unverified, report.contradicted) == (1, 0, 0)


def test_a_symbol_criterion_is_met_when_a_verified_contains_carries_the_symbol():
    checked = contains_result(1, 1, "src/app/models.py", "class Claim")
    report = build([verified(1, 1), checked], make_inputs(phases=SYMBOL_GOAL))
    assert report.phases[0].criteria[0].met is True
    assert report.current_phase is None

    bare = contains_result(1, 1, "src/app/models.py", "Claim")
    assert build([bare], make_inputs(phases=SYMBOL_GOAL)).phases[0].criteria[0].met is True


def test_a_symbol_checked_on_the_wrong_file_or_a_failed_check_does_not_count():
    from samt.report import NOT_MET, SYMBOL_NOT_CLAIMED, tag

    elsewhere = contains_result(1, 1, "src/app/other.py", "class Claim")
    report = build([elsewhere], make_inputs(phases=SYMBOL_GOAL))
    assert tag(report.phases[0].criteria[0]) == SYMBOL_NOT_CLAIMED

    failed = contains_result(1, 1, "src/app/models.py", "class Claim", Verdict.UNVERIFIED)
    report = build([failed], make_inputs(phases=SYMBOL_GOAL))
    assert tag(report.phases[0].criteria[0]) == NOT_MET  # a failed claim is a failed claim


def test_every_quoted_symbol_must_be_checked_not_just_one():
    from samt.report import SYMBOL_NOT_CLAIMED, tag, unchecked_symbols

    goal = [Phase(title="Phase 1", criteria=["`src/app/models.py` defines `class Claim` and `def check`"])]
    one = contains_result(1, 1, "src/app/models.py", "class Claim")
    report = build([one], make_inputs(phases=goal))
    criterion = report.phases[0].criteria[0]
    assert tag(criterion) == SYMBOL_NOT_CLAIMED
    assert unchecked_symbols(criterion.text, criterion.results) == ["def check"]
    both = contains_result(1, 1, "src/app/models.py", "def check")
    assert build([one, both], make_inputs(phases=goal)).phases[0].criteria[0].met is True


def test_an_unquoted_symbol_changes_nothing_about_met():
    # The documented limit, pinned: prose is not an anchor, so the file alone
    # still meets it, exactly as before.
    goal = [Phase(title="Phase 1", criteria=["src/app/models.py defines class Claim"])]
    assert build([verified(1, 1)], make_inputs(phases=goal)).phases[0].criteria[0].met is True


def test_a_guard_that_quotes_a_symbol_holds_only_once_the_symbol_was_checked():
    from samt.report import GUARD_HOLDS, SYMBOL_NOT_CLAIMED, tag

    goal = [Phase(title="Phase 1", criteria=["guard: `src/app/models.py` defines `class Claim`: kept"])]
    on_file = build([verified(1, 1)], make_inputs(phases=goal)).phases[0].criteria[0]
    assert tag(on_file) == SYMBOL_NOT_CLAIMED
    checked = contains_result(1, 1, "src/app/models.py", "class Claim")
    assert tag(build([checked], make_inputs(phases=goal)).phases[0].criteria[0]) == GUARD_HOLDS


PAIRED_GOAL = [
    Phase(title="Phase 1", criteria=["`pytest tests/` passes and `src/app/models.py` defines `class Claim`"]),
]


def test_a_paired_line_whose_command_ran_is_waiting_for_its_symbol_and_says_so():
    # Found live on this repo's 18.1: "[command not claimed]" above a VERIFIED
    # claim for that very command. The command was claimed; the symbol was not.
    from samt.report import COMMAND_NOT_CLAIMED, MET, SYMBOL_NOT_CLAIMED, tag

    command_only = build([ran(1, 1)], make_inputs(phases=PAIRED_GOAL), run_enabled=True)
    line = command_only.phases[0].criteria[0]
    assert not line.met and tag(line) == SYMBOL_NOT_CLAIMED

    symbol_only = build(
        [contains_result(1, 1, "src/app/models.py", "class Claim")], make_inputs(phases=PAIRED_GOAL), run_enabled=True
    )
    line = symbol_only.phases[0].criteria[0]
    assert not line.met and tag(line) == COMMAND_NOT_CLAIMED

    both = build(
        [ran(1, 1), contains_result(1, 1, "src/app/models.py", "class Claim")],
        make_inputs(phases=PAIRED_GOAL),
        run_enabled=True,
    )
    assert tag(both.phases[0].criteria[0]) == MET


def test_a_command_line_full_of_backticked_prose_is_met_by_its_command():
    # Keys, a command, a flag and a tag in backticks are not symbols: nothing
    # is left unchecked once the command ran.
    from samt.report import MET, tag, unchecked_symbols

    text = (
        "`pytest tests/` passes: `r` calls the model once, `samt .` loads nothing, `--run` is typed, "
        "and a file report.py never named reads `[unexamined]`"
    )
    report = build([ran(1, 1)], make_inputs(phases=[Phase(title="Phase 1", criteria=[text])]), run_enabled=True)
    line = report.phases[0].criteria[0]
    assert unchecked_symbols(text, line.results) == []
    assert line.met and tag(line) == MET and report.current_phase is None


def test_tag_precedence_the_most_specific_fact_wins():
    from samt.models import CriterionReport
    from samt.report import (
        COMMAND_NOT_CLAIMED,
        DROPPED,
        MET,
        NOT_MET,
        NOT_PROPOSED,
        NOT_RUN,
        PLACEHOLDER_TAG,
        SYMBOL_NOT_CLAIMED,
        tag,
    )

    def criterion(**fields) -> CriterionReport:
        base = {"number": 1, "text": "src/app/x.py exists", "met": False}
        return CriterionReport(**{**base, **fields})

    assert tag(criterion(text="TODO: later", results=[verified(1, 1)])) == PLACEHOLDER_TAG
    assert tag(criterion(verifiable=False, results=[unverified(1, 1)])) == NOT_RUN
    assert tag(criterion(met=True, results=[verified(1, 1)])) == MET
    # A verdict beats coverage: the model looked, whatever `proposed` says.
    assert tag(criterion(results=[unverified(1, 1)], proposed=0)) == NOT_MET
    # Every claim passed and the line is still not met: `build` had a reason,
    # and the tag names it by the line's shape -- a command, else a symbol.
    command = "`pytest tests/` passes"
    assert tag(criterion(text=command, results=[verified(1, 1)], proposed=0)) == COMMAND_NOT_CLAIMED
    symbol = "`src/app/x.py` defines `def x`"
    assert tag(criterion(text=symbol, results=[verified(1, 1)], proposed=0)) == SYMBOL_NOT_CLAIMED
    assert tag(criterion(proposed=2)) == DROPPED
    assert tag(criterion()) == NOT_PROPOSED


def test_json_carries_coverage_per_criterion_and_per_report():
    data = json.loads(render_json(build(STORY, INPUTS, proposed=[(1, 1), (2, 1), (2, 2)])))
    assert [c["proposed"] for p in data["phases"] for c in p["criteria"]] == [1, 1, 1, 0]
    assert data["not_proposed"] == [[3, 1]] and data["dropped"] == []
    Report.model_validate(data)


def test_an_older_report_document_still_loads():
    # A schema_version 2 document -- a history entry from before coverage --
    # has none of the new keys and must still read: every one has a default.
    data = json.loads(render_json(build(STORY, INPUTS)))
    data["schema_version"] = 2
    for phase in data["phases"]:
        for criterion in phase["criteria"]:
            del criterion["proposed"]
    del data["not_proposed"], data["dropped"]
    older = Report.model_validate(data)
    assert older.not_proposed == [] and older.phases[2].criteria[0].proposed == 0


# --- guards: watched, never counted ---------------------------------------------------

GUARDED = [
    Phase(
        title="Core",
        criteria=[
            "guard: src/app/models.py defines class Claim",
            "guard: src/app/cli.py defines def main",
            "src/app/report.py exists and defines def render",
        ],
    ),
    Phase(title="Ship", criteria=["src/app/ship.py exists"]),
]
GUARDED_INPUTS = make_inputs(GUARDED, current_phase="Phase 1")


def test_a_guard_holds_or_is_broken_and_never_moves_the_phase():
    report = build([verified(1, 1), unverified(1, 2), verified(1, 3, "src/app/report.py")], GUARDED_INPUTS)
    assert [tag(c) for c in report.phases[0].criteria] == [GUARD_HOLDS, GUARD_BROKEN, MET]
    # `met` is the evidence's word on every line; `complete` counts only what is to reach.
    assert [c.met for c in report.phases[0].criteria] == [True, False, True]
    assert report.phases[0].complete is True
    assert report.current_phase == 2 and report.next_criterion == (2, 1)
    text = render_text(report)
    assert text.startswith("Current phase: 2 of 2 -- Ship")
    assert "Verified 2   Unverified 1\nGuards: 1 hold   1 BROKEN\n" in text
    # The guards are on their own line and in no bucket of the criteria line.
    reach = sum(1 for phase in GUARDED for text_ in phase.criteria if not text_.lstrip().startswith("guard:"))
    assert criteria_counts(report) == (1, 0, reach - 1, reach)
    assert f"Criteria: 1 of {reach} met   {reach - 1} unexamined\nVerified 2" in text
    assert "  1.2 [guard BROKEN] guard: src/app/cli.py defines def main" in text
    assert "  1.1 [guard holds] guard: src/app/models.py defines class Claim" in text
    assert "Phase 1 -- Core  [complete]" in text


def test_a_phase_of_guards_alone_is_complete_and_the_next_step_skips_guards():
    inputs = make_inputs(
        [
            Phase(title="Core", criteria=["guard: src/app/models.py defines class Claim"]),
            Phase(title="Ship", criteria=["guard: src/app/cli.py exists", "src/app/ship.py exists"]),
        ],
        "Phase 1",
    )
    report = build([unverified(1, 1, "src/app/models.py"), unverified(2, 1)], inputs)
    assert report.phases[0].complete is True and report.current_phase == 2
    assert report.next_criterion == (2, 2)
    assert [tag(c) for phase in report.phases for c in phase.criteria] == [GUARD_BROKEN, GUARD_BROKEN, NOT_PROPOSED]
    assert "Guards: 2 BROKEN" in render_text(report)


def test_a_guard_nobody_looked_at_wears_the_coverage_tags_and_a_command_guard_is_not_run():
    inputs = make_inputs(
        [Phase(title="Core", criteria=["guard: src/app/models.py defines class Claim", "guard: pytest tests/ passes"])],
        "Phase 1",
    )
    report = build([], inputs, proposed=[(1, 1)])
    assert [tag(c) for c in report.phases[0].criteria] == [DROPPED, NOT_RUN]
    assert "Guards: 2 unexamined" in render_text(report)
    assert "Guards:" not in render_text(build([], INPUTS))


def test_the_guard_prefix_changes_no_verdict_no_met_and_no_count():
    stripped = make_inputs(
        [Phase(title=p.title, criteria=[c.removeprefix("guard: ") for c in p.criteria]) for p in GUARDED],
        "Phase 1",
    )
    stories = (
        [],
        [verified(1, 1)],
        [verified(1, 1), unverified(1, 2), verified(1, 3, "src/app/report.py")],
        [unverified(1, 1, "src/app/models.py"), contradicted(1, 3)],
    )
    for results in stories:
        with_guards = build(results, GUARDED_INPUTS)
        plain = build(results, stripped)
        for name in ("verified", "unverified", "contradicted", "contradictions"):
            assert getattr(with_guards, name) == getattr(plain, name), name
        for guarded, bare in zip(with_guards.phases, plain.phases):
            assert [c.met for c in guarded.criteria] == [c.met for c in bare.criteria]
            assert [c.results for c in guarded.criteria] == [c.results for c in bare.criteria]


# --- what timed out: said in the header, never a verdict ------------------------------


def test_timed_out_criteria_land_on_the_report_and_in_one_header_line():
    report = build(STORY, INPUTS, timed_out=[(2, 1)], timeout=120)
    assert report.timed_out == [(2, 1)] and report.timeout == 120
    assert (
        "Timed out at 120s: 2.1 -- its command did not finish; "
        "pass --timeout SECONDS to give it longer, or samt setup --timeout SECONDS to remember it"
    ) in header_lines(report)
    several = build(STORY, INPUTS, timed_out=[(1, 1), (2, 1)], timeout=7.5)
    assert (
        "Timed out at 7.5s: 1.1, 2.1 -- their commands did not finish; "
        "pass --timeout SECONDS to give them longer, or samt setup --timeout SECONDS to remember it"
    ) in header_lines(several)
    assert "Timed out" not in render_text(build(STORY, INPUTS))


def test_a_criterion_quoting_a_source_kind_with_no_outline_is_named_in_one_header_line():
    # Finding 4 of the audit (2026-10-08): a project in a language Samt does
    # not outline could only be verified on files and commands, and the user
    # was never told. Read off the goal's words; display, never a verdict.
    phases = [
        Phase(title="Core", criteria=["`src/Main.scala` defines `object Main`", "`README.md` documents the run"]),
        Phase(title="More", criteria=["`lib/x.dart` exists and `lib/y.scala` exists", "`src/app.py` defines `def run`"]),
    ]
    report = build([], make_inputs(phases=phases))
    assert report.not_outlined == [(1, 1), (2, 1)]
    assert report.not_outlined_kinds == [".dart", ".scala"]
    assert (
        "Not outlined: 1.1, 2.1 name .dart and .scala files -- "
        "no symbol can be checked there, only that a file exists and a quoted command"
    ) in header_lines(report)
    one = build([], make_inputs(phases=[Phase(title="Core", criteria=["`src/Main.scala` defines `object Main`"])]))
    assert "Not outlined: 1.1 names .scala files -- " in "\n".join(header_lines(one))
    plain = build([], INPUTS)
    assert plain.not_outlined == [] and plain.not_outlined_kinds == []
    assert "Not outlined" not in render_text(plain)
    # An unquoted mention is prose, as it is to every other reader of a line.
    prose = build([], make_inputs(phases=[Phase(title="Core", criteria=["src/Main.scala has a Main object"])]))
    assert prose.not_outlined == []


def test_no_shipped_sample_project_quotes_a_source_kind_with_no_outline():
    # So no expected report moves for this line, and the measure's projects
    # are all in languages the outline reads.
    from samt import measure
    from samt.loader import load
    from samt.report import unoutlined_criteria

    for name in measure.goldens():
        assert unoutlined_criteria(load(measure.GOLDENS / name)) == [], name


def test_the_timed_out_line_names_no_verdict_and_changes_nothing_else():
    for results in ([], STORY, EVERYTHING):
        plain = build(results, INPUTS)
        timed = build(results, INPUTS, timed_out=[(1, 1)], timeout=120)
        assert plain.model_dump(exclude={"timed_out", "timeout"}) == timed.model_dump(
            exclude={"timed_out", "timeout"}
        )
        [line] = [line for line in header_lines(timed) if line.startswith("Timed out")]
        assert not re.search(r"\b(VERIFIED|UNVERIFIED|CONTRADICTED|met)\b", line, re.IGNORECASE)


def test_json_carries_timed_out_and_an_older_document_without_it_still_loads():
    data = json.loads(render_json(build(STORY, INPUTS, timed_out=[(2, 1)], timeout=120)))
    assert data["schema_version"] == 12
    assert data["timed_out"] == [[2, 1]] and data["timeout"] == 120
    data["schema_version"] = 7
    del data["timed_out"], data["timeout"]
    loaded = Report.model_validate(data)
    assert loaded.timed_out == [] and loaded.timeout is None


# --- the criteria line: what no model can move, above what one can -------------------
#
# Found live on 2026-10-05: the same tree read Verified 61, 71 and 99 on three
# runs, by how many claims the model chose to send. A count of claims is the
# model's; a count of criteria is the goal's. The header leads its counts
# with the second and keeps the first beneath.


def test_the_criteria_line_counts_met_not_met_and_unexamined_above_the_claim_counts():
    report = build(STORY, INPUTS)
    # 1.1 met; 2.1 and 2.2 checked and failed; 3.1 nobody looked at.
    assert criteria_counts(report) == (1, 2, 1, 4)
    lines = header_lines(report)
    assert lines[2] == "Criteria: 1 of 4 met   2 not met   1 unexamined"
    assert lines[3] == "Verified 1   Unverified 1   CONTRADICTED 1"


def test_a_bucket_with_nothing_in_it_is_left_out_and_met_is_always_said():
    assert header_lines(build(EVERYTHING, INPUTS))[1] == "Criteria: 4 of 4 met"
    assert header_lines(build([], INPUTS))[2] == "Criteria: 0 of 4 met   4 unexamined"
    failed = build([unverified(1, 1), unverified(2, 1), unverified(2, 2), unverified(3, 1)], INPUTS)
    assert header_lines(failed)[2] == "Criteria: 0 of 4 met   4 not met"


def test_three_buckets_never_two_a_line_nobody_ran_is_not_a_line_that_failed():
    inputs = make_inputs([Phase(title="Tests", criteria=["`pytest tests/` passes", "TODO: write this"])], "Phase 1")
    report = build([], inputs)
    assert [tag(c) for c in report.phases[0].criteria] == [NOT_RUN, "[placeholder]"]
    assert "Criteria: 0 of 2 met   2 unexamined" in header_lines(report)


def test_more_claims_on_the_same_criteria_move_the_claim_counts_and_not_the_criteria_line():
    few = build(EVERYTHING, INPUTS)
    many = build(EVERYTHING + [verified(1, 1, "README.md"), verified(2, 2, "README.md")], INPUTS)
    assert (few.verified, many.verified) == (4, 6)
    criteria = [line for report in (few, many) for line in header_lines(report) if line.startswith("Criteria:")]
    assert criteria == ["Criteria: 4 of 4 met"] * 2


def test_the_criteria_line_is_display_and_the_json_does_not_carry_it():
    report = build(STORY, INPUTS)
    assert "Criteria" not in render_json(report) and report.schema_version == 12
    assert not hasattr(report, "criteria")


# --- the Done line the header needs ------------------------------------------------------------
# CONTRADICTED is a Done line the disk disproves. A state file with none can
# never produce one, and a report that said nothing about it read as a project
# with nothing wrong. The header says so, once, and nothing else moves.


def empty_state(phases: list[Phase] = PHASES) -> Inputs:
    return Inputs(
        phases=phases,
        state=ProjectState(current_phase="", done=[], structure_notes="", next_step="", protected_rules=""),
    )


def test_a_state_file_with_no_done_lines_says_contradicted_cannot_fire_and_why():
    from samt.report import NO_DONE, render_text

    results = [verified(1, 1), unverified(2, 2)]
    report = build(results, empty_state())
    assert report.done_lines == 0
    lines = header_lines(report)
    assert lines[3].startswith("Verified ") and lines[4] == NO_DONE  # right under the claim counts
    assert lines[4] == (
        "Done lines: none in PROJECT_STATE.md -- CONTRADICTED cannot fire yet: "
        "it needs a Done line the disk disproves"
    )
    assert NO_DONE in render_text(report)


def test_the_done_line_is_display_only_and_absent_when_the_state_claims_something():
    results = [verified(1, 1), unverified(2, 2)]
    without, with_done = build(results, empty_state()), build(results, INPUTS)
    assert with_done.done_lines == 1
    assert not any(line.startswith("Done lines") for line in header_lines(with_done))
    # Not a verdict, not a tag, not a count, not the phase: everything else is the same.
    assert (without.verified, without.unverified, without.contradicted) == (
        with_done.verified,
        with_done.unverified,
        with_done.contradicted,
    )
    assert without.current_phase == with_done.current_phase
    assert without.next_criterion == with_done.next_criterion
    assert [c.met for p in without.phases for c in p.criteria] == [c.met for p in with_done.phases for c in p.criteria]
    assert without.model_dump(exclude={"done_lines", "state_says_current_phase"}) == with_done.model_dump(
        exclude={"done_lines", "state_says_current_phase"}
    )


def test_done_lines_is_in_the_json_and_an_older_document_reads_as_zero():
    data = json.loads(render_json(build([verified(1, 1)], empty_state())))
    assert data["done_lines"] == 0 and data["schema_version"] == 12
    older = {key: value for key, value in data.items() if key != "done_lines"}
    assert Report.model_validate(older).done_lines == 0
    assert json.loads(render_json(build(STORY, INPUTS)))["done_lines"] == 1


def test_a_criterion_that_numbers_itself_in_bold_prints_its_number_once():
    # Found 2026-12-22: `4.1 **4.1** Wire...`. The words after the key lose
    # the stars and their own number; the goal's text is left as written.
    from samt.report import goal_lines

    phases = [Phase(title="Core", criteria=["**1.1** `app.py` defines `def run`: it **runs**"])]
    assert goal_lines(phases) == ["Phase 1 -- Core", "  1.1 `app.py` defines `def run`: it runs"]
    assert phases[0].criteria[0].startswith("**1.1** ")
