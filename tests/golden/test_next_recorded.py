"""`samt next`'s writer, recorded: one live call per instruction kind, replayed offline.

Step 4 of the plan ("Measurement", the first of the three things
that stand where a bar would): `samt next` has no bar and no standing of its
own, because nothing happens without a typed approval of the exact text.
What stands instead is a recording the user types -- one call per kind over
a fixed set of facts and pictures taken from the goldens -- replayed offline,
each pinned to pass code's checks and shown beside the template the command
would have fallen back to, so a person can read the two.

The set is `SET`: the kind, the golden whose recorded report (or whose
stored findings) carries a fact of that kind, and where the fact comes from.
The report kinds take the golden's expected report (`tests/golden/expected`,
what `samt .` prints there) with no agents run stored; the finding kinds take
the findings the first cleared (specialists, judge) pair's first recorded
agents run approved on that golden, replayed from `tests/fixtures/agents`
once, at record time, and stored in the transcript so the replay needs
nothing else. `behind` -- a criterion of a phase before the current one not
met -- has no golden to record from and never will: the current phase is
the first incomplete one (`report.build`), so every phase before it is
complete; a test pins that no golden yields one.

Each transcript is `tests/fixtures/next/<kind>/<destination slug>.json`:
the destination, the golden, the facts the writer was given (the candidate
and the whole picture, the same bytes `samt next` would have sent), the one
completion as the provider returned it, and what came back. The offline test
runs the same body the command runs (`cli.write_instruction`) over the
stored completion and pins that the model's text, not the template, came
back and passes `instructions.check` against the golden as it stands now.
The test that records is opt-in (`SAMT_RECORD=1`) and the only one in this
file that may call a model.
"""

import json
import os
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from test_instructions import AT, EXPECTED, GOLDENS, RUN_AT, listing_of

import samt.cli
from samt import env, findings, instructions, measure, providers
from samt.cli import _pair_facts, transcript_secrets, write_instruction
from samt.loader import casefolds, load
from samt.models import Report
from samt.proposer import KEY_ENV, MODEL, MODEL_ENV, Recording, Replaying, make_client
from samt.report import render_text
from samt.trust import Consent, Destination

from .test_golden import TESTS

FIXTURES = TESTS / "fixtures" / "next"
RECORD_NEXT = "SAMT_RECORD=1 uv run pytest tests/golden -k test_record_next -s"


@dataclass(frozen=True)
class Source:
    """Where one kind's fact is taken from."""

    kind: str
    golden: str
    key: str | None
    """The criterion a report fact or a finding is on; None for a drift."""


SET: tuple[Source, ...] = (
    Source("contradicted", "planted", "2.1"),
    Source("guard-broken", "guarded", "1.2"),
    Source("not-as-claimed", "stub", "1.1"),
    Source("cannot-fail", "vacuous", "2.1"),
    Source("drift", "drift_module", None),
    Source("next-step", "midway", "2.2"),
)
"""One golden per kind the goldens can carry; `behind` is the seventh of
`instructions.KINDS` and has none (the module docstring)."""

FINDING_KINDS = frozenset({"not-as-claimed", "cannot-fail", "drift"})


@pytest.fixture(autouse=True)
def _offline(monkeypatch, request):
    if request.node.name != "test_record_next_transcripts":
        monkeypatch.delenv(KEY_ENV, raising=False)


# --- the facts and the picture, from the goldens ------------------------------------------


@dataclass(frozen=True)
class Facts:
    root: Path
    inputs: Any
    listing: list[str]
    report: Report
    result: findings.Result | None
    candidate: instructions.Candidate
    picture: str


def facts_for(source: Source, result: findings.Result | None) -> Facts:
    """The one candidate of `source.kind` the golden yields from its expected
    report and `result`, and the picture the writer is shown -- built as
    `samt next` builds them, with no checks run and no model asked."""
    root = GOLDENS / source.golden
    report = Report.model_validate_json((EXPECTED / f"{source.golden}.json").read_text(encoding="utf-8"))
    inputs = load(root)
    pair, standing, warning = _pair_facts(result)
    cands, aside = instructions.candidates(inputs, report, report_at=AT, result=result, warning=warning, pair=pair)
    matching = [c for c in cands if c.fact.kind == source.kind and c.key == source.key]
    assert len(matching) == 1, (source, [(c.fact.kind, c.fact.where) for c in cands], aside)
    picture = instructions.picture(inputs, render_text(report), report_at=AT, checks_why=None, result=result, pair=pair, standing=standing)
    return Facts(root, inputs, listing_of(root), report, result, matching[0], picture)


def result_for(source: Source, approved: dict[str, list[Any]], specialists: Destination, judge: Destination) -> findings.Result | None:
    """The stored agents run a finding kind's fact comes from: the pair's
    approved findings on the golden, as `samt agents` would have stored
    them; None for a report kind (no run stored)."""
    if source.kind not in FINDING_KINDS:
        return None
    root = GOLDENS / source.golden
    inputs = load(root)
    return findings.Result(
        project=source.golden,
        at=RUN_AT,
        specialists=specialists,
        judge=judge,
        complete=True,
        findings=tuple(findings.stored(each, inputs) for each in approved[source.golden]),
    )


def use_client(monkeypatch, client: Any) -> None:
    """Make `write_instruction`'s one call build `client` instead of the
    SDK's: through the globals of the `propose` `samt.cli` bound at import,
    as `tests/test_cli.py` does."""
    monkeypatch.setitem(samt.cli.propose.__globals__, "make_client", lambda: client)


def written(monkeypatch, facts: Facts, model: str, client: Any, paid: Callable[..., None]) -> tuple[str, bool, str | None]:
    use_client(monkeypatch, client)
    return write_instruction(
        facts.root,
        Consent(),
        model,
        facts.candidate,
        facts.picture,
        facts.listing,
        facts.inputs,
        casefold=casefolds(facts.root),
        template=False,
        paid=paid,
    )


def show(facts: Facts, text: str) -> None:
    """The model's text and the template side by side, then the instruction
    whole, for a person to read under `-s`."""
    candidate = facts.candidate
    print(f"\n{instructions.kind_words(candidate.fact.kind)} on {candidate.fact.where} ({facts.root.name}):")
    print("  the model's text:")
    for line in text.splitlines():
        print(f"    {line}")
    print("  the template:")
    for line in instructions.template(candidate).splitlines():
        print(f"    {line}")
    print("  as it would be delivered:")
    for line in instructions.whole(text, candidate).splitlines():
        print(f"    {line}")


# --- the recordings, replayed ---------------------------------------------------------------


def transcripts() -> list[Path]:
    return sorted(FIXTURES.glob("*/*.json")) if FIXTURES.exists() else []


def source_of(kind: str) -> Source:
    return next(source for source in SET if source.kind == kind)


@pytest.mark.parametrize("path", transcripts(), ids=lambda path: f"{path.parent.name}/{path.stem}")
def test_recorded_text_passes_the_checks_and_is_shown_beside_its_template(monkeypatch, path: Path):
    """One recording replayed through the body `samt next` runs: the model's
    text came back (not the template), passes code's checks against the
    golden as it stands now, and rests on the same fact -- the candidate's
    id, the kind, the fact's identity and the goal version -- the goldens
    yield today, so a reworded criterion or a changed expected report
    invalidates the recording instead of hiding behind it."""
    fixture = json.loads(path.read_text(encoding="utf-8"))
    source = source_of(fixture["kind"])
    assert path.parent.name == source.kind
    destination = Destination(provider=fixture["provider"], model=fixture["model"], base_url=fixture["base_url"])
    assert path.stem == measure.slug(destination)
    result = findings.Result.model_validate(fixture["result"]) if fixture["result"] is not None else None
    facts = facts_for(source, result)
    recorded = instructions.Candidate.model_validate(fixture["candidate"])
    assert facts.candidate.id == recorded.id and facts.candidate == recorded
    # The wire is frozen (the plan, "The wire is frozen", step 2):
    # the picture the writer is shown is the bytes this recording was made on.
    # A screen change that leaks into `instructions.picture`, `_kind_words`,
    # `findings.finding_lines` or `cli._pair_facts` fails here, offline. The
    # report's lines (`report.render_text`) reach the picture on purpose since
    # the plan: a change to them is a re-recording.
    assert facts.picture == fixture["picture"]
    if source.kind in FINDING_KINDS:
        planted = {(each.kind, each.criterion, each.paths) for each in measure.AGENTS_PLANTED[source.golden]}
        fact = facts.candidate.fact
        assert any(kind == fact.kind and criterion == fact.key and fact.path in paths for kind, criterion, paths in planted), fact
    paid: list[tuple[Any, Any, int]] = []
    body, is_template, why = written(monkeypatch, facts, fixture["model"], Replaying(fixture["completions"]), lambda *a: paid.append(a))
    assert why is None and not is_template, why
    assert body == fixture["text"]
    assert len(paid) == 1
    checked = instructions.check(body, facts.candidate, facts.listing, facts.inputs, casefold=casefolds(facts.root))
    assert checked.problem is None and checked.text == body
    whole = instructions.whole(body, facts.candidate)
    assert whole.splitlines()[-2].startswith("-- rests on: ") and whole.splitlines()[-1].startswith("-- change only ")
    show(facts, body)


@pytest.mark.skipif(not transcripts(), reason=f"not yet recorded; run: {RECORD_NEXT}")
def test_every_kind_the_goldens_carry_is_recorded_for_every_destination():
    """Once any recording exists, every kind of `SET` is recorded for each
    destination that recorded one: a destination's set is whole or absent."""
    by_destination: dict[str, set[str]] = {}
    for path in transcripts():
        by_destination.setdefault(path.stem, set()).add(path.parent.name)
    wanted = {source.kind for source in SET}
    for slug, kinds in by_destination.items():
        assert kinds == wanted, (slug, wanted - kinds)


def test_the_set_covers_every_kind_but_behind_and_no_golden_carries_a_behind_fact():
    """The seventh kind, `behind`, cannot be recorded from a golden, and the
    reason is the report's own rule: the current phase is the first
    incomplete one, so no earlier phase has a criterion not met. The eighth,
    `lane`, has no recording because no model writes it: `samt lane` sends
    the agent back with the template alone."""
    assert {source.kind for source in SET} == set(instructions.KINDS) - {"behind", "lane"}
    for name in sorted(path.stem for path in EXPECTED.glob("*.json")):
        root = GOLDENS / name
        report = Report.model_validate_json((EXPECTED / f"{name}.json").read_text(encoding="utf-8"))
        cands, _ = instructions.candidates(load(root), report, report_at=AT, result=None, warning=None, pair=None)
        assert not [c for c in cands if c.fact.kind == "behind"], name
        if report.current_phase is not None:
            assert all(phase.complete for phase in report.phases if phase.number < report.current_phase), name


def test_the_facts_and_pictures_are_the_same_bytes_on_every_build():
    """The set the recordings are made over is fixed: the same golden, the
    same fact and the same picture on every build, with nothing read from
    the config directory and nothing stored (the record test's inputs are
    reproducible by the replay)."""
    for source in SET:
        if source.kind in FINDING_KINDS:
            continue
        first, second = facts_for(source, None), facts_for(source, None)
        assert first.candidate == second.candidate and first.picture == second.picture
        assert first.candidate.fact.kind == source.kind and first.candidate.key == source.key
        assert instructions.NO_AGENTS_RUN in first.picture


# --- the recording ----------------------------------------------------------------------------


@pytest.mark.skipif(
    not os.environ.get("SAMT_RECORD"),
    reason=f"opt-in: hits the network and spends money (one writer call per kind, {len(SET)} calls). Run: {RECORD_NEXT}",
)
def test_record_next_transcripts(monkeypatch):
    """Not a test of behaviour: the sanctioned live run of the writer over
    `SET`, one call per kind, each through `cli.write_instruction` as `samt
    next` runs it, and the model's text, the template and the delivered
    whole printed for review. The key is found the way `samt .` finds it:
    the shell, else this repository's `.env`. The model is `SAMT_MODEL`,
    else the measured default. The finding kinds' facts are the first
    cleared pair's first recorded agents run, replayed here once. The
    ceiling is said before the first call, as the command says it; each
    call's price line comes from `write_instruction` itself. A transcript
    already recorded for this destination and kind is replaced."""
    from . import test_agents_measured as agents_recorded

    root = TESTS.parent
    for name in env.apply(root)[0]:
        monkeypatch.setenv(name, os.environ.pop(name))
    model = os.environ.get(MODEL_ENV) or MODEL
    selection = providers.select()
    assert selection.problem is None, selection.problem
    destination = Destination(provider=selection.provider.name, model=model, base_url=selection.base_url or "")
    secrets = transcript_secrets(selection)

    cleared = next(
        rec
        for rec in agents_recorded.transcripts()
        if measure.shipped_pair(rec.specialists, rec.judge) == measure.CLEARED
    )
    wanted = {source.golden for source in SET if source.kind in FINDING_KINDS}
    replayed = agents_recorded.replay(
        agents_recorded.Recorded(
            specialists=cleared.specialists,
            judge=cleared.judge,
            run=cleared.run,
            scripts={name: script for name, script in cleared.scripts.items() if name in wanted},
        )
    )
    assert not replayed.failed, replayed.failed
    print(f"\nfinding facts from {measure.pair_words(cleared.specialists, cleared.judge)}, {cleared.run}")

    facts = {source.kind: facts_for(source, result_for(source, replayed.approved, cleared.specialists, cleared.judge)) for source in SET}
    # The ceiling in tokens, as `samt next` counts a run's (`_next_cost_line`),
    # before the first call; the dollar figure needs the provider's list,
    # which no test reads, so each call's price line is `write_instruction`'s.
    tokens_in = sum(measure.tokens_of(len(instructions.SYSTEM) + len(each.picture) + len(instructions.facts_text(each.candidate))) for each in facts.values())
    print(f"\nceiling: {len(SET)} calls, about {tokens_in:,} tokens in all, output at the {instructions.MAX_TOKENS}-token cap per call")
    sdk = make_client()
    total = 0.0
    for source in SET:
        each = facts[source.kind]
        recording = Recording(sdk)
        costs: list[float | None] = []
        body, is_template, why = written(monkeypatch, each, model, recording, lambda usage, cost, retries: costs.append(cost))
        assert len(recording.kept) == 1, (len(recording.kept), why)
        payload = json.dumps(
            {
                "model": model,
                "provider": destination.provider,
                "base_url": destination.base_url,
                "kind": source.kind,
                "golden": source.golden,
                "report_at": AT,
                "result": each.result.model_dump() if each.result is not None else None,
                "candidate": each.candidate.model_dump(),
                "picture": each.picture,
                "seconds": recording.seconds,
                "completions": recording.kept,
                "text": None if is_template else body,
                "template": is_template,
                "why": why,
            },
            indent=2,
            ensure_ascii=False,
        ) + "\n"
        assert "sk-or" not in payload and not any(secret and secret in payload for secret in secrets)
        where = FIXTURES / source.kind / f"{measure.slug(destination)}.json"
        where.parent.mkdir(parents=True, exist_ok=True)
        where.write_bytes(payload.encode("utf-8"))
        total += (costs[0] or 0.0) if costs else 0.0
        print(f"\nrecorded {source.kind} on {source.golden}: cost {costs[0] if costs else None}; written to {where}")
        if is_template:
            print(f"  the template is shown: {why}")
        show(each, body)
    print(f"\ntotal cost {total}")
