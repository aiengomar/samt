"""Install the two places Samt gets asked automatically — and let only one write, its own part.

`samt hooks --install` puts a check where drift actually appears: a git
pre-commit hook (while PROJECT_STATE.md's block is behind the disk it brings
the block up to date in the working file and the staged copy, or refuses the
commit where it cannot) and a stop hook for each coding agent found here -- Claude Code, Codex
CLI, Gemini CLI, GitHub Copilot CLI (`AGENTS`) -- so the agent is told to fix
the state file before it stops. `--uninstall` removes exactly what `--install` wrote. Bare
`samt hooks` prints what is installed and writes nothing.

Three rules, in code rather than in a prompt:

1. **The pre-commit writes samt's part and nothing else; every other hook
   warns or blocks.** Since 2026-11-16 (the plan, item 1)
   the pre-commit brings the derived block up to date in the staged copy and
   the working file, only between the fences (`bring_up_to_date`), so the
   staged copy is never left stale; where it cannot do that cleanly -- a
   merge, a commit that names its files, a git failure -- it refuses as it
   always did. The Stop hook never writes the state file: blocking with a
   reason makes the *agent* run the fix visibly — and update Done, which no
   hook could do truthfully.
2. **No model unless the project is in Automatic mode.** The pre-commit is
   one script in every mode: it runs `samt hooks --pre-commit`, the check
   itself in Python (`pre_commit_check`). That check always does the free
   part — bare `samt sync`'s answer, keyless — and runs the full pipeline only
   when `cli.py` hands it a `run`, which it does when the project's
   `samt setup` answer is Automatic, the ledger allows and nothing is paused
   (docs/boundaries/consent.md). This module never reads the mode and
   never names `samt .`; a cloned repo's hook cannot spend. The Stop hook
   calls a model only in Automatic mode, after a turn that changed files,
   within the budget, at most `loop.LOOP_ROUNDS` rounds a task (the closed
   loop, item 4 of the plan): `cli.py` hands it a `Loop`,
   and this module still imports no model.
3. **Fail open.** samt missing from PATH, exit 2, unparseable stdin, a bug in
   Samt itself: warn and pass. Not knowing is not proof of a lie, and a broken
   check must never hold a commit or an agent hostage. Only exit 1 — the state
   is behind, or a Done line is CONTRADICTED — blocks.

And one rule about other people's files: the marker line is what "ours" means.
A pre-commit without it is refused on install and left alone on uninstall; the
settings file is JSON-round-tripped with every foreign entry preserved (its
formatting is normalised to two-space indents — the same honesty trade sync
makes with "edits inside this block are overwritten"); anything unrecognisable
refuses with nothing written at all. Both halves are planned before either is
written, so a refusal anywhere means no file anywhere changed.

How a hook finds samt is `RESOLVE_ORDER`: at most one launcher path baked at
install (never one under a cache -- a `uvx` environment is gone on the next
release), then `samt` on PATH, then `uvx` when the install was one, else one
line naming what was tried, and pass. Bare `samt hooks` resolves the same
order and names the samt each hook would run.

No LLM anywhere in this module: it writes two small files and reads answers
(`sync.stale`, `sync.plan`) that code computed.
"""

import importlib.metadata
import json
import os
import re
import sys
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from samt import findings, instructions, loop, measure, programs, screen, trust
from samt.loader import PROJECT_STATE, casefolds, load
from samt.loop import LOOP_ROUNDS, LOOP_TIMEOUT
from samt.reads import digest as digest_listed
from samt.reads import shelf as shelf_of
from samt.snapshot import take
from samt.sync import Plan as SyncPlan
from samt.sync import SyncError, plan, splice, stale
from samt.sync import write as write_sync

PRE_COMMIT = Path(".git") / "hooks" / "pre-commit"
SETTINGS = Path(".claude") / "settings.local.json"

SEALED_DIRECTORY = "sealed"
"""`<config>/samt/sealed`: where the vault keeps sealed tests (`vault.home`).
Spelled here rather than imported, so installing a hook loads no more of Samt
than it did; a test pins that the two agree."""

_SEALED_RULE = re.compile(r"^Read\(//.+/samt/sealed/\*\*\)$")

MARKER = "# samt:hooks v1"
"""Line 2 of every pre-commit Samt writes. Its presence is what "ours" means:
a file without it is someone else's and is never touched."""

STOP_COMMAND = "samt hooks --stop-hook"
"""Both the exact command installed and the substring that recognises an
installed entry, so a user-edited variant (`uv run samt hooks --stop-hook`)
is still recognised at uninstall."""

PRE_COMMIT_COMMAND = "samt hooks --pre-commit"
"""What the installed pre-commit runs: the check itself, in Python, so the
script carries no decision and is the same in every mode. Its presence is how
`status` tells the current script from one an older Samt wrote."""

NOT_FOUND = (
    "samt was not found -- tried {tried}; the check did NOT run; "
    "install samt and run samt hooks --install from it"
)
"""Said by an installed hook that resolved no samt to run. Fail-open stays --
the commit or the stop goes through -- but never silently. No backticks, no
`$`, no parenthesis and no quote of either kind: the text sits inside a
double-quoted sh string, a single-quoted PowerShell string and a JSON string,
and each would read one of those as its own."""

RESOLVE_ORDER = ("launcher", "path", "uvx")
"""How an installed hook finds samt when it runs, in order: the one launcher
baked at install (never a path under a cache), then `samt` on the PATH of
whatever ran git or the agent, then `uvx --from <dist> samt` -- only when the
install itself was a uvx run. Nothing found: one line naming what was tried,
and pass. The pre-commit script, every stop-hook line and the status output
are generated from this tuple, and the tests run them."""

_ARCHIVE = "archive-v0"
"""The segment under uv's cache where `uvx` keeps its disposable environments."""


@dataclass(frozen=True)
class Baked:
    """What an install writes into a hook so it can find samt later: at most
    one launcher path, and the distribution name when the install was `uvx`."""

    launcher: str | None
    """The `samt` launcher as an absolute POSIX-style path -- `~/.local/bin/
    samt` for `uv tool` and pipx, `.venv/Scripts/samt.exe` for a clone -- or
    None when there is none to bake: a `uvx` run, or a Python with no
    launcher beside it."""

    uvx: str | None
    """The distribution name (`samt`, or `samt-cli` should the bare name be
    taken) when samt was installed by `uvx`, so the hook may run `uvx --from
    <dist> samt`; else None."""

    @property
    def tried(self) -> str:
        """The not-found line's list: what the hook looked for."""
        places = [self.launcher] if self.launcher else []
        places.append("PATH")
        if self.uvx:
            places.append("uvx")
        return ", ".join(places)


@dataclass(frozen=True)
class Resolved:
    """What an installed hook would run, decided the way the hook decides."""

    kind: str
    """One of `RESOLVE_ORDER`, or `none`."""

    command: str | None
    """The launcher's path, PATH's `samt`, `uvx --from <dist> samt`, or None."""


def uv_cache_dir() -> Path:
    """Where `uvx` keeps its environments: `UV_CACHE_DIR`, else uv's platform
    default (`%LOCALAPPDATA%\\uv\\cache`, `~/Library/Caches/uv`,
    `$XDG_CACHE_HOME/uv` or `~/.cache/uv`)."""
    named = os.environ.get("UV_CACHE_DIR")
    if named:
        return Path(named)
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA")
        return (Path(base) if base else Path.home() / "AppData" / "Local") / "uv" / "cache"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Caches" / "uv"
    xdg = os.environ.get("XDG_CACHE_HOME")
    return (Path(xdg) if xdg else Path.home() / ".cache") / "uv"


def ephemeral(path: str | Path) -> bool:
    """Is this path inside an environment that will not be there after the
    next release -- `uvx`'s archive under uv's cache, or `pipx run`'s cache?
    A hook that remembers such a path is the bug the resolution order fixes."""
    parts = Path(path).absolute().parts
    if _ARCHIVE in parts or (".cache" in parts and "pipx" in parts):
        return True
    try:
        Path(path).absolute().relative_to(uv_cache_dir().absolute())
    except ValueError:
        return False
    return True


def launcher() -> str | None:
    """The `samt` launcher to bake, found at install time: `samt` on PATH,
    else `samt` beside the running interpreter (a clone's `.venv`, an
    activated venv); never one under a cache. Symlinks are kept as spelled:
    `~/.local/bin/samt` outlives the venv it points into."""
    candidates: list[Path] = []
    found = programs.find("samt")
    if found:
        candidates.append(Path(found))
    exe = Path(sys.executable)
    candidates.append(exe.with_name("samt.exe" if exe.suffix.lower() == ".exe" else "samt"))
    for candidate in candidates:
        if candidate.is_file() and not ephemeral(candidate):
            return candidate.absolute().as_posix()
    return None


def uvx_dist() -> str | None:
    """The distribution name to hand `uvx --from`, when the samt installing
    the hook is itself a `uvx` run; else None."""
    if not ephemeral(sys.executable):
        return None
    try:
        names = importlib.metadata.packages_distributions().get("samt")
        if names:
            return names[0]
        return importlib.metadata.distribution("samt").metadata["Name"]
    except Exception:
        return "samt"


def baked() -> Baked:
    """What this samt's install would write into a hook."""
    return Baked(launcher=launcher(), uvx=uvx_dist())


def resolve(
    which: Baked, on_path: str | None, uvx_on_path: bool, exists: Callable[[str], bool] | None = None
) -> Resolved:
    """What a hook written with `which` would run, in `RESOLVE_ORDER`, given
    what PATH holds now. Pure given its inputs; `exists` is the launcher
    check (`Path.is_file` by default)."""
    is_there = exists or (lambda path: Path(path).is_file())
    for kind in RESOLVE_ORDER:
        if kind == "launcher" and which.launcher and is_there(which.launcher):
            return Resolved("launcher", which.launcher)
        if kind == "path" and on_path:
            return Resolved("path", on_path)
        if kind == "uvx" and which.uvx and uvx_on_path:
            return Resolved("uvx", f"uvx --from {which.uvx} samt")
    return Resolved("none", None)


STOP_NOT_FOUND = (
    "samt: printed only when this stop hook finds no samt -- it looks at {tried}, in that order -- "
    "and then this stop is not checked; install samt and run samt hooks --install from it"
)
"""The stop line's words for the case where it resolves no samt, worded so
that it reads as a condition wherever it is read. Found in the Rich trial on
2026-11-14: Claude Code shows the model the whole command beside a block
answer (`Stop hook blocking error from command: "<the line>": <reason>`), so
the not-found sentence travelled with every delivered finding, and Haiku
reported, from the command's text, that the hook had not run -- it had, both
times. Same constraints as `NOT_FOUND`: no quote, `$`, backtick or
parenthesis. The pre-commit keeps `NOT_FOUND`: its script is never shown to
a model."""


def not_found_text(which: Baked) -> str:
    """The stop hook's own words when it resolved no samt."""
    return STOP_NOT_FOUND.format(tried=which.tried)


def _single_quoted(text: str) -> str:
    """`text` as one sh word in single quotes; a quote inside becomes `'\\''`."""
    return "'" + text.replace("'", "'\\''") + "'"


def launch_line(agent: str, shell: str, which: Baked | None = None) -> str:
    """One stop hook's command: find samt in `RESOLVE_ORDER` and run `samt
    hooks --stop-hook` with stdin passed through; when nothing is found, say
    so the way the agent surfaces a warning, and never block.

    `shell` is `sh` (a POSIX line: Claude Code, Codex, Gemini CLI, Copilot's
    `bash` field) or `powershell` (Copilot's `powershell` field, and the body
    of Codex's `commandWindows`). The PowerShell line carries no `$` and no
    double quote, so a parent shell that interpolates or re-quotes it passes
    it through unchanged.
    """
    which = which or baked()
    text = not_found_text(which)
    warn = _WARNING.get(agent, "json")
    if shell == "sh":
        branches: list[str] = []
        for kind in RESOLVE_ORDER:
            if kind == "launcher" and which.launcher:
                branches.append(f'[ -x "{which.launcher}" ]; then exec "{which.launcher}" hooks --stop-hook')
            elif kind == "path":
                branches.append(f"command -v samt >/dev/null 2>&1; then exec {STOP_COMMAND}")
            elif kind == "uvx" and which.uvx:
                branches.append(f"command -v uvx >/dev/null 2>&1; then exec uvx --from {which.uvx} {STOP_COMMAND}")
        if warn == "stderr":
            tail = f'echo "{text}" >&2; exit 2'
        else:
            tail = "echo " + _single_quoted(json.dumps({"systemMessage": text}, separators=(",", ":")))
        return "if " + "; elif ".join(branches) + f"; else {tail}; fi"
    if shell == "powershell":
        branches = []
        for kind in RESOLVE_ORDER:
            if kind == "launcher" and which.launcher:
                quoted = which.launcher.replace("'", "''")
                branches.append(f"(Test-Path -LiteralPath '{quoted}') {{ & '{quoted}' hooks --stop-hook }}")
            elif kind == "path":
                branches.append(f"(Get-Command samt -ErrorAction SilentlyContinue) {{ {STOP_COMMAND} }}")
            elif kind == "uvx" and which.uvx:
                branches.append(f"(Get-Command uvx -ErrorAction SilentlyContinue) {{ uvx --from {which.uvx} {STOP_COMMAND} }}")
        said = text.replace("'", "''")
        if warn == "stderr":
            tail = f"[Console]::Error.WriteLine('{said}'); exit 2"
        else:
            tail = f"@{{systemMessage='{said}'}} | ConvertTo-Json -Compress"
        return "if " + " elseif ".join(branches) + f" else {{ {tail} }}"
    raise ValueError(f"no such shell: {shell}")


_WARNING: dict[str, str] = {"claude": "json", "codex": "json", "gemini": "json", "copilot": "stderr"}
"""How each agent surfaces a warning that does not block: `json` is a
`systemMessage` field on stdout (Claude Code, Codex and Gemini CLI all show
it), `stderr` is text on stderr with exit 2 (Copilot CLI: "surfaced to the
user", "the run continues"; its documented output fields are `decision` and
`reason` alone)."""

_SH_LAUNCHER = re.compile(r'\[ -x "([^"]+)" \]')
_PS_LAUNCHER = re.compile(r"Test-Path -LiteralPath '((?:[^']|'')+)'")
_UVX_DIST = re.compile(r"uvx --from (\S+) samt hooks")
_CURRENT_LINE = re.compile(
    r"command -v samt >/dev/null 2>&1; then exec samt hooks --stop-hook"
    r"|Get-Command samt -ErrorAction SilentlyContinue\) \{ samt hooks --stop-hook"
)
"""The fragment every line `launch_line` writes carries: how a current entry
is told from a wrapper the user typed."""
_PYTHON_LINE = re.compile(r'^SAMT_PYTHON="([^"]+)"$', re.M)
_STOP_PYTHON = re.compile(r'"([^"]+)" -m samt hooks --stop-hook')
"""The shape the previous Samt wrote: the installing interpreter's path,
baked. Recognised as `older` and rewritten by `--install`."""
_LAUNCHER_LINE = re.compile(r'^SAMT_LAUNCHER="([^"]*)"$', re.M)
_UVX_LINE = re.compile(r'^SAMT_UVX="([^"]*)"$', re.M)


def baked_in(text: str) -> Baked | None:
    """What an installed hook carries, read back from its text: the script's
    two variable lines, or a stop line's launcher and uvx fragments. None for
    a text of an older shape."""
    launcher_line = _LAUNCHER_LINE.search(text)
    if launcher_line is not None:
        found = _UVX_LINE.search(text)
        return Baked(launcher=launcher_line.group(1) or None, uvx=(found.group(1) or None) if found else None)
    if _CURRENT_LINE.search(text) is None:
        return None
    found = _SH_LAUNCHER.search(text) or _PS_LAUNCHER.search(text)
    dist = _UVX_DIST.search(text)
    return Baked(
        launcher=found.group(1).replace("''", "'") if found else None,
        uvx=dist.group(1) if dist else None,
    )

_HOOKS_PATH = re.compile(r"(?m)^\s*hooksPath\s*=")


class HooksError(Exception):
    """A hook artifact could not be written or removed."""


@dataclass(frozen=True)
class Artifact:
    """One installed thing: what is on disk, what would be."""

    path: Path
    before: bytes | None
    """As on disk; None when absent."""

    after: bytes | None
    """After the action; None means the file is deleted."""

    note: str
    """The one stderr line describing what happened to this artifact."""

    executable: bool = False
    """chmod 0o755 after writing — the pre-commit script only."""

    would: str = ""
    """What the action does to this file, said before anything is written
    and without its path: the window lists it above `Install these?` and
    `Remove these?` (step 7 of the plan). Empty where the
    file does not change."""

    @property
    def changed(self) -> bool:
        return self.before != self.after


@dataclass(frozen=True)
class Plan:
    """What `samt hooks --install/--uninstall` would do, computed without doing it.

    A refusal anywhere refuses the whole plan: nothing is written. Both halves
    are planned before either is applied, on purpose.
    """

    artifacts: tuple[Artifact, ...]
    skips: tuple[str, ...]
    """Halves not applicable here (no git, hooksPath, ...): stderr notes, exit 0."""

    refusals: tuple[str, ...]
    """Files Samt does not own and will not touch: stderr, exit 2, nothing written."""


# --- the pre-commit script ------------------------------------------------------


def script(which: Baked | None = None) -> str:
    """The pre-commit hook, POSIX sh, LF only, the same in every mode.

    git runs it with the working-tree top as cwd, so no project path is baked
    in and the repository can be moved. It finds samt in `RESOLVE_ORDER` --
    the one launcher baked as `SAMT_LAUNCHER`, then PATH, then `uvx` when
    `SAMT_UVX` names a distribution -- and hands the whole question to
    `samt hooks --pre-commit` (`pre_commit_check`), whose stdout is silenced
    and whose stderr lines -- the finding, the fix, the bypass -- come
    through. Only exit 1 refuses the commit; every other outcome passes, and
    every outcome that is not a check -- no samt found, samt exiting with
    anything but 0 or 1 -- says so on stderr. Fail-open, never silent.
    """
    which = which or baked()
    lines = [
        "#!/bin/sh",
        f"{MARKER} -- written by `samt hooks --install`; `samt hooks --uninstall` removes it.",
        f"# Refuses a commit while {PROJECT_STATE}'s derived block is behind the disk and,",
        "# only for a project `samt setup` put in Automatic mode, while a Done line is",
        "# CONTRADICTED (one model call per commit, within that mode's daily limit).",
        "# Finds samt by the launcher below, then PATH, then uvx when the install was one.",
        "# Fail-open, out loud: no samt found or a samt failure says so and never blocks.",
        "",
        f'SAMT_LAUNCHER="{which.launcher or ""}"',
        f'SAMT_UVX="{which.uvx or ""}"',
    ]
    for index, kind in enumerate(RESOLVE_ORDER):
        word = "if" if index == 0 else "elif"
        if kind == "launcher":
            lines += [
                f'{word} [ -n "$SAMT_LAUNCHER" ] && [ -x "$SAMT_LAUNCHER" ]; then',
                '    "$SAMT_LAUNCHER" hooks --pre-commit >/dev/null',
            ]
        elif kind == "path":
            lines += [
                f"{word} command -v samt >/dev/null 2>&1; then",
                f"    {PRE_COMMIT_COMMAND} >/dev/null",
            ]
        elif kind == "uvx":
            lines += [
                f'{word} [ -n "$SAMT_UVX" ] && command -v uvx >/dev/null 2>&1; then',
                f'    uvx --from "$SAMT_UVX" {PRE_COMMIT_COMMAND} >/dev/null',
            ]
        lines.append("    status=$?")
    lines += [
        "else",
        f'    echo "samt: pre-commit: {NOT_FOUND.format(tried=which.tried)}" >&2',
        "    exit 0",
        "fi",
        'if [ "$status" -eq 1 ]; then',
        "    exit 1",
        "fi",
        'if [ "$status" -ne 0 ]; then',
        '    echo "samt: pre-commit: samt exited $status, so the check did NOT run; see the lines above" >&2',
        "fi",
        "",
        "exit 0",
        "",
    ]
    return "\n".join(lines)


def pre_commit_check(root: Path, *, run: Callable[[], int] | None = None) -> tuple[int, tuple[str, ...]]:
    """The installed pre-commit, in Python: (exit code, stderr lines).

    Always the free check: when PROJECT_STATE.md's derived block is behind
    the disk — `sync.plan`'s answer, the one bare `samt sync` gives, a
    missing block included — the block is brought up to date in the staged
    copy and in the working file, only between its fences
    (`bring_up_to_date`, the hooks boundary's first rule), and the commit
    goes on with one line saying so; where that cannot be done cleanly (a
    merge, a commit that names its files, a git failure) the commit is
    refused (1) as before, with a `why:` line. Then, only when the caller
    hands in `run` — `cli.py` does so when the project's `samt setup` answer
    is Automatic, the ledger allows and nothing is paused; this module never
    decides that — the full pipeline runs and 1 (CONTRADICTED) refuses the
    commit. Everything else fails open: a sync that cannot plan, a run that
    produced no report or raised, all warn and pass (0). Not knowing is not
    proof of a lie.
    """
    lines: list[str] = []
    today = date.today()
    try:
        planned = plan(Path(root), today)
        behind = planned.changed
    except Exception as exc:
        # A state file that cannot be planned cannot be judged either; spend
        # nothing on it, say so, and let the commit through.
        lines.append(f"pre-commit: samt sync failed ({exc}); state check skipped")
        return 0, tuple(lines)
    if behind:
        refused, said = bring_up_to_date(Path(root), planned, today)
        if refused is not None:
            lines += [
                f"pre-commit: {PROJECT_STATE} is behind the disk",
                f"  why:    {refused}",
                f"  fix:    samt sync --write && git add {PROJECT_STATE}",
                "  bypass: git commit --no-verify",
            ]
            return 1, tuple(lines)
        lines += said
    if run is None:
        return 0, tuple(lines)
    try:
        code = run()
    except Exception as exc:
        lines.append(f"pre-commit: samt check failed ({exc!r}); check skipped")
        return 0, tuple(lines)
    if code == 1:
        lines += [
            f"pre-commit: a Done line in {PROJECT_STATE} is CONTRADICTED by the disk",
            "  see:    samt check",
            "  bypass: git commit --no-verify",
        ]
        return 1, tuple(lines)
    if code != 0:
        lines.append(f"pre-commit: samt check produced no report (exit {code}); check skipped")
    return 0, tuple(lines)


# --- the pre-commit writes samt's part ----------------------------------------------
#
# The hooks boundary's first rule since 2026-11-16 (item 1 of
# the plan): the block between the fences is samt's own and
# never the agent's words, so the pre-commit writes it -- in the staged copy
# first, then in the working file -- and lets the commit through. Each copy
# gets the one body by sync's own replace-or-append rule (`sync.splice`), so
# a human's staged or unstaged edit in Done stays where it was. Where that
# cannot be done cleanly it refuses exactly as before, with one line more.

BROUGHT = f"pre-commit: {PROJECT_STATE}: samt's part brought up to date and staged"
BROUGHT_UNTRACKED = f"pre-commit: {PROJECT_STATE}: samt's part brought up to date (not staged: git does not track it)"
NOT_WRITTEN = (
    "pre-commit: {path} here could not be written ({why}); the commit carries "
    "samt's part, the file here is still behind"
)
"""Said through `screen.warning`: the one real problem of a repair that let
the commit through."""
IN_A_MERGE = f"{PROJECT_STATE} is in a merge"
NAMES_FILES = "this commit names its files, so samt cannot add its part"
GIT_FAILED = "git could not stage it: {message}"
NO_FILE = f"there is no {PROJECT_STATE} here, and samt writes only its part of one"
STAGED_FENCES = "the staged copy's fences do not pair up, so samt cannot add its part"

GIT_TIMEOUT = 30
"""Seconds each git call of the repair gets; past it, refused as a git failure."""


class _GitFailed(Exception):
    """A git call of the repair failed: its message, said on the `why:` line."""


def _git(root: Path, *args: str, stdin: bytes | None = None, env: Mapping[str, str] | None = None) -> bytes:
    """One fixed git argv in ROOT, its stdout; never a shell, no project text
    on the command line but the state file's own name."""
    import subprocess

    git = programs.find("git")
    if git is None:
        raise _GitFailed("git is not on PATH")
    try:
        done = subprocess.run(
            [git, *args], cwd=root, input=stdin, capture_output=True, timeout=GIT_TIMEOUT, env=env
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise _GitFailed(str(exc)) from None
    if done.returncode != 0:
        message = done.stderr.decode("utf-8", "replace").strip().splitlines()
        raise _GitFailed(message[-1] if message else f"git {args[0]} exited {done.returncode}")
    return done.stdout


def _the_index(root: Path) -> bool:
    """Is the index this commit reads the repository's own? git exports
    `GIT_INDEX_FILE` to the pre-commit: the index (or its `.lock`, which a
    plain `git commit`, `-a` and `--amend` hold) for a commit whose changes
    reach the index left behind, a temporary one for `git commit <paths>`
    and `--only`, where a change added in the hook reaches the commit but
    not the index. Unset, nothing is committing: the index itself."""
    value = os.environ.get("GIT_INDEX_FILE")
    if not value:
        return True
    # `--git-path index` answers $GIT_INDEX_FILE when it is set, so it is
    # asked without it.
    env = {name: text for name, text in os.environ.items() if name != "GIT_INDEX_FILE"}
    index = (root / _git(root, "rev-parse", "--git-path", "index", env=env).decode("utf-8").strip()).resolve()
    allowed = {os.path.normcase(str(index)), os.path.normcase(str(index.with_name(index.name + ".lock")))}
    return os.path.normcase(str((root / value).resolve())) in allowed


def bring_up_to_date(root: Path, planned: SyncPlan, today: date) -> tuple[str | None, tuple[str, ...]]:
    """Write samt's part where the commit and the working file both get it:
    (None, the lines to say) when the commit may go on, or (why it could
    not, ()) when it is refused as before.

    The staged copy first -- read from the index entry, the block replaced by
    `sync.splice` with the body `planned` derived, hashed by `git hash-object
    --path` (the same filters and line endings as `git add`) and put back
    with the entry's own mode -- then the working file as `samt sync
    --write` writes it. A failure before the index is written writes
    nothing; a working file that cannot be written after it is a warning.
    """
    if planned.before is None:
        return NO_FILE, ()
    try:
        listed = _git(root, "ls-files", "--stage", "-z", "--", PROJECT_STATE)
        entries = [record.decode("utf-8", "replace") for record in listed.split(b"\0") if record]
        if not entries:
            try:
                write_sync(planned)
            except SyncError as exc:
                return str(exc), ()
            return None, (BROUGHT_UNTRACKED,)
        heads = [entry.partition("\t")[0].split() for entry in entries]
        if len(heads) != 1 or len(heads[0]) != 3 or heads[0][2] != "0":
            return IN_A_MERGE, ()
        mode, sha, _ = heads[0]
        if not _the_index(root):
            return NAMES_FILES, ()
        blob = _git(root, "cat-file", "blob", sha)
        try:
            staged = splice(planned.path, blob, planned.body, today)
        except SyncError:
            return STAGED_FENCES, ()
        if staged.changed:
            new = _git(root, "hash-object", "-w", f"--path={PROJECT_STATE}", "--stdin", stdin=staged.after)
            _git(root, "update-index", "--cacheinfo", f"{mode},{new.decode('ascii').strip()},{PROJECT_STATE}")
    except _GitFailed as exc:
        return GIT_FAILED.format(message=exc), ()
    try:
        write_sync(planned)
    except SyncError as exc:
        return None, (BROUGHT, screen.warning(NOT_WRITTEN.format(path=PROJECT_STATE, why=_cause(exc))))
    return None, (BROUGHT,)


def _cause(exc: SyncError) -> str:
    """The OS's words from a write's `SyncError`, after its `could not be written:`."""
    return str(exc).rpartition("could not be written: ")[2]


# --- the agents -----------------------------------------------------------------


@dataclass(frozen=True)
class Agent:
    """One coding agent's stop-hook dialect: its project file, the event, the
    entry's shape, how it is detected. Read on 2026-10-13 from each tool's own
    documentation; the sources and the table are in docs/boundaries/hooks.md."""

    name: str
    """The word on the command line and in the status: `claude`, `codex`, ..."""

    title: str
    """The tool's name as its documentation spells it."""

    file: Path
    """The project file the entry goes in, relative to the root."""

    event: str
    """The key under `hooks` that fires when the agent's turn ends."""

    home: str
    """The directory under the user's home whose presence says the tool is on
    this machine: `.claude`, `.codex`, `.gemini`, `.copilot`."""

    project_dir: Path
    """The directory in the project whose presence says the project has met
    the tool; created by an install only for an agent found by its home."""

    shape: str
    """How the hook dict is spelled: `command` (one sh line); `windows` (the
    sh line and a `commandWindows` PowerShell line, Codex); `named` (the sh
    line and a `name`, Gemini CLI); `split` (a `bash` and a `powershell`
    field, Copilot CLI)."""

    home_env: str | None = None
    """An environment variable that moves the home directory (`COPILOT_HOME`)."""

    excluded: bool = False
    """The tool documents no personal project file, so Samt keeps the one it
    writes personal through a marked block in `.git/info/exclude`."""

    flat: bool = False
    """The event's list holds hook dicts themselves (Copilot CLI) rather than
    groups holding a `hooks` list."""

    versioned: bool = False
    """The file carries `"version": 1` (Copilot CLI); written when the file
    is created, left as found otherwise."""

    note: str = ""
    """What the status says beside an installed entry."""

    def fields(self, which: Baked) -> dict:
        """The hook dict Samt writes for this agent -- the keys a rewrite
        brings up to date, a user's extra keys left as they are."""
        sh = launch_line(self.name, "sh", which)
        # An explicit timeout on every entry (item 4 of the plan):
        # a round of the closed loop is a check and up to four model budgets,
        # and Gemini CLI's default is a minute. Each key as its tool documents
        # it, read 2026-11-17 (docs/boundaries/hooks.md, the dialect table).
        if self.shape == "windows":
            powershell = launch_line(self.name, "powershell", which)
            return {
                "type": "command",
                "command": sh,
                "commandWindows": f'powershell -NoProfile -Command "{powershell}"',
                "timeout": LOOP_TIMEOUT,
            }
        if self.shape == "named":
            return {"type": "command", "name": "samt", "command": sh, "timeout": LOOP_TIMEOUT * 1000}
        if self.shape == "split":
            return {"type": "command", "bash": sh, "powershell": launch_line(self.name, "powershell", which), "timeoutSec": LOOP_TIMEOUT}
        return {"type": "command", "command": sh, "timeout": LOOP_TIMEOUT}

    def entry(self, which: Baked) -> dict:
        """The list element Samt appends under the event."""
        fields = self.fields(which)
        return fields if self.flat else {"hooks": [fields]}

    def absent(self) -> str:
        return f"no ~/{self.home} and no {self.project_dir.as_posix()}/ here"


AGENTS: tuple[Agent, ...] = (
    Agent("claude", "Claude Code", SETTINGS, "Stop", ".claude", Path(".claude"), "command"),
    Agent(
        "codex", "Codex CLI", Path(".codex") / "hooks.json", "Stop", ".codex", Path(".codex"), "windows",
        excluded=True, note="Codex asks for /hooks before the first run",
    ),
    Agent(
        "gemini", "Gemini CLI", Path(".gemini") / "settings.json", "AfterAgent", ".gemini", Path(".gemini"), "named",
        excluded=True, note="Gemini CLI warns before the first run; on Windows the line needs Git Bash",
    ),
    Agent(
        "copilot", "GitHub Copilot CLI", Path(".github") / "copilot" / "settings.local.json", "agentStop",
        ".copilot", Path(".github") / "copilot", "split", home_env="COPILOT_HOME", flat=True, versioned=True,
        note="Copilot also runs the Claude Code entry when both are installed",
    ),
)
"""Every agent `samt hooks` can write a stop hook for, in the status's order."""

AGENT_NAMES = tuple(agent.name for agent in AGENTS)
NO_AGENT = "none"
"""`--agent none`: the pre-commit alone."""

COMMAND_FIELDS = ("command", "commandWindows", "bash", "powershell")
"""Every key a hook dict may carry a command line under, across the agents."""

EXCLUDE = Path(".git") / "info" / "exclude"
EXCLUDE_BEGIN = "# samt:hooks begin -- written by `samt hooks --install`; `samt hooks --uninstall` removes it."
EXCLUDE_END = "# samt:hooks end"
"""The marked block that keeps a project file personal where the agent has no
personal file of its own: git's own place for a local ignore, never
`.gitignore`, which the hooks never touch (the one samt writes is the
guide's, created when absent and never edited: `cli.gitignore_names`). Ours
is the pair of marker lines."""


def home() -> Path:
    """The user's home directory -- one function, so tests point it elsewhere."""
    return Path.home()


def detect(root: Path, home_dir: Path, env: Mapping[str, str]) -> tuple[Agent, ...]:
    """The agents present: by a home directory on this machine, or by the
    agent's directory in the project. Pure over its three inputs."""
    root = Path(root)
    return tuple(agent for agent in AGENTS if at_home(agent, home_dir, env) or (root / agent.project_dir).is_dir())


def at_home(agent: Agent, home_dir: Path, env: Mapping[str, str]) -> bool:
    if (Path(home_dir) / agent.home).is_dir():
        return True
    named = env.get(agent.home_env) if agent.home_env else None
    return bool(named) and Path(named).is_dir()


def choose(root: Path, agents: Sequence[str] | None) -> tuple[tuple[Agent, ...], str | None]:
    """Which agents an install writes for: the detected ones, or the names
    typed with `--agent` (`none` for the pre-commit alone). A name that is no
    agent is a refusal line."""
    if agents is None:
        return detect(root, home(), os.environ), None
    names = [name.strip().lower() for name in agents]
    if names == [NO_AGENT]:
        return (), None
    unknown = [name for name in names if name not in AGENT_NAMES]
    if unknown:
        return (), (
            f"no agent named {unknown[0]!r}; --agent takes one of {', '.join(AGENT_NAMES)}, "
            f"or {NO_AGENT} for the pre-commit alone. Nothing was installed."
        )
    return tuple(agent for agent in AGENTS if agent.name in names), None


def question_words(found: Sequence[Agent]) -> str:
    """`samt setup`'s hooks question, worded from what is here and by what
    the hooks do: a check before each git commit always, and one when each
    coding agent found says it is done -- or how to add that later when
    none is (decided 2026-10-26: "pre-commit hook", "stop hook" and "(found
    here)" were our words)."""
    if not found:
        return (
            "A check before each git commit. No coding agent was found here; "
            "`samt hooks --install --agent NAME` adds a check for one later."
        )
    titles = [agent.title for agent in found]
    named = titles[0] if len(titles) == 1 else ", ".join(titles[:-1]) + " or " + titles[-1]
    return f"Checks samt runs on its own: one before each git commit, and one when {named} says its work is done."


# --- planning -------------------------------------------------------------------


def plan_install(root: Path = Path("."), agents: Sequence[str] | None = None) -> Plan:
    """The pre-commit, a stop hook per agent present (or per `--agent` name),
    and the exclude block for the files that have to stay personal -- every
    file planned before any is written."""
    root = Path(root)
    artifacts: list[Artifact] = []
    skips: list[str] = []
    refusals: list[str] = []

    chosen, problem = choose(root, agents)
    if problem is not None:
        return Plan((), (), (problem,))
    which = baked()
    _plan_git_install(root, artifacts, skips, refusals, which)
    found = chosen if agents is None else detect(root, home(), os.environ)
    for agent in AGENTS:
        if agent in chosen:
            _plan_agent_install(agent, root, artifacts, refusals, which)
        elif agent in found:
            # Found, and left out by name: the window's unticked box, or an
            # `--agent` list without it. "No ... found" would be untrue.
            skips.append(
                f"{agent.title} is here but was not chosen; its stop hook skipped -- "
                f"`samt hooks --install --agent {agent.name}` adds it"
            )
        else:
            skips.append(
                f"no {agent.title} found ({agent.absent()}); its stop hook skipped -- "
                f"`samt hooks --install --agent {agent.name}` adds it"
            )
    _plan_exclude_install(root, [agent.file for agent in chosen if agent.excluded], artifacts)
    return Plan(tuple(artifacts), tuple(skips), tuple(refusals))


def plan_uninstall(root: Path = Path(".")) -> Plan:
    """Everything of ours, from every agent's file that is here, and the
    exclude block; nothing else."""
    root = Path(root)
    artifacts: list[Artifact] = []
    skips: list[str] = []
    refusals: list[str] = []

    path = root / PRE_COMMIT
    before = _read(path)
    if before is None:
        skips.append("no pre-commit hook installed; nothing to remove")
    elif _ours(before):
        artifacts.append(Artifact(path, before, None, f"{PRE_COMMIT}: removed", would=WOULD_DELETE_PRE_COMMIT))
    else:
        # Refusing to delete someone else's file is success, unlike refusing
        # to overwrite it: uninstall's promise is "ours is gone", and it is.
        skips.append(f"{PRE_COMMIT} was not written by samt; left alone")

    present = [agent for agent in AGENTS if (root / agent.file).exists()]
    if not present:
        skips.append("no samt stop hook here; nothing to remove")
    for agent in present:
        _plan_agent_uninstall(agent, root, artifacts, skips, refusals)
    _plan_exclude_uninstall(root, artifacts)
    return Plan(tuple(artifacts), tuple(skips), tuple(refusals))


def _plan_git_install(
    root: Path, artifacts: list[Artifact], skips: list[str], refusals: list[str], which: Baked
) -> None:
    git = root / ".git"
    if git.is_file():
        skips.append(
            ".git is a file (worktree or submodule); the pre-commit lives in the "
            "main repository -- git hook skipped"
        )
        return
    if not git.is_dir():
        skips.append("no .git directory here; pre-commit hook skipped -- Samt never assumes git")
        return
    config = _read(git / "config")
    if config is not None and _HOOKS_PATH.search(config.decode("utf-8", errors="replace")):
        skips.append(
            "core.hooksPath is set in .git/config, so git would never run "
            f"{PRE_COMMIT} -- git hook skipped; chain `samt sync` into your "
            "hook manager instead"
        )
        return

    path = root / PRE_COMMIT
    before = _read(path)
    after = script(which).encode("utf-8")
    what = (
        f"pre-commit hook installed (runs `{PRE_COMMIT_COMMAND}`: the free state "
        "check; a model only for a project in Automatic mode)"
    )
    if before is None:
        artifacts.append(
            Artifact(path, before, after, f"{PRE_COMMIT}: {what}", executable=True, would=WOULD_PRE_COMMIT)
        )
    elif not _ours(before):
        refusals.append(
            f"{PRE_COMMIT} exists and was not written by samt. Move it aside, or "
            "add `samt sync` to it yourself; nothing was installed."
        )
    elif before == after:
        artifacts.append(Artifact(path, before, before, f"{PRE_COMMIT}: already installed, unchanged"))
    else:
        artifacts.append(
            Artifact(
                path,
                before,
                after,
                f"{PRE_COMMIT}: rewritten (updated to the current script)",
                executable=True,
                would=WOULD_REWRITE_PRE_COMMIT,
            )
        )


def _ours(raw: bytes) -> bool:
    try:
        return MARKER in raw.decode("utf-8")
    except UnicodeDecodeError:
        return False


# --- the agents' files ----------------------------------------------------------


def _hooks_of(entry: object, flat: bool) -> list[dict]:
    """The hook dicts an event-list element holds: itself, for a flat list;
    its `hooks`, for a group."""
    if not isinstance(entry, dict):
        return []
    if flat:
        return [entry]
    if isinstance(entry.get("hooks"), list):
        return [hook for hook in entry["hooks"] if isinstance(hook, dict)]
    return []


def _is_ours(hook: object) -> bool:
    """Is this hook dict Samt's? Judged by a command field carrying
    `STOP_COMMAND`, so a hand-edited wrapper still counts."""
    return isinstance(hook, dict) and any(STOP_COMMAND in str(hook.get(key, "")) for key in COMMAND_FIELDS)


def _recognised(entry: object, flat: bool = False) -> bool:
    """Does this event-list element hold a hook of ours?"""
    return any(_is_ours(hook) for hook in _hooks_of(entry, flat))


def _written_by_samt(hook: object) -> bool:
    """Is this hook's command one Samt wrote -- the bare `samt hooks
    --stop-hook` of the first Samt, the interpreter-baking shape of the
    second, or a current line -- rather than a wrapper the user typed?"""
    if not isinstance(hook, dict):
        return False
    for key in COMMAND_FIELDS:
        command = str(hook.get(key, ""))
        if command == STOP_COMMAND or _STOP_PYTHON.search(command) or _CURRENT_LINE.search(command):
            return True
    return False


def _behind(hook: dict, current: dict) -> bool:
    """Does a hook Samt wrote differ, on the keys Samt writes, from today's?"""
    return any(hook.get(key) != value for key, value in current.items())


def _load_settings(raw: bytes | None, verb: str, file: Path = SETTINGS) -> tuple[dict | None, str | None]:
    """The parsed settings object, or a refusal line. Absent file -> `{}`."""
    if raw is None:
        return {}, None
    try:
        data = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, ValueError):
        data = None
    if not isinstance(data, dict):
        return None, (
            f"{file} could not be parsed as JSON. Fix it by hand; Samt does "
            f"not guess which lines are yours, so nothing was {verb}."
        )
    return data, None


def _dump_settings(data: dict) -> bytes:
    return (json.dumps(data, indent=2) + "\n").encode("utf-8")


def _plan_agent_install(agent: Agent, root: Path, artifacts: list[Artifact], refusals: list[str], which: Baked) -> None:
    path = root / agent.file
    before = _read(path)
    data, refusal = _load_settings(before, "installed", agent.file)
    if data is None:
        refusals.append(refusal or "")
        return
    hooks = data.get("hooks", {})
    if not isinstance(hooks, dict) or not isinstance(hooks.get(agent.event, []), list):
        refusals.append(
            f"{agent.file} has a 'hooks' section Samt does not understand. Fix it "
            "by hand; nothing was installed."
        )
        return
    permissions = data.get("permissions", {}) if agent.name == "claude" else {}
    if not isinstance(permissions, dict) or not isinstance(permissions.get("deny", []), list):
        refusals.append(
            f"{agent.file} has a 'permissions' section Samt does not understand. Fix it "
            "by hand; nothing was installed."
        )
        return
    changed = False
    if agent.versioned and "version" not in data:
        data = {"version": 1, **data}
        changed = True
    data["hooks"] = hooks
    entries = hooks.setdefault(agent.event, [])
    ours = [entry for entry in entries if _recognised(entry, agent.flat)]
    current = agent.fields(which)
    what = "Stop hook already installed, unchanged"
    would: list[str] = []
    updated = False
    if ours:
        # An entry Samt itself wrote earlier -- the bare `samt` of the first
        # Samt, the baked interpreter of the second, or a current line for
        # another launcher -- is brought up to date on the keys Samt writes;
        # a key the user added beside them stays. A user's own wrapper
        # (`uv run samt hooks --stop-hook`) is respected, not replaced: the
        # string is theirs.
        behind = [
            hook for entry in ours for hook in _hooks_of(entry, agent.flat)
            if _written_by_samt(hook) and _behind(hook, current)
        ]
        for hook in behind:
            hook.update(current)
        if behind:
            what = "Stop hook rewritten (updated to the current command)"
            updated = True
            changed = True
    else:
        entries.append(agent.entry(which))
        what = "Stop hook installed (runs the free sync check; never a model)"
        would.append(WOULD_STOP.format(title=agent.title))
        changed = True
    if agent.name == "claude" and _deny_sealed(data, permissions):
        # The file rule for the sealed directory goes in with Claude Code's
        # Stop entry and comes out with it: one more thing of Samt's in the
        # same file, and Claude Code's permission syntax alone.
        what += ("; " if what.endswith("unchanged") else " and ") + "the file rule added"
        would.append(WOULD_FILE_RULE)
        changed = True
    artifacts.append(
        Artifact(
            path,
            before,
            _dump_settings(data) if changed else before,
            f"{agent.file}: {what}",
            would=", and ".join(
                part for part in (WOULD_REWRITE_STOP if updated else "", _joined(would, kept=before is not None)) if part
            ),
        )
    )


def sealed_rules() -> tuple[str, ...]:
    """The `permissions.deny` rules that keep Claude Code's file tools out of
    Samt's sealed directory, as Claude Code writes an absolute path: a double
    leading slash, forward slashes, and on Windows the drive as a lower-case
    first component -- `Read(//c/Users/me/AppData/Local/samt/sealed/**)`,
    `Read(//home/me/.config/samt/sealed/**)`.

    One rule, or two where the directory sits behind a symlink: the path as
    the platform rule spells it, and the one it resolves to. Claude Code's
    permissions page says a deny rule matches when either the requested path
    or the file it resolves to matches, and that a rule written through a
    symlinked directory reaches the real location only from v2.1.268 -- so
    both spellings, and the deny holds on every build whichever it compares.
    Found on 2026-10-11 by CI on macOS, where `/home` is a symlink to
    `/System/Volumes/Data/home` and a rule resolved alone named a path no
    user ever typed.

    What it is worth, said exactly: while the rule stands Claude Code will not
    read a sealed test with its file tools or with the file commands it
    recognises in a shell (`cat`, `head`, ...). It does not bind another
    harness, a script that opens the file itself, or an agent that edits this
    settings file first. A lock on the door a well-behaved agent would use.
    """
    directory = trust.config_dir() / SEALED_DIRECTORY
    rules: list[str] = []
    for form in (directory.absolute(), directory.resolve()):
        rule = _read_rule(form.as_posix())
        if rule not in rules:
            rules.append(rule)
    return tuple(rules)


def _read_rule(posix: str) -> str:
    drive, colon, rest = posix.partition(":/")
    if colon and len(drive) == 1:
        posix = f"/{drive.lower()}/{rest}"
    return f"Read(/{posix}/**)"


def _deny_sealed(data: dict, permissions: dict) -> bool:
    """Put the current rules in `permissions.deny`, in place of any older
    ones of Samt's. True when the file's content changes. Foreign entries
    keep their place and their order."""
    rules = list(sealed_rules())
    deny = permissions.get("deny", [])
    ours = [each for each in deny if _is_sealed_rule(each)]
    if ours == rules:
        return False
    permissions["deny"] = [each for each in deny if not _is_sealed_rule(each)] + rules
    data["permissions"] = permissions
    return True


def _is_sealed_rule(entry: object) -> bool:
    """Is this deny entry one Samt wrote? A current rule, or one of its
    shape -- a Read rule for a directory ending `samt/sealed` -- so a rule
    written for a config directory that has since moved is still recognised,
    updated and removed. Nothing else in `deny` is ever touched."""
    return isinstance(entry, str) and (entry in sealed_rules() or _SEALED_RULE.match(entry) is not None)


def _plan_agent_uninstall(
    agent: Agent, root: Path, artifacts: list[Artifact], skips: list[str], refusals: list[str]
) -> None:
    path = root / agent.file
    before = _read(path)
    if before is None:
        skips.append(f"no samt Stop hook in {agent.file}; nothing to remove")
        return
    data, refusal = _load_settings(before, "removed", agent.file)
    if data is None:
        refusals.append(refusal or "")
        return
    hooks = data.get("hooks")
    entries = hooks.get(agent.event) if isinstance(hooks, dict) else None
    hooked = isinstance(entries, list) and any(_recognised(entry, agent.flat) for entry in entries)
    permissions = data.get("permissions") if agent.name == "claude" else None
    deny = permissions.get("deny") if isinstance(permissions, dict) else None
    denied = isinstance(deny, list) and any(_is_sealed_rule(each) for each in deny)
    if not hooked and not denied:
        skips.append(f"no samt Stop hook in {agent.file}; nothing to remove")
        return

    if hooked:
        kept = []
        for entry in entries:
            if not _recognised(entry, agent.flat):
                kept.append(entry)
            elif not agent.flat:
                inner = [hook for hook in entry["hooks"] if not _is_ours(hook)]
                if inner:
                    kept.append({**entry, "hooks": inner})
        if kept:
            hooks[agent.event] = kept
        else:
            del hooks[agent.event]
        if not hooks:
            del data["hooks"]
    if denied:
        # Exactly Samt's rule and no other: a deny entry the user wrote stays.
        left = [each for each in deny if not _is_sealed_rule(each)]
        if left:
            permissions["deny"] = left
        else:
            del permissions["deny"]
        if not permissions:
            del data["permissions"]
    rest = {key: value for key, value in data.items() if not (agent.versioned and key == "version")}
    if not rest:
        # Nothing but our entry (and the version a new file needs): deleting
        # the file reverses install exactly.
        artifacts.append(
            Artifact(
                path,
                before,
                None,
                f"{agent.file}: removed (held nothing but Samt's entry)",
                would=WOULD_DELETE_FILE,
            )
        )
    else:
        what = "Stop hook removed" if hooked else "the file rule removed"
        if hooked and denied:
            what += " and the file rule removed"
        out = " and ".join(part for part, there in (("samt's stop hook", hooked), ("its file rule", denied)) if there)
        artifacts.append(
            Artifact(
                path, before, _dump_settings(data), f"{agent.file}: {what}", would=WOULD_TAKE_OUT.format(what=out)
            )
        )


# --- the exclude block ----------------------------------------------------------


def _exclude_split(text: str) -> tuple[str, list[str]]:
    """`text` without Samt's block, and the paths the block listed."""
    lines = text.replace("\r\n", "\n").split("\n")
    kept: list[str] = []
    listed: list[str] = []
    inside = False
    for line in lines:
        if line == EXCLUDE_BEGIN:
            inside = True
        elif inside and line == EXCLUDE_END:
            inside = False
        elif inside:
            if line.strip():
                listed.append(line.strip())
        else:
            kept.append(line)
    return "\n".join(kept), listed


def excluded(root: Path) -> tuple[str, ...]:
    """The paths Samt's block in `.git/info/exclude` lists, if any."""
    before = _read(Path(root) / EXCLUDE)
    if before is None:
        return ()
    return tuple(_exclude_split(before.decode("utf-8", errors="replace"))[1])


def _plan_exclude_install(root: Path, files: list[Path], artifacts: list[Artifact]) -> None:
    if not files or not (root / ".git").is_dir():
        return  # a plain folder has nothing to exclude: the file is just a file
    path = root / EXCLUDE
    before = _read(path)
    rest, listed = _exclude_split(before.decode("utf-8", errors="replace") if before else "")
    wanted = sorted(set(listed) | {file.as_posix() for file in files})
    block = "\n".join([EXCLUDE_BEGIN, *wanted, EXCLUDE_END]) + "\n"
    text = (rest.rstrip("\n") + "\n" if rest.strip() else "") + block
    after = text.encode("utf-8")
    names = ", ".join(wanted)
    if before == after:
        artifacts.append(Artifact(path, before, before, f"{EXCLUDE}: already keeps {names} out of git, unchanged"))
    else:
        artifacts.append(
            Artifact(
                path,
                before,
                after,
                f"{EXCLUDE}: keeps {names} out of git (personal, never committed)",
                would=_joined([WOULD_EXCLUDE.format(names=names)], kept=before is not None),
            )
        )


def _plan_exclude_uninstall(root: Path, artifacts: list[Artifact]) -> None:
    path = root / EXCLUDE
    before = _read(path)
    if before is None:
        return
    rest, listed = _exclude_split(before.decode("utf-8", errors="replace"))
    if not listed and EXCLUDE_BEGIN not in before.decode("utf-8", errors="replace"):
        return
    if rest.strip():
        artifacts.append(
            Artifact(
                path,
                before,
                (rest.rstrip("\n") + "\n").encode("utf-8"),
                f"{EXCLUDE}: samt's block removed",
                would=WOULD_TAKE_OUT.format(what="samt's block"),
            )
        )
    else:
        artifacts.append(
            Artifact(path, before, None, f"{EXCLUDE}: removed (held nothing but samt's block)", would=WOULD_DELETE_BLOCK)
        )


# --- applying -------------------------------------------------------------------


def apply(planned: Plan) -> None:
    """Write, delete and chmod what the plan says. Never called on a plan with
    refusals — the CLI exits first."""
    for artifact in planned.artifacts:
        if not artifact.changed:
            continue
        try:
            if artifact.after is None:
                artifact.path.unlink()
                continue
            artifact.path.parent.mkdir(parents=True, exist_ok=True)
            artifact.path.write_bytes(artifact.after)
            if artifact.executable:
                artifact.path.chmod(0o755)
        except OSError as exc:
            raise HooksError(f"{artifact.path} could not be written: {exc}") from None


# --- status ---------------------------------------------------------------------


def status(root: Path = Path("."), *, footer: bool = True, automatic: bool = False) -> str:
    """The bare command's stdout: one line per hook naming the samt it would
    run and whether it is the one printing, one per agent, and how to change
    it -- the commands to type, left out (`footer`) where the window's rows
    start them instead. `automatic`: the project's setup answer is
    Automatic, so an installed stop hook's row says the closed loop
    -- told by `cli.py`; this module never
    reads the mode."""
    root = Path(root)
    rows: list[tuple[str, str]] = []
    raw = _read(root / PRE_COMMIT)
    pre: Baked | None = None
    if raw is None:
        git = "not installed"
    elif not _ours(raw):
        git = "foreign: a pre-commit samt did not write"
    else:
        text = raw.decode("utf-8", errors="replace")
        pre = baked_in(text)
        if pre is None:
            git = OLDER_SCRIPT if _PYTHON_LINE.search(text) is None else OLDER_INTERPRETER.format(hook="script")
        else:
            git = f"installed; {runs(pre)}: the free state check, a model only in Automatic mode"
    rows.append(("git pre-commit", f"{git} at {PRE_COMMIT}"))

    listed = excluded(root)
    for agent in AGENTS:
        rows.append((f"{agent.name} stop hook", _agent_status(agent, root, pre, listed, automatic=automatic)))

    data, refusal = _load_settings(_read(root / SETTINGS), "read")
    deny = data.get("permissions", {}).get("deny", []) if refusal is None and isinstance(data.get("permissions", {}), dict) else []
    sealed = "installed" if isinstance(deny, list) and all(rule in deny for rule in sealed_rules()) else "not installed"
    rows.append((FILE_RULE, f"{sealed} at {SETTINGS} ({FILE_RULE_WORDS})"))

    # One row per hook, its words wrapped to the width under the label's
    # column (docs/boundaries/screens.md, rule 10; decided 2026-10-25 over
    # rows printed as they were, which reached 130 columns).
    lines: list[str] = []
    for label, words in rows:
        # A backtick-quoted command is one word: it is typed whole, so it is read whole.
        whole = _QUOTED.sub(lambda quoted: quoted.group(0).replace(" ", "\x00"), words)
        wrapped = screen.wrap(whole, indent=" " * STATUS_COLUMN, first=f"{label} ".ljust(STATUS_COLUMN))
        lines.extend(line.replace("\x00", " ") for line in wrapped)
    if footer:
        lines += ["", screen.Section("To change", TO_CHANGE).render()]
    lines.append("")
    return "\n".join(lines)


STATUS_COLUMN = 18
"""Where a status row's words start: the widest label and a space."""

_QUOTED = re.compile(r"`[^`]*`")

FILE_RULE = "claude file rule"
"""The status row of the `permissions.deny` rules `sealed_rules` writes: a
Claude Code file rule, said in the user's words (rule 8 of
docs/boundaries/screens.md; "sealed read rule" until 2026-10-25)."""

FILE_RULE_WORDS = "keeps Claude Code's file tools out of samt's sealed tests"
"""What the file rule does, said exactly as `sealed_rules` says it is worth:
no more than a lock on the door a well-behaved Claude Code would use."""

WOULD_PRE_COMMIT = "new: the free state check before each commit; a model only in Automatic mode"
WOULD_REWRITE_PRE_COMMIT = "samt's script brought up to date"
WOULD_DELETE_PRE_COMMIT = "deleted: samt wrote it"
WOULD_STOP = "a stop hook, the free sync check when {title} says its work is done"
WOULD_REWRITE_STOP = "samt's stop hook brought up to date"
WOULD_FILE_RULE = f"the file rule, which {FILE_RULE_WORDS}"
WOULD_EXCLUDE = "samt's block, which keeps {names} out of git"
WOULD_DELETE_FILE = "deleted: it holds nothing but samt's entry"
WOULD_DELETE_BLOCK = "deleted: it holds nothing but samt's block"
WOULD_TAKE_OUT = "{what} taken out; the rest of the file stays as it is"
"""`Artifact.would`: what an install or a removal does to each file, said
before anything is written -- the window's list above `Install these?` and
`Remove these?`. The notes say what was done; these say what will be."""


def _joined(parts: Sequence[str], kept: bool) -> str:
    """An agent's file or the exclude file as the list says it: what it
    gains, after `adds` where the file is there and `new:` where it is not.
    Empty when nothing changes."""
    if not parts:
        return ""
    words = ", and ".join(parts)
    return f"adds {words}" if kept else f"new: {words}"

TO_CHANGE: tuple[str, ...] = (
    "`samt hooks --install` writes the pre-commit and a stop hook per agent here",
    "`samt hooks --install --agent NAME` writes one agent's, found here or not",
    "`samt hooks --uninstall` removes only what samt wrote",
)
"""The status's footer, one command a line under its title (step 8 of
the plan)."""


LOOP_WORDS = (
    "in automatic mode it checks after a turn that changed files, runs the agents within the budget "
    f"and sends back what they find, {LOOP_ROUNDS} rounds at most"
)
"""An installed stop hook's last words in Automatic mode."""


def _agent_status(agent: Agent, root: Path, pre: Baked | None, listed: tuple[str, ...], *, automatic: bool = False) -> str:
    path = root / agent.file
    raw = _read(path)
    if raw is None:
        if at_home(agent, home(), os.environ) or (root / agent.project_dir).is_dir():
            adds = screen.door("samt hooks --install", terminal="`samt hooks --install` adds it", window="the install on this tab adds it")
            return f"not installed at {agent.file} ({adds})"
        return f"not installed ({agent.absent()}; `samt hooks --install --agent {agent.name}` adds it)"
    data, refusal = _load_settings(raw, "read", agent.file)
    if refusal is not None:
        return f"unreadable: {agent.file} is not valid JSON"
    hooks = data.get("hooks", {})
    entries = hooks.get(agent.event, []) if isinstance(hooks, dict) else []
    mine = [
        hook
        for entry in (entries if isinstance(entries, list) else [])
        if _recognised(entry, agent.flat)
        for hook in _hooks_of(entry, agent.flat)
        if _is_ours(hook)
    ]
    tail = f" at {agent.file}"
    if agent.excluded:
        tail += f" ({'excluded from git; ' if agent.file.as_posix() in listed else ''}{agent.note})"
    elif agent.note:
        tail += f" ({agent.note})"
    if agent.name == "codex" and _toml_hooks(root):
        tail += "; .codex/config.toml has a [hooks] table samt does not read"
    if not mine:
        return f"not installed{tail}"
    commands = [str(hook.get(key)) for hook in mine for key in ("command", "bash") if key in hook]
    if any(command == STOP_COMMAND for command in commands):
        return OLDER_ENTRY + tail
    if any(_STOP_PYTHON.search(command) for command in commands):
        return OLDER_INTERPRETER.format(hook="entry") + tail
    carried = [baked_in(command) for command in commands]
    if not carried or any(which is None for which in carried):
        return f"installed; a wrapper you wrote (runs the free sync check){tail}"
    words = "runs the same" if pre is not None and carried[0] == pre else runs(carried[0])
    if automatic:
        return f"installed; {words}{tail}; {LOOP_WORDS}"
    return f"installed; {words} (the free sync check; never a model){tail}"


def stop_hook_installed(root: Path = Path(".")) -> bool:
    """Is a stop hook of Samt's in any agent's project file here? What `samt
    next` says before its question about where an approved instruction goes.
    A lookup over the same files the status reads; never raises."""
    root = Path(root)
    for agent in AGENTS:
        try:
            raw = _read(root / agent.file)
            if raw is None:
                continue
            data, refusal = _load_settings(raw, "read", agent.file)
            if refusal is not None or data is None:
                continue
            hooks = data.get("hooks", {})
            entries = hooks.get(agent.event, []) if isinstance(hooks, dict) else []
            if any(
                _is_ours(hook)
                for entry in (entries if isinstance(entries, list) else [])
                if _recognised(entry, agent.flat)
                for hook in _hooks_of(entry, agent.flat)
            ):
                return True
        except Exception:
            continue
    return False


_TOML_HOOKS = re.compile(r"(?m)^\s*\[hooks\]")


def _toml_hooks(root: Path) -> bool:
    """Does `.codex/config.toml` carry a `[hooks]` table? Named, never read:
    Samt writes JSON it can round-trip."""
    raw = _read(root / ".codex" / "config.toml")
    return raw is not None and _TOML_HOOKS.search(raw.decode("utf-8", errors="replace")) is not None


OLDER_SCRIPT = "an older script that calls a bare `samt`, which may not resolve; `samt hooks --install` updates it"
OLDER_ENTRY = "an older entry that calls a bare `samt`, which may not resolve; `samt hooks --install` updates it"
OLDER_INTERPRETER = (
    "an older {hook} that bakes the Python it was installed from, which breaks on an "
    "upgrade; `samt hooks --install` updates it"
)


def runs(which: Baked) -> str:
    """The status words for a hook carrying `which`: what it would run from
    here, and whether that is the samt printing this. A `samt` on PATH under
    a cache is not counted: `uvx` puts its own environment's launcher on the
    PATH of the samt it runs, and of nothing else -- git and the agents
    never see it, so the hook falls through to uvx (found by the package
    job's first run, 2026-11-28)."""
    on_path = programs.find("samt")
    if on_path is not None and ephemeral(on_path):
        on_path = None
    found = resolve(which, on_path, programs.find("uvx") is not None)
    if found.kind == "none":
        return f"BROKEN: nothing to run -- tried {which.tried}; `samt hooks --install` rewrites it"
    if found.kind == "uvx":
        return f"runs {found.command}"
    where = Path(found.command or "")
    mine = launcher()
    same = mine is not None and where.exists() and Path(mine).exists() and where.resolve() == Path(mine).resolve()
    verdict = "this samt" if same else "NOT the samt printing this; `samt hooks --install` rewrites it"
    if found.kind == "path":
        return f"runs samt on PATH, {where.as_posix()} ({verdict})"
    return f"runs {where.as_posix()} ({verdict})"


# --- the Stop hook itself -------------------------------------------------------


BLOCK_REASON = (
    f"{PROJECT_STATE}: the part samt keeps is behind the disk; run `samt sync --write`, "
    "review the change, and update the Done section before stopping"
)
"""What the agent is told when its turn ends with the state behind the disk:
the same situation `samt .` warns about, in the same words (`sync.STALE`,
the plan step 3), plus what to do before stopping."""

STOP_ANSWER_KEYS = frozenset({"decision", "reason", "systemMessage"})
"""The fields a stop-hook answer may carry: `decision` and `reason`
documented, under those names, by Claude Code, Codex CLI, Gemini CLI and
GitHub Copilot CLI alike, and `systemMessage` -- the line for the user
beside a round of the closed loop (item 4 of the plan) --
by the first three (the sources are in docs/boundaries/hooks.md). A test
pins every answer to this set, and Copilot's to `COPILOT_ANSWER_KEYS`."""

COPILOT_ANSWER_KEYS = frozenset({"decision", "reason"})
"""Copilot CLI documents no `systemMessage`: its line for the user goes to
stderr. A payload carrying `sessionId` (Copilot's spelling; the other three
send `session_id`) is Copilot's, whichever entry it ran."""


def project_root(cwd: object, fallback: Path) -> Path:
    """Where the stop hook looks: from the payload's `cwd` upward to the
    nearest directory holding PROJECT_STATE.md, else that cwd itself (where
    `stale()` is False and the hook is silent); `fallback` when the payload
    names no cwd. A lookup, never a judgment -- all four agents send `cwd`,
    and Codex says it may be a subdirectory of the project."""
    if not isinstance(cwd, str) or not cwd:
        return Path(fallback)
    start = Path(cwd)
    for candidate in (start, *start.parents):
        if (candidate / PROJECT_STATE).is_file():
            return candidate
    return start


@dataclass(frozen=True)
class RoundOutcome:
    """What one round of the closed loop came to, from `cli.py`'s `run`: no
    verdict of its own -- the report is the check's, the findings the
    agents' store holds, the money the ledger's."""

    ran: bool
    """False: no file changed since the newest check on record, so nothing
    ran and nothing was spent."""

    at: str = ""
    """The check's instant, UTC, as history stores it."""

    report: object = None
    """The check's `Report`; None when the check did not run."""

    agents: str = loop.AGENTS_SKIPPED
    """`loop.AGENTS_RAN`, `AGENTS_BUDGET`, `AGENTS_STOPPED`, `AGENTS_TIME`,
    `AGENTS_SKIPPED` or `CHECK_BUDGET`."""

    stopped: str = ""
    """With `AGENTS_STOPPED`, what the budget skipped (`loop.stopped_words`)."""

    spend: loop.Spend | None = None


@dataclass(frozen=True)
class Loop:
    """The closed loop's two doors, handed in by `cli.py`, which decides mode
    and budget from the trust file outside the repo -- this module never
    reads the mode and imports no model. `gate(root)`: Automatic, not
    paused, the destination as confirmed (`ledger.permit` off a terminal).
    `run(root, deadline)`: one round -- the check, then the agents within
    the budget and before `deadline` (`time.time()` seconds). `spend(root)`:
    today's figures for `loop.after_line`. `newest(root)`: the newest report on
    record, for what `loop.after_line` names as still open -- read by `cli.py`, the one module that
    opens the history (the history boundary)."""

    gate: Callable[[Path], bool]
    run: Callable[[Path, float], RoundOutcome]
    spend: Callable[[Path], loop.Spend | None] = lambda root: None
    newest: Callable[[Path], object] = lambda root: None


def stop_hook_check(root: Path, stdin_text: str, *, closed: Loop | None = None, err: Callable[[str], None] | None = None) -> tuple[int, str | None]:
    """The installed stop hook, for every agent: (exit code, stdout JSON or None).

    One answer shape fits all four agents: exit 0 and, to block the stop,
    `{"decision":"block","reason":"..."}` on stdout -- Claude Code, Codex and
    Copilot spell it so, and Gemini CLI takes `block` as the alias of its
    `deny`. Nothing else ever goes to stdout (Codex and Gemini both refuse
    plain text there), and the exit code is always 0: a non-zero exit is a
    hook failure to some of them and a block to others, and the one thing the
    check must never do is block by accident. `stop_hook_active` is the agent
    saying this hook already blocked once this turn, spelled the same by all
    four -- answering nothing is the loop guard.

    The root is `project_root` of the payload's `cwd`. `stale()` rather than
    `samt sync`'s exit code, on purpose: sync exits 1 for a project with no
    derived block yet, which at commit time is a decent onboarding nudge but
    at every agent turn would be a nag on projects that never opted in.
    `stale()` is False without a block. And every failure -- garbage stdin,
    unreadable files, a bug in Samt -- allows the stop: a broken check must
    never hold the agent hostage.

    The same answer carries the agents' findings (step 4b of
    the plan, 2026-10-18): after the sync reason, when there is
    one, the "check this" text `findings.delivery_reason` writes for what
    `findings.deliverable` chose from the newest stored `samt agents` run --
    only a complete run, only when its (specialists, judge) pair cleared the
    agents' measure, only findings on the goal as it is now, and each once
    (`findings.ROUNDS`), the count written back to the store before the
    answer goes out, so a count that cannot be kept delivers nothing. The
    block is the one documented way to put text in front of the agent before
    it stops, and it is given only when `stop_hook_active` is false: one
    continuation carrying information, after which the agent may stop. The
    hook calls no model and spends nothing here either: it reads what a run
    the user typed stored. Any failure in this half is silence for this half.

    And, since 2026-10-19 (the plan), between the two: the first
    pending instruction the user approved at `samt next`, once, after the
    change check (`_instruction`) -- the sync reason first, then the
    instruction, then the findings, blank lines between.

    And, since 2026-11-17 (item 4 of the plan), `closed`:
    the closed loop, which `cli.py` hands in. Where its gate says yes
    (Automatic, not paused, the destination confirmed), `_loop_stop`
    answers instead -- a round after a turn that changed files, up to
    `loop.LOOP_ROUNDS` a task -- and every failure in it falls back to the
    answer below, as it would have been. `err` is where Copilot's line for
    the user goes (stderr).
    """
    try:
        payload = json.loads(stdin_text)
    except ValueError:
        return 0, None
    if not isinstance(payload, dict):
        return 0, None
    where = project_root(payload.get("cwd"), Path(root))
    if closed is not None:
        try:
            on = closed.gate(where)
        except Exception:
            on = False
        if on:
            try:
                return _loop_stop(where, payload, stdin_text, closed, err or (lambda line: None))
            except Exception:
                pass
    if payload.get("stop_hook_active"):
        return 0, None
    return 0, _answer(_today_parts(where), None, payload)


def _today_parts(where: Path) -> list[str]:
    """Today's three parts, in today's order: the sync reason, an approved
    instruction, the agents' findings -- each failure silence for its part."""
    reasons: list[str] = []
    try:
        if stale(where):
            reasons.append(BLOCK_REASON)
    except Exception:
        pass
    try:
        instruction = _instruction(where)
    except Exception:
        instruction = None
    if instruction is not None:
        reasons.append(instruction)
    try:
        delivered = _delivery(where)
    except Exception:
        delivered = None
    if delivered is not None:
        reasons.append(delivered)
    return reasons


def _copilot(payload: dict) -> bool:
    return "sessionId" in payload


def _answer(reasons: Sequence[str], line: str | None, payload: dict, err: Callable[[str], None] | None = None) -> str | None:
    """The stdout JSON: a block with the reasons when there are any, the
    user's line as `systemMessage` where the dialect documents one -- on
    Copilot to `err` instead -- or None for silence."""
    answer: dict[str, str] = {}
    if reasons:
        answer = {"decision": "block", "reason": "\n\n".join(reasons)}
    if line is not None:
        if _copilot(payload):
            if err is not None:
                err(line)
        else:
            answer["systemMessage"] = line
    return json.dumps(answer, separators=(",", ":")) if answer else None


def _loop_stop(where: Path, payload: dict, stdin_text: str, closed: Loop, err: Callable[[str], None]) -> tuple[int, str | None]:
    """One stop in Automatic mode (item 4 of the plan).

    Under the session's lock, so the second run of one stop waits and says
    nothing. `stop_hook_active` false is round 1 of a new task, true the next
    round. Past `LOOP_ROUNDS` the agent may stop, said on the user's line
    (L3), and the count clears. Otherwise the round runs (`closed.run`): no
    file changed since the newest check is no round -- today's answer, the
    count cleared; a round with something to hand back blocks, the count
    written first (a count that cannot be written raises, and the caller
    falls back to today's answer); a round with nothing lets the agent stop
    with `loop.user_line`'s second line and clears the count."""
    session = str(payload.get("session_id") or payload.get("sessionId") or "")
    active = bool(payload.get("stop_hook_active"))
    stop = loop.stop_of(stdin_text)
    started = time.time()
    with loop.locked(where, session) as lock:
        if not lock.held:
            return 0, None
        count = loop.read(where, session)
        if loop.second_run(count, stop, lock.waited):
            return 0, None
        done = count.rounds if (active and count is not None) else 0
        if done >= LOOP_ROUNDS:
            loop.write(where, session, 0, stop=stop)
            opened = loop.still_open(closed.newest(where))  # type: ignore[arg-type]
            return 0, _answer([], loop.after_line(opened, closed.spend(where)), payload, err)
        outcome = closed.run(where, started + loop.LOOP_DEADLINE)
        if not outcome.ran:
            loop.write(where, session, 0, stop=stop)
            if active:
                return 0, None
            return 0, _answer(_today_parts(where), None, payload, err)
        if outcome.agents == loop.CHECK_BUDGET:
            # The check's own call did not fit: nothing ran, and today's
            # answer goes as it would have, with the line that says why.
            loop.write(where, session, 0, stop=stop)
            line = loop.user_line(done + 1, outcome.agents, outcome.spend or loop.Spend(0.0, 0.0, None), sent=False)
            return 0, _answer([] if active else _today_parts(where), line, payload, err)
        number = done + 1
        report_parts = loop.report_parts(outcome.report)  # type: ignore[arg-type]
        reasons: list[str] = []
        try:
            if stale(where):
                reasons.append(BLOCK_REASON)
        except Exception:
            pass
        reasons.extend(report_parts)
        # The count before anything that is delivered once: a count that
        # cannot be kept must not let the loop run on.
        loop.write(where, session, number, stop=stop)
        try:
            instruction = _instruction(where)
        except Exception:
            instruction = None
        if instruction is not None:
            reasons.append(instruction)
        try:
            delivered = _delivery(where)
        except Exception:
            delivered = None
        if delivered is not None:
            reasons.append(delivered)
        spend = outcome.spend or loop.Spend(0.0, 0.0, None)
        if not reasons:
            loop.write(where, session, 0, stop=stop)
            line = loop.user_line(number, outcome.agents, spend, sent=False, stopped=outcome.stopped)
            return 0, _answer([], line, payload, err)
        header = loop.HEADER.format(round=number, rounds=LOOP_ROUNDS, when=loop.when(outcome.at or loop.now_at()))
        line = loop.user_line(number, outcome.agents, spend, sent=True, stopped=outcome.stopped)
        return 0, _answer([header, *reasons], line, payload, err)


def _delivery(root: Path) -> str | None:
    """The findings' half of the stop hook's answer, or None: the newest
    stored run, the pair's standing read as `samt agents` reads it, the goal
    as the loader reads it now, the choice `findings.deliverable` makes, the
    count written back, then the words. Raises on anything it cannot read or
    write; the caller takes that as silence."""
    found = findings.newest(root)
    if found is None:
        return None
    path, result = found
    if not result.complete:
        return None
    cleared = measure.pair_standing_of(result.specialists, result.judge).word == measure.CLEARED
    if not cleared:
        return None
    chosen = findings.deliverable(result, load(root), cleared=cleared)
    if not chosen:
        return None
    findings.mark_delivered(root, path, result, [index for index, _, _ in chosen])
    return findings.delivery_reason(result, chosen)


def _instruction(root: Path) -> str | None:
    """The instruction's part of the stop hook's answer, or None (the twelfth
    rule of docs/boundaries/hooks.md; the plan, built 2026-10-19):
    the first `pending` instruction in the store's order -- the order the
    user approved them in -- whose facts still stand. The change check first
    (`instructions.drifted`: the bound files re-stamped by the record's own
    rule and compared with the stamps at approval, the criterion's goal
    version re-read); one that moved is marked `cancelled` with the reason,
    written to the store before anything else, and the next is tried. The
    one delivered is marked `delivered` and sealed before the answer goes
    out -- a state that cannot be written delivers nothing -- and once
    (`instructions.ROUNDS`). Raises on anything it cannot read or write; the
    caller takes that as silence. Calls no model, spends nothing."""
    waiting = instructions.pending(root)
    if not waiting:
        return None
    inputs = load(root)
    snapshot = take(root)
    listing = [entry.path for entry in snapshot.files]
    shelf = shelf_of(root, snapshot)
    digests: dict[str, str | None] = {}

    def digest_of(path: str) -> str | None:
        if path not in digests:
            found = digest_listed(shelf, path)
            digests[path] = found[0] if found else None
        return digests[path]

    now = instructions.now_at()
    casefold = casefolds(root)
    for path, instruction in waiting:
        why = instructions.drifted(instruction, listing, digest_of, inputs, casefold=casefold, at=now)
        if why is not None:
            instructions.mark(root, path, instruction, state="cancelled", at=now, reason=why)
            continue
        marked = instructions.mark(root, path, instruction, state="delivered", at=now)
        return instructions.delivery_words(marked)
    return None


# --- shared ---------------------------------------------------------------------


def _read(path: Path) -> bytes | None:
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise HooksError(f"{path} could not be read: {exc}") from None
