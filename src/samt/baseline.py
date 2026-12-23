"""The baseline and the record of work: what `samt agents` measures change from.

Two things `samt agents` needs that no run of `samt .` keeps,
both kept by code, outside the repo,
sealed -- a baseline inside the project could be rewritten by the coding
agent to erase its own drift:

**The baseline** (`<config>/samt/baselines/<project>/`), taken once per
project, on the first `samt agents` run. It holds the instant, HEAD's commit
when there is one, and for every file the walk lists the sha256, the size
and, for a file `reads.py` would serve (`reads.served`), its bytes. So the
snapshot's caps bound what it holds, and a file the walk did not list is not
in it. A withheld name is never copied -- no secret leaves the project for
the config directory -- and a file `reads.py` refuses for its size or its
encoding is kept as a digest alone: its change is said, never diffed. The
texts are stored by their own sha256, so each one is checked against its
name when it is read back; `baseline.json` holds the rest and is sealed.

**The record of work** (`<config>/samt/record/<project>/`): at every full
run (`cli.record`'s moment, after the report is frozen) of a project that
has a baseline, one line -- the instant, the commit, and for each criterion
the *stamps* of the files attributed to it: the paths its own words name in
backticks (`models.named_paths`) and the paths of the evidence the run
checked for it (`attributed`), never the verdict. It answers one question
(`untouched`): which criteria had no attributed file change since the
baseline while other files changed. Those are the only criteria an
`untouched` finding may name. Not written while there is no baseline
(decided 2026-10-16): no run before one is ever read.

Both are sealed the way `trust.seal` seals an entry: a sha256 over the
project's key and the file's bytes, beside it. A file whose seal is missing
or different reads as none -- the safe direction: no baseline, no change to
show, no candidate -- and the next write replaces it. Not a secret and not a
signature: it catches a file edited alone, never a process that rewrites
both.

Display and diagnosis for the agents, never an input to a check: nothing in
the pipeline reads either, and neither holds a verdict. This module is pure
in the plan's sense -- it takes, diffs and says: no LLM, no process, no
history and no verifier imported; it reads the disk only through `reads.py`'s
vetting and writes only under Samt's config directory.
"""

import difflib
import hashlib
import json
import os
import shutil
from collections.abc import Callable, Collection, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from samt import reads, replace_file, screen, trust
from samt.models import (
    ContainsEvidence,
    CriterionReport,
    FileEntry,
    FileExistsEvidence,
    Phase,
    Report,
    SealedTestEvidence,
    Snapshot,
    TestPassesEvidence,
    argv_paths,
    guard,
    named_paths,
    placeholder,
)

BASELINES = "baselines"
RECORD = "record"
INDEX = "baseline.json"
TEXTS = "texts"
SEAL = "baseline.seal"
WORK = "record.jsonl"
WORK_SEAL = "record.seal"
BASELINE_VERSION = 1
RECORD_VERSION = 1
SEAL_VERSION = 1

KEEP = 500
"""Runs the record holds, the oldest dropped first: `history.KEEP`, the
window history keeps (a test pins the two equal)."""

ABSENT = "absent"
"""A path's stamp where nothing the walk listed is at it."""

UNKNOWN = "unknown"
"""A path's stamp where a file is listed and could not be read to a digest
(a link, unreadable). Never equal to anything: it cannot show a change, and
it cannot show there was none."""

CONTEXT = 3
"""Lines of context either side of a changed line in the diff."""

_AT = "%Y-%m-%dT%H:%M:%S.%fZ"
"""To the microsecond: the baseline and the run that follows it in the same
`samt agents` invocation fall in one second, and the run must sort after."""

_STRICT = ConfigDict(extra="forbid", frozen=True)


class BaselineError(Exception):
    """The baseline could not be written."""


# --- the files --------------------------------------------------------------------


class FileState(BaseModel):
    """One listed file as the baseline holds it."""

    model_config = _STRICT

    path: str = Field(min_length=1)
    sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    """None when the file could not be read to a digest: a link, unreadable."""

    size: int | None = Field(default=None, ge=0)
    text: bool = False
    """Its bytes are kept under `texts/`, named by their sha256."""

    why: str | None = None
    """Why no text was kept: `reads.py`'s fixed reason."""


class Baseline(BaseModel):
    """What the project looked like when `samt agents` first ran in it."""

    model_config = _STRICT

    baseline_version: int = BASELINE_VERSION
    project: str = Field(min_length=1)
    """`trust.key` of the root it was taken from."""

    at: str = Field(min_length=1)
    commit: str | None = None
    truncated: bool = False
    """The walk was cut short (`Snapshot.truncated`), so not every file is here."""

    notes: tuple[str, ...] = ()
    """The walk's own notes: what it left out, said again in the unread block."""

    files: tuple[FileState, ...] = ()


@dataclass(frozen=True)
class Taken:
    """A baseline just written, and how much space it took."""

    baseline: Baseline
    bytes: int
    where: Path


def slug(root: Path) -> str:
    """A project's directory name under the config directory: sixteen hex
    digits of its key, `vault.directory`'s rule."""
    return hashlib.sha256(trust.key(root).encode("utf-8")).hexdigest()[:16]


def directory(root: Path) -> Path:
    return trust.config_dir() / BASELINES / slug(root)


def record_directory(root: Path) -> Path:
    return trust.config_dir() / RECORD / slug(root)


def now_at(now: datetime | None = None) -> str:
    return (now or datetime.now(timezone.utc)).astimezone(timezone.utc).strftime(_AT)


def version(text: str) -> str:
    """A criterion's goal version: the sha256 of its text as the loader read
    it. The same words, the same version, whatever the line's number."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# --- taking -----------------------------------------------------------------------


def take(root: Path, snapshot: Snapshot, *, commit: str | None, now: datetime | None = None) -> Taken:
    """Take the baseline of `root` from the walk `snapshot` made, store it,
    and return it with the space it took. Replaces any baseline the project
    had. Raises `BaselineError` when it cannot be written.

    Each file is read once: its digest, and its bytes when `reads.py` would
    serve them (`reads.served`). The digest of a file it would not serve --
    a withheld name, too large, not text -- is streamed and never kept."""
    shelf = reads.shelf(root, snapshot)
    where = directory(root)
    texts = where / TEXTS
    states: list[FileState] = []
    written = 0
    try:
        if where.exists():
            shutil.rmtree(where)
        texts.mkdir(parents=True)
        for path in shelf.files:
            data, why = reads.served(shelf, path)
            if data is not None:
                sha = hashlib.sha256(data).hexdigest()
                target = texts / sha
                if not target.exists():
                    write_bytes(target, data)
                    written += len(data)
                states.append(FileState(path=path, sha256=sha, size=len(data), text=True))
                continue
            found = reads.digest(shelf, path)
            if found is None:
                states.append(FileState(path=path, why=why))
            else:
                states.append(FileState(path=path, sha256=found[0], size=found[1], why=why))
        baseline = Baseline(
            project=trust.key(root),
            at=now_at(now),
            commit=commit,
            truncated=snapshot.truncated,
            notes=tuple(snapshot.notes),
            files=tuple(states),
        )
        payload = baseline.model_dump_json().encode("utf-8")
        write_bytes(where / INDEX, payload)
        write_bytes(where / SEAL, seal_document(trust.key(root), INDEX, payload))
        written += len(payload)
    except OSError as exc:
        raise BaselineError(f"the baseline could not be written in {where}: {exc.strerror or exc}") from None
    return Taken(baseline=baseline, bytes=written, where=where)


# --- reading ----------------------------------------------------------------------


def read(root: Path) -> tuple[Baseline | None, str | None]:
    """The project's baseline, or None -- with a note when one is there and
    cannot be taken for Samt's own: unreadable, not one Samt wrote, its seal
    missing or different, or another project's. Never raises."""
    where = directory(root)
    try:
        payload = (where / INDEX).read_bytes()
    except FileNotFoundError:
        return None, None
    except OSError as exc:
        return None, f"the baseline in {where} could not be read ({exc.strerror or exc})"
    if not sealed(where / SEAL, trust.key(root), INDEX, payload):
        return None, f"the baseline in {where} is not one samt can confirm it wrote; it is not used"
    try:
        baseline = Baseline.model_validate_json(payload)
    except ValidationError:
        return None, f"the baseline in {where} is not one this samt reads; it is not used"
    if baseline.project != trust.key(root):
        return None, f"the baseline in {where} is another project's; it is not used"
    return baseline, None


def exists(root: Path) -> bool:
    """Does the project have a baseline Samt can confirm it wrote?"""
    return read(root)[0] is not None


def text_of(root: Path, state: FileState) -> bytes | None:
    """The bytes the baseline kept of one file, or None: none were kept, or
    what is under its name is not the bytes the name is the digest of."""
    if not state.text or state.sha256 is None:
        return None
    try:
        data = (directory(root) / TEXTS / state.sha256).read_bytes()
    except OSError:
        return None
    return data if hashlib.sha256(data).hexdigest() == state.sha256 else None


# --- the diff ---------------------------------------------------------------------


@dataclass(frozen=True)
class Change:
    """One file that differs between the baseline and the disk now.

    `lines` is the unified diff of a changed file -- the hunks, `CONTEXT`
    lines of context, no file headers -- and empty for an added or removed
    file and for one that could not be diffed; `why` says why not."""

    path: str
    kind: str
    """`added`, `removed` or `changed`."""

    lines: tuple[str, ...] = ()
    added: int = 0
    removed: int = 0
    why: str | None = None


@dataclass(frozen=True)
class Changes:
    """Everything that moved since the baseline, in the walk's order, the
    removed files last."""

    since: str
    commit: str | None
    files: tuple[Change, ...] = ()

    @property
    def paths(self) -> tuple[str, ...]:
        return tuple(change.path for change in self.files)

    @property
    def size(self) -> int:
        """Bytes of diff text, a newline after each line."""
        return sum(len(line.encode("utf-8")) + 1 for change in self.files for line in change.lines)


NO_TEXT_THEN = "the baseline kept no text of it"


def diff(root: Path, snapshot: Snapshot, baseline: Baseline) -> Changes:
    """The files that differ between `baseline` and the disk the walk
    `snapshot` just listed. Never raises.

    Compared by digest. A file listed now and not then was added; one listed
    then and neither listed nor on disk now was removed (one still on disk
    beyond a walk cut short is not compared). A changed file is diffed when
    the baseline kept its text and `reads.py` would serve it now; otherwise
    it is listed with why. A file whose digest is unknown on both sides is
    not compared."""
    shelf = reads.shelf(root, snapshot)
    then = {state.path: state for state in baseline.files}
    folded = {path.lower(): path for path in then} if shelf.casefold else {}
    seen: set[str] = set()
    changes: list[Change] = []
    for path in shelf.files:
        known = path if path in then else folded.get(path.lower())
        if known is not None:
            seen.add(known)
        found = reads.digest(shelf, path)
        now_sha = found[0] if found else None
        if known is None:
            data, why = reads.served(shelf, path)
            changes.append(Change(path=path, kind="added", added=_count_lines(data), why=why))
            continue
        old = then[known]
        if old.sha256 is None and now_sha is None:
            continue
        if old.sha256 == now_sha:
            continue
        changes.append(_changed(root, shelf, path, old))
    for state in baseline.files:
        if state.path in seen:
            continue
        try:
            there = os.path.lexists(Path(root) / state.path)
        except (OSError, ValueError):
            there = True
        if not there:
            changes.append(Change(path=state.path, kind="removed", removed=_count_lines(text_of(root, state))))
    return Changes(since=baseline.at, commit=baseline.commit, files=tuple(changes))


def _changed(root: Path, shelf: reads.Shelf, path: str, old: FileState) -> Change:
    before = text_of(root, old)
    if before is None:
        return Change(path=path, kind="changed", why=old.why or NO_TEXT_THEN)
    after, why = reads.served(shelf, path)
    if after is None:
        return Change(path=path, kind="changed", why=why)
    lines = list(
        difflib.unified_diff(
            before.decode("utf-8-sig").splitlines(),
            after.decode("utf-8-sig").splitlines(),
            n=CONTEXT,
            lineterm="",
        )
    )[2:]
    added = sum(1 for line in lines if line.startswith("+"))
    removed = sum(1 for line in lines if line.startswith("-"))
    return Change(path=path, kind="changed", lines=tuple(lines), added=added, removed=removed)


def _count_lines(data: bytes | None) -> int:
    return 0 if data is None else len(data.decode("utf-8-sig").splitlines())


# --- the record of work -----------------------------------------------------------


class Stamped(BaseModel):
    """One criterion at one run: the files attributed to it, each stamped."""

    model_config = _STRICT

    phase: int = Field(ge=1)
    criterion: int = Field(ge=1)
    version: str = Field(pattern=r"^[0-9a-f]{64}$")
    """`version` of the criterion's text: the record follows the words."""

    stamps: dict[str, str] = {}
    """Path -> a sha256, `ABSENT` or `UNKNOWN` (`stamp_of`)."""


class Work(BaseModel):
    """One full run, as the record holds it. Never a verdict."""

    model_config = _STRICT

    record_version: int = RECORD_VERSION
    at: str = Field(min_length=1)
    commit: str | None = None
    criteria: tuple[Stamped, ...] = ()


def attributed(item: CriterionReport) -> list[str]:
    """The paths a criterion's work is attributed to: those its own words
    name in backticks, then those of the evidence the run checked for it --
    every claim's, whatever the verifier said of it. Never the verdict."""
    paths = list(named_paths(item.text))
    for result in item.results:
        for evidence in result.claim.evidence:
            if isinstance(evidence, (FileExistsEvidence, ContainsEvidence)):
                found = [evidence.path]
            elif isinstance(evidence, TestPassesEvidence):
                found = argv_paths(evidence.argv)
            elif isinstance(evidence, SealedTestEvidence):
                found = list(evidence.subjects)
            else:
                found = []
            for path in found:
                if path not in paths:
                    paths.append(path)
    return paths


def stamp_of(
    path: str,
    listing: Sequence[str],
    digest_of: Callable[[str], str | None],
    *,
    casefold: bool = False,
) -> str:
    """One path's stamp against a listing of files: a listed file's sha256
    (`UNKNOWN` when it has none); for a directory -- a path some listed file
    sits under -- one sha256 over its files' paths and digests in order;
    `ABSENT` when nothing listed is there. The same rule over the baseline's
    files and over a run's walk, so an untouched path stamps the same."""
    fold = str.lower if casefold else (lambda text: text)
    key = fold(path.replace("\\", "/").removeprefix("./").rstrip("/"))
    for listed in listing:
        if fold(listed) == key:
            return digest_of(listed) or UNKNOWN
    under = sorted((listed for listed in listing if fold(listed).startswith(key + "/")), key=fold)
    if not under:
        return ABSENT
    found = hashlib.sha256()
    for listed in under:
        found.update(f"{fold(listed)[len(key) + 1 :]}\0{digest_of(listed) or '-'}\n".encode("utf-8"))
    return found.hexdigest()


def work(
    root: Path, report: Report, walked: Sequence[str], *, commit: str | None, now: datetime | None = None
) -> Work:
    """The record's line for a run that just finished: every criterion of
    its frozen report with the stamps of the files attributed to it, read
    from the disk now through `reads.py`'s vetting, over the files the run's
    walk listed. A file is read once however many criteria name it."""
    shelf = reads.shelf(root, Snapshot(root=Path(root).name or "root", files=[FileEntry(path=path) for path in walked]))
    cache: dict[str, str | None] = {}

    def digest_of(path: str) -> str | None:
        if path not in cache:
            found = reads.digest(shelf, path)
            cache[path] = found[0] if found else None
        return cache[path]

    criteria = tuple(
        Stamped(
            phase=phase.number,
            criterion=item.number,
            version=version(item.text),
            stamps={
                path: stamp_of(path, shelf.files, digest_of, casefold=shelf.casefold) for path in attributed(item)
            },
        )
        for phase in report.phases
        for item in phase.criteria
    )
    return Work(at=now_at(now), commit=commit, criteria=criteria)


def record(root: Path) -> tuple[list[Work], str | None]:
    """The record's runs, oldest first, or none -- with a note when a record
    is there and cannot be taken for Samt's own. A line this samt cannot
    read is skipped. Never raises."""
    where = record_directory(root)
    try:
        payload = (where / WORK).read_bytes()
    except FileNotFoundError:
        return [], None
    except OSError as exc:
        return [], f"the record of work in {where} could not be read ({exc.strerror or exc})"
    if not sealed(where / WORK_SEAL, trust.key(root), WORK, payload):
        return [], f"the record of work in {where} is not one samt can confirm it wrote; it is not used"
    runs: list[Work] = []
    for line in payload.splitlines():
        try:
            runs.append(Work.model_validate_json(line))
        except ValidationError:
            continue
    return runs, None


def append(root: Path, run: Work, *, keep: int = KEEP) -> tuple[str, ...]:
    """Add one run to the record, the oldest dropped past `keep`, and reseal
    it. A record samt cannot confirm it wrote is never carried over -- that
    would seal the edit -- so it is started again, and the note says so.
    Raises `OSError` when it cannot be written; the caller says it."""
    earlier, note = record(root)
    lines = [each.model_dump_json() for each in [*earlier, run][-keep:]]
    payload = ("\n".join(lines) + "\n").encode("utf-8")
    where = record_directory(root)
    where.mkdir(parents=True, exist_ok=True)
    write_bytes(where / WORK, payload)
    write_bytes(where / WORK_SEAL, seal_document(trust.key(root), WORK, payload))
    return (f"{note}; started again",) if note else ()


# --- the untouched candidates -----------------------------------------------------


def untouched(
    baseline: Baseline,
    runs: Sequence[Work],
    phases: Sequence[Phase],
    changed: Collection[str],
    *,
    casefold: bool = False,
) -> list[tuple[int, int]]:
    """The criteria of the goal now that no work went to since the baseline
    while other files changed: the only ones an `untouched` finding may name.

    Read from the record's runs after the baseline whose line for the
    criterion carries its words now (`version`). A criterion is a candidate
    when every path attributed to it in those runs stamps in each of them as
    it stamps in the baseline, is not among the files `changed` now (nor
    under one), and at least one changed file is none of them. Paths that
    were never there at all are set aside, and a criterion left with no path
    is never a candidate: code cannot say no work went to it. An `UNKNOWN`
    stamp makes no candidate either. A TODO placeholder and a `guard:` line
    are never candidates: one is not written yet, the other is not work to
    move toward. None before the record holds a run after the baseline: no
    time has passed."""
    after = [run for run in runs if run.at > baseline.at]
    if not after or not changed:
        return []
    listing = [state.path for state in baseline.files]
    digests = {state.path: state.sha256 for state in baseline.files}
    fold = str.lower if casefold else (lambda text: text)
    moved = [fold(path) for path in changed]
    found: list[tuple[int, int]] = []
    for p, phase in enumerate(phases, start=1):
        for c, text in enumerate(phase.criteria, start=1):
            if placeholder(text) or guard(text):
                continue
            wanted = version(text)
            lines = [line for run in after for line in run.criteria if line.version == wanted]
            if not lines:
                continue
            paths = {path for line in lines for path in line.stamps}
            kept: list[str] = []
            touched = False
            for path in sorted(paths):
                then = stamp_of(path, listing, digests.get, casefold=casefold)
                seen = [line.stamps[path] for line in lines if path in line.stamps]
                if then == ABSENT and all(stamp == ABSENT for stamp in seen):
                    continue
                if then == UNKNOWN or UNKNOWN in seen or any(stamp != then for stamp in seen):
                    touched = True
                    break
                kept.append(fold(path.rstrip("/")))
            if touched or not kept:
                continue
            if any(_within(each, path) for each in moved for path in kept):
                continue
            if any(not any(_within(each, path) for path in kept) for each in moved):
                found.append((p, c))
    return found


def _within(changed: str, path: str) -> bool:
    return changed == path or changed.startswith(path + "/")


# --- what is said -----------------------------------------------------------------


def taken_line(taken: Taken) -> str:
    """`baseline taken for samt agents: 412 files, 3.1 MB, kept outside this
    project with samt's settings` (until 2026-10-26 `beside trust.json`, a
    file name the user never chose)."""
    count = len(taken.baseline.files)
    return (
        f"baseline taken for samt agents: {count} file{'s' if count != 1 else ''}, "
        f"{size_words(taken.bytes)}, kept outside this project with samt's settings"
    )


def changed_words(changes: Changes) -> str:
    """`18 files changed since the baseline of 2026-10-02 (340 lines added, 95
    removed; 22 kB of diff)`, the date in this machine's time. The size is
    said only when there is diff text: an added file is counted in lines and
    has none, which read as `+50 -0 lines, 0 bytes` (found 2026-10-26)."""
    added = sum(change.added for change in changes.files)
    removed = sum(change.removed for change in changes.files)
    count = len(changes.files)
    size = f"; {size_words(changes.size)} of diff" if changes.size else ""
    return (
        f"{count} file{'s' if count != 1 else ''} changed since the baseline of {screen.day(changes.since)} "
        f"({screen.plural(added, 'line')} added, {screen.count(removed)} removed{size})"
    )


def kept_line(root: Path) -> str | None:
    """Where `samt agents` keeps this project's baseline and record of work,
    for `samt history`; None when it keeps neither. History is not where
    they are, and they are not history: neither holds a verdict."""
    kept = [
        f"{what} in {where}"
        for what, where in (("its baseline", directory(root)), ("its record of work", record_directory(root)))
        if where.is_dir()
    ]
    if not kept:
        return None
    return f"samt agents keeps {' and '.join(kept)}, outside the project; samt history does not read them"


def size_words(size: int) -> str:
    if size < 1000:
        return f"{size} bytes"
    if size < 1_000_000:
        return f"{size / 1000:.0f} kB"
    return f"{size / 1_000_000:.1f} MB"


# --- sealing and writing ----------------------------------------------------------


def _fingerprint(project: str, name: str, payload: bytes) -> str:
    document = {"project": project, "file": name, "sha256": hashlib.sha256(payload).hexdigest()}
    return hashlib.sha256(json.dumps(document, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def seal_document(project: str, name: str, payload: bytes) -> bytes:
    document = {"seal_version": SEAL_VERSION, "fingerprint": _fingerprint(project, name, payload)}
    return (json.dumps(document, indent=2, sort_keys=True) + "\n").encode("utf-8")


def sealed(seal: Path, project: str, name: str, payload: bytes) -> bool:
    """Does the seal beside a file match its bytes now? False for a seal
    missing, unreadable or not one Samt wrote: a mismatch only lowers."""
    try:
        document = json.loads(seal.read_bytes())
        return document["fingerprint"] == _fingerprint(project, name, payload)
    except (OSError, ValueError, KeyError, TypeError):
        return False


def write_bytes(path: Path, payload: bytes) -> None:
    """Temp-then-`os.replace`, so a reader never sees half a file."""
    temp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    try:
        temp.write_bytes(payload)
        replace_file(temp, path)
    except OSError:
        try:
            temp.unlink()
        except OSError:
            pass
        raise
