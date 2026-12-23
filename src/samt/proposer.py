"""The one place an LLM appears: it proposes claims, and nothing more.

The model is shown the rendered snapshot and the phases of FINAL_RESULT.md and
must answer by calling a single function whose parameter schema is generated
from `models.Claim`. The call goes to the provider `providers.select` chose
(OpenRouter by default, or any row of the providers table) over the OpenAI
chat-completions shape with strict function calling, so a provider that
enforces `strict` enforces the schema while the model writes, and Pydantic
enforces it again on receipt whatever the provider did. Neither gate has a
field for a verdict, so the model cannot issue one — rule 1 held by
structure, not by a sentence in a prompt.

Boundaries this module keeps, each asserted by a test:

- it never imports `samt.verifier`: proposing and judging live in different
  import graphs;
- it never reads the project's disk: `snapshot.py` looked, and this module only
  forwards what it saw. A claim about a file that does not exist passes through
  untouched and fails downstream, in the verifier, where failing is a verdict
  rather than a guess;
- the API key — whichever provider's, `providers.select` says which — is read
  in exactly one place (`credential`: the shell, then the project's `.env`,
  then the key `samt setup` stored, `keystore.py`), handed to the SDK by
  `make_client`, and never logged, chained into an exception, put in
  `os.environ`, or written anywhere.

Statements are gated for verdict words. A statement is display-only, but a
model that writes "x is VERIFIED" has tried to decide, and the report would
echo it. The gate tolerates exactly one thing: the words the acceptance
criterion the claim is attached to uses itself. A goal that says "yields
VERIFIED and CONTRADICTED" is the user's vocabulary, and a claim quoting it is
not a decision. The exemption is per word, per criterion, so under every
criterion that never uses a verdict word — nearly all of them — the gate is
unchanged. It is a set difference, not a grammar rule: a copula heuristic
("is VERIFIED") would reject a quoted test name and miss "VERIFIED: it exists".

`contains` evidence is gated too: its text must be a symbol the outline lists
under that exact path. The model never sees file contents, so any other
string is a guess — and a wrong guess about a file a Done line names becomes
a false CONTRADICTED, the worst thing this tool can do. Guessed evidence is
pruned from the claim before the verifier sees it; `file_exists` is left
alone, since naming a path that should exist is a check, not a guess. One
caller may hand the gate more that the model was shown: an investigation
(`samt . --deep`) passes the whole lines its read tools returned, and such a
line grounds a `contains` as a *quote* where nothing else does (`_prune`).
The gate is told what was shown; it still reads no disk and judges nothing.

`test_passes` evidence is gated the same way, against a different source: the
command must appear verbatim, token-bounded, in the acceptance criterion the
claim is attached to. The model transcribes commands from FINAL_RESULT.md; it
never invents, shortens or extends one. And without `run_tests` — the CLI's
`--run-tests` — every `test_passes` is pruned regardless, so a command the
user did not opt into never reaches the verifier at all. (The verifier would
refuse it anyway; two gates, both on purpose.)

A claim that fails any gate is dropped and reported, not fatal. Only a
proposal with no usable claim is an error — one bad claim must not cost the
user the whole report, and a wholly bad proposal must not pass as empty.

The provider-specific code is `make_client`, `chat_completion_body` and
`complete` (`_send` is the proposing call through them, `probe` is `samt
doctor`'s fixed call through the same), and what differs between providers
is a row of `providers.PROVIDERS`: the endpoint, the key variable, the
request keys only that provider accepts (OpenRouter's two stay OpenRouter's),
and the words a failure is said in. The neutral requests from `build_request`
and `probe_request` and the gate in `parse_proposal` do not know what is on
the wire. `chat.py` speaks to the provider only through `complete` and
`doctor.py` only through `probe`, so this stays the one module that imports
the SDK.
"""

import json
import os
import re
import time
from decimal import Decimal
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Any, Literal

import openai
from openai.types.chat import ChatCompletion
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from samt.models import (
    Claim,
    ContainsEvidence,
    command_shaped,
    Evidence,
    FileExistsEvidence,
    Inputs,
    Observation,
    TestPassesEvidence,
    Verdict,
    bare_name,
    checked_words,
    placeholder,
    quotes_symbol,
)
from samt.snapshot import symbols_by_path
from samt import env, gemini, keystore, measure, providers, screen, trust
from samt.trust import Price
from samt.providers import Chosen, Provider, Selection

_OPENROUTER = providers.PROVIDERS[providers.DEFAULT]
OPENROUTER_URL = _OPENROUTER.base_url
KEY_ENV = _OPENROUTER.key_env
MODEL_ENV = providers.MODEL_ENV
MODEL = measure.shipped_default(providers.DEFAULT, OPENROUTER_URL) or ""
"""The default provider's key variable, and the model a call goes to there
when nothing names one: the best entry Samt ships for the row
(`measure.shipped_default`, `openai/gpt-6-luna` since 2026-10-10), never a
name typed here -- a test pins the two equal. The tests call it `MODEL`;
at runtime `resolution` reads the same rank, the file measured here
included, through the provider's list."""

UNNAMED = "(no model: set SAMT_MODEL)"
"""What `resolve_model` returns when nothing names a model -- no
`SAMT_MODEL`, no destination chosen at `samt setup` for the project, and
nothing measured on the row that the provider still lists. A sentinel for
code, never a model name on a screen (the plan, Part 3, since
2026-10-21): every door resolves before it prints anything about a call,
and prints `no_model`'s words instead; `complete` refuses to send it with
the same words."""

TOOL_NAME = "propose_claims"
MAX_TOKENS = 4_096
"""The fixed output cap on the calls that do not scale with a goal: the goal
assistant's and the seal's (the chat's own 4,000 is under it, the probe's 256
far under). Lowered from 16,000 on 2026-10-09, when a ceiling counted at
16,000 a call read as several dollars against three cents spent. A reply a
cap cuts is a recorded failure, never a crash: `tool_arguments` says so,
and `samt measure` counts it."""

BASE_TOKENS = 1_024
TOKENS_PER_CRITERION = 512
CEILING_TOKENS = 16_384
"""The cap on a call that proposes for criteria -- the plain proposer's one
call and every round of the investigator, since a proposal may come on any
of them -- scales with the work: `output_cap(criteria)` is `BASE_TOKENS`
plus `TOKENS_PER_CRITERION` for each open criterion sent, never above
`CEILING_TOKENS`. Derived on 2026-10-10 from every recorded proposing reply
Samt had -- 94 of them: the eleven golden recordings and the 54 propose
turns of the observe runs (gpt-4.1 and gpt-4.1-mini, no reasoning), and the
28 plain replies of the first live measure (deepseek-v4.1-flash, reasoning
on by default). Per claim, the output ran 49 to 61 tokens without
reasoning and up to 226 with it; per criterion covered, up to 146 without
and 404 with (the claims for it plus their share of the model's reasoning,
`completion_tokens` as the provider counted them). The allowance is 512 a
criterion, 1.27 times that worst; the base is 1,024, 1.4 times the longest
reasoning preamble seen (735 tokens), which the per-criterion share already
partly carries. The ceiling is the old 16,000 rounded up to a power of
two. No recorded reply exceeds the cap for the criteria it covered -- a
test pins that against the fixtures -- and under this allowance thirty
criteria are sure to fit in one proposal (`criteria_that_fit`); past the
ceiling a cut reply says so and says to split the goal, and under it the
allowance is Samt's to widen, so the message names it and nothing else."""

TOKENS_PER_OBSERVATION = 1_280
"""Room added for each observation a call is asked for (`deep.MAX_OBSERVATIONS`
at most, so 3,840 on an observing round): `output_cap(criteria,
observations)`. Found 2026-10-10 in the first live measure, when an
observing call for three criteria was cut at 2,560 -- the allowance above,
derived from proposals that carried no observations. Derived the same way,
from every recorded observing propose turn Samt had -- the 54 of the
gpt-4.1 and gpt-4.1-mini runs under tests/fixtures/observe/ (no reasoning;
11 listed observations) and the 33 of the first live measure of
deepseek-v4.1-flash (reasoning on by default; 22 listed observations; two
runs, kept beside the user's trust file, not shipped). Per observation,
what a reply ran past its criteria's worst share (146 a criterion without
reasoning, 404 with), over the observations it listed:
never positive without reasoning -- gpt-4.1's observations fit inside the
criteria's allowance, the longest observing reply 437 tokens on three
criteria -- and up to 1,020 with it (one criterion, one observation, 1,424
tokens of which 1,112 reasoning). The allowance is 1,280 an observation,
1.25 times that worst. Every finished observing reply in the live set is
under its cap with this room added, and the one cut reply reasoned to its
cap and never reached the tool call, so how much it needed is unknown.
With observations on, 22 criteria are sure to fit under the ceiling."""


def output_cap(criteria: int, observations: int = 0) -> int:
    """The output cap for a call proposing for `criteria` open criteria and
    asked for up to `observations` observations."""
    return min(CEILING_TOKENS, BASE_TOKENS + TOKENS_PER_CRITERION * max(1, criteria) + TOKENS_PER_OBSERVATION * observations)


def criteria_that_fit(observations: int = 0) -> int:
    """How many criteria the ceiling is sure to hold at this allowance, with
    room for `observations` observations taken first."""
    return (CEILING_TOKENS - BASE_TOKENS - TOKENS_PER_OBSERVATION * observations) // TOKENS_PER_CRITERION


def room_words(criteria: int, what: str, observations: int = 0) -> str:
    """What a reply cut by its cap is told: the cap and whose allowance it
    was; past the ceiling, how many criteria fit and to split the goal."""
    cap = output_cap(criteria, observations)
    allowance = f"{criteria} criteria" + (f" and up to {observations} observations" if observations else "")
    words = f"The model ran out of room ({cap:,} tokens, Samt's allowance for {allowance}) before finishing its {what}."
    if cap >= CEILING_TOKENS:
        fit = f"At most {criteria_that_fit(observations)} criteria are sure to fit under the {CEILING_TOKENS:,}-token ceiling"
        words += f" {fit} with observations on; split the goal, or turn observations off." if observations else f" {fit}; split the goal."
    return words

_STRICT = ConfigDict(extra="forbid", frozen=True)


class ProposerError(Exception):
    """No valid proposal could be obtained.

    Credentials, network, a refusal, or a response that does not fit the
    schema. The message is written for the user and never carries the request
    or a credential; the SDK exception, which does carry both, is not chained.
    """


class _WireClaim(BaseModel):
    """A claim as the model writes it: a statement and its evidence, no numbers.

    Which criterion a claim is about is the key it sits under in the proposal
    (`tool_schema`), and the numbers are set from that key by code. So a model
    cannot misattribute a claim, and an item that carries its own `phase` is
    refused as an extra key rather than silently overruled. A test pins that
    these are `models.Claim`'s fields minus the two numbers.
    """

    model_config = _STRICT

    statement: str = Field(min_length=1)
    evidence: list[Evidence] = Field(min_length=1)


MAX_PER_CRITERION = 3
"""Claims kept per criterion; the prompt asks for one to three, and strict
mode may not honour `maxItems`, so the cap is code. Beyond it, claims are
rejected with a reason, never silently dropped."""

"""What one claim costs in output, roughly, from the recorded fixtures. Only
ever used to word the out-of-room error."""


class Rejected(BaseModel):
    """One claim dropped on receipt, and why.

    `index` is the claim's position in the model's list, so a warning can say
    "claim 3 of 7". `statement` is whatever the payload carried under that
    key, when it was a string, so the warning can show what was dropped.
    """

    model_config = _STRICT

    index: int = Field(ge=0)
    reason: str = Field(min_length=1)
    statement: str | None = None


class Pruned(BaseModel):
    """One piece of evidence removed from a claim, and why.

    A `contains` whose text is not a symbol the outline lists under `path`, or
    a `test_passes` (no `path`; `text` is the command) not quoted from its
    criterion — or proposed while commands may not run. `index` is the claim's
    position in the model's list.
    """

    model_config = _STRICT

    index: int = Field(ge=0)
    path: str | None
    text: str
    reason: str = Field(min_length=1)


class Rewritten(BaseModel):
    """One claim whose statement was replaced by its evidence, and why.

    A statement is display: the verdict comes from the verifier, and the
    sentence beside it must not say more than the verifier checked. Two
    things make the model's sentence untrustworthy -- it reads like a verdict
    (`_verdict_leak`), or evidence was pruned out from under it, so it
    describes checks that never happened. In both cases the evidence that was
    kept is grounded, so the claim is kept and the sentence is rendered from
    that evidence by code (`statement_of`). `statement` is the model's
    original, for the warning; `index` is the claim's position in its list.
    """

    model_config = _STRICT

    index: int = Field(ge=0)
    statement: str = Field(min_length=1)
    reason: str = Field(min_length=1)


class Proposed(BaseModel):
    """What `propose` returns: the claims that passed the gate, and the rest.

    An empty `Proposed` with nothing rejected is the goal with nothing to
    claim against this run (`checkable` is False: every criterion a TODO
    placeholder, or every written one a command result while commands may
    not run), and then no model was asked. `pruned` lists evidence removed
    from claims that otherwise survived.

    `model` is the name that was actually resolved and sent, so a record of the
    run can say who proposed. None means no model was asked. It is set by
    `propose` after the gate, never by the payload: a model does not get to
    name itself.

    `proposed_for` is one (phase, criterion) per claim the model sent, with
    multiplicity, counted before the gate and inside the goal only. It is how
    the report tells "the model proposed and every claim was dropped" from
    "the model never looked": coverage, not a verdict, and consulted for a
    label only. `notes` are warnings about the proposal as a whole — an entry
    the schema required and the provider left out — for the CLI to print
    beside the per-claim ones. `usage` is the provider's own token count for
    the call, `{"in": prompt, "out": completion}`, so a record of the run can
    say what it cost; None when the provider sent none.

    `withheld` is one (phase, criterion) per claim whose every piece of
    evidence was a command while commands may not run: not the model's
    mistake, so not a rejection and not a warning — the report says once,
    per criterion, that it was not run. `claims` may be empty: a run whose
    every claim was withheld or dropped is a report that says so, not an
    error. `rewritten` lists the claims in `claims` whose statement is now
    their evidence in code's words, with the sentence the model wrote.
    """

    model_config = _STRICT

    claims: list[Claim]
    rejected: list[Rejected] = []
    pruned: list[Pruned] = []
    rewritten: list[Rewritten] = []
    withheld: list[tuple[int, int]] = []
    model: str | None = None
    retries: int = 0
    """Attempts the SDK made for the call beyond the one that answered
    (`retries_of`); 0 when no call was made."""
    proposed_for: list[tuple[int, int]] = []
    notes: list[str] = []
    usage: dict[str, int] | None = None
    merged: list[tuple[int, int]] = []
    """One (phase, criterion) per piece of evidence merged away because an
    earlier claim for the same criterion already carries it: one check per
    (criterion, evidence). A claim made only of repeats is not kept and does
    not count against `MAX_PER_CRITERION`."""

    merged_away: int = 0
    """How many claims were nothing but repeats, so a warning's "claim N of
    M" still counts every claim the model sent."""

    cost: float | None = None
    """What the provider said the call cost, in USD; None when it sent no
    price. Recorded in the ledger and counted against a daily limit, never
    acted on by anything that judges."""

    quoted: list[tuple[int, int, str, str]] = []
    """(phase, criterion, path, text) of every `contains` admitted on the
    third grounding source alone: a *quote*, a line an investigation's read
    tool returned for that file (`samt . --deep`). Empty for every other
    caller. The verifier is handed this list so that a quote which later
    fails on a file that is still there is inconclusive and never accuses
    (`verifier.lapse`); it is kept on the proposal so every re-check has it."""

    observations: list[Observation] = []
    """The investigator's opinions (`samt . --deep --observe`), each citing a
    line it read, at most `deep.MAX_OBSERVATIONS`, in the model's order. Set
    by `deep.investigate` after its own gate (`deep.observed`) and by nothing
    in this module: the carrier from the investigation to the CLI, which
    prints them on stderr and nowhere else. Empty for every other caller, and
    read by nothing that judges."""


# --- the prompt ---------------------------------------------------------------
#
# Frozen text first, per-run text last, so a cache breakpoint after SYSTEM is a
# one-line change when phase 2 gets there. Nothing below asks for a format: the
# tool is the format. A test asserts the word "json" never appears here, and
# that no verdict name does either — the model is not even shown the vocabulary.

SYSTEM = """\
You examine a software project and propose claims about it. You do not judge \
whether the project has met its goal: a separate program checks every claim you \
make against the files on disk and decides. Your job is to give that program \
things to check.

You are shown the project's goal as numbered phases, each with numbered \
acceptance criteria; what the project's own state file says is already done \
(not yet checked — treat it as a set of assertions to test, not as fact); and \
a listing of the files that actually exist, with the functions, classes and \
types declared in each source file (Python, TypeScript, JavaScript, Go, Rust).

The tool takes one entry per acceptance criterion, keyed by the criterion's \
number exactly as shown (`1.1`, `2.3`); every key is required, so every \
criterion of every phase gets looked at. Under each key, propose one to three \
claims which, if true, would show that criterion is met. Every claim must \
carry evidence the checker can test:

- `file_exists` with a path, or
- `contains` with a path and a string that must appear in that file.

Copy paths exactly as they appear in the listing. For `contains`, copy the \
symbol exactly as the outline shows it — `def main`, `class Config`, `export \
function login` — never a bare name. Prefer one specific piece of evidence over several vague ones. A \
`contains` string that the listing does not show under that exact file is \
discarded before checking, so never guess at what a file contains. The one \
other string you may use is a symbol the criterion itself quotes in backticks \
as a definition head — a keyword and a name, `def login`, `class Config` — \
never a key, a flag, a command or a tag in backticks, which is prose: \
when a criterion says a file contains `def login`, claim `contains` with that \
exact string under that file, whether or not the outline shows it — a symbol \
that is missing then fails on its own, and a criterion that quotes a symbol is \
not met until that symbol was checked. Pair each quoted symbol with the file the \
criterion names for it, never another.

Propose claims even for criteria you believe are not met: name the path where \
the file would have to be, and the check will fail on its own. Do the same for \
each item the state file says is done — a claim that turns out false is more \
useful than one you withheld. Do not describe outcomes, do not say whether a \
claim holds, and do not claim anything you cannot back with evidence of the \
kinds above.
"""

RUN_TESTS = """\

This run may also execute test commands, so a third kind of evidence is \
available:

- `test_passes` with `argv`, the command as a list of tokens — \
["uv", "run", "pytest", "tests/"].

Use it only for a criterion that itself states a command, and copy that command \
exactly, token by token, from the criterion's own text, without backticks. A \
command that does not appear word for word in the criterion is discarded before \
checking, so never invent, shorten or extend one. Only test runners are \
accepted — pytest, python -m pytest, python -m unittest, npm/pnpm/yarn test, \
cargo test, go test, make test, tox, dotnet/mvn/gradle test, optionally behind \
uv run — and anything else is discarded too. Split tokens on spaces; a token \
must not contain a space or a quote.
"""
"""Appended to `SYSTEM` only when commands may run. The model is not told about
a capability that is off: it would propose commands that get pruned, and the
criterion would come out unchecked instead of getting file evidence."""

TOOL_DESCRIPTION = (
    "Record the claims you propose about the project: one entry per acceptance "
    "criterion, keyed by its number, each claim with evidence a checker can test "
    "against the files on disk."
)


def propose(
    snapshot_text: str,
    inputs: Inputs,
    *,
    client: Any | None = None,
    model: str | None = None,
    run_tests: bool = False,
) -> Proposed:
    """Ask the model for claims about the project described by `snapshot_text`.

    `client` exists so tests can stand a fake where the SDK would be; left as
    None, `make_client` builds one for the selected provider from its key
    variable. `model` falls back to `SAMT_MODEL`, then to that provider's
    default, and the name that won is recorded on
    the result so a run can be attributed later. `run_tests` is the CLI's
    `--run-tests`: only then is the model told about `test_passes`, and only
    then does one survive the gate. Returns the claims that passed the gate
    alongside the ones dropped; raises `ProposerError` for anything short of
    at least one usable claim. A goal with nothing to claim against — every
    criterion a TODO placeholder, as `samt init` leaves it — is answered
    without a model: an empty proposal, no request built, no key read.
    """
    if not checkable(inputs, run_tests):
        return Proposed(claims=[])
    name = resolve_model(model)
    request = build_request(snapshot_text, inputs, name, run_tests=run_tests)
    payload, usage, cost, retries = _send(request, client, criteria=len(expected_keys(inputs, run_tests)))
    proposed = parse_proposal(payload, inputs, snapshot_text, run_tests=run_tests)
    # After the gate, never from the payload: the name is what Samt resolved and
    # sent, and the spend is what the provider counted — neither is something
    # a model could claim about itself.
    return proposed.model_copy(update={"model": name, "usage": usage, "cost": cost, "retries": retries})


NOTHING_TO_PROPOSE = (
    "nothing to propose: every criterion in FINAL_RESULT.md is a TODO placeholder, "
    "so no model was called"
)


def askable(criterion: str, run_tests: bool) -> bool:
    """Whether this run can ask the model about a criterion at all: it is
    written (not a TODO placeholder), and either commands may run or it does
    not state a command result. A command criterion without `--run-tests`
    cannot be met whatever a model says, so the schema does not ask about it
    and no output is spent inventing file evidence for "the tests pass"."""
    return not placeholder(criterion) and (run_tests or not command_shaped(criterion))


def checkable(inputs: Inputs, run_tests: bool = False) -> bool:
    """True when at least one criterion is askable this run — so a model call
    could change the report. False is the state `samt init` leaves a goal in
    until the human writes it, and the state a goal of test commands is in
    until `--run-tests` is typed: both are answered without a model."""
    return any(askable(criterion, run_tests) for phase in inputs.phases for criterion in phase.criteria)


def nothing_to_check(inputs: Inputs, run_tests: bool) -> str | None:
    """Why no model will be called for this run, in the user's terms — or None
    when one will. The run-tests case is the first-run trap: a goal written
    as test commands, the plain command, and an answer that must be an
    invitation rather than an error."""
    if checkable(inputs, run_tests):
        return None
    criteria = [criterion for phase in inputs.phases for criterion in phase.criteria]
    written = [criterion for criterion in criteria if not placeholder(criterion)]
    if not written:
        return NOTHING_TO_PROPOSE
    todo = len(criteria) - len(written)
    unwritten = f" ({todo} more {'is a' if todo == 1 else 'are'} TODO placeholder{'s' if todo != 1 else ''})" if todo else ""
    return (
        f"nothing to check without --run-tests: every written criterion in FINAL_RESULT.md "
        f"({len(written)}) names a command result{unwritten}, so no model was called. "
        "Run `samt check --run-tests` to check them -- it runs the project's own test commands."
    )


# --- building the request (pure) ---------------------------------------------


def tool_schema(
    inputs: Inputs, run_tests: bool = False, *, only: Collection[tuple[int, int]] | None = None
) -> dict[str, Any]:
    """The tool's parameter schema for this goal and this run: one required
    entry per askable criterion, each a non-empty list of claims. `only`
    narrows the entries to those criteria (`expected_keys`).

    Coverage is enforced here, by the same mechanism that makes a claim
    without evidence unconstructible, and not by the prompt: under strict
    function calling a proposal that leaves a criterion out cannot be built.
    The keys are the numbers the goal text shows (`1.1`), so the grounding is
    the same words in both places. Placeholder criteria are not asked about —
    the prompt says to propose nothing for them, and the schema agrees — and
    neither are command criteria while commands may not run (`askable`). The
    claim itself is generated from `_WireClaim`, reduced to what strict mode
    accepts, and lifted into `$defs` so every entry shares one definition.
    """
    claim = strict_schema(_WireClaim.model_json_schema())
    definitions = claim.pop("$defs", {})
    definitions["Claim"] = claim
    keys = expected_keys(inputs, run_tests, only=only)
    return {
        "type": "object",
        "properties": {
            key: {
                "type": "array",
                "items": {"$ref": "#/$defs/Claim"},
                "minItems": 1,
                "description": f"Claims about criterion {key}.",
            }
            for key in keys
        },
        "required": keys,
        "additionalProperties": False,
        "$defs": definitions,
    }


def expected_keys(
    inputs: Inputs, run_tests: bool = False, *, only: Collection[tuple[int, int]] | None = None
) -> list[str]:
    """Every criterion the model is asked about this run, as its key, in goal order.

    `only` narrows the question to those (phase, criterion) pairs: an
    investigation is asked about the criteria code could not check from the
    goal's own words, and no others (`cli.Anchoring.open`). It can only
    narrow -- a pair that is not askable is not asked whoever lists it."""
    return [
        _key(p, c)
        for p, phase in enumerate(inputs.phases, start=1)
        for c, criterion in enumerate(phase.criteria, start=1)
        if askable(criterion, run_tests) and (only is None or (p, c) in only)
    ]


def _key(phase: int, criterion: int) -> str:
    """`1.1`: the one place the key's format is decided."""
    return f"{phase}.{criterion}"


_KEY = re.compile(r"^(\d+)\.(\d+)$")


def _unkey(key: str) -> tuple[int, int] | None:
    """The numbers a key names, or None for a key that is not one."""
    match = _KEY.match(key) if isinstance(key, str) else None
    return (int(match.group(1)), int(match.group(2))) if match else None


def build_request(
    snapshot_text: str, inputs: Inputs, model: str = MODEL, *, run_tests: bool = False
) -> dict[str, Any]:
    """The one call, as provider-neutral data: what is asked, of whom, with
    which tool. `chat_completion_body` puts it on the wire.

    Pure, so a test can inspect the exact request — and so the request is
    byte-identical for identical inputs and flag, which caching will need
    later. The tool schema depends on the goal and the flag (one entry per
    criterion this run can check); the prompt says whether commands may run.
    """
    user_text = "\n\n".join(
        [_goal_text(inputs), done_text(inputs), "# files on disk\n" + snapshot_text]
    )
    return {
        "model": model,
        "max_tokens": output_cap(len(expected_keys(inputs, run_tests))),
        "system": SYSTEM + (RUN_TESTS if run_tests else ""),
        "messages": [{"role": "user", "content": user_text}],
        "tools": [
            {
                "name": TOOL_NAME,
                "description": TOOL_DESCRIPTION,
                "strict": True,
                "input_schema": tool_schema(inputs, run_tests),
            }
        ],
        "tool_choice": {"type": "tool", "name": TOOL_NAME},
    }


def _goal_text(inputs: Inputs) -> str:
    """The phases, numbered the way `Claim.phase` / `Claim.criterion` count."""
    lines = ["# goal"]
    for p, phase in enumerate(inputs.phases, start=1):
        lines.append(f"Phase {p}: {phase.title}")
        for c, criterion in enumerate(phase.criteria, start=1):
            line = f"  {p}.{c} {criterion}"
            if placeholder(criterion):
                # Said, and also enforced: the gate rejects a claim against it.
                line += "  (a placeholder, not written yet: propose nothing for it)"
            lines.append(line)
    return "\n".join(lines)


def done_text(inputs: Inputs) -> str:
    """The state file's Done items — shown so the model proposes claims about
    them, which is how a false one gets caught downstream."""
    lines = ["# what PROJECT_STATE.md says is done (not yet checked)"]
    lines.extend(f"- {item}" for item in inputs.state.done)
    if not inputs.state.done:
        lines.append("(nothing)")
    return "\n".join(lines)


# Keywords strict mode does not accept. Each is still enforced by Pydantic when
# the proposal comes back, so dropping them from the wire loses nothing.
_UNSUPPORTED = frozenset(
    {"discriminator", "minLength", "maxLength", "pattern", "minimum", "maximum"}
)


def strict_schema(schema: dict[str, Any]) -> dict[str, Any]:
    """Reduce a Pydantic JSON schema to the subset strict function calling
    accepts: `oneOf` becomes `anyOf`, `minItems` survives only at 0 or 1, every
    object forbids extra keys, and the keywords in `_UNSUPPORTED` go.

    Public because `chat.py` generates its `check_claim` tool schema the same
    way; the rule set is this module's, stated once."""
    out: dict[str, Any] = {}
    for key, value in schema.items():
        if key in _UNSUPPORTED or (key == "minItems" and value > 1):
            continue
        if key == "oneOf":
            key = "anyOf"
        if key in ("$defs", "properties"):
            value = {name: strict_schema(sub) for name, sub in value.items()}
        elif key in ("anyOf", "allOf"):
            value = [strict_schema(sub) for sub in value]
        elif key == "items":
            value = strict_schema(value)
        out[key] = value
    if out.get("type") == "object":
        out["additionalProperties"] = False
    return out


def request_tokens(request: Mapping[str, Any]) -> int:
    """About how many tokens a provider-neutral request sends -- its system
    text, messages and tool schema at `measure.CHARS_PER_TOKEN` -- for the
    figures said before the call. An estimate: Samt counts no tokens
    itself, so the screen says `typically` and `at most`, never a count."""
    text = str(request.get("system", "")) + json.dumps(
        [request.get("messages", []), request.get("tools", [])], ensure_ascii=False
    )
    return measure.tokens_of(len(text))


# --- the wire (OpenAI chat-completions shape, to the provider selected) -------


def chat_completion_body(request: dict[str, Any], provider: Provider | None = None) -> dict[str, Any]:
    """The neutral request in chat-completions shape: one strict function,
    forced by `tool_choice`, plus the request keys only this provider takes.

    `provider` is the row the call goes to, `selected()`'s when not
    given. OpenRouter's row carries two keys of its own: `usage.include`
    puts the call's cost (USD) on `usage`, where the ledger reads it and the
    daily limit is counted; `provider.require_parameters` is best-effort
    routing to upstreams that take `tools`. No other row carries either —
    OpenAI rejects an unknown top-level key with a 400 — so the body is
    exactly what that provider accepts.
    """
    if provider is None:
        provider = selected().provider
    body = {
        "model": request["model"],
        "max_tokens": request["max_tokens"],
        "messages": [{"role": "system", "content": request["system"]}, *request["messages"]],
        "tools": [
            {
                "type": "function",
                "function": {
                    "name": tool["name"],
                    "description": tool["description"],
                    "parameters": tool["input_schema"],
                    "strict": True,
                },
            }
            for tool in request["tools"]
        ],
        "tool_choice": {"type": "function", "function": {"name": request["tool_choice"]["name"]}},
    }
    if provider.extra_body:
        body["extra_body"] = extra_body(provider)
    return body


def extra_body(provider: Provider) -> dict[str, Any]:
    """The provider's own request keys as a plain, fresh dict: the table's
    mapping is read-only, and the SDK wants something it may hold."""
    return json.loads(json.dumps(dict(provider.extra_body)))


# --- the model: the environment, the user's choice, the measured default --------------
#
# The default is derived, never written (the plan,
# 2026-10-10). The order: the argument, then `SAMT_MODEL`; then the
# destination the user chose at `samt setup` for this project, which Samt
# never switches on its own -- the rule is that Samt proposes and the user
# switches; then, only where nothing was chosen, the measured default: the
# best standing on the row (`measure.derived`) that the provider's free list
# still shows, so a retired model drops out and the next in rank takes
# over; then a refusal that names `samt setup`. Never a guess: a wrong
# model is a wrong vendor.

_LISTINGS: dict[str, tuple[measure.Listing | None, str]] = {}
"""endpoint -> what its list said this process, so a command that resolves
the model many times (`wire` is read before every call) asks once. Never
written to disk: the list is the provider's table, not Samt's."""

NO_KEY = "no key"
OFFLINE = "--offline"


class KeyRefused(Exception):
    """The provider's list answered 401: the key it was read with is not one
    the provider takes. Raised by `listed_models` alone, and turned into
    words by `listing_once` (`refused_key`)."""


def refused_key(selection: Selection) -> str:
    """`OpenAI refused the key (401)`: why a list was not read, for setup's
    question to type it again and the doctor's `listed` skip."""
    return f"{selection.label} refused the key (401)"


def listed_models(client: Any, provider: Provider) -> measure.Listing | None:
    """One `GET /models` through the SDK client, as `measure.Listing`: the
    ids the provider serves and, on OpenRouter -- the one list that says so
    -- which take a forced tool call (`supported_parameters` naming `tools`
    and `tool_choice`) and what each costs per million tokens. None for a
    list that could not be read or holds nothing: no evidence against any
    model, never an error -- except a 401, which says the key is wrong and
    is told apart (`KeyRefused`). Not a model call: no prompt, no project
    text, no price, no ledger line."""
    try:
        models = list(client.models.list())
    except (openai.AuthenticationError, gemini.Authentication):
        raise KeyRefused from None
    except (openai.OpenAIError, gemini.WireError, OSError, ValueError, TypeError, AttributeError):
        return None
    return parse_listing(models, provider)


def parse_listing(models: Sequence[Any], provider: Provider) -> measure.Listing | None:
    """`listed_models`' reading of what the list returned, apart from the
    read so a test can hand it the objects: ids, and on OpenRouter the
    tool-call column and the prices."""
    openrouter = provider.name == providers.DEFAULT
    ids: list[str] = []
    tools: dict[str, bool] = {}
    prices: dict[str, tuple[float, float]] = {}
    try:
        for listed in models:
            ident = getattr(listed, "id", None)
            if not isinstance(ident, str) or not ident:
                continue
            ids.append(ident)
            if not openrouter:
                continue
            extra = getattr(listed, "model_extra", None) or {}
            params = extra.get("supported_parameters") or ()
            tools[ident] = "tools" in params and "tool_choice" in params
            pricing = extra.get("pricing") or {}
            try:
                prices[ident] = (
                    float(Decimal(str(pricing["prompt"])) * 1_000_000),
                    float(Decimal(str(pricing["completion"])) * 1_000_000),
                )
            except (KeyError, ValueError, TypeError, ArithmeticError):
                pass
    except (ValueError, TypeError, AttributeError):
        return None
    if not ids:
        return None
    return measure.Listing(
        frozenset(ids),
        MappingProxyType(tools) if openrouter else None,
        MappingProxyType(prices) if openrouter else None,
    )


def listing_once(selection: Selection) -> tuple[measure.Listing | None, str]:
    """The selected endpoint's list, read once per process and the answer
    kept in memory: `(listing, why)`, `why` empty when the list was read,
    else `no key` or `<provider> did not answer the list`. Needs the key
    `make_client` needs; a selection with a problem or no key reads nothing
    and is not remembered, so a key set later in the process is seen."""
    url = selection.base_url or ""
    if url in _LISTINGS:
        return _LISTINGS[url]
    if selection.problem or not has_key():
        return None, NO_KEY
    try:
        client = make_client()  # no argument, so a test may stand a zero-argument fake where the SDK would be
    except ProposerError:
        return None, NO_KEY
    try:
        listing = listed_models(client, selection.provider)
    except KeyRefused:
        return None, refused_key(selection)  # not kept: a key typed again is read again
    found = (listing, "" if listing is not None else f"{selection.label} did not answer the list")
    _LISTINGS[url] = found
    return found


def forget_listings() -> None:
    """Drop what this process read, so the next resolution asks again."""
    _LISTINGS.clear()


_BOUND: Path | None = None
"""The project this process works on, bound at startup beside `env.apply`
(`bind`): what `selected` reads the choice of when a caller has no root to
hand it -- `make_client`, `has_key`, `complete`, the chat."""


def bind(root: Path) -> None:
    """Bind the process to `root`'s choice, as `env.apply` binds it to
    `root`'s `.env`. Every entry point calls it once, beside `env.apply`."""
    global _BOUND
    _BOUND = Path(root)


def bound() -> Path:
    """The project bound at startup, else the working directory."""
    return _BOUND if _BOUND is not None else Path(".")


_PICKED: Chosen | None = None
"""The provider picked at the provider question of a `samt setup` running
in this process, before it is recorded (`pick`): what this process selects
from then on, so the key, the list and the model are asked of the row the
person picked."""


def pick(chosen: Chosen | None) -> None:
    """Make `chosen` this process's choice -- setup's provider question,
    answered at a terminal and recorded with the destination at the end --
    or, with None, hand the choice back to the trust file."""
    global _PICKED
    _PICKED = chosen


def selected(root: Path | None = None, environ: Mapping[str, str] | None = None) -> Selection:
    """`providers.select` for a project: the one place that fills in the
    provider chosen at `samt setup` (the sealed destination's row, read
    fresh from the trust file -- an entry samt cannot confirm chooses
    nothing; or the one picked at this setup, `pick`) and the keys stored
    (`keystore.held`, the record alone, never the store). `root` None is the
    bound project (`bind`)."""
    chosen = _PICKED
    if chosen is None:
        consent, _ = trust.load(root if root is not None else bound())
        if consent.destination is not None:
            when = f" on {consent.set_at[:10]}" if consent.set_at else ""
            chosen = Chosen(consent.destination.provider, consent.destination.base_url, when)
    return providers.select(environ, chosen=chosen, stored=tuple(keystore.held()))


Kind = Literal["argument", "environment", "chosen", "derived", "unnamed"]


@dataclass(frozen=True)
class Resolution:
    """Where the model came from, for the price line, the doctor and setup.
    `source` is the words: `SAMT_MODEL from the environment`, `chosen at samt
    setup on 2026-10-10`, `the measured default on openrouter, listed`; a
    derived default that no list confirmed says why (`why`); `derived` is
    the row's rank where it was read, and `note` the one line said beside
    the price when the measured default outranks the model the user chose
    -- said, and nothing moves."""

    model: str
    kind: Kind
    source: str
    confirmed: bool | None = None
    why: str = ""
    derived: measure.Derived | None = None
    note: str | None = None

    @property
    def tag(self) -> str | None:
        """What the price line puts beside a derived model, so a default
        that moved is seen: `the measured default`, or that and why no list
        confirmed it."""
        if self.kind != "derived":
            return None
        if self.confirmed:
            return "the measured default"
        return f"the measured default; not confirmed listed: {self.why}"


def resolution(model: str | None = None, root: Path | None = None, *, listing: bool = True) -> Resolution:
    """The model a call goes to and where it came from: the argument, else
    `SAMT_MODEL` (the shell, then `ROOT/.env`, as `env.apply` ordered them
    at startup), else the destination the user chose at `samt setup` for
    `root` when it is on the selected row at its endpoint, else the measured
    default for the row -- the best ranked standing the provider's list
    still shows (`measure.derived`; the first ranked, not confirmed, when no
    list could be read or `listing` is False, as under `--offline`) -- else
    `UNNAMED`, with the reason in `source`.

    The one place the precedence is written. `propose`, the chat, `samt
    doctor` and setup all resolve through here, so a `.env` that sets the
    model cannot apply to one command and silently not to another. The list
    is read only on the derived path, once per process (`listing_once`).
    """
    if model:
        return Resolution(model, "argument", "given")
    named = os.environ.get(MODEL_ENV)
    if named:
        return Resolution(named, "environment", f"{MODEL_ENV} from the environment")
    project = root if root is not None else bound()
    selection = selected(project)
    row, url = selection.provider.name, selection.base_url
    consent, _ = trust.load(project)
    chosen = consent.destination
    if chosen is not None and url is not None and chosen.provider.lower() == row and chosen.base_url.rstrip("/") == url.rstrip("/"):
        when = f" on {consent.set_at[:10]}" if consent.set_at else ""
        top = measure.derived(row, url, None)
        note = None
        if top is not None and top.chosen is not None and top.chosen.destination.model != chosen.model:
            note = (
                f"the measured default on {row} is {top.chosen.destination.model} ({top.chosen.words}); "
                f"this project uses {chosen.model}, chosen at samt setup{when}; samt setup changes it"
            )
        return Resolution(chosen.model, "chosen", f"chosen at samt setup{when}", derived=top, note=note)
    if selection.problem or url is None:
        return Resolution(UNNAMED, "unnamed", selection.problem or f"{selection.label} has no endpoint")
    if not measure.ranked(row, url):
        return Resolution(UNNAMED, "unnamed", f"{row} has no measured standing and no destination chosen for this project")
    found, why = listing_once(selection) if listing else (None, OFFLINE)
    top = measure.derived(row, url, found)
    assert top is not None  # ranked above
    if top.chosen is None:
        passed = ", ".join(each.destination.model for each in top.passed)
        return Resolution(
            UNNAMED,
            "unnamed",
            f"the measured default on {row} is no longer listed by {selection.label} ({passed})",
            confirmed=False,
            derived=top,
        )
    source = f"the measured default on {row}" + (", listed" if top.confirmed else f"; not confirmed listed: {why}")
    return Resolution(top.chosen.destination.model, "derived", source, confirmed=top.confirmed, why=why, derived=top)


def resolve_model(model: str | None = None, root: Path | None = None) -> str:
    """The model `resolution` resolves, as a string: `UNNAMED` when nothing
    names one."""
    return resolution(model, root).model


def not_set_up(root: Path | None = None) -> str:
    """The one message of a folder no model resolves for (the plan, rule 7; `screen.SAID`): what to run, naming the folder as it
    was given."""
    return screen.said("not_set_up", root=root if root is not None else bound())


def keys_found(found: Resolution, selection: Selection | None = None) -> str:
    """The line under `not_set_up`: what was found -- the keys in the
    environment and the keys stored, each by its provider's name, never a
    value -- and that no model is chosen for this folder. Where the one
    measured for the row was dropped from the provider's list, that too:
    the fact a `samt doctor` would otherwise be needed for."""
    if selection is None:
        selection = selected()
    rows = {row.key_env: row.label for row in providers.PROVIDERS.values() if row.key_env}
    exported = [rows[name] for name in providers.KEY_NAMES if name in os.environ]
    stored = [rows[name] for name in providers.KEY_NAMES if name in keystore.held()]
    parts = []
    for labels, where in ((exported, "in the environment"), (stored, "stored")):
        if labels:
            parts.append(f"{'a key' if len(labels) == 1 else 'keys'} for {' and '.join(labels)} {'is' if len(labels) == 1 else 'are'} {where}")
    if not parts:
        parts.append("no key is in the environment or stored")
    if found.derived is not None and found.model == UNNAMED:
        parts.append(found.source)
    parts.append("no model is chosen for this folder")
    return "; ".join(parts)


def no_model(found: Resolution, selection: Selection | None = None, root: Path | None = None) -> str:
    """The refusal every paid door prints when nothing names a model: the one
    message (`not_set_up`) and, indented under it, what was found
    (`keys_found`); or, where the selection itself has a problem -- a
    provider name Samt does not know, a local server with no address --
    that problem alone, the situation being a different one. Never a
    guess."""
    if selection is None:
        selection = selected()
    if selection.problem:
        return selection.problem
    return f"{not_set_up(root)}\n  {keys_found(found, selection)}"


KeySource = Literal["environment", "env_file", "store", ""]


@dataclass(frozen=True)
class Credential:
    """The selected row's key and where it came from: `environment` (the
    shell), `env_file` (the project's `.env`, `env.origin`), `store` (what
    `samt setup` stored, `keystore.read`), or nowhere. `words` say the
    source and never the value, which is kept out of the repr too.
    `problem` and `advice` are the store's, when the key is recorded there
    and it gave nothing; `empty` is a variable set but empty."""

    value: str | None = field(repr=False)
    source: KeySource
    words: str
    problem: str | None = None
    advice: str = ""
    empty: bool = False


def credential(selection: Selection | None = None) -> Credential:
    """The one function that reads a key: the row's variable in the shell,
    then in the project's `.env` (`env.apply` filled only what the shell
    left unset, so both are in `os.environ`), then the key `samt setup`
    stored for the row. A set but empty value is no key. The store is not
    read at all while the environment holds a value, so a user who exports
    a key never meets a keychain dialog; the local row reads no key from
    anywhere. A stored value never enters `os.environ`: it goes from here to
    `build_client`, and a child process has nothing to inherit."""
    if selection is None:
        selection = selected()
    provider = selection.provider
    name = provider.key_env
    if name is None:
        return Credential(None, "", f"none needed ({provider.label} reads no key)")
    value = os.environ.get(name)
    if value:
        origin = env.origin(name)
        if origin is not None:
            return Credential(value, "env_file", f"{name} from {origin}")
        return Credential(value, "environment", f"{name} from the environment")
    empty = name in os.environ
    found = keystore.read(name)
    if found.value:
        return Credential(found.value, "store", f"stored for {provider.label} in {found.where}", empty=empty)
    return Credential(None, "", "", problem=found.problem, advice=found.advice, empty=empty)


def missing_key(selection: Selection, found: Credential | None = None, root: Path | None = None) -> str:
    """Why no client can be built for want of a key: the store's own words
    when the key is recorded there and it gave nothing, else
    `no_credentials` naming `root` (the folder as it was given, else the
    bound one)."""
    found = found if found is not None else credential(selection)
    if found.problem:
        return f"the key stored for {selection.provider.label}: {found.problem} -- {found.advice}"
    return no_credentials(selection, root)


def has_key() -> bool:
    """Whether `make_client` would find what it needs: the selected
    provider's key in the environment or stored by `samt setup` -- or, for
    a local server, its address.

    Presence only; the value is dropped here. `samt doctor` asks this before
    deciding whether a probe can be made at all.
    """
    selection = selected()
    if selection.problem:
        return False
    if selection.provider.key_env is None:
        return True
    return credential(selection).value is not None


class Attempts:
    """Every HTTP request a client sends, the SDK's silent retries included:
    an httpx2 request hook on the client `build_client` makes. The SDK
    retries a timeout, a connection error, a 408, 409, 429 or a 5xx twice
    before it gives up, each a request the provider may bill; `complete`
    reads the count before and after its one call, so every attempt is on
    the completion (`retries_of`), in the ledger and under the limit."""

    def __init__(self) -> None:
        self.sent = 0

    def __call__(self, request: Any) -> None:
        self.sent += 1


CALL_SECONDS = 300.0
"""The most one attempt at any model call may take (decided 2026-10-09,
after a call of the first live measure ran for 82 minutes). The SDK's
timeout, on every client Samt builds; the investigator's rounds set a
smaller one per call. With the SDK's two retries one call can take up to
three timeouts."""


class TimedOut(ProposerError):
    """A call no attempt answered in time: how long this machine waited over
    how many attempts, for the ledger line (`seconds`, `retries`) and the
    screen. The provider may have billed any of them, so the line is an
    unpriced call: the day's floor.

    `limit` is said as it was given (`:g`, as the keystore and the verifier
    say theirs), never rounded: it is the bound the call was set, and a
    rounded one can name a bound nobody set. `seconds` is a measurement and
    is rounded; nothing should assert its digits."""

    def __init__(self, who: str, *, seconds: float, attempts: int, limit: float) -> None:
        plural = "" if attempts == 1 else "s"
        super().__init__(
            f"{who} did not answer within {limit:g} seconds a try: {seconds:.0f} seconds waited over "
            f"{attempts} attempt{plural} (the SDK retries twice, so one call can take up to three timeouts)"
        )
        self.seconds = seconds
        self.attempts = attempts
        self.limit = limit


def build_client(base_url: str | None, api_key: str, *, transport: Any = None) -> openai.OpenAI:
    """The SDK client as Samt configures it: the SDK's own retries kept, a
    `CALL_SECONDS` timeout on every attempt, an `Attempts` counter on it.
    `transport` is a test's mock transport, so a test can run the SDK's
    retry loop with nothing on the network."""
    attempts = Attempts()
    extra: dict[str, Any] = {"transport": transport} if transport is not None else {}
    http = openai.DefaultHttpx2Client(event_hooks={"request": [attempts]}, **extra)
    client = openai.OpenAI(base_url=base_url, api_key=api_key, http_client=http, timeout=CALL_SECONDS)
    client.attempts = attempts  # type: ignore[attr-defined]
    return client


def sent(client: Any) -> int:
    """How many HTTP requests `client` has sent so far: its `Attempts`
    counter's, or 0 for a client that has none (a test's fake)."""
    counter = getattr(client, "attempts", None)
    return int(getattr(counter, "sent", 0)) if counter is not None else 0


def retries_of(completion: Any) -> int:
    """How many attempts the SDK made for this completion beyond the one
    that answered, as `complete` counted them; 0 for a completion built by
    anything else. Kept outside the model's fields, so no transcript, fixture
    or dump carries it."""
    return int(getattr(completion, "_samt_retries", 0))


def make_client(selection: Selection | None = None) -> Any:
    """The client for the selected provider, keyed through `credential`:
    the SDK's on a `chat` wire, `gemini.Client` on the Gemini row's --
    the one place the row's `wire` column is read, and the same two
    methods either way (`.chat.completions.create`, `.models.list`).

    A missing key is refused here, before any client exists, so nothing can
    reach the network without one; a selection with a problem (a provider
    name Samt does not know, a local server with no address) is refused the
    same way. The client is built on the row's own base URL, so a stored key
    goes nowhere a `.env` names. A local server reads no key; the SDK
    insists on a string, so it is handed a word that is not one.
    """
    if selection is None:
        selection = selected()
    if selection.problem:
        raise ProposerError(selection.problem)
    provider = selection.provider
    if provider.key_env is None:
        return build_client(selection.base_url, "none")
    found = credential(selection)
    if found.value is None:
        raise ProposerError(missing_key(selection, found))
    if provider.wire == "gemini":
        return gemini.Client(selection.base_url or "", found.value, timeout=CALL_SECONDS)
    return build_client(selection.base_url, found.value)


def no_credentials(selection: Selection, root: Path | None = None) -> str:
    """The message for a missing key (`screen.SAID`, `no_key`; the shape of
    `not_set_up`, decided 2026-10-21): one line saying what is missing --
    the provider, and that no key for it is in the environment or stored
    -- and one line saying what fixes it: `samt setup` on the folder as it
    was given, or the provider's variable. The other ways in (another
    provider's key, a local server) are `samt setup`'s first question and
    the providers table in docs/guide.md, not this screen."""
    provider = selection.provider
    return screen.said(
        "no_key",
        provider=provider.label,
        root=root if root is not None else bound(),
        variable=provider.key_env,
    )


class Recording:
    """A client that keeps every completion it returns, as the provider sent
    it, for `samt measure`'s transcripts: `kept` is each one dumped to JSON,
    before anything is parsed. Wraps the SDK client `make_client` builds on
    the first call -- resolved here, in this module, so the one seam the
    tests stand a fake in (`make_client`) is the one this reads -- or the
    client given. Nothing of the request is kept: the key travels in a
    header the SDK adds, and never reaches a transcript."""

    def __init__(self, client: Any = None, clock: Callable[[], float] = time.monotonic) -> None:
        self._client = client
        self._clock = clock
        self.kept: list[dict[str, Any]] = []
        self.seen: list[Any] = []
        """The same completions as objects, so a caller whose parse failed
        can still read what the provider counted (`usage_of`, `cost_of`)."""
        self.seconds: list[float] = []
        """How long this machine waited for each, from sending to the
        completion in hand -- the SDK's retries inside -- so a transcript
        and a ledger line say where the time went."""
        self.chat = self
        self.completions = self

    @property
    def attempts(self) -> Any:
        """The wrapped client's counter, so `complete` counts through the
        wrapper -- built here when the first count is asked for, before the
        first call, so a counter shared across recordings reads right."""
        if self._client is None:
            self._client = make_client()
        return getattr(self._client, "attempts", None)

    def create(self, **body: Any) -> Any:
        if self._client is None:
            self._client = make_client()
        started = self._clock()
        completion = self._client.chat.completions.create(**body)
        self.seconds.append(round(self._clock() - started, 3))
        self.kept.append(completion.model_dump(mode="json"))
        self.seen.append(completion)
        return completion


def listed_price(model: str, provider: Provider, client: Any = None) -> Price | None:
    """The price `provider` lists for `model` at this moment, as
    `trust.Price` (USD per million tokens), for a ceiling said before the
    first call of a run. Only a row that prices its own calls lists one Samt
    reads (OpenRouter: `GET /models`, `pricing.prompt` and `.completion`
    per token); on every other row the typed price is the price, and the
    client is not touched. None for a model not listed and for any failure
    to fetch or read: a ceiling then reads as unknown, never as an error.
    Fetched when asked and never kept -- it is the provider's table, not
    Samt's (the language rule: a table of Samt's own would drift)."""
    if not provider.priced:
        return None
    if client is not None:
        listing = listed_models(client, provider)
    else:
        listing, _ = listing_once(selected())
    if listing is None or listing.prices is None or model not in listing.prices:
        return None
    try:
        prompt, completion = listing.prices[model]
        return Price(input_per_million=prompt, output_per_million=completion)
    except ValidationError:
        return None


TRANSCRIPT_ENDED = "the recorded transcript ended before the run did"


class Replaying:
    """A client that answers from a transcript `samt measure` recorded here,
    for a resumed run: each completion as it was kept, in order, nothing
    sent and nothing spent. `seen` is as `Recording`'s, so a caller treats
    both alike; a run that asks for more than was recorded gets
    `ProposerError` (`TRANSCRIPT_ENDED`), a measured outcome like any other
    failed reply."""

    def __init__(self, completions: Sequence[Mapping[str, Any]]) -> None:
        self._left = [dict(each) for each in completions]
        self.seen: list[Any] = []
        self.seconds: list[float] = []
        """Always empty: nothing was waited for."""
        self.chat = self
        self.completions = self

    def create(self, **body: Any) -> Any:
        if not self._left:
            raise ProposerError(TRANSCRIPT_ENDED)
        completion = ChatCompletion.model_validate(self._left.pop(0))
        self.seen.append(completion)
        return completion


def complete(
    body: dict[str, Any], client: Any | None = None, selection: Selection | None = None
) -> ChatCompletion:
    """One chat-completions body to the provider, the completion back.

    The single function in Samt that talks to a model provider — the proposer's
    one call and every chat turn's calls go through here. Everything the SDK
    raises becomes a `ProposerError` with a message for the user, naming the
    provider the call went to — and is not chained, because the SDK's
    exceptions hold the request, `Authorization` header included. A provider
    can also report a failure inside a 200 (OpenRouter does): the
    response-level `error` and an empty `choices` are refused here; what a
    caller reads out of a choice is its own business.
    """
    if selection is None:
        selection = selected()
    if body.get("model") == UNNAMED:
        raise ProposerError(no_model(resolution(), selection))
    if client is None:
        # Built with no argument so a test may stand a zero-argument fake
        # where the SDK would be; `select` is deterministic, so the client
        # is built for the same row this call's words name.
        client = make_client()
    who = selection.label
    key_env = selection.provider.key_env
    before = sent(client)
    started = time.monotonic()
    # Each failure in the SDK's class and, beside it, the Gemini wire's
    # (`gemini.WireError`): one set of words for both.
    try:
        completion = client.chat.completions.create(**body)
    except (openai.APITimeoutError, gemini.Timeout):
        limit = body.get("timeout", CALL_SECONDS)
        raise TimedOut(
            who,
            seconds=time.monotonic() - started,
            attempts=max(1, sent(client) - before),
            limit=float(limit) if isinstance(limit, (int, float)) else CALL_SECONDS,
        ) from None
    except (openai.AuthenticationError, gemini.Authentication):
        if key_env and credential(selection).source == "store":
            check = " Check the key samt setup stored (samt setup replaces it)."
        else:
            check = f" Check {key_env}." if key_env else ""
        raise ProposerError(f"{who} rejected the credentials.{check}") from None
    except (openai.RateLimitError, gemini.RateLimit):
        raise ProposerError(f"{who} rate limit reached. Wait, then retry.") from None
    except (openai.APIStatusError, gemini.Status) as exc:
        raise ProposerError(_status_message(exc.status_code or 0, exc.message, body["model"], selection)) from None
    except (openai.APIConnectionError, gemini.Connection):
        hint = "Is it running?" if key_env is None else "Check the network connection."
        raise ProposerError(f"Could not reach {who}. {hint}") from None
    # Every attempt the SDK made for this one call, beyond the one that
    # answered: on the completion for the ledger, never in its fields.
    object.__setattr__(completion, "_samt_retries", max(0, sent(client) - before - 1))
    error = embedded_error(completion)
    if error:
        raise ProposerError(f"{who} reported an error: {error}")
    if not completion.choices:
        raise ProposerError(f"{who} returned no choices.")
    return completion


def _send(
    request: dict[str, Any], client: Any | None, *, criteria: int
) -> tuple[Any, dict[str, int] | None, float | None, int]:
    """Make the one proposing call; hand back the function arguments as data,
    what the provider counted, what it said the call cost, and how many
    attempts the SDK retried."""
    completion = complete(chat_completion_body(request), client)
    return _tool_input(completion, criteria=criteria), usage_of(completion), cost_of(completion), retries_of(completion)


def usage_of(completion: ChatCompletion) -> dict[str, int] | None:
    """`{"in": prompt tokens, "out": completion tokens}`, as the provider
    counted them, plus `"reasoning"` when it reports that some of `out` were
    the model's reasoning (`completion_tokens_details.reasoning_tokens`,
    inside `out` and billed as output); None when it sent no count.
    Recorded, never acted on."""
    usage = completion.usage
    if usage is None:
        return None
    counted = {"in": usage.prompt_tokens, "out": usage.completion_tokens}
    details = getattr(usage, "completion_tokens_details", None)
    reasoning = getattr(details, "reasoning_tokens", None) if details is not None else None
    if isinstance(reasoning, int) and reasoning > 0:
        counted["reasoning"] = reasoning
    return counted


def cost_of(completion: ChatCompletion) -> float | None:
    """The USD figure a provider attaches to `usage` — OpenRouter does, when
    asked with `usage.include`; no other row of the table does — and None
    when there is none, or it is not a number. The ledger records None as
    *unknown*, and an unpriced provider is refused automatic work before the
    call (`providers.py`, `ledger.allowed`)."""
    if completion.usage is None:
        return None
    cost = (completion.usage.model_extra or {}).get("cost")
    if isinstance(cost, bool) or not isinstance(cost, (int, float)):
        return None
    return float(cost)


_usage = usage_of  # the older private name, kept for the tests that use it


# --- the probe (`samt doctor`) ------------------------------------------------
#
# One fixed call that carries every wire flag a real run carries and nothing
# from the project: it establishes that the key works and that the provider
# will answer this model's forced strict tool call with a tool call, before a
# real run pays to find out. Nothing that comes back could be mistaken for a
# claim, because nothing about the project was asked.

PROBE_TOOL = "confirm_channel"
PROBE_DESCRIPTION = "Confirm that a forced, strict tool call reaches the caller."
PROBE_SYSTEM = "This is a connectivity check. Answer only by calling the tool you are given."
PROBE_USER = "Call the tool now, with ready set to true."
PROBE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {"ready": {"type": "boolean", "description": "Always true."}},
    "required": ["ready"],
    "additionalProperties": False,
}
PROBE_MAX_TOKENS = 256
"""Room for a reasoning model to think before the five-token call. On
OpenRouter its thinking counts against the budget, and a budget of a handful
would come back `length` with no call — blaming the model for the probe's own
fault. On any model the output side of the probe is a fraction of a cent."""


def probe_request(model: str) -> dict[str, Any]:
    """`samt doctor`'s one call as neutral data, the shape `build_request` makes.

    A fixed system line, a fixed user line, one strict tool, forced. Nothing
    from the project is in it — the function takes no root — so the probe
    tests the wire without sending a byte of the user's files. Through
    `chat_completion_body` it gets exactly the flags a real run gets.
    """
    return {
        "model": model,
        "max_tokens": PROBE_MAX_TOKENS,
        "system": PROBE_SYSTEM,
        "messages": [{"role": "user", "content": PROBE_USER}],
        "tools": [
            {
                "name": PROBE_TOOL,
                "description": PROBE_DESCRIPTION,
                "strict": True,
                "input_schema": PROBE_SCHEMA,
            }
        ],
        "tool_choice": {"type": "tool", "name": PROBE_TOOL},
    }


@dataclass(frozen=True)
class Probe:
    """What one probe established.

    `model` is what Samt sent; `answered_by` is the provider's own name for
    what answered; `provider` is the upstream OpenRouter routed to; `usage` is
    the token count as `_usage` shapes it; `cost` is the USD figure OpenRouter
    attaches to `usage` when it sends one. Every field is for display.
    """

    model: str
    answered_by: str | None
    provider: str | None
    usage: dict[str, int] | None
    cost: float | None
    retries: int = 0


class ProbeFailed(ProposerError):
    """A probe whose reply came back and fit nothing: prose, cut off, or
    arguments outside the schema. The call was made and billed, so what the
    response counted and cost ride along for the ledger line; a probe that
    got no reply at all raises the plain `ProposerError`, with nothing to
    count. Found 2026-10-09, when a failed probe read as `unpriced` all day."""

    def __init__(self, message: str, *, usage: dict[str, int] | None, cost: float | None, retries: int = 0) -> None:
        super().__init__(message)
        self.usage = usage
        self.cost = cost
        self.retries = retries


def probe(model: str, client: Any | None = None) -> Probe:
    """One fixed call through `complete`, its answer checked for shape and
    dropped.

    Raises `ProposerError` with the same messages a real run would print —
    credentials, credit, a model nobody routes with tools, prose instead of
    a call — plus one of its own: arguments outside the probe's schema, the
    one case where the probe can say strict mode is *not* enforced. A call
    that fits says the wire *accepted* strict; a one-field schema cannot
    prove more than that, and the doctor's line says so.
    """
    completion = complete(chat_completion_body(probe_request(model)), client)
    try:
        payload = tool_arguments(
            completion,
            PROBE_TOOL,
            out_of_room=(
                f"The model spent the probe's {PROBE_MAX_TOKENS} tokens without calling "
                f"{PROBE_TOOL}; a reasoning model may need more room than the probe allows."
            ),
        )
    except ProposerError as exc:
        raise ProbeFailed(str(exc), usage=usage_of(completion), cost=cost_of(completion), retries=retries_of(completion)) from None
    fits = isinstance(payload, dict) and set(payload) == {"ready"} and isinstance(payload["ready"], bool)
    if not fits:
        raise ProbeFailed(
            f"The model called {PROBE_TOOL} with arguments outside its schema "
            f"({json.dumps(payload)[:80]}): strict function calling is not enforced for {model}.",
            usage=usage_of(completion),
            cost=cost_of(completion),
            retries=retries_of(completion),
        )
    extra = completion.model_extra or {}
    provider = extra.get("provider")
    return Probe(
        model=model,
        answered_by=completion.model or None,
        provider=provider if isinstance(provider, str) else None,
        usage=usage_of(completion),
        cost=cost_of(completion),
        retries=retries_of(completion),
    )


WRONG_SHAPE: tuple[str, ...] = ("tool call validation failed", "tool_use_failed", "failed to call a function")
"""The words of a 400 a provider sends when it checked the model's reply
against samt's tool and refused it (Groq's, seen live 2026-12-22 with
openai/gpt-oss-120b): the model answered, in the wrong shape."""


def wrong_shape(model: str, selection: Selection) -> str:
    """One line for a reply the provider refused as the wrong shape, in
    place of the provider's page of schema errors (found 2026-12-22): what
    happened, and a model measured to answer in the right shape -- the
    measured default on the row, else that nothing is measured there."""
    who = selection.label
    top = measure.derived(selection.provider.name, selection.base_url, None) if selection.base_url else None
    measured = top.chosen.destination.model if top is not None and top.chosen is not None else None
    if measured is not None and measured != model:
        fix = f"{measured} is measured on {who}: samt setup chooses it"
    elif measured is not None:
        fix = "it is the measured default here, so retry, or samt setup chooses another model"
    elif selection.provider.name == providers.DEFAULT:
        fix = "samt setup chooses another model"
    else:
        fix = f"nothing is measured on {who} yet: samt setup can choose a measured model on OpenRouter"
    return f"{model} on {who} replied in the wrong shape for samt's tool, and {who} refused the reply; {fix}."


def _status_message(status: int, message: str, model: str, selection: Selection) -> str:
    """The provider's status codes, in the user's terms.

    OpenRouter's codes carry its routing meanings (a 404 for a model nobody
    serves *with tools*, a 503 for no upstream offering `tool_choice`), seen
    live and said with their fix; every other provider gets the plain reading
    of the same code, and its own name.
    """
    who = selection.label
    if status == 400 and any(marker in message.lower() for marker in WRONG_SHAPE):
        return wrong_shape(model, selection)
    if selection.provider.name == providers.DEFAULT:
        if status == 402:
            return "OpenRouter account has insufficient credits."
        if status == 400 and "not a valid model" in message.lower():
            # A model id nobody serves at all comes back 400, seen live; the
            # raw body it wraps is a dict with an account id in it, so say it
            # plainly.
            return f"OpenRouter has no model named {model}. Check the model id in {MODEL_ENV}."
        if status == 404:
            # Two things come back 404: a model id nobody serves, and a model
            # nobody serves *with tools* ("No endpoints found that support
            # tool use"). The second is the one a working key hits with the
            # wrong model, so it names the fix.
            if "tool" in message.lower():
                return (
                    f"No OpenRouter endpoint supports tools for {model}. "
                    f"Set {MODEL_ENV} to a model that does."
                )
            return (
                f"OpenRouter has no endpoint for {model} ({message}). "
                f"Check the model id in {MODEL_ENV}."
            )
        if status == 503:
            return (
                f"No OpenRouter provider offers tools and tool_choice for {model}. "
                f"Set {MODEL_ENV} to another model."
            )
        if status == 502:
            return (
                f"The model behind {model} is down or answered badly. "
                f"Retry, or set {MODEL_ENV} to another model."
            )
        return f"OpenRouter error {status}: {message}"
    if status == 402:
        return f"{who} refused the request for lack of credit (402): {message}"
    if status == 404:
        return f"{who} has no endpoint for {model} ({message}). Check the model id in {MODEL_ENV}."
    if status == 400 and "model" in message.lower():
        return f"{who} rejected the request (400): {message}. Check the model id in {MODEL_ENV}."
    return f"{who} error {status}: {message}"


def tool_arguments(completion: ChatCompletion, name: str, *, out_of_room: str) -> Any:
    """The `name` call's arguments out of the first choice, as data — or the
    reason there is none, as `ProposerError`.

    `complete` already refused a response-level error and an empty `choices`;
    a provider can still fail on the choice itself, so that is checked before
    anything is read. Then, in order: a response cut off by `max_tokens` (said
    with `out_of_room`, because what was asked for is the caller's to explain),
    a content filter, malformed JSON, or prose where the call should be. The
    proposing call and `samt doctor`'s probe both read their answer here.
    """
    choice = completion.choices[0]
    error = embedded_error(choice)
    if error:
        raise ProposerError(f"The provider failed mid-request: {error}")
    if choice.finish_reason == "length":
        raise ProposerError(out_of_room)
    if choice.finish_reason == "content_filter":
        raise ProposerError(f"The model declined to call {name} (content filter).")
    for call in choice.message.tool_calls or []:
        function = getattr(call, "function", None)
        if function is None or function.name != name:
            continue
        try:
            return json.loads(function.arguments)
        except json.JSONDecodeError as exc:
            raise ProposerError(
                f"The model returned malformed arguments for {name}: "
                f"{exc.msg} at position {exc.pos}."
            ) from None
    prose = (choice.message.content or "").strip()
    hint = f": {prose[:200]}" if prose else "."
    raise ProposerError(f"The model answered in prose instead of calling {name}{hint}")


def _tool_input(completion: ChatCompletion, *, criteria: int = 0) -> Any:
    """The `propose_claims` call out of the response. `criteria` is how many
    entries the schema required -- what the call's cap was sized for -- so a
    proposal cut off by it says the allowance it had (`room_words`)."""
    return tool_arguments(completion, TOOL_NAME, out_of_room=room_words(criteria, "proposal"))


def embedded_error(part: Any) -> str | None:
    """An `error` object OpenRouter attached to a 200 response or a choice.

    Public because `chat.py` checks its choices the same way."""
    extra = getattr(part, "model_extra", None) or {}
    error = extra.get("error")
    if not error:
        return None
    if isinstance(error, dict):
        return str(error.get("message") or error)
    return str(error)


# --- reading the response (pure) ---------------------------------------------

# Any verdict name in a statement means the model tried to decide. Built from
# the enum so a renamed verdict cannot slip past this check.
_VERDICT_WORDS = re.compile(
    r"\b(" + "|".join(re.escape(v.value) for v in Verdict) + r")\b", re.IGNORECASE
)


def parse_proposal(
    payload: Any,
    inputs: Inputs,
    snapshot_text: str,
    *,
    run_tests: bool = False,
    only: Collection[tuple[int, int]] | None = None,
    quotes: Mapping[str, Collection[str]] | None = None,
) -> Proposed:
    """Turn the function arguments into claims, dropping what does not fit.

    The payload is an object keyed by criterion number (`tool_schema`). Its
    shape is judged first and all-or-nothing: not an object, or a key that is
    not a criterion number, is the model smuggling an opinion past the schema
    and fails the whole proposal. A key that *is* a number but points outside
    the goal, or at a placeholder, is judged per claim, like any other bad
    claim. A key the schema required and the payload lacks — or holds an
    empty list under — is a fact about the provider, not a failure: those
    criteria come out not proposed, and one note says how many were missing.

    Each claim is then judged on its own by `_admit`: the wire schema (unknown
    keys, missing evidence, an evidence type not in the table, a command out
    of shape or off the allowlist), then what a schema cannot know — that the
    statement is not a verdict, that every `contains` string is a symbol the
    outline in `snapshot_text` lists under its path, and that every
    `test_passes` command is quoted from its criterion while `run_tests` is
    on. A claim that fails is dropped into `rejected` with its reason;
    ungrounded evidence is pruned from a claim that otherwise survives; a
    claim that was nothing but a command while commands may not run is
    `withheld` — the user's choice, not the model's mistake; the rest go
    through, at most `MAX_PER_CRITERION` per key.

    Nothing surviving is not an error. The report says, per criterion, that
    every claim was dropped or that the criterion was not run, and the exit
    code says a report was produced — which it was. The error cases are the
    shape failures above and the provider's own.

    Coverage (`proposed_for`) is read off the raw items before any of that:
    a claim the gate drops still counts as the model having looked there.

    `only` is the criteria this proposal was asked about when that is not
    every askable one (an investigation's open criteria): the required
    entries are those, and a claim under any other key is rejected here, in
    code -- the wire's schema already left the key out, and a provider that
    did not enforce it must not get a claim through that way. `quotes` is
    the third grounding source, for an investigation only: per listed path,
    the whole lines its read tools returned this run (`_prune`). Every other
    caller leaves both None, and for them neither exists.
    """
    if not isinstance(payload, dict):
        raise ProposerError(
            "The model's proposal does not fit the claim schema: "
            "expected an object with one entry per criterion"
        )
    for key in payload:
        if _unkey(key) is None:
            raise ProposerError(
                f"The model's proposal does not fit the claim schema: "
                f"{key!r} is not a criterion number"
            )
    for key, items in payload.items():
        if not isinstance(items, list):
            raise ProposerError(
                f"The model's proposal does not fit the claim schema: {key}: expected a list of claims"
            )

    expected = expected_keys(inputs, run_tests, only=only)
    outline = symbols_by_path(snapshot_text)
    quoted: list[tuple[int, int, str, str]] = []
    claims: list[Claim] = []
    rejected: list[Rejected] = []
    pruned: list[Pruned] = []
    rewritten: list[Rewritten] = []
    withheld: list[tuple[int, int]] = []
    proposed_for: list[tuple[int, int]] = []
    merged: list[tuple[int, int]] = []
    merged_away = 0
    index = 0
    # Numeric order, whatever order the model wrote the keys in, so a claim's
    # index in a warning follows the goal's own numbering.
    for key in sorted(payload, key=_unkey):
        pair = _unkey(key)
        assert pair is not None  # every key passed the check above
        asked = only is None or pair in only
        inside = asked and _outside_the_goal(pair, inputs) is None
        seen: set[str] = set()
        position = 0
        for item in payload[key]:
            if inside:
                proposed_for.append(pair)
            if not asked and _outside_the_goal(pair, inputs) is None:
                rejected.append(_rejection(index, item, NOT_ASKED.format(key=key)))
            elif position >= MAX_PER_CRITERION:
                rejected.append(
                    _rejection(
                        index,
                        item,
                        f"more than {MAX_PER_CRITERION} claims for {key}; "
                        f"only the first {MAX_PER_CRITERION} are considered",
                    )
                )
            else:
                admitted = _admit(index, item, pair, inputs, outline, run_tests, quotes)
                if admitted.withheld:
                    withheld.append(pair)
                elif admitted.claim is None:
                    assert admitted.rejection is not None
                    rejected.append(admitted.rejection)
                else:
                    kept, repeats, said = _distinct(admitted.claim, seen, index, admitted.rewritten)
                    merged.extend([pair] * repeats)
                    if kept is None:
                        # Nothing left that another claim does not already
                        # check: not a claim, so not one the cap counts.
                        merged_away += 1
                        index += 1
                        continue
                    claims.append(kept)
                    pruned.extend(admitted.pruned)
                    for each in admitted.quoted:
                        # Only what the kept claim still carries: a quote
                        # merged away as a repeat is the earlier claim's.
                        if each in kept.evidence and (*pair, each.path, each.text) not in quoted:
                            quoted.append((*pair, each.path, each.text))
                    if said is not None:
                        rewritten.append(said)
            position += 1
            index += 1

    notes: list[str] = []
    missing = [key for key in expected if not payload.get(key)]
    if missing:
        notes.append(
            f"the provider returned {len(expected) - len(missing)} of {len(expected)} "
            f"required entries; nothing was proposed for {', '.join(missing)}"
        )
    return Proposed(
        claims=claims,
        rejected=rejected,
        pruned=pruned,
        rewritten=rewritten,
        withheld=withheld,
        proposed_for=proposed_for,
        notes=notes,
        merged=merged,
        merged_away=merged_away,
        quoted=quoted,
    )


NOT_ASKED = "names criterion {key}, which this run did not ask about: code checks it from the goal's own words"

REPEATED = "repeated a check another claim for the same criterion already makes"


def _evidence_key(evidence: Any) -> str:
    """What makes two pieces of evidence the same check: the type and what it
    names, a path in forward slashes."""
    data = evidence.model_dump(mode="json")
    if isinstance(data.get("path"), str):
        data["path"] = data["path"].replace("\\", "/")
    return json.dumps(data, sort_keys=True)


def _distinct(
    claim: Claim, seen: set[str], index: int, rewritten: Rewritten | None
) -> tuple[Claim | None, int, Rewritten | None]:
    """One check per (criterion, evidence): `claim` without the evidence an
    earlier claim for the same criterion already carries (`seen`, updated in
    place), how many pieces left, and the rewrite to record.

    None when nothing is left. The sentence is rewritten in code's words when
    a piece that left is one it may describe -- anything but a `file_exists`
    on a path the claim's own remaining `contains` still names, which checks
    that the file is there anyway."""
    keep: list[Any] = []
    gone: list[Any] = []
    for evidence in claim.evidence:
        key = _evidence_key(evidence)
        if key in seen:
            gone.append(evidence)
        else:
            seen.add(key)
            keep.append(evidence)
    if not gone:
        return claim, 0, rewritten
    if not keep:
        return None, len(gone), None
    still_named = {e.path for e in keep if isinstance(e, ContainsEvidence)}
    silent = all(isinstance(e, FileExistsEvidence) and e.path in still_named for e in gone)
    kept = claim.model_copy(update={"evidence": keep})
    if silent and rewritten is None:
        return kept, len(gone), None
    kept = kept.model_copy(update={"statement": statement_of(keep)})
    return kept, len(gone), rewritten or Rewritten(index=index, statement=claim.statement, reason=REPEATED)


def admit_claim(
    item: Any,
    pair: tuple[int, int],
    inputs: Inputs,
    snapshot_text: str,
    *,
    run_tests: bool = False,
) -> Proposed:
    """One hand-built claim through the gate every model-proposed claim passes.

    For `check_claim` in the MCP server and the chat: the chat model is a
    model, so its claim gets the same admission — the wire shape, the numbers
    inside the goal, `contains` strings that are symbols the outline lists or
    the criterion quotes, commands quoted from their criterion, and a
    statement that is replaced by its evidence when it reads like a verdict
    or lost evidence to pruning. `item` is the claim without its numbers;
    `pair` is where it points. Returns a one-claim `Proposed` (its `pruned`
    and `rewritten` carry what was stripped and whether the sentence is
    code's), or raises `ProposerError` with the reason.
    """
    admitted = _admit(0, item, pair, inputs, symbols_by_path(snapshot_text), run_tests)
    if admitted.claim is None:
        # A withheld claim is refused here too: a one-claim gate has to say
        # why the claim did not reach the verifier, and the reason names the
        # flag.
        assert admitted.rejection is not None
        raise ProposerError(admitted.rejection.reason)
    inside = _outside_the_goal(pair, inputs) is None
    return Proposed(
        claims=[admitted.claim],
        pruned=admitted.pruned,
        rewritten=[admitted.rewritten] if admitted.rewritten is not None else [],
        proposed_for=[pair] if inside else [],
    )


@dataclass(frozen=True)
class _Admission:
    """What the per-claim gate decided: exactly one of a claim (with what was
    pruned from it, and whether its statement was rewritten), a rejection, or
    a rejection that is `withheld` — every piece of evidence a command while
    commands may not run, which is the user's choice and not the model's
    mistake."""

    claim: Claim | None = None
    rejection: Rejected | None = None
    pruned: list[Pruned] = field(default_factory=list)
    rewritten: Rewritten | None = None
    withheld: bool = False
    quoted: list[ContainsEvidence] = field(default_factory=list)
    """The evidence in `claim` admitted as a quote and on no other ground."""


def _admit(
    index: int,
    item: Any,
    pair: tuple[int, int],
    inputs: Inputs,
    outline: dict[str, frozenset[str]],
    run_tests: bool,
    quotes: Mapping[str, Collection[str]] | None = None,
) -> _Admission:
    """The per-claim gate."""
    try:
        wire = _WireClaim.model_validate(item)
    except ValidationError as exc:
        reason = f"does not fit the claim schema: {problems(exc)}"
        return _Admission(rejection=_rejection(index, item, reason))
    # Range before the rest: the other rules need the criterion's text.
    reason = _outside_the_goal(pair, inputs) or _placeholder_target(pair, inputs)
    if reason:
        return _Admission(rejection=_rejection(index, item, reason))
    claim = Claim(
        statement=wire.statement, evidence=wire.evidence, phase=pair[0], criterion=pair[1]
    )
    criterion = inputs.phases[claim.phase - 1].criteria[claim.criterion - 1]
    kept, dropped, quoted = _prune(index, claim, outline, criterion, run_tests, quotes)
    if kept is None:
        # One warning for one dropped claim: the rejection names what was
        # dropped, and nothing goes in `pruned`.
        reason = "every piece of evidence was dropped: " + "; ".join(
            _dropped_line(each) for each in dropped
        )
        withheld = all(each.reason == RUN_OFF for each in dropped)
        return _Admission(rejection=_rejection(index, item, reason), withheld=withheld)
    # The evidence left is grounded, so the claim stands; only the sentence
    # beside it is in question. A statement is display -- the verdict is the
    # verifier's -- and it must not say more than the verifier will check: a
    # verdict word in it is the model deciding, and a sentence that described
    # evidence now pruned would sit beside a verdict that never checked it.
    # Either way the sentence becomes the kept evidence in code's words.
    reason = _verdict_leak(claim, inputs)
    if reason is None and dropped:
        reason = "lost evidence to pruning"  # the pruned warnings say which
    rewritten = None
    if reason is not None:
        rewritten = Rewritten(index=index, statement=claim.statement, reason=reason)
        kept = kept.model_copy(update={"statement": statement_of(kept.evidence)})
    return _Admission(claim=kept, pruned=dropped, rewritten=rewritten, quoted=quoted)


def statement_of(evidence: list[Evidence]) -> str:
    """A claim's evidence as one sentence in code's words, one clause per
    piece: `src/auth.py exists`, `src/auth.py contains def login`, `pytest
    tests/ exits 0`. Exactly what the verifier checks and nothing more, so a
    statement rendered here can never describe a check that did not happen.
    Carries no verdict word: a property test pins it. The words are
    `models.checked_words`', the report's verdict line, so a rewritten
    sentence and that line never differ."""
    return checked_words(Claim(statement="-", evidence=list(evidence), phase=1, criterion=1))


GUESSED = "not in the outline the model was shown, nor quoted by the criterion for that file"
NOT_QUOTED = "not quoted word for word from the criterion"
RUN_OFF = "commands do not run without --run-tests"


def _prune(
    index: int,
    claim: Claim,
    outline: dict[str, frozenset[str]],
    criterion: str,
    run_tests: bool,
    quotes: Mapping[str, Collection[str]] | None = None,
) -> tuple[Claim | None, list[Pruned], list[ContainsEvidence]]:
    """Remove evidence the model had no grounds for.

    The rule for `contains`: its text must be a symbol the outline lists under
    that exact path — the only strings the model was shown as file content —
    or a symbol the criterion itself quotes in backticks for that file
    (`models.symbol_anchors`): quoted from the goal, like a command from its
    criterion, so a `def login` the file lost is checked and fails instead of
    being pruned as a guess and leaving the claim to pass on the file alone.
    Symbols only (not any substring of the snapshot, which would accept `e`),
    under the same path (a symbol from another file is still a guess about
    this one, and a quoted symbol on a file the criterion did not pair it
    with is too), and never unquoted prose from the goal or the state file.

    The rule for `test_passes`: the command, tokens joined by one space, must
    occur in `criterion` bounded by whitespace (backticks stripped, whitespace
    collapsed). `pytest tests/` is quoted from "`pytest tests/` passes";
    `pytest tests` and `pytest -x tests/` are not. And with `run_tests` off,
    every command is pruned: nothing the user did not opt into gets as far as
    the verifier.

    **What the gate matched is what goes on.** The comparisons above are
    forgiving -- an outline head is matched with the text stripped, a quoted
    head with its whitespace collapsed (`models.anchors_of`), the path with
    backslashes turned and a leading `./` dropped -- and the verifier is not:
    it searches for the string as written, under the path as written. So
    grounded evidence is rewritten to the text that matched and the path as
    the snapshot spells it before it leaves this function. Found on
    2026-10-06: ` def login ` was admitted as the head `def login`, was not
    found in a file that declares it, and contradicted a Done line naming a
    file that was fine. A `file_exists` path is turned the same way: on a
    system where a backslash is a letter, `src\\auth.py` named no file while
    the join still read it as `src/auth.py`. The match itself is not widened:
    a string that is not a head stripped or collapsed is the guess it was.

    A third source exists for an investigation alone (`quotes`, None for
    every other caller): a *quote* -- a whole line one of its read tools
    returned for that exact path this run, so still file content the model
    was shown and nothing it guessed (docs/boundaries/investigation.md).
    The first two keep precedence: a string either of them
    grounds is not a quote. A quote is rewritten to the line as stored and
    the path as listed, so the verifier searches for the very bytes the gate
    compared -- padding or a path spelled another way must not turn a line
    that is there into a failed check -- and it is returned in the third
    list, for the verifier to treat as what it is (`verifier.lapse`).

    Returns the claim with pruned evidence removed — None if nothing is
    left — plus one `Pruned` per removal, plus the evidence admitted as
    quotes. `file_exists` is never pruned: the prompt tells the model to name
    paths that should exist, and a missing one is how a false Done line gets
    caught.
    """
    kept: list[Evidence] = []
    dropped: list[Pruned] = []
    quoted: list[ContainsEvidence] = []
    changed = False
    for evidence in claim.evidence:
        if isinstance(evidence, ContainsEvidence):
            path = _normalise(evidence.path)
            shown = outline.get(path, frozenset())
            text = evidence.text.strip()
            # The text each source compared, which is the text that goes on:
            # the outline's stripped, the criterion's with whitespace
            # collapsed (`anchors_of`), a quote's stripped.
            matched: str | None = None
            if text in quotable(shown):
                matched = text
            elif quotes_symbol(criterion, evidence):
                matched = " ".join(evidence.text.split())
                # The criterion's rule for the file is the join's: a trailing
                # slice names it. The verifier opens a path, so it is handed
                # the one listed file the slice names, when there is one.
                path = _listed(path, outline)
            elif quotes is not None and text in quotes.get(path, ()):
                matched = text
            if matched is None:
                dropped.append(
                    Pruned(index=index, path=evidence.path, text=evidence.text, reason=GUESSED)
                )
                continue
            is_quote = matched == text and text not in quotable(shown) and not quotes_symbol(criterion, evidence)
            if (evidence.path, evidence.text) != (path, matched):
                evidence = ContainsEvidence(type="contains", path=path, text=matched)
                changed = True
            if is_quote:
                quoted.append(evidence)
        elif isinstance(evidence, TestPassesEvidence):
            command = " ".join(evidence.argv)
            reason = None if run_tests else RUN_OFF
            if reason is None and not _quoted(command, criterion):
                reason = NOT_QUOTED
            if reason is not None:
                dropped.append(Pruned(index=index, path=None, text=command, reason=reason))
                continue
        kept.append(evidence)
    if not kept:
        return None, dropped, []
    if dropped or changed:
        claim = claim.model_copy(update={"evidence": kept})
    return claim, dropped, quoted


def _dropped_line(pruned: Pruned) -> str:
    where = f" in {pruned.path}" if pruned.path is not None else ""
    return f"{pruned.text!r}{where} ({pruned.reason})"


def _quoted(command: str, criterion: str) -> bool:
    """True when `command` occurs in `criterion` as whole whitespace-separated
    words. Backticks are the goal file's own quoting, not part of a command."""
    prose = " ".join(criterion.replace("`", " ").split())
    return re.search(r"(?<!\S)" + re.escape(command) + r"(?!\S)", prose) is not None


def quotable(shown: frozenset[str]) -> frozenset[str]:
    """Each symbol line as the outline shows it, plus its bare name: `def check`
    and `check`. The prompt asks for the whole line, but a model that drops
    the keywords is still quoting the outline, not guessing at contents — the
    first live run proposed nothing but bare names and would have died on
    them. Anything that is not one of these two forms stays a guess."""
    return shown | frozenset(_bare(line) for line in shown) - {""}


_bare = bare_name
"""`models.bare_name`, kept under the name this module's tests know it by:
the report's symbol rule needs the same bare form, and the report may not
import the proposer."""


def _normalise(path: str) -> str:
    """Evidence paths as the snapshot writes them: forward slashes, no `./`."""
    return path.replace("\\", "/").removeprefix("./")


def _listed(path: str, outline: Mapping[str, object]) -> str:
    """The listed file a normalised path names: itself when the listing has
    it; else the one listed file it is a trailing slice of (`models.py` for
    `src/app/models.py`, whole components only); else itself, unchanged --
    a path that names no listed file, or several, is left to fail or pass on
    its own, as it always did."""
    if path in outline:
        return path
    longer = [name for name in outline if name.endswith("/" + path)]
    return longer[0] if len(longer) == 1 else path


def problems(exc: ValidationError) -> str:
    """Pydantic's errors as one line: `field.path: message; ...`."""
    return "; ".join(
        f"{'.'.join(str(part) for part in error['loc']) or '<root>'}: {error['msg']}"
        for error in exc.errors()
    )


def _rejection(index: int, item: Any, reason: str) -> Rejected:
    statement = item.get("statement") if isinstance(item, dict) else None
    return Rejected(
        index=index,
        reason=reason,
        statement=statement if isinstance(statement, str) else None,
    )


def _outside_the_goal(pair: tuple[int, int], inputs: Inputs) -> str | None:
    """Why (phase, criterion) does not point inside this goal, or None."""
    phase, criterion = pair
    if not 1 <= phase <= len(inputs.phases):
        return f"names phase {phase}, but the goal has {len(inputs.phases)} phase(s)"
    criteria = inputs.phases[phase - 1].criteria
    if not 1 <= criterion <= len(criteria):
        return f"names criterion {phase}.{criterion}, but that phase has {len(criteria)} criteria"
    return None


def _placeholder_target(pair: tuple[int, int], inputs: Inputs) -> str | None:
    """A criterion that starts with TODO has not been written; no fact about
    the disk can be evidence for it. `samt init` writes such a line so the
    goal file parses; a claim against it would make a stub read as met."""
    phase, criterion = pair
    if not placeholder(inputs.phases[phase - 1].criteria[criterion - 1]):
        return None
    return f"names criterion {phase}.{criterion}, which is a TODO placeholder: write the criterion first"


def _verdict_leak(claim: Claim, inputs: Inputs) -> str | None:
    """The rule: a verdict word in the statement is a leak unless the criterion
    the claim is attached to uses that same word.

    A set difference, per word: the words the goal itself uses are the user's
    vocabulary and quoting them is not deciding; any other verdict word is the
    model deciding, whatever the grammar around it. Under a criterion that
    never mentions a verdict — nearly all of them — nothing is tolerated.
    """
    criterion = inputs.phases[claim.phase - 1].criteria[claim.criterion - 1]
    leaked = _verdict_words(claim.statement) - _verdict_words(criterion)
    if not leaked:
        return None
    return (
        f"reads like a verdict ({', '.join(sorted(leaked))}); the model proposes, "
        "it does not decide"
    )


def _verdict_words(text: str) -> set[str]:
    """The verdict names appearing in `text`, upper-cased for comparison."""
    return {word.upper() for word in _VERDICT_WORDS.findall(text)}
