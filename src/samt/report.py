"""Render verdicts. Nothing here decides one.

`build` folds the verifier's results into a `Report` — which criterion is met,
which phase is complete, where the first gap is — and `render_text` /
`render_json` print that one object, so the two outputs cannot disagree.

Three facts are derived, each a count over verdicts and nothing else:

- a criterion is **met** when it has at least one claim and every claim on it
  is VERIFIED. One failed claim sinks the criterion, the way one failed piece
  of evidence sinks a claim in the verifier. No claims at all is not met
  either, because "we did not look" must never read as "nothing is missing";
- a phase is **complete** when every one of its criteria is met;
- the **current phase** is the first, in FINAL_RESULT.md order, that is not
  complete. VERIFIED claims further ahead do not move it: you are where the
  first gap is, not where the furthest success is. The next step is the first
  unmet criterion of that phase.

One more fact is *stated*, and it is not a verdict: **coverage** — which
criteria the model sent at least one claim for. A criterion with no claims is
labelled by why: `[not proposed]` when the model never looked (the tool
failed to look, not the project to be done), `[dropped]` when it proposed and
the gate dropped every claim, `[placeholder]` for a TODO line, `[command not
claimed]` when file evidence passed but the command the criterion names was
never claimed, `[symbol not claimed]` when every claim passed but a symbol
the criterion quotes was never checked. The header counts the first of those, loudly: a run that
looked at one criterion in ten must not read as a project that regressed.
Coverage decides labels and one header line only — `met`, the verdicts, the
counts and the current phase are computed exactly as if it did not exist, and
a test pins that.

CONTRADICTED is a failed claim like any other in that arithmetic. What it
changes is how loudly the text says so: every contradiction is printed before
anything else, with the PROJECT_STATE.md line it contradicts quoted verbatim,
and the word never appears in the output unless there was one.

One class of criterion gets a stricter rule: a criterion that states a
command result (`pytest tests/ passes`). File evidence — a path exists, a file
contains a symbol — proves something weaker than the criterion, so such a
criterion is **met** only when, on top of every claim being VERIFIED, at least
one of them carries `test_passes` evidence: the command actually ran and
exited 0. And without `run_enabled` (the CLI's `--run-tests`) no command can
have run, so the criterion is reported as not run and is never met; a
criterion Samt did not check must never read as done. Detection is a closed
list of command phrases (`command_shaped`), deliberately broader than the
runner allowlist in `models.RUNNERS`: `npx jest` is command-shaped and may
never run, which is the right way round — a test asserts every runner on the
allowlist is command-shaped, so a runnable command can never be met on file
evidence alone.

The same rule, for a symbol: a criterion that quotes one in backticks
("`src/auth.py` contains `def login`", `models.symbol_anchors`) is **met**
only when a VERIFIED claim carries `contains` evidence for that symbol on
that file (`models.anchors_of`, the rule the proposer's gate grounds the
evidence by). Without it, every claim can pass on the file alone while the
symbol is gone — the false success the `guarded` golden was built around —
so `unchecked_symbols` keeps the line at `[symbol not claimed]` until
something looked. The run sees to it that something does: code builds the
check for every quoted head the model left out (`cli._anchoring`), and this
module judges nothing about who wrote a claim. An unquoted symbol is prose,
not an anchor: docs/guide.md says why.

No disk, no LLM: this module imports the standard library and `samt.models`,
and nothing else. A test asserts that neither the SDK nor any other stage of
the pipeline is reachable from it.
"""

import json
import re
from collections import Counter
from collections.abc import Collection, Sequence

from samt.models import (
    ClaimResult,
    ContainsEvidence,
    CriterionReport,
    Inputs,
    Phase,
    PhaseReport,
    SOURCE_KINDS,
    Probed,
    Report,
    Verdict,
    anchors_of,
    checked_words,
    command_shaped,  # noqa: F401  re-exported: this is where its readers found it
    criterion_words,
    guard,
    placeholder,
    quoted_files,
    symbol_anchors,
)


def build(
    results: list[ClaimResult],
    inputs: Inputs,
    run_enabled: bool = False,
    proposed: Sequence[tuple[int, int]] = (),
    changed: Sequence[str] = (),
    probes: Sequence[Probed] = (),
    sealed: Collection[tuple[int, int]] = (),
    timed_out: Sequence[tuple[int, int]] = (),
    timeout: float | None = None,
) -> Report:
    """Fold the verifier's results into a `Report` against the goal in `inputs`.

    `run_enabled` says whether commands could have run this time; it decides
    only how a command-shaped criterion is labelled, never a verdict.

    `changed` is the paths that moved during the run (`snapshot.changed`);
    the verifier has already settled the results that read one, so here it
    is copied onto the report for the header to name. Display, never a
    verdict.

    `probes` is the load-bearing probes and what each found (`bearing.py`).
    The verifier has already made a hollow test's claim UNVERIFIED
    (`verifier.discount`), so here the outcomes are a record, copied onto
    the report for the header to count -- nothing below reads them.

    `sealed` is the (phase, criterion) of every criterion the user keeps a
    sealed test for. Like a command result, such a criterion cannot be
    checked while commands may not run, so without `run_enabled` it is
    reported as not run and is never met: a check withheld is not a check
    passed. With `run_enabled` the sealed test arrives as a claim like any
    other, in `results`, and this list changes nothing.

    `timed_out` is the criteria whose command or sealed test was killed at
    `timeout` seconds; the verifier already made those checks inconclusive,
    so here they are copied onto the report for the header to name. Display,
    never a verdict.

    `proposed` is one (phase, criterion) per claim the model sent, before the
    gate (`Proposed.proposed_for`). It is coverage: it fills each criterion's
    `proposed` count and the report's `not_proposed`/`dropped` lists, and
    nothing else reads it — `met`, the verdicts, the counts and the current
    phase come out identical with it and without it. Left empty, every
    criterion with no results reads as never looked at, which is the honest
    default for a caller that knows nothing more.

    Raises `ValueError` for a result whose claim points outside the goal. The
    proposer already rejects those, so reaching this means an upstream bug —
    fail loudly rather than drop the claim.
    """
    placed = _place(results, inputs)
    sent = Counter(proposed)

    phases: list[PhaseReport] = []
    for p, phase in enumerate(inputs.phases, start=1):
        criteria = []
        for c, text in enumerate(phase.criteria, start=1):
            here = placed.get((p, c), [])
            commands = command_shaped(text)
            verifiable = run_enabled or not (commands or (p, c) in sealed)
            # A TODO line is not a criterion yet: the proposer rejects claims
            # against it, and should one arrive anyway it still cannot be met.
            # A command criterion needs its command run, and a criterion that
            # quotes a symbol needs that symbol checked: file evidence alone
            # meets neither, whatever it says.
            met = (
                not placeholder(text)
                and verifiable
                and bool(here)
                and all(r.verdict is Verdict.VERIFIED for r in here)
                and (not commands or any(_ran_a_command(r) for r in here))
                and not unchecked_symbols(text, here)
            )
            criteria.append(
                CriterionReport(
                    number=c,
                    text=text,
                    met=met,
                    verifiable=verifiable,
                    proposed=sent[(p, c)],
                    results=here,
                )
            )
        phases.append(
            PhaseReport(
                number=p,
                title=phase.title,
                # A guard is watched, never counted: it holds or is broken
                # (its own tags), and neither moves the phase.
                complete=all(criterion.met for criterion in criteria if not guard(criterion.text)),
                criteria=criteria,
            )
        )

    current = next((phase for phase in phases if not phase.complete), None)
    next_criterion = None
    if current is not None:
        # The next step is something Samt could check this run. None means
        # the phase is blocked only by commands that did not run; the header
        # says so.
        first_gap = next(
            (c for c in current.criteria if c.verifiable and not c.met and not guard(c.text)), None
        )
        if first_gap is not None:
            next_criterion = (current.number, first_gap.number)

    # Coverage, over the criteria a run could have looked at: a placeholder
    # was never asked about, and a command criterion without --run-tests is
    # already labelled as not run.
    unlooked = [
        (phase.number, criterion.number)
        for phase in phases
        for criterion in phase.criteria
        if checkable(criterion) and not criterion.results
    ]
    not_outlined = unoutlined_criteria(inputs)
    return Report(
        current_phase=None if current is None else current.number,
        next_criterion=next_criterion,
        state_says_current_phase=inputs.state.current_phase,
        done_lines=len(inputs.state.done),
        verified=_count(results, Verdict.VERIFIED),
        unverified=_count(results, Verdict.UNVERIFIED),
        contradicted=_count(results, Verdict.CONTRADICTED),
        contradictions=[r for r in results if r.verdict is Verdict.CONTRADICTED],
        not_proposed=[
            (p, c) for p, c in unlooked if phases[p - 1].criteria[c - 1].proposed == 0
        ],
        dropped=[(p, c) for p, c in unlooked if phases[p - 1].criteria[c - 1].proposed > 0],
        changed=list(changed),
        timed_out=sorted(set(timed_out)),
        timeout=timeout if timed_out else None,
        not_outlined=[(p, c) for p, c, _ in not_outlined],
        not_outlined_kinds=sorted({kind for _, _, kinds in not_outlined for kind in kinds}),
        probes=list(probes),
        phases=phases,
    )


def unoutlined_criteria(inputs: Inputs) -> list[tuple[int, int, list[str]]]:
    """Every criterion that quotes a file in a source language Samt does not
    outline (`SOURCE_KINDS`), with the kinds it quotes: `(phase, criterion,
    ['.scala'])`, in goal order. A property of the goal's words, like
    `quoted_files`; the header says what it means for those lines."""
    found: list[tuple[int, int, list[str]]] = []
    for p, phase in enumerate(inputs.phases, start=1):
        for c, criterion in enumerate(phase.criteria, start=1):
            kinds = sorted({path.suffix.lower() for path in quoted_files(criterion) if path.suffix.lower() in SOURCE_KINDS})
            if kinds:
                found.append((p, c, kinds))
    return found


def checkable(criterion: CriterionReport) -> bool:
    """Whether this run could have looked at the criterion at all: not a TODO
    placeholder, and not a command criterion while commands may not run."""
    return criterion.verifiable and not placeholder(criterion.text)


def _place(
    results: list[ClaimResult], inputs: Inputs
) -> dict[tuple[int, int], list[ClaimResult]]:
    """Group results by (phase, criterion), keeping the verifier's order."""
    placed: dict[tuple[int, int], list[ClaimResult]] = {}
    for index, result in enumerate(results):
        p, c = result.claim.phase, result.claim.criterion
        if p > len(inputs.phases) or c > len(inputs.phases[p - 1].criteria):
            raise ValueError(
                f"results[{index}] names criterion {p}.{c}, which the goal does not have"
            )
        placed.setdefault((p, c), []).append(result)
    return placed


def _count(results: list[ClaimResult], verdict: Verdict) -> int:
    return sum(1 for result in results if result.verdict is verdict)


def unchecked_symbols(criterion: str, results: list[ClaimResult]) -> list[str]:
    """The symbols the criterion quotes (`models.symbol_anchors`) that no
    VERIFIED claim's `contains` evidence covers, by the gate's own rule
    (`models.quotes_symbol`). Empty for a criterion that quotes none. The
    report's half of the symbol rule: the gate lets a quoted symbol through
    as evidence, and this says whether anything actually carried it — so a
    claim on the file alone, or on a symbol claimed under the wrong file,
    cannot make the line read met."""
    covered = {
        anchor
        for result in results
        if result.verdict is Verdict.VERIFIED
        for evidence in result.claim.evidence
        if isinstance(evidence, ContainsEvidence)
        for anchor in anchors_of(criterion, evidence)
    }
    return [symbol for path, symbol in symbol_anchors(criterion) if (path, symbol) not in covered]


def _ran_a_command(result: ClaimResult) -> bool:
    return any(evidence.type == "test_passes" for evidence in result.claim.evidence)


# `command_shaped` lives in `models.py` beside `placeholder` -- both are facts
# about a criterion's text that the proposer's schema and this fold share -- and
# is re-exported here because this is where its readers first found it.

# A criterion's tag: the one word between its number and its text. Named here
# so `samt watch` styles names, not strings, and so a tag cannot drift between
# the renderer and the painter.
MET = "[met]"
NOT_MET = "[NOT met]"
"""Checked, and at least one claim failed."""
NOT_RUN = "[not run: pass --run-tests]"
NOT_PROPOSED = "[not proposed]"
"""The model sent no claim for it: nothing was checked. The tool did not look;
this says nothing about whether the project has done it."""
DROPPED = "[dropped]"
"""The model sent claims and the gate dropped every one; the warnings say why."""
COMMAND_NOT_CLAIMED = "[command not claimed]"
"""Every claim passed on file evidence, but the criterion names a command
result and no claim ran the command."""
SYMBOL_NOT_CLAIMED = "[symbol not claimed]"
"""Every claim passed, and the criterion quotes a definition head (`def
login`, in backticks) that no VERIFIED claim's `contains` carried for the
file the criterion names. The command rule's twin: a symbol criterion is
never met on file evidence alone, and this says nobody looked at the symbol
— not that it is gone. Since code builds that check from the line itself
(`cli._anchoring`), a run reaches this tag only when the check could not be
built — the path matches several files, or was not found by a walk cut
short — and a warning says which. Not a verdict."""
PLACEHOLDER_TAG = "[placeholder]"
"""A TODO line from `samt init`; the model was told to propose nothing."""
GUARD_HOLDS = "[guard holds]"
"""A `guard:` line whose every claim is VERIFIED: what already worked still
does. Not `[met]`: a guard is never progress."""
GUARD_BROKEN = "[guard BROKEN]"
"""A `guard:` line with a claim that failed: something that worked when the
goal was written does not now. Not `[NOT met]`, and it never moves the
phase; the header says it."""


# --- text ---------------------------------------------------------------------
#
# The report's own vocabulary is ASCII (`--`, `!!!`, `[met]`): the Windows
# console codepage mangles anything else. User text — titles, criteria, done
# lines — passes through untouched; what stdout does with it is the CLI's
# business, not this module's.

HEADLINE = "!!! CONTRADICTED: PROJECT_STATE.md says done, the disk says otherwise !!!"
BANNER = "!" * len(HEADLINE)

_VERDICT_WIDTH = max(len(verdict.value) for verdict in Verdict)

# The indentation grammar of `phase_lines`, in cells: a phase heading at 0, a
# criterion, a claim under it, a failed check's detail under that. Exported so
# `samt watch` can re-nest the lines into an outline by the same numbers and
# never by a guess; the golden reports pin that the output did not move.
CRITERION_INDENT = 2
CLAIM_INDENT = 8
DETAIL_INDENT = CLAIM_INDENT + _VERDICT_WIDTH + 2
_DETAIL_INDENT = " " * DETAIL_INDENT


def render_text(report: Report, details: bool = False) -> str:
    """The report for a person at a terminal.

    Three line lists, joined. They are public so that `samt watch` can put the
    same lines in its own regions (a pinned banner, a scrolling body) — the
    display composes them and never writes a line of report content itself.
    Each verdict line says what code checked (`checked_words`); the model's
    sentence is shown only under `details`.
    """
    lines = header_lines(report)
    if report.contradictions:
        lines.append("")
        lines.extend(contradiction_lines(report.contradictions, details=details))
    for phase in report.phases:
        lines.append("")
        lines.extend(phase_lines(phase, current=phase.number == report.current_phase, details=details))
    return "\n".join(lines) + "\n"


CHANGED_SHOWN = 3
"""How many moved files the header names before folding to a count."""


def changed_line(paths: Sequence[str]) -> str:
    """One line naming the files that moved during the run."""
    count = len(paths)
    noun = "file" if count == 1 else "files"
    names = ", ".join(paths[:CHANGED_SHOWN])
    if count > CHANGED_SHOWN:
        names += f" and {count - CHANGED_SHOWN} more"
    return (
        f"Changed during the run: {count} {noun} -- {names}; "
        "a failing check on one is inconclusive -- run again"
    )


PROBE_OUTCOMES = ("load-bearing", "hollow", "not probed")
"""`Probed.outcome`'s three words, in the order the header counts them. None
is a verdict or a tag: a hollow test's line reads `[NOT met]` because the
verifier made its claim UNVERIFIED, and the detail under it says why."""


def probed_line(probes: Sequence[Probed]) -> str:
    """One line counting the probes by outcome, a count of zero left out, the
    criteria named where a reader has something to do about it:
    `Probed: 2 load-bearing   1 hollow (3.1)   1 not probed (4.2)`. Why a
    symbol was not probed is a stderr warning and `probes[].detail`."""
    parts: list[str] = []
    for outcome in PROBE_OUTCOMES:
        found = [probe for probe in probes if probe.outcome == outcome]
        if not found:
            continue
        part = f"{len(found)} {outcome}"
        if outcome != "load-bearing":
            numbers: list[str] = []
            for probe in found:
                number = f"{probe.phase}.{probe.criterion}"
                if number not in numbers:
                    numbers.append(number)
            part += f" ({', '.join(numbers)})"
        parts.append(part)
    return "Probed: " + "   ".join(parts)


def header_lines(report: Report) -> list[str]:
    """Current phase, next step, the verdict counts, and what could not run."""
    total = len(report.phases)
    says = f'(PROJECT_STATE.md says: "{_first_line(report.state_says_current_phase)}")'
    if report.current_phase is None:
        plural = "s" if total != 1 else ""
        lines = [f"Goal reached: all {total} phase{plural} complete   {says}"]
    else:
        phase = report.phases[report.current_phase - 1]
        lines = [f"Current phase: {phase.number} of {total} -- {phase_title(phase)}   {says}"]
        if report.next_criterion is not None:
            p, c = report.next_criterion
            # The next step may be one nobody looked at: then it is not a gap
            # in the project that this run found, and the line must not read
            # as one.
            looked = "" if (p, c) not in report.not_proposed else " -- not proposed this run"
            lines.append(f"Next: {p}.{c} {criterion_words(f'{p}.{c}', phase.criteria[c - 1].text)}{looked}")
        else:
            blocked = [
                f"{phase.number}.{c.number}"
                for c in phase.criteria
                if not c.verifiable and not guard(c.text)
            ]
            verb = "names" if len(blocked) == 1 else "name"
            lines.append(
                f"Next: nothing to check in this phase without --run-tests -- "
                f"{', '.join(blocked)} {verb} a command result"
            )
    lines.append(criteria_line(report))
    summary = f"Verified {report.verified}   Unverified {report.unverified}"
    if report.contradicted:
        summary += f"   CONTRADICTED {report.contradicted}"
    lines.append(summary)
    if report.done_lines == 0:
        # Right under the counts: with no Done line there is nothing the disk
        # can contradict, and a zero there must not read as a clean project.
        lines.append(no_done_line())
    if report.changed:
        # Right under the counts, so a reader learns before any verdict that
        # some of them were read from a moving tree. Not a verdict word on it.
        lines.append(changed_line(report.changed))
    if report.probes:
        lines.append(probed_line(report.probes))
    hold, broken, unexamined = guard_counts(report)
    if hold or broken or unexamined:
        # Apart from the verdict counts and apart from the phases: a guard
        # is watched, never counted, and a broken one is said here first.
        parts = [
            f"{count} {word}"
            for count, word in ((hold, "hold"), (broken, "BROKEN"), (unexamined, "unexamined"))
            if count
        ]
        lines.append("Guards: " + "   ".join(parts))
    lines.extend(coverage_lines(report))
    unverifiable = [
        f"{phase.number}.{criterion.number}"
        for phase in report.phases
        for criterion in phase.criteria
        if not criterion.verifiable
    ]
    if unverifiable:
        lines.append(f"Not run (pass --run-tests): {', '.join(unverifiable)}")
    if report.timed_out:
        lines.append(timed_out_line(report.timed_out, report.timeout))
    if report.not_outlined:
        lines.append(not_outlined_line(report.not_outlined, report.not_outlined_kinds))
    return lines


NO_DONE = (
    "Done lines: none in PROJECT_STATE.md -- CONTRADICTED cannot fire yet: "
    "it needs a Done line the disk disproves"
)
"""The header's one line when the state file claims nothing. CONTRADICTED is
a Done line the disk disproves; with no Done line every failure can only be
UNVERIFIED, and a report that said nothing about it read as a project with
nothing wrong. Found on 2026-10-07: a new user's agent is never told to write
one, so the check was dead for everyone but this repo's developer. The line
names the verdict that cannot fire; it issues none."""


def no_done_line() -> str:
    return NO_DONE


def timed_out_line(criteria: Sequence[tuple[int, int]], timeout: float | None) -> str:
    """One line naming what was killed at the limit, the limit, and the flag
    that raises it -- the cause of a run that reads stalled, said where a
    reader looks first. No verdict word: the tool did not finish its look."""
    limit = f" at {timeout:g}s" if timeout is not None else ""
    if len(criteria) == 1:
        tail = "its command did not finish; pass --timeout SECONDS to give it longer"
    else:
        tail = "their commands did not finish; pass --timeout SECONDS to give them longer"
    # Since 2026-10-13 the limit can be remembered per project, and a reader
    # who met this line on every run is the one to tell.
    return f"Timed out{limit}: {_numbers(list(criteria))} -- {tail}, or samt setup --timeout SECONDS to remember it"


def not_outlined_line(criteria: Sequence[tuple[int, int]], kinds: Sequence[str]) -> str:
    """One line naming the criteria that quote a file in a source language
    Samt does not outline, and the kinds, so a reader knows before any
    verdict that no symbol can be checked there -- only that the file exists
    and a quoted command. No verdict word: the tool cannot look, and says so.
    Found by the audit of 2026-10-08 (finding 4): a project in such a
    language could only ever be verified on files and commands, and the user
    was never told."""
    verb = "names" if len(criteria) == 1 else "name"
    shown = " and ".join(kinds) if len(kinds) <= 2 else ", ".join(kinds[:-1]) + f" and {kinds[-1]}"
    return (
        f"Not outlined: {_numbers(list(criteria))} {verb} {shown} files -- "
        "no symbol can be checked there, only that a file exists and a quoted command"
    )


def coverage_lines(report: Report) -> list[str]:
    """What this run did not look at, said once and out loud.

    `Not proposed` is the tool's failure to look, counted against every
    criterion it could have looked at, so a run that covered one criterion in
    ten cannot pass for a project that regressed. `Dropped` is the model
    having looked and said only things the gate refused; the stderr warnings
    carry each reason.
    """
    lines: list[str] = []
    if report.not_proposed:
        total = sum(
            1 for phase in report.phases for criterion in phase.criteria if checkable(criterion)
        )
        lines.append(
            f"Not proposed: {len(report.not_proposed)} of {total} criteria got no claim "
            f"from the model -- {_numbers(report.not_proposed)}"
        )
    if report.dropped:
        lines.append(
            f"Dropped: {_numbers(report.dropped)} -- every claim failed the gate (see warnings)"
        )
    return lines


def _numbers(pairs: list[tuple[int, int]]) -> str:
    return ", ".join(f"{p}.{c}" for p, c in pairs)


def failed_details(result: ClaimResult) -> list[str]:
    """What a claim's failed checks said, in order, each wording once: two
    checks of one missing file both say it does not exist, and the line
    under the claim said it twice in the window (a trial of 2026-11-21).
    Words only: the checks and the verdict are the verifier's, unchanged."""
    return list(dict.fromkeys(check.detail for check in result.checks if not check.ok))


def _failed(result: ClaimResult, once: bool) -> list[str]:
    """Each failed check's detail; with `once`, each wording once (the
    window's, `failed_details`). Without it, as the report has always
    printed them: the goldens, and the lines the judge's view and the next
    writer's picture paste, which recordings were made on."""
    return failed_details(result) if once else [check.detail for check in result.checks if not check.ok]


def contradiction_lines(results: list[ClaimResult], *, details: bool = False, once: bool = False) -> list[str]:
    """Every CONTRADICTED result, before anything else, naming its accuser.
    The `claim:` line is the model's sentence, only under `details`
    (decided 2026-10-25); the prompts that paste the report never pass it."""
    lines = [BANNER, HEADLINE, BANNER]
    for index, result in enumerate(results):
        if index:
            lines.append("")
        lines.append(
            f"  [{result.claim.phase}.{result.claim.criterion}] PROJECT_STATE.md says done:"
        )
        lines.append(f"        > {result.contradicted_item}")
        lines.append("        disk says:")
        lines.extend(f"        - {detail}" for detail in _failed(result, once))
        if details:
            lines.append(f"        claim: {result.claim.statement}")
    return lines


MODEL_WROTE = "the model wrote: "
"""Under `--details`, beneath a verdict line, the claim's own sentence when
it is not code's words: what was proposed, never what was checked."""


def phase_lines(phase: PhaseReport, current: bool, *, details: bool = False, once: bool = False) -> list[str]:
    """One phase: its label, every criterion with its tag, every claim under it.

    A verdict line says what code checked, in code's words
    (`checked_words`), whatever the verdict: a model's sentence beside
    VERIFIED read as if the verifier had checked it (found 2026-10-25 on
    the `stub` golden, docs/boundaries/grounding.md). Under `details` the
    model's sentence follows, last under its claim. The judge's view and the
    next writer's picture paste these lines without `details`
    (the plan)."""
    lines = [f"Phase {phase.number} -- {phase_title(phase)}  [{phase_label(phase, current)}]"]
    for criterion in phase.criteria:
        lines.append(f"  {phase.number}.{criterion.number} {tag(criterion)} {criterion_words(f'{phase.number}.{criterion.number}', criterion.text)}")
        for result in criterion.results:
            words = checked_words(result.claim)
            lines.append(f"        {result.verdict.value:<{_VERDICT_WIDTH}}  {words}")
            if result.verdict is not Verdict.VERIFIED:
                # Only the failures: they are the point, and a passing check
                # under a failed claim is noise.
                lines.extend(f"{_DETAIL_INDENT}- {detail}" for detail in _failed(result, once))
            if details and result.claim.statement != words:
                lines.append(f"{_DETAIL_INDENT}{MODEL_WROTE}{result.claim.statement}")
    return lines


def tag(criterion: CriterionReport) -> str:
    """The one word a criterion gets, most specific fact first.

    A TODO line is a placeholder whatever else is true of it; a command
    criterion that could not run is not run; then the verdicts decide; and
    only when there is no verdict at all does coverage say why not.
    """
    if placeholder(criterion.text):
        return PLACEHOLDER_TAG
    if not criterion.verifiable:
        return NOT_RUN
    if guard(criterion.text):
        # The same two facts as met / not met, in a guard's own words; when
        # neither holds, coverage says why below, as for any line.
        if criterion.met:
            return GUARD_HOLDS
        if any(r.verdict is not Verdict.VERIFIED for r in criterion.results):
            return GUARD_BROKEN
    elif criterion.met:
        return MET
    elif any(r.verdict is not Verdict.VERIFIED for r in criterion.results):
        return NOT_MET
    if criterion.results:
        # Every claim passed, and the criterion is still not met: it names a
        # command result and no claim ran the command, or it quotes a symbol
        # and no claim checked it. The command first -- but only when it is
        # the command that is missing: a paired line whose command a claim
        # did run is waiting for its symbol, and saying "command not claimed"
        # above a VERIFIED claim for that very command is false.
        if command_shaped(criterion.text) and not any(_ran_a_command(r) for r in criterion.results):
            return COMMAND_NOT_CLAIMED
        return SYMBOL_NOT_CLAIMED
    if criterion.proposed:
        return DROPPED
    return NOT_PROPOSED


def criteria_counts(report: Report) -> tuple[int, int, int, int]:
    """The goal's criteria by tag: (met, not met, unexamined, total). Counts
    of the report's own words, like `guard_counts`: met is `[met]`, not met
    is `[NOT met]`, unexamined is every other tag -- not run, not proposed,
    dropped, a placeholder, a command or symbol nobody claimed. Three buckets
    and never two: folding "nobody looked" into either side would turn it
    into a number about the project (`views.Counts` counts the same way, and
    a test pins the two equal). A `guard:` line is in none of them: it is
    watched, not counted, and has its own line."""
    met = not_met = total = 0
    for phase in report.phases:
        for criterion in phase.criteria:
            if guard(criterion.text):
                continue
            total += 1
            word = tag(criterion)
            if word == MET:
                met += 1
            elif word == NOT_MET:
                not_met += 1
    return met, not_met, total - met - not_met, total


def criteria_line(report: Report) -> str:
    """`Criteria: 36 of 41 met   1 not met   4 unexamined`: where the goal
    stands, counted in criteria -- above the claim counts, because a model
    that sends more claims moves those and cannot move this. Found live on
    2026-10-05: one tree read Verified 61, 71 and 99 on three runs. Met is
    always said; a bucket with nothing in it is left out. Display only: no
    field on the report, no verdict, tag or exit code behind it."""
    met, not_met, unexamined, total = criteria_counts(report)
    line = f"Criteria: {met} of {total} met"
    if not_met:
        line += f"   {not_met} not met"
    if unexamined:
        line += f"   {unexamined} unexamined"
    return line


def summary_line(report: Report) -> str:
    """`The checks: 1 Done line contradicted (2.1), 1 of 3 criteria not met
    (2.1); phase 2 of 2`: the report in one line, for the result section of
    a screen (docs/boundaries/screens.md, rule 2). Every problem the report
    holds is named with its numbers, never only counted -- each Done line
    contradicted, each guard broken, the criteria not met, in that order
    (the condition on question 1, decided 2026-10-21) -- before where the
    goal stands; a report with none of them says the phase and how many
    criteria are met. Counts of the report's own words, like
    `criteria_line`: display only, nothing behind it."""
    contradicted = list(dict.fromkeys(f"{each.claim.phase}.{each.claim.criterion}" for each in report.contradictions))
    lines = len({each.contradicted_item for each in report.contradictions})
    broken: list[str] = []
    not_met: list[str] = []
    for phase in report.phases:
        for criterion in phase.criteria:
            word = tag(criterion)
            if word == GUARD_BROKEN:
                broken.append(f"{phase.number}.{criterion.number}")
            elif word == NOT_MET and not guard(criterion.text):
                not_met.append(f"{phase.number}.{criterion.number}")
    met, _, _, total = criteria_counts(report)
    where = "goal reached" if report.current_phase is None else f"phase {report.current_phase} of {len(report.phases)}"
    problems: list[str] = []
    if contradicted:
        problems.append(f"{lines} Done line{'s' if lines != 1 else ''} contradicted ({', '.join(contradicted)})")
    if broken:
        problems.append(f"{len(broken)} guard{'s' if len(broken) != 1 else ''} broken ({', '.join(broken)})")
    if not_met:
        problems.append(f"{len(not_met)} of {total} criteri{'a' if total != 1 else 'on'} not met ({', '.join(not_met)})")
    if problems:
        return f"The checks: {', '.join(problems)}; {where}"
    return f"The checks: {where}, {met} of {total} criteri{'a' if total != 1 else 'on'} met"


FOUND_SHOWN = 5
"""How many criteria `found_line` names before folding to a count."""


def found_line(report: Report) -> str | None:
    """`1.1, 2.1 met on files and symbols found; whether they work as the
    goal says is what `samt agents` reads`: the criteria tagged `[met]` whose
    every VERIFIED claim is existence or `contains` evidence -- no command
    ran for them, no sealed test -- named for the result section, or None
    when there is none. A met tag there promises a file and a symbol, never
    behaviour (decided 2026-10-25, docs/boundaries/grounding.md); the line
    says so and where behaviour is read. Display only, like `summary_line`."""
    names: list[str] = []
    for phase in report.phases:
        for criterion in phase.criteria:
            if tag(criterion) != MET:
                continue
            kinds = {
                each.type
                for result in criterion.results
                if result.verdict is Verdict.VERIFIED
                for each in result.claim.evidence
            }
            if kinds <= {"file_exists", "contains"}:
                names.append(f"{phase.number}.{criterion.number}")
    if not names:
        return None
    shown = ", ".join(names[:FOUND_SHOWN])
    if len(names) > FOUND_SHOWN:
        shown += f" and {len(names) - FOUND_SHOWN} more"
    subject = "it works" if len(names) == 1 else "they work"
    return f"{shown} met on files and symbols found; whether {subject} as the goal says is what `samt agents` reads"


def guard_counts(report: Report) -> tuple[int, int, int]:
    """The goal's guards by tag: (hold, BROKEN, unexamined). Counts of the
    report's own words, for the header and the distance view; zero everywhere
    when the goal has no `guard:` line."""
    hold = broken = unexamined = 0
    for phase in report.phases:
        for criterion in phase.criteria:
            if not guard(criterion.text):
                continue
            word = tag(criterion)
            if word == GUARD_HOLDS:
                hold += 1
            elif word == GUARD_BROKEN:
                broken += 1
            else:
                unexamined += 1
    return hold, broken, unexamined


# A title that starts with its own number — "Phase 2 — Report" — would print as
# "Phase 2 -- Phase 2 — Report". The prefix is dropped only when the number in
# it is the phase's actual number, so an unrelated "Phase" is left alone.
_PHASE_PREFIX = re.compile(r"^phase\s+(\d+)\s*[-:.–—]*\s*", re.IGNORECASE)


def phase_label(phase: PhaseReport, current: bool) -> str:
    """The one word after a phase's heading: `complete` from the report's own
    flag, `current` for the phase `Report.current_phase` names, `later` for
    the rest. Named so `samt watch`'s views print the word, not a copy of it."""
    return "complete" if phase.complete else "current" if current else "later"


def phase_title(phase: PhaseReport) -> str:
    return trim_title(phase.number, phase.title)


def trim_title(number: int, title: str) -> str:
    match = _PHASE_PREFIX.match(title)
    if match and int(match.group(1)) == number and match.end() < len(title):
        return title[match.end() :]
    return title


def goal_lines(phases: list[Phase]) -> list[str]:
    """The goal as written, before anyone has judged it: phases and criteria,
    numbered the way the report numbers them, with no tag and no label.

    For `samt watch` before its first run — the screen must show what will be
    checked without implying that anything was. The only vocabulary shared
    with `phase_lines` is the numbering, so a reader can match the two.
    """
    lines: list[str] = []
    for p, phase in enumerate(phases, start=1):
        if p > 1:
            lines.append("")
        lines.append(f"Phase {p} -- {trim_title(p, phase.title)}")
        lines.extend(f"  {p}.{c} {criterion_words(f'{p}.{c}', text)}" for c, text in enumerate(phase.criteria, start=1))
    return lines


def _first_line(text: str) -> str:
    """The first line of a possibly long section, marked when there is more."""
    lines = text.strip().splitlines()
    if not lines:
        return ""
    return lines[0] + (" ..." if len(lines) > 1 else "")


# --- json ---------------------------------------------------------------------


def render_json(report: Report) -> str:
    """The same report for scripts and hooks: `Report`, dumped as JSON.

    `model_dump(mode="json")` turns verdicts into their names and the
    `(phase, criterion)` tuple into a two-element list. `json.dumps` escapes
    anything non-ASCII, so the output survives any console.
    """
    return json.dumps(report.model_dump(mode="json"), indent=2) + "\n"
