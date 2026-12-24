"""Schemas for the claim/evidence contract.

The LLM fills these in; it never fills in a `Verdict`. Only `verifier.py` decides
VERIFIED / UNVERIFIED / CONTRADICTED, by checking each `Evidence` against the disk.

These models are a gate, not documentation: a claim without machine-checkable
evidence cannot be constructed at all, so nothing downstream needs to defend
against one. The same schemas are handed to the model provider as the
function-calling schema for the proposer, which is what makes the constraint
binding on the model rather than a request inside a prompt.

`snapshot.py`'s output lives here too. `Snapshot` and friends are the input side
of the same pipeline — what the disk actually contains, as opposed to what the
model claims about it. Both sides sit in one file so there is one place to look
for a schema.
"""

import re
from enum import Enum
from pathlib import PurePosixPath
from typing import Annotated, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, PrivateAttr, field_validator, model_validator

# Reject unknown keys instead of dropping them silently, and refuse attribute
# reassignment so a proposed claim is not edited between proposal and verdict.
_STRICT = ConfigDict(extra="forbid", frozen=True)


class Verdict(str, Enum):
    """The three verdicts. Never two — CONTRADICTED is not a kind of UNVERIFIED."""

    VERIFIED = "VERIFIED"
    """Evidence exists on disk and matches."""

    UNVERIFIED = "UNVERIFIED"
    """Evidence is missing or does not match."""

    CONTRADICTED = "CONTRADICTED"
    """PROJECT_STATE.md says done, the verifier says otherwise."""


def evidence_path(path: str) -> str:
    """The one spelling of an evidence path: forward slashes, no leading `./`
    -- the shape the snapshot lists and every join compares by. Applied by
    the schema, so a path reaches the verifier, the tree, the history and
    the proposer's gate already in it, whoever built the claim (the
    proposer's parse, `check_claim`, the chat, a test). Found on 2026-10-11,
    on CI's first run off Windows: the verifier joined the path as written
    onto the root, and on POSIX `src\\app\\models.py` is one file name --
    "does not exist", CONTRADICTED, on a file that was there. Windows reads
    both slashes, which is why the earlier fix could not be made to fail
    here. A path that is nothing but `./` names no file and is refused."""
    path = path.replace("\\", "/")
    while path.startswith("./"):
        path = path[2:]
    if not path:
        raise ValueError("names no file")
    return path


class FileExistsEvidence(BaseModel):
    """Verifier checks: `path` exists on disk."""

    model_config = _STRICT

    type: Literal["file_exists"]
    path: str = Field(min_length=1)

    @field_validator("path")
    @classmethod
    def _spelled(cls, path: str) -> str:
        return evidence_path(path)


class ContainsEvidence(BaseModel):
    """Verifier checks: the file at `path` contains `text`."""

    model_config = _STRICT

    type: Literal["contains"]
    path: str = Field(min_length=1)
    text: str = Field(min_length=1)

    @field_validator("path")
    @classmethod
    def _spelled(cls, path: str) -> str:
        return evidence_path(path)


# --- test_passes: the only evidence that runs anything ------------------------
#
# The command reaches this module from a file, shaped by a model. Two of the
# five layers in docs/boundaries/commands.md are enforced right here, as
# validators, so an out-of-shape command is not discouraged — it cannot exist:
#
# - argv, never a shell: every token must match `ARGV_TOKEN`, an ASCII class with
#   no whitespace, quotes or shell metacharacters. `subprocess` on Windows hands
#   `.cmd` runners to cmd.exe; this class is what keeps that from being an
#   injection path. `re.ASCII` because `\w` is Unicode by default, and cmd.exe is
#   not.
# - a closed allowlist of runners (`RUNNERS`), optionally behind a literal
#   `uv run`. Test runners only: nothing that publishes, installs from a name, or
#   evaluates a string. Extended on purpose, never by pattern.
#
# Two confinement rules are also cheap enough to check without a root: no `..`
# path component, no absolute path in any token (also after `KEY=`). The
# verifier resolves relative tokens against the root before running.

COMMAND_TIMEOUT = 120.0
"""Seconds one command may take, where nothing else says. The typed
`--timeout` overrides it for one run; the answer `samt setup` recorded for the
project (`trust.Consent.timeout`) overrides it for every run there
(`setup.timeout_for`). Here, beside the command rules, so that the verifier,
the setup and the doctor read one number without the doctor importing the
verifier (2026-10-13, piece 7 of the plan)."""

TIMEOUT_HINT = "samt setup --timeout SECONDS remembers another for this project"
"""Said beside the default limit wherever it is shown -- the doctor, the
pre-commit -- so the person who meets the timed-out header on every run of a
slow suite learns where to say the limit once. `samt setup` asks the limit
itself, after a yes to the tests, and its summary says it on the `run tests`
row (2026-10-24)."""


def timeout_words(timeout: float | None) -> str:
    """`600s per test command, set at samt setup`, or the default, said so.
    `timeout` is the project's recorded answer (`trust.Consent.timeout`),
    None where none is."""
    if timeout is None:
        return f"{COMMAND_TIMEOUT:g}s per test command, the default"
    return f"{timeout:g}s per test command, set at samt setup"


ARGV_TOKEN = re.compile(r"[\w./\\\-=:@,+]+", re.ASCII)
"""One command-line token. No space, quote, `& | ; < > ^ % $ !`, backtick,
newline, or non-ASCII — the characters a shell, cmd.exe included, interprets.
Non-ASCII stays out when a goal is written in another script (2026-10-13,
piece 9 of the plan): seven characters Python's `\\w`
counts as letters (U+01C0 `ǀ`, U+01C3 `ǃ`, U+02B9, U+02BA, U+02BC, U+02C8,
U+02CB) become `|`, `!`, `'`, `"` or a backtick under Windows' best-fit
conversion to code page 1252, for any runner that reads its arguments as
ANSI. A quoted command this refuses is said beside its criterion
(`refused_commands`)."""

RUNNERS: tuple[tuple[str, ...], ...] = (
    ("pytest",),
    ("python", "-m", "pytest"),
    ("python", "-m", "unittest"),
    ("python3", "-m", "pytest"),
    ("python3", "-m", "unittest"),
    ("npm", "test"),
    ("pnpm", "test"),
    ("yarn", "test"),
    ("cargo", "test"),
    ("go", "test"),
    ("make", "test"),
    ("make", "check"),
    ("tox",),
    ("dotnet", "test"),
    ("mvn", "test"),
    ("gradle", "test"),
    # Added 2026-10-12 with the six languages (the plan).
    ("rake", "test"),
    ("bundle", "exec", "rake", "test"),
    ("rspec",),
    ("bundle", "exec", "rspec"),
    ("composer", "test"),
    ("phpunit",),
    ("swift", "test"),
    # Two path-shaped rows: a runner the ecosystem installs inside the
    # project, which is what a Gradle or a Composer user actually types. Each
    # is resolved under the project root by the verifier, never on PATH.
    ("./gradlew", "test"),
    ("vendor/bin/phpunit",),
)
"""What argv may start with, after `WRAPPER`. Absent on purpose: `npx` (installs
and runs a package by name), `npm run <x>`, `composer run <x>`, `cargo run`,
`python -c`, `python <file>`, `bundle exec <anything else>`, `gradlew.bat`,
and every `uv` subcommand but `run`."""

WRAPPER: tuple[str, ...] = ("uv", "run")
"""The one prefix stripped before the allowlist applies. Literal: the token after
`run` must itself start a runner, so `uv run --with x pytest` is rejected."""

_ABSOLUTE = re.compile(r"^(?:[/\\]|[A-Za-z]:)")


def token_problem(token: str) -> str | None:
    """Why `token` may not appear in a command, or None."""
    if not ARGV_TOKEN.fullmatch(token):
        return "contains a character no command token may carry"
    # `--cov-config=/etc/x`, `KEY=/bin/evil`: the part after `=` is a path too.
    for part in token.split("=", 1):
        if _ABSOLUTE.match(part):
            return "is an absolute path"
        if ".." in re.split(r"[/\\]", part):
            return "climbs out of the project (..)"
    return None


def runner_of(argv: tuple[str, ...]) -> tuple[str, ...] | None:
    """The `RUNNERS` entry `argv` starts with, after an optional `WRAPPER`."""
    inner = argv[len(WRAPPER) :] if argv[: len(WRAPPER)] == WRAPPER else argv
    for runner in RUNNERS:
        if inner[: len(runner)] == runner:
            return runner
    return None


class TestPassesEvidence(BaseModel):
    """Verifier checks: `argv` runs, inside the project root, to exit code 0.

    Only with a runner — which only `--run-tests` provides. `argv` is a tuple
    because `frozen=True` stops reassignment, not mutation of a list.
    """

    model_config = _STRICT
    __test__ = False  # the name starts with "Test"; pytest must not collect it

    type: Literal["test_passes"]
    argv: tuple[str, ...] = Field(min_length=1)

    @field_validator("argv")
    @classmethod
    def _shaped_and_allowed(cls, argv: tuple[str, ...]) -> tuple[str, ...]:
        for token in argv:
            problem = token_problem(token)
            if problem is not None:
                raise ValueError(f"token {token!r} {problem}")
        if runner_of(argv) is None:
            raise ValueError(
                f"{' '.join(argv)!r} does not start with an allowed test runner"
            )
        return argv


SEALED_ID = r"^[0-9a-f]{16}$"
"""A sealed test's id: sixteen hex digits of its criterion's digest
(`vault.sealed_id`). It says nothing about the test."""


class SealedTestEvidence(BaseModel):
    """Verifier checks: the sealed test the user approved for this criterion
    runs, on a copy of the project, to exit code 0.

    The one evidence type **built by code and never proposed by a model**.
    `cli.py` builds one from the vault for every sealed criterion; no schema
    handed to any model admits it (`Evidence` below is what a model may
    write), and it carries nothing of the test: an id, and the *subject
    paths* -- the files the criterion itself names, fixed when the test was
    sealed. The sealed file lives outside the repo, so those are the paths a
    failure stands on: the CONTRADICTED join accuses a Done line naming one of
    them and no other.
    """

    model_config = _STRICT

    type: Literal["sealed_test"]
    id: str = Field(pattern=SEALED_ID)
    subjects: tuple[str, ...] = ()


# Closed lists — one member per row of the evidence types table in CLAUDE.md.
# Discriminating on `type` means an unknown tag fails with one precise
# `union_tag_invalid` error rather than a pile of per-branch errors. Adding a
# type here without updating that table first is a bug.
#
# Two unions, on purpose. `Evidence` is what a model may write: it is the
# union every wire schema is built from (the proposer's, `check_claim`'s), so
# keeping the fourth type out of it is what keeps a sealed test off every
# model's wire. `AnyEvidence` is what a claim may carry once code has had its
# say: the three, and the sealed test code builds.
Evidence = Annotated[
    Union[FileExistsEvidence, ContainsEvidence, TestPassesEvidence],
    Field(discriminator="type"),
]

AnyEvidence = Annotated[
    Union[FileExistsEvidence, ContainsEvidence, TestPassesEvidence, SealedTestEvidence],
    Field(discriminator="type"),
]


class WireClaim(BaseModel):
    """A claim as a model may send it whole, numbers included: the schema of
    `check_claim`. `Claim`'s fields with `Evidence` -- the three types a model
    may write -- so a sealed test cannot be asked about, by id or at all. The
    title is `Claim`'s: to the model this *is* a claim."""

    model_config = ConfigDict(extra="forbid", frozen=True, title="Claim")

    statement: str = Field(min_length=1)
    evidence: list[Evidence] = Field(min_length=1)
    phase: int = Field(ge=1)
    criterion: int = Field(ge=1)


class Claim(BaseModel):
    """A statement the model proposes, plus the evidence the verifier will check.

    `evidence` has no default, so omitting it is a validation error, and
    `min_length=1` rejects an empty list. There is no way to make a claim that
    stands on its own word.

    `phase` and `criterion` say which acceptance criterion the claim is about,
    counted from 1 the way FINAL_RESULT.md numbers its phases. That they point
    inside the actual goal is checked by the proposer, which has the goal; a
    schema only knows they are positive.
    """

    model_config = _STRICT

    statement: str = Field(min_length=1)
    evidence: list[AnyEvidence] = Field(min_length=1)
    phase: int = Field(ge=1)
    criterion: int = Field(ge=1)


SEALED_STATEMENT = "the sealed test for {phase}.{criterion} passes on a copy of the project"
"""A sealed claim's sentence: code builds the claim, so code writes it."""


def checked_words(claim: Claim) -> str:
    """What the verifier checks for a claim, in code's words, one clause per
    piece of evidence: `src/auth.py exists`, `src/auth.py contains def
    login`, `pytest tests/ exits 0`, the sealed test's sentence. The verdict
    line of the report prints this and never the model's sentence (decided
    2026-10-25, docs/boundaries/grounding.md), because nothing else on that
    line was checked. Carries no verdict word: a property test pins it."""
    clauses = []
    for each in claim.evidence:
        if isinstance(each, ContainsEvidence):
            clauses.append(f"{each.path} contains {each.text}")
        elif isinstance(each, TestPassesEvidence):
            clauses.append(f"{' '.join(each.argv)} exits 0")
        elif isinstance(each, SealedTestEvidence):
            clauses.append(SEALED_STATEMENT.format(phase=claim.phase, criterion=claim.criterion))
        else:
            clauses.append(f"{each.path} exists")
    return "; ".join(clauses)


# --- the two input files, once parsed -----------------------------------------
#
# These are not proposed by the model; the loader builds them from disk. They are
# frozen for the same reason the claim models are: the goal must not drift between
# being read and being reported against.

PLACEHOLDER = "TODO"
"""The word that marks a criterion as not written yet: `samt init`'s scaffold
line, or a human's own note to self."""

_PLACEHOLDER = re.compile(rf"{PLACEHOLDER}\b")


def placeholder(criterion: str) -> bool:
    """True when the criterion is a line still to be written — it starts with
    `TODO`. A placeholder admits no claim (the proposer's gate rejects them) and
    is never met (the report ignores results on it): a criterion nobody has
    written cannot be satisfied by facts the model finds, however true they
    are. Without this rule the first run after `samt init` reads "goal
    reached" on a stub goal — the false success Samt exists to expose."""
    return _PLACEHOLDER.match(criterion.lstrip()) is not None


GUARD = "guard:"
"""The word that marks a criterion as a guard: it already held when the goal
was written (the goal assistant found the file or symbol on disk and kept the
line instead of dropping it), and Samt watches that it stays true."""

_GUARD = re.compile(re.escape(GUARD), re.IGNORECASE)


def guard(criterion: str) -> bool:
    """True when the criterion is a guard — it starts with `guard:`, the same
    mechanism as `placeholder`'s `TODO`, so the loader does not change. A guard
    is asked about and judged like any line (its `met` is the evidence's word),
    but it is never progress: the report leaves it out of `complete`, the
    current phase and the next step, and tags it `[guard holds]` or
    `[guard BROKEN]` instead of `[met]` / `[NOT met]`. Delete the word and the
    line is a criterion to reach; delete the line and the guard is gone."""
    return _GUARD.match(criterion.lstrip()) is not None


# A criterion that states a command result -- `pytest tests/` passes -- is met
# only by a command that ran, never by file evidence alone, and cannot be met
# at all while commands may not run. Detection is a closed list, like the
# evidence types table: extended on purpose when a real criterion escapes it,
# never a grammar. Multi-word phrases avoid English collisions — `go`, `make`,
# `run`, `python` alone would flag "make sure the README ..." and "go to
# settings"; the single words here are not English. The lookarounds keep
# `pytest-cov` (a package) and `tox.ini` (a file) out.

_COMMAND_PHRASES = (
    "pytest",
    "uv run",
    "npm test",
    "npm run",
    "npx",
    "pnpm test",
    "yarn test",
    "cargo test",
    "cargo run",
    "go test",
    "make test",
    "make check",
    "tox",
    "python -m",
    "python3 -m",
    "dotnet test",
    "mvn test",
    "gradle test",
    "gradlew",
    "rake test",
    "bundle exec",
    "rspec",
    "composer test",
    "phpunit",
    "swift test",
    "exit code",
    "exit status",
)
_COMMAND_SHAPED = re.compile(
    r"(?<![\w.\-])(?:" + "|".join(re.escape(p) for p in _COMMAND_PHRASES) + r")(?![\w.\-])",
    re.IGNORECASE,
)


def command_shaped(criterion: str) -> bool:
    """True when the criterion states a command result — met only by a
    command that ran, never by file evidence alone. Deliberately broader than
    the runner allowlist (`RUNNERS`): `npx jest` is command-shaped and may
    never run, which is the right way round."""
    return _COMMAND_SHAPED.search(criterion) is not None


# A path-shaped token: something with a directory separator, or a bare filename
# with an extension. Backticks, commas and trailing punctuation are stripped by
# the character class itself — only path characters are captured. This is the
# verifier's CONTRADICTED join rule (`verifier.path_tokens` is this function),
# stated here so that `samt doctor`, which may not import the verifier, and the
# goal assistant's gate can ask "does this line name a file?" by the one rule
# the verifier joins on. Two regexes would drift apart silently.
PATH_TOKEN = re.compile(r"[\w][\w.\-/\\]*")


def path_tokens(text: str) -> list[PurePosixPath]:
    """Pull the path-shaped tokens out of one line of prose."""
    tokens = []
    for match in PATH_TOKEN.findall(text):
        token = match.replace("\\", "/").rstrip("/.")
        if "/" not in token and "." not in token:
            continue  # a plain word like "tests" — too weak to join on
        tokens.append(PurePosixPath(token))
    return tokens


def same_tail(a: PurePosixPath, b: PurePosixPath, *, casefold: bool = False) -> bool:
    """True when one path's components are a trailing slice of the other's.

    Component-wise, so `models.py` matches `src/samt/models.py` but never
    `tests/test_models.py` — a suffix match on the raw string would. The
    verifier's CONTRADICTED join uses it (`verifier.same_tail` is this
    function); it lives here so the proposer's gate can ask "is this the file
    the criterion names?" by the join's own rule without importing the
    verifier.

    `casefold` is the disk's answer (`loader.casefolds`), never a caller's
    taste: where the file system folds case, `Shop/Models.py` and
    `shop/models.py` are one file and the join says so too, by `str.lower`,
    the rule `os.path.normcase` folds by on Windows. Where it does not, they
    are two names and the join keeps them apart, as the verifier's own
    `file_exists` does there.
    """
    short, long = sorted((a.parts, b.parts), key=len)
    if casefold:
        short = tuple(part.lower() for part in short)
        long = tuple(part.lower() for part in long)
    return bool(short) and long[-len(short) :] == short


def anchored(criterion: str) -> bool:
    """True when the criterion names something Samt can check: a command
    result (`command_shaped`) or a path-shaped token (`path_tokens`). A
    criterion that is neither — "the login works", "easy to set up" — can only
    be checked as something weaker than it says: `samt doctor` warns on it,
    and the goal assistant cannot produce one (its wire schema has no
    free-text criterion). Not a verdict: a property of the line's words."""
    return command_shaped(criterion) or bool(path_tokens(criterion))


# A symbol the criterion quotes: `src/auth.py` contains `def login`. The
# backticks are the goal file's own quoting -- the shape `samt init` documents
# and the goal assistant writes -- and, on a span that is a definition head,
# they are what makes the string an anchor: a `contains` for it is quoted from
# the goal, like a command from its criterion, and the criterion is met only
# once that string was checked. An unquoted symbol (contains def login) is
# prose, not an anchor: the outline is then the only source a `contains` may
# quote, and a deleted symbol and a guessed one look the same. `samt doctor`
# may one day say so; today docs/guide.md does.
#
# Backticks alone are not enough. People backtick everything -- a key (`r`), a
# flag (`--run`), a command (`samt watch`), a tag (`[unexamined]`), a bare word
# (`pipeline`) -- and until 2026-10-04 every such span was an anchor: this
# repo's own 8.1 and 10.1 could never be met, and their thirteen "symbols"
# filled the probe cap ahead of the one real pair. So an anchor has to *look*
# like what it claims to be: a head, as the outline writes one.

_PYTHON = frozenset({"def", "class"})
_JAVASCRIPT = frozenset({"function", "function*", "class", "const", "let", "var"})
_TYPESCRIPT = _JAVASCRIPT | {"interface", "type", "enum", "namespace", "module"}
_GO = frozenset({"func", "type"})
_RUST = frozenset({"fn", "struct", "enum", "trait", "impl", "mod", "type", "macro_rules!"})
# `void` is a keyword in Java and C#, a `void` method is the common test
# subject, and without it no method at all could be anchored there: a method
# with any other return type (`public Session login`) is still a head the
# outline shows and a claim grounds on, and `class Auth` is the anchor to
# write beside it.
_JAVA = frozenset({"class", "interface", "enum", "record", "@interface", "void"})
_CSHARP = frozenset({"class", "interface", "struct", "enum", "record", "delegate", "namespace", "void"})
_PHP = frozenset({"function", "class", "interface", "trait", "enum"})
_RUBY = frozenset({"def", "class", "module"})
_KOTLIN = frozenset({"fun", "class", "object", "interface", "typealias"})
_SWIFT = frozenset({"func", "class", "struct", "enum", "protocol", "extension", "actor", "typealias"})

HEAD_KEYWORDS: dict[str, frozenset[str]] = {
    ".py": _PYTHON,
    ".js": _JAVASCRIPT,
    ".mjs": _JAVASCRIPT,
    ".cjs": _JAVASCRIPT,
    ".jsx": _JAVASCRIPT,
    ".ts": _TYPESCRIPT,
    ".mts": _TYPESCRIPT,
    ".cts": _TYPESCRIPT,
    ".tsx": _TYPESCRIPT,
    ".go": _GO,
    ".rs": _RUST,
    ".java": _JAVA,
    ".cs": _CSHARP,
    ".php": _PHP,
    ".rb": _RUBY,
    ".kt": _KOTLIN,
    ".kts": _KOTLIN,
    ".swift": _SWIFT,
}
"""By file extension: the words that declare a name in that file's language,
for every language Samt outlines (`languages.py`). A closed table, like
`RUNNERS`: an extension and a keyword enter when a language does, never by
pattern. A test pins it against the outline's own heads and extensions."""

SOURCE_KINDS = frozenset(
    {
        ".scala",
        ".sc",
        ".dart",
        ".c",
        ".h",
        ".cpp",
        ".cc",
        ".cxx",
        ".hpp",
        ".hh",
        ".m",
        ".mm",
        ".lua",
        ".pl",
        ".pm",
        ".r",
        ".ex",
        ".exs",
        ".hs",
        ".clj",
        ".cljs",
        ".erl",
        ".zig",
        ".nim",
        ".jl",
        ".sh",
        ".ps1",
    }
)
"""Extensions of source languages Samt does not outline: a closed list, so
what is said about them is finite. The snapshot lists such a file with a
note under it and one per kind (`snapshot.NO_OUTLINE`), and the report's
header names the criteria that quote one (`report.not_outlined_line`),
because a goal can name a symbol in such a file and nothing can be checked
there but that the file exists and a quoted command -- the model reading
the listing must see "could not be read" where it would otherwise see
"declares nothing". Every other kind (`.md`, `.json`, `.yaml`, `.html`,
`.css`, `.sql`, a lock file) keeps its bare listing: it declares nothing an
outline would show."""

HEADING_EXTENSIONS = frozenset({".md", ".markdown"})
"""The files whose declaration is a heading: no outline covers them, so a
quoted heading is the only way to anchor a section."""

_HEADING = re.compile(r"#{1,6} \S")


def _names(word: str) -> bool:
    """True when `word` starts the way a name does, in any script: a
    character an identifier may start with (Unicode's XID_Start, which
    `str.isidentifier` reads, and `_`), or `$`. So `login`, `_load`,
    `حساب_المجموع` and `Корзина` do, and `42`, `٤٢` and `«login»` do not.
    Until 2026-10-13 only an ASCII letter did, and a name in Arabic was
    prose (piece 9 of the plan). Only the first
    character is asked: the head is the outline's slice of the file, and
    which characters follow is the language's business."""
    return word[:1] == "$" or word[:1].isidentifier()


def definition_head(text: str, path: PurePosixPath) -> bool:
    """True when `text` has the shape of a definition head *in the language
    of `path`*: a keyword that declares something there and, as its last
    word, a name in any script (`_names`) -- `def login` or `class Store` in
    a `.py`, `export function login` in a `.ts`, `func (s *Server) Start` in
    a `.go`, `pub fn new` in a `.rs`, `def حساب_المجموع` in a `.py` -- or a
    heading (`## Usage`) in a markdown file.

    The shapes `languages.py` produces, asked of a string: it reads no file
    and proves nothing is declared anywhere. It is what separates a symbol a
    criterion quotes from everything else people put in backticks.

    Scoped by the file because a head becomes a check code builds (see
    `symbol_anchors`'s readers), and a check that fails can accuse. A phrase
    that merely starts with some language's keyword -- `type checker`, `class
    action`, `let me` -- beside a `.py` is not a Python declaration, so it is
    prose there: nothing is built and nothing is accused. A file in a language
    Samt does not outline has no keyword at all, and every span beside it is
    prose.

    Two limits, both on the side of saying less. A JavaScript or TypeScript
    method has no keyword (`login`, `constructor(`, `static async load`), so
    it cannot be anchored by quoting; a claim can still ground on it from the
    outline. And a phrase that starts with a keyword of the file's *own*
    language and ends in a word (`class action` beside a `.py`) still reads
    as a head.
    """
    suffix = path.suffix.lower()
    if suffix in HEADING_EXTENSIONS:
        return _HEADING.match(text) is not None
    keywords = HEAD_KEYWORDS.get(suffix)
    if keywords is None:
        return False
    words = text.split()
    return (
        len(words) >= 2
        and any(word in keywords for word in words[:-1])
        and _names(words[-1])
    )


_FILE_SUFFIX = re.compile(r"\.[A-Za-z]\w*")


def file_shaped(path: PurePosixPath) -> bool:
    """True when a path token looks like a file the snapshot could list: its
    last component ends in an extension that starts with a letter.
    `report.py` and `docs/usage.md` do; `samt/history` (a directory) and
    `v0.5` do not. Only a file can hold a symbol, so only such a token is
    one a quoted symbol binds to. Narrower than `path_tokens` on purpose: the
    CONTRADICTED join keeps its own, wider rule."""
    return _FILE_SUFFIX.fullmatch(path.suffix) is not None


_SPAN_OR_PATH = re.compile(r"`([^`\n]+)`|" + PATH_TOKEN.pattern)

Anchor = tuple[PurePosixPath, str]
"""A quoted symbol and the file the criterion names for it."""


def symbol_anchors(criterion: str) -> list[Anchor]:
    """The symbols a criterion quotes, each bound to the file it is quoted for.

    Walks the line once, in order, over its backticked spans and its bare
    path tokens. A file-shaped path (`file_shaped`) — backticked or not,
    since `path_tokens` reads both — is the file every symbol after it
    belongs to; a backticked span binds to the nearest such path before it, or
    to the first one after it when none came before ("`def login` in
    `src/auth.py`"), and is a symbol when it is a definition head in that
    file's language (`definition_head`). Every other span is prose and is
    skipped: the criterion's own command (`pytest tests/`), a key, a flag, a
    tag, a bare word, a directory, a phrase that starts with another
    language's keyword. So "`a.py` contains `class A`, and `b.py` contains
    `def b`" is [(a.py, class A), (b.py, def b)] and never the cross pair:
    the proposer prunes a symbol claimed on the wrong file, and the report
    waits for the right one. A symbol with no file anywhere on its line is no
    anchor — a `contains` needs a file — and is left out. Whitespace inside a
    span is collapsed, so `def  login` and `def login` are the same anchor.
    Not a verdict: a property of the line's words, like `path_tokens`.

    Known limit: a dotted name (`Note.save`) is path-shaped and so reads as a
    file, never as a symbol.
    """
    items: list[tuple[str, str]] = []  # ("path", path) or ("span", text)
    for match in _SPAN_OR_PATH.finditer(criterion):
        span = match.group(1)
        if span is None:
            paths = path_tokens(match.group(0))
            if paths and file_shaped(paths[0]):
                items.append(("path", str(paths[0])))
            continue
        text = " ".join(span.split())
        if not text:
            continue
        paths = path_tokens(text)
        if len(paths) == 1 and str(paths[0]) == text.replace("\\", "/").rstrip("/."):
            if file_shaped(paths[0]):
                items.append(("path", str(paths[0])))
        elif runner_of(tuple(text.split())) is None:
            items.append(("span", text))
    anchors: list[Anchor] = []
    for position, (kind, text) in enumerate(items):
        if kind != "span":
            continue
        before = [t for k, t in items[:position] if k == "path"]
        after = [t for k, t in items[position + 1 :] if k == "path"]
        path = before[-1] if before else after[0] if after else None
        # The file decides what a declaration looks like: a span that is not
        # one in that file's language is prose, and binds nowhere else.
        if path is not None and definition_head(text, PurePosixPath(path)):
            anchors.append((PurePosixPath(path), text))
    return anchors


_SPAN = re.compile(r"`([^`\n]+)`")


def quoted_commands(criterion: str) -> list[tuple[str, ...]]:
    """The commands a criterion quotes in backticks, as argv: every span that
    starts with an allowed runner and holds only tokens a command may carry
    -- the spans `symbol_anchors` skips. Read from the goal's own words, with
    no model: `samt history` stamps the test files these name, whether or not
    any claim ran them. Not a verdict and not evidence: a property of the
    line's words, like `path_tokens`."""
    commands: list[tuple[str, ...]] = []
    for span in _SPAN.findall(criterion):
        argv = tuple(span.split())
        if runner_of(argv) is not None and all(token_problem(token) is None for token in argv):
            commands.append(argv)
    return commands


def argv_paths(argv: tuple[str, ...]) -> list[str]:
    """The arguments of one command that could be a file: every token after
    the runner (and a literal `uv run`) that is not an option, a pytest node
    id cut back to its file, a trailing slash dropped. Whether one *is* a
    file is the disk's to say; `pytest -k expr` offers `expr`, and nothing
    is there. Empty for a command with no allowed runner."""
    runner = runner_of(argv)
    if runner is None:
        return []
    start = (len(WRAPPER) if argv[: len(WRAPPER)] == WRAPPER else 0) + len(runner)
    paths: list[str] = []
    for token in argv[start:]:
        if token.startswith("-"):
            continue
        path = token.split("::", 1)[0].replace("\\", "/").removeprefix("./").rstrip("/")
        if path and path not in paths:
            paths.append(path)
    return paths


_EMPHASIS = re.compile(r"\*\*(?=\S)(.+?)(?<=\S)\*\*|(?<![\w*])\*(?=[^\s*])([^*]+?)(?<=\S)\*(?![\w*])")


def criterion_words(key: str, text: str) -> str:
    """A criterion's words as printed after its key: markdown's emphasis
    stars taken off outside backticks (`**4.1**` reads `4.1`), then a
    leading number that is the key itself dropped (`4.1 Wire the login`
    after `4.1` reads `Wire the login`). Found 2026-12-22: a goal that
    numbers its own criteria in bold printed `4.1 **4.1** Wire...`. For
    display only: the goal's text, its version digest and every anchor
    are left as written; backticks, where anchors live, are never touched."""
    pieces = text.split("`")
    for at in range(0, len(pieces), 2):
        pieces[at] = _EMPHASIS.sub(lambda match: match.group(1) or match.group(2), pieces[at])
    words = "`".join(pieces)
    own = re.match(rf"\s*{re.escape(key)}(?![\d.]\d)\.?\s*[:)\-\u2013\u2014]?\s+", words)
    if own and words[own.end() :].strip():
        return words[own.end() :]
    return words


def named_paths(criterion: str) -> list[str]:
    """The paths a criterion's own words name in backticks: the file
    arguments of the commands it quotes (`argv_paths`), and every
    path-shaped token (`path_tokens`) of its other spans. In the line's
    order, each once, forward slashes. Words, not files: `models.Claim`
    is offered too, and whether anything is there is the disk's to say.
    What the record of work attributes to a criterion beside the paths of
    its evidence (`baseline.attributed`)."""
    found: list[str] = []
    for span in _SPAN.findall(criterion):
        argv = tuple(span.split())
        if runner_of(argv) is not None and all(token_problem(token) is None for token in argv):
            paths = argv_paths(argv)
        elif len(argv) == 1 and argv[0].replace("\\", "/").endswith("/") and PATH_TOKEN.fullmatch(argv[0].rstrip("/\\")):
            # `tests/` alone in backticks: a directory, said as one --
            # `path_tokens` sets a bare word aside, a slash does not.
            paths = [argv[0].replace("\\", "/").rstrip("/")]
        else:
            paths = [token.as_posix() for token in path_tokens(span)]
        for path in paths:
            if path not in found:
                found.append(path)
    return found


def refused_commands(criterion: str) -> list[tuple[str, str]]:
    """The commands a criterion quotes that the token rules refuse, each with
    why: a backticked span that starts with an allowed runner, as
    `quoted_commands` reads one, and carries a token no command may
    (`token_problem`) -- the spans `quoted_commands` drops. Said beside the
    criterion (`cli._anchoring`) so that a dropped command is never silence.

    The case it was written for is a goal in another script (piece 9 of
    the plan): `pytest tests/اختبار.py`. A command
    token stays ASCII -- layer 2 of docs/boundaries/commands.md -- because
    Windows' best-fit conversion turns some Unicode letters into a `|` or a
    `"` for a runner that reads its arguments as ANSI; so the fix offered is
    the file's name, never the rule. Not a verdict: a property of the line's
    words, like `quoted_commands`."""
    refused: list[tuple[str, str]] = []
    for span in _SPAN.findall(criterion):
        argv = tuple(span.split())
        if runner_of(argv) is None:
            continue
        for token in argv:
            problem = token_problem(token)
            if problem is None:
                continue
            if not token.isascii():
                problem = "holds a character no command token may carry; rename the file or quote a command without it"
            refused.append((" ".join(argv), f"`{token}` {problem}"))
            break
    return refused


def quoted_files(criterion: str) -> list[PurePosixPath]:
    """The files a criterion quotes in backticks: every span that is one
    path-shaped token a snapshot could list (`file_shaped`) -- the
    `` `path` exists `` shape `samt init` documents. A file named outside
    backticks is prose, as an unquoted symbol is. Read by `cli._anchoring` to
    ask whether a line names a file no code-built check is about. Not a
    verdict and not evidence: a property of the line's words."""
    files: list[PurePosixPath] = []
    for span in _SPAN.findall(criterion):
        text = " ".join(span.split())
        paths = path_tokens(text)
        if len(paths) == 1 and str(paths[0]) == text.replace("\\", "/").rstrip("/.") and file_shaped(paths[0]):
            files.append(paths[0])
    return files


def bare_name(head: str) -> str:
    """The name at the end of a head: `def check` -> `check`, `pub fn new` ->
    `new`, `func (s *Server) Start` -> `Start`, `constructor(` -> `constructor`.
    The name is always the last word — every language puts its keywords first."""
    return head.rsplit(None, 1)[-1].rstrip("(")


def anchors_of(criterion: str, evidence: ContainsEvidence) -> list[Anchor]:
    """The anchors of `criterion` this `contains` evidence quotes: its text
    is the anchor's symbol — whole, or the bare name the outline rule also
    accepts — and its path is the anchor's file by the join's own
    trailing-slice rule (`same_tail`). Asked in two places of one pair: the
    proposer's gate asks it to ground the evidence (`quotes_symbol`), and the
    report asks it of a VERIFIED claim to decide whether a quoted symbol was
    checked. One function, so the two cannot drift."""
    text = " ".join(evidence.text.split())
    path = PurePosixPath(evidence.path.replace("\\", "/").removeprefix("./"))
    return [
        (anchor_path, symbol)
        for anchor_path, symbol in symbol_anchors(criterion)
        if same_tail(anchor_path, path) and text in (symbol, bare_name(symbol))
    ]


def quotes_symbol(criterion: str, evidence: ContainsEvidence) -> bool:
    """True when the criterion quotes this `contains` text for this file."""
    return bool(anchors_of(criterion, evidence))


class Phase(BaseModel):
    """One phase of FINAL_RESULT.md: a title plus its acceptance criteria.

    A phase with no criteria has nothing observable to check, so `min_length=1`
    treats that as a broken goal file rather than an empty phase. The phase
    number is its position in the list — there is nothing to parse.
    """

    model_config = _STRICT

    title: str = Field(min_length=1)
    criteria: list[str] = Field(min_length=1)


class ProjectState(BaseModel):
    """The five sections of PROJECT_STATE.md.

    `done` is a list rather than free text because CONTRADICTED attaches to a
    single item: "this line says done, the verifier disagrees."
    """

    model_config = _STRICT

    current_phase: str
    done: list[str]
    structure_notes: str
    next_step: str
    protected_rules: str


class Inputs(BaseModel):
    """Both input files, parsed — everything downstream reads from here."""

    model_config = _STRICT

    phases: list[Phase] = Field(min_length=1)
    state: ProjectState
    principles: list[str] = []
    """The `- ` bullets of FINAL_RESULT.md's preamble (`loader.parse_principles`):
    what the project must stay true to while the phases are reached. Never a
    criterion -- no anchor, no command, no claim, no verdict -- and read by
    `samt agents`' scope specialist and judge alone; the verifier, the
    proposer and the report never see one. Empty for every goal file written
    before 2026-10-17, whose preamble is its title."""


# --- what the verifier returns ------------------------------------------------
#
# The model proposes a `Claim`; only `verifier.py` builds a `ClaimResult`. Nothing
# in the proposer's schema can produce one, which is what keeps rule 1 mechanical
# rather than aspirational.


class EvidenceCheck(BaseModel):
    """One piece of evidence, checked against disk.

    `detail` is written for a human reading the report — "src/samt/verifier.py
    does not exist" — so a failure explains itself without re-running anything.

    `inconclusive` marks a check that could not be made at all: a command with
    no runner, a binary not on PATH, a timeout, an environment failure. It is
    always a failed check — the validator below refuses `ok=True` beside it —
    but the verifier never lets it contradict a Done line. Not knowing is not
    proof of a lie.
    """

    model_config = _STRICT

    evidence: AnyEvidence
    ok: bool
    detail: str = Field(min_length=1)
    inconclusive: bool = False

    @model_validator(mode="after")
    def _inconclusive_is_not_ok(self) -> "EvidenceCheck":
        if self.inconclusive and self.ok:
            raise ValueError("an inconclusive check cannot be ok")
        return self


class ClaimResult(BaseModel):
    """A claim, its evidence checks, and the verdict those checks produced.

    `contradicted_item` holds the PROJECT_STATE.md "Done" line the failure
    contradicts, verbatim. The validator below pins it to the verdict in both
    directions: a CONTRADICTED result must name the line it contradicts, and no
    other verdict may name one. CONTRADICTED is an accusation — it does not get
    to be vague about who it is accusing.
    """

    model_config = _STRICT

    claim: Claim
    verdict: Verdict
    checks: list[EvidenceCheck] = Field(min_length=1)
    contradicted_item: str | None = None

    @model_validator(mode="after")
    def _contradicted_item_matches_verdict(self) -> "ClaimResult":
        contradicted = self.verdict is Verdict.CONTRADICTED
        if contradicted and self.contradicted_item is None:
            raise ValueError(
                "a CONTRADICTED result must carry the 'Done' item it contradicts"
            )
        if not contradicted and self.contradicted_item is not None:
            raise ValueError(
                f"contradicted_item is only for CONTRADICTED, not {self.verdict.value}"
            )
        return self


# --- what the disk actually contains ------------------------------------------
#
# The other input side: not what the model claims, but what a walk of the project
# found. These are deliberately lossy. Names and symbols travel to the model,
# file contents never do — a snapshot that carried bodies would cost thousands of
# tokens to say what a hundred say better (CLAUDE.md: token cost + context rot).
#
# Every omission is recorded, because a silently short snapshot makes Samt
# under-report progress with no way for the user to see why.


class Symbol(BaseModel):
    """One name defined in a source file, and the words that define it.

    `text` is what the outline shows: `def load`, `export function login`,
    `func (s *Server) Start`, `impl Display for Point`. It is a literal slice
    of the file, from where the declaration starts to where its name ends, so a
    `contains` claim built from an outline can be copied verbatim and still
    match — in every language, by construction rather than by convention.
    An outline that emitted a bare `load` would invite evidence weak enough to
    pass against almost any file.

    `kind` is a small closed set every language maps into. `class` is any named
    container whose members are listed beneath it (a class, a Rust `impl`,
    `trait` or `mod`, a TypeScript `namespace`); `type` is a named declaration
    with nothing listed beneath (a struct, enum, interface or alias).
    """

    model_config = _STRICT

    kind: Literal["function", "class", "method", "type"]
    name: str = Field(min_length=1)
    text: str = Field(min_length=1)
    """The declaration head exactly as the file spells it. The only part that
    is rendered; `snapshot.render` prints it verbatim under the file's path."""

    parent: str | None = None
    """The owning container, for a member. None for anything at the top level."""


class FileEntry(BaseModel):
    """One file that exists, and whatever could be seen of its shape.

    `note` says why an outline is missing or short — "not valid Python", "not
    outlined: outline budget spent". Empty `symbols` with no note means the file
    was not a kind Samt outlines; with a note it means Samt looked and could not
    see. "We did not look" must never read as "nothing is there".
    """

    model_config = _STRICT

    path: str = Field(min_length=1)
    """Relative to the project root, forward slashes on every platform."""

    symbols: list[Symbol] = []
    note: str | None = None


class Limits(BaseModel):
    """The caps that keep a snapshot small enough to put in a prompt.

    Values, not constants, so a test can prove truncation with `max_files=2`
    instead of creating two thousand files. Listing and outlining have separate
    budgets: the first bounds prompt size, the second bounds how long the walk
    takes on a repository nobody warned us about.
    """

    model_config = _STRICT

    max_depth: int = Field(default=10, ge=1)
    """A backstop against pathological nesting, not a routine filter."""

    max_files: int = Field(default=2000, ge=1)
    max_entries_per_dir: int = Field(default=500, ge=1)
    """So one `assets/` with 20k images cannot starve its siblings."""

    max_outlined_files: int = Field(default=400, ge=1)
    max_symbols_per_file: int = Field(default=60, ge=1)
    max_outline_bytes: int = Field(default=1_048_576, ge=1)
    """Above this a file is listed but not parsed: generated or vendored.
    Counted with line endings as LF (`snapshot.lf_size`), so a checkout
    that writes CRLF outlines the same files as one that writes LF. 1 MB
    since 2026-12-21: a module of this repository came within 205 bytes of
    the 512,000 before it, and over it in a CRLF checkout."""


class Snapshot(BaseModel):
    """What a walk of the project found — the model's entire view of reality."""

    model_config = _STRICT

    root: str = Field(min_length=1)
    """The project directory's own name, for the model's orientation only."""

    directories: list[str] = []
    """Every directory found, including empty ones: the verifier accepts a
    directory as a `file_exists` target, so the model has to be able to see one."""

    files: list[FileEntry] = []
    truncated: bool = False
    """True when anything at all was left out — equivalently, when `notes` or any
    file's `note` is non-empty. `notes` says what; this says whether."""

    notes: list[str] = []
    """One line per omission, in the model's words as well as the user's. These
    are put in front of the model verbatim: a partial view must announce itself."""

    _ignored: frozenset[str] | None = PrivateAttr(default=None)

    @property
    def ignored(self) -> frozenset[str] | None:
        """The listed files git ignores, once a run that sends file text has
        asked git (`cli.with_ignores`); None when it has not, or git could not
        answer. A private attribute, never a field: no JSON a model reads --
        the chat's and the MCP server's `snapshot` -- changes for it, and
        `reads.shelf` takes it from here (M3 of the security review of
        2026-11-25)."""
        return self._ignored

    _unasked: str | None = PrivateAttr(default=None)

    @property
    def unasked(self) -> str | None:
        """The one line a screen says when git was asked and could not answer
        (`cli.git_answer`): git's reason and the fix. None otherwise. Private,
        as `ignored` is."""
        return self._unasked

    def ignoring(self, paths: frozenset[str] | None, unasked: str | None = None) -> "Snapshot":
        """A copy of this snapshot that knows which listed files git ignores,
        and, when git could not say, why (`unasked`)."""
        copy = self.model_copy()
        copy._ignored = paths
        copy._unasked = unasked if paths is None else None
        return copy


# --- what the report renders --------------------------------------------------
#
# `report.build` folds `ClaimResult`s into these, and both renderers — text and
# JSON — read the same `Report`, so the two outputs cannot disagree. Containers
# only: `met`, `complete` and `current_phase` are computed in `report.py`, and
# the tests there pin the arithmetic. No verdict is decided here; the verdict
# names appear only inside the nested `ClaimResult`s, copied from the verifier.


class CriterionReport(BaseModel):
    """One acceptance criterion and every claim the verifier checked for it.

    Empty `results` is reported as not met, never as met: "we did not look"
    must not read as "nothing is missing". `proposed` says *why* nothing was
    looked at — whether the model sent claims that the gate then dropped, or
    never sent one at all. The second is the tool failing to look, not the
    project failing to be done, and the report has to be able to say which.
    """

    model_config = _STRICT

    number: int = Field(ge=1)
    """1-based, the way `Claim.criterion` counts."""

    text: str = Field(min_length=1)
    met: bool
    verifiable: bool = True
    """False when the criterion states a command result and commands could not
    run this time (no `--run-tests`). Such a criterion is never `met`, whatever
    its claims say: a criterion Samt did not check must never read as done."""

    proposed: int = Field(default=0, ge=0)
    """How many claims the model sent for this criterion, counted *before* the
    gate. Zero with empty `results` means the model never looked here. A
    coverage fact about the run, never a verdict: it decides a label, and it
    is not consulted for `met`."""

    results: list[ClaimResult] = []


class PhaseReport(BaseModel):
    """One phase of the goal, with its criteria in FINAL_RESULT.md order."""

    model_config = _STRICT

    number: int = Field(ge=1)
    title: str = Field(min_length=1)
    complete: bool
    criteria: list[CriterionReport] = Field(min_length=1)


class Probed(BaseModel):
    """One load-bearing probe: a command the goal pairs with a symbol, and
    what happened when the command was run again, on a copy of the project,
    with that symbol made to fail.

    A record, not a verdict: `outcome` is one of three words that are not
    verdicts. The verdict a hollow test leads to is the verifier's
    (`verifier.discount`), issued before this reaches a report.
    """

    model_config = _STRICT

    phase: int = Field(ge=1)
    criterion: int = Field(ge=1)
    argv: tuple[str, ...] = Field(min_length=1)
    path: str = Field(min_length=1)
    symbol: str = Field(min_length=1)
    outcome: Literal["load-bearing", "hollow", "not probed"]
    """`load-bearing`: the command failed with the symbol made to fail -- the
    test executes it. `hollow`: it still passed, so the symbol does not
    matter to the test. `not probed`: the probe could not be made or a run of
    it could not finish, nothing is concluded, and `detail` says why."""

    unloaded: bool = False
    """Which kind of hollow, and False for every other outcome. False: the
    command failed once the whole file was withheld -- the test loads the
    file and ignores the symbol. True: it passed even then -- on the copy,
    the test does not depend on the file at all."""

    detail: str = Field(min_length=1)


FINDING_KINDS: tuple[str, ...] = ("not-as-claimed", "cannot-fail", "drift", "untouched", "unclear")
"""The five kinds of finding `samt agents` may raise,
closed: code that does not do what is claimed, a test that
cannot fail, work that pulls away from the goal or its principles, goal no
work went to, and a criterion with more than one reading."""

FindingKind = Literal["not-as-claimed", "cannot-fail", "drift", "untouched", "unclear"]
AgentRole = Literal["conformance", "tests", "scope"]


class Finding(BaseModel):
    """One finding of `samt agents`: a specialist's opinion that a person
    should look at something, with what it cites (the plan).

    Not evidence, not a claim, not a verdict and never on the `Report`, in
    `--json`, in a history entry or in an MCP result: there is no field for
    one. Kept only after the gate in `agents.py` confirmed its citation by
    its kind's rule -- a `not-as-claimed` or `cannot-fail` cites a criterion,
    a listed path and a whole line a read returned for that file during the
    run; a `drift` a path and such a line, no criterion, and the goal's
    principle at stake when one is; an `untouched` a criterion alone; an
    `unclear` a criterion, its line the criterion's own text filled by code
    -- and after the judge kept it and code's drops left it. `concern` is the
    specialist's sentence, byte for byte, kept only without a verdict word.
    Two numbers name the criterion, one names the principle, and nothing
    else here is a number: no confidence, no score (the agent layer, rule 2).
    The stored identity is (kind, criterion, path); `principle` is display.
    """

    model_config = _STRICT

    kind: FindingKind
    role: AgentRole
    phase: int | None = Field(default=None, ge=1)
    criterion: int | None = Field(default=None, ge=1)
    path: str | None = Field(default=None, min_length=1)
    line: str | None = Field(default=None, min_length=1)
    concern: str = Field(min_length=1)
    principle: int | None = Field(default=None, ge=1)
    """Which of the goal's principles a `drift` names, 1-based in the order
    the loader read them; None for a drift from the goal alone and on every
    other kind."""

    principle_text: str | None = None
    """That principle's words, filled by code from the goal, never written
    by a model."""

    @model_validator(mode="after")
    def _shape(self) -> "Finding":
        if (self.phase is None) != (self.criterion is None):
            raise ValueError("a finding names a criterion by both numbers or by neither")
        if (self.principle is None) != (self.principle_text is None):
            raise ValueError("a principle is a number and its text together")
        if self.kind == "drift":
            if self.phase is not None or self.path is None or self.line is None:
                raise ValueError("a drift cites a path and a line and no criterion")
        elif self.phase is None:
            raise ValueError(f"a {self.kind} finding names a criterion")
        elif self.principle is not None:
            raise ValueError("only a drift names a principle")
        if self.kind == "untouched" and (self.path is not None or self.line is not None):
            raise ValueError("an untouched finding cites a criterion and no line")
        if self.kind == "unclear" and self.path is not None:
            raise ValueError("an unclear finding cites a criterion and no path")
        if self.kind in ("not-as-claimed", "cannot-fail") and (self.path is None or self.line is None):
            raise ValueError(f"a {self.kind} finding cites a path and a line")
        return self

    @property
    def key(self) -> str | None:
        """`2.1`, or None for a drift."""
        return None if self.phase is None else f"{self.phase}.{self.criterion}"

    @property
    def where(self) -> str:
        """What the finding is on, for a line about it: its criterion, or
        for a drift its path."""
        return self.key if self.key is not None else (self.path or "?")

    @property
    def triple(self) -> tuple[str, str | None, str | None]:
        """(kind, criterion, path): the stored identity, what a dedupe and
        the measure match on, never the sentence."""
        return (self.kind, self.key, self.path)


class Observation(BaseModel):
    """One observation: the investigator's opinion that what it read looks
    like it pulls away from what a criterion says, with the line it read.

    Not evidence, not a claim, not a verdict and not on the `Report`: it is
    carried on the proposal (`proposer.Proposed.observations`) and printed on
    stderr apart from every verdict, so nothing built on the `--json`
    contract -- an MCP result, a history entry -- can carry one. `concern` is
    the model's sentence, kept only when it carries no verdict word; `path`
    and `line` are the whole line a read tool returned for that listed file
    during this run, which is the one thing code confirms about it
    (`deep.observed`): that it was read, never that the opinion is right.
    Two numbers name the criterion and nothing else here is a number.
    """

    model_config = _STRICT

    phase: int = Field(ge=1)
    criterion: int = Field(ge=1)
    concern: str = Field(min_length=1)
    path: str = Field(min_length=1)
    line: str = Field(min_length=1)


class OffLane(BaseModel):
    """One file changed off a lane since it opened: what moved, never whether
    it was right to (`lane.measure`)."""

    model_config = _STRICT

    path: str = Field(min_length=1)
    kind: Literal["added", "removed", "changed", "gone", "lost"]
    """`added`, `removed`, `changed` (the baseline's words); for an existing
    test, `gone` or `lost` (fewer test functions than when the lane opened)."""

    then_tests: int | None = Field(default=None, ge=0)
    now_tests: int | None = Field(default=None, ge=0)
    criteria: list[tuple[int, int]] = []
    """For a guard's file: the guards whose own words name it."""


class LaneDecision(BaseModel):
    """One thing the owner chose about a lane, with when."""

    model_config = _STRICT

    choice: Literal["widen", "ignore", "back", "move"]
    at: str = Field(min_length=1)
    paths: list[str] = []
    instruction: str | None = None
    """The `samt next` instruction a `back` stored, by id."""

    from_key: str | None = None
    to_key: str | None = None
    """For a `move`: the criterion the lane was on and the one it went to,
    as the report numbers them (`4.1`)."""


class LaneView(BaseModel):
    """The open lane as `--json` carries it: the task's goal line and files,
    since when, and the files off it in three counts. The angle is their
    sum, a count of files; `alert` says why the owner is alerted, if they
    are -- `test` (an existing test gone or lost, at once) or `limit` (the
    angle at or over the owner's limit). No field here is a verdict, a
    confidence or a score."""

    model_config = _STRICT

    criterion: tuple[int, int]
    goal_line: str
    goal_version: str
    reworded: bool = False
    """The criterion's words differ from when the lane opened."""

    files: list[str]
    origin: Literal["next", "owner"]
    instruction: str | None = None
    since: str
    limit: int = Field(ge=1)
    angle: int = Field(ge=0)
    alert: Literal["test", "limit"] | None = None
    tests: list[OffLane] = []
    guards: list[OffLane] = []
    outside: list[OffLane] = []
    grew: list[str] = []
    """Existing test files that only gained test functions: listed, never counted."""

    decisions: list[LaneDecision] = []


class Report(BaseModel):
    """The answer to Samt's one question, as data.

    `schema_version` is the contract with the scripts and hooks that read
    `--json`: bump it on any change that would break a consumer.
    `contradictions` repeats results that also sit inside `phases`, on purpose:
    a hook that only cares about false claims reads one top-level key and never
    walks the tree.
    """

    model_config = _STRICT

    schema_version: int = 12
    """2: `test_passes` evidence (`argv`, no `path`) and `checks[].inconclusive`.
    3: `criteria[].proposed`, `not_proposed`, `dropped` — coverage, so a
    report can say which criteria the model never looked at.
    4: `changed` — the files that moved during the run.
    5: `probes` — the load-bearing probes and what each found.
    6: `sealed_test` evidence (`id`, `subjects`; no `path`, no `argv`) on the
    claims code builds for sealed criteria.
    7: `probes[].unloaded` — a hollow test that passes even with its subject
    file withheld, which until then was `not probed`.
    8: `timed_out`, `timeout` — the criteria whose command or sealed test was
    killed at the limit, and the limit, for one header line.
    9: `done_lines` — how many Done lines PROJECT_STATE.md carries, for the
    header line that says CONTRADICTED cannot fire while there are none.
    10: `not_outlined`, `not_outlined_kinds` — the criteria that quote a file
    in a source language Samt does not outline, and those kinds, for the
    header line that says only the file's existence and a quoted command
    can be checked there.
    11: `lane` -- the open lane and the files changed off it since it
    opened; display, never a verdict.
    12: `lane.decisions[]` -- the choice `move`, `from_key` and `to_key`."""

    current_phase: int | None
    """1-based number of the first phase that is not complete; None when every
    phase is — the goal is reached."""

    next_criterion: tuple[int, int] | None
    """(phase, criterion) of the first unmet criterion in the current phase."""

    state_says_current_phase: str
    """PROJECT_STATE.md's own 'Current phase' text, verbatim. Shown beside the
    derived answer as a claim to compare against — never used to compute it."""

    done_lines: int = Field(ge=0, default=0)
    """How many Done lines PROJECT_STATE.md carries: the number of claims the
    disk could contradict. Zero means CONTRADICTED cannot fire this run, and
    the header says so — silence there read as a project with nothing wrong.
    A count of the state file's lines, never of verdicts; nothing is computed
    from it."""

    verified: int = Field(ge=0)
    unverified: int = Field(ge=0)
    contradicted: int = Field(ge=0)
    contradictions: list[ClaimResult] = []

    not_proposed: list[tuple[int, int]] = []
    """(phase, criterion) of every checkable criterion the model sent no claim
    for. The run did not look there; the criterion is not met because it was
    not looked at, not because anything is missing. Not a verdict."""

    dropped: list[tuple[int, int]] = []
    """(phase, criterion) of every criterion the model did send claims for,
    all of which the gate dropped — guesses, leaks, ungrounded commands. The
    stderr warnings name each one."""

    changed: list[str] = []
    """Paths whose stamp (size, mtime) differed between the walk the model was
    shown and the verifier's last read: the tree moved during the run. A
    failing file check on one of them was settled inconclusive by the verifier
    (`verifier.settle`) before this report was built. Display, never a
    verdict: the header names the files and says to run again."""

    timed_out: list[tuple[int, int]] = []
    """(phase, criterion) of every criterion with an inconclusive command or
    sealed-test check whose run was killed at the limit. The verifier already
    made those checks inconclusive; display, never a verdict: the header
    names them, the limit, and the flag that raises it."""

    timeout: float | None = None
    """The limit those runs were killed at, in seconds; None when nothing
    timed out."""

    not_outlined: list[tuple[int, int]] = []
    """(phase, criterion) of every criterion that quotes a file in a source
    language Samt does not outline (`SOURCE_KINDS`): no symbol can be checked
    there, only that the file exists and a quoted command. Read off the
    goal's own words by `report.build`; display, never a verdict: the header
    names them and the kinds."""

    not_outlined_kinds: list[str] = []
    """The extensions those criteria quote, sorted; empty with `not_outlined`."""

    probes: list[Probed] = []
    """Every load-bearing probe the run made -- or, on a re-check, carried
    from the last full run -- with its outcome. A hollow test's claim was
    already made UNVERIFIED by the verifier (`verifier.discount`) before this
    report was built. A record: the header counts the outcomes."""

    phases: list[PhaseReport] = Field(min_length=1)

    lane: LaneView | None = None
    """The open lane and the files off it (`lane.py`), set by `cli` on the
    built report after the verifier is done; None where no lane is open,
    and always None from the pipeline itself, so the MCP tools carry none.
    A count of the disk beside the verdicts, never one: nothing here is read
    by the verifier, a tag, a count above or an exit code."""
