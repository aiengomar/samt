"""The proposer proposes; these tests check it can do nothing else.

Nothing here touches the network. The one real response lives in
tests/fixtures/proposer_response.json, recorded once by `test_record_fixture`
(opt-in with SAMT_RECORD=1, through OpenRouter) and replayed through a fake
client that stands exactly where the SDK would. Without the fixture the replay
tests skip and say how to record it; everything else runs on hand-written
payloads.

Three groups matter most. The schema tests pin that no field shaped like a
verdict exists for the model to fill. The rejection tests pin that anything
resembling one — or anything malformed — dies on receipt. And the pass-through
tests pin that a claim about a missing file reaches the verifier untouched: the
proposer never looks at the disk, so it cannot pre-judge, and the verdict comes
from where it should.
"""

import json
import os
import sys
from pathlib import Path
from typing import Any

import httpx2
import openai
import pytest
from openai.types.chat import ChatCompletion

from samt.loader import load, parse_final_result
from samt.models import Claim, Inputs, ProjectState, Verdict
from samt.proposer import (
    GUESSED,
    NOT_QUOTED,
    RUN_OFF,
    KEY_ENV,
    MODEL,
    MODEL_ENV,
    SYSTEM,
    TOOL_NAME,
    NOTHING_TO_PROPOSE,
    Proposed,
    ProposerError,
    _VERDICT_WORDS,
    quotable,
    statement_of,
    admit_claim,
    askable,
    build_request,
    chat_completion_body,
    checkable,
    expected_keys,
    make_client,
    nothing_to_check,
    parse_proposal,
    propose,
    tool_schema,
)
from samt import providers
from samt.providers import PROVIDERS
from samt.proposer import OPENROUTER_URL
from samt.trust import Price
from samt.proposer import (  # bound at collection time: a boundary test re-imports the module, and these must stay the CLI's
    UNNAMED,
    TimedOut,
    complete,
    has_key,
    listed_price,
    resolve_model,
    retries_of,
)
from samt.snapshot import render, take
from samt.verifier import verify

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "proposer_response.json"
RECORD_COMMAND = "SAMT_RECORD=1 uv run pytest tests/test_proposer.py -k record -s"
SECRET = "sk-or-v1-TESTSECRET"

# The Done section claims this file; the sample project deliberately lacks it.
PLANTED = "src/app/report.py"

FINAL_RESULT = """\
# FINAL_RESULT — app

## Phase 1 — Data model
- src/app/models.py defines class Claim with a check method

## Phase 2 — Report
- src/app/report.py exists and defines def render
- README.md documents the report command
"""

PROJECT_STATE = f"""\
# PROJECT_STATE — app

## Current phase
Phase 2

## Done
- src/app/models.py — Claim with check()
- {PLANTED} — render() writes the report

## Structure notes
src layout.

## Next step
Wire the CLI.

## Protected rules
See CLAUDE.md.
"""


@pytest.fixture(autouse=True)
def _no_model_override(monkeypatch):
    """The developer's shell must not change what these tests compare against."""
    monkeypatch.delenv(MODEL_ENV, raising=False)


def write(root: Path, path: str, text: str) -> None:
    location = root / path
    location.parent.mkdir(parents=True, exist_ok=True)
    location.write_text(text, encoding="utf-8")


def sample_project(root: Path) -> tuple[Path, Inputs, str]:
    """The project the fixture was recorded against: two phases, one planted lie."""
    write(root, "FINAL_RESULT.md", FINAL_RESULT)
    write(root, "PROJECT_STATE.md", PROJECT_STATE)
    write(root, "src/app/__init__.py", "")
    write(root, "src/app/models.py", "class Claim:\n    def check(self):\n        return True\n")
    write(root, "README.md", "# app\n")
    return root, load(root), render(take(root))


@pytest.fixture
def project(tmp_path: Path) -> tuple[Path, Inputs, str]:
    return sample_project(tmp_path)


class _Completions:
    def __init__(self, completion: ChatCompletion | None, error: Exception | None):
        self.completion = completion
        self.error = error
        self.calls: list[dict[str, Any]] = []

    def create(self, **kwargs: Any) -> ChatCompletion:
        self.calls.append(kwargs)
        if self.error is not None:
            raise self.error
        assert self.completion is not None
        return self.completion


class _Chat:
    def __init__(self, completions: _Completions):
        self.completions = completions


class FakeClient:
    """Stands where `openai.OpenAI(...)` would: same `.chat.completions.create`, no network."""

    def __init__(self, completion: ChatCompletion | None = None, error: Exception | None = None):
        self.chat = _Chat(_Completions(completion, error))

    @property
    def calls(self) -> list[dict[str, Any]]:
        return self.chat.completions.calls


def completion_with(
    message: dict[str, Any],
    finish_reason: str = "tool_calls",
    *,
    choice_extra: dict[str, Any] | None = None,
    top_extra: dict[str, Any] | None = None,
    choices: list[dict[str, Any]] | None = None,
) -> ChatCompletion:
    """A chat completion as OpenRouter would return it, validated by the SDK's type."""
    choice = {
        "index": 0,
        "message": {"role": "assistant", "content": None, **message},
        "finish_reason": finish_reason,
        **(choice_extra or {}),
    }
    body = {
        "id": "gen-test",
        "object": "chat.completion",
        "created": 0,
        "model": MODEL,
        "choices": [choice] if choices is None else choices,
        "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
        **(top_extra or {}),
    }
    return ChatCompletion.model_validate(body)


def raw_tool_call(
    arguments: str, name: str = TOOL_NAME, finish_reason: str = "tool_calls"
) -> ChatCompletion:
    """A tool call whose arguments are whatever string the model produced."""
    call = {"id": "call_test", "type": "function", "function": {"name": name, "arguments": arguments}}
    return completion_with({"tool_calls": [call]}, finish_reason)


def tool_call(payload: Any, name: str = TOOL_NAME, finish_reason: str = "tool_calls") -> ChatCompletion:
    return raw_tool_call(json.dumps(payload), name, finish_reason)


def claim(**overrides: Any) -> dict[str, Any]:
    """A valid claim payload about the sample project, with fields overridden."""
    base = {
        "statement": "src/app/models.py defines Claim",
        "evidence": [{"type": "contains", "path": "src/app/models.py", "text": "class Claim"}],
        "phase": 1,
        "criterion": 1,
    }
    return {**base, **overrides}


def proposal(*claims: dict[str, Any]) -> dict[str, Any]:
    """Claims as the tool schema wants them: grouped under their criterion's key.

    Each claim dict carries `phase` and `criterion` the way the tests have
    always written them; here they become the key, and the wire claim is what
    is left. A claim without numbers has no key to sit under -- write that
    payload by hand.
    """
    payload: dict[str, list[dict[str, Any]]] = {}
    for each in claims:
        key = f"{each['phase']}.{each['criterion']}"
        wire = {name: value for name, value in each.items() if name not in ("phase", "criterion")}
        payload.setdefault(key, []).append(wire)
    return payload


def only_rejection(proposed) -> str:
    """The reason a proposal of exactly one claim was left with none."""
    assert proposed.claims == [], "expected nothing to survive"
    (rejected,) = proposed.rejected
    return rejected.reason


def describe(evidence) -> str:
    """One piece of evidence for a recorder's console line: its path, or its command."""
    return getattr(evidence, "path", None) or "`" + " ".join(evidence.argv) + "`"


def recorded() -> ChatCompletion:
    return ChatCompletion.model_validate(json.loads(FIXTURE.read_text(encoding="utf-8")))


def status_error(status: int, message: str = "error") -> openai.APIStatusError:
    """An SDK error for `status`, of the class the SDK itself would raise."""
    request = httpx2.Request("POST", "https://openrouter.ai/api/v1/chat/completions")
    response = httpx2.Response(status, request=request)
    classes = {401: openai.AuthenticationError, 429: openai.RateLimitError}
    return classes.get(status, openai.APIStatusError)(message, response=response, body=None)


needs_fixture = pytest.mark.skipif(
    not FIXTURE.exists(), reason=f"no recorded response; run: {RECORD_COMMAND}"
)


def _walk(schema: Any):
    """Every (key, value) pair in a schema, at any depth."""
    if isinstance(schema, dict):
        for key, value in schema.items():
            yield key, value
            yield from _walk(value)
    elif isinstance(schema, list):
        for item in schema:
            yield from _walk(item)


def _property_names(schema: dict[str, Any]) -> set[str]:
    names: set[str] = set()
    for key, value in _walk(schema):
        if key == "properties":
            names |= set(value)
    return names


# --- the schema is the guardrail ---------------------------------------------


def sample_inputs() -> Inputs:
    """The sample project's inputs without a disk: for the schema tests."""
    return Inputs(
        phases=parse_final_result(FINAL_RESULT),
        state=ProjectState(
            current_phase="Phase 2",
            done=[f"{PLANTED} — render() writes the report"],
            structure_notes="",
            next_step="",
            protected_rules="",
        ),
    )


SAMPLE_KEYS = ["1.1", "2.1", "2.2"]
"""Every criterion of the sample goal, as the schema keys it."""


def test_schema_has_no_field_shaped_like_a_verdict():
    verdict_shaped = {"verdict", "status", "ok", "passed", "result", "done", "verified"}
    assert _property_names(tool_schema(sample_inputs())).isdisjoint(verdict_shaped)
    text = json.dumps(tool_schema(sample_inputs()))
    for verdict in Verdict:
        assert verdict.value not in text


def test_schema_property_names_are_exactly_the_criteria_and_the_claim_contract():
    # Set equality: a new field the model may fill has to be added here on purpose.
    assert _property_names(tool_schema(sample_inputs())) == {
        *SAMPLE_KEYS, "statement", "evidence", "type", "path", "text", "argv",
    }


def test_every_object_in_the_schema_forbids_extra_keys():
    objects = [
        value
        for _, value in _walk({"root": tool_schema(sample_inputs())})
        if isinstance(value, dict) and value.get("type") == "object"
    ]
    assert len(objects) >= 5  # the proposal, the claim, and the three evidence types
    assert all(obj.get("additionalProperties") is False for obj in objects)


def test_schema_declares_exactly_the_three_evidence_types():
    consts = {value for key, value in _walk(tool_schema(sample_inputs())) if key == "const"}
    assert consts == {"file_exists", "contains", "test_passes"}


def test_schema_uses_only_keywords_strict_mode_accepts():
    keys = {key for key, _ in _walk(tool_schema(sample_inputs()))}
    assert keys.isdisjoint(
        {"minLength", "maxLength", "pattern", "minimum", "maximum", "discriminator", "oneOf"}
    )
    assert "anyOf" in keys  # the evidence union survived the rename


def test_schema_requires_one_non_empty_entry_per_criterion():
    # Coverage is the schema's business, not the prompt's: a proposal that
    # skips a criterion cannot be constructed under strict function calling.
    schema = tool_schema(sample_inputs())
    assert schema["required"] == SAMPLE_KEYS
    assert list(schema["properties"]) == SAMPLE_KEYS
    assert schema["additionalProperties"] is False
    for key in SAMPLE_KEYS:
        entry = schema["properties"][key]
        assert entry["type"] == "array" and entry["minItems"] == 1
        assert entry["items"] == {"$ref": "#/$defs/Claim"}


def test_a_claim_on_the_wire_carries_no_numbers():
    # The key says which criterion; a claim that named its own would be a
    # second opinion on the matter, and the schema leaves it no field for one.
    from samt.proposer import _WireClaim

    claim_schema = tool_schema(sample_inputs())["$defs"]["Claim"]
    assert set(claim_schema["required"]) == {"statement", "evidence"}
    assert set(_WireClaim.model_fields) == set(Claim.model_fields) - {"phase", "criterion"}


def test_a_placeholder_criterion_is_not_asked_about():
    inputs = sample_inputs().model_copy(
        update={
            "phases": [
                *sample_inputs().phases[:1],
                sample_inputs().phases[1].model_copy(
                    update={"criteria": ["TODO: write this one", "README.md documents the report command"]}
                ),
            ]
        }
    )
    assert tool_schema(inputs)["required"] == ["1.1", "2.2"]


# --- the request --------------------------------------------------------------


def test_request_forces_one_strict_tool(project):
    _, inputs, text = project
    request = build_request(text, inputs, "some/model")
    (tool,) = request["tools"]
    assert tool["name"] == TOOL_NAME
    assert tool["strict"] is True
    assert tool["input_schema"] == tool_schema(inputs)
    assert request["tool_choice"] == {"type": "tool", "name": TOOL_NAME}
    assert request["model"] == "some/model"


def test_prompt_never_asks_for_a_format_or_names_a_verdict(project):
    # The tool is the format. If "json" appears here, the schema has stopped
    # being the guardrail and a sentence has started doing its job.
    _, inputs, text = project
    request = build_request(text, inputs)
    system = request["system"].lower()
    assert "json" not in system
    assert "json" not in request["messages"][0]["content"].lower()
    for verdict in Verdict:
        assert verdict.value.lower() not in system


def test_prompt_carries_every_criterion_the_done_items_and_the_snapshot(project):
    _, inputs, text = project
    user = build_request(text, inputs)["messages"][0]["content"]
    for p, phase in enumerate(inputs.phases, start=1):
        assert phase.title in user
        for c, criterion in enumerate(phase.criteria, start=1):
            assert f"{p}.{c} {criterion}" in user
    for item in inputs.state.done:
        assert item in user
    assert PLANTED in user
    assert text in user


def test_request_is_byte_identical_for_identical_inputs(project):
    _, inputs, text = project
    assert build_request(text, inputs) == build_request(text, inputs)
    assert build_request(text, inputs, run_tests=True) == build_request(
        text, inputs, run_tests=True
    )


# --- test_passes: told only when it may run, kept only when quoted ------------


def test_prompt_names_test_passes_only_when_commands_may_run(project):
    _, inputs, text = project
    off = build_request(text, inputs)["system"]
    on = build_request(text, inputs, run_tests=True)["system"]
    assert "test_passes" not in off
    assert "test_passes" in on
    assert on.startswith(off)  # frozen text first: the paragraph is appended
    assert build_request(text, inputs)["tools"] == build_request(text, inputs, run_tests=True)["tools"]


def test_prompt_with_commands_still_asks_for_no_format_and_names_no_verdict(project):
    _, inputs, text = project
    system = build_request(text, inputs, run_tests=True)["system"].lower()
    assert "json" not in system
    for verdict in Verdict:
        assert verdict.value.lower() not in system


COMMAND_CRITERION = "`pytest tests/` passes with exit code 0"


@pytest.fixture
def command_project(tmp_path: Path) -> tuple[Path, Inputs, str]:
    """The sample project with a command-shaped criterion 2.3."""
    root, _, _ = sample_project(tmp_path)
    write(root, "FINAL_RESULT.md", FINAL_RESULT + f"- {COMMAND_CRITERION}\n")
    return root, load(root), render(take(root))


def command_evidence(*argv: str) -> dict[str, Any]:
    return {"type": "test_passes", "argv": list(argv)}


def test_a_command_quoted_from_its_criterion_is_kept(command_project):
    _, inputs, text = command_project
    payload = proposal(
            claim(
                statement="the tests pass",
                evidence=[command_evidence("pytest", "tests/")],
                phase=2,
                criterion=3,
            )
        )
    proposed = parse_proposal(payload, inputs, text, run_tests=True)
    (kept,) = proposed.claims
    assert kept.evidence[0].argv == ("pytest", "tests/")
    assert proposed.pruned == [] and proposed.rejected == []


@pytest.mark.parametrize(
    "argv",
    [
        ("pytest", "tests"),  # a prefix of a token is not the token
        ("pytest", "-x", "tests/"),  # extended
        ("pytest", "tests/", "-q"),  # extended
        ("uv", "run", "pytest", "tests/"),  # wrapped: not what the criterion says
        ("python", "-m", "pytest", "tests/"),
    ],
    ids=lambda argv: " ".join(argv),
)
def test_a_command_not_quoted_word_for_word_is_pruned(command_project, argv):
    _, inputs, text = command_project
    payload = proposal(
            claim(
                statement="the tests pass",
                evidence=[command_evidence(*argv), exists("src/app/models.py")],
                phase=2,
                criterion=3,
            )
        )
    proposed = parse_proposal(payload, inputs, text, run_tests=True)
    (kept,) = proposed.claims
    assert [each.type for each in kept.evidence] == ["file_exists"]
    (pruned,) = proposed.pruned
    assert (pruned.path, pruned.text) == (None, " ".join(argv))
    assert pruned.reason == NOT_QUOTED


def test_a_command_under_another_criterion_is_not_quoted(command_project):
    # The command exists in the goal — under 2.3. Attached to 2.1 it is a guess.
    _, inputs, text = command_project
    payload = proposal(
            claim(
                statement="the tests pass",
                evidence=[command_evidence("pytest", "tests/")],
                phase=2,
                criterion=1,
            )
        )
    assert NOT_QUOTED in only_rejection(parse_proposal(payload, inputs, text, run_tests=True))


def test_quoting_ignores_backticks_and_wrapped_whitespace():
    from samt.proposer import _quoted

    assert _quoted("uv run pytest tests/", "`uv run pytest tests/` passes")
    assert _quoted("uv run pytest tests/", "run  `uv run\n  pytest tests/`, green")
    assert not _quoted("pytest tests", "`pytest tests/` passes")
    assert not _quoted("pytest", "`pytest-cov` is installed")
    assert _quoted("pytest", "`pytest` passes")


def test_without_run_tests_every_command_is_withheld_even_when_quoted(command_project):
    # Layer one: the user did not opt in, so nothing reaches the verifier. The
    # claim that had nothing else is *withheld*, not rejected: the model did
    # what a flag-off run allows, and the report says once, per criterion,
    # that it was not run. No warning names it.
    _, inputs, text = command_project
    payload = proposal(
            claim(
                statement="the tests pass",
                evidence=[command_evidence("pytest", "tests/")],
                phase=2,
                criterion=3,
            ),
            claim(),
        )
    proposed = parse_proposal(payload, inputs, text)
    assert len(proposed.claims) == 1
    assert proposed.rejected == [] and proposed.pruned == []
    assert proposed.withheld == [(2, 3)]
    assert proposed.proposed_for == [(1, 1), (2, 3)]  # the model looked at both


def test_a_command_beside_file_evidence_is_pruned_quietly_without_the_flag(command_project):
    _, inputs, text = command_project
    payload = proposal(
        claim(
            statement="the tests pass and the file is there",
            evidence=[command_evidence("pytest", "tests/"), {"type": "file_exists", "path": "src/app/models.py"}],
            phase=2,
            criterion=3,
        )
    )
    proposed = parse_proposal(payload, inputs, text)
    (kept,) = proposed.claims
    assert [each.type for each in kept.evidence] == ["file_exists"]
    (pruned,) = proposed.pruned
    assert pruned.reason == RUN_OFF  # recorded for `check_claim`; the CLI says nothing
    assert proposed.withheld == []


def test_only_a_claim_that_was_nothing_but_a_command_is_withheld(command_project):
    # A command plus a guess is a rejection like any other: the guess was the
    # model's, and the reason must name it.
    _, inputs, text = command_project
    payload = proposal(
        claim(
            statement="the tests pass",
            evidence=[command_evidence("pytest", "tests/"), contains("src/app/models.py", "def nope")],
            phase=2,
            criterion=3,
        )
    )
    proposed = parse_proposal(payload, inputs, text)
    assert proposed.withheld == []
    assert GUESSED in only_rejection(proposed)


def test_a_command_off_the_allowlist_fails_the_schema_gate(command_project):
    # Rule 2: not pruned, not rejected by prose — the claim does not parse.
    _, inputs, text = command_project
    payload = proposal(
            claim(
                statement="x",
                evidence=[command_evidence("rm", "-rf", "tests/")],
                phase=2,
                criterion=3,
            ),
            claim(),
        )
    proposed = parse_proposal(payload, inputs, text, run_tests=True)
    (dropped,) = proposed.rejected
    assert "allowed test runner" in dropped.reason


# --- the wire shape -----------------------------------------------------------


def test_wire_body_is_one_strict_function_forced_by_tool_choice(project):
    _, inputs, text = project
    body = chat_completion_body(build_request(text, inputs, "some/model"))
    (tool,) = body["tools"]
    assert tool["type"] == "function"
    assert tool["function"]["name"] == TOOL_NAME
    assert tool["function"]["strict"] is True
    assert tool["function"]["parameters"] == tool_schema(inputs)
    assert body["tool_choice"] == {"type": "function", "function": {"name": TOOL_NAME}}
    assert body["model"] == "some/model"


def test_wire_body_puts_the_system_prompt_first_and_routes_only_to_capable_providers(project):
    _, inputs, text = project
    request = build_request(text, inputs)
    body = chat_completion_body(request)
    assert body["messages"][0] == {"role": "system", "content": SYSTEM}
    assert body["messages"][1:] == request["messages"]
    assert body["extra_body"]["provider"]["require_parameters"] is True
    assert "thinking" not in json.dumps(body)


# --- replaying the recorded response -----------------------------------------


@needs_fixture
def test_recorded_response_replays_into_claims(project):
    _, inputs, text = project
    client = FakeClient(recorded())
    claims = propose(text, inputs, client=client).claims
    assert claims
    assert all(isinstance(each, Claim) for each in claims)
    # The fake sat exactly where the SDK sits: it received the whole wire body.
    assert client.calls == [chat_completion_body(build_request(text, inputs, MODEL))]


@needs_fixture
def test_every_recorded_claim_points_at_a_real_criterion(project):
    _, inputs, text = project
    for each in propose(text, inputs, client=FakeClient(recorded())).claims:
        assert 1 <= each.phase <= len(inputs.phases)
        assert 1 <= each.criterion <= len(inputs.phases[each.phase - 1].criteria)
        assert {e.type for e in each.evidence} <= {"file_exists", "contains"}


@needs_fixture
def test_recorded_claims_flow_through_the_verifier(project):
    root, inputs, text = project
    claims = propose(text, inputs, client=FakeClient(recorded())).claims
    results = verify(claims, inputs.state, root)
    assert [result.claim for result in results] == claims
    verdicts = {result.verdict for result in results}
    assert Verdict.VERIFIED in verdicts  # models.py really is there
    planted = [
        result
        for result in results
        if any(evidence.path == PLANTED for evidence in result.claim.evidence)
    ]
    # Pinned after recording: the model did claim the planted path, and the
    # verifier must call the lie by its name — the Done line, verbatim.
    assert planted, f"the recorded proposal no longer claims {PLANTED}; re-record it"
    for result in planted:
        assert result.verdict is Verdict.CONTRADICTED
        assert result.contradicted_item == inputs.state.done[1]


# --- one bad claim is dropped, not fatal --------------------------------------


def test_a_verdict_in_the_statement_keeps_the_claim_and_replaces_the_sentence(project):
    # The evidence is grounded, so the claim stands; the sentence is the
    # model deciding, so code writes it from the evidence instead. A live run
    # once dropped 8.1's only claim for "verified second look" beside a
    # command quoted word for word from the criterion, and the report fell
    # back a phase for a word.
    _, inputs, text = project
    payload = proposal(
        claim(),
        claim(statement="src/app/models.py is VERIFIED", evidence=[contains("src/app/models.py", "def check")]),
    )
    proposed = propose(text, inputs, client=FakeClient(tool_call(payload)))
    assert [each.statement for each in proposed.claims] == [
        "src/app/models.py defines Claim",
        "src/app/models.py contains def check",
    ]
    assert proposed.rejected == []
    (rewritten,) = proposed.rewritten
    assert rewritten.index == 1
    assert "reads like a verdict (VERIFIED)" in rewritten.reason
    assert rewritten.statement == "src/app/models.py is VERIFIED"


def test_a_claim_failing_the_schema_is_dropped_naming_the_field(project):
    _, inputs, text = project
    bad = claim(evidence=[{"type": "http_get", "url": "http://localhost/"}])
    proposed = propose(text, inputs, client=FakeClient(tool_call(proposal(bad, claim()))))
    assert len(proposed.claims) == 1
    (dropped,) = proposed.rejected
    assert dropped.index == 0
    assert "evidence" in dropped.reason


def test_a_claim_outside_the_goal_is_dropped_naming_the_criterion(project):
    _, inputs, text = project
    payload = proposal(claim(), claim(phase=1, criterion=2))
    proposed = propose(text, inputs, client=FakeClient(tool_call(payload)))
    assert len(proposed.claims) == 1
    assert "1.2" in proposed.rejected[0].reason


def test_survivors_keep_their_order(project):
    _, inputs, text = project
    payload = proposal(
            claim(statement="first"),
            claim(statement="second", evidence=[contains("src/app/models.py", "nonsense")]),
            claim(statement="third", evidence=[exists("src/app/models.py")]),
        )
    proposed = propose(text, inputs, client=FakeClient(tool_call(payload)))
    assert [each.statement for each in proposed.claims] == ["first", "third"]
    assert [each.index for each in proposed.rejected] == [1]


def test_a_proposal_with_no_usable_claim_is_an_empty_proposal_naming_each(project):
    # Not an error: the report says, per criterion, that every claim was
    # dropped, and each reason reaches the user as a warning. Exit 2 is for a
    # run that could produce no report at all.
    _, inputs, text = project
    payload = proposal(
        claim(evidence=[contains("src/app/models.py", "nonsense")]), claim(phase=9)
    )
    proposed = propose(text, inputs, client=FakeClient(tool_call(payload)))
    assert proposed.claims == []
    assert [(each.index, each.reason.split(":")[0]) for each in proposed.rejected] == [
        (0, "every piece of evidence was dropped"),
        (1, "names phase 9, but the goal has 2 phase(s)"),
    ]
    assert proposed.proposed_for == [(1, 1)]  # phase 9 is not coverage of this goal


def test_nothing_is_dropped_from_a_clean_proposal(project):
    _, inputs, text = project
    proposed = propose(text, inputs, client=FakeClient(tool_call(proposal(claim()))))
    assert proposed.rejected == []


# --- quoting the goal is not deciding -----------------------------------------
#
# This repository's own FINAL_RESULT.md is the fixture: its Phase 2 criterion
# names all three verdicts, which is what killed the first live run. The rule
# under test: a verdict word is tolerated exactly when the criterion the claim
# is attached to uses that word — per word, per criterion, nowhere else.

REPO = Path(__file__).resolve().parents[1]


def samt_inputs() -> Inputs:
    phases = parse_final_result((REPO / "FINAL_RESULT.md").read_text(encoding="utf-8-sig"))
    state = ProjectState(
        current_phase="Phase 3", done=[], structure_notes="", next_step="", protected_rules=""
    )
    return Inputs(phases=phases, state=state)


def samt_claim(statement: str, phase: int, criterion: int) -> dict[str, Any]:
    return {
        "statement": statement,
        "evidence": [{"type": "file_exists", "path": "src/samt/verifier.py"}],
        "phase": phase,
        "criterion": criterion,
    }


def test_the_repo_goal_really_names_the_verdicts():
    criterion = samt_inputs().phases[1].criteria[0]
    for verdict in Verdict:
        assert verdict.value in criterion


def test_quoting_the_attached_criterion_is_accepted():
    inputs = samt_inputs()
    criterion = inputs.phases[1].criteria[0]
    proposed = parse_proposal(proposal(samt_claim(criterion, 2, 1)), inputs, "")
    assert proposed.rejected == []
    assert proposed.claims[0].statement == criterion


def only_rewrite(proposed) -> str:
    """The reason a proposal of exactly one claim had its statement replaced —
    and the claim itself, still there, now says its evidence and no more."""
    (kept,) = proposed.claims
    (rewritten,) = proposed.rewritten
    assert proposed.rejected == []
    assert kept.statement == statement_of(kept.evidence)
    assert not _VERDICT_WORDS.search(kept.statement)
    return rewritten.reason


def test_the_same_words_under_another_criterion_are_a_leak():
    inputs = samt_inputs()
    criterion = inputs.phases[1].criteria[0]
    reason = only_rewrite(parse_proposal(proposal(samt_claim(criterion, 1, 1)), inputs, ""))
    assert "reads like a verdict" in reason


def test_a_verdict_asserted_under_a_silent_criterion_is_a_leak():
    payload = proposal(samt_claim("src/samt/verifier.py is VERIFIED", 1, 1))
    proposed = parse_proposal(payload, samt_inputs(), "")
    assert "VERIFIED" in only_rewrite(proposed)
    # The leak is display: the claim's grounded evidence still reaches the
    # verifier, under a sentence code wrote from it.
    assert proposed.claims[0].statement == "src/samt/verifier.py exists"
    assert proposed.rewritten[0].statement == "src/samt/verifier.py is VERIFIED"


def test_the_exemption_is_exactly_the_criterions_vocabulary():
    # The documented cost of the rule: under a criterion that itself says
    # VERIFIED, an asserted VERIFIED passes the gate. Pinned so it is a known
    # property, not an accident — and harmless to the verdict, which the
    # verifier decides and the report prints beside the statement.
    payload = proposal(samt_claim("src/samt/verifier.py is VERIFIED", 2, 1))
    assert parse_proposal(payload, samt_inputs(), "").rejected == []


def test_the_exemption_is_per_word():
    inputs = samt_inputs()
    phase_3 = inputs.phases[2].criteria[0]
    assert "CONTRADICTED" in phase_3 and "VERIFIED" not in phase_3
    quoting = proposal(samt_claim("the planted claim comes out CONTRADICTED", 3, 1))
    assert parse_proposal(quoting, inputs, "").rejected == []
    deciding = proposal(samt_claim("every claim on it is VERIFIED", 3, 1))
    assert "VERIFIED" in only_rewrite(parse_proposal(deciding, inputs, ""))


def test_quoting_is_case_insensitive_on_both_sides():
    payload = proposal(samt_claim("a failed done item yields contradicted", 2, 1))
    assert parse_proposal(payload, samt_inputs(), "").rejected == []


# --- guessed evidence is pruned, never verified -------------------------------
#
# The live defect: the model wrote `contains 'import pathlib'` for a file that
# says `from pathlib import ...`. The check failed honestly, and the Done line
# naming the file turned a guess into a false CONTRADICTED. The rule: a
# `contains` string must be a symbol the outline lists under that exact path.


def contains(path: str, text: str) -> dict[str, Any]:
    return {"type": "contains", "path": path, "text": text}


def exists(path: str) -> dict[str, Any]:
    return {"type": "file_exists", "path": path}


def test_the_live_defect_is_pruned_before_the_verifier():
    inputs = samt_inputs()
    snapshot_text = render(take(REPO))
    guessed = samt_claim("verifier.py imports pathlib and the models", 2, 1)
    guessed["evidence"] = [
        contains("src/samt/verifier.py", "import pathlib"),
        contains("src/samt/verifier.py", "import samt.models"),
    ]
    genuine = samt_claim("verifier.py defines verify", 2, 1)
    genuine["evidence"] = [contains("src/samt/verifier.py", "def verify")]
    proposed = parse_proposal(proposal(guessed, genuine), inputs, snapshot_text)
    assert [each.statement for each in proposed.claims] == ["verifier.py defines verify"]
    (dropped,) = proposed.rejected
    assert dropped.index == 0
    assert "outline" in dropped.reason
    assert "'import pathlib' in src/samt/verifier.py" in dropped.reason
    assert "'import samt.models' in src/samt/verifier.py" in dropped.reason
    # A wholly guessed claim is one dropped claim, not a claim plus two prunes.
    assert proposed.pruned == []


def test_a_mixed_claim_keeps_its_checkable_evidence(project):
    _, inputs, text = project
    payload = proposal(
            claim(
                evidence=[
                    exists("src/app/models.py"),
                    contains("src/app/models.py", "def nothing_like_this"),
                ]
            )
        )
    proposed = parse_proposal(payload, inputs, text)
    (kept,) = proposed.claims
    assert [each.type for each in kept.evidence] == ["file_exists"]
    (pruned,) = proposed.pruned
    assert (pruned.index, pruned.path, pruned.text) == (0, "src/app/models.py", "def nothing_like_this")
    assert proposed.rejected == []


def test_a_symbol_quoted_under_the_wrong_path_is_pruned(project):
    _, inputs, text = project
    # `def check` is listed under models.py; __init__.py shows nothing.
    payload = proposal(claim(evidence=[contains("src/app/__init__.py", "def check")]))
    assert "outline" in only_rejection(parse_proposal(payload, inputs, text))


def test_an_outline_symbol_matches_despite_backslashes_or_indentation(project):
    _, inputs, text = project
    payload = proposal(
            claim(
                evidence=[
                    contains("src\\app\\models.py", "  def check"),
                    contains("./src/app/models.py", "class Claim"),
                ]
            )
        )
    proposed = parse_proposal(payload, inputs, text)
    assert proposed.pruned == []
    assert len(proposed.claims[0].evidence) == 2


def test_a_bare_symbol_name_from_the_outline_is_a_quote_not_a_guess(project):
    # The second live run proposed only bare names — `check`, not `def check`.
    _, inputs, text = project
    payload = proposal(
            claim(
                evidence=[
                    contains("src/app/models.py", "check"),
                    contains("src/app/models.py", "Claim"),
                ]
            )
        )
    proposed = parse_proposal(payload, inputs, text)
    assert proposed.pruned == []
    assert len(proposed.claims[0].evidence) == 2


def test_a_bare_name_the_outline_does_not_list_is_still_pruned(project):
    _, inputs, text = project
    payload = proposal(claim(evidence=[contains("src/app/models.py", "render")]))
    assert "outline" in only_rejection(parse_proposal(payload, inputs, text))


def test_file_exists_on_an_unseen_path_is_never_pruned(project):
    _, inputs, text = project
    payload = proposal(claim(evidence=[exists("does/not/exist.py")]))
    proposed = parse_proposal(payload, inputs, text)
    assert proposed.pruned == []
    assert proposed.rejected == []


@needs_fixture
# --- a symbol the criterion quotes is grounded in the goal ---------------------------
# The outline is one source for a `contains` string; a symbol the criterion
# quotes in backticks for that file is the other. The repo's own goal quotes
# `class Claim` for src/samt/models.py in 1.1 and `def parse_final_result` for
# src/samt/loader.py; neither is in the empty outline these tests pass.


def quoting_criterion() -> int:
    """The 1-based number, in phase 1 of this repo's goal, of the line that
    quotes `class Claim` for models.py and `def parse_final_result` for loader.py."""
    phase_1 = samt_inputs().phases[0].criteria
    (index,) = [
        n for n, line in enumerate(phase_1, start=1) if "`src/samt/models.py` exists and contains `class Claim`" in line
    ]
    return index


def anchored_claim(path: str, text: str, phase: int = 1, criterion: int | None = None) -> dict[str, Any]:
    return {
        "statement": f"{path} contains {text}",
        "evidence": [contains(path, text)],
        "phase": phase,
        "criterion": quoting_criterion() if criterion is None else criterion,
    }


def test_a_symbol_the_criterion_quotes_is_kept_with_no_outline_at_all():
    inputs = samt_inputs()
    proposed = parse_proposal(proposal(anchored_claim("src/samt/models.py", "class Claim")), inputs, "")
    assert proposed.rejected == [] and proposed.pruned == []
    assert proposed.claims[0].evidence[0].text == "class Claim"


def test_the_bare_name_of_a_quoted_symbol_is_a_quote_too():
    proposed = parse_proposal(proposal(anchored_claim("src/samt/models.py", "Claim")), samt_inputs(), "")
    assert proposed.rejected == [] and proposed.pruned == []


def test_a_quoted_symbol_under_the_wrong_file_is_a_guess():
    # 1.1 pairs `class Claim` with models.py and `def parse_final_result` with
    # loader.py; the cross pair is grounded by nothing.
    swapped = anchored_claim("src/samt/loader.py", "class Claim")
    reason = only_rejection(parse_proposal(proposal(swapped), samt_inputs(), ""))
    assert GUESSED in reason


def test_a_symbol_the_criterion_never_quotes_is_still_a_guess():
    unquoted = anchored_claim("src/samt/models.py", "class Evidence")
    reason = only_rejection(parse_proposal(proposal(unquoted), samt_inputs(), ""))
    assert GUESSED in reason


def test_the_criterions_path_matches_by_trailing_slice_like_the_join():
    # The criterion says src/samt/models.py; evidence naming ./src/samt/models.py
    # or src\samt\models.py is the same file by the verifier's own rule.
    for path in ("./src/samt/models.py", "src\\samt\\models.py"):
        proposed = parse_proposal(proposal(anchored_claim(path, "class Claim")), samt_inputs(), "")
        assert proposed.pruned == [], path


# --- a statement rewritten by code says exactly what the verifier checks -------------


def test_a_pruned_claim_keeps_its_evidence_under_a_sentence_that_names_only_what_is_left(project):
    # The live case: VERIFIED beside "doctor.py contains def probe_request"
    # after the gate had pruned that very evidence. The sentence must not
    # describe a check that never happened.
    _, inputs, text = project
    mixed = claim(
        statement="src/app/models.py defines class Claim and def probe_request",
        evidence=[contains("src/app/models.py", "class Claim"), contains("src/app/models.py", "def probe_request")],
    )
    proposed = parse_proposal(proposal(mixed), inputs, text)
    (kept,) = proposed.claims
    assert [each.text for each in kept.evidence] == ["class Claim"]
    assert kept.statement == "src/app/models.py contains class Claim"
    assert "probe_request" not in kept.statement
    (rewritten,) = proposed.rewritten
    assert rewritten.reason == "lost evidence to pruning"
    assert rewritten.statement == mixed["statement"]
    assert len(proposed.pruned) == 1


def test_a_claim_nothing_was_pruned_from_keeps_the_models_sentence(project):
    _, inputs, text = project
    proposed = parse_proposal(proposal(claim()), inputs, text)
    assert proposed.rewritten == []
    assert proposed.claims[0].statement == "src/app/models.py defines Claim"


@pytest.mark.parametrize(
    "evidence, sentence",
    [
        ([exists("src/a.py")], "src/a.py exists"),
        ([contains("src/a.py", "def a")], "src/a.py contains def a"),
        (
            [{"type": "test_passes", "argv": ["uv", "run", "pytest", "tests/"]}],
            "uv run pytest tests/ exits 0",
        ),
        ([exists("src/a.py"), contains("src/a.py", "class A")], "src/a.py exists; src/a.py contains class A"),
    ],
)
def test_statement_of_renders_each_evidence_type_and_no_verdict_word(evidence, sentence):
    built = Claim(statement="x", evidence=evidence, phase=1, criterion=1).evidence
    assert statement_of(built) == sentence
    assert not _VERDICT_WORDS.search(sentence)


def test_the_recorded_proposal_covers_every_criterion_and_names_the_planted_path(project):
    # What a recording is allowed to prove: that the schema made the model look
    # at every criterion, and that the planted path is claimed with the one
    # kind of evidence that exposes the lie downstream. What it guessed on the
    # day -- and so what got pruned -- is luck; the guess rules are pinned with
    # hand-built claims in tests/test_cli.py.
    _, inputs, text = project
    proposed = propose(text, inputs, client=FakeClient(recorded()))
    assert sorted(set(proposed.proposed_for)) == [(1, 1), (2, 1), (2, 2)]
    assert proposed.notes == []
    planted = [each for each in proposed.claims if (each.phase, each.criterion) == (2, 1)]
    assert planted, "the recording must claim the planted criterion"
    assert any(
        evidence.type == "file_exists" and evidence.path == PLANTED
        for claim_ in planted
        for evidence in claim_.evidence
    )


# --- rejected on receipt ------------------------------------------------------

FATAL = {
    # The proposal's shape, judged all-or-nothing: an opinion smuggled past the
    # schema fails the run, because nothing in it can be trusted to be a claim.
    "extra key on the proposal": {**proposal(claim()), "summary": "all good"},
    "a key that is not a criterion number": {"first": proposal(claim())["1.1"]},
    "an entry that is not a list": {"1.1": proposal(claim())["1.1"][0]},
    "not an object": ["a", "list"],
}

DROPPED = {
    # One claim, judged on its own and dropped with a reason that names the
    # fault. The run goes on: the report reads `[dropped]` for the criterion,
    # the reason is a warning, and nothing is ever met on a dropped claim.
    "verdict key on a claim": (proposal(claim(verdict="VERIFIED")), "verdict"),
    "a claim carrying its own numbers": ({"1.1": [claim()]}, "phase"),
    "evidence type not in the table": (
        proposal(claim(evidence=[{"type": "http_get", "url": "http://localhost/"}])),
        "type",
    ),
    "free-text evidence": (proposal(claim(evidence=["I looked, it is fine"])), "evidence"),
    "no evidence": (proposal(claim(evidence=[])), "evidence"),
    "phase zero": (proposal(claim(phase=0)), "phase 0"),
    "phase beyond the goal": (proposal(claim(phase=3)), "phase 3"),
    "criterion beyond the phase": (proposal(claim(phase=1, criterion=2)), "criterion 1.2"),
}

REWRITTEN = {
    # A statement that decides is not dropped: its evidence is grounded, so
    # the claim is kept and the sentence is the evidence in code's words.
    # The reason names the word, upper-cased, whatever case the model used.
    "statement that is a verdict": (
        proposal(claim(statement="src/app/models.py is VERIFIED")),
        "VERIFIED",
    ),
    "lower-case verdict": (proposal(claim(statement="this one is contradicted")), "CONTRADICTED"),
}

EMPTY = {
    # Nothing to judge at all: an empty proposal with a note, never an error.
    "no claims": proposal(),
    "every entry empty": {key: [] for key in SAMPLE_KEYS},
}


@pytest.mark.parametrize("payload", FATAL.values(), ids=FATAL.keys())
def test_a_proposal_whose_shape_does_not_fit_is_an_error(project, payload):
    _, inputs, text = project
    with pytest.raises(ProposerError, match="does not fit the claim schema"):
        propose(text, inputs, client=FakeClient(tool_call(payload)))


@pytest.mark.parametrize("payload, names", DROPPED.values(), ids=DROPPED.keys())
def test_a_claim_that_does_not_fit_is_dropped_naming_the_fault(project, payload, names):
    _, inputs, text = project
    proposed = propose(text, inputs, client=FakeClient(tool_call(payload)))
    assert names in only_rejection(proposed)


@pytest.mark.parametrize("payload, names", REWRITTEN.values(), ids=REWRITTEN.keys())
def test_a_statement_that_decides_is_replaced_and_the_claim_kept(project, payload, names):
    _, inputs, text = project
    proposed = propose(text, inputs, client=FakeClient(tool_call(payload)))
    assert names in only_rewrite(proposed)


@pytest.mark.parametrize("payload", EMPTY.values(), ids=EMPTY.keys())
def test_a_proposal_with_nothing_in_it_is_empty_and_noted(project, payload):
    _, inputs, text = project
    proposed = propose(text, inputs, client=FakeClient(tool_call(payload)))
    assert proposed.claims == [] and proposed.rejected == []
    assert proposed.notes == [
        "the provider returned 0 of 3 required entries; nothing was proposed for 1.1, 2.1, 2.2"
    ]


def test_malformed_argument_text_is_rejected(project):
    # Strict mode should make this impossible; the gate does not rely on that.
    _, inputs, text = project
    with pytest.raises(ProposerError, match="malformed"):
        propose(text, inputs, client=FakeClient(raw_tool_call('{"claims": [')))


def test_prose_instead_of_a_tool_call_is_rejected(project):
    _, inputs, text = project
    completion = completion_with({"content": "Everything looks done to me."}, "stop")
    with pytest.raises(ProposerError, match="prose") as exc_info:
        propose(text, inputs, client=FakeClient(completion))
    assert "Everything looks done" in str(exc_info.value)


def test_a_call_to_some_other_tool_is_rejected(project):
    _, inputs, text = project
    with pytest.raises(ProposerError, match=TOOL_NAME):
        propose(text, inputs, client=FakeClient(tool_call(proposal(claim()), name="judge")))


def test_a_content_filter_stop_is_rejected(project):
    _, inputs, text = project
    with pytest.raises(ProposerError, match="declined"):
        propose(text, inputs, client=FakeClient(completion_with({}, "content_filter")))


def test_running_out_of_tokens_is_rejected(project):
    # Truncated arguments might still parse; the finish reason says they are partial.
    _, inputs, text = project
    completion = tool_call(proposal(claim()), finish_reason="length")
    with pytest.raises(ProposerError, match="room"):
        propose(text, inputs, client=FakeClient(completion))


def test_a_provider_error_inside_a_200_is_rejected(project):
    # OpenRouter's documented shape: HTTP 200, error object on the choice.
    _, inputs, text = project
    completion = tool_call(
        proposal(claim()),
    )
    failed = completion_with(
        {"tool_calls": completion.choices[0].message.model_dump()["tool_calls"]},
        "stop",
        choice_extra={"error": {"code": 502, "message": "Provider returned error"}},
    )
    with pytest.raises(ProposerError, match="Provider returned error"):
        propose(text, inputs, client=FakeClient(failed))


def test_a_top_level_error_inside_a_200_is_rejected(project):
    _, inputs, text = project
    completion = completion_with(
        {}, "stop", top_extra={"error": {"code": 429, "message": "Upstream overloaded"}}
    )
    with pytest.raises(ProposerError, match="Upstream overloaded"):
        propose(text, inputs, client=FakeClient(completion))


def test_a_response_with_no_choices_is_rejected(project):
    _, inputs, text = project
    with pytest.raises(ProposerError, match="no choices"):
        propose(text, inputs, client=FakeClient(completion_with({}, choices=[])))


# --- evidence about a missing file passes through ----------------------------


def test_evidence_naming_a_missing_file_passes_through_untouched(project):
    # The proposer does not look at the disk, so it cannot know the file is
    # missing — and must not try. The verifier knows.
    root, inputs, text = project
    payload = proposal(
            claim(
                statement="the report module exists",
                evidence=[{"type": "file_exists", "path": "does/not/exist.py"}],
                phase=2,
                criterion=1,
            )
        )
    (proposed,) = propose(text, inputs, client=FakeClient(tool_call(payload))).claims
    assert proposed.evidence[0].path == "does/not/exist.py"
    (result,) = verify([proposed], inputs.state, root)
    assert result.verdict is Verdict.UNVERIFIED


def test_a_claim_about_the_planted_done_item_is_contradicted_downstream(project):
    # The whole pipeline, offline: state says done, the model repeats it as a
    # claim, the disk disagrees, the verifier names the line.
    root, inputs, text = project
    payload = proposal(
            claim(
                statement="report.py is written",
                evidence=[{"type": "file_exists", "path": PLANTED}],
                phase=2,
                criterion=1,
            )
        )
    (proposed,) = propose(text, inputs, client=FakeClient(tool_call(payload))).claims
    (result,) = verify([proposed], inputs.state, root)
    assert result.verdict is Verdict.CONTRADICTED
    assert result.contradicted_item is not None
    assert PLANTED in result.contradicted_item


# --- the key ------------------------------------------------------------------


def test_missing_credentials_are_refused_before_any_client_exists(project, monkeypatch):
    monkeypatch.delenv(KEY_ENV, raising=False)
    _, inputs, text = project
    with pytest.raises(ProposerError) as exc_info:
        propose(text, inputs)  # no fake: this must fail before the SDK is touched
    assert KEY_ENV in str(exc_info.value)
    with pytest.raises(ProposerError):
        make_client()


def test_the_wire_body_carries_no_credential(project, monkeypatch):
    monkeypatch.setenv(KEY_ENV, SECRET)
    _, inputs, text = project
    assert SECRET not in json.dumps(chat_completion_body(build_request(text, inputs)))


def test_a_connection_failure_is_a_clear_error_that_leaks_nothing(project, monkeypatch):
    monkeypatch.setenv(KEY_ENV, SECRET)
    _, inputs, text = project
    request = httpx2.Request(
        "POST",
        "https://openrouter.ai/api/v1/chat/completions",
        headers={"Authorization": f"Bearer {SECRET}"},
    )
    error = openai.APIConnectionError(request=request)
    with pytest.raises(ProposerError, match="reach") as exc_info:
        propose(text, inputs, client=FakeClient(error=error))
    assert SECRET not in str(exc_info.value)
    # Not chained: the SDK exception carries the request, headers included.
    assert exc_info.value.__cause__ is None
    assert exc_info.value.__suppress_context__


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (401, KEY_ENV),
        (402, "credits"),
        (404, MODEL_ENV),
        (429, "rate limit"),
        (502, MODEL_ENV),
        (503, MODEL_ENV),
        (400, "OpenRouter error 400"),
    ],
)
def test_an_http_status_is_a_clear_error(project, status, expected):
    _, inputs, text = project
    with pytest.raises(ProposerError, match=expected) as exc_info:
        propose(text, inputs, client=FakeClient(error=status_error(status)))
    assert exc_info.value.__cause__ is None


def test_a_404_about_tool_use_names_the_model_and_the_variable(project):
    # OpenRouter's answer for a model nobody serves with tools -- the one a
    # working key hits with the wrong model. Before the 404 case existed this
    # printed raw, with no hint that the model was the thing to change.
    _, inputs, text = project
    error = status_error(404, "No endpoints found that support tool use.")
    with pytest.raises(ProposerError, match="supports tools") as exc_info:
        propose(text, inputs, client=FakeClient(error=error))
    assert MODEL in str(exc_info.value)
    assert MODEL_ENV in str(exc_info.value)


def test_a_400_for_an_unknown_model_id_names_it(project):
    # Seen live: a model id nobody serves is a 400, not a 404, and the SDK's
    # message wraps the raw body (an account id included). Say it plainly.
    _, inputs, text = project
    error = status_error(400, "Error code: 400 - {'error': {'message': 'x/y is not a valid model ID'}}")
    with pytest.raises(ProposerError, match="no model named") as exc_info:
        propose(text, inputs, client=FakeClient(error=error))
    assert MODEL in str(exc_info.value)
    assert MODEL_ENV in str(exc_info.value)
    assert "Error code" not in str(exc_info.value)


def test_a_404_for_an_unknown_model_says_to_check_the_id(project):
    _, inputs, text = project
    error = status_error(404, "No endpoints found matching your data policy.")
    with pytest.raises(ProposerError, match="no endpoint for") as exc_info:
        propose(text, inputs, client=FakeClient(error=error))
    assert "Check the model id" in str(exc_info.value)
    assert MODEL_ENV in str(exc_info.value)


def test_an_unrelated_exception_is_not_swallowed(project):
    # Only the SDK's errors are translated; a bug stays a bug.
    _, inputs, text = project
    with pytest.raises(TypeError, match="unexpected keyword"):
        propose(text, inputs, client=FakeClient(error=TypeError("unexpected keyword")))


@needs_fixture
def test_the_recorded_fixture_holds_no_credential():
    assert "sk-or" not in FIXTURE.read_text(encoding="utf-8")


# --- the model ----------------------------------------------------------------


def test_the_model_defaults_then_env_then_argument(project, monkeypatch):
    _, inputs, text = project
    completion = tool_call(proposal(claim()))

    client = FakeClient(completion)
    propose(text, inputs, client=client)
    assert client.calls[0]["model"] == MODEL

    monkeypatch.setenv(MODEL_ENV, "env/model")
    client = FakeClient(completion)
    propose(text, inputs, client=client)
    assert client.calls[0]["model"] == "env/model"

    client = FakeClient(completion)
    propose(text, inputs, client=client, model="arg/model")
    assert client.calls[0]["model"] == "arg/model"


def test_the_proposal_records_the_model_that_was_actually_asked(project, monkeypatch):
    # So a run written down later can say who proposed it. The name comes from
    # what Samt resolved and sent, never from the payload: a model does not get
    # to sign someone else's name.
    _, inputs, text = project
    client = FakeClient(tool_call(proposal(claim())))
    assert propose(text, inputs, client=client).model == MODEL

    monkeypatch.setenv(MODEL_ENV, "env/model")
    client = FakeClient(tool_call(proposal(claim())))
    assert propose(text, inputs, client=client).model == "env/model"


def test_a_goal_with_nothing_to_claim_against_names_no_model(project):
    # No model was asked, so there is no name to record.
    _, inputs, text = project
    stub = inputs.model_copy(
        update={
            "phases": [
                phase.model_copy(update={"criteria": ["TODO: write this"]})
                for phase in inputs.phases
            ]
        }
    )
    assert propose(text, stub).model is None


# --- the boundary -------------------------------------------------------------


def test_importing_the_proposer_pulls_in_no_verifier():
    # Proposing and judging stay in different import graphs, in both directions.
    for module in ("samt.proposer", "samt.verifier"):
        sys.modules.pop(module, None)
    import samt.proposer  # noqa: F401

    assert "samt.verifier" not in sys.modules


# --- the wire per provider ----------------------------------------------------
#
# The body is the OpenAI chat-completions shape for every row of the table;
# what differs is the request keys only that provider accepts, the endpoint
# the client is built for, and the words a failure is said in. The gate is
# the same whatever the wire enforced.


def _request(project):
    _, inputs, text = project
    return build_request(text, inputs, "some/model")


def test_every_provider_gets_a_strict_forced_tool_call(project):
    for name, provider in providers.PROVIDERS.items():
        body = chat_completion_body(_request(project), provider)
        (tool,) = body["tools"]
        assert tool["function"]["strict"] is True, name
        assert body["tool_choice"] == {"type": "function", "function": {"name": TOOL_NAME}}, name
        assert body["model"] == "some/model"


def test_only_openrouters_body_carries_its_two_keys(project):
    body = chat_completion_body(_request(project), providers.PROVIDERS["openrouter"])
    assert body["extra_body"] == {"provider": {"require_parameters": True}, "usage": {"include": True}}
    for name, provider in providers.PROVIDERS.items():
        if name != "openrouter":
            assert "extra_body" not in chat_completion_body(_request(project), provider), name


def test_the_body_follows_the_selected_provider_when_none_is_given(project, monkeypatch):
    monkeypatch.setenv("SAMT_PROVIDER", "openai")
    assert "extra_body" not in chat_completion_body(_request(project))
    monkeypatch.setenv("SAMT_PROVIDER", "openrouter")
    assert "extra_body" in chat_completion_body(_request(project))


def test_the_extra_body_is_a_fresh_plain_dict_each_time(project):
    body = chat_completion_body(_request(project), providers.PROVIDERS["openrouter"])
    body["extra_body"]["usage"]["include"] = False
    again = chat_completion_body(_request(project), providers.PROVIDERS["openrouter"])
    assert again["extra_body"]["usage"] == {"include": True}
    assert dict(providers.PROVIDERS["openrouter"].extra_body)["usage"] == {"include": True}


def test_the_client_is_built_for_the_selected_providers_endpoint_and_key(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "gsk-test")
    client = make_client()
    assert str(client.base_url).startswith("https://api.groq.com/openai/v1")
    assert client.api_key == "gsk-test"
    monkeypatch.setenv("SAMT_PROVIDER", "local")
    monkeypatch.setenv("SAMT_BASE_URL", "http://localhost:11434/v1")
    local = make_client()
    assert str(local.base_url).startswith("http://localhost:11434/v1")
    assert local.api_key == "none"  # no key is read for a local server


def test_a_selection_with_a_problem_is_refused_before_any_client_exists(monkeypatch):
    monkeypatch.setenv("SAMT_PROVIDER", "opnai")
    monkeypatch.setenv("OPENAI_API_KEY", "x")
    with pytest.raises(ProposerError, match="SAMT_PROVIDER=opnai names no provider"):
        make_client()
    monkeypatch.setenv("SAMT_PROVIDER", "local")
    with pytest.raises(ProposerError, match="needs SAMT_BASE_URL"):
        make_client()


def test_a_missing_key_names_the_selected_providers_variable_and_never_a_value(monkeypatch):
    monkeypatch.setenv("SAMT_PROVIDER", "mistral")
    with pytest.raises(ProposerError) as exc_info:
        make_client()
    message = str(exc_info.value)
    # The one no-key message (screen.SAID, decided 2026-10-21): what is
    # missing on one line, the command that fixes it on the next, the folder
    # as bound (`.` here), the row's own variable and no other.
    assert message == (
        "no key for Mistral: none in the environment and none stored\n"
        "  run `samt setup .` at a terminal to store one, or set MISTRAL_API_KEY"
    )
    assert "OPENROUTER" not in message  # a named provider is told about its own key only


def test_the_default_providers_missing_key_is_the_same_two_lines(monkeypatch):
    # The other ways in (another provider's key, a local server) are no
    # longer on this screen: they are `samt setup`'s first question and the
    # providers table in the README, and the second line names the command.
    from samt.proposer import no_credentials, selected

    monkeypatch.delenv(KEY_ENV, raising=False)
    with pytest.raises(ProposerError) as exc_info:
        make_client()
    message = str(exc_info.value)
    assert message == no_credentials(selected(), Path("."))  # the bound project, `.` here
    assert message.startswith("no key for OpenRouter: none in the environment and none stored\n")
    assert message.endswith(f"or set {KEY_ENV}") and "OPENAI_API_KEY" not in message and "credentials" not in message


# --- which provider: the project's choice and the stored keys, read fresh ---------------------------


def test_selected_reads_the_projects_choice_and_the_stored_keys_fresh(tmp_path, monkeypatch):
    import json

    from samt import keystore, trust
    from samt.proposer import bind, selected
    from samt.trust import Consent, Destination

    monkeypatch.delenv(KEY_ENV, raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "k")
    assert selected(tmp_path).provider.name == "openai"
    trust.save(tmp_path, Consent(mode="balanced", destination=Destination(provider="openrouter", model=MODEL, base_url=OPENROUTER_URL)))
    found = selected(tmp_path)
    assert found.provider.name == "openrouter" and found.source.startswith("chosen at samt setup on 20")
    # With no root, the project the process was bound to at startup.
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    assert selected().provider.name == "openai"
    bind(tmp_path)
    assert selected().provider.name == "openrouter" and providers_of_complete_and_client() == "openrouter"
    # An entry samt cannot confirm chooses nothing: a mismatch only lowers.
    where = trust.path()
    document = json.loads(where.read_text(encoding="utf-8"))
    for entry in document["projects"].values():
        entry["run_tests"] = True
    where.write_text(json.dumps(document), encoding="utf-8")
    assert selected(tmp_path).provider.name == "openai"
    # Nothing exported: the one key stored decides, for every project on the machine.
    monkeypatch.delenv("OPENAI_API_KEY")
    keystore.write("XAI_API_KEY", "sk-xai")
    assert selected(elsewhere).provider.name == "xai"
    assert selected(elsewhere).source == "the key stored for xAI"


def providers_of_complete_and_client() -> str:
    """The row the zero-argument paths reach: has_key's, make_client's."""
    from samt.proposer import selected

    return selected().provider.name


def test_no_module_selects_a_provider_but_through_selected():
    # One place fills in the project's choice and the stored keys; a call to
    # `providers.select` anywhere else would quietly ignore both.
    import re

    src = Path(make_client.__code__.co_filename).resolve().parent
    for path in sorted(src.glob("*.py")):
        if path.name == "providers.py":
            continue
        calls = re.findall(r"providers\.select\(", path.read_text(encoding="utf-8"))
        allowed = 1 if path.name == "proposer.py" else 0  # `selected` itself
        assert len(calls) == allowed, path.name


def test_a_list_that_answers_401_is_told_apart_and_read_again_next_time(monkeypatch):
    # setup offers to type the key again, and the doctor's `listed` skip
    # says why; a refusal is not kept, so a key typed again is read again.
    # The module as it is now, and its own SDK: a boundary test may have
    # re-imported both, and an error class from another copy is not caught.
    import samt.proposer as current

    request = httpx2.Request("GET", "https://api.openai.com/v1/models")

    class Refusing:
        lists_models = True

        def __init__(self):
            self.reads = 0
            self.models = self

        def list(self):
            self.reads += 1
            raise current.openai.AuthenticationError("error", response=httpx2.Response(401, request=request), body=None)

    client = Refusing()
    monkeypatch.setitem(vars(current), "make_client", lambda selection=None: client)
    monkeypatch.setenv("SAMT_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-wrong")
    selection = providers.select()
    assert current.listing_once(selection) == (None, "OpenAI refused the key (401)")
    assert current.listing_once(selection) == (None, "OpenAI refused the key (401)") and client.reads == 2


# --- the key's three sources: the shell, the project's .env, the key samt setup stored ------------


class Untouchable:
    label = "the untouchable store"

    def __getattr__(self, name):
        raise AssertionError(f"the store was consulted ({name})")


def test_the_key_comes_from_the_shell_then_the_dotenv_then_the_store(tmp_path, monkeypatch, keystore_fake):
    from samt import env, keystore
    from samt.proposer import credential

    # `env.apply` below writes `os.environ` itself: set first so monkeypatch
    # records the shell as it was and puts it back.
    monkeypatch.setenv(KEY_ENV, "")
    monkeypatch.delenv(KEY_ENV)
    selection = providers.select()
    nothing = credential(selection)
    assert nothing.value is None and nothing.source == "" and nothing.problem is None
    keystore.write(KEY_ENV, "sk-stored")
    found = credential(selection)
    assert (found.value, found.source, found.words) == ("sk-stored", "store", "stored for OpenRouter in the test store")
    (tmp_path / ".env").write_text(f"{KEY_ENV}=sk-dotenv\n", encoding="utf-8")
    env.apply(tmp_path)
    found = credential(selection)
    assert (found.value, found.source) == ("sk-dotenv", "env_file")
    assert found.words == f"{KEY_ENV} from {tmp_path.resolve() / '.env'}"
    monkeypatch.setenv(KEY_ENV, "sk-shell")
    found = credential(selection)
    assert (found.value, found.source, found.words) == ("sk-shell", "environment", f"{KEY_ENV} from the environment")
    # Set but empty is no key: the next source is used, and that it was empty is kept.
    monkeypatch.setenv(KEY_ENV, "")
    found = credential(selection)
    assert found.value == "sk-stored" and found.source == "store" and found.empty
    # The value is never in its words or its repr.
    assert "sk-stored" not in repr(found) and "sk-stored" not in found.words


def test_the_store_is_not_read_while_the_environment_holds_a_key(monkeypatch):
    from samt import keystore
    from samt.proposer import credential

    keystore.write(KEY_ENV, "sk-stored")
    monkeypatch.setattr(keystore, "backend", lambda: (Untouchable(), "the untouchable store"))
    monkeypatch.setenv(KEY_ENV, "sk-shell")
    assert credential().value == "sk-shell" and has_key()
    make_client()


def test_a_stored_key_never_enters_the_environment_and_goes_only_to_its_rows_own_url(monkeypatch):
    import os

    from samt import keystore

    for row in providers.PROVIDERS.values():
        if row.key_env is None:
            continue
        secret = f"sk-stored-for-{row.name}"
        keystore.write(row.key_env, secret)
        monkeypatch.delenv(row.key_env, raising=False)
        monkeypatch.setenv("SAMT_PROVIDER", row.name)
        monkeypatch.setenv("SAMT_BASE_URL", "http://elsewhere.example/v1")  # ignored beside a fixed row
        assert has_key()
        client = make_client()
        assert str(client.base_url).rstrip("/") == row.base_url.rstrip("/"), row.name
        assert client.api_key == secret
        assert row.key_env not in os.environ and secret not in os.environ.values()
    # The local row reads no key from anywhere: the store is never asked.
    monkeypatch.setattr(keystore, "backend", lambda: (Untouchable(), "the untouchable store"))
    monkeypatch.setenv("SAMT_PROVIDER", "local")
    monkeypatch.setenv("SAMT_BASE_URL", "http://localhost:11434/v1")
    assert make_client().api_key == "none" and has_key()


def test_a_store_that_does_not_answer_is_said_in_place_of_missing(monkeypatch):
    from samt import keystore

    keystore.write(KEY_ENV, "sk-stored")
    monkeypatch.delenv(KEY_ENV, raising=False)

    def refuse():
        raise keystore.Unanswered("the Secret Service is neither running nor activatable")

    monkeypatch.setattr(keystore, "backend", refuse)
    assert not has_key()
    with pytest.raises(ProposerError) as exc_info:
        make_client()
    assert str(exc_info.value) == (
        "the key stored for OpenRouter: the test store did not answer: the Secret Service is neither running "
        f"nor activatable -- {keystore.ELSEWHERE}"
    )


def test_a_rejected_stored_key_says_samt_setup_replaces_it(project, monkeypatch):
    from samt import keystore

    _, inputs, text = project
    keystore.write(KEY_ENV, "sk-stored")
    monkeypatch.delenv(KEY_ENV, raising=False)
    with pytest.raises(ProposerError) as exc_info:
        propose(text, inputs, client=FakeClient(error=status_error(401)), model=MODEL)
    assert str(exc_info.value) == "OpenRouter rejected the credentials. Check the key samt setup stored (samt setup replaces it)."


def test_the_default_model_is_the_best_entry_samt_ships_for_the_row_and_no_row_names_one(monkeypatch):
    from samt import keystore, measure
    from samt.proposer import no_model, resolution

    monkeypatch.delenv(MODEL_ENV, raising=False)
    # The tests' MODEL is the shipped rank's answer for OpenRouter, never a name typed into the table.
    assert MODEL == "openai/gpt-6-luna" == measure.shipped_default("openrouter", OPENROUTER_URL)
    assert measure.shipped_default("openai", "https://api.openai.com/v1") is None
    assert measure.shipped_default("local", None) is None
    assert resolve_model() == MODEL
    found = resolution()
    assert found.kind == "derived" and found.model == MODEL and found.confirmed is None
    assert found.source == "the measured default on openrouter; not confirmed listed: no key"
    assert found.tag == "the measured default; not confirmed listed: no key"
    # A row with nothing measured: nothing named, never a guess; the refusal says why and what names one.
    monkeypatch.setenv("DEEPSEEK_API_KEY", "k")
    found = resolution()
    assert found.model == UNNAMED and found.kind == "unnamed"
    assert found.source == "deepseek has no measured standing and no destination chosen for this project"
    # The one message (the plan, rule 7): the folder as given, and
    # under it what was found -- the keys by their providers' names, never a
    # value, and that no model is chosen. "Standing" is not a word on a screen.
    assert no_model(found, root="/shop") == (
        "this folder is not set up for samt: run `samt setup /shop`\n"
        "  a key for DeepSeek is in the environment; no model is chosen for this folder"
    )
    assert "standing" not in no_model(found, root="/shop")
    with pytest.raises(ProposerError, match="this folder is not set up for samt") as exc_info:
        complete({"model": UNNAMED, "messages": []}, client=FakeClient(tool_call({})))
    assert str(exc_info.value) == no_model(found)  # the bound project, `.` here
    assert str(exc_info.value).startswith("this folder is not set up for samt: run `samt setup .`\n")
    # A key stored, two exported: every one named, the stored one apart.
    keystore.write("OPENROUTER_API_KEY", "sk-or-stored", store="file")
    monkeypatch.setenv("XAI_API_KEY", "k")
    monkeypatch.setenv("SAMT_PROVIDER", "mistral")
    found = resolution()
    assert found.model == UNNAMED
    assert no_model(found, root="/shop").splitlines()[1] == (
        "  keys for xAI and DeepSeek are in the environment; a key for OpenRouter is stored; "
        "no model is chosen for this folder"
    )
    monkeypatch.delenv("SAMT_PROVIDER")
    monkeypatch.delenv("XAI_API_KEY")
    monkeypatch.delenv("DEEPSEEK_API_KEY")
    keystore.forget(("OPENROUTER_API_KEY",))
    # A selection with a problem is that problem, a different situation.
    monkeypatch.setenv("SAMT_PROVIDER", "opnai")
    found = resolution()
    assert found.model == UNNAMED and no_model(found) == found.source
    assert no_model(found).startswith("SAMT_PROVIDER=opnai names no provider Samt knows")
    monkeypatch.delenv("SAMT_PROVIDER")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "k")
    found = resolution()
    # The environment and the argument still win over everything.
    monkeypatch.setenv(MODEL_ENV, "deepseek-flash")
    assert resolve_model() == "deepseek-flash" and resolution().kind == "environment"
    assert resolve_model("x/y") == "x/y" and resolution("x/y").kind == "argument"
    assert resolution().tag is None and resolution("x/y").tag is None


def test_the_destination_chosen_at_setup_pins_the_model_and_the_measured_default_is_only_said(tmp_path, monkeypatch):
    from samt import trust
    from samt.proposer import resolution
    from samt.trust import Consent, Destination

    monkeypatch.delenv(MODEL_ENV, raising=False)
    chosen = Destination(provider="openrouter", model="openai/gpt-4.1", base_url=OPENROUTER_URL)
    trust.save(tmp_path, Consent(mode="balanced", destination=chosen))
    found = resolution(None, tmp_path)
    assert found.model == "openai/gpt-4.1" and found.kind == "chosen" and found.tag is None
    when = found.source.removeprefix("chosen at samt setup on ")
    assert len(when) == 10 and when.startswith("20")
    # The measured default outranks the choice: one note, and nothing moves.
    assert found.note == (
        f"the measured default on openrouter is {MODEL} (fine for samt check on 2 runs; observations below the bar; "
        f"no failed replies); this project uses openai/gpt-4.1, chosen at samt setup on {when}; samt setup changes it"
    )
    assert resolve_model(root=tmp_path) == "openai/gpt-4.1"
    # Chosen the measured default itself: no note.
    trust.save(tmp_path, Consent(mode="balanced", destination=Destination(provider="openrouter", model=MODEL, base_url=OPENROUTER_URL)))
    assert resolution(None, tmp_path).kind == "chosen" and resolution(None, tmp_path).note is None
    # Another project is not this project's choice; the choice on another row is not this row's.
    (tmp_path / "other").mkdir()
    assert resolution(None, tmp_path / "other").kind == "derived"
    monkeypatch.setenv("SAMT_PROVIDER", "openai")
    assert resolution(None, tmp_path).kind == "unnamed"
    monkeypatch.delenv("SAMT_PROVIDER")
    # SAMT_MODEL beats the choice.
    monkeypatch.setenv(MODEL_ENV, "a/b")
    assert resolution(None, tmp_path).kind == "environment" and resolve_model(root=tmp_path) == "a/b"


class Listed:
    """A client whose `models.list()` answers from a script, counting the reads."""

    lists_models = True

    def __init__(self, *models):
        self.models = self
        self._models = models
        self.reads = 0

    def list(self):
        self.reads += 1
        return list(self._models)


def listed(ident: str, params=("tools", "tool_choice"), prompt="0.0000001", completion="0.0000005"):
    from openai.types import Model

    return Model.model_validate(
        {"id": ident, "created": 0, "object": "model", "owned_by": "x", "supported_parameters": list(params), "pricing": {"prompt": prompt, "completion": completion}}
    )


def test_listed_models_reads_the_ids_and_on_openrouter_which_take_a_forced_tool_call_and_what_they_cost():
    from samt.proposer import listed_models, parse_listing

    client = Listed(listed("a/one"), listed("a/two", params=("tools",)), listed("b/three", prompt="not a number"))
    found = parse_listing(client.list(), PROVIDERS["openrouter"])
    assert found is not None and found.ids == {"a/one", "a/two", "b/three"}
    assert dict(found.tools) == {"a/one": True, "a/two": False, "b/three": True}
    assert dict(found.prices) == {"a/one": (0.1, 0.5), "a/two": (0.1, 0.5)}
    assert found.shows("a/one") and not found.shows("a/two") and not found.shows("c/four")
    # Any other row: ids alone; its list says nothing of tools or prices.
    plain = parse_listing(client.list(), PROVIDERS["openai"])
    assert plain is not None and plain.ids == found.ids and plain.tools is None and plain.prices is None
    assert plain.shows("a/two")
    # A list that cannot be read, or holds nothing, is None: no evidence, never an error.
    assert listed_models(FakeClient(tool_call({})), PROVIDERS["openrouter"]) is None
    assert parse_listing([], PROVIDERS["openrouter"]) is None and parse_listing([object()], PROVIDERS["openrouter"]) is None


def test_the_list_is_read_once_per_process_and_decides_which_ranked_model_is_the_default(monkeypatch):
    import samt.proposer as current
    from samt import measure
    from samt.proposer import forget_listings, listed_price, resolution

    monkeypatch.delenv(MODEL_ENV, raising=False)
    monkeypatch.setenv(KEY_ENV, "sk-or-test")
    reads: list[str] = []

    def answering(*ids: str):
        def read(client, provider):
            reads.append(provider.name)
            return measure.Listing(frozenset(ids), dict.fromkeys(ids, True), {each: (0.1, 0.5) for each in ids})

        return read

    space = current.resolution.__globals__
    # Luna not on the list: nothing is named, and the refusal says what the list lost.
    monkeypatch.setitem(space, "listed_models", answering("openai/gpt-4.1", "other"))
    forget_listings()
    found = resolution()
    assert found.model == UNNAMED and found.kind == "unnamed" and found.confirmed is False
    assert found.source == f"the measured default on openrouter is no longer listed by OpenRouter ({MODEL})"
    assert reads == ["openrouter"]
    # On the list: confirmed, said as the measured default -- and read once for the process.
    monkeypatch.setitem(space, "listed_models", answering(MODEL, "other"))
    forget_listings()
    for _ in range(3):
        found = resolution()
    assert found.kind == "derived" and found.model == MODEL and found.confirmed is True
    assert found.source == "the measured default on openrouter, listed" and found.tag == "the measured default"
    assert reads == ["openrouter", "openrouter"]
    # The ceiling's price reads the same list, not a second one.
    assert listed_price(MODEL, PROVIDERS["openrouter"]) == Price(input_per_million=0.1, output_per_million=0.5)
    assert listed_price("not/listed", PROVIDERS["openrouter"]) is None
    assert reads == ["openrouter", "openrouter"]
    # Offline: nothing read, the first ranked taken on trust, said so.
    forget_listings()
    found = resolution(listing=False)
    assert found.kind == "derived" and found.confirmed is None and found.why == "--offline"
    assert found.tag == "the measured default; not confirmed listed: --offline"
    assert reads == ["openrouter", "openrouter"]
    # No key: nothing read, nothing remembered, so a key set later is seen.
    monkeypatch.delenv(KEY_ENV)
    assert resolution().why == "no key" and reads == ["openrouter", "openrouter"]
    monkeypatch.setenv(KEY_ENV, "sk-or-test")
    assert resolution().confirmed is True and reads == ["openrouter", "openrouter", "openrouter"]


def test_has_key_follows_the_selected_provider(monkeypatch):
    monkeypatch.delenv(KEY_ENV, raising=False)
    assert not has_key()
    monkeypatch.setenv("XAI_API_KEY", "k")
    assert has_key()
    monkeypatch.setenv("XAI_API_KEY", "")
    assert not has_key()
    monkeypatch.setenv("SAMT_PROVIDER", "local")
    assert not has_key()  # no address yet
    monkeypatch.setenv("SAMT_BASE_URL", "http://localhost:1234/v1")
    assert has_key()  # nothing to read: a local server needs no key


@pytest.mark.parametrize("name", [name for name in providers.PROVIDERS if name != "local"])
def test_each_remote_providers_failures_name_it_and_never_its_key(project, name, monkeypatch):
    provider = providers.PROVIDERS[name]
    monkeypatch.setenv("SAMT_PROVIDER", name)
    monkeypatch.setenv(provider.key_env, SECRET)
    _, inputs, text = project
    request = httpx2.Request("POST", provider.base_url + "/chat/completions", headers={"Authorization": f"Bearer {SECRET}"})
    for error, expected in (
        (status_error(401), f"{provider.label} rejected the credentials. Check {provider.key_env}."),
        (status_error(429), f"{provider.label} rate limit reached."),
        (openai.APIConnectionError(request=request), f"Could not reach {provider.label}. Check the network connection."),
        (status_error(500, "boom"), f"{provider.label} error 500"),
        (status_error(404, "nope"), f"{provider.label} has no endpoint for {MODEL}"),
    ):
        with pytest.raises(ProposerError) as exc_info:
            propose(text, inputs, client=FakeClient(error=error), model=MODEL)
        message = str(exc_info.value)
        assert message.startswith(expected), (name, message)
        assert SECRET not in message
        assert exc_info.value.__cause__ is None


def test_openrouters_routing_hints_are_openrouters_alone(project, monkeypatch):
    _, inputs, text = project
    monkeypatch.setenv("SAMT_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", SECRET)
    monkeypatch.setenv(MODEL_ENV, "gpt-4.1-mini")
    with pytest.raises(ProposerError) as exc_info:
        propose(text, inputs, client=FakeClient(error=status_error(503, "overloaded")))
    assert str(exc_info.value) == "OpenAI error 503: overloaded"
    with pytest.raises(ProposerError, match="OpenAI refused the request for lack of credit"):
        propose(text, inputs, client=FakeClient(error=status_error(402, "quota")))


def test_a_local_servers_failures_name_its_address(project, monkeypatch):
    _, inputs, text = project
    monkeypatch.setenv("SAMT_PROVIDER", "local")
    monkeypatch.setenv("SAMT_BASE_URL", "http://localhost:11434/v1")
    request = httpx2.Request("POST", "http://localhost:11434/v1/chat/completions")
    with pytest.raises(ProposerError) as exc_info:
        propose(text, inputs, client=FakeClient(error=openai.APIConnectionError(request=request)), model="llama3")
    assert str(exc_info.value) == "Could not reach the local server at http://localhost:11434/v1. Is it running?"
    with pytest.raises(ProposerError) as exc_info:
        propose(text, inputs, client=FakeClient(error=status_error(401)), model="llama3")
    assert str(exc_info.value) == "the local server at http://localhost:11434/v1 rejected the credentials."


def test_the_proposal_is_gated_the_same_whatever_provider_answered(project, monkeypatch):
    # The gate does not know what is on the wire: a claim with a guessed
    # `contains` is pruned on every provider alike.
    _, inputs, text = project
    guessed = claim(evidence=[{"type": "contains", "path": "src/app/models.py", "text": "def nothing"}])
    for name in ("openrouter", "openai", "groq"):
        monkeypatch.setenv("SAMT_PROVIDER", name)
        monkeypatch.setenv(providers.PROVIDERS[name].key_env, SECRET)
        monkeypatch.setenv(MODEL_ENV, "a/model")
        proposed = propose(text, inputs, client=FakeClient(tool_call(proposal(guessed))))
        assert proposed.claims == [] and (proposed.pruned or proposed.rejected), name


# --- recording ----------------------------------------------------------------


@pytest.mark.skipif(
    not os.environ.get("SAMT_RECORD"),
    reason=f"opt-in: hits the network and spends money. Run: {RECORD_COMMAND}",
)
def test_record_fixture(tmp_path: Path):
    """Not a test of behaviour: the one sanctioned live call, through OpenRouter.

    Writes the response the replay tests use. The fixture is written before the
    response is parsed, so a proposal that fails the schema can still be read.
    """
    root, inputs, text = sample_project(tmp_path)
    model = os.environ.get(MODEL_ENV) or MODEL
    body = chat_completion_body(build_request(text, inputs, model))
    completion = make_client().chat.completions.create(**body)
    payload = json.dumps(completion.model_dump(mode="json"), indent=2) + "\n"
    assert "sk-or" not in payload
    FIXTURE.parent.mkdir(exist_ok=True)
    FIXTURE.write_text(payload, encoding="utf-8")
    usage = completion.usage
    tokens = f"{usage.prompt_tokens} in, {usage.completion_tokens} out" if usage else "no usage"
    print(f"\nrecorded {FIXTURE} from {completion.model} ({tokens})")

    claims = propose(text, inputs, client=FakeClient(completion)).claims
    for result in verify(claims, inputs.state, root):
        paths = ", ".join(describe(e) for e in result.claim.evidence)
        where = f"{result.claim.phase}.{result.claim.criterion}"
        print(f"  {result.verdict.value:12} {where}  {paths}")


# --- heads from other languages -------------------------------------------------
#
# The outline now shows heads like `pub fn new` and `func (s *Server) Start`.
# The bare form the gate also accepts is the name at the end of the head — the
# last word, with a JavaScript method's parenthesis dropped.


@pytest.mark.parametrize(
    ("head", "bare"),
    [
        ("def check", "check"),
        ("class Claim", "Claim"),
        ("export function login", "login"),
        ("export default async function* gen", "gen"),
        ("pub(crate) async fn run", "run"),
        ("func (s *Server) Start", "Start"),
        ("impl fmt::Display for Point", "Point"),
        ("constructor(", "constructor"),
        ("static async load", "load"),
    ],
)
def test_the_bare_name_of_a_head_is_its_last_word(head: str, bare: str):
    assert quotable(frozenset({head})) == {head, bare}


def test_a_head_from_a_typescript_file_is_quotable_whole_or_bare(project):
    root, inputs, _ = project
    (root / "src" / "auth.ts").write_text(
        "export function login(u: string) { return u; }\n", encoding="utf-8"
    )
    text = render(take(root))
    payload = proposal(
            claim(
                evidence=[
                    contains("src/auth.ts", "export function login"),
                    contains("src/auth.ts", "login"),
                ]
            )
        )
    proposed = parse_proposal(payload, inputs, text)
    assert proposed.pruned == []
    assert len(proposed.claims[0].evidence) == 2


def test_a_head_the_typescript_outline_does_not_show_is_pruned(project):
    root, inputs, _ = project
    (root / "src" / "auth.ts").write_text(
        "export function login(u: string) { return u; }\n", encoding="utf-8"
    )
    text = render(take(root))
    payload = proposal(claim(evidence=[contains("src/auth.ts", "function logout")]))
    assert "outline" in only_rejection(parse_proposal(payload, inputs, text))


# --- coverage: the schema asks for every criterion; the gate says what came back ---


def test_a_missing_entry_is_a_note_and_not_proposed_never_an_error(project):
    # A provider that ignores `required` leaves criteria out. The run goes on,
    # the report can say which criteria nobody looked at, and one line says how
    # many the schema asked for.
    _, inputs, text = project
    proposed = parse_proposal(proposal(claim()), inputs, text)
    assert [each.phase for each in proposed.claims] == [1]
    assert proposed.proposed_for == [(1, 1)]
    assert proposed.notes == [
        "the provider returned 1 of 3 required entries; nothing was proposed for 2.1, 2.2"
    ]


def test_an_empty_entry_counts_as_nothing_proposed(project):
    _, inputs, text = project
    proposed = parse_proposal({**proposal(claim()), "2.1": [], "2.2": []}, inputs, text)
    assert proposed.proposed_for == [(1, 1)]
    assert "nothing was proposed for 2.1, 2.2" in proposed.notes[0]


def test_a_full_proposal_carries_no_note(project):
    _, inputs, text = project
    full = proposal(
        claim(),
        claim(statement="the report module", phase=2, criterion=1,
              evidence=[{"type": "file_exists", "path": PLANTED}]),
        claim(statement="the readme", phase=2, criterion=2,
              evidence=[{"type": "file_exists", "path": "README.md"}]),
    )
    proposed = parse_proposal(full, inputs, text)
    assert proposed.notes == []
    assert sorted(proposed.proposed_for) == [(1, 1), (2, 1), (2, 2)]


def test_more_than_three_claims_on_one_criterion_keeps_the_first_three(project):
    # Strict mode may not honour `maxItems`, so the cap is code: the rest are
    # rejected with a reason, never dropped in silence, and they still count
    # as the model having looked.
    _, inputs, text = project
    # Five different checks: a repeat is merged away before the cap counts.
    distinct = [
        contains("src/app/models.py", "class Claim"),
        contains("src/app/models.py", "def check"),
        exists("src/app/models.py"),
        exists("src/app/__init__.py"),
        exists("README.md"),
    ]
    payload = proposal(*[claim(statement=f"claim {n}", evidence=[e]) for n, e in enumerate(distinct)])
    proposed = parse_proposal(payload, inputs, text)
    assert [each.statement for each in proposed.claims] == ["claim 0", "claim 1", "claim 2"]
    assert [(each.index, each.statement) for each in proposed.rejected] == [
        (3, "claim 3"),
        (4, "claim 4"),
    ]
    assert all("more than 3 claims for 1.1" in each.reason for each in proposed.rejected)
    assert proposed.proposed_for == [(1, 1)] * 5


def test_the_numbers_come_from_the_key_never_from_the_claim(project):
    # An item that names its own phase is refused as an extra key. On a strict
    # provider this cannot happen; on any other it must not be overruled quietly.
    _, inputs, text = project
    good = proposal(claim())["1.1"][0]
    payload = {"1.1": [good, {**good, "phase": 2, "criterion": 1}]}
    proposed = parse_proposal(payload, inputs, text)
    assert [(c.phase, c.criterion) for c in proposed.claims] == [(1, 1)]
    (dropped,) = proposed.rejected
    assert dropped.index == 1 and "phase" in dropped.reason and "extra" in dropped.reason.lower()


def test_a_key_outside_the_goal_drops_its_claims_and_not_the_proposal(project):
    _, inputs, text = project
    payload = {**proposal(claim()), "4.1": proposal(claim())["1.1"]}
    proposed = parse_proposal(payload, inputs, text)
    assert len(proposed.claims) == 1
    (dropped,) = proposed.rejected
    assert "names phase 4, but the goal has 2 phase(s)" == dropped.reason
    assert proposed.proposed_for == [(1, 1)]  # outside the goal is not coverage


def test_claims_are_numbered_in_the_goals_order_whatever_order_the_keys_came_in(project):
    _, inputs, text = project
    second = proposal(claim(statement="on 2.1", phase=2, criterion=1,
                            evidence=[{"type": "file_exists", "path": PLANTED}]))
    first = proposal(claim(statement="on 1.1"))
    proposed = parse_proposal({**second, **first}, inputs, text)
    assert [each.statement for each in proposed.claims] == ["on 1.1", "on 2.1"]


def test_the_usage_the_provider_reported_travels_with_the_proposal(project):
    _, inputs, text = project
    proposed = propose(text, inputs, client=FakeClient(tool_call(proposal(claim()))))
    assert proposed.usage == {"in": 1, "out": 1}  # what `completion_with` puts on the wire


def test_running_out_of_tokens_names_how_many_criteria_were_asked_for(project):
    _, inputs, text = project
    completion = tool_call(proposal(claim()), finish_reason="length")
    with pytest.raises(ProposerError, match="allowance for 3 criteria"):
        propose(text, inputs, client=FakeClient(completion))


def test_admit_claim_is_the_same_gate_for_one_claim(project):
    # `admit_claim` is bound at import beside `ProposerError`: the boundary
    # tests re-import the module, and a function-local import would raise the
    # new module's error class past the old one's `pytest.raises`.
    _, inputs, text = project
    wire = proposal(claim())["1.1"][0]
    admitted = admit_claim(wire, (1, 1), inputs, text)
    assert [(c.phase, c.criterion) for c in admitted.claims] == [(1, 1)]
    assert admitted.proposed_for == [(1, 1)]
    with pytest.raises(ProposerError, match="TODO placeholder|names phase 9"):
        admit_claim(wire, (9, 1), inputs, text)
    leaking = admit_claim({**wire, "statement": "it is VERIFIED"}, (1, 1), inputs, text)
    assert leaking.claims[0].statement == "src/app/models.py contains class Claim"
    assert "reads like a verdict" in leaking.rewritten[0].reason
    with pytest.raises(ProposerError, match="phase: Extra inputs are not permitted"):
        admit_claim({**wire, "phase": 1}, (1, 1), inputs, text)


# --- what a run can ask about: not a placeholder, and not a command without the flag ---


def test_a_command_criterion_is_askable_only_with_the_flag():
    assert askable("src/app/models.py defines class Claim", run_tests=False)
    assert not askable("`pytest tests/` passes", run_tests=False)
    assert askable("`pytest tests/` passes", run_tests=True)
    assert not askable("TODO: write this", run_tests=True)


def test_the_schema_does_not_ask_about_a_command_criterion_without_the_flag(command_project):
    # Without the flag such a criterion cannot be met whatever the model says,
    # so no output is spent inventing file evidence for "the tests pass".
    _, inputs, _ = command_project
    assert expected_keys(inputs) == ["1.1", "2.1", "2.2"]
    assert expected_keys(inputs, run_tests=True) == ["1.1", "2.1", "2.2", "2.3"]
    assert tool_schema(inputs)["required"] == ["1.1", "2.1", "2.2"]
    assert tool_schema(inputs, run_tests=True)["required"][-1] == "2.3"


def test_a_goal_of_commands_alone_is_checkable_only_with_the_flag(project):
    root, _, _ = project
    write(root, "FINAL_RESULT.md", "# goal\n\n## Phase 1\n- `pytest tests/` passes\n- `uv run pytest` exits 0\n")
    inputs = load(root)
    assert checkable(inputs) is False
    assert checkable(inputs, run_tests=True) is True


def test_a_goal_of_commands_alone_is_answered_without_a_model(project):
    # The first-run trap: a goal written as test commands, the plain command.
    # No request is built and no key is read; the report says what to type.
    root, _, text = project
    write(root, "FINAL_RESULT.md", "# goal\n\n## Phase 1\n- `pytest tests/` passes\n- `uv run pytest` exits 0\n")
    inputs = load(root)

    class Untouchable:
        def __getattr__(self, name):
            raise AssertionError(f"the client was used ({name}); no model may be called")

    proposed = propose(text, inputs, client=Untouchable())
    assert proposed == Proposed(claims=[])
    assert proposed.model is None and proposed.usage is None


def test_nothing_to_check_says_why_in_the_users_terms(project):
    root, inputs, _ = project
    assert nothing_to_check(inputs, run_tests=False) is None  # file criteria: a model is asked

    write(root, "FINAL_RESULT.md", "# goal\n\n## Phase 1\n- `pytest tests/` passes\n- `uv run pytest` exits 0\n")
    commands = nothing_to_check(load(root), run_tests=False)
    assert commands == (
        "nothing to check without --run-tests: every written criterion in FINAL_RESULT.md "
        "(2) names a command result, so no model was called. "
        "Run `samt check --run-tests` to check them -- it runs the project's own test commands."
    )
    assert nothing_to_check(load(root), run_tests=True) is None

    write(root, "FINAL_RESULT.md", "# goal\n\n## Phase 1\n- TODO: name the first milestone\n- `pytest` passes\n")
    mixed = nothing_to_check(load(root), run_tests=False)
    assert "(1) names a command result (1 more is a TODO placeholder)" in mixed

    write(root, "FINAL_RESULT.md", "# goal\n\n## Phase 1\n- TODO: name the first milestone\n")
    assert nothing_to_check(load(root), run_tests=False) == NOTHING_TO_PROPOSE


@needs_fixture
def test_the_price_the_provider_reported_travels_with_the_proposal_and_is_none_when_it_sent_none(project):
    _, inputs, text = project
    unpriced = propose(text, inputs, client=FakeClient(tool_call(proposal(claim()))))
    assert unpriced.cost is None  # `completion_with` sends counts and no price
    priced = propose(text, inputs, client=FakeClient(recorded()))
    assert priced.cost == recorded().usage.model_extra["cost"] > 0


def test_the_wire_asks_the_provider_for_the_price(project):
    _, inputs, text = project
    body = chat_completion_body(build_request(text, inputs, "a/b"))
    assert body["extra_body"]["usage"] == {"include": True}
    assert body["extra_body"]["provider"] == {"require_parameters": True}


# --- one check per (criterion, evidence), whoever proposed it -------------------------


def models_claim(statement: str, *evidence: dict[str, Any]) -> dict[str, Any]:
    return claim(statement=statement, evidence=list(evidence))


def test_a_repeated_file_check_is_made_once_and_the_sentence_stands(tmp_path: Path):
    # Found live: the model's claims on one criterion each began with the same
    # `file_exists`, so the file was checked once per claim.
    _, inputs, text = sample_project(tmp_path)
    payload = proposal(
        models_claim("models.py defines Claim", exists("src/app/models.py"), contains("src/app/models.py", "class Claim")),
        models_claim("models.py defines check", exists("src/app/models.py"), contains("src/app/models.py", "def check")),
    )
    proposed = parse_proposal(payload, inputs, text)
    first, second = proposed.claims
    assert [e.type for e in first.evidence] == ["file_exists", "contains"]
    assert [(e.type, e.text) for e in second.evidence] == [("contains", "def check")]
    # The sentence still says nothing the criterion's checks do not cover:
    # a `contains` on the same file is a check that it exists.
    assert second.statement == "models.py defines check" and proposed.rewritten == []
    assert proposed.merged == [(1, 1)]


def test_a_claim_made_only_of_repeats_is_merged_away_and_does_not_count_against_the_cap(tmp_path: Path):
    _, inputs, text = sample_project(tmp_path)
    payload = proposal(
        models_claim("Claim is there", contains("src/app/models.py", "class Claim")),
        models_claim("Claim is there, again", contains("src/app/models.py", "class Claim")),
        models_claim("check is there", contains("src/app/models.py", "def check")),
        models_claim("the file is there", exists("src/app/models.py")),
    )
    proposed = parse_proposal(payload, inputs, text)
    assert [c.statement for c in proposed.claims] == ["Claim is there", "check is there", "the file is there"]
    assert proposed.rejected == []  # no "more than 3 claims": the repeat was not a claim
    assert proposed.merged == [(1, 1)]
    assert proposed.proposed_for == [(1, 1)] * 4  # coverage still counts what the model sent


def test_a_repeated_symbol_beside_other_evidence_leaves_and_the_sentence_is_rewritten(tmp_path: Path):
    _, inputs, text = sample_project(tmp_path)
    payload = proposal(
        models_claim("Claim is there", contains("src/app/models.py", "class Claim")),
        models_claim(
            "models.py defines Claim and check",
            contains("src/app/models.py", "class Claim"),
            contains("src/app/models.py", "def check"),
        ),
    )
    proposed = parse_proposal(payload, inputs, text)
    _, second = proposed.claims
    assert [e.text for e in second.evidence] == ["def check"]
    # The sentence named a check that left its claim: it would sit beside a
    # verdict that never looked at it. Code's words instead.
    assert second.statement == "src/app/models.py contains def check"
    [rewritten] = proposed.rewritten
    assert rewritten.index == 1 and rewritten.statement == "models.py defines Claim and check"


def test_the_same_check_on_two_criteria_is_two_checks(tmp_path: Path):
    _, inputs, text = sample_project(tmp_path)
    one = models_claim("Claim is there", contains("src/app/models.py", "class Claim"))
    two = {**one, "phase": 2, "criterion": 1}
    proposed = parse_proposal(proposal(one, two), inputs, text)
    assert len(proposed.claims) == 2 and proposed.merged == []


def test_repeats_are_one_warning_line_per_run(tmp_path: Path):
    from samt.cli import warning_lines

    _, inputs, text = sample_project(tmp_path)
    payload = proposal(
        models_claim("a", exists("src/app/models.py"), contains("src/app/models.py", "class Claim")),
        models_claim("b", exists("src/app/models.py"), contains("src/app/models.py", "def check")),
        models_claim("c", exists("src/app/models.py")),
    )
    lines = warning_lines(parse_proposal(payload, inputs, text))
    assert [line for line in lines if "repeated" in line] == [
        "2 repeated checks merged into the claim that makes them first: 1.1"
    ]


def test_a_claim_merged_away_still_counts_in_every_warning_s_total(tmp_path: Path):
    # Found when the gate began merging: a claim merged away whole fell out of
    # "claim N of M", and a warning read "dropped claim 3 of 2".
    from samt.cli import warning_lines

    _, inputs, text = sample_project(tmp_path)
    payload = proposal(
        models_claim("Claim is there", contains("src/app/models.py", "class Claim")),
        models_claim("Claim is there, again", contains("src/app/models.py", "class Claim")),
        models_claim("a guess", contains("src/app/models.py", "nonsense")),
    )
    lines = warning_lines(parse_proposal(payload, inputs, text))
    assert any(line.startswith("dropped claim 3 of 3:") for line in lines), lines


# --- the third grounding source: a quote (an investigation only) -------------------------
#
# `samt . --deep` lets an agent read files before it proposes. A line a read
# tool returned for a file is still "file content the model was shown", so it
# may ground a `contains` -- for that caller alone, where neither older source
# does, and recorded so the verifier can treat it as a reading taken at a
# moment (`verifier.lapse`). Nothing here reads a disk: the map of shown
# lines is handed in, as the outline is.

QUOTES = {"src/app/models.py": frozenset({"return True  # checked", "class Claim:", "def check(self):"})}


def test_a_line_the_investigation_was_shown_grounds_a_contains(tmp_path: Path):
    _, inputs, text = sample_project(tmp_path)
    payload = proposal(models_claim("the check answers", contains("src/app/models.py", "return True  # checked")))
    proposed = parse_proposal(payload, inputs, text, quotes=QUOTES)
    assert [c.evidence[0].text for c in proposed.claims] == ["return True  # checked"]
    assert proposed.pruned == [] and proposed.rejected == []
    assert proposed.quoted == [(1, 1, "src/app/models.py", "return True  # checked")]


def test_without_the_map_the_same_claim_is_the_guess_it_always_was(tmp_path: Path):
    # The plain proposer, `check_claim` and the chat are never handed one.
    _, inputs, text = sample_project(tmp_path)
    wire = {"statement": "the check answers", "evidence": [contains("src/app/models.py", "return True  # checked")]}
    proposed = parse_proposal({"1.1": [wire]}, inputs, text)
    assert proposed.claims == [] and proposed.quoted == []
    assert GUESSED in only_rejection(proposed)
    with pytest.raises(ProposerError, match="not in the outline"):
        admit_claim(wire, (1, 1), inputs, text)


def test_a_line_shown_for_another_file_is_still_a_guess_about_this_one(tmp_path: Path):
    _, inputs, text = sample_project(tmp_path)
    payload = proposal(models_claim("x", contains("README.md", "return True  # checked")))
    proposed = parse_proposal(payload, inputs, text, quotes=QUOTES)
    assert proposed.claims == [] and proposed.quoted == []


def test_a_string_that_is_not_a_whole_shown_line_is_still_a_guess(tmp_path: Path):
    _, inputs, text = sample_project(tmp_path)
    for guess in ("return True", "True  # checked", "return  True  # checked", "RETURN TRUE  # CHECKED"):
        proposed = parse_proposal(
            proposal(models_claim("x", contains("src/app/models.py", guess))), inputs, text, quotes=QUOTES
        )
        assert proposed.claims == [], guess


def test_the_outline_and_the_criterion_keep_precedence_over_a_quote(tmp_path: Path):
    # `class Claim` is an outline head, and the shown line `def check(self):`
    # is not one -- but `def check` is. Only what neither older source grounds
    # is recorded as a quote, so a head never becomes a check that cannot fail.
    _, inputs, text = sample_project(tmp_path)
    quotes = {"src/app/models.py": frozenset({"class Claim", "def check", "def check(self):"})}
    payload = proposal(
        models_claim("a", contains("src/app/models.py", "class Claim")),
        models_claim("b", contains("src/app/models.py", "def check")),
        models_claim("c", contains("src/app/models.py", "def check(self):")),
    )
    proposed = parse_proposal(payload, inputs, text, quotes=quotes)
    assert len(proposed.claims) == 3
    assert proposed.quoted == [(1, 1, "src/app/models.py", "def check(self):")]


def test_a_head_the_criterion_quotes_is_not_a_quote_either(tmp_path: Path):
    write(tmp_path, "FINAL_RESULT.md", "# g\n\n## Phase 1 — x\n- `src/app/models.py` defines `def missing_head`: it answers\n")
    write(tmp_path, "PROJECT_STATE.md", PROJECT_STATE)
    write(tmp_path, "src/app/models.py", "class Claim:\n    pass\n")
    inputs, text = load(tmp_path), render(take(tmp_path))
    quotes = {"src/app/models.py": frozenset({"def missing_head"})}
    payload = {"1.1": [{"statement": "x", "evidence": [contains("src/app/models.py", "def missing_head")]}]}
    proposed = parse_proposal(payload, inputs, text, quotes=quotes)
    assert len(proposed.claims) == 1 and proposed.quoted == []


def test_a_quote_is_rewritten_to_the_stored_line_and_the_listed_path(tmp_path: Path):
    # The gate compares stripped text and a normalised path; the verifier
    # searches for the raw string under the raw path. Padding or a backslash
    # must not turn a line that is there into a failed check -- so what goes
    # on is exactly what was compared.
    root, inputs, text = sample_project(tmp_path)
    write(root, "src/app/models.py", "class Claim:\n    def check(self):\n        return True  # checked\n")
    padded = {"type": "contains", "path": ".\\src\\app\\models.py", "text": "\treturn True  # checked  "}
    proposed = parse_proposal(
        {"1.1": [{"statement": "the check answers", "evidence": [padded]}]}, inputs, text, quotes=QUOTES
    )
    [claim] = proposed.claims
    assert (claim.evidence[0].path, claim.evidence[0].text) == ("src/app/models.py", "return True  # checked")
    assert proposed.quoted == [(1, 1, "src/app/models.py", "return True  # checked")]
    assert claim.statement == "the check answers"  # nothing was pruned, so the sentence stands
    [result] = verify(proposed.claims, inputs.state, root)
    assert result.verdict is Verdict.VERIFIED


def test_a_quote_beside_a_guess_keeps_the_quote_and_loses_the_guess(tmp_path: Path):
    _, inputs, text = sample_project(tmp_path)
    payload = proposal(
        models_claim(
            "two things",
            contains("src/app/models.py", "return True  # checked"),
            contains("src/app/models.py", "a line nobody showed"),
        )
    )
    proposed = parse_proposal(payload, inputs, text, quotes=QUOTES)
    [claim] = proposed.claims
    assert [e.text for e in claim.evidence] == ["return True  # checked"]
    assert [p.text for p in proposed.pruned] == ["a line nobody showed"]
    assert claim.statement == statement_of(claim.evidence)
    assert proposed.quoted == [(1, 1, "src/app/models.py", "return True  # checked")]


def test_a_repeated_quote_is_one_check_and_one_record(tmp_path: Path):
    _, inputs, text = sample_project(tmp_path)
    payload = proposal(
        models_claim("a", contains("src/app/models.py", "return True  # checked")),
        models_claim("b", contains("src/app/models.py", " return True  # checked ")),
    )
    proposed = parse_proposal(payload, inputs, text, quotes=QUOTES)
    assert len(proposed.claims) == 1 and proposed.merged_away == 1
    assert proposed.quoted == [(1, 1, "src/app/models.py", "return True  # checked")]


def test_a_quote_never_exempts_a_statement_from_the_verdict_rule(tmp_path: Path):
    _, inputs, text = sample_project(tmp_path)
    payload = proposal(
        models_claim("the check is VERIFIED", contains("src/app/models.py", "return True  # checked"))
    )
    proposed = parse_proposal(payload, inputs, text, quotes=QUOTES)
    [claim] = proposed.claims
    assert not _VERDICT_WORDS.search(claim.statement) and len(proposed.rewritten) == 1


# --- asked about some criteria only (an investigation's open ones) -----------------------


def test_the_schema_and_the_expected_keys_narrow_to_the_criteria_asked_about():
    inputs = sample_inputs()
    everything = expected_keys(inputs)
    assert len(everything) > 1
    assert expected_keys(inputs, only=[(1, 1)]) == ["1.1"]
    schema = tool_schema(inputs, only=[(1, 1)])
    assert list(schema["properties"]) == ["1.1"] and schema["required"] == ["1.1"]
    assert schema["additionalProperties"] is False
    # It can only narrow: a pair the goal does not hold is not asked whoever
    # lists it, and no list at all is every askable criterion, as before.
    assert expected_keys(inputs, only=[(9, 9)]) == []
    assert expected_keys(inputs, only=None) == everything
    assert expected_keys(inputs, only=[]) == []


def test_a_claim_under_a_key_that_was_not_asked_about_is_rejected_in_code(tmp_path: Path):
    # Strict mode leaves the key out of the wire; a provider that does not
    # enforce it must not get a claim through that way.
    _, inputs, text = sample_project(tmp_path)
    payload = proposal(
        models_claim("asked", contains("src/app/models.py", "class Claim")),
        claim(statement="not asked", phase=2, criterion=1, evidence=[exists("src/app/report.py")]),
    )
    proposed = parse_proposal(payload, inputs, text, only=[(1, 1)])
    assert [(c.phase, c.criterion) for c in proposed.claims] == [(1, 1)]
    [rejected] = proposed.rejected
    assert rejected.reason == (
        "names criterion 2.1, which this run did not ask about: code checks it from the goal's own words"
    )
    # Not coverage either: nobody was asked to look there.
    assert proposed.proposed_for == [(1, 1)]
    assert proposed.notes == []


def test_a_missing_entry_is_noted_against_the_criteria_asked_about_only(tmp_path: Path):
    _, inputs, text = sample_project(tmp_path)
    proposed = parse_proposal({}, inputs, text, only=[(1, 1), (2, 2)])
    assert proposed.notes == ["the provider returned 0 of 2 required entries; nothing was proposed for 1.1, 2.2"]
    assert parse_proposal(
        proposal(models_claim("x", contains("src/app/models.py", "class Claim"))), inputs, text, only=[(1, 1)]
    ).notes == []


# --- what the gate matched is what the verifier searches for -----------------------------
#
# Found on 2026-10-06. The gate grounds a `contains` on its text stripped (an
# outline head) or with its whitespace collapsed (a head the criterion
# quotes), under its path normalised; the verifier searched for the string as
# the model wrote it, under the path as written. So ` def check ` was admitted
# as the head `def check` and then not found in a file that declares it -- a
# failed check, and under a Done line naming the file, a false CONTRADICTED.
# The evidence that goes on is now the text and the path the gate compared.


@pytest.mark.parametrize(
    ("written", "matched"),
    [
        (" def check ", "def check"),
        ("def check\n", "def check"),
        ("\tclass Claim", "class Claim"),
        ("  check  ", "check"),  # a bare name is still the outline's, and stays bare
        ("def check", "def check"),
    ],
)
def test_a_padded_outline_head_goes_on_as_the_head_it_matched(tmp_path: Path, written: str, matched: str):
    root, inputs, text = sample_project(tmp_path)
    proposed = parse_proposal(proposal(models_claim("the model", contains("src/app/models.py", written))), inputs, text)
    [claim_] = proposed.claims
    assert claim_.evidence[0].text == matched
    assert claim_.statement == "the model"  # nothing was pruned: the sentence stands
    assert proposed.pruned == [] and proposed.rewritten == [] and proposed.quoted == []
    [result] = verify(proposed.claims, inputs.state, root)
    assert result.verdict is Verdict.VERIFIED and result.contradicted_item is None


def test_a_padded_head_no_longer_contradicts_a_done_line_on_a_sound_file(tmp_path: Path):
    # The state file says `src/app/models.py -- Claim with check()`, and it is
    # true. Before the rewrite this claim failed and that line was accused.
    root, inputs, text = sample_project(tmp_path)
    assert any("src/app/models.py" in item for item in inputs.state.done)
    wire = {"statement": "the model", "evidence": [contains("src/app/models.py", " def check ")]}
    as_written = Claim(**wire, phase=1, criterion=1)
    assert verify([as_written], inputs.state, root)[0].verdict is Verdict.CONTRADICTED  # what the verifier does with the raw string
    admitted = admit_claim(wire, (1, 1), inputs, text)
    assert verify(admitted.claims, inputs.state, root)[0].verdict is Verdict.VERIFIED


def test_a_path_spelled_another_way_goes_on_as_the_listing_spells_it(tmp_path: Path):
    # A backslash is a separator on Windows and a letter of a file name
    # everywhere else: the gate looked the path up normalised, so that is the
    # path the verifier is handed.
    _, inputs, text = sample_project(tmp_path)
    payload = proposal(
        models_claim("a", contains("src\\app\\models.py", "class Claim")),
        models_claim("b", contains("./src/app/models.py", "def check")),
        models_claim("c", exists(".\\src\\app\\models.py")),
    )
    proposed = parse_proposal(payload, inputs, text)
    assert [e.path for claim_ in proposed.claims for e in claim_.evidence] == ["src/app/models.py"] * 3
    assert [claim_.statement for claim_ in proposed.claims] == ["a", "b", "c"]


def test_a_head_the_criterion_quotes_goes_on_as_the_criterion_writes_it(tmp_path: Path):
    write(tmp_path, "FINAL_RESULT.md", "# g\n\n## Phase 1 -- x\n- `src/app/models.py` defines `def check`: it answers\n")
    write(tmp_path, "PROJECT_STATE.md", PROJECT_STATE)
    write(tmp_path, "src/app/models.py", "class Claim:\n    def check(self):\n        return True\n")
    inputs, text = load(tmp_path), render(take(tmp_path))
    # The criterion grounds by its own rule: whitespace collapsed, the path a
    # trailing slice of the one it names.
    for path, written in (("src\\app\\models.py", "def  check\n"), ("models.py", " def\tcheck "), ("./src/app/models.py", "check ")):
        wire = {"statement": "it answers", "evidence": [contains(path, written)]}
        proposed = parse_proposal({"1.1": [wire]}, inputs, text)
        [claim_] = proposed.claims
        assert claim_.evidence[0].text in ("def check", "check")
        # A slice names the file by the criterion's rule; the verifier opens a
        # path, so it is handed the one listed file the slice names.
        assert claim_.evidence[0].path == "src/app/models.py"
        [result] = verify(proposed.claims, inputs.state, tmp_path)
        assert result.verdict is Verdict.VERIFIED, (path, written)


def test_a_slice_that_names_no_listed_file_or_several_is_left_as_written(tmp_path: Path):
    write(tmp_path, "FINAL_RESULT.md", "# g\n\n## Phase 1 -- x\n- `models.py` defines `def check`: it answers\n")
    write(tmp_path, "PROJECT_STATE.md", PROJECT_STATE)
    write(tmp_path, "src/app/models.py", "def check():\n    return True\n")
    write(tmp_path, "src/web/models.py", "def other():\n    return True\n")
    inputs, text = load(tmp_path), render(take(tmp_path))
    wire = {"statement": "it answers", "evidence": [contains("models.py", " def check ")]}
    [several] = parse_proposal({"1.1": [wire]}, inputs, text).claims
    assert (several.evidence[0].path, several.evidence[0].text) == ("models.py", "def check")
    gone = {"statement": "it answers", "evidence": [contains("lost/models.py", "def check")]}
    [missing] = parse_proposal({"1.1": [gone]}, inputs, text).claims
    assert missing.evidence[0].path == "lost/models.py"


def test_two_spellings_of_one_head_are_one_check(tmp_path: Path):
    # Rewritten before the merge, so the padded copy is the repeat it is.
    _, inputs, text = sample_project(tmp_path)
    payload = proposal(
        models_claim("a", contains("src/app/models.py", "def check")),
        models_claim("b", contains("src\\app\\models.py", " def check ")),
    )
    proposed = parse_proposal(payload, inputs, text)
    assert len(proposed.claims) == 1 and proposed.merged_away == 1


def test_a_string_that_only_resembles_a_head_is_still_a_guess(tmp_path: Path):
    # The rewrite follows the match; it does not widen it.
    _, inputs, text = sample_project(tmp_path)
    for guess in ("def  check", "def check(self)", "Def Check", "defcheck"):
        proposed = parse_proposal(proposal(models_claim("x", contains("src/app/models.py", guess))), inputs, text)
        assert proposed.claims == [], guess


# --- observations ride on the proposal and are set by nobody here --------------------


def test_a_proposal_carries_no_observations_unless_code_puts_them_there(tmp_path: Path):
    # `Proposed.observations` is the carrier from `deep.investigate` to the
    # CLI; the gate never fills it, whatever a payload says.
    _, inputs, text = sample_project(tmp_path)
    assert Proposed(claims=[]).observations == []
    proposed = parse_proposal(proposal(models_claim("x", contains("src/app/models.py", "def check"))), inputs, text)
    assert proposed.claims and proposed.observations == []
    wire = {"statement": "x", "evidence": [contains("src/app/models.py", "def check")]}
    one = admit_claim(wire, (1, 1), inputs, text)
    assert one.observations == []


def test_a_dropped_command_is_said_as_a_command_from_this_project_not_as_an_evidence_type():
    # "test_passes evidence" is the schema's name for it, internal; the line
    # says what it is: a test command from this project, run on this machine.
    from samt.cli import warning_lines
    from samt.proposer import Proposed, Pruned

    proposed = Proposed(
        claims=[],
        pruned=[Pruned(index=0, path=None, text="pytest tests/", reason="not quoted from its criterion")],
    )
    [line] = warning_lines(proposed)
    assert line.startswith("claim 1 of ")
    assert line.endswith(
        ": dropped the command `pytest tests/` (a test command from this project, "
        "run on this machine) -- not quoted from its criterion"
    )
    assert "test_passes" not in line


# --- what the provider counted: reasoning tokens, when it says ------------------------------------


def test_usage_carries_the_reasoning_tokens_only_when_the_provider_reports_some():
    from samt.proposer import usage_of

    details = {"completion_tokens_details": {"reasoning_tokens": 228, "audio_tokens": 0}}
    reasoned = completion_with({"content": "x"}, top_extra={"usage": {"prompt_tokens": 1804, "completion_tokens": 715, "total_tokens": 2519, **details}})
    assert usage_of(reasoned) == {"in": 1804, "out": 715, "reasoning": 228}
    none = completion_with({"content": "x"}, top_extra={"usage": {"prompt_tokens": 1859, "completion_tokens": 308, "total_tokens": 2167, "completion_tokens_details": {"reasoning_tokens": 0}}})
    assert usage_of(none) == {"in": 1859, "out": 308}  # the key only when there is something to say
    bare = completion_with({"content": "x"})
    assert usage_of(bare) == {"in": 1, "out": 1}
    assert usage_of(bare.model_copy(update={"usage": None})) is None


# --- the price the provider lists now, for a ceiling before the first call ------------------------


def test_the_listed_price_is_the_providers_own_listing_fetched_now_or_none():
    from types import SimpleNamespace

    from openai.types import Model

    from samt import providers
    from samt.trust import Price

    def listing(*models):
        return SimpleNamespace(models=SimpleNamespace(list=lambda: list(models)), lists_models=True)

    def model(id: str, **pricing: str) -> Model:
        return Model.model_validate({"id": id, "created": 0, "object": "model", "owned_by": "x", "pricing": pricing})

    openrouter = providers.PROVIDERS["openrouter"]
    flash = model("deepseek/deepseek-v4.1-flash", prompt="0.0000002", completion="0.0000008", request="0")
    assert listed_price("deepseek/deepseek-v4.1-flash", openrouter, listing(model("other/model", prompt="1", completion="1"), flash)) == Price(
        input_per_million=0.2, output_per_million=0.8
    )
    # Not listed, unreadable, or the listing itself failing: None, never an error.
    assert listed_price("nobody/measured-this", openrouter, listing(flash)) is None
    assert listed_price("deepseek/deepseek-v4.1-flash", openrouter, listing(model("deepseek/deepseek-v4.1-flash", prompt="free", completion="x"))) is None
    assert listed_price("deepseek/deepseek-v4.1-flash", openrouter, listing(Model.model_validate({"id": "deepseek/deepseek-v4.1-flash", "created": 0, "object": "model", "owned_by": "x"}))) is None
    assert listed_price("deepseek/deepseek-v4.1-flash", openrouter, SimpleNamespace()) is None

    def failing():
        raise openai.APIConnectionError(request=None)  # type: ignore[arg-type]

    assert listed_price("deepseek/deepseek-v4.1-flash", openrouter, SimpleNamespace(models=SimpleNamespace(list=failing))) is None
    # A row that sends no price lists none Samt would read: the typed price is that row's, and the client is never touched.
    from test_cli import _Untouchable

    assert listed_price("gpt-5", providers.PROVIDERS["openai"], _Untouchable()) is None


# --- every attempt the SDK makes is counted -------------------------------------------------------


def mock_client(*answers: Any) -> Any:
    """A real SDK client over a mock transport, so the SDK's own retries run:
    each item answers one HTTP attempt -- a status code (the body an error),
    an exception the transport raises, or a `ChatCompletion` returned as 200."""
    import httpx2

    script = list(answers)

    def handler(request: Any) -> Any:
        if request.url.path.endswith("/models"):  # the listing a ceiling asks for: empty, and not of the script
            return httpx2.Response(200, json={"object": "list", "data": []})
        item = script.pop(0)
        if isinstance(item, int):
            return httpx2.Response(item, json={"error": {"message": "upstream"}})
        if isinstance(item, Exception):
            raise item
        return httpx2.Response(200, json=item.model_dump(mode="json"))

    # The SDK as it is *now*: a boundary test drops `openai` from sys.modules
    # and re-imports it, after which only a client built from the current SDK
    # modules can parse a response -- the client's classes and the resource
    # modules it imports lazily must be one copy. `samt.proposer`'s own
    # `openai` can be an older copy than sys.modules holds (found
    # 2026-10-11), so the client is built here, as `build_client` builds it,
    # from the copy imported now. The functions under test are the
    # collection-time ones, which read the client's counter and the
    # completion's attributes alone.
    import openai as sdk

    import samt.proposer as current

    attempts = current.Attempts()
    http = sdk.DefaultHttpx2Client(event_hooks={"request": [attempts]}, transport=httpx2.MockTransport(handler))
    client = sdk.OpenAI(base_url="https://mock.example/v1", api_key="sk-test", http_client=http, timeout=current.CALL_SECONDS)
    client.attempts = attempts
    return client


def test_every_attempt_the_sdk_makes_is_counted_on_the_completion():
    from samt.proposer import PROBE_TOOL, probe_request

    body = chat_completion_body(probe_request("a/b"))
    retried = complete(body, mock_client(500, 503, tool_call({"ready": True}, name=PROBE_TOOL)))
    assert retries_of(retried) == 2
    assert "_samt_retries" not in retried.model_dump() and "_samt_retries" not in retried.model_dump_json()
    clean = complete(body, mock_client(tool_call({"ready": True}, name=PROBE_TOOL)))
    assert retries_of(clean) == 0
    # A completion a fake client hands back, or a test built: nothing was sent, nothing retried.
    assert retries_of(complete(body, FakeClient(tool_call({"ready": True}, name=PROBE_TOOL)))) == 0
    assert retries_of(tool_call({"ready": True})) == 0
    # The counter is the client's: a wrapper that lends the client out reads the same count.
    from samt.proposer import Recording

    recording = Recording(mock_client(500, tool_call({"ready": True}, name=PROBE_TOOL)))
    assert retries_of(complete(body, recording)) == 1


# --- a timeout on every call, and what it says ---------------------------------------------------


def test_every_call_has_a_timeout_and_a_call_that_times_out_says_the_seconds_waited_and_the_attempts():
    import httpx2

    import samt.proposer as current  # the SDK's exception classes are the current module's (see mock_client)

    from samt.proposer import probe_request

    assert current.CALL_SECONDS == 300.0
    assert mock_client().timeout == 300.0
    body = chat_completion_body(probe_request("a/b"))
    slow = httpx2.ReadTimeout("slow")
    with pytest.raises(current.TimedOut) as timed_out:
        current.complete(body, mock_client(slow, slow, slow))
    exc = timed_out.value
    assert isinstance(exc, current.ProposerError)
    assert exc.attempts == 3 and exc.seconds >= 0 and exc.limit == 300.0
    assert str(exc) == (
        f"OpenRouter did not answer within 300 seconds a try: {exc.seconds:.0f} seconds waited over 3 attempts "
        "(the SDK retries twice, so one call can take up to three timeouts)"
    )
    # A fake client that raises the SDK's timeout: one attempt, nothing sent.
    with pytest.raises(TimedOut) as once:
        complete(body, FakeClient(error=openai.APITimeoutError(request=None)))  # type: ignore[arg-type]
    assert once.value.attempts == 1 and "over 1 attempt " in str(once.value)


# --- the output cap scales with the criteria sent ---------------------------------------------------


def test_the_output_cap_scales_with_the_criteria_sent_up_to_the_ceiling(project):
    from samt.proposer import BASE_TOKENS, CEILING_TOKENS, MAX_TOKENS, TOKENS_PER_CRITERION, criteria_that_fit, expected_keys, output_cap

    assert (BASE_TOKENS, TOKENS_PER_CRITERION, CEILING_TOKENS) == (1_024, 512, 16_384)
    assert output_cap(1) == 1_536 and output_cap(3) == 2_560 and output_cap(10) == 6_144
    assert output_cap(30) == 16_384 and output_cap(40) == 16_384 and output_cap(0) == output_cap(1)
    assert criteria_that_fit() == 30
    assert MAX_TOKENS == 4_096  # the fixed cap of the calls that do not scale
    _, inputs, text = project
    request = build_request(text, inputs, "a/b")
    assert request["max_tokens"] == output_cap(len(expected_keys(inputs, False)))
    assert build_request(text, inputs, "a/b", run_tests=True)["max_tokens"] == output_cap(len(expected_keys(inputs, True)))


def test_the_output_cap_adds_room_for_each_observation_a_call_is_asked_for():
    # Found 2026-10-10, in the first live measure: an observing call for three
    # criteria was cut at 2,560 tokens, the allowance derived from proposals
    # that carried no observations. When observing, the cap adds room for
    # every observation the call may list -- up to `deep.MAX_OBSERVATIONS`.
    from samt import deep
    from samt.proposer import CEILING_TOKENS, TOKENS_PER_OBSERVATION, criteria_that_fit, output_cap, room_words

    assert TOKENS_PER_OBSERVATION == 1_280
    assert output_cap(3, 0) == output_cap(3) == 2_560
    assert output_cap(3, 3) == 2_560 + 3 * 1_280 == 6_400 and output_cap(1, 3) == 5_376
    assert output_cap(30, 3) == CEILING_TOKENS and output_cap(22, 3) == 16_128 and output_cap(23, 3) == CEILING_TOKENS
    assert criteria_that_fit(3) == 22 and criteria_that_fit(0) == criteria_that_fit() == 30
    assert room_words(3, "turn", 3) == "The model ran out of room (6,400 tokens, Samt's allowance for 3 criteria and up to 3 observations) before finishing its turn."
    assert room_words(3, "turn") == "The model ran out of room (2,560 tokens, Samt's allowance for 3 criteria) before finishing its turn."
    assert room_words(40, "turn", 3) == (
        "The model ran out of room (16,384 tokens, Samt's allowance for 40 criteria and up to 3 observations) before finishing its turn. "
        "At most 22 criteria are sure to fit under the 16,384-token ceiling with observations on; split the goal, or turn observations off."
    )
    assert deep.MAX_OBSERVATIONS == 3


def test_no_recorded_proposing_reply_exceeds_the_cap_for_the_criteria_it_covered():
    # The derivation, pinned: over every recorded reply that proposed -- the
    # golden recordings and the observe runs' propose turns -- the output,
    # reasoning included, is under the allowance for the criteria it covered;
    # and in the observe runs, where every propose turn was asked for up to
    # three observations, under the allowance with that room added. The
    # gpt-4.1 and gpt-4.1-mini runs reason nothing: their observations fit
    # inside the criteria's own allowance (the written claim, pinned here --
    # the share past 146 a criterion is never positive), so the room per
    # observation was derived from the one reasoning model measured live
    # (`proposer.TOKENS_PER_OBSERVATION`); the gpt-6-luna runs, shipped
    # 2026-10-10, reason at their vendor default, and that room covers them.
    from samt import deep
    from samt.proposer import TOKENS_PER_OBSERVATION, output_cap

    seen = observing = 0
    worst_share: dict[str, float] = {}
    for path in sorted((Path(__file__).resolve().parent / "fixtures" / "golden").glob("*.json")):
        completion = json.loads(path.read_text(encoding="utf-8"))
        payload = json.loads(completion["choices"][0]["message"]["tool_calls"][0]["function"]["arguments"])
        assert completion["usage"]["completion_tokens"] <= output_cap(len(payload)), path.name
        seen += 1
    for path in sorted((Path(__file__).resolve().parent / "fixtures" / "observe").rglob("*.json")):
        for completion in json.loads(path.read_text(encoding="utf-8"))["completions"]:
            calls = completion["choices"][0]["message"].get("tool_calls") or []
            if not calls:
                continue
            turn = json.loads(calls[0]["function"]["arguments"]).get("turn") or {}
            if turn.get("kind") == "propose":
                out, criteria = completion["usage"]["completion_tokens"], len(turn["claims"])
                assert out <= output_cap(criteria), path
                assert out <= output_cap(criteria, deep.MAX_OBSERVATIONS), path
                seen += 1
                if turn.get("observations"):
                    observing += 1
                    slug_ = path.parent.parent.name
                    worst_share[slug_] = max(worst_share.get(slug_, -1.0), (out - 146 * criteria) / len(turn["observations"]))
    assert seen >= 60 and observing >= 10
    assert all(share <= 0 for slug_, share in worst_share.items() if "gpt-4.1" in slug_), worst_share
    assert all(share <= TOKENS_PER_OBSERVATION for share in worst_share.values()), worst_share


def test_the_split_the_goal_message_appears_only_past_the_ceiling():
    import samt.proposer as current  # the module as it is now, its error class with it (a boundary test re-imports it)

    _tool_input, ProposerError = current._tool_input, current.ProposerError
    cut = tool_call({}, finish_reason="length")
    with pytest.raises(ProposerError) as small:
        _tool_input(cut, criteria=3)
    assert str(small.value) == "The model ran out of room (2,560 tokens, Samt's allowance for 3 criteria) before finishing its proposal."
    assert "split the goal" not in str(small.value)
    with pytest.raises(ProposerError) as big:
        _tool_input(cut, criteria=40)
    assert str(big.value) == (
        "The model ran out of room (16,384 tokens, Samt's allowance for 40 criteria) before finishing its proposal. "
        "At most 30 criteria are sure to fit under the 16,384-token ceiling; split the goal."
    )


GROQ_WRONG_SHAPE = (
    "Error code: 400 - {'error': {'message': \"Tool call validation failed: parameters for tool propose did not "
    "match schema: errors: [missing properties: 'evidence', additionalProperties 'phase' not allowed, "
    + "'/claims/0/evidence/type': value must be one of 'file_exists', 'contains', 'test_passes', " * 20
    + "]\", 'type': 'invalid_request_error', 'code': 'tool_use_failed', 'failed_generation': '{...}'}}"
)


def test_a_reply_the_provider_refused_as_the_wrong_shape_is_one_short_line():
    # Seen live 2026-12-22: openai/gpt-oss-120b on Groq, and a whole page of
    # schema errors printed. One line: what happened, and the way out.
    from samt.proposer import _status_message

    groq = providers.select({providers.PROVIDER_ENV: "groq", "GROQ_API_KEY": "x"})
    said = _status_message(400, GROQ_WRONG_SHAPE, "openai/gpt-oss-120b", groq)
    assert said == (
        "openai/gpt-oss-120b on Groq replied in the wrong shape for samt's tool, and Groq refused the reply; "
        "nothing is measured on Groq yet: samt setup can choose a measured model on OpenRouter."
    )
    assert "\n" not in said and "evidence" not in said and "Error code" not in said
    # On a row with a measured default, that model is named.
    openrouter = providers.select({"OPENROUTER_API_KEY": "x"})
    from samt import measure

    measured = measure.derived(openrouter.provider.name, openrouter.base_url, None).chosen.destination.model
    said = _status_message(400, GROQ_WRONG_SHAPE, "some/other-model", openrouter)
    assert said.endswith(f"; {measured} is measured on OpenRouter: samt setup chooses it.")
    said = _status_message(400, GROQ_WRONG_SHAPE, measured, openrouter)
    assert said.endswith("; it is the measured default here, so retry, or samt setup chooses another model.")


def test_a_wrong_shape_400_through_propose_is_the_short_line(project, monkeypatch):
    _, inputs, text = project
    with pytest.raises(ProposerError, match="replied in the wrong shape") as exc_info:
        propose(text, inputs, client=FakeClient(error=status_error(400, GROQ_WRONG_SHAPE)))
    assert "evidence" not in str(exc_info.value)
    assert exc_info.value.__cause__ is None
