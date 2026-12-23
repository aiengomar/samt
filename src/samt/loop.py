"""The closed loop's store and words: how many rounds the stop hook sent back in a task.

Item 4 of the plan, built 2026-11-17. In Automatic mode,
when a coding agent stops after a turn that changed files, the stop hook
runs the check and, within the daily budget, the agents, and hands back what
they found; this repeats until nothing is left or `LOOP_ROUNDS` rounds have
been sent back, then the agent may stop and the user's line says why.

This module keeps the count, per coding-agent session, in one sealed file
per (project, session) outside the repo, under `<config>/samt/loop/` -- the
seal is the baseline's (`baseline.seal_document`), so a file written by
anything but Samt reads as no count -- and a lock beside it, so the second
run of one stop (Copilot CLI reading Claude Code's file runs the hook twice)
waits, finds the round written, and says nothing. It also writes the words
the coding agent and the user read: the round's first paragraph, the
report's contradictions and broken guards (attributed to the report, every
piece through `findings.sanitized`), the line for the user beside a round
(L2) and after the last (L3).

`LOOP_ROUNDS` is per task; `findings.ROUNDS` is per finding (once). A test
pins both. Pure: no LLM, no process, no verifier; a model never reads this
store, and nothing here decides whether a round runs -- `cli.py` does, from
the trust file outside the repo.
"""

import hashlib
import os
import time
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from samt import baseline, findings, trust
from samt.models import Report
from samt.report import GUARD_BROKEN, tag

DIRECTORY = "loop"
SUFFIX = ".json"
SEAL_SUFFIX = ".seal"
LOCK_SUFFIX = ".lock"

LOOP_ROUNDS = 3
"""Rounds the stop hook may send back in one task (a coding-agent session's
run of stops, from a stop with `stop_hook_active` false). Not
`findings.ROUNDS`, which is how many times one finding is delivered."""

LOOP_TIMEOUT = 900
"""Seconds, written into each stop hook entry whose agent documents a
timeout key (Claude Code's `timeout`, Codex's `timeout`, Gemini CLI's
`timeout` in milliseconds, Copilot CLI's `timeoutSec`), read from each
tool's documentation on 2026-11-17: the defaults are 600 s, 600 s, 60 s and
the 30 s Samt wrote, and a round is a check and up to four model budgets."""

LOOP_DEADLINE = 840
"""The round's own deadline under `LOOP_TIMEOUT`, from the stop's start:
past it the agents are not started and the round answers with what it has."""

LOCK_WAIT = 870.0
"""How long a second run of one stop waits for the first to finish."""

STALE_LOCK = LOOP_TIMEOUT + 60
"""A lock older than this was left by a hook its agent killed; it is taken."""

CHARS = findings.LINE_CHARS
"""The cap on each piece of project text in the answer, the findings' own."""


class Count(BaseModel):
    """One session's rounds, as stored."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    project: str
    session: str
    rounds: int = Field(ge=0)
    stop: str = ""
    """The sha256 of the payload of the stop that last wrote this."""


def directory(root: Path) -> Path:
    return trust.config_dir() / DIRECTORY / baseline.slug(root)


def _name(session: str) -> str:
    return hashlib.sha256(session.encode("utf-8")).hexdigest()[:32] + SUFFIX


def read(root: Path, session: str) -> Count | None:
    """The session's count, or None: none written, unreadable, not sealed by
    Samt, or another project's. Raises nothing."""
    path = directory(root) / _name(session)
    try:
        payload = path.read_bytes()
    except OSError:
        return None
    project = trust.key(root)
    if not baseline.sealed(path.with_suffix(SEAL_SUFFIX), project, path.name, payload):
        return None
    try:
        count = Count.model_validate_json(payload)
    except ValidationError:
        return None
    if count.project != project or count.session != session:
        return None
    return count


def write(root: Path, session: str, rounds: int, *, stop: str) -> None:
    """Store the session's count, sealed. Raises `OSError` when it cannot:
    the caller then sends nothing back for the round, since a count it cannot
    keep would let the loop run past `LOOP_ROUNDS`."""
    where = directory(root)
    where.mkdir(parents=True, exist_ok=True)
    path = where / _name(session)
    count = Count(project=trust.key(root), session=session, rounds=rounds, stop=stop)
    payload = count.model_dump_json().encode("utf-8")
    baseline.write_bytes(path, payload)
    baseline.write_bytes(path.with_suffix(SEAL_SUFFIX), baseline.seal_document(trust.key(root), path.name, payload))


def stop_of(stdin_text: str) -> str:
    """What identifies one stop's payload: its digest."""
    return hashlib.sha256(stdin_text.encode("utf-8")).hexdigest()


def second_run(count: Count | None, stop: str, waited: bool) -> bool:
    """Is this the second run of a stop the first run already answered? It
    waited for the lock the first run held, and finds the count that run
    wrote for the same payload. A later stop starts after the one before it
    released the lock, so it never waits for it. No clock: two stamps of the
    wall clock, one per process, can be equal on a clock that steps in
    ticks (15.6 ms on Windows) and so took a later stop of the same payload
    for a second run, found 2026-11-21."""
    return waited and count is not None and count.stop == stop


@dataclass(frozen=True)
class Held:
    """What `locked` yields: whether the lock is held, and whether it had to
    be waited for (another run held it at the first try)."""

    held: bool
    waited: bool = False


@contextmanager
def locked(root: Path, session: str, *, wait: float | None = None, poll: float = 0.2) -> Iterator[Held]:
    """Hold the session's lock while a round runs; `held` is False when it
    could not be had within `wait` (the caller then says nothing). A lock
    older than `STALE_LOCK` is taken over. Raises nothing for the lock
    itself."""
    try:
        where = directory(root)
        where.mkdir(parents=True, exist_ok=True)
    except OSError:
        yield Held(False)
        return
    lock = where / (_name(session) + LOCK_SUFFIX)
    deadline = time.monotonic() + (LOCK_WAIT if wait is None else wait)
    held = False
    waited = False
    while True:
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.close(fd)
            held = True
            break
        except FileExistsError:
            waited = True
            try:
                if time.time() - lock.stat().st_mtime > STALE_LOCK:
                    lock.unlink()
                    continue
            except OSError:
                pass
        except OSError:
            break
        if time.monotonic() >= deadline:
            break
        time.sleep(poll)
    try:
        yield Held(held, waited)
    finally:
        if held:
            try:
                lock.unlink()
            except OSError:
                pass


# --- the words --------------------------------------------------------------------


def when(at: str) -> str:
    """UTC, as the findings' delivery says it: a model reads it."""
    return f"{at[:10]} {at[11:16]}Z"


def now_at() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


HEADER = "samt checked after your turn (round {round} of {rounds}; samt check, {when})."
"""The round's first paragraph: which round, and the check it is."""

CONTRADICTED = "The report has a Done line the disk disproves, {keys}:"
BROKEN = "The report has a guard that broke, {key}:"


def report_parts(report: Report | None) -> list[str]:
    """The report's contradictions, then its broken guards, in its order,
    each attributed to the report, the line behind a gutter, the verifier's
    detail beneath -- the fourth input of the stop hook (question 2 of the
    plan: nothing about criteria not met). Every piece through
    `findings.sanitized`. Read from the report's own words, never
    recomputed."""
    if report is None:
        return []
    parts: list[str] = []
    grouped: dict[str, tuple[list[str], list[str]]] = {}
    for result in report.contradictions:
        keys, details = grouped.setdefault(result.contradicted_item or "", ([], []))
        key = f"{result.claim.phase}.{result.claim.criterion}"
        if key not in keys:
            keys.append(key)
        for check in result.checks:
            if not check.ok and check.detail not in details:
                details.append(check.detail)
    for item, (keys, details) in grouped.items():
        lines = [CONTRADICTED.format(keys=", ".join(keys)), f"  | {findings.sanitized(item, CHARS)}"]
        lines += [f"  the disk: {findings.sanitized(detail, CHARS)}" for detail in details]
        parts.append("\n".join(lines))
    for phase in report.phases:
        for criterion in phase.criteria:
            if tag(criterion) != GUARD_BROKEN:
                continue
            details: list[str] = []
            for result in criterion.results:
                for check in result.checks:
                    if not check.ok and check.detail not in details:
                        details.append(check.detail)
            lines = [BROKEN.format(key=f"{phase.number}.{criterion.number}"), f"  | {findings.sanitized(criterion.text, CHARS)}"]
            lines += [f"  the disk: {findings.sanitized(detail, CHARS)}" for detail in details]
            parts.append("\n".join(lines))
    return parts


def still_open(report: Report | None) -> list[str]:
    """`2.1's Done line`, `1.2's guard`: what `after_line` names as still open."""
    if report is None:
        return []
    found: list[str] = []
    for result in report.contradictions:
        words = f"{result.claim.phase}.{result.claim.criterion}'s Done line"
        if words not in found:
            found.append(words)
    for phase in report.phases:
        for criterion in phase.criteria:
            if tag(criterion) == GUARD_BROKEN:
                found.append(f"{phase.number}.{criterion.number}'s guard")
    return found


@dataclass(frozen=True)
class Spend:
    """What a round spent and where today stands, for the user's line."""

    spent: float
    today: float
    limit: float | None

    def today_words(self) -> str:
        limit = f" of ${self.limit:.2f}" if self.limit is not None else ""
        return f"today ${self.today:.2f}{limit}"


AGENTS_RAN = "ran"
AGENTS_BUDGET = "budget"
AGENTS_TIME = "time"
AGENTS_SKIPPED = "skipped"
AGENTS_STOPPED = "stopped"
CHECK_BUDGET = "check-budget"
"""Why a round's agents did or did not run: they ran; the first call of
every role did not fit what is left of today's budget; the round's deadline
left no time; they were not run (a pair that did not clear, no key, nothing
they could deliver); they started and stopped at a call that did not fit
(the budget binds per call, `cli.loop_agents`); and, before them, the
check's own call did not fit."""


def _role(role: str) -> str:
    # `agents.JUDGE`; this module imports nothing that reaches a model.
    return "the judge" if role == "judge" else role


def stopped_words(cut: str | None, not_run: Sequence[str]) -> str:
    """What a run stopped at the budget skipped, for the user's line:
    `tests cut short; scope and the judge not run`."""
    parts: list[str] = []
    if cut is not None:
        parts.append(f"{_role(cut)} cut short")
    if not_run:
        names = [_role(each) for each in not_run]
        joined = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
        parts.append(f"{joined} not run")
    return "; ".join(parts)


def user_line(number: int, agents: str, spend: Spend, *, sent: bool, stopped: str = "") -> str:
    """The one line for the user beside a round: on Claude Code,
    Codex and Gemini CLI the answer's `systemMessage`; on Copilot, stderr.
    `stopped` is what a run stopped at the budget skipped (`stopped_words`),
    said whether or not anything is sent back."""
    if agents == CHECK_BUDGET:
        return f"samt: today's budget does not cover the check (${spend.today:.2f} of ${spend.limit or 0:.2f}); nothing run"
    if agents == AGENTS_BUDGET:
        return f"samt: today's budget does not cover the agents' first calls (${spend.today:.2f} of ${spend.limit or 0:.2f}); checked only"
    halted = f"the agents stopped at today's budget ({stopped})" if agents == AGENTS_STOPPED else ""
    if not sent:
        middle = f"; {halted}" if halted else ""
        return f"samt: checked after this turn{middle}; nothing to send back; {spend.today_words()}"
    did = "checked"
    if agents == AGENTS_RAN:
        did += ", the agents ran"
    elif agents == AGENTS_STOPPED:
        did += f", {halted}"
    elif agents == AGENTS_TIME:
        did += ", the agents not started: the hook's time ran short"
    return f"samt: round {number} of {LOOP_ROUNDS}: {did} (${spend.spent:.2f}); {spend.today_words()}"


def after_line(opened: Sequence[str], spend: Spend | None) -> str:
    """The user's line after the last round; with nothing left
    open, `user_line`'s second line instead."""
    if opened:
        return f"samt: {LOOP_ROUNDS} rounds sent back, so the agent may stop; still open: {', '.join(opened)}"
    today = f"; {spend.today_words()}" if spend is not None else ""
    return f"samt: checked after this turn; nothing to send back{today}"
