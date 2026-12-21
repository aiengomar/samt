"""The consent file: what the user allowed Samt to do in a project, kept outside it.

Every "may Samt spend money, run code or act on its own" answer used to be a
typed flag on one command. `samt setup` records the answers once per project
and every command reads them here. Three rules, in code rather than in a
prompt (docs/boundaries/consent.md):

**Outside the repo, keyed by the project's path.** The file lives in the
user's config directory — `%LOCALAPPDATA%\\samt\\trust.json` on Windows,
`~/Library/Application Support/samt/trust.json` on macOS,
`${XDG_CONFIG_HOME:-~/.config}/samt/trust.json` elsewhere — never in the
project. A cloned repository therefore cannot enable anything for itself, and a
folder Samt has not been told about (new, moved or renamed) is Manual: the safe
direction, and `samt setup` is one command. Local, not roaming, because the keys
are this machine's paths. No Samt variable moves the file; tests redirect
`config_dir` instead.

**Manual is the default and every answer can only add a yes.** `DEFAULT` is
Manual with nothing allowed; `load` returns it whenever there is no entry, no
file, or a file that cannot be read (with a note, so the user learns why
everything is Manual). A typed `--run-tests` still does what it always did.

**Automatic cannot exist without a spend limit, and pause always wins.**
`Consent` refuses to construct an Automatic entry with no limit — the shape is
the rule. `paused` on a project, or `paused_all` on the file, is folded into
what `load` returns, and it is read fresh before every automatic action, so
`samt pause` typed in another terminal lands on the next event.

**Where automatic work goes, and what it costs, live on the entry.** The
`Destination` -- one provider, one model, one endpoint -- is confirmed at a
terminal by `samt setup`, and a model call from a process with no terminal
goes only there: a `.env` or a shell naming any other is refused before the
call, both named. Beside it, the typed price, a limit's input: only
OpenRouter sends a price with its responses; on any other row the user may
type one at a terminal (`samt setup --price-in --price-out`, USD per million
tokens) for that destination, and the ledger then counts tokens times those
numbers toward the limit. `Price` is two numbers that are never below zero
and never changed in place. Both sit under the fingerprint with the mode and
the limit, so a destination or a price of 0 written into the file by hand
lifts nothing -- the entry reads as Manual, like any other edit.

**An entry counts only while it carries Samt's fingerprint.** The file is
plain JSON, and a process running as the user can edit it and hand itself
Automatic and a limit. So every write here also writes `trust.seal` beside it
-- one sha256 per project over its key and its entry (`fingerprint`), one
over the pause-everything flag -- and `load` returns an entry whose
fingerprint is missing or different as Manual, with a note that says why.
Setup's `save` seals what it writes; `pause` and `resume` re-seal an entry
only if it matched before, so they never bless an edit; a missing or damaged
seal file only lowers, and the next write replaces it. Not a secret and not a
signature: it catches the entry edited alone, never a process that rewrites
both files.

No LLM anywhere in this module, and nothing of Samt imported: it reads and
writes two small JSON files.
"""

import hashlib
import json
import os
import sys
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from samt import replace_file

APP = "samt"
FILE = "trust.json"
TRUST_VERSION = 1
SEAL = "trust.seal"
"""The fingerprints of what Samt itself wrote into `FILE`, beside it."""
SEAL_VERSION = 1

Mode = Literal["manual", "balanced", "automatic"]
MODES: tuple[Mode, ...] = ("manual", "balanced", "automatic")

NO_LIMIT = "Automatic mode needs a daily spend limit in USD; none was given"


LANE_LIMIT = 3
"""Files off a task's lane before the owner is alerted, where the project
set no limit of its own (decided 2026-12-21). Here, beside the answer that
can change it, so `samt setup` reads it without importing the lane."""

LANE_LIMIT_MIN = 1
LANE_LIMIT_MAX = 999


class TrustError(Exception):
    """The trust file cannot be written, or would clobber one that cannot be read."""


class Destination(BaseModel):
    """Where automatic work may send the project's text: one provider, one
    model, one endpoint, confirmed at a terminal by `samt setup` and sealed
    here. A model call from a process with no terminal goes only here; a
    `.env` or a shell naming any other is refused before the call, both
    named. A typed run keeps the price line as its protection and goes --
    asked `[y/N]` first when the project's `.env` names a provider, base URL,
    model or key this record does not hold (`cli.permit_call`).

    All three because each one moves the text. The row is the company; the
    endpoint is the server, which on the local row a project's `.env` may
    name (found 2026-10-08: a free price for the local row with no endpoint
    on it covered any host `SAMT_BASE_URL` pointed at, so an agent that
    writes that file could send automatic work -- outlines, quotes, the
    file text an investigation reads -- to a remote host with the limit
    counting nothing); and on OpenRouter the model id decides which vendor
    the request is forwarded to, so a `.env` naming another model moves the
    text as surely as another server would. Where project text goes without
    a typed command is decided like the price: at a terminal, sealed beside
    it, never by a file the agent can write."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    provider: str
    """The row of the providers table (`samt setup` records the one selected then)."""

    model: str
    base_url: str
    """The endpoint: the table's for a fixed row, the server `SAMT_BASE_URL`
    named for the local row."""

    def covers(self, provider: str, model: str, base_url: str | None) -> bool:
        """Is a call to `model` on `provider` at `base_url` this destination?
        All three must match: the row by name (case-folded, as
        `SAMT_PROVIDER` is), the model exactly, the endpoint exactly but for
        a trailing slash. A selection with no endpoint (`None`: the local
        row with `SAMT_BASE_URL` unset) is covered by nothing."""
        return (
            self.provider.lower() == provider.lower()
            and self.model == model
            and base_url is not None
            and self.base_url.rstrip("/") == base_url.rstrip("/")
        )

    @property
    def where(self) -> str:
        """`openai/gpt-4.1-mini on openrouter`, or `llama3 on local at
        http://localhost:11434/v1`: the endpoint is said where it was the
        user's to name."""
        if self.provider.lower() == "local":
            return f"{self.model} on {self.provider} at {self.base_url}"
        return f"{self.model} on {self.provider}"


class Price(BaseModel):
    """What the user said the destination's model costs: USD per million
    prompt tokens and per million completion tokens. Typed at a terminal and
    nowhere else, for the destination recorded beside it, on a row that sends
    no price itself; counted by `ledger.estimate` on a response the provider
    did not price. Frozen, nothing extra, never below zero."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    input_per_million: float = Field(ge=0)
    output_per_million: float = Field(ge=0)

    @property
    def free(self) -> bool:
        """Both numbers zero: the limit counts nothing on this pair. The local
        row's default; anywhere else, typed only with a confirmation."""
        return self.input_per_million == 0 and self.output_per_million == 0


class Consent(BaseModel):
    """One project's answers. Frozen: a change is a new `Consent` saved over the old."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    mode: Mode = "manual"
    run_tests: bool = False
    """A standing yes to `--run-tests`. Never a no: the typed flag still wins."""

    hooks: bool = False
    """Whether `samt setup` installed the two hooks (and keeps them installed)."""

    daily_limit_usd: float | None = Field(default=None, gt=0)
    """Required for Automatic; the ceiling on what automatic work may spend per local day."""

    paused: bool = False
    """`samt pause`: nothing automatic until `samt resume`."""

    destination: Destination | None = None
    """Where automatic work may go, confirmed at a terminal. None for an entry
    never set up at a terminal since the field existed: automatic work is
    refused before the call, with `samt setup` named (`ledger.allowed`)."""

    price: Price | None = None
    """The typed price for `destination`, if one was: what the limit is
    counted in on a provider that sends none. None is "unpriced" there, and
    automatic paid work is refused before the call (`ledger.allowed`)."""

    key_digest: str | None = None
    """The key automatic work may send with: a keyed digest of the key in
    use when `samt setup` recorded the destination at a terminal
    (`keystore.digest`), never the value. The destination names the row,
    the model and the endpoint, not the account -- a key an agent wrote into
    the project's `.env` would send the text through its account -- so a
    call off a terminal with another key is refused (`ledger.refusal`).
    None for an entry recorded before the field, or without a key: not
    checked, as before."""

    timeout: float | None = Field(default=None, ge=1)
    """Seconds each test command may take on this project, recorded by `samt
    setup` (2026-10-13, piece 7 of the plan); None is
    the default every door falls back to (`models.COMMAND_TIMEOUT`), and a
    typed `--timeout` wins for one run. Here, on the consent entry, because
    it bounds how long a repository's code runs unattended -- the pre-commit
    in Automatic mode, the window's re-check on save -- so a longer one off a
    terminal is refused like any raise (`setup.raises`), a shorter one is
    not, and a cloned repository cannot lengthen its own leash: the file is
    outside the repo. Left out of the fingerprint while None, like the
    price, so no entry written before the field reads as Manual on upgrade."""

    lanes: bool | None = None
    """Whether samt watches for drift on this project: a `samt next`
    instruction the user approves opens a lane (its goal line and files),
    and the files changed off it are counted (`lane.py`). None for an entry
    never asked, which is off; `samt setup` asks it, one key. Left out of
    the fingerprint while None, like the timeout."""

    lane_limit: int | None = Field(default=None, ge=LANE_LIMIT_MIN, le=LANE_LIMIT_MAX)
    """How many files off a lane before the owner is alerted; None is the
    default (`LANE_LIMIT`). Left out of the fingerprint while None."""

    set_at: str | None = None
    """UTC instant of the `samt setup` that wrote this; None for a folder never set up."""

    @model_validator(mode="after")
    def _automatic_needs_a_limit(self) -> "Consent":
        if self.mode == "automatic" and self.daily_limit_usd is None:
            raise ValueError(NO_LIMIT)
        return self

    @property
    def set_up(self) -> bool:
        return self.set_at is not None


class Trust(BaseModel):
    """The whole file."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    trust_version: int = TRUST_VERSION
    paused_all: bool = False
    projects: dict[str, Consent] = {}


DEFAULT = Consent()
"""A folder Samt has not been told about: Manual, nothing allowed."""


# --- where ----------------------------------------------------------------------


def config_dir() -> Path:
    """Samt's directory under the platform's user config location. The one seam
    tests redirect, so the suite never reads or writes the real file."""
    return platform_dir(sys.platform, os.environ, Path.home())


def platform_dir(platform: str, environ: Mapping[str, str], home: Path) -> Path:
    """The OS rule, pure: Windows `%LOCALAPPDATA%` (local, not roaming — the
    keys are this machine's paths), macOS Application Support, XDG elsewhere."""
    if platform == "win32":
        base = environ.get("LOCALAPPDATA") or str(home / "AppData" / "Local")
    elif platform == "darwin":
        base = str(home / "Library" / "Application Support")
    else:
        base = environ.get("XDG_CONFIG_HOME") or str(home / ".config")
    return Path(base) / APP


def path() -> Path:
    return config_dir() / FILE


def key(root: Path) -> str:
    """The entry's key: the project's real path, case-folded where the file
    system is. A moved or renamed folder has a new key and no entry."""
    return os.path.normcase(os.path.realpath(Path(root)))


# --- reading ----------------------------------------------------------------------


def read() -> tuple[Trust, str | None]:
    """The file, or an empty `Trust` — with a note when a file exists but cannot
    be read, because then every project is Manual and the user should know why.
    Never raises."""
    where = path()
    try:
        raw = where.read_bytes()
    except FileNotFoundError:
        return Trust(), None
    except OSError as exc:
        return Trust(), f"{where} could not be read ({exc}); every project is Manual until it is fixed"
    try:
        return Trust.model_validate_json(raw), None
    except ValidationError as exc:  # invalid JSON included: pydantic reports both this way
        first = exc.errors()[0]
        return Trust(), f"{where} is not a trust file ({first['msg']}); every project is Manual until it is fixed"


def load(root: Path = Path(".")) -> tuple[Consent, str | None]:
    """`root`'s consent as it stands, pause folded in, and a note if any.

    `DEFAULT` for a folder with no entry. `paused_all` makes every project's
    answer read as paused, so one flag stops everything.

    An entry that does not carry the fingerprint Samt wrote for it -- edited
    by hand, added by hand, or written before fingerprints -- is returned as
    Manual, and the note says why and what restores it. A mismatch only ever
    lowers: nothing here raises, and `samt setup` at a terminal writes a
    fresh entry and its fingerprint.
    """
    trust, note = read()
    seals = _seals()
    name = key(root)
    entry = trust.projects.get(name)
    if entry is None:
        consent = DEFAULT
    elif seals.entries.get(name) == fingerprint(name, entry):
        consent = entry
    else:
        consent = DEFAULT
        note = note or unconfirmed_note(name)
    paused, forced = _everything_paused(trust, seals)
    if forced:
        note = note or (
            f"the pause-everything flag in {path()} was changed outside samt; everything stays "
            "paused until you run samt resume --all at a terminal"
        )
    if paused and not consent.paused:
        consent = consent.model_copy(update={"paused": True})
    return consent, note


def paused_all() -> bool:
    return _everything_paused(read()[0], _seals())[0]


# --- the fingerprint ----------------------------------------------------------------

_UNCONFIRMED = " that samt cannot confirm it wrote "


def unconfirmed_note(project: str) -> str:
    """The note for an entry whose fingerprint is missing or different, in a
    new user's words: what was found, why it is not trusted, what happens to
    it, and what puts it right. "Older samt" is one of the two honest causes
    (a trial of 2026-10-08 met one on a folder seconds old: an entry left at
    the same path by an earlier run); the other is a hand, or an agent,
    editing the file."""
    return (
        f"{path()} holds earlier answers for {project}{_UNCONFIRMED}(an older samt wrote them, or the "
        f"file was edited by hand); they are ignored and this project is Manual until {UNTIL_FRESH}"
    )


UNTIL_FRESH = "samt setup at a terminal records fresh ones"
"""How `unconfirmed_note` ends: the window puts its own words in its place
(`cli.watch_command`, item 9 of the plan); this
module imports nothing of Samt's, `screen` included."""


def unconfirmed(note: str | None) -> bool:
    """Is this `load` note the one about an entry samt cannot confirm? `samt
    setup` and `samt init` replace such an entry when they write, so neither
    warns about it first: a warning about the thing being fixed reads as a
    fault on a folder seconds old. Every other note (a file that will not
    parse, a pause flag changed outside samt) is still said."""
    return note is not None and _UNCONFIRMED in note


def fingerprint(project: str, consent: Consent) -> str:
    """What Samt records beside an entry it wrote: a sha256 over the project's
    key and the entry's every field. Over the key too, so an entry copied to
    another project is not that project's.

    A field added after fingerprints existed (`price` and `destination`,
    2026-10-08; `key_digest`, 2026-10-11; `timeout`, 2026-10-13; `lanes` and
    `lane_limit`, 2026-12-21) is left out
    while it is None: otherwise every entry written before the field would
    stop matching on upgrade, and every project would read as Manual until
    its user ran `samt setup` again. One that is set is in, so a digest
    removed by hand -- or a timeout written in -- is a mismatch."""
    entry = consent.model_dump()
    for added in ("price", "destination", "key_digest", "timeout", "lanes", "lane_limit"):
        if entry.get(added) is None:
            entry.pop(added, None)
    payload = json.dumps({"project": project, "entry": entry}, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _flag(value: bool) -> str:
    return hashlib.sha256(f"paused_all:{value}".encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class _Seals:
    """The seal file: a fingerprint per project, and one for `paused_all`."""

    entries: dict[str, str] = field(default_factory=dict)
    paused_all: str | None = None


def _seals() -> _Seals:
    """The fingerprints on disk, or none at all when the file is missing,
    unreadable or not one Samt wrote -- which makes every entry a mismatch,
    the safe direction. Never raises."""
    try:
        document = json.loads((config_dir() / SEAL).read_bytes())
        entries = document["entries"]
        flag = document.get("paused_all")
        if not isinstance(entries, dict) or not all(isinstance(each, str) for each in entries.values()):
            return _Seals()
        return _Seals(entries=dict(entries), paused_all=flag if isinstance(flag, str) else None)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return _Seals()


def _everything_paused(trust: Trust, seals: _Seals) -> tuple[bool, bool]:
    """Whether the file-wide pause holds, and whether only because the flag
    no longer matches its fingerprint: a pause lifted by hand is still a
    pause. A flag never sealed (a fresh machine, an older Samt) is read as
    it stands."""
    forced = not trust.paused_all and seals.paused_all is not None and seals.paused_all != _flag(False)
    return trust.paused_all or forced, forced


# --- writing ----------------------------------------------------------------------


def save(root: Path, consent: Consent, *, now: datetime | None = None) -> Path:
    """Record `consent` for `root` and return the file's path.

    The file is rewritten whole, temp-then-`os.replace`, with every other
    project's entry kept. A file that exists but cannot be read is never
    overwritten: `TrustError` names it and the user fixes or deletes it.

    The entry written is sealed with its fingerprint; every other project's
    fingerprint is carried as it was, never recomputed -- saving one project
    must not bless another's edited entry. The caller is `samt setup`, whose
    answers were resolved from `load`'s view: off a terminal that is Manual
    at most for an entry that did not match.
    """
    trust, note = read()
    if note is not None:
        raise TrustError(note.split("; every project")[0] + "; fix or delete it before running samt setup")
    seals = _seals()
    stamp = (now or datetime.now(timezone.utc)).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    entry = consent.model_copy(update={"set_at": stamp})
    name = key(root)
    projects = {**trust.projects, name: entry}
    entries = {each: digest for each, digest in seals.entries.items() if each in projects}
    entries[name] = fingerprint(name, entry)
    _write(trust.model_copy(update={"projects": projects}), _Seals(entries, seals.paused_all))
    return path()


def pause(root: Path | None = None, *, everything: bool = False) -> None:
    """Stop everything automatic: for `root`, or for every project with
    `everything`. A folder with no entry gets a Manual one, paused, so the
    answer is the same wherever it is asked."""
    _set_paused(root, everything, True)


def resume(root: Path | None = None, *, everything: bool = False) -> None:
    """Undo `pause`. `everything` clears the file-wide flag and every project's."""
    _set_paused(root, everything, False)


def _set_paused(root: Path | None, everything: bool, value: bool) -> None:
    """Flip the flag, and never bless an edit while doing it: an entry is
    re-sealed only if it matched its fingerprint before this write. One that
    did not gets the flag and keeps its mismatch -- `samt pause` runs from
    anywhere, and must not be a way to launder a hand-raised entry."""
    trust, note = read()
    if note is not None:
        raise TrustError(note.split("; every project")[0] + "; fix or delete it before pausing or resuming")
    seals = _seals()
    if everything:
        touched = list(trust.projects)
    elif root is None:
        raise TrustError("pause and resume need a project, or --all")
    else:
        touched = [key(root)]
    projects = dict(trust.projects)
    entries = {each: digest for each, digest in seals.entries.items() if each in projects}
    for name in touched:
        before = trust.projects.get(name)
        after = (before or DEFAULT).model_copy(update={"paused": value})
        projects[name] = after
        if before is None or seals.entries.get(name) == fingerprint(name, before):
            entries[name] = fingerprint(name, after)
    flag = seals.paused_all
    update: dict[str, object] = {"projects": projects}
    if everything:
        update["paused_all"] = value
        flag = _flag(value)
    _write(trust.model_copy(update=update), _Seals(entries, flag))


def _write(trust: Trust, seals: _Seals) -> None:
    """The trust file, then its fingerprints: a write cut between the two
    leaves entries that do not match, which reads as Manual and is put right
    by the next `samt setup`."""
    where = path()
    payload = json.dumps(trust.model_dump(), indent=2, sort_keys=True).encode("utf-8") + b"\n"
    sealed = (
        json.dumps(
            {"seal_version": SEAL_VERSION, "entries": seals.entries, "paused_all": seals.paused_all},
            indent=2,
            sort_keys=True,
        ).encode("utf-8")
        + b"\n"
    )
    try:
        where.parent.mkdir(parents=True, exist_ok=True)
        for target, content in ((where, payload), (where.with_name(SEAL), sealed)):
            temp = target.with_name(f"{target.name}.{os.getpid()}.tmp")
            temp.write_bytes(content)
            replace_file(temp, target)
    except OSError as exc:
        raise TrustError(f"{where} could not be written: {exc}") from None
