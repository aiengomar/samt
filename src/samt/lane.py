"""The lane: one task's goal line and the files it may change, and the files
changed off it since it opened -- counted by code, said to the owner.

A lane opens on its own when the owner approves a `samt next` instruction on
a project that watches for drift (`trust.Consent.lanes`, one question in
`samt setup`), or when the owner sets one with `samt lane P.C`. From then on
every file the walk lists is compared with the stamp it had when the lane
opened, by digest, as `baseline.diff` compares (no Git, no process, no
model), and what moved off the lane is counted in three measures:

- **tests** -- an existing test file (one with a test function when the
  lane opened, `languages.count_tests`) gone or with fewer test functions,
  anywhere; or changed with its count unmoved, outside the lane. One that
  only grew is listed and never counted.
- **guards** -- a file a `guard:` line names in its own words, changed
  outside the lane. Touched, never broken: only the report says broken.
- **outside** -- any other file added, changed or removed outside the lane.

A lane licenses a change, never a loss. Each file counts once, in the first
of the three. PROJECT_STATE.md is never off a lane (the agent writes its
Done line there); FINAL_RESULT.md is, unless the lane names it.

**The angle is the number of files off the lane**: tests + guards +
outside. A count of the disk, never a verdict: it sits on no claim, changes
no verdict, tag, count or exit code, and carries no verdict word. The owner
is alerted when the angle reaches the project's limit (`DEFAULT_LIMIT`
unless set), and at once, whatever the limit, when an existing test is gone
or lost test functions. The alert is the owner's: nothing here is ever
sent to the coding agent. Sending it back is a `samt next` instruction of
kind `lane`, built from a template (`back`), shown whole and stored only
after the owner approves its exact text.

**A lane may move** to the criterion whose own words name every file off it
(`belongs`): offered by `samt lane` at a terminal, done only on the owner's
yes (`move`). The start stays where it was, so a test lost before the move
still counts after it. A Done line written since the lane opened may only
choose between criteria that already match; it is never why one is offered.

The store is code's, sealed, outside the repo (`<config>/samt/lanes/<project
key>/`), for the reason the findings and next stores are: a lane file inside
the project could be written by the agent -- a lane widened to everything,
an ignore it typed itself -- and a file Samt did not write reads as no lane.
The owner's widenings and ignores are kept with the lane and shown by `samt
history`; never in PROJECT_STATE.md.

Pure but for the store's reads and writes and the stat that spares an
unchanged file a second read: it imports nothing that reaches a provider,
spawns a process or judges -- not `proposer`, `agents`, `deep`, `verifier`
or `history` (pinned).
"""

from __future__ import annotations

import os
import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from samt import baseline, instructions, languages, reads, screen, trust
from samt.loader import FINAL_RESULT, PROJECT_STATE
from samt.models import (
    Inputs,
    LaneDecision,
    LaneView,
    OffLane,
    Snapshot,
    argv_paths,
    criterion_words,
    guard,
    named_paths,
    placeholder,
    quoted_commands,
)

DIRECTORY = "lanes"
SUFFIX = ".json"
SEAL_SUFFIX = ".seal"
LANE_VERSION = 2
"""2: `done`, the digests of the Done lines when the lane opened. A lane of
version 1 reads as before, with none known."""

KEEP = instructions.KEEP
"""Lanes kept per project, the oldest dropped first: `history.KEEP`, as the
next store keeps (pinned equal there)."""

DEFAULT_LIMIT = trust.LANE_LIMIT
"""Files off a lane before the owner is alerted, unless the project set one
(decided 2026-12-21)."""

MIN_LIMIT = trust.LANE_LIMIT_MIN
MAX_LIMIT = trust.LANE_LIMIT_MAX

NAMED = 6
"""File names the alert names before `and N more`; `samt lane` lists all."""

_AT = "%Y-%m-%dT%H:%M:%SZ"
_STAMP = "%Y%m%dT%H%M%SZ"
_MAX_SEQ = 1000
_STRICT = ConfigDict(extra="forbid", frozen=True)

Origin = Literal["next", "owner"]


class LaneError(Exception):
    """A lane that cannot be opened: no criterion, no file, a guard."""


# --- the lane as the store holds it -------------------------------------------------


class Lane(BaseModel):
    """One lane: the task's goal line and files, the stamp of every listed
    file when it opened, and what the owner chose since. Never a verdict."""

    model_config = _STRICT

    lane_version: int = LANE_VERSION
    project: str = Field(min_length=1)
    phase: int = Field(ge=1)
    criterion: int = Field(ge=1)
    goal_line: str = Field(min_length=1)
    goal_version: str = Field(pattern=r"^[0-9a-f]{64}$")
    files: tuple[str, ...] = Field(min_length=1)
    """The paths the task may change; a directory covers the files under it."""

    origin: Origin
    instruction: str | None = None
    """The `samt next` instruction that opened it, by id."""

    since: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
    start: dict[str, str] = {}
    """Every listed file when the lane opened -> its sha256, or `baseline.UNKNOWN`."""

    tests: dict[str, int] = {}
    """The files with at least one test function when the lane opened -> how many."""

    ignored: dict[str, str] = {}
    """Path -> its stamp when the owner ignored it: it counts again once it changes."""

    done: tuple[str, ...] | None = None
    """The digest of each Done line of PROJECT_STATE.md when the lane opened,
    never its text; None for a lane from before they were kept."""

    decisions: tuple[LaneDecision, ...] = ()
    closed_at: str | None = None
    closed_why: str | None = None

    @property
    def key(self) -> str:
        return f"{self.phase}.{self.criterion}"

    @property
    def open(self) -> bool:
        return self.closed_at is None


def now_at(now: datetime | None = None) -> str:
    return (now or datetime.now(timezone.utc)).astimezone(timezone.utc).strftime(_AT)


def directory(root: Path) -> Path:
    return trust.config_dir() / DIRECTORY / baseline.slug(root)


def limit_of(consent: trust.Consent) -> int:
    """The project's limit: the one `samt setup` or `samt lane --limit`
    recorded, else `DEFAULT_LIMIT`."""
    return consent.lane_limit if consent.lane_limit is not None else DEFAULT_LIMIT


def _fold(casefold: bool) -> Callable[[str], str]:
    return str.lower if casefold else (lambda text: text)


def normalized(path: str) -> str:
    return instructions.normalized(path)


def _within(path: str, files: Iterable[str], fold: Callable[[str], str]) -> bool:
    key = fold(path)
    return any(baseline._within(key, fold(each)) for each in files)


def _never(path: str, fold: Callable[[str], str]) -> bool:
    """PROJECT_STATE.md is never off a lane: the note asks the agent to write
    its Done line there, and `samt sync` keeps its block."""
    return fold(path) == fold(PROJECT_STATE)


# --- opening a lane -----------------------------------------------------------------


def start_of(snapshot: Snapshot, digest_of: Callable[[str], str | None]) -> tuple[dict[str, str], dict[str, int]]:
    """Every listed file's stamp now, and the test functions of each file
    that has some (`languages.count_tests`, the rule `samt sync` and history
    count by). Digests and counts, never text."""
    start: dict[str, str] = {}
    tests: dict[str, int] = {}
    for entry in snapshot.files:
        start[entry.path] = digest_of(entry.path) or baseline.UNKNOWN
        if entry.note is None:
            count = languages.count_tests(entry.path, entry.symbols)
            if count:
                tests[entry.path] = count
    return start, tests


def criterion_text(inputs: Inputs, phase: int, criterion: int) -> str | None:
    """The criterion's words now, or None when the goal has no such line."""
    if phase < 1 or phase > len(inputs.phases):
        return None
    criteria = inputs.phases[phase - 1].criteria
    if criterion < 1 or criterion > len(criteria):
        return None
    return criteria[criterion - 1]


def files_of(text: str) -> tuple[str, ...]:
    """A lane's files when the owner names none: the paths the criterion's
    own words name (`models.named_paths`), and where its tests go when it
    quotes a test command naming no test file (`instructions.test_places`) --
    `instructions.bounds_of`'s rule without a run's evidence. Empty for a
    criterion that names no file."""
    paths = [normalized(path) for path in named_paths(text) if normalized(path)]
    paths = list(dict.fromkeys(paths))
    if paths:
        for argv in quoted_commands(text):
            if not argv_paths(argv):
                paths.extend(place for place in instructions.test_places(argv, paths) if place not in paths)
    return tuple(paths)


NO_CRITERION = "the goal has no criterion {key}"
NOT_WORK = "{key} is a {what}, not work to move toward: a lane is for a task"
NO_FILES = instructions.NO_BOUNDS


def build(
    root: Path,
    inputs: Inputs,
    snapshot: Snapshot,
    digest_of: Callable[[str], str | None],
    *,
    phase: int,
    criterion: int,
    files: Sequence[str],
    origin: Origin,
    instruction: str | None = None,
    at: str | None = None,
) -> Lane:
    """A lane on `phase.criterion` over `files`, its start stamped now.
    Raises `LaneError` for a criterion the goal does not have, a guard, a
    placeholder, or no files."""
    key = f"{phase}.{criterion}"
    text = criterion_text(inputs, phase, criterion)
    if text is None:
        raise LaneError(NO_CRITERION.format(key=key))
    if guard(text):
        raise LaneError(NOT_WORK.format(key=key, what="guard"))
    if placeholder(text):
        raise LaneError(NOT_WORK.format(key=key, what="TODO placeholder"))
    paths: list[str] = []
    for path in files:
        each = normalized(path)
        if each and each not in paths:
            paths.append(each)
    if not paths:
        raise LaneError(NO_FILES.format(key=key))
    start, tests = start_of(snapshot, digest_of)
    return Lane(
        project=trust.key(root),
        phase=phase,
        criterion=criterion,
        goal_line=text,
        goal_version=baseline.version(text),
        files=tuple(paths),
        origin=origin,
        instruction=instruction,
        since=at or now_at(),
        start=start,
        tests=tests,
        done=tuple(baseline.version(line) for line in inputs.state.done),
    )


# --- the store ------------------------------------------------------------------------


def _names(where: Path) -> list[str]:
    try:
        names = [name for name in os.listdir(where) if name.endswith(SUFFIX)]
    except OSError:
        return []

    def order(name: str) -> tuple[str, int]:
        stem = name[: -len(SUFFIX)]
        stamp, dash, seq = stem.partition("-")
        return stamp, int(seq) if dash and seq.isdigit() else 0

    return sorted(names, key=order)


def _free(where: Path, stamp: str) -> Path:
    candidate = where / f"{stamp}{SUFFIX}"
    for seq in range(1, _MAX_SEQ):
        if not candidate.exists():
            return candidate
        candidate = where / f"{stamp}-{seq:03d}{SUFFIX}"
    raise OSError(f"too many lanes stamped {stamp} in {where}")


def _seal(root: Path, path: Path, lane: Lane) -> None:
    payload = lane.model_dump_json().encode("utf-8")
    baseline.write_bytes(path, payload)
    baseline.write_bytes(path.with_suffix(SEAL_SUFFIX), baseline.seal_document(trust.key(root), path.name, payload))


def _prune(where: Path, keep: int) -> None:
    names = _names(where)
    for name in names[: max(0, len(names) - keep)]:
        for path in (where / name, (where / name).with_suffix(SEAL_SUFFIX)):
            try:
                os.unlink(path)
            except OSError:
                pass


def read(root: Path) -> tuple[list[tuple[Path, Lane]], list[str]]:
    """Every stored lane of `root` with its file, oldest first, and one note
    per file skipped: unreadable, not one Samt wrote (its seal missing or
    different), not one this Samt reads, another project's. Never raises."""
    where = directory(root)
    entries: list[tuple[Path, Lane]] = []
    notes: list[str] = []
    project = trust.key(root)
    for name in _names(where):
        path = where / name
        try:
            payload = path.read_bytes()
        except OSError as exc:
            notes.append(f"{path} could not be read ({exc.strerror or exc}); skipped")
            continue
        if not baseline.sealed(path.with_suffix(SEAL_SUFFIX), project, name, payload):
            notes.append(f"{path} is not a lane samt can confirm it wrote; skipped")
            continue
        try:
            lane = Lane.model_validate_json(payload)
        except ValidationError:
            notes.append(f"{path} is not a lane this samt reads; skipped")
            continue
        if lane.project != project:
            notes.append(f"{path} is another project's; skipped")
            continue
        entries.append((path, lane))
    return entries, notes


def current(root: Path) -> tuple[Path, Lane] | None:
    """The open lane, the newest if the store holds more than one."""
    entries, _ = read(root)
    for path, lane in reversed(entries):
        if lane.open:
            return path, lane
    return None


def rewrite(root: Path, path: Path, lane: Lane) -> Lane:
    """Write a lane back to its own file, sealed again. Raises `OSError`."""
    _seal(root, path, lane)
    return lane


def write(root: Path, lane: Lane, *, keep: int = KEEP) -> tuple[Path, Lane | None]:
    """Store a new lane, sealed, closing the one open before it (said by the
    caller: `CLOSED_BY`), and drop the oldest past `keep`. Returns the new
    lane's file and the lane it closed. Raises `OSError`."""
    before = current(root)
    closed = None
    if before is not None:
        closed = close(root, *before, why=f"the lane of {lane.key} opened", at=lane.since)
    where = directory(root)
    where.mkdir(parents=True, exist_ok=True)
    stamp = datetime.strptime(lane.since, _AT).strftime(_STAMP)
    target = _free(where, stamp)
    _seal(root, target, lane)
    _prune(where, keep)
    return target, closed


def close(root: Path, path: Path, lane: Lane, *, why: str, at: str | None = None) -> Lane:
    return rewrite(root, path, lane.model_copy(update={"closed_at": at or now_at(), "closed_why": why}))


def widen(root: Path, path: Path, lane: Lane, paths: Sequence[str], *, at: str | None = None) -> Lane:
    """The owner's choice: `paths` join the lane's files, recorded with the instant."""
    when = at or now_at()
    added = [normalized(each) for each in paths if normalized(each) and normalized(each) not in lane.files]
    decision = LaneDecision(choice="widen", at=when, paths=added)
    return rewrite(root, path, lane.model_copy(update={"files": (*lane.files, *added), "decisions": (*lane.decisions, decision)}))


def ignore(root: Path, path: Path, lane: Lane, stamps: dict[str, str], *, at: str | None = None) -> Lane:
    """The owner's choice: each path leaves the count at the stamp it has
    now (`stamps`, path -> digest or `baseline.ABSENT`), and counts again
    once that changes. Recorded with the instant."""
    when = at or now_at()
    ignored = {**lane.ignored, **stamps}
    decision = LaneDecision(choice="ignore", at=when, paths=list(stamps))
    return rewrite(root, path, lane.model_copy(update={"ignored": ignored, "decisions": (*lane.decisions, decision)}))


def backed(root: Path, path: Path, lane: Lane, instruction_id: str, paths: Sequence[str], *, at: str | None = None) -> Lane:
    """The owner approved an instruction sending the agent back: recorded
    with its id, the lane left open and counting."""
    decision = LaneDecision(choice="back", at=at or now_at(), paths=list(paths), instruction=instruction_id)
    return rewrite(root, path, lane.model_copy(update={"decisions": (*lane.decisions, decision)}))


def moved(lane: Lane, to: Move) -> Lane:
    """`lane` on the criterion of `to`: its goal line, version and files.
    The start, the test counts and the instant it opened stay, so the move
    forgives no lost test. Every file matched is under `files_of`, which is
    what the match was made with."""
    return lane.model_copy(
        update={
            "lane_version": LANE_VERSION,
            "phase": to.phase,
            "criterion": to.criterion,
            "goal_line": to.text,
            "goal_version": baseline.version(to.text),
            "files": files_of(to.text),
        }
    )


def move(root: Path, path: Path, lane: Lane, to: Move, stamps: Mapping[str, str], *, at: str | None = None) -> Lane:
    """The owner's yes: the lane moves to `to`, recorded with the instant and
    both criteria. `stamps` are the files already changed for the criterion
    moved from (`set_aside`): out of the count, as an ignore's, until they
    change again."""
    decision = LaneDecision(choice="move", at=at or now_at(), paths=list(to.paths), from_key=lane.key, to_key=to.key)
    update = {"ignored": {**lane.ignored, **stamps}, "decisions": (*lane.decisions, decision)}
    return rewrite(root, path, moved(lane, to).model_copy(update=update))


def kept_line(root: Path) -> str | None:
    """Where the lanes are kept, for `samt history`; None when none is."""
    where = directory(root)
    if not where.is_dir():
        return None
    return f"samt keeps this project's lanes in {where}, outside the project"


# --- the measures -----------------------------------------------------------------------


def digester(root: Path, snapshot: Snapshot, lane: Lane | None = None) -> Callable[[str], str | None]:
    """A digest per listed file, read once (`reads.digest`, the agents'
    rule). With `lane`, a file not written since it opened keeps its start
    stamp unread -- `cli.changed_since_stamps`' rule, so a recount on a big
    tree reads only what moved."""
    shelf = reads.shelf(root, snapshot)
    cache: dict[str, str | None] = {}
    since = None
    if lane is not None:
        since = datetime.strptime(lane.since, _AT).replace(tzinfo=timezone.utc).timestamp()

    def digest_of(path: str) -> str | None:
        if path in cache:
            return cache[path]
        if since is not None and lane is not None and path in lane.start and lane.start[path] != baseline.UNKNOWN:
            try:
                written = (Path(root) / path).stat().st_mtime
            except OSError:
                written = None
            if written is not None and written <= since:
                cache[path] = lane.start[path]
                return cache[path]
        found = reads.digest(shelf, path)
        cache[path] = found[0] if found else None
        return cache[path]

    return digest_of


def guard_files(inputs: Inputs) -> list[tuple[str, tuple[int, int]]]:
    """(path, guard) for every path a `guard:` line names in its own words
    (`models.named_paths`): the goal's words, so no run is needed."""
    found: list[tuple[str, tuple[int, int]]] = []
    for p, phase in enumerate(inputs.phases, start=1):
        for c, text in enumerate(phase.criteria, start=1):
            if guard(text):
                found.extend((normalized(path), (p, c)) for path in named_paths(text) if normalized(path))
    return found


def measure(
    root: Path,
    lane: Lane,
    snapshot: Snapshot,
    digest_of: Callable[[str], str | None],
    inputs: Inputs,
    *,
    limit: int = DEFAULT_LIMIT,
    casefold: bool = False,
) -> LaneView:
    """The files off `lane` now, in its three measures, and the angle. No
    model, no process, no Git: digests of the walk against the lane's start.
    A file the walk could not list because it was cut short is not called
    removed while it is on disk."""
    fold = _fold(casefold)
    entries = {entry.path: entry for entry in snapshot.files}
    start = {fold(path): path for path in lane.start}
    listed = {fold(path) for path in entries}
    guards = guard_files(inputs)

    moved: list[tuple[str, str, str]] = []  # (path, kind, stamp now)
    for path in entries:
        known = start.get(fold(path))
        now = digest_of(path) or baseline.UNKNOWN
        if known is None:
            moved.append((path, "added", now))
            continue
        then = lane.start[known]
        if then == now:
            continue
        if then == baseline.UNKNOWN and now == baseline.UNKNOWN:
            continue
        moved.append((path, "changed", now))
    for path in lane.start:
        if fold(path) in listed:
            continue
        if snapshot.truncated:
            try:
                there = os.path.lexists(Path(root) / path)
            except (OSError, ValueError):
                there = True
            if there:
                continue
        moved.append((path, "removed", baseline.ABSENT))

    ignored = {fold(path): stamp for path, stamp in lane.ignored.items()}
    tests_then = {fold(path): count for path, count in lane.tests.items()}
    tests: list[OffLane] = []
    guarded: list[OffLane] = []
    outside: list[OffLane] = []
    grew: list[str] = []
    for path, kind, stamp in moved:
        if _never(path, fold):
            continue
        if ignored.get(fold(path)) == stamp:
            continue
        inside = _within(path, lane.files, fold)
        then_tests = tests_then.get(fold(path))
        if then_tests:
            if kind == "removed":
                tests.append(OffLane(path=path, kind="gone", then_tests=then_tests))
                continue
            entry = entries.get(path)
            countable = entry is not None and entry.note is None
            now_tests = languages.count_tests(path, entry.symbols) if countable and entry is not None else None
            if now_tests is not None and now_tests < then_tests:
                tests.append(OffLane(path=path, kind="lost", then_tests=then_tests, now_tests=now_tests))
                continue
            if now_tests is not None and now_tests > then_tests:
                grew.append(path)
                continue
            if not inside:
                tests.append(OffLane(path=path, kind="changed", then_tests=then_tests, now_tests=now_tests))
            continue
        if inside:
            continue
        named = sorted({each for guarded_path, each in guards if baseline._within(fold(path), fold(guarded_path))})
        if named:
            guarded.append(OffLane(path=path, kind=kind, criteria=named))  # type: ignore[arg-type]
        else:
            outside.append(OffLane(path=path, kind=kind))  # type: ignore[arg-type]

    angle = len(tests) + len(guarded) + len(outside)
    alert: Literal["test", "limit"] | None = None
    if any(each.kind in ("gone", "lost") for each in tests):
        alert = "test"
    elif angle >= limit:
        alert = "limit"
    text = criterion_text(inputs, lane.phase, lane.criterion)
    return LaneView(
        criterion=(lane.phase, lane.criterion),
        goal_line=lane.goal_line,
        goal_version=lane.goal_version,
        reworded=text is None or baseline.version(text) != lane.goal_version,
        files=list(lane.files),
        origin=lane.origin,
        instruction=lane.instruction,
        since=lane.since,
        limit=limit,
        angle=angle,
        alert=alert,
        tests=tests,
        guards=guarded,
        outside=outside,
        grew=grew,
        decisions=list(lane.decisions),
    )


def off_paths(view: LaneView) -> list[str]:
    """Every file off the lane, in the order the alert names them: tests,
    guards, outside."""
    return [each.path for each in (*view.tests, *view.guards, *view.outside)]


# --- the criterion the files off the lane belong to -------------------------------------------


@dataclass(frozen=True)
class Move:
    """The one other criterion whose own words name every file changed off
    the lane: what `samt lane` may offer to move to. The goal's words beside
    paths; it says nothing of whether the work is done or right."""

    phase: int
    criterion: int
    text: str
    paths: tuple[str, ...]
    """The files off the lane its words name, as the walk lists them."""

    @property
    def key(self) -> str:
        return f"{self.phase}.{self.criterion}"


def matched_paths(view: LaneView) -> list[str]:
    """The files a match may rest on: every one off the lane but a test gone
    or with fewer test functions. A loss is never what a move rests on."""
    return [each.path for each in (*view.tests, *view.guards, *view.outside) if each.kind not in ("gone", "lost")]


def named_by(view: LaneView, inputs: Inputs, *, casefold: bool = False) -> dict[str, tuple[tuple[int, int], ...]]:
    """For each file of `matched_paths`, the other criteria whose own words
    name it (`files_of`), in the goal's order; empty where none does. Guards
    and placeholders are left out: neither is a task. The lane's own
    criterion is known by its number and by its words, which keep their
    version when a line added above gives them another number."""
    fold = _fold(casefold)
    files = {
        (p, c): files_of(text)
        for p, phase in enumerate(inputs.phases, start=1)
        for c, text in enumerate(phase.criteria, start=1)
        if (p, c) != view.criterion and baseline.version(text) != view.goal_version and not guard(text) and not placeholder(text)
    }
    return {path: tuple(key for key, named in files.items() if _within(path, named, fold)) for path in matched_paths(view)}


def _names_key(line: str, key: str) -> bool:
    """Whether a Done line names criterion `key`: `4.2`, never the `4.2` in
    `14.2`, `4.21` or `4.2.1`."""
    return re.search(rf"(?<![\w.]){re.escape(key)}(?!\w|\.\d)", line) is not None


def belongs(view: LaneView, lane: Lane, inputs: Inputs, *, casefold: bool = False) -> Move | None:
    """The criterion the lane could move to, or None: the one other criterion
    whose words name every file of `matched_paths`. Where several do, the one
    the Done lines written since the lane opened name, if they name exactly
    one; code does not guess. A Done line is the agent's testimony, so it
    only chooses among criteria that match and never makes one match."""
    found = named_by(view, inputs, casefold=casefold)
    if not found or not lane.open:
        return None
    keys = set.intersection(*(set(each) for each in found.values()))
    if len(keys) > 1:
        if lane.done is None:
            return None
        new = [line for line in inputs.state.done if baseline.version(line) not in lane.done]
        keys = {(p, c) for p, c in keys if any(_names_key(line, f"{p}.{c}") for line in new)}
    if len(keys) != 1:
        return None
    phase, criterion = keys.pop()
    return Move(phase=phase, criterion=criterion, text=inputs.phases[phase - 1].criteria[criterion - 1], paths=tuple(found))


def set_aside(view: LaneView, after: LaneView) -> LaneView:
    """`after` (the lane measured as moved) with only the files the move
    itself would put off the lane: those changed for the criterion moved
    from. Never a test gone or with fewer test functions, which counts
    wherever the lane is, nor a test file whose functions cannot be counted
    now: it may have lost some."""
    before = set(off_paths(view))

    def kept(found: Sequence[OffLane]) -> list[OffLane]:
        return [
            each
            for each in found
            if each.path not in before and each.kind not in ("gone", "lost") and not (each.then_tests and each.now_tests is None)
        ]

    return after.model_copy(update={"tests": kept(after.tests), "guards": kept(after.guards), "outside": kept(after.outside)})


# --- the words ----------------------------------------------------------------------------


def key_of(view: LaneView) -> str:
    return f"{view.criterion[0]}.{view.criterion[1]}"


def file_words(each: OffLane) -> str:
    """One file off the lane in a line: `tests/x.py is GONE`, `tests/x.py
    LOST 2 of 5 test functions` (history's words), `src/s.py, which guard
    1.3 names`, `config.yml (removed)`."""
    if each.kind == "gone":
        return f"{each.path} is GONE"
    if each.kind == "lost":
        return f"{each.path} LOST {(each.then_tests or 0) - (each.now_tests or 0)} of {each.then_tests} test functions"
    if each.criteria:
        keys = " and ".join(f"{p}.{c}" for p, c in each.criteria)
        return f"{each.path}, which guard {keys} names" + ("" if each.kind == "changed" else f" ({each.kind})")
    if each.then_tests:
        return f"{each.path}, an existing test file, changed"
    return each.path if each.kind == "changed" else f"{each.path} ({each.kind})"


def lost_count(view: LaneView) -> int:
    """How many of the files counted are tests gone or with fewer test
    functions: counted anywhere, in the lane too (a lane licenses a change,
    never a loss), so never called files changed *off* the lane."""
    return sum(1 for each in view.tests if each.kind in ("gone", "lost"))


def counted_words(view: LaneView) -> str:
    """`4 files changed off the lane`, `1 test file lost tests`, or `1 test
    file lost tests, 2 other files changed off the lane`: the angle in
    words, the test losses apart. Found 2026-12-22: after `w` widened the
    lane to a file that lost tests, `samt lane` said `1 file changed off the
    lane` of a file inside it."""
    lost = lost_count(view)
    rest = view.angle - lost
    if not lost:
        return f"{screen.plural(view.angle, 'file')} changed off the lane"
    words = f"{screen.plural(lost, 'test file')} lost tests"
    if rest:
        words += f", {screen.plural(rest, 'other file')} changed off the lane"
    return words


def count_line(view: LaneView) -> str:
    """`lane 2.1: 4 files changed off the lane since 2026-12-21 14:02 (the
    limit is 3)`: the angle with its unit, never a bare number, the tests
    that lost test functions said apart (`counted_words`)."""
    head = f"lane {key_of(view)}: {counted_words(view)} since {screen.moment(view.since)}"
    limit = f"the limit is {view.limit}"
    if view.alert == "test" and view.angle < view.limit:
        limit += "; a lost test alerts at once"
    return f"{head} ({limit})"


DECIDES = "samt lane decides: send the agent back, widen the lane, or ignore"
PENDING = "an instruction to return to the lane is pending: it reaches your coding agent at its next stop"
DELIVERED = "an instruction to return to the lane was handed to your coding agent at {at}"


def alert_lines(view: LaneView, *, back: str | None = None) -> list[str]:
    """The owner's alert, said where the owner looks (`samt check`'s stderr,
    `samt lane`) and never to the coding agent: the count, the files --
    tests first, then guards, then the rest, `NAMED` of them -- and the
    three choices, or what became of an instruction already sent back
    (`back`). Empty when there is nothing to alert on."""
    if view.alert is None:
        return []
    names = [file_words(each) for each in (*view.tests, *view.guards, *view.outside)]
    shown = "; ".join(names[:NAMED]) + (f"; and {len(names) - NAMED} more" if len(names) > NAMED else "")
    return [count_line(view), f"  {shown}", f"  {back or DECIDES}"]


NAMED_BY = "named by {keys}"
NAMED_BY_NONE = "named by no other criterion"
CAN_MOVE = "samt lane can move the lane to {key}"
MOVE_BELONGS = "these files belong to {key} in FINAL_RESULT.md: {files}"
MOVE_ASIDE = "already changed for {key}, left out of the count until changed again: {files}"
MOVE_QUESTION = "Move the lane to {key}? Enter leaves it [y/N]: "
MOVED = "the lane is now {key}: {files}"


def move_lines(view: LaneView, to: Move, aside: Sequence[str]) -> list[str]:
    """What the owner reads before the move is asked: the files, the goal's
    own line, and the files of the criterion moved from that leave the count."""
    lines = [
        MOVE_BELONGS.format(key=to.key, files=", ".join(to.paths)),
        f"  {to.key} {criterion_words(to.key, to.text)}",
    ]
    if aside:
        lines.append(f"  {MOVE_ASIDE.format(key=key_of(view), files=instructions.files_words(aside))}")
    return lines


def _off_lines(found: Sequence[OffLane], named: Mapping[str, tuple[tuple[int, int], ...]]) -> list[str]:
    """One line per file, and beside it the criteria whose words name it. A
    file only a guard names already says so, and a test lost has none."""
    words = [file_words(each) for each in found]
    width = max(len(each) for each in words)
    lines = []
    for each, said in zip(found, words, strict=True):
        keys = named.get(each.path)
        beside = ""
        if keys:
            beside = NAMED_BY.format(keys=" and ".join(f"{p}.{c}" for p, c in keys))
        elif keys is not None and not each.criteria:
            beside = NAMED_BY_NONE
        lines.append(f"    {said:<{width}}   {beside}".rstrip())
    return lines


def screen_lines(view: LaneView, named: Mapping[str, tuple[tuple[int, int], ...]] | None = None) -> list[str]:
    """`samt lane`'s whole picture: the goal line, the files, every file off
    the lane under its measure with the criteria that name it (`named_by`:
    information, it moves and counts nothing), what only grew, the owner's
    decisions."""
    lines = [
        count_line(view),
        f"  goal line: {key_of(view)} {criterion_words(key_of(view), view.goal_line)}",
        f"  lane: {instructions.files_words(view.files)}",
        f"  opened {screen.moment(view.since)}, " + ("when you approved a samt next instruction" if view.origin == "next" else "by samt lane"),
    ]
    if view.reworded:
        lines.append(f"  {key_of(view)} was reworded or dropped in FINAL_RESULT.md since the lane opened")
    for title, found in (("existing tests", view.tests), ("guards' files", view.guards), ("other files", view.outside)):
        if found:
            lines.append(f"  {title} ({len(found)}):")
            lines.extend(_off_lines(found, named or {}))
    if view.grew:
        lines.append(f"  not counted, tests only added: {instructions.files_words(view.grew)}")
    if not (view.tests or view.guards or view.outside):
        lines.append("  nothing changed off the lane")
    for decision in view.decisions:
        lines.append(f"  {decision_words(decision)}")
    return lines


def decision_words(decision: LaneDecision) -> str:
    at = screen.moment(decision.at)
    paths = instructions.files_words(decision.paths) or "nothing"
    if decision.choice == "widen":
        return f"widened {at}: {paths}"
    if decision.choice == "ignore":
        return f"ignored {at}: {paths}"
    if decision.choice == "move":
        return f"moved {at}: {decision.from_key} -> {decision.to_key} ({', '.join(decision.paths)})"
    return f"sent back {at}: {paths}"


def status_line(view: LaneView) -> str:
    """One short line for a status line: `lane 2.1: 1 file off; limit 3`,
    `lane 2.1: 1 test file lost tests; limit 3`."""
    lost = lost_count(view)
    if lost:
        rest = view.angle - lost
        more = f", {screen.plural(rest, 'other file')} off" if rest else ""
        return f"lane {key_of(view)}: {screen.plural(lost, 'test file')} lost tests{more}; limit {view.limit}"
    return f"lane {key_of(view)}: {screen.plural(view.angle, 'file')} off; limit {view.limit}"


# --- sending the agent back ------------------------------------------------------------------


def losses(view: LaneView, among: Sequence[str] | None = None) -> list[str]:
    """`tests/test_db.py has 2 fewer test functions than it had`, `tests/x.py
    is gone`: the tests the agent is asked to restore, in code's words; with
    `among`, only those of these paths."""
    lines: list[str] = []
    for each in view.tests:
        if among is not None and each.path not in among:
            continue
        if each.kind == "gone":
            lines.append(f"{each.path} is gone")
        elif each.kind == "lost":
            fewer = (each.then_tests or 0) - (each.now_tests or 0)
            lines.append(f"{each.path} has {fewer} fewer test function{'s' if fewer != 1 else ''} than it had")
    return lines


def back(view: LaneView, inputs: Inputs, *, at: str | None = None) -> tuple[instructions.Candidate, int]:
    """The `lane` instruction that sends the agent back: the template alone,
    no model (decided 2026-12-21). Its bounds are the lane's files and the
    files off it to put back; as many of those as fit the instruction's cap,
    tests first, and how many were left out (said on the screen; `samt
    lane` lists them all). Passes `instructions.check` by construction."""
    off = off_paths(view)
    key_phase, key_criterion = view.criterion
    version = baseline.version(criterion_text(inputs, key_phase, key_criterion) or view.goal_line)
    when = at or now_at()
    for keep in range(len(off), 0, -1):
        chosen = off[:keep]
        fact = instructions.Fact(
            kind="lane",
            at=when,
            phase=key_phase,
            criterion=key_criterion,
            text=view.goal_line,
            lane_files=tuple(view.files),
            lane_since=view.since,
            off=tuple(chosen),
            losses=tuple(losses(view, among=chosen)),
            angle=view.angle,
        )
        bounds = tuple(dict.fromkeys((*view.files, *chosen)))
        candidate = instructions.Candidate(fact=fact, bounds=bounds, version=version)
        if len(instructions.template(candidate)) <= instructions.INSTRUCTION_CHARS:
            return candidate, len(off) - keep
    raise LaneError("nothing is off the lane to send the agent back from")


# --- history ------------------------------------------------------------------------------------


def history_lines(lanes: Sequence[Lane]) -> list[str]:
    """`samt history`'s section: one line per lane, then one per decision.
    Display only; nothing in the pipeline reads the store."""
    if not lanes:
        return []
    lines = ["", "lanes"]
    for lane in lanes:
        state = "open" if lane.open else f"closed {screen.moment(lane.closed_at or '')}: {lane.closed_why}"
        lines.append(f"  {screen.moment(lane.since)}  {lane.key}  {instructions.files_words(lane.files)}  ({state})")
        lines.extend(f"    {decision_words(decision)}" for decision in lane.decisions)
    return lines


def history_json(lanes: Sequence[Lane]) -> list[dict[str, Any]]:
    """The same for `samt history --json`: no stamps, no digests."""
    return [
        {
            "criterion": [lane.phase, lane.criterion],
            "goal_line": lane.goal_line,
            "files": list(lane.files),
            "origin": lane.origin,
            "instruction": lane.instruction,
            "since": lane.since,
            "closed_at": lane.closed_at,
            "closed_why": lane.closed_why,
            "decisions": [decision.model_dump(mode="json") for decision in lane.decisions],
        }
        for lane in lanes
    ]


def stamps_now(view: LaneView, digest_of: Callable[[str], str | None]) -> dict[str, str]:
    """Each file off the lane's stamp now, for an ignore: a digest, or
    `baseline.ABSENT` for a file gone."""
    found: dict[str, str] = {}
    for each in (*view.tests, *view.guards, *view.outside):
        if each.kind in ("removed", "gone"):
            found[each.path] = baseline.ABSENT
        else:
            found[each.path] = digest_of(each.path) or baseline.UNKNOWN
    return found
