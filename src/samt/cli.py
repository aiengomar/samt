"""The one command: point Samt at a project, get the report.

`samt [ROOT] [--json] [--run-tests] [--timeout N]` runs the pipeline in
order — load the two input files, snapshot the disk, ask the model for claims,
verify them, fold the verdicts into a report, print it — and exits with a code
a hook can act on:

    0  a report was produced and nothing was CONTRADICTED
    1  a report was produced and at least one claim was CONTRADICTED
    2  no report could be produced: a missing input file, an unwalkable root,
       no credentials, a provider failure, or a bug in Samt itself

Stdout carries the report and nothing else, so a `--json` consumer either gets
a whole document or nothing. Every message goes to stderr, prefixed `samt:`.

`samt [ROOT] --deep` is the same run with one difference: for the criteria
code cannot check from the goal's own words, the one proposing call is
replaced by an investigation (`deep.py`) -- an agent that may read the
project's files, within a stated budget, before it proposes. Typed only: no
setup answer, environment variable or file in the project turns it on. The
verdicts are the verifier's, as always (docs/boundaries/investigation.md).

`samt mcp [ROOT] [--run-tests] [--timeout N]` serves the same pipeline to an
MCP client over stdio (see `server.py`). It is dispatched here by name before
Typer sees the arguments, because `samt [ROOT]` and `samt mcp` cannot share
one Click group — an optional positional would swallow the word `mcp` — and
`samt .` must keep working exactly as it does. A project directory literally
named `mcp` is reached as `samt ./mcp`.

`samt` with no argument at all, at a terminal -- stdin and stdout both one,
`setup.interactive()` -- opens the window on the current directory, as `samt
watch` with no argument does: Home, no model called. Anything else is the
report as before: any argument, or bare `samt` off a terminal (a pipe, `samt >
out.txt`, CI, a hook, a coding agent's shell), so a script that runs bare
`samt` sees no change.

`samt sync [ROOT] [--write]` writes the state file, and it writes that one
file: the fenced block of PROJECT_STATE.md that `sync.py` derives (the
installed pre-commit writes the same block, in the working file and the
staged copy, when it is behind; docs/boundaries/hooks.md). Without `--write` it prints the diff and exits 1 if there
is one, like `git diff --exit-code`; with it, it writes and exits 0.
Dispatched by name like `mcp`, for the same reason. It calls no model and
needs no key. `samt .` never writes the state file; it re-derives the block in
memory and warns on stderr when the file's copy is behind. (A `--report` flag
once derived a second block, a phase pointer; it was retired with the consent
boundary, and `--write` removes a block it left behind.)

`samt setup [ROOT] [--mode M] [--run-tests|--no-run-tests] [--hooks|--no-hooks]
[--limit USD] [--show]` records, once per project and outside it, how much
Samt may do on its own: the mode (manual, balanced, automatic), a standing
yes to `--run-tests`, whether the hooks are installed, and the daily spend
limit Automatic needs (see docs/boundaries/consent.md, `setup.py` and
`trust.py`). At a terminal it asks; without one nothing is asked and a flag
may only lower an answer -- raising anything needs a terminal, so an agent
cannot grant itself a budget from its shell. `samt pause [ROOT|--all]` stops
everything automatic until `samt resume`, which needs a terminal for the
same reason; both are flags in the same file, read before every automatic
action. A folder never set up is manual.

`samt history [ROOT] [--criterion P.C] [--json]` shows what earlier runs
found: one line per run, when each CONTRADICTED first appeared, and one
criterion's timeline (see `history.py`). Dispatched by name like `mcp`. The
entries it reads are appended by `samt .` and by a full run in `samt watch`,
under `.samt/history/`; nothing else writes them, nothing in the pipeline
reads them, and the command calls no model. Its exit code is 0 or 2 and never
1: an old verdict must not be able to fail a build today.

`samt doctor [ROOT] [--offline] [--json] [--verbose]` says whether Samt can run here
before a real run pays to find out (see `doctor.py`): where the key comes
from and never the key, whether it works, whether the resolved model accepts
a forced strict tool call, what that cost, whether the two input files parse
and how many criteria need --run-tests, which files the outline can read.
Dispatched by name like `mcp`. One model call by default — a fixed probe with
no project content, priced on the line before it — and `--offline` skips it.
It writes nothing and records nothing (it goes through neither `full_run` nor
`record`), and its exit code speaks about Samt's environment, never the
project: 1 is a failed check, 2 is a doctor that could not run.

`samt init [ROOT] [--write]` scaffolds the two input files for a project that
has neither (see `init.py`). Dispatched by name like `mcp`. The state half is
`samt sync --write` on a missing file — five empty sections and the derived
block, planned and written by `sync.py`, Done empty — and the goal half is one
phase marked TODO plus, when a root manifest names one, the project's test
command as a criterion. No model, no key. A file that exists is left byte for
byte; without `--write` the files are printed and nothing is written. Once the
files exist, `--write` at a terminal offers to run `samt setup` right there
(Enter is yes), so a new user types two commands: `samt init --write`, then
`samt watch`. Off a terminal it only says what to type.

`samt hooks [ROOT] [--install|--uninstall] [--agent NAME]` writes the only
files Samt touches inside a project besides the state file and its own
`.samt/` — a git pre-commit script, a stop-hook entry in the project file of
each coding agent found here (Claude Code, Codex CLI, Gemini CLI, GitHub
Copilot CLI; `hooks.AGENTS`), and a marked block in `.git/info/exclude` for
the two of those files the agent does not keep personal — and only when one
of those flags is typed (or `samt setup` is told to). Bare, it prints what is
installed and writes nothing. What it installs warns or blocks, the
pre-commit alone also writes samt's part of the state file and stages it,
and nothing it installs calls a model unless the project is in
Automatic mode (see hooks.py and docs/boundaries/hooks.md). `--stop-hook` is
the installed stop hook's command itself, and `--pre-commit` the installed
pre-commit's.

`samt watch [ROOT] [--run-tests] [--timeout N] [--run]` keeps the same report
on a full screen and current as the project changes (see `watch.py`).
Dispatched by name like `mcp`. A file change refreshes what code can refresh
for free — the inputs, the disk, and the verifier's look at the last proposal
(`recheck`) — and the model is called only on the `r` key or, once, `--run`.
The only thing it writes is the history entry a full run leaves behind.

This module, `server.py` and `watch.py` are the three allowed to see every
stage. The stages keep their own boundaries — the verifier still cannot reach
the model, the proposer still cannot reach the disk — and this file adds no
logic of its own: `full_run` orders the calls, once, for every entry point,
`recheck` re-orders the tail of them without the model, and `run` translates
outcomes into exit codes.

`--run-tests` is the one switch that lets Samt execute anything, and the two
commands here are the only places it is read — always from the command line,
never from a tool argument, an environment variable or a file in the project.
It reaches three stages as three plain arguments: the proposer is told
commands may run (and prunes them otherwise), the verifier is handed a
`CommandRunner` (and has none otherwise), the report is told how to label
command criteria. See docs/boundaries/commands.md. That includes
`ROOT/.env`, which is read before anything needs a credential: it may set the
names in `env.ALLOWED` -- a key per provider, the model, the provider, a local
server's address -- and nothing else, so it can spare the user an `export`
without gaining a say in what Samt runs.
"""

import json
import math
import os
import re
import shutil
import sys
import tempfile
import traceback
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, Any, Literal, TextIO

import typer

from samt import agents as agents_module
from samt import baseline
from samt import programs
from samt import findings
from samt import instructions as instructions_module
from samt import lane as lane_module
from samt import trust as trust_module
from samt import report as report_module
from samt import proposer as proposer_module
from samt.providers import Selection
from samt import bearing
from samt import languages
from samt import deep as deep_module
from samt import vault
from samt import doctor
from samt import history
from samt import ledger
from samt import measure as measure_module
from samt import providers
from samt import replica
from samt import keystore
from samt import screen
from samt.env import ENV_FILE
from samt.env import apply as _apply_env
from samt.env import origin as env_origin
from samt import hooks as hooks_module
from samt import loop as loop_module
from samt.hooks import AGENTS as HOOK_AGENTS
from samt.hooks import NO_AGENT
from samt.hooks import HooksError, plan_install, plan_uninstall, pre_commit_check, stop_hook_check
from samt.hooks import Plan as HooksPlan
from samt.hooks import detect as detect_agents
from samt.hooks import home as hooks_home
from samt.hooks import apply as apply_hooks
from samt.hooks import detect as detect_agents
from samt.hooks import home as agents_home
from samt.hooks import status as hooks_status
from samt.hooks import stop_hook_installed
from samt import draft as draft_module
from samt import seal as seal_module
from samt.draft import DraftError
from samt import notes as notes_module
from samt import init as init_module
from samt.init import LINKED as INIT_LINKED
from samt.init import InitError, detect_runner, is_scaffold, linked
from samt.init import plan as plan_init
from samt.init import write as write_init
from samt import setup as setup_module
from samt.setup import Answers, SetupError, read_line, timeout_for
from samt.setup import apply as apply_setup
from samt.setup import render as render_setup
from samt.setup import resolve as resolve_setup
from samt.trust import MODES, Consent, Destination, Price, TrustError
from samt.trust import load as load_trust
from samt.trust import key as trust_key
from samt.trust import unconfirmed as trust_unconfirmed
from samt.trust import pause as pause_trust
from samt.trust import resume as resume_trust
from samt.loader import FINAL_RESULT, PROJECT_STATE, LoaderError, casefolds, load, parse_final_result, parse_principles, parse_project_state, read_input, unwritable
from pydantic import ValidationError

from samt.models import (
    SEALED_STATEMENT,
    TIMEOUT_HINT,
    Claim,
    ClaimResult,
    ContainsEvidence,
    CriterionReport,
    FileExistsEvidence,
    Finding,
    Inputs,
    LaneView,
    Probed,
    Report,
    SealedTestEvidence,
    Snapshot,
    TestPassesEvidence,
    Verdict,
    anchors_of,
    argv_paths,
    command_shaped,
    named_paths,
    placeholder,
    quoted_commands,
    quoted_files,
    refused_commands,
    same_tail,
    symbol_anchors,
    timeout_words,
)
from samt.proposer import (
    RUN_OFF,
    UNNAMED,
    Proposed,
    ProposerError,
    Recording,
    Resolution,
    TimedOut,
    Replaying,
    askable,
    build_request,
    bind,
    cost_of,
    credential,
    expected_keys,
    forget_listings,
    has_key,
    listed_price,
    nothing_to_check,
    output_cap,
    propose,
    listing_once,
    missing_key,
    pick,
    probe_request,
    PROBE_MAX_TOKENS,
    refused_key,
    request_tokens,
    no_model,
    resolution,
    resolve_model,
    retries_of,
    selected,
    statement_of,
    usage_of,
)
from samt.report import build, render_json, render_text
from samt.snapshot import Stamp, SnapshotError, changed, fingerprint, render, take
from samt import sync as sync_module
from samt.sync import KEPT, RETIRED, SKELETON, STALE, SyncError, stale
from samt.sync import plan as plan_sync
from samt.sync import write as write_sync
from samt.views import Agents as HomeAgents
from samt.views import NO_HISTORY, KeptInstruction, Named, NextStore, Opinion, Runs, StepFacts
from samt.views import Recorded as RecordedRun
from samt.verifier import (
    COMMAND_TIMEOUT,
    STARTED_AT,
    CommandRunner,
    discount,
    evidence_paths,
    lapse,
    run_command,
    run_with_retry,
    settle,
    verify,
)
from samt.verifier import Run as CommandRun


emit = screen.emit
"""Every line this module prints goes through it (`screen.emit`)."""


EXIT_OK = 0
EXIT_CONTRADICTED = 1
EXIT_NO_REPORT = 2
EXIT_WOULD_CHANGE = 1
"""`samt sync` without --write: the file is behind the disk. The same number
as CONTRADICTED on purpose — for a hook, both mean "the state file is wrong"."""

# `add_completion=False`: one command, two inputs, nothing else — no
# `--install-completion` options. `pretty_exceptions_show_locals=False`: Typer
# would otherwise print local variables on a crash, and the proposer's locals
# include the SDK client that holds the API key.
app = typer.Typer(add_completion=False, pretty_exceptions_show_locals=False)

# The inputs `samt` and `samt mcp` share, defined once so the two commands
# cannot drift: same help, same bounds, same default.
RootArgument = Annotated[
    Path,
    typer.Argument(
        help="Project directory holding FINAL_RESULT.md and PROJECT_STATE.md.",
        show_default="current directory",
    ),
]
RunTestsOption = Annotated[
    bool,
    typer.Option(
        "--run-tests",
        help=(
            "Run the test commands FINAL_RESULT.md names (pytest, npm test, "
            "cargo test, ...) inside ROOT, so criteria like '`pytest tests/` "
            "passes' can be met. Off by default: running a project's tests "
            "runs its code, so pass this only for a project you trust as much "
            "as if you typed the command yourself."
        ),
    ),
]
TimeoutOption = Annotated[
    float | None,
    typer.Option(
        "--timeout",
        min=1,
        show_default="the answer `samt setup` recorded for ROOT, else 120",
        help=(
            "Seconds each command may take under --run-tests before its whole "
            "process tree is killed, for this run. Worst case wall time is one "
            "timeout per distinct command. `samt setup --timeout` remembers one "
            "for the project."
        ),
    ),
]


DeepOption = Annotated[
    bool,
    typer.Option(
        "--deep",
        help=(
            "For the criteria samt cannot check from the goal's own words, "
            "let one agent read the project before it proposes: up to 5 model "
            "calls and 20 file reads instead of 1 call. File text leaves this "
            "machine for the model's provider, and can include secrets written "
            "into source code -- .env files, files named as keys or credentials, "
            "and files git ignores are withheld. "
            "Every verdict is still decided by code."
        ),
    ),
]

ObserveOption = Annotated[
    bool | None,
    typer.Option(
        "--observe/--no-observe",
        help=(
            "With --deep: let the investigator also hand you up to 3 observations "
            "-- its opinions on where the project looks like it is drifting from "
            "what the goal says, each citing a line it read. Shown after the "
            "result, apart from the report and never in it: no verdict, tag, count or "
            "exit code depends on one, and --json is unchanged. Without either "
            "flag, on by default only for a model whose recorded runs clear the "
            "measured bar; the price lines before the first call say which case "
            "this run is."
        ),
    ),
]

DetailsOption = Annotated[
    bool,
    typer.Option(
        "--details",
        help=(
            "Print the lines the default screen folds away: per-round lines, "
            "diffs and derivations. Nothing a rule names -- a verdict, a warning, "
            "a finding, a refusal, the price before a call -- is ever behind it."
        ),
    ),
]
"""The one flag of the plan, rule 4 (decided 2026-10-21), on
`samt .`, `samt agents`, `samt next`, `samt measure`, `samt init` and
`samt sync`. A command's screen reads it once that screen is converted
(docs/boundaries/screens.md); until then the flag folds nothing there.
On `samt .` (step 5, 2026-10-24) it shows the probe line, the
investigator's rounds and the record of work's lines."""

OBSERVE_NEEDS_DEEP = "--observe and --no-observe need --deep: observations come from the investigator's reads"

CHECK_PROG = "samt check"
"""The basic run's name (the plan, step 0b): `main`
dispatches `samt check [ROOT]` to the same `app` as `samt .` and `samt
ROOT`, under this name -- one body, two spellings."""

CHECK_FOLDER = "./check has a goal of its own: `samt ./check` checks it"
"""Beneath the items of `samt check` with no ROOT, when `./check` holds a
FINAL_RESULT.md: until 2026-10-29 that spelling checked `./check`."""


def check_folder(ctx: typer.Context) -> tuple[str, ...]:
    """`CHECK_FOLDER`, once, when this run was typed `samt check` with no
    ROOT and `./check` holds a goal; else nothing. `samt .`, `samt check .`
    and `samt check ROOT` named their folder, so they get no line. The
    source is read by its name: Typer carries click's enum in a private
    module of its own."""
    source = ctx.get_parameter_source("root")
    if ctx.info_name != CHECK_PROG or source is None or source.name != "DEFAULT":
        return ()
    return (CHECK_FOLDER,) if (Path("check") / FINAL_RESULT).is_file() else ()


def beneath(shown: screen.Screen, lines: tuple[str, ...]) -> screen.Screen:
    """`shown` with `lines` first in its body, right beneath its items."""
    return replace(shown, body=(*lines, *shown.body)) if lines else shown


def show_version(asked: bool) -> None:
    """`samt --version`: `samt <version>`
    from the installed metadata (`history.version`, so a checkout run in
    place says `samt unknown`), then exit 0. Eager, so it runs before ROOT
    or any other flag is read: it reads no project, calls no model, writes
    nothing, and `main` sends it here and never to the window."""
    if asked:
        emit(f"samt {history.version()}")
        raise typer.Exit()


VersionOption = Annotated[
    bool,
    typer.Option("--version", is_eager=True, callback=show_version, help="Print samt's version and exit."),
]


@app.command()
def run(
    ctx: typer.Context,
    root: RootArgument = Path("."),
    json_output: Annotated[
        bool,
        typer.Option("--json", help="Print the report as JSON instead of text."),
    ] = False,
    run_tests: RunTestsOption = False,
    timeout: TimeoutOption = None,
    deep: DeepOption = False,
    observe: ObserveOption = None,
    details: DetailsOption = False,
    version: VersionOption = False,
) -> None:
    """Where is this project relative to its goal, and what is the next step?

    Reads FINAL_RESULT.md (the phased goal) and PROJECT_STATE.md (the claimed
    state) from ROOT, checks the project's files against them, and prints a
    report. Every verdict comes from the files on disk, never from the model.

    `samt` with nothing after it, typed at a terminal, opens the window
    instead (`samt watch --help`): the report kept on screen, and every samt
    command from one place. Anything after `samt`, or no terminal -- a
    script, a hook, CI -- prints the report.

    Credentials: the provider's key from the environment, or from ROOT/.env
    when the environment does not set it -- OPENROUTER_API_KEY by default,
    or the single other provider key exported (OPENAI_API_KEY,
    ANTHROPIC_API_KEY, GEMINI_API_KEY, XAI_API_KEY, DEEPSEEK_API_KEY,
    MISTRAL_API_KEY, GROQ_API_KEY), or the one SAMT_PROVIDER names;
    SAMT_PROVIDER=local with SAMT_BASE_URL for an OpenAI-compatible server.
    SAMT_MODEL picks the model; unset, the model chosen at `samt setup`, else
    the measured default. OpenRouter prices its responses; on any other
    provider Automatic mode counts at the price typed at `samt setup`.
    `samt doctor` says which provider won.

    Exit codes: 0 no contradiction. 1 at least one claim CONTRADICTED by the
    disk. 2 no report could be produced.

    The report is also appended to .samt/history/ (git-ignored, created on the
    first run) so `samt history` can show the trend and when a criterion first
    broke. Nothing in the pipeline ever reads it back.

    `samt mcp [ROOT]` serves the same checks to an MCP client (Claude Code,
    Cursor) over stdio.

    `samt check [ROOT]`, `samt .` and `samt ROOT` are the same command.
    """
    _utf8(sys.stdout)
    _utf8(sys.stderr)
    if observe is not None and not deep:
        # Before anything is read or spent: neither flag has a meaning alone.
        emit(f"samt: {OBSERVE_NEEDS_DEEP}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)
    check_body(
        root,
        run_tests=run_tests,
        timeout=timeout,
        deep=deep,
        observe=observe,
        details=details,
        json_output=json_output,
        talk=at_terminal(),
        aside=check_folder(ctx),
    )


class NotRun(Exception):
    """No to a question the window asks before a check's first model call
    (`investigator`'s `ask`): nothing was sent, nothing is recorded."""


ASK_FIRST = "Run it? [y/N] "
"""What the window asks where the command line asks nothing before a call
(question 11 of the plan): `samt check --deep`'s first
call, and `samt doctor`'s probe."""

OBSERVE_FLIP = {True: "o: turn off", False: "o: turn on"}
OBSERVE_LETTERS = ("y", "o", "n")
OBSERVE_ROWS = {
    True: ("Yes, run it", "Turn the observations off first", "No"),
    False: ("Yes, run it", "Turn the observations on first", "No"),
}
"""The same question as a choice in the window, the mark on `n`."""
"""The one line the window adds beneath `samt check --deep`'s screen, by
whether the run observes: answering `o` flips it, and the screen is said
again with the cost the other answer makes."""


def check_body(
    root: Path,
    *,
    run_tests: bool,
    timeout: float | None,
    deep: bool,
    observe: bool | None,
    details: bool,
    json_output: bool,
    talk: "Talk",
    aside: tuple[str, ...] = (),
    checked: "Callable[[Run], None] | None" = None,
    ask_first: bool = False,
) -> None:
    """`samt check`'s body: the command line runs it with the terminal's
    `Talk`; the window's Phases pane runs `samt check --deep` with a pane's
    (step 10 of the plan). With `checked` -- the window --
    the run is handed over once it is recorded, and the report and the
    observations are the Phases pane's to show, under the outline and apart
    from it, so neither is said here; the screen, the warnings and the result
    section are. With `ask_first` the investigator asks `ASK_FIRST` after its
    screen, before its first call, and `o` flips the observations. Nothing
    else differs."""
    shown: list[str] = []
    # Before anything reads a credential, and outside the try: a `.env` that is
    # missing, unreadable or full of variables Samt does not know is never a
    # reason to fail a run.
    _, env_problem = apply_env_file(root)
    if env_problem:
        talk.say(f"samt: warning: {env_problem}", file=sys.stderr)
    consent, run_tests = consent_for(root, run_tests, say=talk.say)
    timeout = timeout_for(consent, timeout)

    def announce(before: Before) -> None:
        # The gate first, then the screen: a refused call has no price. The
        # screen is the price line's facts in four items (rule 3 of
        # docs/boundaries/screens.md), whether this destination was ever
        # measured on the sample projects among them -- a fact about the
        # model, and nothing a verdict rests on.
        permit_call(root, consent, ask=talk.ask, say=talk.say)
        talk.either(
            details,
            beneath(check_screen(root, consent, before), aside).render(),
            beneath(check_screen(root, consent, before, details=True), aside).render(),
            file=sys.stderr,
            flush=True,
        )
        shown.extend(aside)

    def free(inputs: Inputs, checks_commands: bool) -> None:
        talk.say(beneath(free_screen(inputs, checks_commands), aside).render(), file=sys.stderr, flush=True)
        shown.extend(aside)

    def unsaid() -> None:
        # A run refused before its screen still says where the goal is: a
        # folder with none of its own is the likeliest reason it was refused.
        for line in aside if not shown else ():
            talk.say(f"samt: {line}", file=sys.stderr)

    used: list[str] = []
    calls: list[int] = []
    try:
        completed = full_run(
            root,
            run_tests=run_tests,
            timeout=timeout,
            warn=talk.warn,
            announce=announce,
            tell=talk.tell,
            investigate=(
                investigator(
                    root,
                    consent,
                    run_tests=run_tests,
                    observe=observe,
                    tell=talk.tell,
                    warn=talk.warn,
                    details=details,
                    done=used.append,
                    aside=aside,
                    shown=shown,
                    say=talk.say,
                    ask=talk.ask if ask_first else None,
                    counted=calls.append,
                    talk=talk,
                )
                if deep
                else None
            ),
            free=free,
            details=talk.more(details).tell,
        )
    except NotRun:
        talk.say(f"samt: {screen.said('not_run')}", file=sys.stderr)
        raise typer.Exit(code=EXIT_OK) from None
    except Held as exc:
        talk.say(f"samt: no model call: {exc}", file=sys.stderr)
        unsaid()
        raise typer.Exit(code=EXIT_NO_REPORT) from None
    except (LoaderError, SnapshotError, ProposerError) as exc:
        talk.say(f"samt: {exc}", file=sys.stderr)
        if isinstance(exc, TimedOut):
            unanswered(root, consent, "propose", exc, say=talk.say)
        unsaid()
        raise typer.Exit(code=EXIT_NO_REPORT) from None
    except Exception:
        # A bug, not an outcome. Still exit 2 — a hook must never mistake a
        # crash for a contradiction — and hide nothing: the traceback follows.
        talk.say("samt: internal error, this is a bug in Samt", file=sys.stderr)
        talk.say(traceback.format_exc(), file=sys.stderr, end="")
        raise typer.Exit(code=EXIT_NO_REPORT) from None

    # The open lane beside the frozen report, before it is recorded: a count
    # of the disk, never a verdict (`lane.py`); None where none is open.
    completed = with_lane(root, completed, consent)
    report = completed.report
    kept = recorded(root, completed, source="cli", run_tests=run_tests)
    if checked is not None:
        checked(replace(completed, calls=sum(calls)) if calls else completed)
    else:
        talk.say(render_json(report) if json_output else render_text(report, details), end="", flush=True)
    # The report first, then what follows it on stderr, in that order on a
    # terminal that shows both: the result section last but for the
    # observations, which say they are apart from it (rule 2).
    talk.either(
        details,
        "\n".join(result_section(report, kept, used)),
        "\n".join(result_section(report, kept, used, details=True)),
        kept="\n".join(result_section(report, kept, used, details=True, beneath=True)),
        file=sys.stderr,
    )
    if checked is None and report.lane is not None:
        # The owner's alert, on stderr after the result section: never on
        # stdout beside the report, never an exit code.
        for line in lane_alert(root, report.lane, completed.inputs):
            talk.say(line, file=sys.stderr)
    if checked is None:
        for line in observation_lines(completed):
            talk.say(line, file=sys.stderr)
    raise typer.Exit(code=EXIT_CONTRADICTED if report.contradicted else EXIT_OK)


@dataclass(frozen=True)
class Run:
    """One pass of the pipeline, with the intermediates a re-check needs.

    `proposed` is kept so the verifier can be asked to look at the same claims
    again after the disk changed (`recheck`) without a second model call.
    `warnings` is every line `warn` received, in order.
    """

    inputs: Inputs
    proposed: Proposed
    report: Report
    warnings: tuple[str, ...]
    commands: tuple[CommandRun, ...] = ()
    """Every command this pass started, for the ledger (protection 6). Empty
    without `--run-tests`, and empty when the last results were carried:
    nothing ran."""

    command_runs: tuple[CommandRun, ...] = ()
    """Every command as last run, kept so a look that may not run code can
    answer with it (`ReplayRunner`). Carried through a look that ran nothing,
    so the look after it still has an answer."""

    probes: tuple[Probed, ...] = ()
    """What the load-bearing probes found (`bearing.probe`), kept so a
    re-check can hand the same outcomes to the verifier again: a re-check
    runs no probe, and a hollow test must not read met again for free."""

    probe_runs: tuple[tuple[str, CommandRun], ...] = ()
    """Every run a probe made on the copy, with what it was probing, for the
    ledger. Empty on a re-check: nothing ran."""

    sealed_runs: tuple[tuple[str, CommandRun], ...] = ()
    """(id, run) of every sealed test as last run, kept so a look that may
    not run code can answer with it (`vault.Replay`)."""

    sealed_ran: tuple[tuple[str, CommandRun], ...] = ()
    """The sealed tests this pass actually ran, for the ledger. Empty when
    the last results were carried: nothing ran."""

    anchored: tuple[Claim, ...] = ()
    """The claims code built from the goal's own quoted heads (`_anchoring`),
    kept so a re-check hands the verifier the same ones, as it does the
    model's: the goal cannot have changed, and the disk is read afresh."""

    walked: tuple[str, ...] = ()
    """The files the run's walk listed: what `record` searches for a sealed
    test's canary (`vault.leaks`). Empty on a re-check, which walks nothing
    and is never recorded."""

    walk_truncated: bool = False
    """The walk was cut short, so `walked` is not every file."""

    investigated: bool = False
    """The proposal came from an investigation (`samt . --deep`), whose model
    calls were put in the ledger one by one as they returned -- so `spend`
    writes no line for the proposal a second time."""

    calls: int | None = None
    """How many model calls the investigation made, for the window's header
    count; None for every other run, whose one call `proposed.model` names."""


class GoalChanged(ValueError):
    """FINAL_RESULT.md is no longer the goal the proposal was made against."""


class Held(Exception):
    """A model call refused before anything was sent: the process has no
    terminal, so the call is an automatic action, and the mode, the limit or
    a pause says no (protection 8). The message says why and how to allow it."""


def apply_env_file(root: Path) -> tuple[list[str], str | None]:
    """`ROOT/.env` applied (`env.apply`), and the process bound to `root`'s
    choice of provider (`proposer.bind`): both once, at startup, at every
    entry point, so a call with no root in hand -- `make_client`, `has_key`,
    the chat -- goes where this project chose."""
    found = _apply_env(root)
    bind(root)
    return found


def wire(root: Path = Path("."), *, listing: bool = True) -> ledger.Wire:
    """The call about to be made, as the environment names it now -- the
    shell and the project's `.env`: the row, the model, the endpoint, and
    whether the row prices its responses. What `ledger.allowed` holds
    against the destination the user confirmed at a terminal, and against
    the typed price on a row that sends none. Read fresh each time, like
    the trust file, so a `.env` rewritten since launch is seen."""
    selection = selected(root)
    key, key_from = None, ""
    consent, _ = load_trust(root)
    if consent.key_digest is not None and selection.provider.key_env is not None:
        # Bound: the key the call would carry is read and held against the
        # one confirmed at setup -- its digest, never its value.
        found = credential(selection)
        key_from = found.words
        if found.value is not None:
            key = keystore.digest(selection.provider.key_env, found.value)
    model = resolution(None, root, listing=listing).model
    return ledger.Wire(selection.provider.name, model, selection.base_url, selection.provider.priced, key=key, key_from=key_from)


def destination(root: Path = Path(".")) -> Destination:
    """Where a call made now would go, as `wire` reads it: the triple a
    standing is keyed by (`measure.standing_of`) and setup seals. A local row
    with no server named has no endpoint; nothing covers it, nothing measures
    it."""
    found = wire(root)
    return Destination(provider=found.provider, model=found.model, base_url=found.base_url or "")


def typed_price(consent: Consent, model: str | None = None, root: Path = Path(".")) -> Price | None:
    """The typed price that covers a call to `model` (the resolved model when
    None) on the selected row at its endpoint, else None: what every
    model-call ledger line is handed, so a response the provider did not
    price is counted in the user's numbers and marked as an estimate
    (`ledger.call`)."""
    selection = selected(root)
    return ledger.typed(consent, selection.provider.name, model or resolve_model(root=root), selection.base_url)


def env_unconfirmed(root: Path, consent: Consent) -> tuple[str, ...]:
    """What the project's `.env` sets about where a call made now would go
    -- the provider, the base URL, the model, the row's key -- that the
    destination recorded at `samt setup` does not hold (`ledger.unconfirmed_env`),
    one line each; empty when the `.env` sets none of them, or only what
    the record confirms. A name the shell exported is the shell's, never
    the `.env`'s (`env.origin`). The key is held as its digest, never read
    out."""
    selection = selected(root)
    named = [
        name
        for name in (providers.PROVIDER_ENV, providers.BASE_URL_ENV, proposer_module.MODEL_ENV)
        if env_origin(name) is not None
    ]
    key_env = selection.provider.key_env
    key = None
    if key_env is not None and env_origin(key_env) is not None and os.environ.get(key_env):
        # No digest without a binding key (setup never ran here): "", which
        # matches no record, so the key is asked about rather than passed over.
        key = keystore.digest(key_env, os.environ[key_env]) or ""
    if not named and key is None:
        return ()
    return ledger.unconfirmed_env(wire(root), consent, named, key_env, key)


ENV_QUESTION = "Send it there? Enter is no [y/N] "
"""What a typed run asks when the project's `.env` names a destination the
record does not hold (`permit_call`)."""

def env_declined() -> str:
    """Why nothing was sent after a no to `ENV_QUESTION`, and how not to be
    asked: setup's door in the window's words there, the command at a
    terminal (`screen.door`)."""
    record = screen.door(
        "samt setup",
        terminal="`samt setup` at a terminal records a destination",
        window="setup records a destination ({place})",
    )
    return f"not sent: the project's .env names where this call would go and you said no; {record}, and a run to it is not asked"


def permit_call(
    root: Path,
    consent: Consent,
    *,
    ask: Callable[[str], str] | None = None,
    say: Callable[..., None] = emit,
    env: bool = True,
) -> None:
    """Every paid call the CLI makes asks this first. Off a terminal
    `ledger.permit` decides and a no is raised as `Held` with the reason,
    nothing spent. Typed at a terminal (`setup.terminal`: a tty on stdin) it
    goes -- unless the project's `.env` names a provider, a base URL, a
    model or a key the recorded destination does not hold
    (`env_unconfirmed`; the security review of 2026-11-25, M2): then what
    it set is said and `ENV_QUESTION` asked, and anything but a yes is
    `Held`, nothing sent. Asked whatever the budget says, and before the
    command's own screen and question, which follow a yes. `ask` and `say`
    are the conversation's (`Talk`); `setup.read_line` and `emit` at a
    terminal by default. `env` False for a call that sends no project text
    (setup's probe: a fixed question, on the way to recording the
    destination)."""
    terminal = setup_module.terminal()
    ok, why = ledger.permit(consent, ledger.today(root), terminal=terminal, wire=wire(root))
    if not ok:
        raise Held(why)
    if not terminal or not env:
        return
    unconfirmed = env_unconfirmed(root, consent)
    if not unconfirmed:
        return
    say(screen.Screen(ENV_TITLE, body=unconfirmed).render(), file=sys.stderr, flush=True)
    try:
        if ask is None or ask is read_line:
            # At a terminal the question goes to stderr with the lines above
            # it: stdout is the report's, and under `--json` a prompt
            # there would break the document.
            emit(ENV_QUESTION, end="", file=sys.stderr, flush=True)
            answer = read_line("")
        else:
            answer = ask(ENV_QUESTION)
    except EOFError:
        answer = ""
    if answer.strip().lower() not in ("y", "yes"):
        raise Held(env_declined())


ENV_TITLE = "this folder's .env names where the call goes, and the record does not hold it:"
"""The title of the lines `permit_call` says before `ENV_QUESTION`."""


def consent_for(root: Path, run_tests_flag: bool, *, say: Callable[..., None] = emit) -> tuple[Consent, bool]:
    """The project's `samt setup` answers, read once at launch, and whether
    commands may run: the typed flag, or the standing yes the answers hold.

    The flag does exactly what it always did; the answer can add a yes and
    never a no (docs/boundaries/commands.md, layer 1). A trust file that
    cannot be read is said once on stderr and everything is Manual.
    """
    consent, note = load_trust(root)
    if note is not None:
        say(f"samt: warning: {note}", file=sys.stderr)
    return consent, run_tests_flag or consent.run_tests


def unanswered(
    root: Path, consent: Consent, kind: ledger.Kind, exc: TimedOut, *, model: str | None = None, say: Callable[..., None] = emit
) -> None:
    """The ledger line for a call no attempt answered: no count, no price --
    the provider may have billed any attempt, so the day's total is a floor
    -- with the attempts beyond the first and the seconds waited. Written
    where the call was made; a ledger that cannot be written is a warning."""
    name = model or resolve_model(root=root)
    written = ledger.append(
        root,
        ledger.call(
            root,
            kind,
            source="cli",
            model=name,
            tokens=None,
            cost=None,
            retries=exc.attempts - 1,
            seconds=exc.seconds,
            price=typed_price(consent, name, root),
        ),
    )
    if written:
        _warn(written, say=say)


def retried_line(model: str, retries: int) -> str:
    """Said after a call the SDK retried: how many attempts went out, and
    that the ledger counts each toward the limit (the agent layer's rule 5
    said the price before the call; the attempts are known only after)."""
    return f"{model}: {ledger.retried_words(retries)} -- {retries + 1} attempts sent, each counted toward the limit"


CHECK_TITLE = "samt check: checks FINAL_RESULT.md against the disk"
"""The title of `samt .`'s screen before a model call (docs/boundaries/screens.md, rule 1)."""

PLAIN_SENT = "the file tree and symbol names, never file contents"
"""What a plain `samt .` sends: the snapshot's outline, never a file's text."""

NOT_MEASURED = "not measured on the sample projects"
"""Beside a model in the `Model:` item when nothing measured its destination:
`samt doctor` and `samt measure` say more."""


def call_price(root: Path, consent: Consent, model: str) -> Price | None:
    """The price a figure before a call is counted at: the one the provider
    lists now where it prices its own calls (`proposer.listed_price`, the
    list read once per process), else the one typed at setup for this
    destination; None when there is neither."""
    selection = selected(root)
    if selection.provider.priced:
        return listed_price(model, selection.provider)
    return ledger.typed(consent, selection.provider.name, model, selection.base_url)


def cost_words(
    wire: ledger.Wire,
    consent: Consent,
    day: ledger.Day,
    *,
    price: Price | None,
    typical: ledger.Usage | None = None,
    most: ledger.Usage | None = None,
    each: bool = False,
) -> str:
    """The `Cost:` item of a screen before a paid call (`screen.cost_line`):
    the typical and the most-it-can figures at `price` -- the one the
    provider lists now, or the one typed at setup -- which source will
    price the call (`price_words`), and today's spend against the limit,
    with the day's unpriced calls named. On a provider that prices its
    calls but listed no price for the model, the figures are left out and
    the line says why; an unpriced call says that no limit counts it (the
    draft's offer said so since a trial of 2026-10-09)."""
    priced = ledger.price_words(wire, consent)
    if priced.startswith("unpriced"):
        priced += ", so no limit counts it"
    elif wire.priced and price is None and (typical or most):
        priced += " (no listed price to estimate with)"
    return screen.cost_line(
        priced=priced,
        spent=day.spent,
        limit=consent.daily_limit_usd,
        typical=ledger.dollars_for(typical, price) if typical else None,
        most=ledger.dollars_for(most, price) if most else None,
        each=each,
        unpriced=f"{day.unknown} unpriced{ledger.unpriced_words(day)}" if day.unknown else "",
    )


def check_most(root: Path) -> float | None:
    """The most one check's call can cost, counted as `samt check`'s screen
    counts it (`check_screen`): the request it would send, at most its
    output cap back, at the price the provider lists or the one typed. None
    when no figure can be had. For a check the chat picked (item 5 of
    the plan); a walk and a list read, no model call."""
    consent, _ = load_trust(root)
    inputs = load(root)
    snapshot = take(root)
    model = resolution(None, root).model
    if model == UNNAMED:
        return None
    request = build_request(render(snapshot), inputs, model, run_tests=False)
    usage = ledger.Usage(1, request_tokens(request), int(request["max_tokens"]))
    return ledger.dollars_for(usage, call_price(root, consent, model))


def within_budget(root: Path, most: float | None) -> bool:
    """Does a step whose most is `most` fit what is left of today's budget
    (`ledger.within`), the trust file read afresh?"""
    consent, _ = load_trust(root)
    return ledger.within(consent, ledger.today(root), most, wire(root))


def budgeted(root: Path, consent: Consent, most: float | None, say: Callable[..., None], *, others: bool = True) -> bool:
    """The daily budget before a paid step a person started (item 3 of
    the plan): within it, the line `Within today's budget
    ...` is said where the step's question stood and True comes back, so
    the step starts; past it, `Past today's budget ...` is said above the
    question and False comes back; with no budget nothing is said, and the
    screen is today's byte for byte. `most` is the step's most-it-can-cost
    in dollars; `others` False when another destination of the step is not
    covered (a judge typed on another model)."""
    go, line = ledger.budget_line(consent, ledger.today(root), most, wire(root), others=others)
    if line is not None:
        say("\n".join(["", *screen.wrap(line)]), file=sys.stderr, flush=True)
    return go


def session_call(root: Path, consent: Consent, model: str, request: Mapping[str, Any], number: int, most: int) -> str:
    """The one line before each call of a session after its first (the
    draft, `samt seal`): the screen that opened the session named the
    provider and its base URL and priced the first call; this says which
    call this is, the most it can cost at its own request's size, and
    today's spend (the agent layer, rule 5)."""
    cost = cost_words(
        wire(root),
        consent,
        ledger.today(root),
        price=call_price(root, consent, model),
        most=ledger.Usage(1, request_tokens(request), int(request["max_tokens"])),
    )
    return f"calling {model}: call {number} of at most {most}; {cost}"


def model_item(
    root: Path, consent: Consent, model: str, *, measured: bool = True, why: bool = False, details: bool = False
) -> tuple[str, tuple[str, ...]]:
    """The `Model:` item of a screen before a paid call -- the model, with
    the resolution's tag beside a derived one and, with `measured`, that
    its destination was never measured on the sample projects; the provider
    and its base URL; with `why`, why that provider was chosen -- and the
    lines said beneath the four items: a key in the environment the
    selection passed over (under `details` only), the measured default outranking the model
    chosen, a key that is not the one confirmed at setup, and an automatic
    limit reached (a typed run still goes). What the price line and its
    `note:` lines said before 2026-10-24. A derived model is tagged `the
    measured default` alone; that no list confirmed it, and why, is a line
    beneath the items under `details` only (decided 2026-10-25: it changes
    nothing the user should do, and `samt doctor`'s model line says it)."""
    found = resolution(None, root)
    selection = selected(root)
    ours = found.model == model
    tags = [DERIVED_TAG if found.kind == "derived" else found.tag] if ours and found.tag else []
    if measured and measure_module.standing_of(destination(root)).word is None:
        tags.append(NOT_MEASURED)
    named = f"{model} ({'; '.join(tags)})" if tags else model
    text = f"{named} on {selection.provider.label} ({selection.base_url or 'no base URL'})"
    if why:
        text += f"; {doctor.source_words(selection)}"
    now = wire(root)
    key_env = selection.provider.key_env
    # Always, when the key the call carries is the project's `.env`'s: a
    # `.env` key outranks the one `samt setup` stored (M2 of the security
    # review of 2026-11-25). Read from the environment and `env.origin`
    # alone, so no store is opened to say it.
    from_env = KEY_FROM_ENV if key_env and os.environ.get(key_env) and env_origin(key_env) is not None else None
    notes = [note for note in (selection.note, found.note if ours else None, from_env, ledger.key_words(now, consent)) if note]
    if details:
        notes.extend(selection.passed)
    if details and ours and found.kind == "derived" and not found.confirmed:
        notes.append(f"{model} was not checked against {selection.provider.label}'s list of models: {found.why}")
    if consent.mode == "automatic":
        ok, limit = ledger.allowed(consent, ledger.today(root), wire=wire(root))
        if not ok:
            notes.append(f"{limit} (a typed run still goes)")
    return text, tuple(notes)


KEY_FROM_ENV = "key from ./.env"
"""Beneath the `Model:` item whenever the call's key is the project's `.env`'s."""

DERIVED_TAG = "the measured default"
"""Beside a derived model on the `Model:` item, whether or not a list confirmed it."""


def probes_ahead(inputs: Inputs, run_tests: bool) -> int:
    """How many symbols a full run may probe after the checks, at most,
    from the goal's own words: every symbol a line pairs with a command it
    quotes, in a language with a neutralizer, up to `bearing.MAX_PROBES`.
    Which are probed is known only once the checks passed (`bearing.pairs`),
    after the screen that says this; so it is a ceiling, said as `up to`."""
    if not run_tests:
        return 0
    count = 0
    for phase in inputs.phases:
        for text in phase.criteria:
            if placeholder(text) or not quoted_commands(text):
                continue
            count += sum(1 for path, _ in symbol_anchors(text) if languages.probeable(path.as_posix()))
    return min(count, bearing.MAX_PROBES)


def _probes_words(count: int) -> str:
    return f", then probes up to {count} symbol{'s' if count != 1 else ''} on a copy" if count else ""


def check_screen(root: Path, consent: Consent, before: "Before", *, details: bool = False) -> screen.Screen:
    """`samt .`'s screen before its one model call: the four items of rule 3
    (docs/boundaries/screens.md) and, beneath them, what the price line's
    notes said. The figures come from the request about to be sent: its
    prompt, at most its output cap back, typically what the recorded plain
    runs got back (`measure.TYPICAL`)."""
    asked = len(expected_keys(before.inputs, before.run_tests))
    prompt = request_tokens(before.request)
    cap = int(before.request["max_tokens"])
    back = min(measure_module.TYPICAL["plain"].tokens_out, cap)
    model, notes = model_item(root, consent, before.model, details=details)
    cost = cost_words(
        wire(root),
        consent,
        ledger.today(root),
        price=call_price(root, consent, before.model),
        typical=ledger.Usage(1, prompt, back),
        most=ledger.Usage(1, prompt, cap),
    )
    does = (
        f"proposes evidence for {asked} criteri{'a' if asked != 1 else 'on'}, 1 model call; code judges it"
        + _probes_words(probes_ahead(before.inputs, before.run_tests))
    )
    return screen.Screen(
        CHECK_TITLE,
        items=(screen.Item("Does", does), screen.Item("Model", model), screen.Item("Sent", PLAIN_SENT), screen.Item("Cost", cost)),
        body=notes,
    )


def free_screen(inputs: Inputs, run_tests: bool) -> screen.Screen:
    """`samt .`'s one line before a run with nothing to ask a model: how many
    criteria code checks from the goal's own words, and that no model is
    called; beneath it, the symbols it may probe and the criteria held back
    for want of `--run-tests`."""
    written = [text for phase in inputs.phases for text in phase.criteria if not placeholder(text)]
    checked = sum(1 for text in written if askable(text, run_tests))
    held = len(written) - checked
    body: list[str] = []
    probes = probes_ahead(inputs, run_tests)
    if probes:
        body.append(_probes_words(probes).removeprefix(", "))
    if held:
        verb = "names a command result and is" if held == 1 else "name a command result and are"
        body.append(f"{held} more {verb} not run without --run-tests")
    noun = "criterion" if checked == 1 else "criteria"
    return screen.Screen(f"samt check: checks {checked} {noun} of FINAL_RESULT.md by code; no model call", body=tuple(body))


Investigate = Callable[[Snapshot, Inputs, tuple[tuple[int, int], ...]], Proposed]
"""What `full_run` calls in place of `propose` on a deep run: the snapshot it
took, the inputs, and the criteria left for a model."""


def investigator(
    root: Path,
    consent: Consent,
    *,
    run_tests: bool,
    observe: bool | None = None,
    source: ledger.Source = "cli",
    tell: Callable[[str], None] | None = None,
    warn: Callable[[str], None] | None = None,
    details: bool = False,
    done: Callable[[str], None] | None = None,
    aside: tuple[str, ...] = (),
    shown: list[str] | None = None,
    say: Callable[..., None] = emit,
    ask: Callable[[str], str] | None = None,
    counted: Callable[[int], None] | None = None,
    talk: "Talk | None" = None,
) -> Investigate:
    """The investigation `samt . --deep` hands `full_run`, with everything
    the consent boundary asks of a paid call wired around it. `observe` is
    the typed flag (`--observe` True, `--no-observe` False) or None, and
    `deep.observing` decides from it and the resolved model -- so the model
    `SAMT_MODEL` or `ROOT/.env` picks also picks the default -- whether the
    investigator may hand back observations; the decision and why are one
    more line before the first call, and the kept ones are printed by
    `observation_lines` after the run; nothing else here changes.

    Before the first call: the gate (`permit_call`, so a process with no
    terminal is refused in Manual and Balanced with nothing spent), then the
    screen (`deep_screen`): the four items -- what it does within its
    budget, the model and where it goes, how much file text may leave the
    machine and that it can include secrets written into source code, the
    cost typically and at most -- and the observations' line. Each round's
    line is said only with `details`; what the investigation used, one
    line, goes to `done` (the result section) when given. `aside` goes
    first beneath the items (`check_folder`), and onto `shown` once said.
    Before every later call the gate is asked again with the trust file read
    afresh, and a pause is honoured even at a terminal: the first call was
    typed, the rest are the agent's. Each model call is a ledger line the
    moment it returns, each tool call a `read` line; a ledger that cannot be
    written is a warning and never stops the run.

    `say` prints the screen (`print` on the command line, a pane's in the
    window). With `ask` -- the window, where a row is not a typed flag
    (question 11 of the plan) -- the screen is followed by
    `OBSERVE_FLIP` and `ASK_FIRST`: `y` goes on, `o` turns the observations
    the other way and says the screen again, its cost for that answer, and
    anything else, Enter alone or end of input is `NotRun`, before anything
    is sent. Off is `--no-observe`, on is `--observe`. `counted` is handed
    how many model calls the investigation made, once it ends. With `talk`
    (`samt check`'s body) the screen and the rounds go through it, so the
    window keeps what `--details` adds (`Talk.either`, `Talk.more`).
    """
    told = tell or _tell
    note = warn or _warn
    rounds = talk.more(details).tell if talk is not None else told if details else lambda line: None

    def investigate(snapshot: Snapshot, inputs: Inputs, opened: tuple[tuple[int, int], ...]) -> Proposed:
        snapshot = with_ignores(root, snapshot)  # file text leaves: git's ignores asked first
        model = resolve_model(root=root)
        flag = observe
        permit_call(root, consent, ask=talk.ask if talk is not None else None, say=talk.say if talk is not None else emit)
        while True:
            observing = deep_module.observing(destination(root), flag)
            def opening(full: bool) -> str:
                return beneath(
                    deep_screen(root, consent, model, snapshot, inputs, opened, observing=observing, run_tests=run_tests, details=full), aside
                ).render()

            if talk is not None:
                talk.either(details, opening(False), opening(True), file=sys.stderr, flush=True)
            else:
                say(opening(details), file=sys.stderr, flush=True)
            if shown is not None:
                shown.extend(aside)
            if ask is None:
                break
            # Within today's budget the window's question is skipped (item
            # 3 of the plan); at a terminal the typed flag
            # is the consent and nothing was ever asked.
            most = deep_most(root, consent, model, snapshot, inputs, opened, observing=observing, run_tests=run_tests)
            if budgeted(root, consent, most, talk.say if talk is not None else say, others=talk.budget if talk is not None else True):
                break
            if talk is not None and talk.pick is not None:
                # The window draws it as a choice (the plan,
                # item 1): its question, then a row for each answer, `o` one
                # of them, every letter answering at one press.
                try:
                    answer = OBSERVE_LETTERS[
                        talk.choose(ASK_FIRST, OBSERVE_ROWS[observing.on], 2, OBSERVE_LETTERS, shown=ASK_FIRST)
                    ]
                except EOFError:
                    answer = ""
            else:
                say(f"{screen.INDENT}{OBSERVE_FLIP[observing.on]}", file=sys.stderr)
                try:
                    answer = ask(ASK_FIRST).strip().lower()
                except EOFError:
                    answer = ""
            if answer == "o":
                flag = not observing.on
                continue
            if answer in ("y", "yes"):
                break
            raise NotRun

        def written(problem: str | None) -> None:
            if problem:
                note(problem)

        def permit(number: int) -> str | None:
            return None if number == 1 else hold_reason(root)

        def paid(usage: dict[str, int] | None, cost: float | None, retries: int) -> None:
            if retries:
                told(retried_line(model, retries))
            written(
                ledger.append(
                    root,
                    ledger.call(
                        root,
                        "investigate",
                        source=source,
                        retries=retries,
                        model=model,
                        tokens=usage,
                        cost=cost,
                        price=typed_price(consent, model, root),
                    ),
                )
            )

        def looked(result: deep_module.reads.Result) -> None:
            written(
                ledger.append(
                    root,
                    ledger.call(
                        root,
                        "read",
                        source=source,
                        tool=result.tool,
                        target=result.target,
                        size=result.size,
                        refused=result.refused,
                    ),
                )
            )

        found = deep_module.investigate(
            root,
            snapshot,
            inputs,
            opened,
            run_tests=run_tests,
            observe=observing.on,
            model=model,
            permit=permit,
            paid=paid,
            looked=looked,
            tell=rounds,
        )
        (done or told)(deep_module.summary_line(found))
        if counted is not None:
            counted(found.calls)
        return found.proposed

    return investigate


def deep_most(
    root: Path,
    consent: Consent,
    model: str,
    snapshot: Snapshot,
    inputs: Inputs,
    opened: tuple[tuple[int, int], ...],
    *,
    observing: deep_module.Observing,
    run_tests: bool,
) -> float | None:
    """The most an investigation can cost, in dollars, as `deep_screen`'s
    `Cost:` item counts it: every call of the budget carrying all the file
    text it may read and getting its cap back. None with no price."""
    budget = deep_module.DEFAULT
    prompt = request_tokens(build_request(render(snapshot), inputs, model, run_tests=run_tests))
    cap = output_cap(len(opened), deep_module.MAX_OBSERVATIONS if observing.on else 0)
    return ledger.dollars_for(ledger.Usage(budget.calls, prompt + measure_module.tokens_of(budget.bytes), cap), call_price(root, consent, model))


def deep_screen(
    root: Path,
    consent: Consent,
    model: str,
    snapshot: Snapshot,
    inputs: Inputs,
    opened: tuple[tuple[int, int], ...],
    *,
    observing: deep_module.Observing,
    run_tests: bool,
    details: bool = False,
) -> screen.Screen:
    """`samt . --deep`'s screen before its first call: the four items of
    rule 3 and, beneath them, the price line's notes and the observations'
    line. The figures are counted on the plain request for the same goal
    and tree, which the investigator's first prompt is close to: typically
    the recorded observe runs' calls and output (`measure.TYPICAL`), at most
    every call of the budget carrying all the file text it may read and
    getting its cap back."""
    budget = deep_module.DEFAULT
    prompt = request_tokens(build_request(render(snapshot), inputs, model, run_tests=run_tests))
    cap = output_cap(len(opened), deep_module.MAX_OBSERVATIONS if observing.on else 0)
    typical = measure_module.TYPICAL["observe"]
    named, notes = model_item(root, consent, model, details=details)
    cost = cost_words(
        wire(root),
        consent,
        ledger.today(root),
        price=call_price(root, consent, model),
        typical=ledger.Usage(typical.calls, prompt, min(typical.tokens_out, cap)),
        most=ledger.Usage(budget.calls, prompt + measure_module.tokens_of(budget.bytes), cap),
    )
    does = deep_module.does_words(len(opened), budget) + _probes_words(probes_ahead(inputs, run_tests))
    return screen.Screen(
        CHECK_TITLE,
        items=(
            screen.Item("Does", does),
            screen.Item("Model", named),
            screen.Item("Sent", deep_module.sent_words(budget)),
            screen.Item("Cost", cost),
        ),
        body=(*notes, *_unasked(snapshot), observing.line),
    )


def _unasked(snapshot: Snapshot) -> tuple[str, ...]:
    """The line beneath a screen's items when git could not say which files
    it ignores, so no file is read (`Snapshot.unasked`); none otherwise."""
    return (snapshot.unasked,) if snapshot.unasked else ()


def observation_lines(run: Run) -> tuple[str, ...]:
    """The observations a deep run kept, as lines for stderr and nowhere
    else: a title of their own, the line that says nothing depends on them,
    then each as the criterion, the concern, and the cited line behind a
    gutter code writes, under the concern.

    The observation boundary's placement rule, the notices' and the
    canary's: never stdout, never the `Report`, never `--json`, never a
    history entry or an MCP result -- there is no field for one -- and no
    verdict, tag, count or exit code can depend on one. The title and the
    line under it say so in words, and no line here carries a verdict word
    of Samt's: the concern is the model's, kept only without one
    (`deep.observed`), and the cited line is the file's own text, which is
    why it sits behind `|` and is never wrapped. Printed last, after the
    result section, so "nothing in the report" names what is above it
    (until 2026-10-24 the header said "nothing above" and was printed above
    the report).
    """
    found = run.proposed.observations
    if not found:
        return ()
    lines = [
        f"Observations ({len(found)}, the investigator's opinions)",
        f"{screen.INDENT}nothing in the report depends on them",
    ]
    for each in found:
        label = f"{screen.INDENT}{each.phase}.{each.criterion}  "
        under = " " * len(label)
        lines.extend(screen.wrap(each.concern, indent=under, first=label))
        lines.append(f"{under}-- {each.path}: |{each.line}")
    return tuple(lines)


NOTICE = "notice: "
"""The word a notice keeps in the result section (the plan, `samt .`)."""


def result_section(report: Report, kept: "Recorded", used: Sequence[str] = (), *, details: bool = False, beneath: bool = False) -> tuple[str, ...]:
    """`samt .`'s result section, on stderr after the report (rule 2 of
    docs/boundaries/screens.md): the report in one line, every problem
    named (`report.summary_line`); the criteria met on files and symbols
    alone (`report.found_line`); the notices, each its own block -- its
    word first, a long one wrapped under its text, so a reader or a script
    finds where each starts; what the investigator used (`used`); what the
    ledger or the history had to say; with `details`, the record of work's
    lines; and last where the run was recorded -- the record of work beneath
    it with `beneath`, as the window keeps it. What `record`'s `samt:`
    lines said before 2026-10-24, the first-run `history: ... created` line
    folded into the last one."""
    found = report_module.found_line(report)
    body: list[str] = [report_module.summary_line(report), *([found] if found else []), *kept.notices, *used, *kept.spent]
    work = list(kept.work) if details else []
    body.extend([*kept.recorded_lines(), *work] if beneath else [*work, *kept.recorded_lines()])
    lines = ["Result"]
    for line in body:
        hanging = len(screen.INDENT) + len(NOTICE) if line.startswith(NOTICE) else len(screen.INDENT)
        lines.extend(screen.wrap(line, indent=" " * hanging, first=screen.INDENT))
    return tuple(lines)


PAUSED = "paused -- `samt resume` to continue"


def hold_reason(root: Path, *, wire_: ledger.Wire | None = None) -> str | None:
    """Why an investigation's next call may not be made, or None: the trust
    file read afresh, so a `samt pause` or a limit reached since the run
    began lands on the next call (protection 7). Off a terminal it is
    `ledger.permit`'s question, as for any paid call; at one, a pause still
    stops it -- only the first call of a run was typed. `wire_` is the call's
    destination when it is not the environment's (`samt agents`' judge on
    another row)."""
    consent, _ = load_trust(root)
    if consent.paused:
        return PAUSED
    ok, why = ledger.permit(consent, ledger.today(root), terminal=setup_module.terminal(), wire=wire(root) if wire_ is None else wire_)
    return None if ok else why


class ReplayRunner:
    """A runner that re-runs nothing: it answers each command with what the
    last look found and calls everything else inconclusive.

    Balanced mode's second look after a save must not run code, and a
    command claim answered by no runner would flip to `[not run]` on every
    save. So the verifier is handed the previous results -- its own word,
    unchanged -- and a command it never ran is UNVERIFIED with a detail that
    says a typed look or check re-runs it. `ran` is empty: nothing ran, so the
    ledger gets no line -- which is why what it replays is kept apart, on
    `Run.command_runs`, and carried to the save after this one.
    """

    NOT_RERUN = "not re-run on save (balanced mode); shift+l or shift+c re-runs it"

    def __init__(self, previous: tuple[CommandRun, ...]) -> None:
        self._previous = {command.argv: command for command in previous}

    def run(self, argv: tuple[str, ...]) -> CommandRun:
        if argv in self._previous:
            return self._previous[argv]
        return CommandRun(argv=argv, problem=self.NOT_RERUN)

    @property
    def ran(self) -> tuple[CommandRun, ...]:
        return ()


@dataclass(frozen=True)
class Before:
    """What `full_run` hands `announce` right before the one model call:
    the model, the request about to be sent (so the screen can size it),
    and the goal and flag it was built from (so the screen can count what
    is asked and what may be probed after)."""

    model: str
    request: dict[str, Any]
    inputs: Inputs
    run_tests: bool


def full_run(
    root: Path,
    *,
    run_tests: bool,
    timeout: float,
    warn: Callable[[str], None],
    announce: Callable[[Before], None] = lambda before: None,
    tell: Callable[[str], None] = lambda line: None,
    investigate: Investigate | None = None,
    client: Any = None,
    model: str | None = None,
    free: Callable[[Inputs, bool], None] | None = None,
    details: Callable[[str], None] | None = None,
    went: Callable[[str], None] = lambda words: None,
    probe: bool = True,
) -> Run:
    """The whole run, in order, for every entry point.

    Raises what the stages raise (`LoaderError`, `SnapshotError`,
    `ProposerError`); the caller decides what an error looks like. `warn`
    receives one line per dropped claim and pruned evidence as soon as the
    proposal is parsed — before verification, so a crash further on cannot
    swallow them. Dropped claims are visible, never silent, but they are
    warnings, not outcomes: the verdicts come from the report alone.
    `announce` is handed the model and the request (`Before`) right before
    the one model call, and is not called at all when there is none: the
    price is stated before it is paid (the agent layer, rule 5). `tell` is
    the same idea for time instead of money: it receives one line right
    before the load-bearing probes run the user's tests again, saying how
    many more runs may follow -- or `details` receives it, when given (`samt
    .` folds it behind `--details` and counts the probes in its `Does:`).
    `free` is called in place of `tell`'s no-model line on a run that has
    nothing to ask a model, with the goal and the flag, for `samt .`'s one
    line before such a run.

    `client` stands where the SDK's would be, for `samt measure`'s recording
    one; left as None, `propose` builds the provider's. `model` is the name
    the one call goes to; left as None, `propose` resolves it
    (`proposer.resolution`: `SAMT_MODEL`, the chosen destination, the
    measured default). The measure passes the one it resolved before the
    first project, and a replay the recorded transcript's: a replay must
    never read the shell's model, found 2026-10-17 when the agents bar test
    refused `no model: gemini has no measured standing` on a machine with
    `GEMINI_API_KEY` exported and every completion already on disk.

    `investigate` is `samt . --deep` (`investigator`): given, and with at
    least one criterion left for a model, it is called in place of `propose`
    and asked about those criteria alone. It states its own price before its
    first call, so `announce` is not called. With nothing left for a model
    it is never called: a goal code checks end to end stays free.

    `went` is told each stage as it begins, in a few words -- `reading the
    files`, `asking <model> (1 call)`, `running the tests, 3 of 10`, `making
    sure the tests are real, 2 of 6`, `writing the report` -- for the
    window's status row (the plan, item 5). Display only:
    nothing it is told reaches a verdict, a history entry or the ledger.

    `probe` False is the pre-commit's run (2026-11-21): every paired line is
    `not probed` with `bearing.COMMIT_QUICK`, nothing copied or run, so a
    commit stays quick; the closed loop and `shift+c` probe as before. A
    `not probed` outcome changes no verdict (docs/boundaries/probe.md).
    """
    warnings: list[str] = []
    went("reading the files")

    def note(line: str) -> None:
        warnings.append(line)
        warn(line)

    # Cheapest failure first: a missing input file is found in milliseconds,
    # before any walk of the disk and before anything reaches the network.
    inputs = load(root)
    # A state file that opted into `samt sync` and fell behind is a fact
    # about the file, said once here. Not a verdict: the block holds no claim.
    if stale(root):
        note(STALE)
    snapshot = take(root)
    snapshot_text = render(snapshot)
    # The moment the model's picture of the tree is taken. The verifier reads
    # the files minutes later -- after the call and after any commands -- and
    # `moved` says which of them changed in between (see `settle`).
    before = fingerprint(root, (entry.path for entry in snapshot.files))
    # The goal `samt init` leaves behind, or a goal written as test commands
    # without `--run-tests`: `propose` answers either with no model call, and
    # the report says so rather than looking like a run that found nothing.
    reason = nothing_to_check(inputs, run_tests)
    listed = [entry.path for entry in snapshot.files]
    # What code builds from the goal's own words with no model's claims to
    # merge into: when that leaves nothing for a model, none is called. The
    # run is free, and the same tree reads the same every time
    # (docs/boundaries/grounding.md).
    investigated = False
    opened = () if reason else _open(root, inputs, run_tests=run_tests, listed=listed, truncated=snapshot.truncated)
    if reason:
        note(reason)
        proposed = propose(snapshot_text, inputs, run_tests=run_tests, client=client, model=model)
    elif not opened:
        if free is not None:
            free(inputs, run_tests)
        else:
            tell(_no_model_line(inputs, run_tests))
        proposed = Proposed(claims=[])
    elif investigate is not None:
        # One agent reads before it proposes, for the open criteria alone;
        # the others get the checks code builds below, and nothing else.
        # The model and the key are settled here, before its price is said;
        # the investigator builds its own client, as the measure's does.
        _resolved(model, root, client)
        went("the investigator is reading")
        proposed = investigate(snapshot, inputs, opened)
        investigated = True
    else:
        found, client = _resolved(model, root, client)
        announce(Before(found.model, build_request(snapshot_text, inputs, found.model, run_tests=run_tests), inputs, run_tests))
        went(f"asking {found.model} (1 call)")
        proposed = propose(snapshot_text, inputs, run_tests=run_tests, client=client, model=model)
    for line in warning_lines(proposed):
        note(line)
    # The sealed tests the user keeps for this goal join the model's claims
    # here, built by code from the vault: the model never proposes one and
    # never sees one (docs/boundaries/sealed.md).
    sealing = _sealing(root, inputs, run_tests=run_tests)
    for line in sealing.notes:
        note(line)
    # A definition head the goal quotes for a file is checked whether or not
    # the model remembered to claim it, and so is a command it quotes, where
    # commands may run: code knows both from the line itself
    # (docs/boundaries/grounding.md).
    anchoring = _anchoring(
        root,
        inputs,
        proposed.claims,
        listed=listed,
        truncated=snapshot.truncated,
        run_tests=run_tests,
    )
    for line in anchoring.notes:
        note(line)
    claims = [*proposed.claims, *anchoring.claims, *sealing.claims]
    runner = CountingRunner(root, timeout, total=len(quoted_argvs(claims)), went=went) if run_tests else None
    sealed_runner = (
        vault.Runner(
            root,
            sealing.index,
            run=lambda argv, cwd, env: run_with_retry(argv, cwd, timeout, extra_env=env),
        )
        if sealing.claims
        else None
    )
    try:
        results = verify(claims, inputs.state, root, runner, sealed_runner)
    finally:
        if sealed_runner is not None:
            for line in sealed_runner.close():
                note(line)
    moved = _moved(root, before, claims, truncated=snapshot.truncated)
    results = settle(results, moved, inputs.state, root)
    results = _lapsed(results, proposed, inputs, root)
    # Only where commands may run, only for a command that passed on a line
    # that pairs it with a symbol: does the test depend on that symbol? The
    # probes run on a copy and decide nothing; the verifier discounts a
    # hollow test (docs/boundaries/probe.md).
    probing = bearing.Probing()
    if runner is not None and not probe:
        probing = bearing.skipped(bearing.pairs(results, inputs), bearing.COMMIT_QUICK)
    elif runner is not None:
        paired = bearing.pairs(results, inputs)
        if paired:
            # More pairs than the cap: this run probes the ones probed least
            # recently, kept beside trust.json, so repeated checks reach
            # every one; at or under the cap nothing is read or written.
            rotating = len(paired) > bearing.MAX_PROBES
            turns = bearing.read_turns(root) if rotating else {}
            chosen = bearing.in_turn(paired, turns)
            (details or tell)(bearing.cost_line(paired, timeout, chosen))
            probing = bearing.probe(
                root,
                paired,
                run=lambda argv, cwd, env: run_command(argv, cwd, timeout, extra_env=env),
                timeout=timeout,
                went=lambda number, total: went(f"making sure the tests are real, {number} of {total}"),
                chosen=chosen,
            )
            if rotating:
                try:
                    bearing.write_turns(root, bearing.took_turns(paired, probing.outcomes, chosen, turns))
                except OSError as exc:
                    note(f"the probes' turns could not be kept ({exc}); the next check starts from the goal's order")
            for line in probing.notes:
                note(line)
            # Why a symbol could not be probed is the tool failing to look,
            # said where a dropped claim is said: a warning, never an outcome.
            for each in probing.outcomes:
                if each.outcome == "not probed":
                    note(f"{each.phase}.{each.criterion}: {each.detail}")
            results = discount(results, probing.outcomes, inputs.state, root)
    sealed_ran = sealed_runner.ran if sealed_runner is not None else ()
    commands = runner.ran if runner is not None else ()
    went("writing the report")
    report = build(
        results,
        inputs,
        run_enabled=run_tests,
        proposed=proposed.proposed_for,
        changed=moved,
        probes=probing.outcomes,
        sealed=sealing.criteria,
        timed_out=_timed_out(results, commands, sealed_ran),
        timeout=timeout,
    )
    return Run(
        inputs=inputs,
        proposed=proposed,
        report=report,
        warnings=tuple(warnings),
        commands=commands,
        command_runs=commands,
        probes=probing.outcomes,
        probe_runs=probing.runs,
        sealed_runs=sealed_ran,
        sealed_ran=sealed_ran,
        anchored=anchoring.claims,
        walked=tuple(entry.path for entry in snapshot.files),
        walk_truncated=snapshot.truncated,
        investigated=investigated,
    )


def quoted_argvs(claims: Sequence[Claim]) -> list[tuple[str, ...]]:
    """The distinct commands the claims quote, in order: what a run that may
    run commands will run, counted before the first starts."""
    found: list[tuple[str, ...]] = []
    for claim in claims:
        for evidence in claim.evidence:
            if isinstance(evidence, TestPassesEvidence) and tuple(evidence.argv) not in found:
                found.append(tuple(evidence.argv))
    return found


class CountingRunner(CommandRunner):
    """`verifier.CommandRunner`, telling `went` before each distinct command
    starts -- `running the tests, 3 of 10` -- for the window's status row
    (the plan, item 5). The runs are the runner's own:
    what runs, how, and what is recorded do not change."""

    def __init__(self, root: Path, timeout: float, *, total: int, went: Callable[[str], None]) -> None:
        super().__init__(root, timeout)
        self._total = total
        self._went = went

    def run(self, argv: tuple[str, ...]) -> CommandRun:
        if argv not in self._runs:
            started = len(self._runs) + 1
            self._went(f"running the tests, {started} of {max(started, self._total)}")
        return super().run(argv)


def _lapsed(results: list[ClaimResult], proposed: Proposed, inputs: Inputs, root: Path) -> list[ClaimResult]:
    """`verifier.lapse` over the model's own claims and no others: a quote
    that fails on a file that is still there is a stale reading, never an
    accusation. The model's claims come first in every claim list this
    module builds, so they are the first `len(proposed.claims)` results; a
    check code built from the goal, and a sealed one, are never handed in.
    Nothing quoted -- every run but a deep one -- and nothing is touched."""
    if not proposed.quoted:
        return results
    own = len(proposed.claims)
    return [*lapse(results[:own], proposed.quoted, inputs.state, root), *results[own:]]


def recheck(run: Run, root: Path, *, run_tests: bool, timeout: float, rerun_commands: bool = True) -> Run:
    """The verifier looks again: the same claims, the disk as it is now.

    With `rerun_commands` off (Balanced mode's second look after a save) no
    command is spawned: `ReplayRunner` answers each with the result of the
    last look that ran it (`Run.command_runs`, carried from save to save),
    and a command never run is inconclusive with a detail saying a typed
    check re-runs it.

    No model is involved — the proposal is `run.proposed`, unchanged — so this
    is free, and it is still the verifier's word: a file that appeared since
    turns UNVERIFIED into VERIFIED, a Done line added since that names a path a
    failing claim names turns it CONTRADICTED. What it cannot do is propose a
    claim for anything the model never saw, so a re-checked report may say
    less than a fresh run would; it never says more.

    Claims point at criteria by number, so the goal must be the one the
    proposal was made against: `GoalChanged` otherwise (a rewritten criterion
    with the same number would silently take over the old claims, and a
    command's grounding in its criterion text would be void). The state file
    needs no such guard — the verifier joins Done lines by path each time.
    """
    inputs = load(root)
    if inputs.phases != run.inputs.phases:
        raise GoalChanged(
            "the goal file changed since the proposal was made; run again for a fresh proposal"
        )
    runner: CommandRunner | ReplayRunner | None = None
    if run_tests:
        runner = CommandRunner(root, timeout) if rerun_commands else ReplayRunner(run.command_runs)
    # No walk this time, so the files the claims name are the tree that
    # matters: stamped before the verifier reads and again after.
    # The sealed tests are read from the vault afresh: one sealed or removed
    # since the proposal is the user's act, not the model's. They run again
    # where commands do, and are answered from the last look where not.
    sealing = _sealing(root, inputs, run_tests=run_tests)
    claims = [*run.proposed.claims, *run.anchored, *sealing.claims]
    sealed_runner: vault.Runner | vault.Replay | None = None
    if sealing.claims:
        sealed_runner = (
            vault.Runner(
                root,
                sealing.index,
                run=lambda argv, cwd, env: run_with_retry(argv, cwd, timeout, extra_env=env),
            )
            if rerun_commands
            else vault.Replay(run.sealed_runs)
        )
    before = fingerprint(root, _named(claims))
    try:
        results = verify(claims, inputs.state, root, runner, sealed_runner)  # type: ignore[arg-type]
    finally:
        if sealed_runner is not None:
            sealed_runner.close()
    moved = _moved(root, before, claims, truncated=False)
    results = settle(results, moved, inputs.state, root)
    # Read from the proposal, which every look carries unchanged, so the
    # second re-check after a quoted line is gone still knows it was a quote.
    results = _lapsed(results, run.proposed, inputs, root)
    # No probe runs here: the last full run's outcomes are carried, as
    # `ReplayRunner` carries commands. A carried finding can under-report
    # until the next full run; it never over-reports.
    results = discount(results, run.probes, inputs.state, root)
    sealed_ran = sealed_runner.ran if sealed_runner is not None else ()
    commands = runner.ran if runner is not None else ()
    # What this look answered with: what it ran, or what it replayed.
    answered = commands if isinstance(runner, CommandRunner) else run.command_runs
    sealed_answered = sealed_ran if rerun_commands else run.sealed_runs
    report = build(
        results,
        inputs,
        run_enabled=run_tests,
        proposed=run.proposed.proposed_for,
        changed=moved,
        probes=run.probes,
        sealed=sealing.criteria,
        timed_out=_timed_out(results, answered, sealed_answered),
        timeout=_limit(answered, sealed_answered, timeout),
    )
    return Run(
        inputs=inputs,
        proposed=run.proposed,
        report=report,
        warnings=run.warnings,
        commands=commands,
        # What ran is what the next look replays; when nothing ran, what this
        # look replayed is carried, or the look after it would have no answer.
        command_runs=commands if isinstance(runner, CommandRunner) else run.command_runs,
        probes=run.probes,
        # Carried when nothing ran, so the next look that may not run code
        # still has an answer.
        sealed_runs=sealed_ran if (rerun_commands or not sealing.claims) else run.sealed_runs,
        sealed_ran=sealed_ran,
        anchored=run.anchored,
        investigated=run.investigated,
    )


@dataclass(frozen=True)
class Anchoring:
    """The checks code builds from the goal's own quoted heads and commands."""

    claims: tuple[Claim, ...] = ()
    """At most two per criterion: one holding a `contains` for every quoted
    head no admitted claim of the model's already carries for that file, and
    -- where commands may run -- one holding a `test_passes` for every quoted
    command no admitted claim of the model's already carries."""

    notes: tuple[str, ...] = ()
    """One line per head whose check could not be built, saying why: the
    only reason a line is left `[symbol not claimed]`."""

    open: tuple[tuple[int, int], ...] = ()
    """The criteria with something left for a model to propose
    (`_left_for_a_model`). Empty means every check the goal asks for was
    built by code from the goal's own words, and a run calls no model."""


ANCHORS_SHOWN = 3
"""How many candidate files an ambiguous path's note names before a count."""


def _anchoring(
    root: Path,
    inputs: Inputs,
    proposed: Sequence[Claim],
    *,
    listed: Sequence[str],
    truncated: bool = False,
    run_tests: bool = False,
) -> Anchoring:
    """Build a `contains` check for every definition head the goal quotes,
    on the file the line binds it to, and -- with `run_tests` -- a
    `test_passes` check for every command it quotes. Never raises.

    The pair is the goal's, read by code (`models.symbol_anchors`), so
    whether it is checked must not depend on the model remembering to claim
    it -- the coverage problem, solved the same way: by construction. No
    model has a hand in these claims and the gate has nothing to ground:
    the string is the criterion's own. The verifier judges them like any
    claim, so a head that is gone fails, and a Done line naming its file is
    contradicted, whatever the model said.

    Merged, never duplicated: a head an admitted claim of the model's already
    carries for that file (`models.anchors_of`, the gate's and the report's
    own question) gets no second check. A head the criterion does not quote
    is still the model's to propose, through the guess gate as always.

    The file is the path as written when it is there; else the one listed
    file it is a trailing slice of (`models.py` for `src/samt/models.py`, the
    join's rule); else, when nothing matches, the path as written -- the
    check then fails on a file that does not exist, the plain failure it
    always was. Two cases build nothing and say so: a path that matches
    several files, and a path not found by a walk that was cut short. `listed`
    is the snapshot's files; `truncated` says the walk did not see them all.

    A quoted command is the goal's in the same way (`models.quoted_commands`:
    a backticked span that starts with an allowed runner), so its check is
    built the same way and for the same reason: found live on 2026-10-05,
    where the cap kept three file claims and dropped the one carrying 15.1's
    command, and a trailing slash cost 18.2 its own. Grounding (layer 4 of
    "Command execution") holds by construction -- the argv is a slice of the
    criterion -- and every other layer is the verifier's, unchanged. Only
    with `run_tests`: a capability that is off is not offered (`_sealing`'s
    rule), and the line is `[not run]` without a claim beneath it saying so
    again. Merged like a head: an argv an admitted claim of the model's
    carries on that criterion gets no second claim, and the runner runs one
    argv once whoever asked. Its own claim, apart from the heads': a verdict
    is a property of a claim, and a failed command must not sit on a head
    that is there. A quoted command the token rules refuse
    (`models.refused_commands`: a non-ASCII path, an absolute one) builds
    nothing and is a note saying which token and why.
    """
    claims: list[Claim] = []
    notes: list[str] = []
    left: list[tuple[int, int]] = []
    for p, phase in enumerate(inputs.phases, start=1):
        for c, text in enumerate(phase.criteria, start=1):
            if placeholder(text):
                continue
            said = len(notes)
            anchors = symbol_anchors(text)
            covered = {
                anchor
                for claim in proposed
                if (claim.phase, claim.criterion) == (p, c)
                for evidence in claim.evidence
                if isinstance(evidence, ContainsEvidence)
                for anchor in anchors_of(text, evidence)
            }
            evidence: list[ContainsEvidence] = []
            for anchor in dict.fromkeys(anchors):
                if anchor in covered:
                    continue
                path, symbol = anchor
                bound, why = _bind(root, path, listed, truncated)
                if bound is None:
                    notes.append(f"{p}.{c}: `{symbol}` in {path} not checked: {why}")
                    continue
                try:
                    evidence.append(ContainsEvidence(type="contains", path=bound, text=symbol))
                except ValidationError:
                    notes.append(f"{p}.{c}: `{symbol}` in {path} not checked: it is not evidence samt can build")
            if evidence:
                claims.append(Claim(statement=statement_of(evidence), evidence=evidence, phase=p, criterion=c))
            if not run_tests:
                if askable(text, run_tests) and _left_for_a_model(text, anchors, False, len(notes) > said):
                    left.append((p, c))
                continue
            claimed = {
                tuple(evidence.argv)
                for claim in proposed
                if (claim.phase, claim.criterion) == (p, c)
                for evidence in claim.evidence
                if isinstance(evidence, TestPassesEvidence)
            }
            commands: list[TestPassesEvidence] = []
            for argv in dict.fromkeys(quoted_commands(text)):
                if argv in claimed:
                    continue
                try:
                    commands.append(TestPassesEvidence(type="test_passes", argv=argv))
                except ValidationError:
                    notes.append(f"{p}.{c}: `{' '.join(argv)}` not run: it is not a command samt can build")
            # A command the token rules refuse is said, never dropped in
            # silence: `pytest tests/اختبار.py` in a goal written in Arabic
            # (piece 9 of the plan).
            for span, why in refused_commands(text):
                notes.append(f"{p}.{c}: `{span}` not run: {why}")
            if commands:
                claims.append(Claim(statement=statement_of(commands), evidence=commands, phase=p, criterion=c))
            if _left_for_a_model(text, anchors, True, len(notes) > said):
                left.append((p, c))
    return Anchoring(claims=tuple(claims), notes=tuple(notes), open=tuple(left))


def needs_a_model(
    root: Path, inputs: Inputs, *, run_tests: bool, listed: Sequence[str], truncated: bool = False
) -> bool:
    """Would a full run call the model? The one rule `full_run` follows, and
    the one `samt watch` asks before it states what `shift+c` costs. No when
    the goal leaves the proposer nothing to ask (`nothing_to_check`: a goal of
    placeholders, or of commands without `--run-tests`), and no when code
    builds every check the goal asks for (`Anchoring.open` is empty). Reads
    the goal and checks paths; calls nothing."""
    if nothing_to_check(inputs, run_tests):
        return False
    return bool(_open(root, inputs, run_tests=run_tests, listed=listed, truncated=truncated))


def _open(
    root: Path, inputs: Inputs, *, run_tests: bool, listed: Sequence[str], truncated: bool = False
) -> tuple[tuple[int, int], ...]:
    """The criteria left for a model, asked with no model's claims to merge
    into (`Anchoring.open`): the ones a plain run sends the whole goal to a
    model for, and the only ones an investigation is asked about."""
    return _anchoring(root, inputs, [], listed=listed, truncated=truncated, run_tests=run_tests).open


def _left_for_a_model(criterion: str, anchors: Sequence[tuple[Path, str]], run_tests: bool, noted: bool) -> bool:
    """Does this criterion still hold something only a model would claim?

    No, when code built every check its words ask for: it quotes a head or
    (where commands may run) a command, every head bound to a file, a line
    that reads like a command result quotes the command in backticks, and
    every file it quotes is the file of a head. Anything else errs toward
    asking: prose nothing anchors, a command outside backticks or off the
    runner list, a head code could not bind (`noted`), a bare `` `path`
    exists `` -- a model's `file_exists` is the only check that line gets.
    A file named outside backticks is prose, as an unquoted symbol is.
    Not a verdict: a property of the line's words and of what could be built.
    """
    commands = quoted_commands(criterion)
    if noted or not (anchors or (run_tests and commands)):
        return True
    if command_shaped(criterion) and not commands:
        return True
    heads = [path for path, _ in anchors]
    return any(not any(same_tail(path, head) for head in heads) for path in quoted_files(criterion))


def _resolved(model: str | None, root: Path, client: Any = None) -> tuple[Resolution, Any]:
    """The model a call from `full_run` goes to and the client it goes
    through, both settled before anything about the call is printed
    (the plan, Part 3, and the no-key case decided 2026-10-21):
    nothing resolving is `ProposerError` with the one message, and no key
    for the row is `ProposerError` with the other (`proposer.missing_key`,
    raised by `make_client`, the one place a key is read for a call), so no
    price line, no measured note and no refusal naming `(no model: ...)` as
    a model ever reach the screen. `model` given (the measure, a replay) is
    the model; `client` given is the client, and none is built."""
    found = resolution(model, root=root)
    if found.model == UNNAMED:
        raise ProposerError(no_model(found, selected(root), root))
    if client is None:
        client = proposer_module.make_client()
    return found, client


NO_MODEL = "no model called: code checks every criterion in FINAL_RESULT.md from the commands and symbols it quotes"


def _no_model_line(inputs: Inputs, run_tests: bool) -> str:
    """The stderr line of a run that had nothing to ask a model, said
    through `tell` where no `free` is given: the pre-commit's, the MCP
    log's. `samt .` says it as one screen line (`free_screen`)."""
    written = [text for phase in inputs.phases for text in phase.criteria if not placeholder(text)]
    checked = sum(1 for text in written if askable(text, run_tests))
    held = len(written) - checked
    if not held:
        return f"{NO_MODEL} ({checked})"
    verb = "names a command result and is" if held == 1 else "name a command result and are"
    return f"{NO_MODEL} ({checked}; {held} more {verb} not run without --run-tests)"


def _bind(root: Path, path: Path, listed: Sequence[str], truncated: bool) -> tuple[str | None, str]:
    """The file a quoted head is checked on, or None and why not."""
    written = path.as_posix()
    try:
        if (root / written).is_file():
            return written, ""
    except OSError:
        pass
    matches = [name for name in listed if same_tail(type(path)(name.replace("\\", "/")), path)]
    if len(matches) == 1:
        return matches[0].replace("\\", "/"), ""
    if len(matches) > 1:
        shown = ", ".join(matches[:ANCHORS_SHOWN])
        if len(matches) > ANCHORS_SHOWN:
            shown += f" and {len(matches) - ANCHORS_SHOWN} more"
        return None, f"{written} is {len(matches)} files ({shown}); write the path in full"
    if truncated:
        return None, f"{written} was not found, and the walk of the project was cut short; write the path in full"
    return written, ""


@dataclass(frozen=True)
class Sealing:
    """The sealed tests that belong to the goal as it stands, as the run
    needs them."""

    index: vault.Index
    criteria: tuple[tuple[int, int], ...] = ()
    """Every criterion a sealed test is kept for: without `--run-tests` the
    report has these as not run, never met."""

    claims: tuple[Claim, ...] = ()
    """One claim per sealed test, built by code -- only where commands may
    run. A capability that is off is not offered."""

    notes: tuple[str, ...] = ()


def _sealing(root: Path, inputs: Inputs, *, run_tests: bool) -> Sealing:
    """Read the vault and build the sealed claims for this goal. Never
    raises: a vault that cannot be read is a note, and no sealed test runs.

    The claims carry nothing of the tests -- an id and the subject paths
    fixed when each was sealed -- and no model had a hand in them: this is
    the one place a `sealed_test` is ever built. A test whose criterion was
    rewritten matches nothing and is not run; the note says how many.
    """
    index, problem = vault.read(root)
    matched, orphans = vault.for_goal(index, inputs.phases)
    matched = [
        (p, c, sealed)
        for p, c, sealed in matched
        if not placeholder(inputs.phases[p - 1].criteria[c - 1])
    ]
    notes = [problem] if problem else []
    if orphans:
        noun = "sealed test no longer matches" if len(orphans) == 1 else "sealed tests no longer match"
        notes.append(
            f"{len(orphans)} {noun} any criterion in the goal and did not run (samt seal --list)"
        )
    claims = tuple(
        Claim(
            statement=SEALED_STATEMENT.format(phase=p, criterion=c),
            evidence=[SealedTestEvidence(type="sealed_test", id=sealed.id, subjects=sealed.subjects)],
            phase=p,
            criterion=c,
        )
        for p, c, sealed in matched
    )
    return Sealing(
        index=index,
        criteria=tuple((p, c) for p, c, _ in matched),
        claims=claims if run_tests else (),
        notes=tuple(notes),
    )


def _killed(run: CommandRun) -> float | None:
    """The limit the run (or its retry) was killed at, or None."""
    if run.timed_out is not None:
        return run.timed_out
    return run.retry.timed_out if run.retry is not None else None


def _timed_out(
    results: Sequence[ClaimResult],
    commands: Sequence[CommandRun],
    sealed: Sequence[tuple[str, CommandRun]],
) -> list[tuple[int, int]]:
    """The criteria with an inconclusive command or sealed-test check whose
    run was killed at the limit, for the report's header (`Report.timed_out`).
    The verifier already made those checks inconclusive; this only names
    them. A probe that timed out is `not probed` and is not here."""
    argvs = {command.argv for command in commands if _killed(command) is not None}
    ids = {identifier for identifier, run in sealed if _killed(run) is not None}
    found: list[tuple[int, int]] = []
    for result in results:
        for check in result.checks:
            evidence = check.evidence
            if not check.inconclusive:
                continue
            if (isinstance(evidence, TestPassesEvidence) and tuple(evidence.argv) in argvs) or (
                isinstance(evidence, SealedTestEvidence) and evidence.id in ids
            ):
                found.append((result.claim.phase, result.claim.criterion))
    return sorted(set(found))


def _limit(
    commands: Sequence[CommandRun], sealed: Sequence[tuple[str, CommandRun]], timeout: float
) -> float:
    """The limit a replayed run was killed at, when a look carried it: a
    re-check under another `--timeout` must not name the wrong one. Else
    this look's own limit."""
    for run in [*commands, *(run for _, run in sealed)]:
        killed = _killed(run)
        if killed is not None:
            return killed
    return timeout


def _named(claims: Sequence[Claim]) -> list[str]:
    """Every path the claims' evidence names, one spelling each."""
    return [path.as_posix() for claim in claims for path in evidence_paths(claim)]


def _moved(
    root: Path, before: dict[str, Stamp], claims: Sequence[Claim], *, truncated: bool
) -> list[str]:
    """The paths that changed between `before` and now: everything stamped
    then, plus every file the claims name -- a path the walk did not list may
    have appeared since (unless the walk was `truncated`: then it is unknown,
    not new)."""
    after = fingerprint(root, [*before, *_named(claims)])
    return changed(before, after, truncated=truncated, casefold=casefolds(root))


def pipeline(
    root: Path, *, run_tests: bool, timeout: float, warn: Callable[[str], None]
) -> Report:
    """`full_run`, keeping only the report: what the MCP `report` tool needs.
    It records no history — a run is written down where it is printed for a
    human, not everywhere a report is built."""
    return full_run(root, run_tests=run_tests, timeout=timeout, warn=warn).report


def record(
    root: Path,
    run: Run,
    *,
    source: Literal["cli", "watch"],
    run_tests: bool,
    write: Callable[..., history.Written] | None = None,
    ledger_source: ledger.Source | None = None,
) -> tuple[str, ...]:
    """Append a completed run to `.samt/history/`; return what to tell the user.

    Never raises and never changes an outcome: a run's verdicts are the disk's
    word, and whether they could be written down afterwards leaves every
    verdict and every exit code exactly as it was. `write` is a parameter so a
    caller can inject a failing one; it is resolved when called, not bound as a
    default, so patching `history.write` reaches this too.

    Only a completed *full* run is recorded. A re-check (`recheck`) is the same
    claims looked at again, and the MCP tools serve a report to a chat model;
    neither is a run a human asked to see, and history counts those.

    The lines the window's footer shows; `samt .` arranges the same facts
    into its result section (`recorded`, `result_section`).
    """
    return recorded(root, run, source=source, run_tests=run_tests, write=write, ledger_source=ledger_source).lines()


@dataclass(frozen=True)
class Recorded:
    """What `recorded` did and has to say, kept apart by kind so that each
    screen can place it: the ledger's lines (`spent`), the notices and the
    canary's (`notices`), the record of work's (`work`), and the history
    entry written (`written`, with how many entries the directory now
    keeps) or why not (`problem`)."""

    spent: tuple[str, ...] = ()
    notices: tuple[str, ...] = ()
    work: tuple[str, ...] = ()
    written: history.Written | None = None
    kept: int = 0
    problem: str | None = None
    root: Path = Path(".")

    def lines(self) -> tuple[str, ...]:
        """`record`'s lines, in the order they always came: the ledger's,
        the notices, the record of work's, then the history's."""
        lines = [*self.spent, *self.notices, *self.work]
        if self.problem is not None:
            return (*lines, self.problem)
        assert self.written is not None
        if self.written.created:
            lines.append(history.created_note(self.root))
        return (*lines, *self.written.notes)

    def recorded_lines(self) -> tuple[str, ...]:
        """The result section's last lines: what pruning said, then where
        the run went -- `Recorded in .samt/history` with how many runs it
        keeps, or, on the first run, that the directory is new and
        git-ignored -- or why it was not recorded."""
        where = f"{history.DIRECTORY}/{history.RUNS}"
        if self.problem is not None:
            return (f"Not recorded in {where}: {self.problem.removeprefix('history not written: ')}",)
        assert self.written is not None
        if self.written.created:
            last = f"Recorded in {where}, new and git-ignored; `samt history` reads it"
        else:
            last = f"Recorded in {where} ({screen.plural(self.kept, 'run')} kept)"
        return (*self.written.notes, last)


def recorded(
    root: Path,
    run: Run,
    *,
    source: Literal["cli", "watch"],
    run_tests: bool,
    write: Callable[..., history.Written] | None = None,
    ledger_source: ledger.Source | None = None,
) -> Recorded:
    """`record`'s work, its facts kept by kind (`Recorded`). Never raises and
    never changes an outcome, as `record` promises."""
    spent = spend(root, run, source=ledger_source or source)
    # The notices first, against the runs already on disk: a run must never
    # be its own baseline. They are lines to say, like everything here.
    files = _stamps(root, run)
    notices = (*_notices(root, run, source=source, run_tests=run_tests, files=files), *_canaries(root, run))
    work = tuple(_record_work(root, run))
    said = Recorded(spent=spent, notices=notices, work=work, root=root)
    try:
        written = (write or history.write)(
            root,
            run.report,
            source=source,
            run_tests=run_tests,
            model=run.proposed.model,
            tokens=run.proposed.usage,
            cost=run.proposed.cost,
            files=files,
        )
    except OSError as exc:
        return replace(said, problem=f"history not written: {exc}")
    except Exception as exc:  # a bug here must not lose a report that is ready
        return replace(said, problem=f"history not written: {exc!r}")
    try:
        kept = sum(1 for _ in written.path.parent.glob(f"*{history.SUFFIX}"))
    except OSError:
        kept = 0
    return replace(said, written=written, kept=kept)


def _stamps(root: Path, run: Run) -> dict[str, history.FileStamp] | None:
    """The test files the goal's commands name, as they are now, for the
    entry (`history.stamps`). None when they could not be taken: an entry
    without stamps is a baseline for nothing, and never a failed run."""
    try:
        return history.stamps(root, run.report)
    except Exception:  # a courtesy on the entry; the report is already built
        return None


def _notices(
    root: Path,
    run: Run,
    *,
    source: Literal["cli", "watch"],
    run_tests: bool,
    files: dict[str, history.FileStamp] | None,
) -> list[str]:
    """What this run differs in from the runs before it (`history.notices`):
    a test file that changed since its criterion was last met, a criterion
    reworded since then, one met in the previous run and failing in this one.

    Called after the report is built, with the report frozen, and returns
    lines for stderr or the window's footer -- never stdout, never the
    `Report`. Display only (docs/boundaries/history.md, "History notices"):
    no verdict, tag, count or exit code can depend on what was read here, and
    a past that cannot be read is no notice at all, never a failed run.
    """
    try:
        earlier, _ = history.read(root, last=history.LOOKBACK)
        if not earlier:
            return []
        current = history.entry_now(
            root, run.report, source=source, run_tests=run_tests, files=files
        )
        # Said once per file, the loss first (`history.said`); `samt history`
        # keeps one line per criterion.
        return [f"notice: {line}" for line in history.said(history.notices(current, earlier))]
    except Exception:  # reading the past is fail-open
        return []


def _record_work(root: Path, run: Run) -> list[str]:
    """This run's line in the record of work `samt agents` reads
    (`baseline.work`): the files attributed to each criterion, stamped,
    never a verdict. Only for a project with a baseline -- no run before one
    is ever read -- and after the report is frozen. Lines to say, like
    everything in `record`: a record that cannot be written is a note, never
    a failed run, and nothing here can reach the report."""
    try:
        if not baseline.exists(root):
            return []
        line = baseline.work(root, run.report, run.walked, commit=history.head(root))
        return [f"record of work: {note}" for note in baseline.append(root, line)]
    except OSError as exc:
        return [f"record of work not written: {exc.strerror or exc}"]
    except Exception as exc:  # a courtesy for a later command; the report is ready
        return [f"record of work not written: {exc!r}"]


CANARY_FILES_SHOWN = 3
"""How many files a canary notice names before a count."""


def _canaries(root: Path, run: Run) -> list[str]:
    """A sealed test's canary found in the project's files: the test was read
    and its text copied (`vault.leaks`, over the files this run walked).

    A notice like the ones above it, by the same rules
    (docs/boundaries/sealed.md): lines for stderr or the window's footer,
    never stdout and never the `Report`; no verdict, tag, count or exit code
    can depend on it; and a search that cannot be made is no notice, never a
    failed run. The line names the criterion and the files -- never the
    canary, and never the sealed file. It finds copied text only: a test that
    was read and rewritten carries no mark.
    """
    try:
        index, _ = vault.read(root)
        if not any(each.canary for each in index.tests):
            return []
        matched, _ = vault.for_goal(index, run.inputs.phases)
        label = {sealed.id: f"{p}.{c}" for p, c, sealed in matched}
        found: dict[str, list[str]] = {}
        for sealed, path in vault.leaks(root, index, run.walked):
            found.setdefault(sealed.id, []).append(path)
        lines: list[str] = []
        for identifier, paths in found.items():
            paths = sorted(paths)
            shown = " and ".join(paths[:CANARY_FILES_SHOWN])
            if len(paths) > CANARY_FILES_SHOWN:
                shown += f" and {len(paths) - CANARY_FILES_SHOWN} more"
            if identifier in label:
                who, again = f"the sealed test for {label[identifier]}", "seal the criterion again"
            else:
                who = f"a sealed test that no longer matches the goal (id {identifier})"
                again = "seal its criterion again"
            lines.append(
                f"notice: {who} was read and copied from: its marker is in {shown} -- {again} (samt seal)"
            )
        if run.walk_truncated:
            lines.append(
                "notice: the walk of the project was cut short, so not every file was searched "
                "for a copy of a sealed test"
            )
        return lines
    except Exception:  # a courtesy beside the report, like every notice
        return []


def staleness(root: Path) -> str | None:
    """How far HEAD has moved since the last full run, as one line for the
    window's header (`history.staleness`), or None. Here so that `watch.py`
    can ask without importing the history module; never raises."""
    try:
        return history.staleness(root)
    except Exception:
        return None


def spend(root: Path, run: Run, *, source: ledger.Source) -> tuple[str, ...]:
    """Put a run's model call and every command it ran in the ledger
    (protection 6); return the notes, if the ledger could not be written.

    Every path that builds a `Run` calls this -- `record` for `samt .` and the
    window, the MCP server for its `report` tool, the pre-commit for its run --
    so the ledger is complete where history is deliberately not. Never raises
    and never changes an outcome.
    """
    notes: list[str] = []
    # An investigation's calls are already there, one line each, written as
    # they returned (`investigator`): a second line would count them twice.
    if run.proposed.model is not None and not run.investigated:
        # The trust file read afresh for the price, as every door reads it.
        consent, _ = load_trust(root)
        note = ledger.append(
            root,
            ledger.call(
                root,
                "propose",
                source=source,
                model=run.proposed.model,
                tokens=run.proposed.usage,
                cost=run.proposed.cost,
                retries=run.proposed.retries,
                price=typed_price(consent, run.proposed.model, root),
            ),
        )
        if run.proposed.retries:
            notes.append(retried_line(run.proposed.model, run.proposed.retries))
        if note:
            notes.append(note)
    notes.extend(spend_commands(root, run.commands, source=source))
    notes.extend(spend_probes(root, run.probe_runs, source=source))
    notes.extend(spend_sealed(root, run.sealed_ran, source=source))
    return tuple(notes)


def spend_commands(root: Path, commands: tuple[CommandRun, ...], *, source: ledger.Source) -> tuple[str, ...]:
    """One ledger line per command started -- a failed command's retry is a
    line of its own; a re-check's commands go through here too, since a
    command ran whether or not a report was recorded."""
    notes: list[str] = []
    for command in commands:
        for attempt, retry in ((command, False), (command.retry, True)):
            if attempt is None:
                continue
            if attempt.problem is not None and attempt.exit_code is None and attempt.seconds is None:
                continue  # never started: nothing ran, nothing to account for
            note = ledger.append(
                root,
                ledger.call(
                    root,
                    "command",
                    source=source,
                    argv=attempt.argv,
                    exit_code=attempt.exit_code,
                    seconds=attempt.seconds,
                    retry=retry,
                    # The command's own moment, not the record's: twelve commands
                    # stamped with one time made a timeline unreadable.
                    now=_started(attempt.started_at),
                ),
            )
            if note:
                notes.append(note)
    return tuple(notes)


def spend_sealed(
    root: Path, runs: tuple[tuple[str, CommandRun], ...], *, source: ledger.Source
) -> tuple[str, ...]:
    """One ledger line per run of a sealed test on a copy -- a failed run's
    retry is a line of its own -- each carrying the test's id and nothing
    else of it (protection 6)."""
    notes: list[str] = []
    for identifier, first in runs:
        for attempt, retry in ((first, False), (first.retry, True)):
            if attempt is None:
                continue
            if attempt.problem is not None and attempt.exit_code is None and attempt.seconds is None:
                continue
            note = ledger.append(
                root,
                ledger.call(
                    root,
                    "command",
                    source=source,
                    argv=attempt.argv,
                    exit_code=attempt.exit_code,
                    seconds=attempt.seconds,
                    retry=retry,
                    sealed=identifier,
                    now=_started(attempt.started_at),
                ),
            )
            if note:
                notes.append(note)
    return tuple(notes)


def spend_probes(
    root: Path, runs: tuple[tuple[str, CommandRun], ...], *, source: ledger.Source
) -> tuple[str, ...]:
    """One ledger line per run a load-bearing probe made on the copy, each
    naming what it was probing: the user's tests ran, so it is recorded
    (protection 6). A run that never started leaves no line."""
    notes: list[str] = []
    for label, attempt in runs:
        if attempt.problem is not None and attempt.exit_code is None and attempt.seconds is None:
            continue
        note = ledger.append(
            root,
            ledger.call(
                root,
                "command",
                source=source,
                argv=attempt.argv,
                exit_code=attempt.exit_code,
                seconds=attempt.seconds,
                probe=label,
                now=_started(attempt.started_at),
            ),
        )
        if note:
            notes.append(note)
    return tuple(notes)


def _started(stamp: str | None) -> datetime | None:
    """`Run.started_at` as an aware instant for the ledger; None keeps `now`."""
    if stamp is None:
        return None
    try:
        return datetime.strptime(stamp, STARTED_AT).replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def warning_lines(proposed: Proposed) -> list[str]:
    """One line per note about the proposal as a whole, then one per pruned
    evidence and per dropped claim, in claim order.

    Nothing for a command dropped because commands may not run: that is the
    user's flag, not the model's mistake, and the report already says once,
    per criterion, `[not run: pass --run-tests]`. Ten warnings saying the
    same thing would bury the one that matters.
    """
    total = len(proposed.claims) + len(proposed.rejected) + proposed.merged_away
    lines: list[tuple[int, str]] = [(-1, note) for note in proposed.notes]
    for each in proposed.pruned:
        if each.reason == RUN_OFF:
            continue
        what = (
            f"contains evidence {each.text!r} in {each.path}"
            if each.path is not None
            else f"the command `{each.text}` (a test command from this project, run on this machine)"
        )
        lines.append(
            (each.index, f"claim {each.index + 1} of {total}: dropped {what} -- {each.reason}")
        )
    for each in proposed.rewritten:
        lines.append(
            (
                each.index,
                f"claim {each.index + 1} of {total}: statement replaced by its evidence, "
                f"it {each.reason}; the model wrote {each.statement!r}",
            )
        )
    for each in proposed.rejected:
        lines.append((each.index, f"dropped claim {each.index + 1} of {total}: {each.reason}"))
    ordered = [line for _, line in sorted(lines, key=lambda pair: pair[0])]
    if proposed.merged:
        # One line for the run, not one per repeat: a check made once is not
        # the model's mistake worth a warning each.
        count = len(proposed.merged)
        noun = "check" if count == 1 else "checks"
        them = "it" if count == 1 else "them"
        where = ", ".join(f"{p}.{c}" for p, c in dict.fromkeys(proposed.merged))
        ordered.append(f"{count} repeated {noun} merged into the claim that makes {them} first: {where}")
    return ordered


def _warn(line: str, *, say: Callable[..., None] = emit) -> None:
    say(f"samt: warning: {line}", file=sys.stderr)


def _tell(line: str, *, say: Callable[..., None] = emit) -> None:
    """A line that is neither a warning nor an outcome: what is about to
    happen and what it will cost in time. Flushed, so it is on screen before
    the wait it announces."""
    say(f"samt: {line}", file=sys.stderr, flush=True)


# --- a command's questions and lines: the terminal's, or a pane's ------------------


PICK_ENTER = "Enter chooses the one marked ▸"
"""A choice's question in the window, whatever the question at a terminal
is: the rows move with ↑↓, and "Your choice?" under them read as if
something had to be typed (the walkthrough of 2026-11-10). Never drawn since
2026-11-13 (the walkthrough: a line under every list): the last row stands
on the field's row, and the hints row says what Enter does."""


@dataclass(frozen=True)
class Talk:
    """Where a command's questions are read and its lines printed: the terminal on the
    command line (`at_terminal`), a pane in the window. Each interactive
    command's body takes one, so the window runs the same body the command
    line runs and only where a question is read and a line is printed
    differs.

    `say` takes what `print` takes, so on the command line every line keeps
    its stream and its bytes; a pane shows both streams, in order. `ask` and
    `ask_secret` return the line typed without its ending and raise
    `EOFError` at end of input, as `setup.read_line` does, and each body
    already decides what a non-answer means; `ask_secret` draws nothing of
    what is typed. `tty` is the body's answer to `setup.interactive()`:
    true in the window, which only exists at a terminal. Protection 8
    (`setup.terminal`) is not a field: it is asked of stdin where a call is
    permitted, wherever the body runs.

    The methods are the line shapes the commands print with (`_warn`,
    `_tell`, ...), said through `say`."""

    ask: Callable[[str], str]
    say: Callable[..., None]
    ask_secret: Callable[[str], str]
    tty: bool
    waiting: Callable[[], bool] | None = None
    """Whether the rest of a paste is already waiting to be read, for
    `screen.paragraph`; None is its own look at the terminal's buffer. A pane
    has no such buffer, and what a console holds there is keys for the window."""
    progress: Callable[[str], None] | None = None
    """Where a command that runs for minutes is now, in a few words, for the
    window's status line (`samt measure`: which sample project); None at a
    terminal, where its progress lines are the screen itself."""
    keep: Callable[[str, str], None] | None = None
    """The window's (step 16 of the plan): what a body run
    without `--details` prints -- the first text, which the pane shows --
    beside what `--details` would have printed in its place, which the pane
    keeps folded beneath the lines it belongs under for the run that just
    ended. None at a terminal: the flag decides there, and nothing is kept."""
    budget: bool = True
    """False: a paid step asks even within the daily budget (`budgeted`) --
    the window's, for an action the chat picked by a model whose picks are
    not measured yet (item 5 of the plan)."""
    pick: Callable[[str, tuple[str, ...], int, tuple[str, ...]], str] | None = None
    """The window's (the guide, the plan): a choice
    among `rows` drawn as rows with a mark, ↑↓ moving it, Enter answering the
    row marked -- as its letter where the rows have letters, a letter
    answering at one press (the plan, item 1), else as its
    number. None at a terminal: the rows are printed with their letters, or
    numbered, and the line typed is read (`choose`)."""
    page: Callable[[], None] | None = None
    """The window's: a new screen starts here, and the pane shows only what
    comes after. None at a terminal, where the screens follow one another."""
    hint: Callable[[str], None] | None = None
    """The window's: what the keys do on the screen just begun, for its hints
    row. None at a terminal, where the question says it."""
    mark: Callable[[str], None] | None = None
    """The window's: where the screen just begun stands, for the header's
    right side (the guide's `step 2 of 3`). None at a terminal."""
    status: Callable[[str], None] | None = None
    """The window's: the status row of the screen just begun, or what it
    says now (a call's price before the call). None at a terminal, where
    `new_screen` says it as a line."""
    field: Callable[[str, str], None] | None = None
    """The window's: the next question's field, its placeholder (an example,
    gone at the first key) and the value it holds to edit. None at a
    terminal, where `example` says the example on its own line."""
    note: Callable[[str], None] | None = None
    """The window's: something just said about the screen before (a key
    stored, the scaffold written), on the status row until the next key or a
    few seconds (`watch.SAID_SECONDS`). None at a terminal, where it was a
    line of its own when it happened."""

    def choose(
        self, question: str, rows: Sequence[str], default: int = 0, letters: Sequence[str] = (), *, shown: str | None = None
    ) -> int:
        """One of `rows`, by its index: Enter alone is `default`, a row's
        letter (`letters`, one per row, when given) or its number picks it,
        anything else is asked again. At a terminal the rows are printed
        first, each after its letter or its number; in the window they are
        drawn with a mark, and a letter answers at one press -- `shown`, when
        given, drawn above them as their question (`screen.choice_words`).
        End of input is `EOFError`, as from `ask`."""
        rows, letters = tuple(rows), tuple(letter.lower() for letter in letters)
        if self.pick is None:
            return screen.choose(self.ask, self.say, question, rows, default, letters)
        if letters and len(letters) != len(rows):
            raise ValueError("one letter per row")
        while True:
            # Rows moved with the arrows: the line says what Enter does,
            # never a question that reads as if something must be typed.
            answer = self.pick(shown or PICK_ENTER, rows, default, letters).strip()
            if not answer:
                return default
            if answer.lower() in letters:
                return letters.index(answer.lower())
            if answer.isdigit() and 1 <= int(answer) <= len(rows):
                return int(answer) - 1
            self.say(f"{screen.INDENT}{screen.either_of(letters) if letters else f'a number from 1 to {len(rows)}'}")

    def new_screen(self, keys: str = "", *, mark: str = "", status: str = "") -> None:
        """A screen begins: in the window the pane starts again, `keys` go to
        its hints row, `mark` to the header and `status` to its status row;
        at a terminal one empty line between screens, then the mark, a line
        of its own when there is one (the status is the caller's to say, where
        a terminal reads it: `guide_screen` says it above the question's
        prompt)."""
        if self.page is not None:
            self.page()
        else:
            self.say("")
            if mark:
                self.say(mark)
        if self.hint is not None:
            self.hint(keys)
        if self.mark is not None:
            self.mark(mark)
        if self.status is not None:
            self.status(status)

    def flash(self, words: str) -> None:
        """`words` on the window's status row for a moment (`note`); nothing
        at a terminal, where the line was said when it happened."""
        if words and self.note is not None:
            self.note(words)

    def example(self, words: str, *, value: str = "") -> None:
        """The next field's example and the value it holds: the window's
        placeholder and value; at a terminal the example on the line before
        `> ` (the question shape), and nothing for the value, which the
        question says."""
        if self.field is not None:
            self.field(words, value)
        elif words:
            self.say(f"{screen.INDENT}For example: {words}")

    def door(self, command: str, *, terminal: str | None = None, window: str | None = None) -> str:
        """The words a line tells a person to run `command` with (item 9 of
        the plan): at a terminal the line's own
        bytes, the command in backticks by default; in the window the place
        that runs it (`screen.door`, the window's `watch.DOORS`), so no pane
        names a command typed in a terminal for what the window does."""
        return screen.door(command, terminal=terminal, window=window)

    def more(self, details: bool) -> "Talk":
        """The `Talk` a line only `--details` prints goes through: this one
        under the flag; without it, one that prints nothing and hands the
        window what it would have printed, beneath the line said last."""
        if details:
            return self
        return replace(self, say=self._kept)

    def either(self, details: bool, plain: str, full: str, *, kept: str | None = None, **printed: Any) -> None:
        """`plain`, or `full` under `--details`, said as `print` takes them;
        without the flag the window keeps `full` beside `plain`, so what
        `--details` adds or puts in a line's place opens beneath it. `kept`
        is `full` with each added block moved beneath its own count line
        where `--details` prints the blocks together (the drops beneath how
        many were dropped, the record of work beneath where it was recorded)."""
        if details:
            self.say(full, **printed)
            return
        self.say(plain, **printed)
        if self.keep is not None:
            end = printed.get("end", "\n")
            self.keep(plain + end, (full if kept is None else kept) + end)

    def ask_either(self, details: bool, plain: str, full: str) -> str:
        """`ask` with a screen for its prompt (the draft's offer): `plain`,
        or `full` under `--details`. In the window the screen's lines are
        said, what `--details` adds to them kept, and the question asked on
        its own line -- the pane shows what `ask(plain)` shows."""
        if details:
            return self.ask(full)
        if self.keep is None or "\n" not in plain:
            return self.ask(plain)
        head, _, question = plain.rpartition("\n")
        self.either(False, head, full.rpartition("\n")[0], file=sys.stderr, flush=True)
        return self.ask(question)

    def _kept(self, *objects: object, sep: str | None = " ", end: str | None = "\n", file: object = None, flush: bool = False) -> None:
        if self.keep is not None:
            text = (" " if sep is None else sep).join(str(each) for each in objects) + ("\n" if end is None else end)
            self.keep("", text)

    def went(self, words: str) -> None:
        """Where the command is now, to the window's status line; nothing at a terminal."""
        if self.progress is not None:
            self.progress(words)

    def warn(self, line: str) -> None:
        _warn(line, say=self.say)

    def tell(self, line: str) -> None:
        _tell(line, say=self.say)

    def running(self, text: str) -> None:
        _running(text, say=self.say)

    def rounds(self, line: str) -> None:
        _rounds(line, say=self.say)

    def lines(self, lines: Sequence[str]) -> None:
        _say(lines, say=self.say)

    def body(self, text: str) -> None:
        _say_body(text, say=self.say)

    def text(self, text: str, *, source: str) -> None:
        _say_text(text, source=source, say=self.say)


def at_terminal() -> Talk:
    """The command line's `Talk`: `setup.read_line`, `print`,
    `setup.read_secret`, and whether a person is at the terminal now."""
    return Talk(ask=read_line, say=emit, ask_secret=setup_module.read_secret, tty=setup_module.interactive())


def converse(body: Callable[[Talk], None], talk: Talk) -> int:
    """A command's body run with `talk`, for the window: its exit code, the
    one `typer.Exit` carries or 0 when it returns. Anything else it raises
    is raised: a bug, which the window keeps for stderr."""
    try:
        body(talk)
    except typer.Exit as exc:
        return exc.exit_code
    return EXIT_OK


def _tell_wrapped(text: str) -> None:
    """`text` on stderr as `samt:` lines no wider than 80 columns, broken
    between words (2026-10-12: the first minute's lines, a terminal or not,
    are read by a beginner at a plain terminal's width)."""
    import textwrap

    for line in textwrap.wrap(text, width=74, break_long_words=False, break_on_hyphens=False):
        emit(f"samt: {line}", file=sys.stderr)


def _utf8(stream: TextIO) -> None:
    """Make `stream` UTF-8 where it can be reconfigured; leave anything else alone.

    Windows consoles default to a legacy codepage that cannot encode the em
    dashes people put in phase titles, and the report passes user text through
    untouched. Elsewhere this is a no-op in effect.
    """
    reconfigure = getattr(stream, "reconfigure", None)
    if reconfigure is None:
        return
    try:
        reconfigure(encoding="utf-8")
    except (ValueError, OSError):
        pass  # a closed or exotic stream is not worth failing the run over


# --- samt mcp -----------------------------------------------------------------

mcp_app = typer.Typer(add_completion=False, pretty_exceptions_show_locals=False)


@mcp_app.command()
def mcp(
    root: RootArgument = Path("."),
    run_tests: RunTestsOption = False,
    timeout: TimeoutOption = None,
) -> None:
    """Serve Samt to an MCP client (Claude Code, Cursor) over stdio.

    Five read-only tools over the project in ROOT: report, snapshot, goal,
    state and check_claim. Local only -- no network port, no account. The
    server serves this one project for its lifetime; no tool can point it
    elsewhere.

    --run-tests is decided here, at launch, and nowhere else: no tool
    argument, chat message, environment variable or file in the project can
    turn command execution on. To change it, relaunch.

    Credentials as for `samt check`: the selected provider's key from the
    environment or ROOT/.env. The key is used by the server process and
    never leaves it.
    """
    _utf8(sys.stderr)  # stdout is the protocol's; the SDK owns it
    if not root.is_dir():
        emit(f"samt: {root} is not a directory", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)
    # The launch flags, or the project's standing answers -- read here, once.
    consent, run_tests = consent_for(root, run_tests)
    # Lazy on purpose: `samt .` never loads the MCP SDK.
    from samt.server import serve

    serve(root, run_tests=run_tests, timeout=timeout_for(consent, timeout))


# --- samt sync ----------------------------------------------------------------

sync_app = typer.Typer(add_completion=False, pretty_exceptions_show_locals=False)


@sync_app.command()
def sync(
    root: RootArgument = Path("."),
    write: Annotated[
        bool,
        typer.Option(
            "--write",
            help=(
                "Write the block into ROOT/PROJECT_STATE.md (creating the file, "
                "with empty sections, if there is none). Without this flag "
                "nothing is written: one screen says what would change "
                "(--details shows the diff) and the exit code says whether "
                "there is a change."
            ),
        ),
    ] = False,
    details: DetailsOption = False,
) -> None:
    """Keep the part of PROJECT_STATE.md samt keeps: files, directories, counts.

    The result is one fenced block (`<!-- samt:derived begin -->` ... `<!--
    samt:derived end -->`), replaced where it stands or appended once at the
    end. Everything you wrote is left byte for byte as it was. The block holds
    observations, never claims: it names no phase and no criterion, and `samt`
    ignores it when it reads the state file, so a Done line still has to be
    yours.

    No model is called and no key is needed. This exit code never encodes
    verdicts: run `samt check` for verdicts and their exit code.

    Exit codes: 0 the file is up to date (or was just written). 1 the file is
    behind the disk and --write was not given. 2 nothing could be derived.
    """
    _utf8(sys.stdout)
    _utf8(sys.stderr)
    sync_body(root, write=write, details=details, talk=at_terminal())


def sync_body(root: Path, *, write: bool, details: bool, talk: Talk) -> None:
    """`samt sync`'s body, after its flags: the command line runs it with the
    terminal's `Talk`, the window's Home with a pane's (`--write`)."""
    try:
        planned = plan_sync(root)
    except (LoaderError, SnapshotError, SyncError) as exc:
        talk.say(f"samt: {exc}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT) from None
    except Exception:
        talk.say("samt: internal error, this is a bug in Samt", file=sys.stderr)
        talk.say(traceback.format_exc(), file=sys.stderr, end="")
        raise typer.Exit(code=EXIT_NO_REPORT) from None

    name = planned.path.name
    if not planned.changed:
        talk.say(f"samt: {screen.said('nothing_to_do', file=name)}", file=sys.stderr)
        talk.say(f"  {KEPT} is up to date", file=sys.stderr)
        raise typer.Exit(code=EXIT_OK)
    if write:
        try:
            write_sync(planned)
        except SyncError as exc:
            talk.say(f"samt: {exc}", file=sys.stderr)
            raise typer.Exit(code=EXIT_NO_REPORT) from None
        if planned.before is None:
            talk.say(f"samt: {name}: created; {STATE_WORDS}", file=sys.stderr)
        else:
            talk.say(f"samt: {name}: samt's part written", file=sys.stderr)
        if planned.retired:
            talk.say(f"samt: {RETIRED}", file=sys.stderr)
        raise typer.Exit(code=EXIT_OK)
    # The screen in place of the diff (the plan, step 3): what
    # would change, in the block's own numbers; the diff behind --details,
    # on stdout as it always was, so a pipe sees what it saw.
    if details:
        talk.say(planned.diff)
    talk.say(sync_screen(planned, name, details).render(), file=sys.stderr)
    raise typer.Exit(code=EXIT_WOULD_CHANGE)


STATE_WORDS = f"five sections for you, and {KEPT}"
"""What a state file samt creates holds, said the same by `samt init` and
`samt sync --write` (rule 7)."""

DETAILS_DIFF = "--details shows the change line by line."
DETAILS_TEXT = "--details shows the full text of both."


def sync_screen(planned: sync_module.Plan, name: str, details: bool) -> screen.Screen:
    """Bare `samt sync`'s screen: the title says the file and that nothing
    was written; the body says what the block would hold, with `(was N)`
    beside each count that moved; a retired report block is named; the
    last line names the flag that shows the diff."""
    if planned.before is None:
        title = f"samt sync would create {name} (nothing written; pass --write)"
        body: list[str] = [f"{STATE_WORDS}: {planned.kept}"]
    elif not planned.had_block:
        title = f"samt sync would update {name} (nothing written; pass --write)"
        body = [f"{KEPT}, added at the end: {planned.kept}"]
    else:
        title = f"samt sync would update {name} (nothing written; pass --write)"
        body = [f"{KEPT}: {planned.summary}"] if planned.summary else []
    if planned.retired:
        body.append(f"the retired report block would be removed ({RETIRED.partition('(')[2]}")
    if not details:
        body.append(DETAILS_DIFF)
    return screen.Screen(title, body=tuple(body))


# --- samt hooks ---------------------------------------------------------------

hooks_app = typer.Typer(add_completion=False, pretty_exceptions_show_locals=False)


@hooks_app.command()
def hooks(
    root: RootArgument = Path("."),
    install: Annotated[
        bool,
        typer.Option(
            "--install",
            help=(
                "Install the hooks: a git pre-commit running `samt sync` "
                "(skipped on a plain folder), and a stop hook for every coding "
                "agent found here -- Claude Code, Codex CLI, Gemini CLI, GitHub "
                "Copilot CLI -- in that agent's own project file. All warn or "
                "block; none ever writes PROJECT_STATE.md, and none calls a model "
                "unless the project is in Automatic mode (samt setup)."
            ),
        ),
    ] = False,
    uninstall: Annotated[
        bool,
        typer.Option(
            "--uninstall",
            help=(
                "Remove what --install wrote and nothing else: a pre-commit "
                "without Samt's marker line and every foreign settings entry "
                "are left alone."
            ),
        ),
    ] = False,
    agent: Annotated[
        list[str] | None,
        typer.Option(
            "--agent",
            help=(
                "With --install: write the stop hook for this agent (claude, codex, "
                "gemini, copilot; repeat for several) whether or not it is found here, "
                "or `none` for the pre-commit alone. Without it, every agent found on "
                "this machine or in the project gets one."
            ),
        ),
    ] = None,
    stop_hook: Annotated[bool, typer.Option("--stop-hook", hidden=True)] = False,
    pre_commit: Annotated[bool, typer.Option("--pre-commit", hidden=True)] = False,
) -> None:
    """Ask Samt automatically: at git commit, and when a coding agent's turn ends.

    Bare `samt hooks` prints what is installed; it writes nothing. Exit codes:
    0 done (or nothing to do), 2 refused -- a pre-commit Samt did not write,
    or settings JSON it cannot parse, and then nothing at all was written.

    The hidden stop_hook option is the command the installed stop hook runs;
    it speaks the agents' protocol, where `{"decision":"block","reason":...}`
    on stdout means "keep working" and the exit code is always 0 -- not
    samt's, where 2 means "no report". The hidden pre_commit option is the
    installed pre-commit's command: exit 1 refuses the commit, everything
    else passes.
    """
    _utf8(sys.stdout)
    _utf8(sys.stderr)
    if (stop_hook or pre_commit) and (install or uninstall or (stop_hook and pre_commit)):
        which = "--stop-hook" if stop_hook else "--pre-commit"
        emit(f"samt: {which} is the installed command itself and takes no other option", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)
    if install and uninstall:
        emit("samt: --install and --uninstall are opposites; pick one", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)
    if agent is not None and not install:
        emit("samt: --agent says which agents --install writes a stop hook for; it takes --install", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)

    if pre_commit:
        # The pre-commit's own fail-open rule: only 1 refuses a commit, so a
        # bug in Samt exits 0. The model runs only when a `run` is handed in,
        # and one is handed in only for a project `samt setup` put in
        # Automatic mode, under its limit and not paused -- decided here, from
        # the trust file outside the repo, never from anything in it.
        try:
            code, lines = pre_commit_check(root, run=_pre_commit_run(root))
        except Exception:
            traceback.print_exc()
            raise typer.Exit(code=EXIT_OK) from None
        for line in lines:
            # A warning comes whole from `screen.warning`; every other line is the hook's own.
            emit(line if line.startswith(screen.PREFIX) else f"samt: {line}", file=sys.stderr)
        raise typer.Exit(code=code)

    if stop_hook:
        # The agents' protocol: JSON on stdout blocks the stop, and nothing
        # else may go there; the exit code is always 0, so a bug in Samt
        # (printed to stderr, which every agent keeps for its logs) can never
        # block by accident -- fail open, never hold the agent hostage.
        try:
            code, answer = stop_hook_check(root, sys.stdin.read(), closed=stop_loop(), err=lambda line: emit(line, file=sys.stderr))
        except Exception:
            traceback.print_exc()
            raise typer.Exit(code=EXIT_OK) from None
        if answer is not None:
            emit(answer)
        raise typer.Exit(code=code)

    if not install and not uninstall:
        emit(hooks_status(root, automatic=_automatic(root)), end="")
        raise typer.Exit(code=EXIT_OK)
    hooks_body(root, install=install, agent=agent, talk=at_terminal())


HOOKS_INSTALL_TITLE = "samt hooks --install: what it would write"
HOOKS_REMOVE_TITLE = "samt hooks --uninstall: what it would remove"
HOOKS_INSTALL_ASK = "Install these? [y/N] "
HOOKS_REMOVE_ASK = "Remove these? [y/N] "
HOOKS_NOT_INSTALLED = "not installed; nothing was written"
HOOKS_NOT_REMOVED = "not removed; nothing was written"
"""The window's confirmation (step 7 of the plan): a row
is not a typed flag, so before anything is written the window lists each
file the plan changes, with what it does to it, and asks. The command line
asks neither: typing the flag is its consent."""


def hooks_body(root: Path, *, install: bool, agent: Sequence[str] | None, talk: Talk, confirm: bool = False) -> None:
    """`samt hooks --install` (with `--agent`) and `--uninstall`, every line
    through `talk`. Planned in full first: a refusal anywhere is said and
    nothing at all is written. With `confirm` -- the window -- the files the
    plan would change are listed with what each gets or loses (`hooks.Artifact.would`)
    and a yes is asked before any is written; where none would change there
    is nothing to ask, and the command's own lines say so."""
    try:
        planned = plan_install(root, agents=agent) if install else plan_uninstall(root)
        if planned.refusals:
            for refusal in planned.refusals:
                talk.say(f"samt: {refusal}", file=sys.stderr)
            raise typer.Exit(code=EXIT_NO_REPORT)
        if confirm and not _hooks_confirmed(root, planned, install, talk):
            raise typer.Exit(code=EXIT_OK)
        apply_hooks(planned)
    except typer.Exit:
        raise
    except HooksError as exc:
        talk.say(f"samt: {exc}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT) from None
    except Exception:
        talk.say("samt: internal error, this is a bug in Samt", file=sys.stderr)
        talk.say(traceback.format_exc(), file=sys.stderr, end="")
        raise typer.Exit(code=EXIT_NO_REPORT) from None

    for line in (*planned.skips, *(artifact.note for artifact in planned.artifacts)):
        talk.say(f"samt: {line}", file=sys.stderr)
    if install and _sync_would_change(root):
        # Since step 1 of the plan the pre-commit writes
        # samt's part itself, so the next commit no longer asks for a sync.
        talk.say(
            f"samt: note: {PROJECT_STATE} is behind the disk; the next commit brings samt's part up to date",
            file=sys.stderr,
        )
    raise typer.Exit(code=EXIT_OK)


def hooks_screen(root: Path, planned: HooksPlan, install: bool) -> screen.Screen:
    """What the window shows before `Install these?` or `Remove these?`: one
    row per file the plan changes, its path from the root as the command's
    own lines print it, and what it gets or loses; then, for an install, why the pre-commit is not among them
    (no git, a worktree, core.hooksPath) -- an agent left out was the
    person's own choice a moment ago -- and, for a removal, what is left
    alone: a pre-commit samt did not write, a file with no entry of samt's."""
    rows = tuple(
        screen.Row(str(artifact.path.relative_to(root)), artifact.would)
        for artifact in planned.artifacts
        if artifact.changed
    )
    skips = tuple(skip for skip in planned.skips if not install or "stop hook skipped" not in skip)
    return screen.Screen(
        HOOKS_INSTALL_TITLE if install else HOOKS_REMOVE_TITLE,
        body=(*rows, *skips),
        question=HOOKS_INSTALL_ASK if install else HOOKS_REMOVE_ASK,
    )


def _hooks_confirmed(root: Path, planned: HooksPlan, install: bool, talk: Talk) -> bool:
    """The window's question before a plan is applied: the list, then `[y/N]`,
    Enter alone and end of input a no. True where nothing would change: the
    command's own lines then say so, and there is nothing to agree to."""
    if not any(artifact.changed for artifact in planned.artifacts):
        return True
    shown = hooks_screen(root, planned, install)
    talk.say("\n".join(shown.lines()[:-1]), file=sys.stderr, flush=True)
    try:
        answer = talk.ask(shown.question or "").strip().lower()
    except EOFError:
        answer = ""
    if answer in ("y", "yes"):
        return True
    talk.say(f"samt: {HOOKS_NOT_INSTALLED if install else HOOKS_NOT_REMOVED}", file=sys.stderr)
    return False


def _pre_commit_run(root: Path) -> Callable[[], int] | None:
    """The `run` the pre-commit may call: the full pipeline, recorded like
    `samt .`, returning `samt .`'s exit code -- or None, when the mode says no.

    Only Automatic mode, under its daily limit and not paused, gets one; the
    reason it does not is printed so a quiet hook is not a mystery. The run's
    history entry says `cli`; its ledger line says `hook`.
    """
    consent, run_tests = consent_for(root, False)
    if consent.mode != "automatic":
        return None
    # A hook has no terminal: the same question every paid call asks.
    ok, why = ledger.permit(consent, ledger.today(root), terminal=False, wire=wire(root))
    if not ok:
        emit(f"samt: pre-commit: no model call: {why}", file=sys.stderr)
        return None

    def run() -> int:
        _, env_problem = apply_env_file(root)
        if env_problem:
            emit(f"samt: warning: {env_problem}", file=sys.stderr)

        def announce(before: Before) -> None:
            line = ledger.price_line(
                before.model,
                ledger.today(root),
                consent,
                via=selected(root).wire,
                priced=ledger.price_words(wire(root), consent),
            )
            emit(f"samt: pre-commit: {line}", file=sys.stderr)

        # The limit the project's tests get, where they run: the one `samt
        # setup` recorded, said before the run -- a hook has no flag to type
        # (until 2026-10-13 it was fixed at the default, and a slow suite
        # timed out on every commit, inconclusive, never blocking).
        timeout = timeout_for(consent, None)
        if run_tests:
            words = timeout_words(consent.timeout) + ("" if consent.timeout is not None else f" ({TIMEOUT_HINT})")
            emit(f"samt: pre-commit: timeout {words}", file=sys.stderr)
        # No probes: a commit stays quick (the closed loop and shift+c probe).
        completed = full_run(root, run_tests=run_tests, timeout=timeout, warn=_warn, announce=announce, tell=_tell, probe=False)
        for line in record(root, completed, source="cli", run_tests=run_tests, ledger_source="hook"):
            emit(f"samt: {line}", file=sys.stderr)
        return EXIT_CONTRADICTED if completed.report.contradicted else EXIT_OK

    return run


# --- the closed loop (item 4 of the plan, built 2026-11-17) ----------------
#
# The stop hook's round, in Automatic mode: `hooks.stop_hook_check` takes a
# `hooks.Loop` from here, as the pre-commit takes a `run` -- this module
# decides mode and budget from the trust file outside the repo, never from
# anything in the project, and `hooks.py` still imports no model.


class _NotWithin(Exception):
    """The check's one call does not fit what is left of today's budget."""


def stop_loop() -> hooks_module.Loop:
    """The closed loop's doors for the installed stop hook."""
    return hooks_module.Loop(gate=loop_gate, run=loop_round, spend=loop_spend, newest=loop_newest)


def loop_newest(root: Path) -> Report | None:
    """The newest report on record, for what the stop hook says is still
    open after the last round: display, never an input."""
    newest = history.latest(root)
    return newest.report if newest is not None else None


def loop_gate(root: Path) -> bool:
    """Is there a loop here at all? Automatic, not paused, the call to the
    destination confirmed at a terminal, today's limit not reached --
    `ledger.permit` off a terminal, the question the pre-commit asks."""
    consent, _ = load_trust(root)
    if consent.mode != "automatic" or consent.paused:
        return False
    apply_env_file(root)
    ok, _ = ledger.permit(consent, ledger.today(root), terminal=False, wire=wire(root))
    return ok


def loop_spend(root: Path) -> loop_module.Spend:
    consent, _ = load_trust(root)
    return loop_module.Spend(0.0, ledger.today(root).spent, consent.daily_limit_usd)


def changed_since_newest_check(root: Path, listing: Sequence[str]) -> bool:
    """Did a file change since the newest check on record? New or written
    after it (their stat, never a read); no check on record is a change."""
    newest = history.latest(root)
    if newest is None:
        return True
    at = datetime.strptime(newest.at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    return changed_since_check(root, listing, (), at) > 0


def loop_round(root: Path, deadline: float) -> hooks_module.RoundOutcome:
    """One round: when a file changed since the newest check on record, the
    check -- with the run-tests answer and the timeout setup recorded,
    recorded as the pre-commit's run is (history `cli`, ledger `hook`), its
    one call, where the goal needs one, only when its most fits what is left
    of today's budget -- then the agents (`loop_agents`). Raises what the
    stages raise; the hook takes that as silence for the round."""
    consent, run_tests = consent_for(root, False, say=lambda *args, **kwargs: None)
    snapshot = take(root)
    if not changed_since_newest_check(root, [entry.path for entry in snapshot.files]):
        return hooks_module.RoundOutcome(ran=False)
    before = ledger.today(root).spent

    def spend() -> loop_module.Spend:
        day = ledger.today(root)
        return loop_module.Spend(max(day.spent - before, 0.0), day.spent, consent.daily_limit_usd)

    def announce(asked: Before) -> None:
        most = ledger.dollars_for(
            ledger.Usage(1, request_tokens(asked.request), int(asked.request["max_tokens"])), call_price(root, consent, asked.model)
        )
        if not ledger.within(consent, ledger.today(root), most, wire(root)):
            raise _NotWithin()

    try:
        completed = full_run(root, run_tests=run_tests, timeout=timeout_for(consent, None), warn=lambda line: None, announce=announce)
    except _NotWithin:
        return hooks_module.RoundOutcome(ran=True, agents=loop_module.CHECK_BUDGET, spend=spend())
    kept = recorded(root, completed, source="cli", run_tests=run_tests, ledger_source="hook")
    at = loop_module.now_at()
    agents = loop_agents(root, consent, completed.report, kept.lines(), run_tests=run_tests, deadline=deadline)
    return hooks_module.RoundOutcome(
        ran=True, at=at, report=completed.report, agents=agents.word, stopped=agents.stopped, spend=spend()
    )


BUDGET_STOP = "today's budget does not cover its next call (at most {most}; ${spent:.2f} of ${limit:.2f} spent)"
"""Why a call of the closed loop's agents was not sent: the refusal each
role that stopped is stored with."""


@dataclass(frozen=True)
class LoopAgents:
    """What a round's agents came to: one of `loop`'s words, and -- when a
    call was refused at the budget -- the words for what was skipped."""

    word: str
    stopped: str = ""


def loop_agents(root: Path, consent: Consent, report: Report, record_lines: Sequence[str], *, run_tests: bool, deadline: float) -> LoopAgents:
    """The agents in a round: only when the (specialists, judge) pair
    `samt agents` would run stands CLEARED -- anything else could deliver
    nothing, so it would spend for nothing -- only when the first call of
    every role fits what is left of today's budget (`agents_first_calls`),
    and only when their time fits before the round's deadline. The budget
    then binds per call: each call is priced at its own most -- its own
    request, its output at its cap -- just before it is sent, and sent only
    when that fits what is left (`ledger.within`, the trust file and
    today's spend read afresh); the first that does not is never sent, and
    the run stops there, what it skipped said (`loop.stopped_words`). So the
    budget is never overrun, and a run whose worst case is past it still
    runs while each call fits. The body `samt agents` runs (`run_agents`),
    stored in the same store; every call in the ledger with source `hook`.
    Until 2026-11-21 the whole run's most had to fit first, so a $0.30
    budget never ran agents whose most was $0.55 and whose runs cost a
    cent."""
    import time

    inputs = load(root)
    selection = selected(root)
    if selection.problem:
        return LoopAgents(loop_module.AGENTS_SKIPPED)
    model = resolution(None, root).model
    if model == UNNAMED or not has_key():
        return LoopAgents(loop_module.AGENTS_SKIPPED)
    where = destination(root)
    judging = judge_wire(root, consent, None, None, specialists=model)
    judging, _ = default_judge(root, consent, where, judging, specialists=model)
    if agents_module.pair_standing(where, judging.destination) != measure_module.CLEARED:
        return LoopAgents(loop_module.AGENTS_SKIPPED)
    # The budget covers the judge only where `samt agents` would skip its
    # question for it: the specialists' own model, or the one code chose on
    # the same row and key.
    if not (judging.destination == where or (judging.chosen and not judging.own)):
        return LoopAgents(loop_module.AGENTS_SKIPPED)
    snapshot = with_ignores(root, take(root))
    commit = history.head(root)
    found_baseline, _ = baseline.read(root)
    taken = None
    if found_baseline is None:
        taken = baseline.take(root, snapshot, commit=commit)
        found_baseline = taken.baseline
    changes = None if taken is not None else baseline.diff(root, snapshot, found_baseline)
    log = agents_module.git_log(root, found_baseline.commit)
    excluded = agents_module.scope_excluded(inputs, changes.paths if changes is not None else ())
    roles = [role for role in agents_module.ROLES if not (role == "scope" and excluded)]
    price, _, judge_price, _ = agents_prices(root, consent, model=model, selection=selection, judging=judging, where=where)
    first = agents_first_calls(inputs, snapshot, changes, log, roles=roles, price=price, judge_price=judge_price)
    if not ledger.within(consent, ledger.today(root), first, wire(root)):
        return LoopAgents(loop_module.AGENTS_BUDGET)
    if time.time() + deep_module.DEFAULT.seconds * (len(roles) + 1) > deadline:
        return LoopAgents(loop_module.AGENTS_TIME)

    def afford(role: str, request: Mapping[str, Any]) -> str | None:
        # Each call at its own most, against what is left now.
        most = ledger.dollars_for(
            ledger.Usage(1, request_tokens(request), int(request["max_tokens"])),
            judge_price if role == agents_module.JUDGE else price,
        )
        now, _ = load_trust(root)
        day = ledger.today(root)
        if ledger.within(now, day, most, wire(root)):
            return None
        return BUDGET_STOP.format(most=screen.ceiling(most or 0.0), spent=day.spent, limit=now.daily_limit_usd or 0.0)

    def paid_for(role: str, wire_: JudgeWire | None) -> agents_module.Paid:
        name = wire_.model if wire_ is not None else model
        price = (
            ledger.typed(consent, wire_.wire.provider, wire_.model, wire_.wire.base_url) if wire_ is not None else typed_price(consent, model, root)
        )

        def paid(usage: dict[str, int] | None, cost: float | None, retries: int) -> None:
            ledger.append(
                root,
                ledger.call(root, "investigate", source="hook", retries=retries, model=name, tokens=usage, cost=cost, price=price, role=role),
            )

        return paid

    def looked(result: deep_module.reads.Result) -> None:
        ledger.append(
            root, ledger.call(root, "read", source="hook", tool=result.tool, target=result.target, size=result.size, refused=result.refused)
        )

    agented = run_agents(
        root,
        inputs,
        snapshot,
        report=report,
        record_lines=record_lines,
        checks_why=None,
        found_baseline=found_baseline,
        changes=changes,
        log=log,
        roles=roles,
        model=model,
        judging=judging,
        client=None,
        judge_client=judging.client,
        permit=lambda number: hold_reason(root),
        permit_judge=lambda number: hold_reason(root, wire_=judging.wire) if judging.own else hold_reason(root),
        paid_for=paid_for,
        looked=looked,
        tell=lambda line: None,
        warn=lambda line: None,
        timed_out=lambda exc, judge_model_: unanswered(root, consent, "investigate", exc, model=judge_model_, say=lambda *a, **k: None),
        afford=afford,
    )
    if not agented.calls:
        # The first call itself was refused: nothing looked, nothing to store.
        return LoopAgents(loop_module.AGENTS_BUDGET)
    findings.write(root, agents_stored(root, agented, inputs, snapshot, where=where, judging=judging, commit=commit, log=log, checks_why=None))
    if agented.cut is None and not agented.not_run:
        return LoopAgents(loop_module.AGENTS_RAN)
    return LoopAgents(loop_module.AGENTS_STOPPED, loop_module.stopped_words(agented.cut, agented.not_run))


def _sync_would_change(root: Path) -> bool:
    """Would the freshly installed pre-commit block right now? Best effort:
    any failure is "no hint", never a failed install."""
    try:
        return plan_sync(root).changed
    except Exception:
        return False


# --- samt init ----------------------------------------------------------------

init_app = typer.Typer(add_completion=False, pretty_exceptions_show_locals=False)


@init_app.command()
def init(
    root: RootArgument = Path("."),
    write: Annotated[
        bool,
        typer.Option(
            "--write",
            help=(
                "Create the missing file(s) in ROOT. Without this flag nothing "
                "is written: one screen says what each file would hold "
                "(--details shows the full text) and the exit code says whether "
                "there is anything to create."
            ),
        ),
    ] = False,
    draft: Annotated[
        bool,
        typer.Option(
            "--draft",
            help=(
                "Once the files exist, draft FINAL_RESULT.md with a model from your "
                "own description: it may ask up to 3 questions, then proposes phases "
                "and criteria you approve, change or discard; nothing is written "
                "without your yes. Needs --write, a terminal and an OpenRouter key; "
                "every call is priced before it is made and recorded. Only over a "
                "goal file that is still init's scaffold."
            ),
        ),
    ] = False,
    details: DetailsOption = False,
) -> None:
    """Scaffold FINAL_RESULT.md and PROJECT_STATE.md for a project that has neither.

    PROJECT_STATE.md is created exactly as `samt sync --write` creates it: the
    five sections empty and the part samt keeps (files, directories, counts)
    beneath them. Done stays empty -- Samt never writes a
    Done line, because a Done line is the claim the verifier judges, and only
    yours can be checked.

    FINAL_RESULT.md is one phase marked TODO for you to replace: Samt does not
    guess what you are building. When a manifest in ROOT names a test runner
    (pyproject.toml, package.json, Cargo.toml, go.mod), the project's test
    command is added as one criterion you can keep or delete.

    A file that already exists is left byte for byte; there is no --force.

    Your coding agent has to know the two files exist: without a Done line in
    PROJECT_STATE.md there is nothing the disk can contradict. So at a
    terminal, --write also offers a short note for the agent -- what the
    files are, that every Done line names the files it touched, that Samt
    checks every one against the disk -- for each of CLAUDE.md (Claude Code),
    AGENTS.md (Codex, Cursor, Copilot, OpenCode) and GEMINI.md (Gemini CLI) that
    exists; when none does, it asks which coding agent reads this project and
    offers to create that agent's file. One marked block at
    the end of your file; your text is never reordered or rewritten; a later
    run updates Samt's block only, and a block you edited is reported, not
    overwritten. When no one is at the keyboard (a hook, CI) nothing is asked
    and no such file is touched.

    At a terminal, once the files exist, init first offers samt setup -- the
    provider and its key, the model, the mode, your tests, the hooks -- so a
    key is there before the draft is offered.

    No model is called and no key is needed -- unless you say yes to the draft:
    at a terminal with a key, once the files exist, init offers to draft the
    goal from your own description (see docs/boundaries/draft.md), and
    --draft asks for that without the offer. The draft replaces the goal file
    only while it is still the scaffold, only on your yes, and each model call
    is priced on stderr before it is made and recorded in the ledger.

    Exit codes: 0 nothing to create (or it was just created). 1 something
    would be created and --write was not given. 2 nothing could be planned, or
    --draft was asked for where it cannot run (no --write, no terminal, no
    key, a goal you wrote) or the model could not draft.
    """
    _utf8(sys.stdout)
    _utf8(sys.stderr)
    init_body(root, write=write, draft=draft, details=details, talk=at_terminal())


def init_body(root: Path, *, write: bool, draft: bool, details: bool, talk: Talk, home: bool = False) -> None:
    """`samt init`'s body, after its flags: the command line runs it with the
    terminal's `Talk`, the window's Home with a pane's.

    With `home` it is started from a row of Home, and two things follow from
    that: the closing steps, which name the command to type next, are Home
    itself; and `draft` is the draft's own row, the offer reached directly --
    no setup offered first (setup is a row of its own), and the offer's
    question asked as it is at the end of `--write`, since a row is not a
    typed flag (the plan, Home)."""
    # Every refusal --draft can meet comes before anything is written.
    if draft and not write:
        talk.say(f"samt: --draft writes {FINAL_RESULT} on your approval; pass --write with it", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)
    if draft and not talk.tty:
        talk.say("samt: --draft is a conversation; run it at a terminal", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)
    if write and talk.tty and not draft and not home and Path(root).is_dir() and guided(root):
        # A folder not set up, at a terminal: the guide's screens, the same
        # body the window opens on (the plan, item 1).
        first_run_body(root, talk)
    try:
        planned = plan_init(root)
        # The plan detects the runner only when it writes the goal; the draft
        # and the setup hint need it either way.
        runner = detect_runner(root)
    except (SnapshotError, SyncError, InitError) as exc:
        talk.say(f"samt: {exc}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT) from None
    except Exception:
        talk.say("samt: internal error, this is a bug in Samt", file=sys.stderr)
        talk.say(traceback.format_exc(), file=sys.stderr, end="")
        raise typer.Exit(code=EXIT_NO_REPORT) from None

    # A goal file that is a link is neither read nor replaced (`loader.unwritable`):
    # the plan left it alone, and the draft does not start on it.
    goal_link = unwritable(root / FINAL_RESULT) if planned.goal is None and linked(root / FINAL_RESULT) else None
    if draft and goal_link:
        talk.say(f"samt: {goal_link}; no draft", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)
    existing = (root / FINAL_RESULT).read_bytes() if planned.goal is None and goal_link is None else None
    scaffold = goal_link is None and (existing is None or is_scaffold(existing.decode("utf-8", "replace")))
    if draft and not scaffold:
        talk.say(
            f"samt: {FINAL_RESULT} has criteria you wrote; refining an existing goal is a "
            "later step -- edit it by hand",
            file=sys.stderr,
        )
        raise typer.Exit(code=EXIT_NO_REPORT)
    # The key may come from ROOT/.env, as it does for `samt .`; a `.env` with
    # a problem is a warning, never a reason to refuse the scaffold.
    _, env_problem = apply_env_file(root)
    if env_problem:
        talk.say(f"samt: warning: {env_problem}", file=sys.stderr)
    keyed = has_key()
    if draft and not keyed:
        talk.say(f"samt: {missing_key(selected(root), root=root)}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)

    notes = notes_module.plan(root)
    if not planned.changed and not draft:
        talk.say(f"samt: {screen.said('nothing_to_do', file=f'{FINAL_RESULT} and {PROJECT_STATE}')}", file=sys.stderr)
        links = [name for name, words in planned.skips if words == INIT_LINKED]
        if links:
            are = "is a link" if len(links) == 1 else "are links"
            talk.say(f"{screen.INDENT}{' and '.join(links)} {are}; samt init writes only the project's own files, never through a link", file=sys.stderr)
        else:
            talk.say(f"{screen.INDENT}both exist, and samt init never overwrites a file", file=sys.stderr)
        # The two files are done; the note for the agent may not be.
        _note_step(root, notes, write=write, talk=talk)
        raise typer.Exit(code=EXIT_OK)
    # A skip is a row of the screen; with --draft the goal file is not left
    # as it is: the draft replaces the scaffold on a yes.
    skips = [screen.Row(name, words) for name, words in planned.skips if not (draft and name == FINAL_RESULT)]
    if not write:
        # The screen in place of the diff (the plan, step 3): one
        # row per file saying what it would hold; the full text behind
        # --details, on stdout as it always was.
        if details:
            talk.say(planned.diff)
        _, said = _agent_notes(root, notes, write=False, talk=talk)
        talk.say(init_screen(planned, skips, said, details).render(), file=sys.stderr)
        raise typer.Exit(code=EXIT_WOULD_CHANGE)

    created: tuple[str, ...] = ()
    if planned.changed:
        try:
            created = write_init(planned)
        except (SyncError, InitError) as exc:
            talk.say(f"samt: {exc}", file=sys.stderr)
            raise typer.Exit(code=EXIT_NO_REPORT) from None
    # What the run made and what to do next are two sections printed after
    # the questions (the plan's `Created` and `Next`), so the result is the
    # last thing on the screen and sits nearest the prompt (rule 2).
    rows: list[screen.Row] = []
    if FINAL_RESULT in created:
        rows.append(screen.Row(FINAL_RESULT, GOAL_CREATED))
    if PROJECT_STATE in created:
        rows.append(screen.Row(PROJECT_STATE, STATE_WORDS))
    rows.extend(skips)

    # Setup first: the provider and its key, the model, how much Samt may do
    # on its own -- so a first-timer has a key when the draft is offered
    # (2026-10-10: the draft came first, and the setup offered after it
    # recorded no destination at all). At a terminal, offered (Enter is
    # yes) and run as `samt setup` runs; anywhere else, said at the end.
    # An entry samt cannot confirm is said only where setup will not run
    # now; where the wizard runs, it replaces the entry, and a warning about
    # the thing being fixed is noise on a folder seconds old.
    current, note = load_trust(root)
    interactive = talk.tty
    set_up = False
    if interactive and not (home and draft) and setup_module.offer(talk.ask, talk.say):
        if note is not None and not trust_unconfirmed(note):
            talk.say(f"samt: warning: {note}", file=sys.stderr)
        try:
            set_up = _setup_answers(root, current, Answers(), talk=replace(talk, tty=True), store="auto", opened=True)
        finally:
            pick(None)
    elif note is not None:
        talk.say(f"samt: warning: {note}", file=sys.stderr)

    # The goal: at a terminal with a key -- the one setup may just have
    # stored -- offer the draft (a paid action, so the default is no); with
    # --draft, run it. Anywhere else, one line says how to get it -- nothing
    # is ever asked of a pipe.
    drafted = _draft_goal(
        root,
        draft,
        keyed=has_key(),
        scaffold=scaffold,
        expected=planned.goal if FINAL_RESULT in created else existing,
        details=details,
        talk=talk,
        home=home,
    )
    if drafted.row is not None:
        # One row for the goal file, whatever happened to it: created and
        # then written from the draft, or the scaffold replaced.
        rows = [row for row in rows if row.label != FINAL_RESULT]
        rows.insert(0, screen.Row(FINAL_RESULT, drafted.row))

    # The agent: the files exist now, and the one who will write to them has
    # to be told. At a terminal, offer the note for each rules file that is
    # here; anywhere else, one line under Next says what a terminal would offer.
    note_rows, said = _agent_notes(root, notes, write=True, talk=talk)
    rows.extend(note_rows)

    if rows:
        body: list[str | screen.Row] = list(rows)
        if PROJECT_STATE in created:
            body.append(DONE_EMPTY)
        talk.say(screen.Section("Created", tuple(body)).render(), file=sys.stderr)
    # A setup on record -- this run's, or an earlier one's (`current` is
    # `load`'s lowered view, so an entry Samt cannot confirm does not
    # count) -- is not asked for again: the next command is `samt check`,
    # with plain `samt` named beside it for the window (step 15 of
    # the plan; `samt watch` until step 14).
    # Until 2026-10-12 declining the offer named setup though one was recorded.
    steps: list[str] = []
    notes_after: list[str] = []
    if FINAL_RESULT in created and drafted.row is None:
        # The way back to the draft, for the one who ended it with two empty
        # lines (the plan, step 3; the draft boundary).
        way_back = f", or samt init --write --draft to have it written from your words" if drafted.nothing_typed else ""
        steps.append(f"edit {FINAL_RESULT}{way_back}")
    if not (set_up or current.set_up):
        asks = f"   (asks whether to run `{runner.command}`)" if runner is not None else ""
        steps.append(f"samt setup{asks}")
        if not interactive:
            notes_after.append(SETUP_BY_FLAGS)
    steps.append(CLOSING_STEP)
    notes_after.extend(said)
    if drafted.note is not None:
        notes_after.append(drafted.note)
    if home:
        # Home is what comes next: the steps are its rows (and a draft with no
        # key its row's own line). What was left alone is still said.
        steps, notes_after = [], said
    next_lines: list[str | screen.Row] = [screen.Row(f"{number}.", step) for number, step in enumerate(steps, start=1)]
    next_lines.extend(notes_after)
    if next_lines:
        talk.say(screen.Section("Next", tuple(next_lines)).render(), file=sys.stderr)
    raise typer.Exit(code=EXIT_OK)


CLOSING_STEP = "samt check   (where the project stands; plain samt keeps it on screen)"
"""The last step `samt init` names: the basic run, and the window beside it
(step 15 of the plan)."""

GOAL_CREATED = "1 phase; every TODO is yours to replace"
DONE_EMPTY = "Done is empty on purpose: only a Done line you write can be checked."
SETUP_BY_FLAGS = "samt setup takes every answer as a flag when no one is at the keyboard"
NO_KEY_NO_DRAFT = "no key, so no draft; samt setup stores one, then samt init --write --draft"
DRAFT_NOT_RUN = screen.said("not_run")


def init_screen(planned: init_module.Plan, skips: list[screen.Row], said: list[str], details: bool) -> screen.Screen:
    """Bare `samt init`'s screen: the title counts the files it would create
    and says nothing was written; one row per file says what it would hold,
    one per file already here that it leaves alone; then what a terminal
    would offer for the coding agent's note; last, the flag that shows the
    full text."""
    count = len(planned.rows)
    title = f"samt init would create {count} file{'s' if count != 1 else ''} here (nothing written; pass --write)"
    body: list[str | screen.Row] = [screen.Row(name, words) for name, words in planned.rows]
    body.extend(skips)
    body.extend(said)
    if not details:
        body.append(DETAILS_TEXT if count == 2 else "--details shows the full text.")
    return screen.Screen(title, body=tuple(body))


@dataclass(frozen=True)
class Drafted:
    """What the goal assistant left `samt init --write` to say: the goal
    file's row under `Created` when a draft was written; whether the draft
    ended on two empty lines at the description, so `Next` names the way
    back; and a line for `Next` when no key meant no offer."""

    row: str | None = None
    nothing_typed: bool = False
    note: str | None = None


def _draft_goal(
    root: Path, wanted: bool, *, keyed: bool, scaffold: bool, expected: bytes | None, details: bool = False, talk: Talk, home: bool = False
) -> Drafted:
    """The goal assistant at the end of `samt init --write`: offered at a
    terminal with a key (default no -- it is paid), run outright with --draft;
    from its own row in the window (`home`) `wanted` and still asked, and a no
    said, since the draft is all that row was for. Returns what the closing
    screen says about it (`Drafted`).

    Every call is announced on stderr before it is sent (its screen's `Cost:`, `session_call`)
    and lands in the ledger the moment it returns, as `kind="draft"`; the
    file is replaced only if it is still the bytes the session started from.
    A provider or model failure is exit 2 with the files already created
    left in place; a no, an end of input or an empty description is not.
    """
    if not wanted:
        if not talk.tty or not scaffold:
            return Drafted()
        if not keyed:
            return Drafted(note=NO_KEY_NO_DRAFT)
    # Read, not `consent_for`: that one warns about an entry samt cannot
    # confirm, and setup, a question later, is about to replace it.
    consent, _ = load_trust(root)
    found = resolution(None, root)
    model = found.model
    selection = selected(root)
    kept = f"{screen.INDENT}nothing written; the files created stay, and {FINAL_RESULT} is still the scaffold"
    if model == UNNAMED:
        # Before the offer: a model that does not resolve is the one message,
        # with nothing asked (the plan, Part 3). Typed, exit 2
        # as any model failure; offered, nothing was promised.
        talk.say(f"samt: {no_model(found, selection, root)}", file=sys.stderr)
        if not wanted:
            return Drafted()
        talk.say(kept, file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)
    try:
        named, notes = model_item(root, consent, model, measured=False, why=True)
        full_notes = model_item(root, consent, model, measured=False, why=True, details=True)[1]
        first = draft_module.first_request(root, model)
    except (ProposerError, SnapshotError) as exc:
        talk.say(f"samt: {exc}", file=sys.stderr)
        if not wanted:
            return Drafted()
        talk.say(kept, file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT) from None
    cost = cost_words(
        wire(root),
        consent,
        ledger.today(root),
        price=call_price(root, consent, model),
        most=ledger.Usage(1, request_tokens(first), int(first["max_tokens"])),
        each=True,
    )
    # Offered: the screen is the question. Typed: the same screen opens the
    # session, before the description is asked, and asks nothing.
    asked = home or not wanted
    shown = draft_module.offer_screen(named, cost, notes, question=asked)
    full = draft_module.offer_screen(named, cost, full_notes, question=asked).render()
    if not asked:
        talk.either(details, shown.render(), full, file=sys.stderr, flush=True)
    elif not draft_module.offer(lambda prompt: talk.ask_either(details, prompt, full), shown):
        if wanted:
            talk.say(f"samt: {DRAFT_NOT_RUN}", file=sys.stderr)
        return Drafted()
    calls = 0

    def announce(model: str, request: dict[str, Any]) -> None:
        # The screen priced the first call; every later one is priced on
        # its own line before it is sent (the agent layer, rule 5).
        nonlocal calls
        calls += 1
        if calls > 1:
            talk.tell(session_call(root, consent, model, request, calls, draft_module.MAX_CALLS))

    def record(usage: dict[str, int] | None, cost: float | None, retries: int) -> None:
        if retries:
            talk.tell(retried_line(model, retries))
        entry = ledger.call(
            root, "draft", source="cli", model=model, tokens=usage, cost=cost, retries=retries, price=typed_price(consent, model, root)
        )
        note = ledger.append(root, entry)
        if note is not None:
            talk.say(f"samt: warning: {note}", file=sys.stderr)

    said: list[str] = []

    def say(line: str) -> None:
        said.append(line)
        talk.say(line)

    try:
        approved = draft_module.run(
            root, ask=talk.ask, say=say, announce=announce, record=record, model=model, waiting=talk.waiting,
            choose=lambda question, rows, default, letters: talk.choose(question, rows, default, letters),
        )
    except (ProposerError, SnapshotError) as exc:
        talk.say(f"samt: {exc}", file=sys.stderr)
        talk.say(kept, file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT) from None
    if approved is None:
        return Drafted(nothing_typed=draft_module.NOTHING_TYPED in said)
    try:
        draft_module.write(root, approved.text, expected)
    except DraftError as exc:
        talk.say(f"samt: {exc}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT) from None
    guards = f"{approved.guards} guard{'s' if approved.guards != 1 else ''}, " if approved.guards else ""
    return Drafted(
        row=(
            f"{approved.phases} phase{'s' if approved.phases != 1 else ''}, "
            f"{approved.criteria} criteri{'a' if approved.criteria != 1 else 'on'}, {guards}from your description"
        )
    )


def _agent_notes(root: Path, notes: tuple[notes_module.Note, ...], *, write: bool, talk: Talk) -> tuple[list[screen.Row], list[str]]:
    """The note for the user's coding agent, at the end of `samt init`.

    Writes only with --write at a terminal, and only where the user said yes
    (the init boundary): one question per rules file that exists and holds no
    block, or, when none of the three exists, which agent reads this project
    -- the number typed creates that file (decided 2026-10-21). An `older`
    block of Samt's own is updated without a question -- the user chose that
    file once, and what changed is Samt's wording. A block the user edited,
    or a marker without its partner, is said and left. Anywhere else nothing
    is asked and no such file is touched: one line per file says what a
    terminal would offer. Returns the rows for `Created` (each file written)
    and the lines for the screen's body (what a terminal would offer, what
    was left alone). Never moves the exit code.
    """
    present = [note for note in notes if note.exists]
    asking = write and talk.tty
    rows: list[screen.Row] = []
    said: list[str] = []
    if not present:
        if asking:
            # Which agent: a Claude Code user offered AGENTS.md alone said yes
            # and was never read (trial, 2026-10-08).
            chosen = notes_module.choose(talk.ask, talk.say)
            if notes_module.OTHER in chosen:
                # An agent with its own rules file: the note to paste, and
                # no file Samt does not know written.
                for line in notes_module.paste_lines():
                    talk.say(line)
            for name in chosen:
                if name != notes_module.OTHER:
                    rows.extend(_install_note(root, name, talk))
        else:
            names = notes_module.NAMES
            said.append(f"samt init --write at a terminal offers to add samt's note to {', '.join(names[:-1])} or {names[-1]}")
        return rows, said
    trapped = notes_module.shadowed(notes)
    for note in present:
        if note.status == "current":
            continue
        if note is trapped:
            # The first-match trap: AGENTS.md without the note beside a
            # CLAUDE.md that holds it. Offered there, with the reason.
            if asking:
                if notes_module.offer(talk.ask, note, trapped=True):
                    rows.extend(_install_note(root, note.name, talk))
            else:
                said.append(
                    f"{note.name} has no note for your coding agent, and {notes_module.TRAP}; "
                    "samt init --write at a terminal offers to add it there"
                )
            continue
        if note.status == "edited":
            said.append(f"{note.name}: the note was edited by hand; left as yours")
        elif note.status == "broken":
            said.append(f"{note.name}: a samt:agent marker without its partner; left as it is")
        elif note.status == "older":
            if asking:
                rows.extend(_install_note(root, note.name, talk))
            else:
                said.append(f"{note.name} holds an older Samt note; samt init --write at a terminal updates it")
        elif asking:
            if notes_module.offer(talk.ask, note):
                rows.extend(_install_note(root, note.name, talk))
        else:
            said.append(f"{note.name} has no note for your coding agent; samt init --write at a terminal offers one")
    return rows, said


def _note_step(root: Path, notes: tuple[notes_module.Note, ...], *, write: bool, talk: Talk) -> None:
    """The note, on its own, and what it did: where init has nothing else to do."""
    note_rows, said = _agent_notes(root, notes, write=write, talk=talk)
    for line in said:
        talk.say("\n".join(screen.wrap(line)), file=sys.stderr)
    if note_rows:
        talk.say(screen.Section("Created", tuple(note_rows)).render(), file=sys.stderr)


def note_body(root: Path, *, talk: Talk) -> None:
    """The note from Home's row: `samt init --write`'s step, with its questions,
    once both files are here (the window's "Yours to do")."""
    _note_step(root, notes_module.plan(root), write=True, talk=talk)


def note_wanted(root: Path) -> tuple[str, ...] | None:
    """For Home's row, through `cli` as the window reads every store: what
    `notes.without` says of the three files as they stand."""
    return notes_module.without(notes_module.plan(root))


def _install_note(root: Path, name: str, talk: Talk) -> list[screen.Row]:
    """Write the note; the row for `Created`, or none with the refusal said."""
    try:
        done = notes_module.install(root, name)
    except notes_module.NotesError as exc:
        talk.say(f"samt: {exc}", file=sys.stderr)
        return []
    return [screen.Row(name, done.removeprefix(f"{name}: ").removeprefix(f"{name} "))]


# --- the guide: the first run on a folder not set up ---------------------------------
#
# the plan, item 1 (decided 2026-11-10). Four screens,
# each shown only while its fact is missing: the welcome, the key (no key
# found), the description (no goal of the person's own), and one screen of
# what samt will do, which one Enter does. One body: the window runs it on a
# full-window conversation, `samt init --write` and `samt setup` at a
# terminal print the same screens one after another. The key is stored when
# it is accepted and the goal written on the review's yes, as setup and the
# draft do; everything else waits for the last screen's Enter. Escape goes
# back one screen.

GUIDE_COMMAND = "samt"
"""The guide's line in the window: what was typed to open it."""

WELCOME_TITLE = "Set up this folder?"
WELCOME = "samt checks your coding agent's work against your goal."
"""The welcome: one question, one
plain line. What samt does in full is docs/guide.md's."""

SET_UP_ROW = "Set up this folder"
NOT_NOW_HOME = "Not now"
NOT_NOW_HERE = "Not now"
NOT_NOW_SAID = "nothing written; samt init --write sets this folder up when you are ready"
GUIDE_CHOICE = "Your choice?"
WELCOME_LETTERS = ("y", "n")
"""The welcome's rows, each answered at one press (the plan, item 1)."""
SPELLED = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five"}

WELCOME_KEYS = "↑↓ enter choose"
KEY_KEYS = "enter store it  o enter another provider  esc back"
NO_KEY_KEYS = "enter store it, or go on without one  o enter another provider  esc back"
"""The key screen's keys with no key stored: an empty Enter goes on without
one (the plan, step 6)."""
NO_KEY_SAID = "no key: the free checks work; drafting and the agents wait for one"
"""Said for a moment on the next screen's status row after an empty Enter on
the key screen with no key stored: nothing stored, no provider recorded."""
PROVIDER_KEYS = "↑↓ enter choose  esc back"
ADDRESS_KEYS = "enter keep it  esc back"
GOAL_KEYS = "enter draft it  empty enter: I write it myself  esc back"
CHOOSE_KEYS = "↑↓ enter choose  esc back"
RUNNER_KEYS = "↑↓ move  enter take it  esc back"
READY_KEYS = "↑↓ enter choose  esc back"
DRIFT_KEYS = "↑↓ enter choose  esc back"
DRAFT_KEYS = "enter answer  pgup pgdn read back"
REVIEW_KEYS = "↑↓ enter choose  pgup pgdn read back"
CHANGE_KEYS = "enter redraft it  esc back"
DOING_KEYS = ""
"""Each screen's keys, for the window's hints row (`Talk.hint`); `ctrl+q
quit` is the window's own, kept on the row whatever its width."""

OTHER_PROVIDER = "o"


def guide_lines(shown: screen.Screen) -> list[str]:
    """A guide screen's lines: `Screen.lines`, with an empty body line kept
    as the blank line between two paragraphs (`screen.body_lines` drops it)
    and the rows of each paragraph aligned among themselves."""
    out = [shown.title]
    for item in shown.items:
        out.extend(screen.Screen("", items=(item,)).lines()[1:])
    group: list[str | screen.Row] = []
    for line in (*shown.body, ""):
        if line == "":
            out.extend(screen.body_lines(tuple(group)))
            group = []
            out.append("")
        else:
            group.append(line)
    out.pop()
    if shown.question is not None:
        out.append(shown.question)
    return out


def guided(root: Path) -> bool:
    """Does a door open on the guide here? The folder is not set up: the
    trust entry has no confirmed setup (`Consent.set_up`). The one test the
    window, `samt init --write` and `samt setup` ask."""
    return not load_trust(root)[0].set_up


def guide_mark(number: int, total: int) -> str:
    """Where a guide screen stands among the steps left, for the header's
    right side (the plan, item 2): `step 2 of 3`."""
    return f"step {number} of {total}"


def guide_screen(talk: Talk, keys: str, mark: str, question: str, plain: str = "", *, status: str = "") -> None:
    """A guide screen begins (the question shape, the plan):
    the question as its title, at most one plain line under it, the step
    mark on the header and the status row beneath -- at a terminal the mark
    and the status are lines of their own, said where they would be seen.
    What answers it -- rows or a field -- the caller asks next."""
    talk.new_screen(keys, mark=mark, status=status)
    talk.say(question)
    if plain:
        talk.say("")
        talk.lines(screen.wrap(plain))
    talk.say("")
    if status and talk.status is None:
        # A terminal has no status row: the line under the question's words.
        talk.lines(screen.wrap(status))
        talk.say("")


@dataclass(frozen=True)
class GuideFacts:
    """What decides which of the guide's screens appear: each is shown only
    while its fact is missing."""

    keyed: bool
    key_words: str
    goal: Literal["missing", "scaffold", "own"]
    phases: int
    set_up: bool
    priced: bool = False
    """The provider a call would go to sends a price with its responses
    (OpenRouter's row): only then does the guide ask the budget."""
    env_key: bool = False
    """The key held is in this folder's `.env` and picked the provider on
    its own (the one key there): often the project's own key, not one meant
    for samt, so the guide asks before using it (`_guide_env_key`)."""
    modeled: bool = True
    """A model resolves for the provider a call would go to: the one chosen,
    `SAMT_MODEL`, or the measured default. Without one the guide asks
    (`_guide_model`); until 2026-12-22 it recorded the setup with no model,
    and `samt check` then said the folder was not set up."""


def guide_facts(root: Path) -> GuideFacts:
    """The three facts, read now: a key for the provider a call would go to
    (the shell, `.env` or stored), FINAL_RESULT.md absent, the scaffold or
    the person's own, and whether the setup is recorded."""
    selection = selected(root)
    keyed = has_key()
    words = ""
    env_key = False
    modeled = True
    if keyed:
        if selection.provider.key_env is None:
            words = "none needed for a server you run"
        else:
            found = credential(selection)
            where = {"store": "stored by samt setup", "env_file": f"in this folder's {ENV_FILE}"}.get(
                found.source, "in your environment"
            )
            words = f"{selection.provider.label}'s, {where}"
            env_key = found.source == "env_file" and selection.source.startswith("the one key exported")
        try:
            # No list read here: the guide's facts are free. The model
            # screen reads the list when it opens.
            modeled = resolution(None, root, listing=False).model != UNNAMED
        except Exception:
            modeled = True
    path = Path(root) / FINAL_RESULT
    goal: Literal["missing", "scaffold", "own"] = "missing"
    phases = 0
    if path.exists():
        text = path.read_text(encoding="utf-8", errors="replace")
        goal = "scaffold" if is_scaffold(text) else "own"
        try:
            phases = len(parse_final_result(text))
        except LoaderError:
            phases = 0
    return GuideFacts(
        keyed=keyed,
        key_words=words,
        goal=goal,
        phases=phases,
        set_up=load_trust(root)[0].set_up,
        priced=_priced_now(root, selection),
        env_key=env_key,
        modeled=modeled,
    )


def _priced_now(root: Path, selection: Selection) -> bool:
    """Does the provider a call would go to price its calls, and list a price
    for the model now? Only then can the guide suggest a budget. The
    list is the one the default model was read from, once per process."""
    if selection.problem or not selection.provider.priced:
        return False
    try:
        found = resolution(None, root)
        return found.model != UNNAMED and listed_price(found.model, selection.provider) is not None
    except Exception:
        return False


def guide_steps(facts: GuideFacts) -> tuple[str, ...]:
    """The screens after the welcome, each only while its fact is missing:
    `key`, `goal`, and `ready` until the setup is recorded -- the budget
    screen before it where the provider
    sends a price, since elsewhere the guide asks no price, and only while a
    key is held: without one nothing can spend (the plan, step
    6). A key typed at the key screen adds it then (`_guide`). A key found
    only in this folder's `.env` is asked about first (`envkey`), and where
    a key is held and no model resolves, the model is asked (`model`),
    before the goal, whose draft needs one (found 2026-12-22)."""
    steps = []
    if not facts.keyed:
        steps.append("key")
    elif facts.env_key and not facts.set_up:
        steps.append("envkey")
    if facts.keyed and not facts.modeled:
        steps.append("model")
    if facts.goal != "own":
        steps.append("goal")
    if not facts.set_up:
        if facts.priced and facts.keyed:
            steps.append("budget")
        steps.append("drift")
        steps.append("ready")
    return tuple(steps)


def welcome_status(facts: GuideFacts, steps: Sequence[str]) -> str:
    """The welcome's status row: how many steps setting up takes, and a fact
    already here, said and not asked."""
    count = len(steps)
    steps_words = screen.plural(count, "step")
    key = "key" not in steps
    goal = "goal" not in steps
    if key and goal:
        # Whose key and where, as when the goal is still to come: "key and
        # goal found" hid a project's own key in its .env (found 2026-12-22).
        return f"{steps_words} · key found: {facts.key_words} · goal found"
    if key:
        return f"{steps_words} · key found: {facts.key_words}"
    if goal:
        return f"{steps_words} · your goal: {FINAL_RESULT}, {screen.plural(facts.phases, 'phase')}, kept as you wrote it"
    spelled = SPELLED.get(count, str(count))
    return f"{steps_words}, about {spelled} minute{'s' if count != 1 else ''}"


def key_plain(provider: providers.Provider, *, stored: str | None, refused: bool = False, shadowed: bool = False) -> str:
    """The key screen's one plain line: where to get a key, and
    that Enter goes on without one; that the provider refused the one typed;
    or that one is stored already; or, after a no to this folder's `.env`
    key, that the `.env` one is still read first for its own provider
    (`shadowed`). Wrapped at 80 columns like every plain line
    (`guide_screen`)."""
    label = provider.label
    if shadowed:
        return f"{provider.key_env} in this folder's {ENV_FILE} is read before a key stored here: take it out of {ENV_FILE} to use another, or press o for another provider."
    if refused:
        return f"{label} refused that key. Paste it again, or another."
    if stored:
        return f"One is stored in {stored}. Enter keeps it."
    if provider.name == providers.DEFAULT:
        return "No key yet? Make one at openrouter.ai/keys, or press Enter to go on without one."
    return f"No key yet? Make one in your {label} account, or press Enter to go on without one."


def store_words() -> str:
    """Where a key typed now will be kept, in `keystore`'s words: the OS
    store by its name, or a private file where none answers."""
    name, _ = keystore.available()
    return name or "a private file with samt's settings"


DESCRIBE_QUESTION = "What are you building?"
FINISHED_QUESTION = "What should this project do when it is finished?"
"""The description's screen; on a folder with code, the second
(the plan, item 6: words only, nothing sent changes). The
question and the field, nothing else: no example in the field, only its
cursor, and the price on the status row (the walkthrough of 2026-11-13)."""
YOURSELF_QUESTION = "Write the goal yourself?"
YOURSELF_ROWS = (f"Write {FINAL_RESULT} for me to fill in", "Not now")
"""The description's screen where no draft can be made: no model resolves,
or no key for its provider."""
TESTS_QUESTION = "Which language?"
TESTS_PLAIN = "The goal's test command comes from it; your coding agent sets it up."
TESTS_STATUS = "Drafting starts after this"
"""The language screen (G3t), after the description, where no runner is
found and the description names no language (the walkthrough of
2026-11-13: a person knows the language, not the test command)."""
LANGUAGES: tuple[tuple[str, tuple[str, ...] | None], ...] = (
    ("Python", init_module.CHOSEN[0]),
    ("JavaScript or TypeScript", init_module.NPM),
    ("Rust", init_module.CARGO),
    ("Go", init_module.GO),
    ("Not sure", None),
)
"""The language screen's rows and the test command each picks from
`init.CHOSEN`: Python takes the first row, `uv run pytest`; `Not sure`
takes none, and the goal checks what the code declares."""
SCAFFOLD_WRITTEN = f"{FINAL_RESULT} written for you to fill in: every TODO is yours to replace"
NO_TEST_NEXT = "Tests: from the language, asked next unless you name it"
TEST_QUESTION = "Which test command?"
RUNNER_NAMED: dict[str, tuple[str, ...] | None] = {
    "python": init_module.CHOSEN[0],
    "javascript": init_module.NPM,
    "typescript": init_module.NPM,
    "node": init_module.NPM,
    "rust": init_module.CARGO,
    "golang": init_module.GO,
}
"""A language the description names, as a whole word, and the test command
taken for it: the language screen is then not shown (the walkthrough of
2026-11-13), as the person already said it."""


def runner_words(argv: tuple[str, ...] | None) -> str:
    return "none yet" if argv is None else " ".join(argv)


def named_runner(description: str) -> tuple[str, ...] | None | Literal[False]:
    """The test command a language named in the description picks, or False
    when it names none (or two that disagree)."""
    words = set(re.findall(r"[a-z]+", description.casefold()))
    found = {RUNNER_NAMED[word] for word in words if word in RUNNER_NAMED}
    return found.pop() if len(found) == 1 else False


def has_code(root: Path) -> bool:
    """Does the walk list a source file here -- one an outline reads
    (`languages.for_path`) or one it lists as not outlined
    (`models.SOURCE_KINDS`)? Then the description asks what the project
    should do when it is finished (the plan, item 6).
    Free: a walk, no read."""
    from samt.languages import for_path
    from samt.models import SOURCE_KINDS

    try:
        files = take(root).files
    except SnapshotError:
        return False
    return any(for_path(entry.path) is not None or Path(entry.path).suffix.lower() in SOURCE_KINDS for entry in files)


@dataclass
class Guided:
    """What the guide carries from one screen to the next: the test command
    chosen where none was found, and what was said of the screen before (a
    key stored, the scaffold written), flashed once on the next screen's
    status row (`Talk.flash`)."""

    runner: tuple[str, ...] | None = init_module.CHOSEN[0]
    chosen: bool = False
    said: str = ""
    budget: float | None = None
    """The daily budget a yes at the budget screen chose: one Enter at *Ready* then records
    Automatic with it as its limit. None: no budget, Balanced as before."""
    lanes: bool = True
    """The answer at the drift screen, Enter's yes until it is answered:
    recorded with the setup as `Consent.lanes`."""
    model: str | None = None
    """The model chosen at the model screen, where none resolved: the
    draft uses it, and *Ready* records it with the setup."""
    model_asked: bool = False
    """The model screen was shown: *Ready* then says the model, or that
    none is chosen."""
    declined: bool = False
    """No at the `.env` key's screen: that key is not bound to anything
    recorded here, even should the key screen go on without another."""

    def told(self, talk: "Talk") -> None:
        """What was said of the screen before, on the status row for a
        moment: the screen's own status row follows it."""
        said, self.said = self.said, ""
        talk.flash(said)


def first_run_body(root: Path, talk: Talk, *, start: str = "welcome", home: bool = False) -> None:
    """The guide (the plan, item 1), as a command's
    body: from the welcome, or -- `samt setup` on a folder not set up --
    from the key screen on. `home`: the window's, where *Not now* and `n`
    open Home and Home says what to do next; at a terminal the closing
    *Next* is printed. Exit 0 whatever was chosen: a no is an answer."""
    root = Path(root)
    try:
        _guide(root, talk, start=start, home=home)
    except GuideStopped:
        pass
    finally:
        pick(None)  # a provider chosen here is recorded with the setup, or nothing is
    raise typer.Exit(code=EXIT_OK)


def _guide(root: Path, talk: Talk, *, start: str, home: bool) -> None:
    _, env_problem = apply_env_file(root)
    if env_problem:
        talk.say(screen.warning(env_problem), file=sys.stderr)
    guided = Guided()
    facts = guide_facts(root)
    steps = guide_steps(facts)
    at = -1 if start == "welcome" else 0
    while True:
        if at < 0:
            if start != "welcome":
                return
            facts = guide_facts(root)
            steps = guide_steps(facts)
            guide_screen(talk, WELCOME_KEYS, "", WELCOME_TITLE, WELCOME, status=welcome_status(facts, steps))
            try:
                choice = talk.choose(GUIDE_CHOICE, (SET_UP_ROW, NOT_NOW_HOME if home else NOT_NOW_HERE), letters=WELCOME_LETTERS)
            except screen.Cancelled:
                # Escape in the window: nothing; the welcome is left only by
                # its `n` or by quitting (the plan, item 1).
                continue
            except EOFError:
                choice = 1
            if choice == 1:
                if not home:
                    talk.say(f"{screen.INDENT}{NOT_NOW_SAID}")
                return
            at = 0
            continue
        if not steps:
            return
        step, mark = steps[at], guide_mark(at + 1, len(steps))
        if step == "key":
            went = "next" if _guide_key(root, talk, mark, guided) else "back"
            if went == "next":
                # The steps after the key follow what it left: the budget
                # only once a key is held, the model where none resolves
                # (`guide_steps`). A `.env` key declined and no other
                # typed is no key at all here.
                now = guide_facts(root)
                if guided.declined and now.env_key:
                    now = replace(now, keyed=False, env_key=False)
                steps = steps[: at + 1] + tuple(s for s in guide_steps(now) if s not in ("key", "envkey"))
        elif step == "envkey":
            went = _guide_env_key(root, talk, mark, guided)
            if went == "key":
                # No: the key screen next, and what follows it from there.
                steps = steps[: at + 1] + ("key",) + tuple(s for s in steps[at + 1 :] if s not in ("key", "model"))
                went = "next"
            elif went == "next":
                # Yes, perhaps after a no and Escape back from the key
                # screen: the steps after it follow from this key again.
                steps = steps[: at + 1] + tuple(s for s in guide_steps(guide_facts(root)) if s not in ("key", "envkey"))
        elif step == "model":
            went = _guide_model(root, talk, mark, guided)
        elif step == "goal":
            went = _guide_goal(root, talk, guided, mark)
        elif step == "budget":
            went = _guide_budget(root, talk, mark, guided)
        elif step == "drift":
            went = _guide_drift(talk, mark, guided)
        else:
            went = _guide_ready(root, talk, mark, guided, home=home)
        if went == "back":
            at -= 1
        elif went in ("done", "none"):
            return
        else:
            at += 1


class GuideStopped(Exception):
    """End of input at a terminal: the person is gone, so the guide ends
    where it is -- never "back", which at a terminal would go round."""


def _back(exc: EOFError) -> bool:
    """Escape in the window (`screen.Cancelled`) goes back one screen;
    end of input at a terminal stops the guide (`GuideStopped`)."""
    if isinstance(exc, screen.Cancelled):
        return False
    raise GuideStopped from None


def _guide_key(root: Path, talk: Talk, mark: str, guided: Guided) -> bool:
    """The key screen. False on Escape (back). The key typed is stored at once,
    as setup stores it; on a provider whose list reads the key, the list is
    asked for free and a refusal asks again. The model is said, not asked:
    the measured default, which Settings, Setup changes. Accepted, the next
    screen opens at once and its status row says where the key went. An
    empty Enter with no key stored goes on without one (the plan,
    step 6): nothing stored, the provider chosen here not recorded, and the
    next screen's status row says what works without one."""
    selection = selected(root)
    provider = selection.provider
    refused = False
    while True:
        name = provider.key_env
        if name is None:
            # A server you run: its address in place of a key (screen G2c).
            url = _guide_address(talk, mark, selection.base_url or setup_module.LOCAL_ADDRESS)
            if url is None:
                return False
            pick(providers.Chosen(provider.name, url))
            break
        held = keystore.held().get(name)
        guide_screen(
            talk,
            KEY_KEYS if held else NO_KEY_KEYS,
            mark,
            f"Paste your {provider.label} key",
            key_plain(
                provider,
                stored=held.where if held else None,
                refused=refused,
                shadowed=guided.declined and credential(selection).source == "env_file",
            ),
            status=f"Nothing shows as you type · Enter stores it in {store_words()}",
        )
        try:
            value = talk.ask_secret("> ").strip()
        except setup_module.Unhidden:
            talk.say(f"{screen.INDENT}This terminal cannot hide what you type, so samt will not read a key here.")
            talk.say(setup_module.wrap(f"Set {name} in your shell profile, or in this folder's {ENV_FILE}, and run samt again."))
            return True
        except EOFError as exc:
            return _back(exc)
        if value.lower() == OTHER_PROVIDER:
            chosen = _other_provider(talk, mark, provider)
            if chosen is not None:
                provider = chosen
                pick(providers.Chosen(provider.name, provider.base_url or ""))
                selection = selected(root)
                refused = False
            continue
        if not value:
            if held is not None:
                pick(providers.Chosen(provider.name, provider.base_url or ""))
                break
            # No key yet: go on without one. Nothing is stored and the
            # provider chosen here is not recorded.
            pick(None)
            guided.said = NO_KEY_SAID
            if talk.page is None:
                talk.say(f"{screen.INDENT}{NO_KEY_SAID}")
            return True
        if len(value) > setup_module.MAX_KEY or any(ch.isspace() or ord(ch) < 32 or ord(ch) == 127 for ch in value):
            talk.say(f"{screen.INDENT}{setup_module.BAD_KEY}")
            continue
        try:
            keystore.write(name, value, store="auto")  # type: ignore[arg-type]
        except keystore.KeystoreError as exc:
            talk.say(f"samt: {exc}", file=sys.stderr)
            continue
        pick(providers.Chosen(provider.name, provider.base_url or ""))
        selection = selected(root)
        if provider.name != providers.DEFAULT:
            # OpenRouter's list is public; every other row's is read with the key.
            forget_listings()
            _, why = listing_once(selection)
            if why == refused_key(selection):
                refused = True
                continue
        break
    # Accepted: no screen of its own; the next screen's status row says it.
    forget_listings()
    selection = selected(root)
    held = keystore.held().get(provider.key_env) if provider.key_env else None
    guided.said = _key_line(root, selection, held.where if held else None)
    if talk.page is None:
        # At a terminal no status row follows: the line is said here.
        talk.say(f"{screen.INDENT}{guided.said}")
    return True


ENV_KEY_ROWS = ("Yes, use it for samt", "No, use another key")
ENV_KEY_LETTERS = ("y", "n")
ENV_KEY_KEYS = "↑↓ enter choose  esc back"
ENV_KEY_STATUS = "Nothing is sent yet"
"""The `.env` key's screen (decided 2026-12-22): a key samt found in this
folder's `.env`, which is often the project's own, is used only on a yes."""


def env_key_question(label: str) -> str:
    return f"Use the {label} key in this folder's {ENV_FILE} for samt?"


def env_key_plain(name: str, label: str) -> str:
    return (
        f"{name} is in {ENV_FILE} here, which is often the project's own key. Yes sends samt's model calls "
        f"to {label} with it, each priced before it is sent; No asks for another key."
    )


def _guide_env_key(root: Path, talk: Talk, mark: str, guided: Guided) -> str:
    """The `.env` key's screen: `next` on yes, the provider then chosen as
    the key screen chooses it; `key` on no, the key screen next, on
    OpenRouter (`o` there picks another), and the declined key bound to
    nothing recorded (`Guided.declined`); `back` on Escape."""
    pick(None)
    selection = selected(root)
    provider = selection.provider
    guide_screen(
        talk,
        ENV_KEY_KEYS,
        mark,
        env_key_question(provider.label),
        env_key_plain(provider.key_env or "", provider.label),
        status=ENV_KEY_STATUS,
    )
    guided.told(talk)
    try:
        answer = ENV_KEY_LETTERS[talk.choose(GUIDE_CHOICE, ENV_KEY_ROWS, 0, ENV_KEY_LETTERS)]
    except EOFError as exc:
        _back(exc)
        return "back"
    if answer == "y":
        guided.declined = False
        pick(providers.Chosen(provider.name, selection.base_url or provider.base_url or ""))
        return "next"
    guided.declined = True
    default = providers.PROVIDERS[providers.DEFAULT]
    pick(providers.Chosen(default.name, default.base_url or ""))
    return "key"


MODEL_KEYS = "enter choose  esc back"
MODEL_STATUS = "Free: reading the list calls no model"


class _GuideBack(Exception):
    """Escape at a question the model screen asks in setup's words: back
    one screen, never read as an answer."""


def model_plain(label: str, measured: bool) -> str:
    """The model screen's one plain line."""
    if measured:
        return f"No model is chosen for this folder on {label}. Pick one; measured means samt was run on it on the sample projects."
    return (
        f"Nothing is measured on {label} yet, so samt has no default model there. "
        f"Pick one from {label}'s list; `samt measure` measures it later."
    )


def _guide_model(root: Path, talk: Talk, mark: str, guided: Guided) -> str:
    """The model screen, where a key is held and no model resolves (found
    2026-12-22: a Groq key, nothing measured on Groq, and the setup recorded
    with no model): setup's model question in the guide's shape -- the
    models measured here if any, else the provider's list through samt's
    filters. `next` with the choice in `guided.model` (None: none chosen,
    said on *Ready*), `back` on Escape. Reading the list calls no model."""
    selection = selected(root)
    consent, _ = load_trust(root)
    found = resolution(None, root)
    offer = model_offer(found, consent, selection, root)
    label = selection.provider.label
    guided.model_asked = True
    guide_screen(talk, MODEL_KEYS, mark, f"Which model on {label}?", model_plain(label, bool(offer.measured_rows)), status=MODEL_STATUS)
    guided.told(talk)

    def asking(prompt: str) -> str:
        try:
            return talk.ask(prompt)
        except screen.Cancelled:
            raise _GuideBack from None

    try:
        if offer.measured_rows:
            chosen = setup_module.ask_model(asking, talk.say, offer, titled=False)
        else:
            chosen = setup_module._pick(asking, talk.say, offer)
    except _GuideBack:
        return "back"
    guided.model = chosen
    guided.said = f"Model {chosen} on {label}" if chosen else NO_MODEL_SAID
    if talk.page is None:
        talk.say(f"{screen.INDENT}{guided.said}")
    return "next"


NO_MODEL_SAID = "No model chosen: samt check needs one, and samt setup chooses it"


def _key_line(root: Path, selection: Selection, where: str | None) -> str:
    """`Key stored in Windows Credential Manager · model openai/gpt-6-luna,
    the measured default`: the status row after a key is accepted."""
    found = resolution(None, root)
    key = f"Key stored in {where}" if where else ("No key needed" if selection.provider.key_env is None else "Key found")
    if found.model == UNNAMED:
        return f"{key} · no model measured on {selection.provider.label} yet"
    tag = DERIVED_TAG if found.kind == "derived" else found.source
    return f"{key} · model {found.model}, {tag}"


def _guide_address(talk: Talk, mark: str, default: str) -> str | None:
    """Screen G2c: the address of a server you run, in a field holding the
    address offered, to edit; None on Escape. Setup's rule: `http://` or
    `https://` and a host."""
    from urllib.parse import urlsplit

    while True:
        guide_screen(talk, ADDRESS_KEYS, mark, "Your server's address?")
        talk.example("", value=default)
        try:
            answer = talk.ask("> " if talk.page is not None else f"Enter keeps {default}: ").strip()
        except EOFError as exc:
            _back(exc)
            return None
        if not answer:
            return default
        if answer.startswith(("http://", "https://")) and urlsplit(answer).hostname:
            return answer
        talk.say(f"{screen.INDENT}an address starting with http:// or https://")


def _other_provider(talk: Talk, mark: str, current: providers.Provider) -> providers.Provider | None:
    """`o` at the key: another provider, one row each in setup's
    words; a row note is the one plain line."""
    rows = provider_rows()
    names = [facts.provider.name for facts in rows]
    labels = [facts.provider.label if facts.provider.key_env else "A server you run" for facts in rows]
    width = max(len(label) for label in labels) + 2
    shown = [f"{label:<{width}}{setup_module.row_words(facts)}" for label, facts in zip(labels, rows)]
    notes = setup_module.row_notes(rows)
    guide_screen(talk, PROVIDER_KEYS, mark, "Which provider?", " ".join(" ".join(note.split()) for note in notes))
    try:
        at = talk.choose(GUIDE_CHOICE, shown, names.index(current.name) if current.name in names else 0)
    except EOFError:
        return None
    return rows[at].provider


def at_most_words(usd: float) -> str:
    """The most a call can cost, in whole cents rounded up -- `at most 1
    cent`, never a lower figure (`screen.ceiling`'s rounding) -- or in
    dollars from a dollar up."""
    cents = max(1, -(-int(round(usd * 100_000)) // 1_000)) if usd > 0 else 0
    if cents >= 100:
        return f"at most {screen.ceiling(usd)}"
    return f"at most {cents} cent{'' if cents == 1 else 's'}"


def price_status(root: Path, consent: Consent, model: str, selection: Selection, first: Mapping[str, Any]) -> str:
    """The description screen's status row (decided 2026-11-13, the
    walkthrough: the screen is the question and the field only): rule 5's
    facts in one short line -- the most a call can cost at the largest
    first call's size where a price is known (else which source prices it),
    the model and the host its base URL names, today's spend. How many calls
    the status row says as Enter starts the draft (`Drafting your goal ·
    call 1 of up to 4`), before the first is sent; the full base URL is
    Settings', Setup tab. Every other paid screen keeps its four items
    (screens rule 3)."""
    from urllib.parse import urlsplit

    base = selection.base_url or ""
    host = urlsplit(base).netloc or base.removeprefix("https://").removeprefix("http://").rstrip("/")
    price = call_price(root, consent, model)
    most = ledger.dollars_for(ledger.Usage(1, request_tokens(first), int(first["max_tokens"])), price) if price else None
    today = screen.money(ledger.today(root).spent)
    cost = f"{at_most_words(most)} a call" if most is not None else ledger.price_words(wire(root), consent).split(":")[0]
    return f"{cost[:1].upper()}{cost[1:]} · {model} at {host} · today {today}"


def _guide_goal(root: Path, talk: Talk, guided: Guided, mark: str) -> str:
    """The description's screen, and the draft's questions and review after it: `next` once
    a goal is written, `back` on Escape, `none` on *Not now* where no draft
    can be made. The description is the yes to the priced call; Enter on an
    empty line writes the scaffold. Where no test runner is found, the
    closed list chooses one after the description (`_guide_tests`), handed
    to the draft as a detected one is; Escape there comes back here."""
    detected = detect_runner(root)
    code = has_code(root)
    while True:
        if detected is not None:
            tests = f"Tests: {detected.command}, found in {detected.source}"
        elif guided.chosen:
            tests = f"Tests: {runner_words(guided.runner)}, as you chose; asked again after the description"
        else:
            tests = NO_TEST_NEXT
        consent, _ = load_trust(root)
        # The model chosen at the model screen, where none resolved.
        found = resolution(guided.model, root)
        selection = selected(root)
        model = found.model
        ready = model != UNNAMED and has_key()
        notes: tuple[str, ...] = ()
        if ready:
            try:
                _, notes = model_item(root, consent, model, measured=False, why=True)
                # Priced on the largest first call the choice after the
                # description can make: never a lower price than it may pay.
                runners = (detected,) if detected is not None else tuple(init_module.chosen_runner(argv) for argv in init_module.CHOSEN)
                first = max(draft_module.first_requests(root, model, runners), key=request_tokens)
            except (ProposerError, SnapshotError) as exc:
                talk.say(f"samt: {exc}", file=sys.stderr)
                ready, notes = False, ()
        if not ready:
            why = no_model(found, selection, root) if model == UNNAMED else missing_key(selection, root=root)
            guide_screen(talk, CHOOSE_KEYS, mark, YOURSELF_QUESTION, why.splitlines()[0].strip(), status=tests)
            guided.told(talk)
            try:
                choice = talk.choose(GUIDE_CHOICE, YOURSELF_ROWS, 0, ("y", "n"))
            except EOFError as exc:
                return "next" if _back(exc) else "back"
            if choice == 1:
                if talk.page is None:
                    talk.say(f"{screen.INDENT}{NOT_NOW_SAID}")
                return "none"
            guided.said = _write_scaffold(root, talk)
            return "next"
        guide_screen(
            talk,
            GOAL_KEYS,
            mark,
            FINISHED_QUESTION if code else DESCRIBE_QUESTION,
            status=price_status(root, consent, model, selection, first),
        )
        guided.told(talk)
        for note in notes:
            talk.lines(screen.wrap(note))
        if notes:
            talk.say("")
        try:
            description = screen.paragraph(talk.ask, talk.waiting)
        except EOFError as exc:
            return "next" if _back(exc) else "back"
        if not description:
            guided.said = _write_scaffold(root, talk)
            return "next"
        runner = detected
        if detected is None:
            if not _guide_tests(talk, mark, guided, description):
                continue  # Escape: the description again
            runner = init_module.chosen_runner(guided.runner)
        approved = _guide_draft(root, talk, consent, model, description, runner, mark)
        if approved:
            return "next"
        # Not written: the screen again, to describe it otherwise or write it yourself.
        guided.said = NOT_WRITTEN
        if talk.page is None:
            talk.say(f"{screen.INDENT}{NOT_WRITTEN}")


NOT_WRITTEN = "Not written; the scaffold stays"


def _guide_tests(talk: Talk, mark: str, guided: Guided, description: str) -> bool:
    """Screen G3t, after the description, where no runner is found: which
    language, and the test command picked from it (`LANGUAGES`). Not shown
    when the description names the language (`named_runner`): its command is
    taken, and the draft is handed it as a detected one is, so its model has
    the language and does not ask. False on Escape. The paid call waits for
    this answer: the description was its yes, and the price said covers
    every row."""
    named = named_runner(description)
    if named is not False:
        guided.runner, guided.chosen = named, True
        return True
    guide_screen(talk, RUNNER_KEYS, mark, TESTS_QUESTION, TESTS_PLAIN, status=TESTS_STATUS)
    runners = [runner for _, runner in LANGUAGES]
    default = runners.index(guided.runner) if guided.chosen and guided.runner in runners else 0
    try:
        at = talk.choose(TEST_QUESTION, [words for words, _ in LANGUAGES], default)
    except EOFError as exc:
        return _back(exc)
    guided.runner, guided.chosen = runners[at], True
    return True


def _write_scaffold(root: Path, talk: Talk) -> str:
    """The scaffold's goal half, when there is no goal file yet: what `samt
    init` writes there. A scaffold already here is left as it is. Returns
    what the next screen's status row says; at a terminal it is said here."""
    path = root / FINAL_RESULT
    if path.exists():
        return ""
    text = init_module.goal_text(root.resolve().name or "project", detect_runner(root), datetime.now().date())
    try:
        with open(path, "x", encoding="utf-8", newline="\n") as file:
            file.write(text)
    except OSError as exc:
        talk.say(f"samt: {path} could not be written: {exc}", file=sys.stderr)
        return ""
    if talk.page is None:
        talk.say(f"{screen.INDENT}{SCAFFOLD_WRITTEN}")
    return SCAFFOLD_WRITTEN


DRAFTING = "Drafting your goal"
"""The guide's status row while the draft works (`Talk.went`)."""

DRAFT_SCREEN_KEYS = {"question": DRAFT_KEYS, "review": REVIEW_KEYS, "change": CHANGE_KEYS, "refused": REVIEW_KEYS}
"""The keys of each of the draft's screens (`draft.run`'s `begin`)."""


def _guide_draft(
    root: Path, talk: Talk, consent: Consent, model: str, description: str, runner: init_module.Runner | None, mark: str = ""
) -> bool:
    """The draft's session from the guide's description: its questions and
    its review, each a screen of its own (G3q, G3r, G3c, G3d), each later
    call priced before it is sent -- on the status row in the window, on its
    own line at a terminal -- every call in the ledger as `kind="draft"`.
    True once the review's yes wrote the goal."""
    path = root / FINAL_RESULT
    expected = path.read_bytes() if path.exists() else None
    calls = 0

    def announce(model: str, request: dict[str, Any]) -> None:
        nonlocal calls
        calls += 1
        if talk.status is None:
            # At a terminal each call's line, the first's too: the
            # description's status said its price, model and host; this
            # says how many calls (the agent layer, rule 5).
            talk.tell(session_call(root, consent, model, request, calls, draft_module.MAX_CALLS))
        elif calls > 1:
            line = session_call(root, consent, model, request, calls, draft_module.MAX_CALLS)
            talk.went(f"{DRAFTING} · {line}")
        else:
            # The first call, on the description's screen: how many calls,
            # before it is sent (the plan, item 5).
            talk.went(f"{DRAFTING} · call 1 of up to {draft_module.MAX_CALLS}")

    def record(usage: dict[str, int] | None, cost: float | None, retries: int) -> None:
        if retries:
            talk.tell(retried_line(model, retries))
        entry = ledger.call(root, "draft", source="cli", model=model, tokens=usage, cost=cost, retries=retries, price=typed_price(consent, model, root))
        note = ledger.append(root, entry)
        if note is not None:
            talk.say(screen.warning(note), file=sys.stderr)

    def begin(kind: str, status: str) -> None:
        talk.new_screen(DRAFT_SCREEN_KEYS.get(kind, DRAFT_KEYS), mark=mark, status=status)

    # At once, after the Enter that started it (the walkthrough of
    # 2026-11-13: nothing showed that samt was working).
    talk.went(f"{DRAFTING} · reading the files")
    try:
        approved = draft_module.run(
            root,
            ask=talk.ask,
            say=talk.say,
            announce=announce,
            record=record,
            model=model,
            waiting=talk.waiting,
            description=description,
            runner=runner,
            choose=lambda question, rows, default, letters: talk.choose(question, rows, default, letters),
            begin=begin if talk.page is not None else None,
            example=(lambda words: talk.example(words)) if talk.page is not None else None,
        )
    except (ProposerError, SnapshotError) as exc:
        talk.say(f"samt: {exc}", file=sys.stderr)
        return False
    if approved is None:
        return False
    try:
        draft_module.write(root, approved.text, expected)
    except DraftError as exc:
        talk.say(f"samt: {exc}", file=sys.stderr)
        return False
    return True


GIT_INIT: tuple[str, ...] = ("git", "init")
"""The one argv the guide runs, in ROOT, on screen 4's Enter alone, with no
project text in it (docs/boundaries/commands.md): the git line."""

GITIGNORE_FOR: dict[str, tuple[str, ...]] = {
    "uv": (".venv",),
    "pytest": ("__pycache__", ".pytest_cache"),
    "npm": ("node_modules",),
    "cargo": ("target",),
}
"""What each runner the goal quotes will create, by a word of its command:
every name a `snapshot.SKIP_DIRS` name, so one list is the source of what
samt skips and of what it proposes git ignore (a test pins it)."""


def gitignore_names(root: Path, commands: Sequence[str]) -> tuple[str, ...]:
    """The lines of a `.gitignore` created here: the `SKIP_DIRS` names that
    exist in ROOT, then those the goal's runners will create, each once and
    as a directory (`.venv/`). Empty where a `.gitignore` is already here:
    it is created only when absent, never edited."""
    from samt.snapshot import SKIP_DIRS

    if (root / ".gitignore").exists():
        return ()
    names = [name for name in sorted(SKIP_DIRS) if name not in (".git", ".samt") and (root / name).is_dir()]
    for command in commands:
        for word, created in GITIGNORE_FOR.items():
            if word in command.split():
                names.extend(created)
    return tuple(f"{name}/" for name in dict.fromkeys(name for name in names if name in SKIP_DIRS))


def git_on_path() -> bool:
    """Is `git` here to run? The git line is shown only then (rule 5)."""
    return programs.find(GIT_INIT[0]) is not None


def git_init(root: Path) -> str | None:
    """`GIT_INIT` in ROOT, its output kept: None when it worked, else what
    went wrong, said on its line without stopping the rest."""
    import subprocess

    git = programs.find(GIT_INIT[0])
    if git is None:
        return f"{GIT_INIT[0]} is not on PATH"
    try:
        done = subprocess.run([git, *GIT_INIT[1:]], cwd=root, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError) as exc:
        return str(exc)
    if done.returncode != 0:
        return done.stderr.strip() or f"git init exited {done.returncode}"
    return None


GIT_IGNORED_TIMEOUT = 30
"""Seconds `git check-ignore` gets; past it, git could not answer."""


def git_ignored(root: Path, paths: Sequence[str]) -> frozenset[str] | None:
    """`git_answer`'s set alone."""
    return git_answer(root, paths)[0]


def git_answer(root: Path, paths: Sequence[str]) -> tuple[frozenset[str] | None, str | None]:
    """Which of `paths` (listed, relative to `root`) git ignores, and, when
    git could not say, the one line a screen says for it (`unanswered_line`):
    git's reason and the fix, so a run that reads nothing is not taken for a
    broken one. The set is the empty set where there is no git work tree or
    no git to ask (git is an
    enhancer, rule 5), None where git is there and could not answer -- a
    repository another user owns, a timeout -- so `reads` serves nothing
    (M3 of the security review of 2026-11-25).

    One `git check-ignore --stdin -z`, never a shell, the paths on stdin.
    `core.fsmonitor` is switched off on the command line: a folder can carry
    its own `.git/config`, and that setting names a command git runs when
    it reads the index. Git's own `safe.directory` refusal is kept, never
    overridden: a repository someone else owns is not trusted to say; the
    screen names the fix git gives, and the user decides."""
    if not deep_module.reads.in_git_tree(Path(root)):
        return frozenset(), None
    git = programs.find("git")
    if git is None:
        return frozenset(), None
    import subprocess

    argv = [git, "-c", "core.fsmonitor=false", "-C", str(root), "check-ignore", "--stdin", "-z"]
    feed = "".join(f"{path}\0" for path in paths).encode("utf-8")
    # git's own words in English, whatever the user's language: the one
    # message read below is git's for a `.git` that is no repository.
    env = {**os.environ, "LC_ALL": "C", "LANGUAGE": "C"}
    try:
        done = subprocess.run(argv, input=feed, capture_output=True, timeout=GIT_IGNORED_TIMEOUT, env=env)
    except subprocess.TimeoutExpired:
        return None, unanswered_line(root, f"git check-ignore gave no answer in {GIT_IGNORED_TIMEOUT} s")
    except (OSError, subprocess.SubprocessError) as exc:
        return None, unanswered_line(root, str(exc))
    if done.returncode in (0, 1):  # 1: none of them is ignored
        return frozenset(path for path in done.stdout.decode("utf-8", "replace").split("\0") if path), None
    said = done.stderr.decode("utf-8", "replace")
    if NOT_A_REPOSITORY in said:
        # A `.git` git does not take for a repository (the sample projects'
        # copies carry only HEAD and a reflog): no git here, nothing it ignores.
        return frozenset(), None
    return None, unanswered_line(root, said or f"git check-ignore exited {done.returncode}")


NOT_A_REPOSITORY = "not a git repository"
"""git's message, under `LC_ALL=C`, for a folder whose `.git` is no repository."""

UNANSWERED = "No file is read: git could not say which files it ignores here"
"""The start of `unanswered_line`: what a run inside a git work tree does
when git cannot answer (`reads.UNASKED`, decided 2026-11-26)."""

GIT_SAID_MAX = 200
"""Characters of git's reason a screen line carries at most."""


def unanswered_line(root: Path, said: str) -> str:
    """The one line a screen says when git could not answer: git's reason,
    the first line of what it said without its `fatal:`, and the fix -- the
    command git itself names when it gives one (`git config --global --add
    safe.directory ...` for a repository another user owns: WSL's /mnt/c, a
    shared drive), else the command that shows git's own words."""
    lines = [line.strip() for line in said.splitlines() if line.strip()]
    reason = lines[0] if lines else "git gave no reason"
    for prefix in ("fatal: ", "error: "):
        reason = reason.removeprefix(prefix)
    if len(reason) > GIT_SAID_MAX:
        reason = reason[: GIT_SAID_MAX - 3] + "..."
    named = next((line for line in lines if line.startswith("git config ")), None)
    fix = f"to trust this folder: {named}" if named else f"to see why: git -C {root} status"
    return f"{UNANSWERED} ({reason}); {fix}"


def with_ignores(root: Path, snapshot: Snapshot) -> Snapshot:
    """`snapshot`, told which of its listed files git ignores
    (`Snapshot.ignored`): what every run that sends or keeps file text --
    the investigator, the agents, their baseline -- takes its shelves from,
    so a file git ignores is never read (`reads.served`). When git could not
    say, the snapshot carries the line the screen says (`Snapshot.unasked`)."""
    return snapshot.ignoring(*git_answer(root, [entry.path for entry in snapshot.files]))


def _ready_facts(root: Path) -> tuple[setup_module.ReadyFacts, tuple[Any, ...]]:
    """Screen 4's facts, gathered now: git, the `.gitignore`, the note, the
    goal's commands, the coding agents found and whether a pre-commit can go in."""
    commands = goal_commands(root)
    agents = detect_agents(root, agents_home(), os.environ)
    git = not (root / ".git").exists() and git_on_path()
    notes = notes_module.plan(root)
    held = [note for note in notes if note.status == "current"]
    note = note_agent = None
    asked = False
    if not held:
        files = list(dict.fromkeys(notes_module.FOR_AGENT[agent.name] for agent in agents if agent.name in notes_module.FOR_AGENT))
        if len(files) == 1:
            note = files[0]
            note_agent = " and ".join(agent.title for agent in agents)
        else:
            asked = True
    facts = setup_module.ReadyFacts(
        git=git,
        gitignore=gitignore_names(root, commands),
        note=note,
        note_agent=note_agent or "",
        note_asked=asked,
        commands=commands,
        agents=tuple(agent.title for agent in agents),
        pre_commit=git or (root / ".git").exists(),
    )
    return facts, agents


BUDGET_KEYS = "↑↓ enter choose  esc back"
AMOUNT_KEYS = "enter keep it  esc back"
BUDGET_LETTERS = ("y", "o", "n")
BUDGET_PLAIN = "Within it, checks and the agents run when needed; past it, samt asks."
AMOUNT_QUESTION = "How much a day, at most?"
AMOUNT_PLAIN = "Every call is still priced, recorded and shown."
AMOUNT_STATUS = "An amount in dollars above zero, like 0.25"
BUDGET_ROUNDS = 20
"""The suggested budget covers about this many rounds of a check and a run
of the agents, each at what it typically costs at the provider's price now:
a working day of the closed loop, three rounds a task, six or seven tasks.
Since 2026-11-21; until then three rounds at the most each could cost,
which read $1.70 a day for runs that cost about a cent."""

BUDGET_FLOOR = 0.10
BUDGET_CEILING = 0.50
"""The suggested budget is never under or over these, in dollars: a figure
a new user will not fear, and one that still covers a round. Any other
amount is one `o` away."""


def budget_title(usd: float) -> str:
    return f"Let samt spend up to ${usd:.2f} a day without asking?"


def budget_rows(usd: float) -> tuple[str, str, str]:
    return (f"Yes, up to ${usd:.2f} a day", "Another amount", "No, ask me each time")


def budget_status(usd: float) -> str:
    return f"${usd:.2f}: about {BUDGET_ROUNDS} rounds of a check and the agents, typically · each call recorded"


def suggested_budget(root: Path) -> float | None:
    """The guide's suggested budget: samt's own arithmetic on the
    provider's live price, never a table -- `BUDGET_ROUNDS` rounds of a
    check and a run of the agents at what each typically costs now (the
    check's request with the recorded plain runs' output, `measure.TYPICAL`;
    the agents' typical figure, `measure.TYPICAL_AGENTS`), rounded up to the
    next 10 cents and kept between `BUDGET_FLOOR` and `BUDGET_CEILING`. The
    most is not the figure: the budget binds per call (`loop_agents`), so a
    budget under a run's worst case still runs it while each call fits.
    None where any figure is missing (no model, no goal to load, no price
    listed): the screen is then left out."""
    try:
        found = resolution(None, root)
        model = found.model
        if model == UNNAMED:
            return None
        # The goal as written; the state file is written only at Ready, so
        # the skeleton stands in for it (it adds no Done line to the figure).
        goal = read_input(root / FINAL_RESULT)
        inputs = Inputs(
            phases=parse_final_result(goal),
            state=parse_project_state("\n".join(SKELETON)),
            principles=parse_principles(goal),
        )
        snapshot = take(root)
        consent = Consent()  # no typed price here yet: the provider's list prices it
        selection = selected(root)
        where = destination(root)
        judging = judge_wire(root, consent, None, None, specialists=model)
        judging, _ = default_judge(root, consent, where, judging, specialists=model)
        _, _, (agents_typical, _) = agents_cost_item(
            root, consent, inputs, snapshot, None, None,
            roles=agents_module.ROLES, model=model, selection=selection, judging=judging, where=where,
            run_tests=True, checks_model=False,
        )
        request = build_request(render(snapshot), inputs, model, run_tests=True)
        back = min(measure_module.TYPICAL["plain"].tokens_out, int(request["max_tokens"]))
        check_typical = ledger.dollars_for(ledger.Usage(1, request_tokens(request), back), call_price(root, consent, model))
    except Exception:
        return None
    if agents_typical is None or check_typical is None:
        return None
    tenths = math.ceil(round(BUDGET_ROUNDS * (check_typical + agents_typical) * 10, 6))
    return min(max(tenths / 10, BUDGET_FLOOR), BUDGET_CEILING)


def _guide_budget(root: Path, talk: Talk, mark: str, guided: Guided) -> str:
    """The budget screen: the daily budget,
    asked once. The mark rests on `n`, so Enter alone grants nothing; `y`
    takes the suggested figure, `o` asks for another (`_guide_amount`). `next` with
    `guided.budget` set or cleared, `back` on Escape. Where no figure can
    be suggested the screen is left out."""
    suggested = suggested_budget(root)
    if suggested is None:
        guided.budget = None
        return "next"
    while True:
        guide_screen(talk, BUDGET_KEYS, mark, budget_title(suggested), BUDGET_PLAIN, status=budget_status(suggested))
        guided.told(talk)
        try:
            answer = BUDGET_LETTERS[talk.choose(GUIDE_CHOICE, budget_rows(suggested), 2, BUDGET_LETTERS)]
        except EOFError as exc:
            _back(exc)
            return "back"
        if answer == "n":
            guided.budget = None
            return "next"
        if answer == "y":
            guided.budget = suggested
            return "next"
        amount = _guide_amount(talk, mark, guided.budget or suggested)
        if amount is not None:
            guided.budget = amount
            return "next"


def _guide_amount(talk: Talk, mark: str, default: float) -> float | None:
    """Another amount, in a field holding the figure to edit;
    None on Escape (back to the budget screen). Zero, a negative or words are asked again."""
    while True:
        guide_screen(talk, AMOUNT_KEYS, mark, AMOUNT_QUESTION, AMOUNT_PLAIN, status=AMOUNT_STATUS)
        talk.example("", value=f"${default:.2f}")
        try:
            answer = talk.ask("> " if talk.page is not None else f"Enter keeps ${default:.2f}: ").strip()
        except EOFError as exc:
            _back(exc)
            return None
        if not answer:
            return default
        try:
            value = float(answer.lstrip("$"))
        except ValueError:
            value = 0.0
        if value > 0 and math.isfinite(value):
            return round(value, 2) if value >= 0.01 else value
        talk.say(f"{screen.INDENT}{AMOUNT_STATUS.lower()}")


DRIFT_QUESTION = setup_module.LANES_QUESTION
DRIFT_PLAIN = "samt counts the files your coding agent changes outside a task's own files, and tells you, never the agent."
DRIFT_ROWS = ("Yes, watch for drift", "No")
DRIFT_LETTERS = ("y", "n")
DRIFT_STATUS = "Free: code counts the files, no model"
"""The drift screen: `samt setup`'s one question, asked in the guide too,
one key, the mark on `y` -- Enter is yes, as in setup."""


def _guide_drift(talk: Talk, mark: str, guided: Guided) -> str:
    """The drift screen, before *Ready*: `next` with `guided.lanes` set,
    `back` on Escape. Nothing is recorded here; *Ready* records it with the
    rest, and `n` there records nothing at all."""
    guide_screen(talk, DRIFT_KEYS, mark, DRIFT_QUESTION, DRIFT_PLAIN, status=DRIFT_STATUS)
    guided.told(talk)
    try:
        answer = DRIFT_LETTERS[talk.choose(GUIDE_CHOICE, DRIFT_ROWS, 0 if guided.lanes else 1, DRIFT_LETTERS)]
    except EOFError as exc:
        _back(exc)
        return "back"
    guided.lanes = answer == "y"
    return "next"


READY_QUESTION = "Set up this folder like this?"
READY_ROWS = ("Yes, do all of it", "Choose line by line", "Not now")
READY_LETTERS = ("y", "c", "n")
READY_STATUS = "All free: nothing paid runs on its own"
"""The ready screen: one Enter does it all, the mark on `y`. The mode
it records (`setup.GUIDE_MODE`) is said on Home's status row once it is set
up, and on Settings' Setup tab; it is no line here any more."""
DOING_TITLE = "Setting up this folder"


def _guide_ready(root: Path, talk: Talk, mark: str, guided: Guided, *, home: bool) -> str:
    """The ready screen: `done` once Enter (or `c`, line by line) did it, `none`
    after `n`, which writes nothing, `back` on Escape."""
    facts, _ = _ready_facts(root)
    facts = replace(facts, budget=guided.budget, lanes=guided.lanes, model=guided.model, model_asked=guided.model_asked)
    status = READY_STATUS if guided.budget is None else ready_budget_status(guided.budget)
    guide_screen(talk, READY_KEYS, mark, READY_QUESTION, status=status)
    guided.told(talk)
    talk.lines(screen.body_lines(tuple(screen.Row(name, words) for name, words in setup_module.ready_lines(facts))))
    talk.say("")
    try:
        answer = READY_LETTERS[talk.choose(GUIDE_CHOICE, READY_ROWS, 0, READY_LETTERS)]
    except EOFError as exc:
        _back(exc)
        return "back"
    if answer == "n":
        if not home:
            talk.say(f"{screen.INDENT}{NOT_NOW_SAID}")
        return "none"
    done = _guide_do(root, talk, facts, line_by_line=answer == "c", mark=mark, declined=guided.declined)
    if done and not home:
        talk.lines(screen.Section("Next", next_rows(root)).lines())
    return "done"


def ready_budget_status(usd: float) -> str:
    """The ready screen's status row with a budget chosen on the budget screen."""
    return f"Spends up to ${usd:.2f} a day on its own; past it, asks"


def _guide_consent(
    root: Path, budget: float | None = None, lanes: bool | None = None, *, model: str | None = None, declined: bool = False
) -> Consent:
    """What one Enter records: balanced, the tests on, the hooks on, and --
    where a model resolves -- where automatic work goes, with the key in use
    bound to it, as setup records them at a terminal. With a `budget` (a yes
    on the budget screen) and a destination: Automatic with it as its daily
    limit (one number). With no key for a
    provider that reads one, no destination: setup without a key records
    nothing paid (the plan, step 6), and a key added later
    through setup records it then. `model`: the one chosen at the model
    screen. `declined`: no to this folder's `.env` key, which is then bound
    to nothing recorded."""
    selection = selected(root)
    found = resolution(model, root)
    destination_ = None
    bound = None
    if not selection.problem and selection.base_url is not None and found.model != UNNAMED:
        destination_ = Destination(provider=selection.provider.name, model=found.model, base_url=selection.base_url)
        if selection.provider.key_env is not None:
            in_use = credential(selection)
            if in_use.value is None or (declined and in_use.source == "env_file"):
                destination_ = None
            else:
                try:
                    bound = keystore.digest(selection.provider.key_env, in_use.value, create=True)
                except keystore.KeystoreError:
                    bound = None
    if budget is not None and destination_ is not None:
        return Consent(
            mode="automatic", daily_limit_usd=budget, run_tests=True, hooks=True, destination=destination_, key_digest=bound, lanes=lanes
        )
    return Consent(mode=setup_module.GUIDE_MODE, run_tests=True, hooks=True, destination=destination_, key_digest=bound, lanes=lanes)


class Doing:
    """The ready screen's lines as they are done, each ticked
    (✓) or `failed` and why, the rest going on. In the window the screen is
    drawn again at each line, the lines not done yet beneath, the one being
    done saying what it does; at a terminal each line is said as it ends."""

    def __init__(self, talk: Talk, mark: str, lines: Sequence[tuple[str, str]]) -> None:
        self.talk, self.mark = talk, mark
        self.ahead = [name for name, _ in lines]
        self.words = dict(lines)
        self.done: list[tuple[str, str, bool]] = []
        if talk.page is None:
            talk.say("")
            talk.say(DOING_TITLE)
        self._draw()

    def _draw(self) -> None:
        if self.talk.page is None:
            return
        doing = self.ahead[0] if self.ahead else None
        count = len(self.done) + len(self.ahead)
        status = f"Setting up · {len(self.done) + 1} of {count}: {doing}" if doing else ""
        guide_screen(self.talk, DOING_KEYS, self.mark, DOING_TITLE, status=status)
        rows = [screen.Row(f"{'✓' if ok else 'failed'} {name}".ljust(13), words) for name, words, ok in self.done]
        rows += [screen.Row(f"  {name}".ljust(13), self.words.get(name, "") if name == doing else "") for name in self.ahead]
        self.talk.lines(screen.body_lines(tuple(rows)))

    def tick(self, name: str, words: str, *, ok: bool = True) -> None:
        if name in self.ahead:
            self.ahead.remove(name)
        self.done.append((name, words, ok))
        if self.talk.page is None:
            self.talk.lines(screen.body_lines((screen.Row(f"{'✓' if ok else 'failed'} {name}".ljust(13), words),)))
        else:
            self._draw()

    def skip(self, name: str) -> None:
        """A line not wanted (`c`, line by line): it leaves the list."""
        if name in self.ahead:
            self.ahead.remove(name)
            self._draw()


def _ticked(talk: Talk, name: str, words: str, *, ok: bool = True) -> None:
    """One line of a list as it finished (✓) or failed, without stopping the rest."""
    mark = "✓" if ok else "failed"
    talk.lines(screen.body_lines((screen.Row(f"{mark} {name}".ljust(13), words),)))


def _guide_do(
    root: Path, talk: Talk, facts: setup_module.ReadyFacts, *, line_by_line: bool, mark: str = "", declined: bool = False
) -> bool:
    """The ready screen's lines, in their order, each ticked as
    it finishes or said as it fails without stopping the rest; with
    `line_by_line` (`c`) each is asked first, today's question where there
    is one, this screen's answer its default. True when the setup was
    recorded."""

    def wanted(question: str) -> bool:
        if not line_by_line:
            return True
        try:
            return setup_module._ask_yes_no(talk.ask, talk.say, question, True)
        except SetupError:
            return False

    doing = Doing(talk, mark, setup_module.ready_lines(facts))
    if facts.git:
        if wanted("Start a repository here (git init)?"):
            problem = git_init(root)
            doing.tick("git", problem or "started", ok=problem is None)
        else:
            doing.skip("git")
    if facts.gitignore:
        if wanted("Create .gitignore?"):
            try:
                with open(root / ".gitignore", "x", encoding="utf-8", newline="\n") as file:
                    file.write("".join(f"{name}\n" for name in facts.gitignore))
                doing.tick(".gitignore", "created")
            except OSError as exc:
                doing.tick(".gitignore", f"not created: {exc.strerror or exc}", ok=False)
        else:
            doing.skip(".gitignore")
    if facts.note is not None:
        note = next(note for note in notes_module.plan(root) if note.name == facts.note)
        if not line_by_line or notes_module.offer(talk.ask, note):
            try:
                notes_module.install(root, facts.note)
                doing.tick(facts.note, "note added")
            except notes_module.NotesError as exc:
                doing.tick(facts.note, str(exc), ok=False)
        else:
            doing.skip(facts.note)
    elif facts.note_asked:
        rows, said = _agent_notes(root, notes_module.plan(root), write=True, talk=talk)
        doing.skip("note")
        for row in rows:
            doing.tick(row.label, row.text)
    consent = _guide_consent(root, facts.budget, facts.lanes, model=facts.model, declined=declined)
    recorded = False
    try:
        if line_by_line:
            # The drift screen answered its question already: handed on as
            # given, so the line-by-line setup does not ask it a second time
            # (found 2026-12-22, a trial on a real project).
            consent = resolve_setup(
                consent,
                Answers(lanes=facts.lanes),
                tty=True,
                ask=talk.ask,
                say=talk.say,
                found=detect_agents(root, agents_home(), os.environ),
                commands=facts.commands,
            )
        applied = apply_setup(root, consent)
        recorded = True
        if facts.model_asked:
            chosen = consent.destination.model if consent.destination is not None else None
            doing.tick("model", chosen or setup_module.NO_MODEL_LINE, ok=chosen is not None)
        doing.tick("hooks", "installed" if applied.written else "none installed")
        doing.tick("tests", "on" if consent.run_tests else "off")
        if consent.lanes:
            doing.tick("drift", "watched")
        else:
            doing.skip("drift")
        if facts.budget is not None:
            if consent.mode == "automatic" and consent.daily_limit_usd is not None:
                doing.tick("budget", f"up to ${consent.daily_limit_usd:.2f} a day")
            else:
                doing.tick("budget", f"none: {consent.mode} mode", ok=consent.mode != "automatic")
    except SetupError as exc:
        doing.tick("hooks", str(exc), ok=False)
        doing.skip("model")
        doing.skip("tests")
        doing.skip("drift")
        doing.skip("budget")
    if wanted(f"Write {PROJECT_STATE}?"):
        try:
            planned = plan_sync(root)
            write_sync(planned)
            doing.tick("state", f"{PROJECT_STATE} written")
        except (SyncError, SnapshotError) as exc:
            doing.tick("state", str(exc), ok=False)
    else:
        doing.skip("state")
    if wanted("Take the snapshot samt compares later changes with?"):
        try:
            taken = baseline.take(root, with_ignores(root, take(root)), commit=history.head(root))
            count = len(taken.baseline.files)
            doing.tick("snapshot", f"{screen.plural(count, 'file')}, {baseline.size_words(taken.bytes)}, kept outside this folder")
        except (baseline.BaselineError, SnapshotError) as exc:
            doing.tick("snapshot", str(exc), ok=False)
    else:
        doing.skip("snapshot")
    return recorded


def home_next(root: Path) -> tuple[str | None, str, str]:
    """For Home's *Next*, through `cli` as the window reads every store: the
    command that starts the one coding agent found here (None for none or
    several), which of samt's hooks are installed, in the user's words, and
    that agent's name as spelled (`Claude Code`), empty with none.
    Free and never raises: a lookup over files."""
    try:
        agents = detect_agents(root, agents_home(), os.environ)
        agent = agents[0].name if len(agents) == 1 else None
        pre_commit = (Path(root) / hooks_module.PRE_COMMIT).is_file() and hooks_module.MARKER in (
            Path(root) / hooks_module.PRE_COMMIT
        ).read_text(encoding="utf-8", errors="replace")
        stop = stop_hook_installed(root)
    except Exception:
        return None, "", ""
    titles = " and ".join(agent.title for agent in agents) or "a coding agent"
    parts = [words for words, there in (("a check before each commit", pre_commit), (f"one when {titles} stops", stop)) if there]
    title = agents[0].title if len(agents) == 1 else ""
    return agent, ("installed: " + ", and ".join(parts)) if parts else "none installed", title


def next_rows(root: Path) -> tuple[str | screen.Row, ...]:
    """What to do next once the folder is set up -- the closing *Next* of
    `samt init --write`, and Home's after the guide: start the coding agent,
    send it the first message (`notes.FIRST_MESSAGE`), check."""
    agents = detect_agents(root, agents_home(), os.environ)
    start = f"Start {agents[0].title} here: {agents[0].name}" if len(agents) == 1 else "Start your coding agent here"
    check = "no model call"
    try:
        inputs = load(root)
        if needs_a_model(root, inputs, run_tests=True, listed=[entry.path for entry in take(root).files], truncated=False):
            check = "1 model call, priced first"
    except Exception:
        check = "priced before any model call"
    # Three lines (init.md's closing *Next*).
    return (
        screen.Row("1", start),
        screen.Row("2", "Send it this first message:"),
        screen.Row("", f"    {notes_module.FIRST_MESSAGE}"),
        screen.Row("3", f"Run samt check to see where it stands ({check})"),
    )


# --- samt setup / pause / resume ---------------------------------------------------

setup_app = typer.Typer(add_completion=False, pretty_exceptions_show_locals=False)


def transcript_secrets(selection: providers.Selection) -> list[str]:
    """What no transcript `samt measure` writes may hold: the key a call
    goes with, wherever it came from (`proposer.credential`) -- a key
    `samt setup` stored is in no environment variable."""
    found = credential(selection)
    return [found.value] if found.value else []


def model_offer(found: Resolution, current: Consent, selection: providers.Selection, root: Path = Path(".")) -> setup_module.Offer:
    """What the model question offers at `samt setup`, from the resolution
    for this project (`found`): the recorded model where the resolution is
    the project's choice, the measured default where the row ranks one and
    the provider's list still shows it, every model measured on this
    machine on the row with one plain sentence (`measure.offered`, best
    first, a number picks one; the counts are the doctor's), and the list itself
    through the filters (`setup.candidates`), read once for the process and
    never kept."""
    listing, why = listing_once(selection)
    recorded = found.model if found.kind == "chosen" else None
    when = found.source.removeprefix("chosen at samt setup") if found.kind == "chosen" else ""
    measured = None
    top = found.derived.chosen if found.derived is not None else None
    if top is not None and (listing is None or listing.shows(top.destination.model)):
        # A default the list no longer shows is no default here; a list
        # that could not be read leaves it standing (`Offer.unread` says).
        measured = top.destination.model
    offered, uncounted = measure_module.offered(selection.provider.name, selection.base_url, measured)
    rows = []
    for each in offered:
        # One plain sentence each (`measure.short_words`); the counts -- runs,
        # failed replies, the bar, whether it ranks -- are `samt doctor`'s.
        model = each.destination.model
        tags = ["the measured default"] if model == measured else []
        if listing is not None and not listing.shows(model):
            tags.append(f"not on {selection.label}'s list today")
        rows.append(setup_module.MeasuredRow(model, each.sentence + (f" ({'; '.join(tags)})" if tags else "")))
    return setup_module.Offer(
        provider=selection.provider,
        recorded=recorded,
        recorded_when=when,
        measured=measured,
        candidates=setup_module.candidates(listing, selection.provider),
        unread=why if listing is None else "",
        measured_rows=tuple(rows),
        uncounted=uncounted or "",
    )


@setup_app.command()
def setup(
    root: RootArgument = Path("."),
    mode: Annotated[
        str | None,
        typer.Option(
            "--mode",
            metavar="manual|balanced|automatic",
            help=(
                "manual: you run every check yourself. balanced: samt looks again on its own, "
                "for free; a check that runs your tests or calls the model waits for you. "
                "automatic: spends up to a daily budget (--limit) without asking; past it, samt asks."
            ),
        ),
    ] = None,
    run_tests: Annotated[
        bool | None,
        typer.Option(
            "--run-tests/--no-run-tests",
            help="Run the project's tests each time Samt checks, as if --run-tests were typed every time.",
        ),
    ] = None,
    hooks_answer: Annotated[
        bool | None,
        typer.Option(
            "--hooks/--no-hooks",
            help="Install (or remove) the git pre-commit and a stop hook per coding agent found here. Not in manual mode.",
        ),
    ] = None,
    limit: Annotated[
        float | None,
        typer.Option(
            "--limit",
            metavar="USD",
            help="The daily budget, in USD: within it paid steps run without asking; past it, samt asks. Required for --mode automatic.",
        ),
    ] = None,
    timeout: Annotated[
        float | None,
        typer.Option(
            "--timeout",
            metavar="SECONDS",
            min=1,
            help=(
                "Seconds each of the project's test commands may take, on every run here: samt check, "
                "samt watch, samt mcp, samt seal and the pre-commit. Default 120. A longer one "
                "needs a terminal; --timeout on a run still wins for that run."
            ),
        ),
    ] = None,
    price_in: Annotated[
        float | None,
        typer.Option(
            "--price-in",
            metavar="USD",
            help=(
                "What the selected model costs per million input tokens, for a provider that sends "
                "no price with its responses; the limit is then counted in it. With --price-out, at a terminal."
            ),
        ),
    ] = None,
    price_out: Annotated[
        float | None,
        typer.Option("--price-out", metavar="USD", help="Per million output tokens; with --price-in."),
    ] = None,
    lanes: Annotated[
        bool | None,
        typer.Option(
            "--lanes/--no-lanes",
            help=(
                "Watch for drift: when you approve a samt next instruction, count the files changed outside "
                "that task's files and tell you when they reach a limit. Free. Turning it off needs a terminal."
            ),
        ),
    ] = None,
    lane_limit: Annotated[
        int | None,
        typer.Option(
            "--lane-limit",
            metavar="FILES",
            help="How many files off a task's lane tell you (default 3: you are told at the third; a lost test tells you at once). A higher one needs a terminal.",
        ),
    ] = None,
    show: Annotated[
        bool, typer.Option("--show", help="Print the answers as they stand and exit; asks nothing.")
    ] = False,
    store: Annotated[
        str | None,
        typer.Option(
            "--store",
            metavar="auto|keyring|file",
            help=(
                "Where a key typed at the key question goes: auto (the default) keeps it in the OS "
                "credential store and, where none answers, in a file only you can read, said when it "
                "happens; keyring fails instead of falling back; file never touches the store. At a terminal."
            ),
        ),
    ] = None,
    forget_key: Annotated[
        bool,
        typer.Option(
            "--forget-key",
            help=(
                "Remove every key samt setup stored, for every project on this machine, and nothing "
                "else. Works without a terminal; run it alone."
            ),
        ),
    ] = False,
) -> None:
    """Choose, once per project, where model calls go and how much Samt does on its own.

    At a terminal it asks five questions. 1: the provider (OpenRouter
    recommended) and its key -- typed with the input hidden and kept in the
    OS credential store, or where none answers in a file only you can read
    (--store) -- unless the environment holds one, which is used before
    anything stored. 2: the model. 3: the mode. 4: whether to run the
    project's tests (and then how long each test command may take,
    --timeout, which every run here then uses). 5: whether to install the
    free checks (the hooks), and whether to watch for drift (--lanes). One more where it applies: the daily budget
    (required for automatic), and on a provider that sends no price with
    its responses what that model costs, per million input and output
    tokens (--price-in, --price-out), so the limit has something to count;
    required for automatic there, free by default on a local server.
    Records the answers outside the project, in your
    config directory, keyed by this folder's path. Re-run it to change
    them. Without a terminal nothing is asked, and a flag may only lower an
    answer -- a lower mode, a lower limit, a shorter timeout,
    --no-run-tests, --no-hooks; a flag left out keeps the current answer.
    Raising anything, a price included, needs a terminal. A folder never
    set up is manual. No flag carries a key. --forget-key removes every
    stored key.

    Exit codes: 0 recorded (or shown, or forgotten). 2 refused -- a raise
    with no terminal, no flag at all with no terminal, --hooks with manual,
    automatic without --limit, automatic on a provider that sends no price
    without a price, --store keyring where no store answers, --store with no
    terminal, --forget-key with another flag, a hooks plan that refused, a
    trust file that could not be written -- and then nothing changed but a
    key already typed, which is said.
    """
    _utf8(sys.stdout)
    _utf8(sys.stderr)
    if forget_key:
        _forget_keys(
            mode=mode, run_tests=run_tests, hooks=hooks_answer, limit=limit, timeout=timeout, price_in=price_in,
            price_out=price_out, show=show, store=store, lanes=lanes, lane_limit=lane_limit,
        )
    if not Path(root).is_dir():
        emit(f"samt: {root} is not a directory", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)
    if mode is not None and mode not in MODES:
        emit(f"samt: --mode must be one of {', '.join(MODES)}; got {mode!r}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)
    if store is not None and store not in keystore.CHOICES:
        emit(f"samt: --store must be one of {', '.join(keystore.CHOICES)}; got {store!r}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)
    current, note = load_trust(root)
    if show:
        # The project's .env as every run reads it, for the key line: names
        # and places, never a value, and the store is not asked.
        apply_env_file(root)
        emit(render_setup(root, current, note, key_line(root), expert=True), end="")
        raise typer.Exit(code=EXIT_OK)
    given = Answers(  # type: ignore[arg-type]
        mode=mode,
        run_tests=run_tests,
        hooks=hooks_answer,
        limit=limit,
        price_in=price_in,
        price_out=price_out,
        timeout=timeout,
        lanes=lanes,
        lane_limit=lane_limit,
    )
    setup_body(root, given, store=store, talk=at_terminal())


def setup_body(root: Path, given: Answers, *, store: str | None, talk: Talk) -> None:
    """`samt setup`'s body, after its flags are read and checked: the
    questions at a terminal, or what the flags lower off one, then what is
    recorded. The command line runs it with the terminal's `Talk`; the
    window's Settings will with a pane's, the key in its hidden field."""
    current, note = load_trust(root)
    if store is not None and not talk.tty:
        talk.say(f"samt: {STORE_NEEDS_TERMINAL}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)
    if talk.tty and guided(root) and not given.any and store is None:
        # A folder not set up, asked at a terminal or in the window: the
        # guide's screens from the key screen on (the plan,
        # item 1); on a folder set up, the questions as before.
        first_run_body(root, talk, start="key", home=talk.pick is not None)
    if note is not None and not trust_unconfirmed(note):
        # Setup is about to write a fresh entry and its fingerprint: the note
        # about the one it replaces is not a warning, --show still says it.
        talk.say(screen.warning(note), file=sys.stderr)
    # The price is for the provider and model a call would go to now: the
    # project's .env read as every run reads it, then the one selection rule.
    _, env_problem = apply_env_file(root)
    if env_problem:
        talk.say(screen.warning(env_problem), file=sys.stderr)
    try:
        recorded = _setup_answers(root, current, given, talk=talk, store=store or "auto")
    finally:
        pick(None)  # the provider picked here is recorded, or nothing is
    raise typer.Exit(code=EXIT_OK if recorded else EXIT_NO_REPORT)


def _setup_answers(root: Path, current: Consent, given: Answers, *, talk: Talk, store: str, opened: bool = False) -> bool:
    """Setup's questions and what they record, after the flags are read:
    at a terminal the opening (`setup.OPENING`, unless `opened`: `samt init
    --write` showed it as its offer), the provider and the key first, then
    `setup.resolve`'s questions, then the summary, then the probe's offer.
    Returns whether the answers were recorded; a refusal is said here. The
    one flow `samt setup` and `samt init --write` both run."""
    tty = talk.tty
    typed_key = False
    if tty:
        if not opened:
            talk.say(setup_module.OPENING.render())
        # Where calls go and what key they carry, first: the model's list
        # needs the key.
        try:
            typed_key = provider_and_key(root, store, talk)
        except SetupError as exc:
            talk.say(f"samt: {exc}", file=sys.stderr)
            return False
    selection = selected(root)
    provider = None if selection.problem else selection.provider
    found = resolution(None, root)
    # The environment names the model, or the person does: at a terminal the
    # model question offers what this project recorded, the measured default
    # and the provider's list (`setup.ask_model`); off one nothing is asked.
    model_name = found.model if provider is not None and found.kind == "environment" else None
    offer = None
    if provider is not None and selection.base_url is not None and model_name is None and tty:
        offer = model_offer(found, current, selection, root)
    bound = None
    if tty and provider is not None and provider.key_env is not None:
        # The key in use as setup runs, bound with the destination recorded here.
        in_use = credential(selection)
        if in_use.value is not None:
            try:
                bound = keystore.digest(provider.key_env, in_use.value, create=True)
            except keystore.KeystoreError as exc:
                talk.say(f"samt: {exc}", file=sys.stderr)
                return False
    try:
        consent = resolve_setup(
            current,
            given,
            tty=tty,
            ask=talk.ask,
            say=talk.say,
            provider=provider,
            model=model_name,
            base_url=None if provider is None else selection.base_url,
            offer=offer,
            key_digest=bound,
            found=detect_agents(root, agents_home(), os.environ),
            commands=goal_commands(root),
        )
        applied = apply_setup(root, consent)
    except SetupError as exc:
        talk.say(f"samt: {exc}", file=sys.stderr)
        if typed_key:
            talk.say(f"samt: {KEY_STAYS}", file=sys.stderr)
        return False
    except Exception:
        talk.say("samt: internal error, this is a bug in Samt", file=sys.stderr)
        talk.say(traceback.format_exc(), file=sys.stderr, end="")
        raise typer.Exit(code=EXIT_NO_REPORT) from None
    # The summary says what the hooks answer did and where the answers are
    # recorded, once, on its last line; the install lines are `samt hooks`'.
    recorded, _ = load_trust(root)
    talk.say(render_setup(root, recorded, None, key_line(root), applied), end="")
    if tty and recorded.destination is not None:
        offer_probe(root, recorded, talk)
    return True


def goal_commands(root: Path) -> tuple[str, ...]:
    """The test commands FINAL_RESULT.md quotes, each once, in the goal's
    order: what setup's tests question names. None where the goal is
    missing or does not parse -- the question still asks."""
    try:
        phases = parse_final_result(read_input(Path(root) / FINAL_RESULT))
    except Exception:
        return ()
    quoted = (" ".join(argv) for phase in phases for text in phase.criteria for argv in quoted_commands(text))
    return tuple(dict.fromkeys(quoted))


PROBE_HINTS: tuple[tuple[tuple[str, ...], str], ...] = (
    (("rejected the credentials",), "samt setup again types a new key"),
    (("insufficient credits", "lack of credit"), "add credit to the account the key belongs to, then samt doctor"),
    (
        ("supports tools", "has no endpoint for", "offers tools and tool_choice", "has no model named"),
        "pick another model: samt setup again",
    ),
)
"""What to do after a probe at setup that failed, by what the failure said."""


def probe_question(root: Path, consent: Consent, selection: Selection, model: str, **words: str) -> str:
    """The fixed probe's four items and its question (`setup.probe_question`),
    priced before it is sent: setup's last question, and -- with the window's
    `title` and `question` -- `samt doctor`'s probe from the Health tab. The
    provider's listed price where it sends one, else the price typed at
    setup; today's spend so far."""
    provider = selection.provider
    if provider.priced:
        price, source = listed_price(model, provider), f"{provider.label}'s listed price"
    else:
        price, source = ledger.typed(consent, provider.name, model, selection.base_url), "the price you typed"
    return setup_module.probe_question(
        model,
        selection.label,
        selection.base_url or "",
        tokens_in=measure_module.tokens_of(len(json.dumps(probe_request(model)))),
        tokens_out=PROBE_MAX_TOKENS,
        price=price,
        price_source=source,
        priced=ledger.price_words(wire(root), consent),
        spent=ledger.today(root).spent,
        **words,
    )


def offer_probe(root: Path, consent: Consent, talk: Talk) -> None:
    """Setup's last question, at a terminal, once a destination is recorded:
    one fixed probe to it -- the doctor's own (`doctor.live`), no project
    content -- priced before it is asked (`setup.probe_question`), sent only
    on a typed yes, gated like every paid call (`permit_call`), and put in
    the ledger as `source="setup"`. Not offered without a key, or where the
    provider's list refused the key or does not list the model. A failure
    is said with what to do; setup's exit code is not the probe's."""
    destination = consent.destination
    assert destination is not None
    selection = selected(root)
    provider = selection.provider
    if selection.problem or not destination.covers(provider.name, destination.model, selection.base_url) or not has_key():
        return
    listing, why = listing_once(selection)
    model = destination.model
    if why == refused_key(selection) or (listing is not None and not listing.shows(model)):
        return
    question = probe_question(root, consent, selection, model)
    if not setup_module.ask_probe(probing(talk, "checking the model, 1 call"), question):
        return
    try:
        permit_call(root, consent, env=False)
    except Held as exc:
        talk.say(f"samt: no probe: {exc}", file=sys.stderr)
        return
    checked = doctor.live(model, selection=selection)
    # Setup's own words for the answer; the doctor's provider line, with the
    # strict words and the upstream, is `samt doctor`'s and is not this.
    failed = checked.status is doctor.Status.FAIL
    hint = next((hint for words, hint in PROBE_HINTS if any(each in checked.detail for each in words)), None) if failed else None
    for line in setup_module.probe_lines(
        model, ok=not failed, detail=checked.detail, tokens=checked.tokens, cost=checked.cost, hint=hint
    ):
        talk.say(line, flush=True)
    if checked.retries:
        talk.say(f"samt: {retried_line(model, checked.retries)}", file=sys.stderr)
    note = ledger.append(
        root,
        ledger.call(
            root,
            "probe",
            source="setup",
            model=model,
            tokens=checked.tokens,
            cost=checked.cost,
            retries=checked.retries or 0,
            price=typed_price(consent, model, root),
        ),
    )
    if note:
        talk.say(screen.warning(note), file=sys.stderr)


STORE_NEEDS_TERMINAL = "--store chooses where a key typed at the key question goes; run samt setup at a terminal"
KEY_STAYS = "the key typed above is stored; samt setup --forget-key removes it"
FORGET_ALONE = "--forget-key changes nothing else; run it alone"


def _forget_keys(**others: Any) -> None:
    """`samt setup --forget-key`: every key samt setup stored, removed from
    the place the record names, and named; off a terminal too -- it only
    removes. Alone: with any other flag nothing is done, exit 2. The
    environment and every `.env` are left as they are, and said."""
    given = [f"--{name.replace('_', '-')}" for name, value in others.items() if value not in (None, False)]
    if given:
        emit(f"samt: {FORGET_ALONE} (also given: {', '.join(given)})", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)
    labels = {row.key_env: row.label for row in providers.PROVIDERS.values() if row.key_env}
    forgotten = keystore.forget(providers.KEY_NAMES)
    for name, where in forgotten.removed:
        emit(
            f"samt: removed the {labels.get(name, name)} key from {where}; every project on this machine now "
            f"reads {name} from the shell or a .env, or asks at the next samt setup",
            file=sys.stderr,
        )
    for name in dict.fromkeys(name for name, _ in forgotten.removed):
        if os.environ.get(name):
            emit(f"samt: {name} is still set in this shell; samt never changes the environment or a .env", file=sys.stderr)
    for problem in forgotten.problems:
        emit(f"samt: {problem}", file=sys.stderr)
    if not forgotten.removed and not forgotten.problems:
        emit("samt: nothing removed: no key is stored", file=sys.stderr)
    raise typer.Exit(code=EXIT_NO_REPORT if forgotten.problems else EXIT_OK)


def key_line(root: Path) -> str:
    """`--show`'s key line, in the doctor's words: where the selected row's
    key comes from. Presence only: the record and the environment are read,
    never a value, and never the store."""
    selection = selected(root)
    provider = selection.provider
    name = provider.key_env
    if name is None:
        return f"none needed ({provider.label} reads no key)"
    if os.environ.get(name):
        origin = env_origin(name)
        return f"{name} from {origin}" if origin is not None else f"{name} from the environment"
    held = keystore.held().get(name)
    if held is not None:
        return f"stored for {provider.label} in {held.where}"
    return "none -- " + screen.door(
        "samt setup", terminal="samt setup at a terminal stores one", window="setup stores one ({place})"
    )


def provider_rows() -> list[setup_module.RowFacts]:
    """The facts the provider screen is built from, one row each: the
    measured default where the row ranks one. How many destinations on a
    row were measured here is the doctor's to say (2026-10-12)."""
    rows = []
    for row in providers.PROVIDERS.values():
        ranked = measure_module.ranked(row.name, row.base_url) if row.base_url else ()
        rows.append(setup_module.RowFacts(row, ranked[0].destination.model if ranked else None))
    return rows


def provider_and_key(root: Path, store: str, talk: Talk) -> bool:
    """Setup's first two questions, at a terminal: the provider (skipped
    when SAMT_PROVIDER names one, and said), and -- for a row that reads a
    key -- the key, or for the local row its address. The row picked is
    this process's from here on (`proposer.pick`), so the key, the list and
    the model are asked of it; it is recorded with the destination. A key
    typed is stored at once, in the place `store` says. Where the
    provider's list refuses the key (401), typing it again is offered once.
    Returns whether a key was stored, so a later refusal can say it
    stays."""
    selection = selected(root)
    env_file = str(Path(root).resolve() / ENV_FILE)
    named = (os.environ.get(providers.PROVIDER_ENV) or "").strip()
    if named:
        where = env_origin(providers.PROVIDER_ENV)
        talk.say(setup_module.mark(1, "Where model calls go"))
        talk.say(
            setup_module.wrap(
                f"{providers.PROVIDER_ENV} names {selection.provider.name} in {where or 'the shell'}, so this is not asked."
            )
        )
        provider = selection.provider
    else:
        # The rows whose key is in the environment and which are not the
        # default: the one line that changes the question, by number.
        exported = [
            row.name
            for row in providers.PROVIDERS.values()
            if row.key_env and row.key_env in os.environ and row is not selection.provider
        ]
        provider = setup_module.ask_provider(
            talk.ask,
            talk.say,
            provider_rows(),
            selection.provider.name,
            reason=setup_module.default_reason(selection.source),
            exported=exported,
        )
        base_url = provider.base_url
        if base_url is None:
            url = (os.environ.get(providers.BASE_URL_ENV) or "").strip()
            if url:
                talk.say(setup_module.follow("Key"))
                talk.say(
                    setup_module.wrap(
                        f"None needed for a server you run. {providers.BASE_URL_ENV} names its address, {url}, "
                        "so this is not asked."
                    )
                )
                base_url = url
            else:
                start = selection.base_url if selection.provider is provider and selection.base_url else setup_module.LOCAL_ADDRESS
                base_url = setup_module.ask_address(talk.ask, talk.say, start)
        pick(providers.Chosen(provider.name, base_url or ""))
        selection = selected(root)
    name = provider.key_env
    if name is None:
        if named:
            talk.say(setup_module.follow("Key"))
            talk.say("  None needed for a server you run.")
        return False
    found = credential(selection)
    held = keystore.held().get(name)
    state = setup_module.KeyState(
        name=name,
        label=provider.label,
        environment=found.words if found.source in ("environment", "env_file") else None,
        stored=held.where if held is not None else None,
        env_file=env_file,
    )

    def keep(value: str) -> tuple[str, str, str | None]:
        try:
            written = keystore.write(name, value, store=store)  # type: ignore[arg-type]
        except keystore.KeystoreError as exc:
            raise SetupError(str(exc)) from None
        return written.place, written.where, written.fell_back

    outcome = setup_module.ask_key(talk.ask, talk.say, talk.ask_secret, state, keep)
    typed = outcome == "stored"
    if outcome in ("stored", "kept") and provider.name != providers.DEFAULT:
        # OpenRouter's list is public, so a key is checked there by the
        # probe; every other row's list is read with the key.
        forget_listings()
        _, why = listing_once(selection)
        if why == refused_key(selection) and setup_module.ask_again(talk.ask, talk.say, selection.label):
            typed = setup_module.ask_key(talk.ask, talk.say, talk.ask_secret, state, keep, again=True) == "stored" or typed
            forget_listings()
    return typed


pause_app = typer.Typer(add_completion=False, pretty_exceptions_show_locals=False)
resume_app = typer.Typer(add_completion=False, pretty_exceptions_show_locals=False)

EveryProjectOption = Annotated[bool, typer.Option("--all", help="Every project at once, not just ROOT.")]


@pause_app.command()
def pause(root: RootArgument = Path("."), everything: EveryProjectOption = False) -> None:
    """Stop everything automatic -- watch on save, hooks, automatic runs -- until `samt resume`.

    Works from anywhere: it is a flag in the trust file, read before every
    automatic action, so a running `samt watch` obeys on its next event. Typed
    checks still work. A folder never set up is recorded as manual, paused.
    """
    _utf8(sys.stdout)
    _utf8(sys.stderr)
    pause_or_resume(root, everything, paused=True, talk=at_terminal())


@resume_app.command()
def resume(root: RootArgument = Path("."), everything: EveryProjectOption = False) -> None:
    """Undo `samt pause` for ROOT, or with --all for every project."""
    _utf8(sys.stdout)
    _utf8(sys.stderr)
    pause_or_resume(root, everything, paused=False, talk=at_terminal())


def pause_or_resume(root: Path, everything: bool, *, paused: bool, talk: Talk) -> None:
    """`samt pause` and `samt resume`'s one body: the command line runs it
    with the terminal's `Talk`, the window's Settings with a pane's."""
    if not paused and not talk.tty:
        # Resume raises consent, and off a terminal consent may only be
        # lowered; pause is the lowering and works from anywhere.
        talk.say(
            "samt: resume needs a terminal: it raises consent, and a process with no terminal "
            "may only lower it (samt pause works from anywhere)",
            file=sys.stderr,
        )
        raise typer.Exit(code=EXIT_NO_REPORT)
    if not everything and not Path(root).is_dir():
        talk.say(f"samt: {root} is not a directory", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)
    try:
        (pause_trust if paused else resume_trust)(None if everything else root, everything=everything)
    except TrustError as exc:
        talk.say(f"samt: {exc}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT) from None
    what = "every project" if everything else str(Path(root).resolve())
    if paused:
        talk.say(
            f"samt: paused {what}: nothing automatic until {talk.door('samt resume', window='it is resumed ({place})')}",
            file=sys.stderr,
        )
    else:
        talk.say(f"samt: resumed {what}", file=sys.stderr)
    raise typer.Exit(code=EXIT_OK)


# --- samt watch ---------------------------------------------------------------

watch_app = typer.Typer(add_completion=False, pretty_exceptions_show_locals=False)


@watch_app.command()
def watch(
    ctx: typer.Context,
    root: RootArgument = Path("."),
    run_tests: RunTestsOption = False,
    timeout: TimeoutOption = None,
    run: Annotated[
        bool,
        typer.Option(
            "--run",
            help=(
                "Do one check as the window opens, as `samt check` does: one "
                "model call, or none where code checks the whole goal. Without "
                "it nothing calls the model until you press shift+c."
            ),
        ),
    ] = False,
) -> None:
    """Keep the project on screen, current as it changes. Plain `samt` at a
    terminal opens the same window.

    A full-screen window over what `samt check` prints and every samt command
    a person runs: where the project stands, the phases and each criterion's
    state, the agents, the instructions, the history and the settings. Every
    verdict is the verifier's, shown as issued; the window never decides one.

    The panes, in the sidebar, each opened by its key from anywhere outside a
    field: shift+h Home (where the project stands, what needs you, where to
    start), shift+p Phases (the report, then its tabs: shift+d the distance,
    each phase's criteria counted by the report's tag with no percentage;
    shift+s the state, PROJECT_STATE.md's Done lines beside the claims the
    verifier's join ties to each; ! the contradictions; the sealed tests),
    shift+a Agents, shift+n Next, shift+y History, shift+f Files (the
    report's verdicts beside the files their evidence names; a file no claim
    named reads \\[unexamined], never approved; shift+t opens it too) and
    shift+o Settings (setup, health, the measure, the hooks). esc goes to
    the sidebar.

    Keys everywhere: shift+c checks, as `samt check` does -- one model call,
    or none where code checks the whole goal; the header counts them;
    shift+l looks again, free: the files read again and the verifier judging
    the last check's claims against the disk as it is now; / asks (a model
    answers from the last report over read-only tools; at least one model
    call, its price shown under the screen while the field has focus);
    ctrl+q quits. Every other command is a line in its pane: Enter starts
    it, and a paid one first says what it does, sends and costs, then asks
    \\[y/N], where Enter alone is no.

    At most four keys show under each screen, five on the Report tab. Also:
    ctrl+l looks again; pgup pgdn read back what a command printed, while it
    asks or runs; / reaches the ask field, esc leaves it; tab moves to the
    next widget, and under 60 columns opens the menu; ctrl+c copies the
    selection, else the highlighted line and what is folded under it;
    ctrl+a copies the whole report as text.

    What runs on its own depends on the mode `samt setup` recorded for ROOT
    (Home names it). In balanced mode a file change makes the window look
    again, for free, and runs no test command. In manual mode a change starts
    nothing. In automatic mode the window also checks on its own -- once
    after it opens, then at most once per fifteen minutes after a change --
    while today's spend is under the daily limit; the header shows the
    spend. Under --run-tests (typed, or the setup answer) shift+l and
    shift+c run the goal's test commands, one at a time, inside ROOT; a save
    re-runs them only in automatic mode. `samt pause` stops everything
    automatic from another terminal.

    The window writes what the commands it starts write, each only after you
    chose it: a check's .samt/history/ entry and the ledger's lines, the
    state file's derived part, the two files and the note, setup's answers
    and key, the hooks, a sealed test, the agents' and the instructions'
    stores, the measure's result. A look again and a question write nothing.
    """
    _utf8(sys.stderr)
    if not root.is_dir():
        emit(f"samt: {root} is not a directory", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)
    # Once, before the screen is taken: under the TUI stderr is invisible, so
    # the problem also becomes a note on screen. What it set is the Health
    # tab's `.env` line, as `samt doctor` reads it at its start.
    applied, env_problem = apply_env_file(root)
    consent, commands = consent_for(root, run_tests)
    # Lazy on purpose: `samt .` never loads Textual or watchdog.
    from samt.watch import WatchApp, trust_words

    # The same for why the answers read lower than the trust file says, in
    # the window's words: a note on its screen names its place (item 9).
    _, trust_note = load_trust(root)
    trust_note = trust_words(trust_note)

    window = WatchApp(
        root,
        run_tests=commands,
        timeout=timeout_for(consent, timeout),
        run_at_launch=run,
        notes=tuple(note for note in (env_problem, trust_note) if note),
        consent=consent,
        health=lambda where: health_lines(where, applied=tuple(applied), env_problem=env_problem),
        env=(tuple(applied), env_problem),
        # What was typed, so `samt setup` answered in the window holds beside it.
        typed_run_tests=run_tests,
        typed_timeout=timeout,
        # The header's wordmark is what was typed: plain `samt` at a terminal
        # (`main`, step 13 of the plan), else `samt watch`.
        command="samt" if ctx.info_name == "samt" else "samt watch",
        # A folder not set up opens on the guide (the plan).
        guide=guided(root),
    )
    try:
        window.run()
    finally:
        window.close()
        # A bug inside the window is kept, not shown over the screen; it is
        # printed once the terminal is ours again. Hide nothing.
        for crash in window.session.crashes:
            emit(crash, file=sys.stderr, end="")
    if window.session.crashes:
        emit("samt: internal error, this is a bug in Samt", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)


# --- samt history -------------------------------------------------------------

history_app = typer.Typer(add_completion=False, pretty_exceptions_show_locals=False)


@history_app.command()
def history_command(
    root: RootArgument = Path("."),
    criterion: Annotated[
        str | None,
        typer.Option(
            "--criterion",
            metavar="P.C",
            help=(
                "One criterion's timeline instead of the run list, by number "
                "as the report prints it (for example 8.1). Only the runs that "
                "said something new are shown."
            ),
        ),
    ] = None,
    json_output: Annotated[
        bool,
        typer.Option("--json", help="Print the summary as JSON instead of text."),
    ] = False,
    spend_flag: Annotated[
        bool,
        typer.Option(
            "--spend",
            help=(
                "What Samt spent on ROOT instead of what it found: one line per day "
                "of model calls, test commands run, tokens and cost, from the ledger in "
                "your config directory."
            ),
        ),
    ] = False,
) -> None:
    """What earlier runs found: the trend, and when each contradiction started.

    Reads the entries `samt check` and `samt watch` have appended to
    .samt/history/ in ROOT. Every verdict shown here was issued by the
    verifier at the time, against the disk as it was then; nothing is
    re-judged and no model is called. To see where the project stands now,
    run `samt check`.

    Exit codes: 0 a history was read. 2 there is none yet. Never 1 -- a verdict
    from an earlier run must not be able to fail a build today, so these
    numbers say nothing about what the history contains.
    """
    _utf8(sys.stdout)
    _utf8(sys.stderr)
    if spend_flag:
        if criterion is not None or json_output:
            emit("samt: --spend stands alone; it takes neither --criterion nor --json", file=sys.stderr)
            raise typer.Exit(code=EXIT_NO_REPORT)
        entries, skipped = ledger.read(root)
        emit(ledger.render_days(root, ledger.by_day(entries), skipped), end="")
        raise typer.Exit(code=EXIT_OK)
    pair = None
    if criterion is not None:
        pair = _criterion_pair(criterion)
        if pair is None:
            emit(
                f"samt: --criterion takes a phase and a criterion number like 8.1, not {criterion!r}",
                file=sys.stderr,
            )
            raise typer.Exit(code=EXIT_NO_REPORT)

    entries, notes = history.read(root)
    for line in notes:
        emit(f"samt: warning: {line}", file=sys.stderr)
    kept = baseline.kept_line(root)
    if kept is not None:
        emit(f"samt: {kept}", file=sys.stderr)
    kept_next = instructions_module.kept_line(root)
    if kept_next is not None:
        emit(f"samt: {kept_next}", file=sys.stderr)
    kept_lanes = lane_module.kept_line(root)
    if kept_lanes is not None:
        emit(f"samt: {kept_lanes}", file=sys.stderr)
    # The lanes and the owner's choices on them: a section of their own.
    stored_lanes, lane_notes = lane_module.read(root)
    for line in lane_notes:
        emit(screen.warning(line), file=sys.stderr)
    lanes = [each for _, each in stored_lanes]
    # The agents' stored results: a section of their own, never an entry.
    results, result_notes = findings.read(root)
    for line in result_notes:
        emit(f"samt: warning: {line}", file=sys.stderr)
    if not entries:
        emit(
            f"samt: no history in {Path(root) / history.DIRECTORY / history.RUNS}; "
            "`samt check` and `samt watch` write an entry on every full run",
            file=sys.stderr,
        )
        raise typer.Exit(code=EXIT_NO_REPORT)

    if json_output:
        document = (
            history.criterion_summary(entries, *pair)
            if pair
            else history.summary(entries)
        )
        if not pair:
            document["agents"] = findings.history_json(results)
            document["lanes"] = lane_module.history_json(lanes)
        emit(json.dumps(document, indent=2))
    else:
        lines = history.timeline(entries, *pair) if pair else history.trend(entries)
        if not pair:
            lines.extend(findings.history_lines(results))
            lines.extend(lane_module.history_lines(lanes))
        emit("\n".join(lines))
    raise typer.Exit(code=EXIT_OK)


def _criterion_pair(text: str) -> tuple[int, int] | None:
    """`8.1` as (8, 1). None for anything else -- criteria are numbered, and a
    guess at what someone meant would silently report the wrong line."""
    phase, dot, number = text.strip().partition(".")
    if not dot or not phase.isdigit() or not number.isdigit():
        return None
    if int(phase) < 1 or int(number) < 1:
        return None
    return int(phase), int(number)


# --- the window's History and Settings: each command's own lines, read for a pane ---
#
# `samt watch` shows these commands' screens in its History and Settings panes
# (step 3 of the plan) and imports none of the modules
# behind them: it reaches the history, the ledger, the trust file, the
# doctor, the hooks and the measured standings here, as it reaches
# `staleness`. Each reads; none writes, calls a model or reads a list over
# the network.

TREND_HEAD = 3
"""The lines `history.trend` prints above its table's first row: its title,
a blank line, the table's head. A test pins that the row after them is the
oldest entry's."""

CRITERION_WORDS = "a criterion is a phase and a number, like 8.1, as the report prints it; not {text!r}"
"""The Criterion tab's answer to what `--criterion` refuses."""


def history_runs(root: Path) -> Runs | None:
    """`samt history`'s output for the window's History pane, Runs tab: the
    command's table (`history.trend`) with each run's report beside its row,
    then the agents' section (`findings.history_lines`), then what the
    command says on stderr -- an entry or a stored result it could not read,
    where the baseline and the next store are kept. None where there is no
    entry: the command's exit 2. Display, never an input."""
    entries, notes = history.read(root)
    if not entries:
        return None
    lines = history.trend(entries)
    rows = tuple(
        RecordedRun(row=lines[TREND_HEAD + index], moment=screen.moment(entry.at), report=entry.report)
        for index, entry in enumerate(entries)
    )
    results, result_notes = findings.read(root)
    lanes = [each for _, each in lane_module.read(root)[0]]
    tail = [*lines[TREND_HEAD + len(entries) :], *findings.history_lines(results), *lane_module.history_lines(lanes)]
    said = [screen.warning(line) for line in (*notes, *result_notes)]
    said += [line for line in (baseline.kept_line(root), instructions_module.kept_line(root)) if line is not None]
    if said:
        tail += ["", *said]
    return Runs(head=tuple(lines[:TREND_HEAD]), rows=rows, tail=tuple(tail))


def history_criterion(root: Path, text: str) -> tuple[str, ...]:
    """`samt history --criterion P.C`'s timeline for the History pane's
    Criterion tab: the runs that said something new about one criterion."""
    pair = _criterion_pair(text)
    if pair is None:
        return (CRITERION_WORDS.format(text=text.strip()),)
    entries, _ = history.read(root)
    if not entries:
        return (NO_HISTORY,)
    return tuple(history.timeline(entries, *pair))


def history_spend(root: Path) -> tuple[str, ...]:
    """`samt history --spend` for the History pane's Spend tab: what samt
    spent on ROOT, by day, from the ledger (`ledger.render_days`)."""
    entries, skipped = ledger.read(root)
    return tuple(ledger.render_days(root, ledger.by_day(entries), skipped).splitlines())


def setup_lines(root: Path) -> tuple[str, ...]:
    """`samt setup --show` for the Settings pane's Setup tab: the answers as
    they stand, through the function the command prints with. The window
    applied ROOT's `.env` at launch, as `--show` does first; the key row says
    where the key comes from, never its value, and asks no store."""
    current, note = load_trust(root)
    return tuple(render_setup(root, current, note, key_line(root), expert=True).splitlines())


DOCTOR_FAILED = "samt doctor could not run here: {why}"


def health_lines(root: Path, *, applied: Sequence[str] = (), env_problem: str | None = None) -> tuple[str, ...]:
    """`samt doctor --offline` for the Settings pane's Health tab: the same
    checks (`doctor_checks`), the same text. Nothing reaches the network,
    nothing is written. `applied` and `env_problem` are what the window's
    launch read of `ROOT/.env` returned, as the command reads them at its
    start; a walk that cannot finish is the command's exit 2, in a line."""
    try:
        checks = doctor_checks(root, offline=True, applied=applied, env_problem=env_problem)
    except SnapshotError as exc:
        return (DOCTOR_FAILED.format(why=exc),)
    return tuple(doctor.render_text(checks).splitlines())


MEASURE_ABOUT = "How {where} does on samt's sample projects, measured by code:"
MEASURE_NO_MODEL = "No model is chosen here, so there is nothing measured to show: `samt setup` chooses one."
MEASURE_JUDGE = "with the judge {judge}, which samt agents takes where its key is here: {words}"


def measure_lines(root: Path) -> tuple[str, ...]:
    """What `samt measure` has recorded for the destination a call would go
    to now, for the Settings pane's Measure tab, in the measure's own rows
    (`measure.checks_line`, `observations_line`, `agents_line`): the
    shipped runs and the ones recorded here, the stricter deciding. Read
    without the provider's list (`--offline`'s resolution); reads, never
    runs: the measure itself is paid and asks first."""
    selection = selected(root)
    if selection.problem:
        return (selection.problem,)
    model = resolution(None, root, listing=False).model
    if model == UNNAMED:
        return (MEASURE_NO_MODEL,)
    where = Destination(provider=selection.provider.name, model=model, base_url=selection.base_url or "")
    merged = measure_module.entry_of(where)
    judges = measure_module.cleared_judges(where)
    judge = judges[0] if judges else where
    agents = measure_module.agents_line(where, judge)
    if judges:
        agents = MEASURE_JUDGE.format(judge=judge.where, words=agents)
    body = (
        screen.Row(measure_module.CHECKS_LABEL, measure_module.checks_line(merged[0].plain if merged else ())),
        screen.Row(measure_module.OBSERVATIONS_LABEL, measure_module.observations_line(where)),
        screen.Row(measure_module.AGENTS_LABEL, agents),
    )
    return (MEASURE_ABOUT.format(where=where.where), *screen.body_lines(body))


def hooks_lines(root: Path) -> tuple[str, ...]:
    """Bare `samt hooks` for the Settings pane's Hooks tab: what is installed
    here (`hooks.status`), without the commands to type -- the tab's rows
    start them (step 7 of the plan); writes nothing."""
    return tuple(hooks_status(root, footer=False, automatic=_automatic(root)).splitlines())


def _automatic(root: Path) -> bool:
    """Is the project's setup answer Automatic? For the hooks' status words
    alone; never raises."""
    try:
        return load_trust(root)[0].mode == "automatic"
    except Exception:
        return False


def hooks_agents(root: Path) -> tuple[tuple[str, str, bool], ...]:
    """Every coding agent `samt hooks --install` can write a stop hook for,
    in the status's order: its `--agent` name, its title, and whether it is
    found here (`hooks.detect`, as a bare `--install` decides). The window's
    list of them, the found ones ticked, is its form of `--agent`."""
    found = detect_agents(root, hooks_home(), os.environ)
    return tuple((agent.name, agent.title, agent in found) for agent in HOOK_AGENTS)


# --- samt measure ---------------------------------------------------------------

measure_app = typer.Typer(add_completion=False, pretty_exceptions_show_locals=False)

LAYERS = ("plain", "observe", "agents")
"""What `samt measure` can run: the plain run (one call per project; does
the report accuse exactly the Done lines expected, every planted lie among
them), the observe run (`--deep --observe`, up to five calls per project;
precision and recall of the observations against the bar, the standing the
`--deep` default reads) and, since 2026-10-17, the agents run (`samt agents`
end to end on the thirteen goldens built for it, each from its before tree;
precision and recall of the approved findings against the same bar, the
standing of the (specialists, judge) pair -- step 4 of the plan).
The investigator's "stronger than the plain run" measure and the goal
assistant are the ideas list."""

DEFAULT_LAYERS = ("plain", "observe")
"""What bare `samt measure` runs. The agents layer is typed: up to 21 calls a
project over 13 projects a run, an order of magnitude over the other two,
and a pair's standing is a question the person asks on purpose."""

AGENTS_CALLS = 1 + agents_module.DEFAULT.calls * (len(agents_module.ROLES) + 1)
"""The most calls one agents golden takes: the checks' one where a model is
asked, then four budgets of five."""

JUDGE_FOR_AGENTS = "--judge-model and --judge-provider name the judge for --layer agents; pass that layer"

MEASURE_NEEDS_TERMINAL = screen.said("needs_terminal", command="measure")
MEASURE_NOT_RUN = screen.said("not_run")
MEASURE_PAUSED = screen.said("paused")
"""The three refusals `samt measure` shares with every paid command (rule 7
of docs/boundaries/screens.md), taken from `screen.SAID` when its screen was
converted (step 8 of the plan)."""

MEASURE_STOPPED = "measure: stopped -- {why}; the run is incomplete and is not counted (its transcripts stay)"

MEASURE_TITLE = "samt measure: runs your model on the sample projects and records how it did"
MEASURE_SENT = "the sample projects shipped with samt; nothing of this project"
MEASURE_QUESTION = "Run it? [y/N] "
"""`samt measure`'s screen before its question (rules 1 and 3): the title,
what the `Sent:` item says -- the sample projects only, never ROOT's files --
and the question, which says the most calls no more: the `Does:` item does."""


def measure_screen(
    root: Path,
    consent: Consent,
    model: str,
    *,
    layers: Sequence[str],
    projects: int,
    agents_projects: int,
    runs: int,
    most: int,
    reused: int,
    judging: "JudgeWire | None",
    where: Destination,
    typical: float | None,
    most_usd: float | None,
    priced_known: bool,
    details: tuple[str, ...],
) -> screen.Screen:
    """`samt measure`'s screen before its question: the four items -- how
    many sample projects, which layers, how many runs and the most model
    calls, with the transcripts recorded here that answer in place of a
    call; the model on its provider and base URL, and the judge's for the
    agents; what is sent; the cost, typically and at most, which source
    prices it and today's spend -- then the model's notes and, under
    `--details`, the names of the projects, what each layer takes and how
    the figures were counted (step 8 of the plan, 2026-10-25)."""
    checked = [measure_module.LAYER_WORDS[each] for each in layers if each != measure_module.AGENTS_LAYER]
    each_run = f"{runs} run{'s' if runs != 1 else ''} each"
    if checked and judging is not None:
        does = f"{projects} sample projects for {' and '.join(checked)}, {agents_projects} for the agents and their judge, {each_run}"
    elif checked:
        layer_count = f"{len(checked)} layer{'s' if len(checked) != 1 else ''}"
        does = f"{projects} sample projects, {layer_count} ({', '.join(checked)}), {each_run}"
    else:
        does = f"{agents_projects} sample projects for the agents and their judge, {each_run}"
    recorded = f"{reused} transcript{'s' if reused != 1 else ''} recorded here"
    if most:
        does += f"; up to {most} model calls" + (f", {recorded} reused" if reused else "")
    else:
        does += f"; no model call: {recorded} answer every run"
    named, notes = model_item(root, consent, model, measured=False, details=bool(details))
    if judging is not None:
        if judging.destination == where:
            named += "; judge the same model"
        else:
            same_row = judging.destination.provider.lower() == where.provider.lower() and judging.destination.base_url == where.base_url
            there = "there" if same_row else f"on {judging.selection.provider.label} ({judging.selection.base_url or 'no base URL'})"
            named += f"; judge {judging.model} {there}" + (f", {JUDGE_CHOSEN}" if judging.chosen else "")
    priced = ledger.price_words(wire(root), consent)
    if priced.startswith("unpriced"):
        priced += ", so no limit counts it"
    elif most and not priced_known:
        priced += " (no listed price to estimate with)"
    if judging is not None and judging.own:
        theirs = ledger.price_words(judging.wire, consent)
        priced += f"; the judge's calls {theirs}" + (", a typed run goes" if theirs.startswith("unpriced") else "")
    day = ledger.today(root)
    cost = screen.cost_line(
        priced=priced,
        spent=day.spent,
        limit=consent.daily_limit_usd,
        typical=typical,
        most=most_usd,
        unpriced=f"{day.unknown} unpriced{ledger.unpriced_words(day)}" if day.unknown else "",
    )
    return screen.Screen(
        MEASURE_TITLE,
        items=(screen.Item("Does", does), screen.Item("Model", named), screen.Item("Sent", MEASURE_SENT), screen.Item("Cost", cost)),
        body=(*notes, *details),
    )


PROGRESS_LAYER = max(len(words) for words in measure_module.LAYER_WORDS.values()) - len("the ")
"""The layer column of a progress line: `observations`, the widest."""


def progress_line(layer: str, run: str, number: int, total: int, name: str, spent: float, *, reused: bool) -> str:
    """One line a sample project, under `Running`: the layer, the run, which
    project of how many, and today's spend before its calls -- the one fact
    of the agent layer's rule 5 that moves while the screen stands (the
    model and where it goes are the `Model:` item's) -- or that a transcript
    recorded here answers in its place."""
    label = measure_module.LAYER_WORDS[layer].removeprefix("the ")
    count = f"{number} of {total}".rjust(len(f"{total} of {total}"))
    line = f"{screen.INDENT}{label:<{PROGRESS_LAYER}}  {measure_module.run_words(run)}  {count}  {name:<15}  today {screen.money(spent)}"
    return line + ("  (reused)" if reused else "")


def progress_words(layer: str, run: str, number: int, total: int, name: str) -> str:
    """Which sample project `samt measure` is on, for the window's status line
    while it runs (step 12 of the plan): the layer, the run,
    and the project of how many -- a progress line's facts, without its
    columns or today's spend, which the screen's lines say."""
    return f"{measure_module.LAYER_WORDS[layer]}, {measure_module.run_words(run)}, {name} ({number} of {total})"


def _running(text: str, *, say: Callable[..., None] = emit) -> None:
    """A line under `Running` that is not a project's own: a reply that
    failed, a difference, a retry -- indented under the project above it."""
    for line in screen.wrap(text, indent=screen.INDENT * 3, first=screen.INDENT * 2):
        say(line, file=sys.stderr, flush=True)


def _rounds(line: str, *, say: Callable[..., None] = emit) -> None:
    """Under `--details`: an agent's round or its one line, as `samt agents`
    says them, indented under the project (`agents:` is the section's)."""
    _running(line.removeprefix("agents: "), say=say)


def measure_result(said: Sequence[measure_module.Said], *, calls: int, costs: Sequence[float | None], reused: int, details: bool) -> screen.Section:
    """`samt measure`'s `Result`, on stdout where the summary always was:
    one row per measure -- the checks, the observations, the agents -- in
    the user's words, the most important first; beneath, each difference
    and each reply that failed; then what this run made and spent and
    where it is recorded; under `--details`, each run against the bar and
    where the transcripts are (rules 2 and 4 of docs/boundaries/screens.md;
    step 8 of the plan)."""
    body: list[str | screen.Row] = [screen.Row(label, words) for each in said for label, words in each.rows]
    body.extend(problem for each in said for problem in each.problems)
    spent = sum(cost for cost in costs if cost is not None)
    if not calls:
        made = "no model call"
    elif costs and all(cost is not None for cost in costs):
        made = f"{screen.plural(calls, 'model call')}, {screen.money(spent)}"
    else:
        made = f"{screen.plural(calls, 'model call')}, not all priced (`samt history --spend` has each figure)"
    if reused:
        made += f"; {screen.plural(reused, 'transcript')} recorded here reused"
    body.append(f"{made}; recorded in {measure_module.path()}")
    if details:
        body.extend(line for each in said for line in each.details)
    else:
        body.append("--details shows each run against the bar and where the transcripts are.")
    return screen.Section("Result", tuple(body))


@measure_app.command()
def measure_command(
    root: RootArgument = Path("."),
    layer: Annotated[
        list[str] | None,
        typer.Option(
            "--layer",
            help=(
                "Which measure to run, repeatable: plain (one call per sample project; the Done "
                "lines accused are the ones expected, every planted lie among them), observe "
                "(--deep --observe on each; precision and recall of the observations against "
                "the bar, which decides the --deep default for this model) or agents "
                "(samt agents on the thirteen sample projects built for it, each from its before "
                "tree; precision and recall of the approved findings against the bar: how these "
                "agents and their judge did). Default: plain and observe."
            ),
        ),
    ] = None,
    runs: Annotated[
        int,
        typer.Option("--runs", min=1, help="Complete runs of each layer; two at least tell luck from skill."),
    ] = measure_module.RUNS,
    timeout: TimeoutOption = None,
    judge_model: Annotated[
        str | None,
        typer.Option("--judge-model", metavar="ID", help="For --layer agents: a different model for the judge; by default the specialists' own."),
    ] = None,
    judge_provider: Annotated[
        str | None,
        typer.Option(
            "--judge-provider",
            metavar="PROVIDER",
            help="For --layer agents: the judge's provider when it is not the specialists'; needs --judge-model.",
        ),
    ] = None,
    details: DetailsOption = False,
) -> None:
    """How does your model do on Samt's sample projects? Measured by code, paid by you.

    Copies the sample projects shipped with Samt to a temporary directory and
    runs the model, provider and endpoint your environment names now (ROOT's
    .env applied; the ones `samt check` would call) against each one that
    leaves something for a model: the plain run on every project, and the
    investigation with observations. Every verdict is still the verifier's;
    the measure only compares reports with what is expected and counts
    observations against the planted concerns. Nothing is written into ROOT.

    Before the first call it says how many projects, the most calls it can
    make, where the calls go and what they may cost -- or that they are
    unpriced -- then asks. Every call lands in ROOT's ledger (kind
    `measure`); the daily limit and a `samt pause` are honoured between
    calls. Needs a terminal. The result is sealed outside the project with
    samt's settings, bound to the digest of the sample projects it ran on,
    and read by `samt check --deep` to decide whether observations are on by
    default for this model; the transcripts are kept beside it for you to
    read. --details
    shows the projects, how the cost was counted and each run against the
    bar.
    """
    _utf8(sys.stdout)
    _utf8(sys.stderr)
    layers = tuple(dict.fromkeys(layer or DEFAULT_LAYERS))
    for each in layers:
        if each not in LAYERS:
            emit(f"samt: --layer takes {', '.join(LAYERS[:-1])} or {LAYERS[-1]}, not {each}", file=sys.stderr)
            raise typer.Exit(code=EXIT_NO_REPORT)
    agents = measure_module.AGENTS_LAYER in layers
    if (judge_model is not None or judge_provider is not None) and not agents:
        emit(f"samt: {JUDGE_FOR_AGENTS}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)
    measure_body(
        root,
        layers,
        runs=runs,
        timeout=timeout,
        judge_model=judge_model,
        judge_provider=judge_provider,
        details=details,
        talk=at_terminal(),
    )


def measure_row(root: Path, *, agents: bool, talk: Talk) -> None:
    """`samt measure` as the Settings pane's Measure tab starts it (step 12
    of the plan): typed with no flag -- the checks and the
    observations -- or with `--layer agents` alone, every other flag at its
    default as a person typing the command leaves it: `RUNS` runs, the sample
    projects' own timeout, the specialists' own model as the judge (no
    `--judge-model`), no `--details`. The body is the command's, so the screen, its question, the
    lines under `Running` and the result are the command's too."""
    measure_body(
        root,
        (measure_module.AGENTS_LAYER,) if agents else DEFAULT_LAYERS,
        runs=measure_module.RUNS,
        timeout=None,
        judge_model=None,
        judge_provider=None,
        details=False,
        talk=talk,
    )


def measure_body(
    root: Path,
    layers: tuple[str, ...],
    *,
    runs: int,
    timeout: float | None,
    judge_model: str | None,
    judge_provider: str | None,
    details: bool,
    talk: Talk,
) -> None:
    """`samt measure`'s body, after its flags are checked: the command line
    runs it with the terminal's `Talk`; the window's Measure tab with a
    pane's (`measure_row`)."""
    agents = measure_module.AGENTS_LAYER in layers
    _, env_problem = apply_env_file(root)
    if env_problem:
        talk.say(f"samt: warning: {env_problem}", file=sys.stderr)
    consent, _ = consent_for(root, False, say=talk.say)
    # The sample projects' commands, not ROOT's: the answer `samt setup`
    # recorded is for ROOT's tests, so the limit here is the flag or the default.
    if timeout is None:
        timeout = COMMAND_TIMEOUT
    if not talk.tty:
        talk.say(f"samt: {MEASURE_NEEDS_TERMINAL}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)
    if consent.paused:
        talk.say(f"samt: {screen.said('paused')}", file=sys.stderr)  # the window's place for resume
        raise typer.Exit(code=EXIT_NO_REPORT)
    selection = selected(root)
    if selection.problem:
        talk.say(f"samt: {selection.problem}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)
    # The model before the key, as `samt .` orders them (`_resolved`): a
    # folder with neither gets the one not-set-up message everywhere.
    found = resolution(None, root)
    model = found.model
    if model == UNNAMED:
        talk.say(f"samt: {no_model(found, selection, root)}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)
    if not has_key():
        talk.say(f"samt: {missing_key(selection, root=root)}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)
    where = destination(root)
    secrets = transcript_secrets(selection)
    judging: JudgeWire | None = None
    if agents:
        # The judge's destination, built as `samt agents` builds it: the
        # row's key by the keystore rule, refused before anything is spent.
        try:
            judging = judge_wire(root, consent, judge_model, judge_provider, specialists=model)
        except ProposerError as exc:
            talk.say(f"samt: {exc}", file=sys.stderr)
            raise typer.Exit(code=EXIT_NO_REPORT) from None
        if judging.own:
            secrets = [*secrets, *transcript_secrets(judging.selection)]

    copies: dict[str, Path] = {}
    try:
        opened_by: dict[str, tuple[tuple[int, int], ...]] = {}
        chars: dict[str, int] = {}
        caps: dict[str, int] = {}
        # For the agents layer's ceiling: per golden and role, the characters
        # of the words code puts in the opening that are not project text --
        # the goal, the Done lines, the listing, the reading list, the system
        # prompt -- the project text being bounded by the byte budget.
        fixed: dict[str, dict[str, int]] = {}
        for name in measure_module.goldens():
            in_agents = agents and name in measure_module.AGENTS
            in_plain = name not in measure_module.EXCLUDED and bool(set(layers) & {"plain", "observe"})
            if not in_agents and not in_plain:
                continue
            copy = replica.make(measure_module.GOLDENS / name)
            copies[name] = copy
            snapshot = with_ignores(copy, take(copy))
            inputs = load(copy)
            open_ = _open(
                copy,
                inputs,
                run_tests=name in measure_module.RUN_TESTS,
                listed=[entry.path for entry in snapshot.files],
                truncated=snapshot.truncated,
            )
            if open_:
                opened_by[name] = open_
                # What the plain call will send, for the ceiling: the whole
                # request as text, and the output cap it is sized with.
                request = build_request(render(snapshot), inputs, model, run_tests=name in measure_module.RUN_TESTS)
                chars[name] = len(json.dumps(request))
                caps[name] = request["max_tokens"]
            if in_agents:
                shared = _agent_shared(inputs, snapshot, None, None, None, attributed=[], candidates=[])
                fixed[name] = {
                    role: len(agents_module.SPECIALIST + agents_module.ROLE_TEXT[role]) + len(agents_module.opening(role, shared, ""))
                    for role in agents_module.ROLES
                }
                fixed[name][agents_module.JUDGE] = len(agents_module.JUDGE_SYSTEM) + len(shared.scope_goal) + len(shared.done) + len(shared.listing)
        names = sorted(name for name in opened_by if name not in measure_module.EXCLUDED)
        agents_names = list(measure_module.AGENTS) if agents else []
        names_of = {"plain": names, "observe": names, measure_module.AGENTS_LAYER: agents_names}
        per_call = {"plain": 1, "observe": deep_module.DEFAULT.calls, measure_module.AGENTS_LAYER: AGENTS_CALLS}

        def calls_of(each: str, name: str) -> int:
            """The most calls one project takes on a layer: for agents, the
            checks' one only where a model is asked."""
            if each != measure_module.AGENTS_LAYER:
                return per_call[each]
            return AGENTS_CALLS - (0 if name in opened_by else 1)

        existing, note = measure_module.load(where)
        if note is not None:
            talk.say(f"samt: warning: {note}", file=sys.stderr)
        goldens = measure_module.digest()
        agents_goldens = measure_module.agents_digest()
        goldens_of = {"plain": goldens, "observe": goldens, measure_module.AGENTS_LAYER: agents_goldens}
        entry = existing or measure_module.Entry(destination=where, goldens=goldens)
        pair: measure_module.Pair | None = None
        if judging is not None:
            existing_pair, note = measure_module.load_pair(where, judging.destination)
            if note is not None:
                talk.say(f"samt: warning: {note}", file=sys.stderr)
            pair = existing_pair or measure_module.Pair(specialists=where, judge=judging.destination, goldens=agents_goldens)
        run_names = measure_module.run_names(runs)
        # The resume: a transcript recorded here for this destination on
        # these projects answers in place of a call. Counted before anything
        # is said, so the ceiling and the question are the new calls only.
        kept: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
        # A transcript that is there and not reused -- its bytes not the
        # ones Samt sealed when it wrote it, or recorded on another set of
        # projects -- is said with what it costs, so a run that spends
        # again says why.
        unreused: dict[tuple[str, str], int] = {}
        for each in layers:
            judge_of = judging.destination if judging is not None and each == measure_module.AGENTS_LAYER else None
            for run_name in run_names:
                for name in names_of[each]:
                    transcript, why = measure_module.recorded(where, each, run_name, name, goldens=goldens_of[each], judge=judge_of)
                    if transcript is not None:
                        kept[(each, run_name, name)] = transcript
                    elif why:
                        unreused[(each, why)] = unreused.get((each, why), 0) + 1
        # The screen before the question (docs/boundaries/screens.md, rules 1
        # and 3; step 8 of the plan): the four items, the notes
        # beneath them, and under --details what each layer takes, the names
        # of the projects and how the cost was counted.
        most = 0
        reused_total = 0
        counted: list[str] = []
        if set(layers) & {"plain", "observe"}:
            counted.append(f"the sample projects for the checks and the observations: {', '.join(names)}")
        if judging is not None:
            counted.append(f"the sample projects for the agents, each from its before tree: {', '.join(agents_names)}")
        for each in layers:
            how = ""
            if each == measure_module.AGENTS_LAYER:
                calls = f"up to {AGENTS_CALLS} model calls"
                how = f" (1 for the checks where a model is asked, then four budgets of {deep_module.DEFAULT.calls})"
            else:
                calls = "1 model call" if each == "plain" else f"up to {deep_module.DEFAULT.calls} model calls"
            reused = sum(1 for layer_, _, _ in kept if layer_ == each)
            reused_total += reused
            ceiling = sum(calls_of(each, name) for name in names_of[each]) * runs
            new = sum(calls_of(each, name) for run_name in run_names for name in names_of[each] if (each, run_name, name) not in kept)
            most += new
            line = f"{measure_module.LAYER_WORDS[each]}: {runs} run{'s' if runs != 1 else ''}, {calls} per project{how}, at most {ceiling} calls"
            if reused:
                line += f"; {reused} transcript{'s' if reused != 1 else ''} recorded here reused, so at most {new} new calls"
            counted.append(line)
            for (layer_, why), count in unreused.items():
                if layer_ == each:
                    talk.warn(measure_module.unreused_words(measure_module.LAYER_WORDS[each], count, why, per_call[each]))
        typical_usd: float | None = None
        most_usd: float | None = None
        priced_known = True
        if most:
            price = typed_price(consent, model, root)
            source = "the price you typed"
            if price is None:
                price = listed_price(model, selection.provider)
                source = f"the price {selection.provider.name} lists now"
            priced_known = price is not None
            # The ceiling in dollars: the prompts counted, every call's output
            # at its cap, at the price the user typed for this row and model
            # or the one the provider lists now -- never a figure of Samt's.
            tokens_in = tokens_out = 0
            capped: list[int] = []
            for each in layers:
                for run_name in run_names:
                    if each == measure_module.AGENTS_LAYER:
                        new_names = [name for name in agents_names if (each, run_name, name) not in kept]
                        more_in, more_out, more_caps = measure_module.agents_tokens(
                            {name: fixed[name] for name in new_names},
                            {name: (chars[name], caps[name]) for name in new_names if name in opened_by},
                            budget_bytes=deep_module.DEFAULT.bytes,
                            calls=deep_module.DEFAULT.calls,
                            cap=proposer_module.MAX_TOKENS,
                        )
                        tokens_in += more_in
                        tokens_out += more_out
                        capped.extend(more_caps)
                        continue
                    for name in names:
                        if (each, run_name, name) in kept:
                            continue
                        prompt = measure_module.tokens_of(chars[name])
                        # The cap each call will actually get: the proposal's,
                        # sized for this project's open criteria (every round
                        # of an investigation may propose) and, observing,
                        # for the observations it may list.
                        cap = caps[name] if each == "plain" else output_cap(len(opened_by[name]), deep_module.MAX_OBSERVATIONS)
                        capped.append(cap)
                        if each == "plain":
                            tokens_in += prompt
                            tokens_out += cap
                        else:
                            tokens_in += per_call[each] * (prompt + measure_module.tokens_of(deep_module.DEFAULT.bytes))
                            tokens_out += per_call[each] * cap
            # The typical figure first: what recorded runs of each layer
            # spent per call on these same projects -- the user's own
            # transcripts reused in this run where there are any, else the
            # ones shipped with Samt -- saying which. The agents layer has
            # no shipped figure until a run is recorded, and says so; a
            # typical figure that leaves a layer out is no figure for the run.
            typical: list[tuple[str, int, measure_module.Typical, str]] = []
            untypical = False
            for each in layers:
                reused_here = [completions for (layer_, _, _), completions in kept.items() if layer_ == each]
                new_projects = len(names_of[each]) * runs - len(reused_here)
                if not new_projects:
                    continue
                own = measure_module.typical_of(reused_here)
                label = measure_module.LAYER_WORDS[each]
                if own is not None:
                    typical.append((label, new_projects, own, f"your {len(reused_here)} transcripts recorded here for this model"))
                elif each in measure_module.TYPICAL:
                    typical.append((label, new_projects, measure_module.TYPICAL[each], measure_module.TYPICAL_FROM))
                else:
                    untypical = True
                    counted.append(measure_module.NO_TYPICAL_AGENTS)
            said = measure_module.typical_words(layers=typical, price=price, source=source) if typical else ""
            if said:
                counted.append(said)
            if typical and not untypical:
                typical_usd = measure_module.typical_dollars(typical, price)
            counted.append(
                measure_module.ceiling_words(
                    calls=most, tokens_in=tokens_in, tokens_out=tokens_out, price=price, source=source, caps=capped
                )
            )
            most_usd = measure_module.ceiling_dollars(tokens_in, tokens_out, price)
        transcripts_at = measure_module.transcripts(where)
        if judging is not None and not measure_module.same_judge(where, judging.destination):
            transcripts_at_words = f"{transcripts_at} and, for the agents and their judge, {measure_module.pair_transcripts(where, judging.destination)}"
        else:
            transcripts_at_words = str(transcripts_at)
        counted.append(f"the result goes to {measure_module.path()}; the transcripts to {transcripts_at_words}")
        permit_call(root, consent, ask=talk.ask, say=talk.say)

        def opening(full: bool) -> str:
            # The screen as it is said, and as `--details` says it (`Talk.either`).
            return measure_screen(
                root,
                consent,
                model,
                layers=layers,
                projects=len(names),
                agents_projects=len(agents_names),
                runs=runs,
                most=most,
                reused=reused_total,
                judging=judging,
                where=where,
                typical=typical_usd,
                most_usd=most_usd,
                priced_known=priced_known,
                details=tuple(counted) if full else (),
            ).render()

        talk.either(details, opening(False), opening(True), file=sys.stderr, flush=True)
        try:
            answer = talk.ask(MEASURE_QUESTION).strip().lower()
        except EOFError:
            answer = ""
        if answer not in ("y", "yes"):
            talk.tell(MEASURE_NOT_RUN)
            raise typer.Exit(code=EXIT_OK)
        talk.say("Running", file=sys.stderr, flush=True)
        made_calls = 0
        made_costs: list[float | None] = []
        made_reused = 0

        def paid(usage: dict[str, int] | None, cost: float | None, seconds: float | None = None, retries: int = 0) -> None:
            if retries:
                talk.running(retried_line(model, retries))
            written = ledger.append(
                root,
                ledger.call(
                    root,
                    "measure",
                    source="cli",
                    model=model,
                    tokens=usage,
                    cost=cost,
                    seconds=seconds,
                    retries=retries,
                    price=typed_price(consent, model, root),
                ),
            )
            if written:
                talk.warn(written)

        def looked(result: deep_module.reads.Result) -> None:
            written = ledger.append(
                root,
                ledger.call(root, "read", source="cli", tool=result.tool, target=result.target, size=result.size, refused=result.refused),
            )
            if written:
                talk.warn(written)

        def paid_role(role: str, wire_: JudgeWire | None, client_: Any) -> agents_module.Paid:
            """The agents layer's ledger hook for one role: a `measure` line
            with the role, the model the call went to and its typed price,
            and how long this machine waited (the recording's clock)."""
            name_ = wire_.model if wire_ is not None else model
            price = (
                ledger.typed(consent, wire_.wire.provider, wire_.model, wire_.wire.base_url) if wire_ is not None else typed_price(consent, model, root)
            )

            def paid_(usage: dict[str, int] | None, cost: float | None, retries: int) -> None:
                if retries:
                    talk.running(retried_line(name_, retries))
                seconds = client_.seconds[-1] if getattr(client_, "seconds", None) else None
                written = ledger.append(
                    root,
                    ledger.call(root, "measure", source="cli", model=name_, tokens=usage, cost=cost, seconds=seconds, retries=retries, price=price, role=role),
                )
                if written:
                    talk.warn(written)

            return paid_

        ignore_paid = lambda usage, cost, retries: None  # noqa: E731 -- a replay spends nothing
        ignore_looked = lambda result: None  # noqa: E731 -- and sends nothing
        for each in layers:
            for run_name in run_names:
                if each == measure_module.AGENTS_LAYER:
                    assert judging is not None and pair is not None
                    directory = measure_module.pair_transcripts(where, judging.destination) / each / run_name
                else:
                    directory = measure_module.transcripts(where) / each / run_name
                directory.mkdir(parents=True, exist_ok=True)
                stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                calls_made = 0
                reused = 0
                costs: list[float | None] = []
                observed: dict[str, list[deep_module.Observation]] = {}
                differences: dict[str, str] = {}
                failures: dict[str, str] = {}
                approved: dict[str, list[Finding]] = {}
                gated_by: dict[str, dict[str, list[Finding]]] = {}
                ruled: dict[str, list[Finding]] = {}
                judge_kept: dict[str, list[Finding]] = {}
                code_dropped = 0
                for number, name in enumerate(names_of[each], start=1):
                    held = hold_reason(root)
                    if held:
                        talk.tell(MEASURE_STOPPED.format(why=held))
                        raise typer.Exit(code=EXIT_NO_REPORT)
                    copy = copies[name]
                    transcript = kept.get((each, run_name, name))
                    live = transcript is None
                    client: Any = Recording() if live else Replaying(transcript)

                    def paid_here(usage: dict[str, int] | None, cost: float | None, retries: int = 0, client: Any = client) -> None:
                        # Called the moment a call returns, when the recording
                        # has just timed it: the line says how long this
                        # machine waited, and how many attempts it took.
                        paid(usage, cost, client.seconds[-1] if client.seconds else None, retries)

                    run_tests = name in measure_module.RUN_TESTS
                    # One line a project, today's spend on it before the call:
                    # the model and where it goes are the screen's `Model:`.
                    talk.say(
                        progress_line(each, run_name, number, len(names_of[each]), name, ledger.today(root).spent, reused=not live),
                        file=sys.stderr,
                        flush=True,
                    )
                    talk.went(progress_words(each, run_name, number, len(names_of[each]), name))
                    if not live:
                        reused += 1
                    if each == measure_module.AGENTS_LAYER:
                        assert judging is not None
                        # The judge's calls: through the row's own client when
                        # the judge is on another row, recorded beside the
                        # specialists'; a replay answers both from one transcript.
                        judge_client: Any = Recording(judging.client) if live and judging.own else client
                        staged = agents_copy(name)
                        try:
                            measured = measure_agents(
                                staged,
                                name=name,
                                model=model,
                                judging=judging,
                                client=client,
                                judge_client=judge_client,
                                run_tests=run_tests,
                                timeout=timeout,
                                permit=lambda n: hold_reason(root),
                                paid_for=(lambda role, wire_: paid_role(role, wire_, judge_client if wire_ is not None else client)) if live else (lambda role, wire_: ignore_paid),
                                paid_checks=(lambda completion: paid_here(usage_of(completion), cost_of(completion), retries_of(completion))) if live else (lambda completion: None),
                                looked=looked if live else ignore_looked,
                                tell=talk.more(details).rounds,
                                timed_out=lambda exc, judge_model_: unanswered(root, consent, "measure", exc, model=judge_model_ or model, say=talk.say),
                            )
                        finally:
                            left = agents_remove(staged)
                            if left:
                                talk.warn(left)
                        # A pause typed during the golden made a role fail with
                        # the hold as its reason: the run stops here, and the
                        # cut-short transcript is not written.
                        held = hold_reason(root)
                        if held:
                            talk.tell(MEASURE_STOPPED.format(why=held))
                            raise typer.Exit(code=EXIT_NO_REPORT)
                        if live:
                            calls_made += measured.calls
                            costs.append(measured.cost)
                        if measured.failed:
                            failures[name] = measured.failed
                            talk.running(f"{name}: {measured.failed}")
                        approved[name] = measured.approved
                        gated_by[name] = measured.outcome.gated
                        if measured.outcome.judgement.failed is None:
                            # A judge that failed ruled on nothing: its four
                            # counts are over the goldens it ruled on.
                            ruled[name] = [finding for by_role in measured.outcome.gated.values() for finding in by_role]
                            judge_kept[name] = list(measured.outcome.judgement.kept)
                        code_dropped += len(measured.outcome.code_dropped)
                        completions = [*client.kept, *(judge_client.kept if judge_client is not client else [])] if live else []
                        if live and completions:
                            refused = measure_module.write_transcript(
                                directory,
                                name,
                                where,
                                completions,
                                secrets,
                                goldens=agents_goldens,
                                seconds=[*client.seconds, *(judge_client.seconds if judge_client is not client else [])],
                                judge=judging.destination,
                                roles=measured.roles,
                            )
                            if refused:
                                talk.warn(refused)
                        continue
                    if each == "plain":
                        try:
                            completed = full_run(
                                copy, run_tests=run_tests, timeout=timeout, warn=lambda line: None, client=client, model=model
                            )
                        except ProposerError as exc:
                            # A reply that came back and fit nothing is a
                            # measured outcome: paid, transcribed, said, and
                            # a difference for this project. So is a call no
                            # attempt answered in time: an unpriced line and
                            # the difference, nothing to transcribe. A call
                            # that could not be made at all (no completion)
                            # is the refusal it always was.
                            if isinstance(exc, TimedOut):
                                calls_made += 1
                                costs.append(None)
                                unanswered(root, consent, "measure", exc, model=model, say=talk.say)
                            elif not client.seen:
                                raise
                            elif live:
                                calls_made += 1
                                costs.append(cost_of(client.seen[-1]))
                                paid_here(usage_of(client.seen[-1]), costs[-1], retries_of(client.seen[-1]))
                            differences[name] = f"{measure_module.NO_REPORT}{exc}"
                            talk.running(f"{name}: {differences[name]}")
                        else:
                            if completed.proposed.model is not None and live:
                                calls_made += 1
                                costs.append(completed.proposed.cost)
                                paid_here(completed.proposed.usage, completed.proposed.cost, completed.proposed.retries)
                            for line in spend_commands(root, completed.commands, source="cli"):
                                talk.warn(line)
                            differences[name] = measure_module.difference(measure_module.accused(completed.report), name)
                    else:
                        try:
                            found = deep_module.investigate(
                                copy,
                                take(copy),
                                load(copy),
                                opened_by[name],
                                run_tests=run_tests,
                                observe=True,
                                client=client,
                                model=model,
                                permit=lambda n: None if n == 1 else hold_reason(root),
                                paid=paid_here if live else ignore_paid,
                                looked=looked if live else ignore_looked,
                            )
                        except TimedOut as exc:
                            # The first call of the investigation went
                            # unanswered: a recorded outcome for this
                            # project, no observations, the run goes on.
                            calls_made += 1
                            costs.append(None)
                            unanswered(root, consent, "measure", exc, model=model, say=talk.say)
                            failures[name] = str(exc)
                            observed[name] = []
                            talk.running(f"{name}: {exc}")
                        else:
                            if live:
                                calls_made += found.calls
                                costs.append(found.proposed.cost)
                            if found.failed:
                                failures[name] = found.failed
                                talk.running(f"{name}: {found.failed}")
                            observed[name] = found.proposed.observations
                    if live and client.kept:
                        refused = measure_module.write_transcript(
                            directory, name, where, client.kept, secrets, goldens=goldens, seconds=client.seconds
                        )
                        if refused:
                            talk.warn(refused)
                cost = sum(c for c in costs if c is not None) if costs and all(c is not None for c in costs) else None
                made_calls += calls_made
                made_costs.extend(costs)
                made_reused += reused
                if each == measure_module.AGENTS_LAYER:
                    assert pair is not None
                    found_metrics = measure_module.agents_metrics(approved)
                    agents_run = measure_module.AgentsRun(
                        at=stamp,
                        run=run_name,
                        admitted=found_metrics.admitted,
                        hits=found_metrics.hits,
                        planted=found_metrics.planted,
                        found=found_metrics.found,
                        noisy=found_metrics.noisy,
                        calls=calls_made,
                        cost=cost,
                        reused=reused,
                        failed=failures,
                        before=measure_module.role_counts(gated_by),
                        judge=measure_module.judged(ruled, judge_kept),
                        code_dropped=code_dropped,
                    )
                    other_runs = tuple(r for r in pair.runs if r.run != run_name)
                    pair = pair.model_copy(update={"runs": tuple(sorted((*other_runs, agents_run), key=lambda r: (len(r.run), r.run)))})
                    measure_module.save_pair(pair)
                    continue
                if each == "plain":
                    plain = measure_module.Plain(
                        at=stamp, run=run_name, accused=differences, calls=calls_made, cost=cost, reused=reused
                    )
                    others = tuple(p for p in entry.plain if p.run != run_name)
                    entry = entry.model_copy(update={"plain": tuple(sorted((*others, plain), key=lambda p: (len(p.run), p.run)))})
                else:
                    found_metrics = measure_module.metrics(observed)
                    run = measure_module.Run(
                        at=stamp,
                        run=run_name,
                        admitted=found_metrics.admitted,
                        hits=found_metrics.hits,
                        planted=found_metrics.planted,
                        found=found_metrics.found,
                        noisy=found_metrics.noisy,
                        calls=calls_made,
                        cost=cost,
                        reused=reused,
                        failed=failures,
                    )
                    others_runs = tuple(r for r in entry.observe if r.run != run_name)
                    entry = entry.model_copy(update={"observe": tuple(sorted((*others_runs, run), key=lambda r: (len(r.run), r.run)))})
                measure_module.save(entry)
        said = [
            *([measure_module.summary(entry, where)] if set(layers) & {"plain", "observe"} else []),
            *([measure_module.pair_summary(pair)] if pair is not None else []),
        ]
        talk.either(
            details,
            measure_result(said, calls=made_calls, costs=made_costs, reused=made_reused, details=False).render(),
            measure_result(said, calls=made_calls, costs=made_costs, reused=made_reused, details=True).render(),
        )
        raise typer.Exit(code=EXIT_OK)
    except Held as exc:
        talk.say(f"samt: no model call: {exc}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT) from None
    except (replica.ReplicaError, LoaderError, SnapshotError, ProposerError, TrustError) as exc:
        talk.say(f"samt: {exc}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT) from None
    finally:
        for copy in copies.values():
            left = replica.remove(copy)
            if left:
                talk.say(f"samt: warning: {left}", file=sys.stderr)


# --- samt seal ----------------------------------------------------------------

seal_app = typer.Typer(add_completion=False, pretty_exceptions_show_locals=False)

SEAL_NEEDS_TERMINAL = (
    "samt: {what} needs a person at a terminal: a sealed test shown, run or changed by a "
    "process with no terminal is no longer sealed (samt seal --list works from anywhere)"
)


@seal_app.command()
def seal_command(
    root: RootArgument = Path("."),
    criterion: Annotated[
        str | None,
        typer.Argument(
            metavar="P.C",
            help=(
                "The criterion to seal a test for, by number as the report prints it "
                "(for example 3.1). With --show, --run or --remove: the sealed test "
                "they act on."
            ),
        ),
    ] = None,
    list_flag: Annotated[
        bool,
        typer.Option(
            "--list",
            help=(
                "Which criteria have a sealed test, and since when. At a terminal, "
                "also what each test checks, in plain sentences."
            ),
        ),
    ] = False,
    show: Annotated[
        bool,
        typer.Option("--show", help="What the sealed test for P.C checks, then its code. Terminal only."),
    ] = False,
    run_flag: Annotated[
        bool,
        typer.Option(
            "--run",
            help=(
                "Run the sealed test for P.C -- or every sealed test -- on a copy of the "
                "project now, and show the output. Terminal only."
            ),
        ),
    ] = False,
    remove: Annotated[
        bool,
        typer.Option("--remove", help="Delete the sealed test for P.C, after a typed yes. Terminal only."),
    ] = False,
    timeout: TimeoutOption = None,
) -> None:
    """A check the coding agent never sees and cannot edit.

    `samt seal ROOT P.C` drafts a test for one criterion with a model -- from the
    criterion's text and the signatures of the file it names, never the code --
    shows what it checks in plain sentences and then the code, runs it once on a
    copy of the project, and seals it only on your yes after a run that passed.
    The sealed test is kept outside the project, in your config directory, and
    runs on a copy on every full run that may run commands (--run-tests, or the
    samt setup answer). If it fails, the criterion is not met, and a Done line
    naming the file is CONTRADICTED.

    Each model call is priced before it is made. Bare `samt seal ROOT` lists.

    Exit codes: 0 done (for --run: every sealed test passed). 1 with --run: a
    sealed test failed. 2 it could not be done.
    """
    _utf8(sys.stdout)
    _utf8(sys.stderr)
    actions = [name for name, on in (("--list", list_flag), ("--show", show), ("--run", run_flag), ("--remove", remove)) if on]
    if len(actions) > 1:
        emit(f"samt: {' and '.join(actions)} cannot be combined", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)
    seal_body(
        root,
        criterion,
        list_flag=list_flag,
        show=show,
        run_flag=run_flag,
        remove=remove,
        timeout=timeout,
        talk=at_terminal(),
    )


def seal_body(
    root: Path,
    criterion: str | None,
    *,
    list_flag: bool,
    show: bool,
    run_flag: bool,
    remove: bool,
    timeout: float | None,
    talk: Talk,
    ask_first: bool = False,
) -> None:
    """`samt seal`'s body, after its flags are checked: the command line
    runs it with the terminal's `Talk`; the window's `Sealed` tab with a
    pane's (step 11 of the plan). With `ask_first` a
    draft asks `ASK_FIRST` after its screen and before its first call,
    where the command line asks nothing (question 11), and a no ends the
    body with nothing spent. Nothing else differs."""
    actions = [name for name, on in (("--list", list_flag), ("--show", show), ("--run", run_flag), ("--remove", remove)) if on]
    if not Path(root).is_dir():
        talk.say(f"samt: {root} is not a directory", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)
    index, problem = vault.read(root)
    if problem is not None:
        talk.say(f"samt: {problem}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)
    # The limit a sealed test's run gets: the project's recorded answer,
    # unless typed for this run. The note about an entry samt cannot
    # confirm is `samt .`'s to say; here the answer only reads as unset.
    timeout = timeout_for(load_trust(root)[0], timeout)
    try:
        inputs: Inputs | None = load(root)
    except LoaderError as exc:
        inputs = None
        goal_problem = str(exc)
    matched, orphans = vault.for_goal(index, inputs.phases) if inputs is not None else ([], list(index.tests))

    if list_flag or (criterion is None and not actions):
        _seal_list(root, matched, orphans, talk)
        raise typer.Exit(code=EXIT_OK)

    what = actions[0] if actions else "sealing a test"
    if not talk.tty:
        talk.say(SEAL_NEEDS_TERMINAL.format(what=what), file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)

    if run_flag and criterion is None:
        chosen = [(f"{p}.{c}", sealed) for p, c, sealed in matched]
        if not chosen:
            talk.say("samt: no sealed test matches a criterion in the goal; nothing to run", file=sys.stderr)
            raise typer.Exit(code=EXIT_NO_REPORT)
        raise typer.Exit(code=_seal_run(root, index, chosen, timeout, talk))

    if inputs is None:
        talk.say(f"samt: {goal_problem}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)
    assert criterion is not None
    if actions:
        found = _sealed_named(criterion, matched, orphans)
        if found is None:
            talk.say(f"samt: no sealed test for {criterion}; `samt seal {root} --list` shows what is sealed", file=sys.stderr)
            raise typer.Exit(code=EXIT_NO_REPORT)
        label, sealed = found
        if show:
            _seal_show(root, label, sealed, talk)
            raise typer.Exit(code=EXIT_OK)
        if run_flag:
            raise typer.Exit(code=_seal_run(root, index, [(label, sealed)], timeout, talk))
        _seal_remove(root, label, sealed, talk)
        raise typer.Exit(code=EXIT_OK)

    pair = _criterion_pair(criterion)
    if pair is None or pair[0] > len(inputs.phases) or pair[1] > len(inputs.phases[pair[0] - 1].criteria):
        talk.say(
            f"samt: {criterion!r} is not a criterion of this goal; give its number as the report prints it (3.1)",
            file=sys.stderr,
        )
        raise typer.Exit(code=EXIT_NO_REPORT)
    text = inputs.phases[pair[0] - 1].criteria[pair[1] - 1]
    if placeholder(text):
        talk.say(f"samt: {criterion} is {TODO_WORDS}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)
    _seal_draft(root, f"{pair[0]}.{pair[1]}", text, timeout, talk, ask_first=ask_first)
    raise typer.Exit(code=EXIT_OK)


def _sealed_named(
    name: str, matched: list[tuple[int, int, vault.Sealed]], orphans: list[vault.Sealed]
) -> tuple[str, vault.Sealed] | None:
    """A sealed test by its criterion's number, or -- for one whose criterion
    was rewritten -- by the id `--list` shows."""
    pair = _criterion_pair(name)
    for p, c, sealed in matched:
        if (p, c) == pair:
            return f"{p}.{c}", sealed
    for sealed in [*orphans, *(each for _, _, each in matched)]:
        if sealed.id == name.strip().lower():
            return sealed.id, sealed
    return None


def _seal_list(root: Path, matched: list[tuple[int, int, vault.Sealed]], orphans: list[vault.Sealed], talk: Talk) -> None:
    """Which criteria carry a sealed test. Off a terminal: numbers and dates,
    nothing a test's reader could use. At one: what each checks, in the
    sentences the person approved -- never the code, which is `--show`'s."""
    if not matched and not orphans:
        talk.say(f"no sealed tests for {Path(root).resolve()}")
        return
    plain = talk.tty
    for p, c, sealed in matched:
        unmarked = "" if sealed.canary else "  (no canary: sealed before them; seal it again to add one)"
        talk.say(
            f"{p}.{c}  sealed {sealed.sealed_at[:10]}  "
            f"{len(sealed.checks)} check{'s' if len(sealed.checks) != 1 else ''}{unmarked}"
        )
        if plain:
            for check in sealed.checks:
                talk.say(f"      - {check.sentence}")
    for sealed in orphans:
        talk.say(f"-    sealed {sealed.sealed_at[:10]}  no longer matches a criterion in the goal, so it is not run (id {sealed.id})")
        if plain:
            talk.say(f"      it was sealed for: {sealed.criterion}")
    talk.say("(sealed tests run on a copy of the project, on every full run with --run-tests)")


def _seal_show(root: Path, label: str, sealed: vault.Sealed, talk: Talk) -> None:
    """What the test checks, then the code: the order it was approved in."""
    try:
        source = vault.code(root, sealed)
    except vault.VaultError as exc:
        talk.say(f"samt: {exc}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT) from None
    talk.say(f"The sealed test for {label}, sealed {sealed.sealed_at[:10]}:")
    talk.say(f"  {sealed.criterion}")
    talk.say()
    talk.say("It checks:")
    for check in sealed.checks:
        talk.say(f"  - {check.sentence}")
        talk.say(f'      from the criterion: "{check.quote}"')
    talk.say()
    talk.say("The code:")
    for line in source.decode("utf-8", errors="replace").splitlines():
        talk.say(f"    {line}")


def _seal_run(root: Path, index: vault.Index, chosen: list[tuple[str, vault.Sealed]], timeout: float, talk: Talk) -> int:
    """Run sealed tests on a copy now, and show a person the output -- the one
    place it is shown. 0 when every one passed, 1 when one failed, 2 when one
    could not be run."""
    runner = vault.Runner(
        root, index, run=lambda argv, cwd, env: run_with_retry(argv, cwd, timeout, extra_env=env)
    )
    worst = EXIT_OK
    try:
        for label, sealed in chosen:
            attempt = runner.run(sealed.id)
            last = attempt if getattr(attempt, "retry", None) is None else attempt.retry
            if attempt.problem is not None:
                talk.say(f"{label}  not run: {attempt.problem}")
                worst = EXIT_NO_REPORT
            elif attempt.exit_code == 0:
                talk.say(f"{label}  passed on a copy of the project")
            elif last.exit_code == 0:
                talk.say(f"{label}  failed once, then passed: a flaky test")
            else:
                talk.say(f"{label}  failed on a copy of the project (exited {last.exit_code})")
                talk.say()
                for line in (last.output or "").rstrip().splitlines():
                    talk.say(f"    {line}")
                talk.say()
                worst = max(worst, EXIT_CONTRADICTED) if worst != EXIT_NO_REPORT else worst
    finally:
        for note in runner.close():
            talk.say(f"samt: {note}", file=sys.stderr)
        for note in spend_sealed(root, runner.ran, source="cli"):
            talk.say(f"samt: warning: {note}", file=sys.stderr)
    return worst


def _seal_remove(root: Path, label: str, sealed: vault.Sealed, talk: Talk) -> None:
    try:
        answer = talk.ask(f"Remove the sealed test for {label}? It cannot be brought back. [y/N] ").strip().lower()
    except EOFError:
        answer = ""
    if answer not in ("y", "yes"):
        talk.say("samt: not removed", file=sys.stderr)
        return
    try:
        vault.remove(root, sealed.id)
    except vault.VaultError as exc:
        talk.say(f"samt: {exc}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT) from None
    talk.say(f"samt: the sealed test for {label} is removed", file=sys.stderr)


@dataclass(frozen=True)
class SealRow:
    """One criterion of the goal on the window's `Sealed` tab, or one sealed
    test whose criterion was rewritten (`orphan`, by its id): whether a test
    is sealed for it, and -- where none is and none can be -- why, in
    `seal.target`'s words."""

    label: str
    sealed: bool = False
    orphan: bool = False
    why: str | None = None


@dataclass(frozen=True)
class SealedTab:
    """The window's `Sealed` tab as read (`sealed_tab`): `samt seal --list`'s
    lines as a person at a terminal sees them -- numbers, dates and the
    sentences each test was approved with, never its code -- and what can be
    done for each criterion."""

    lines: tuple[str, ...]
    rows: tuple[SealRow, ...] = ()


TODO_WORDS = "still a TODO; write the criterion first"


def sealed_tab(root: Path) -> SealedTab:
    """The `Sealed` tab's read (step 11 of the plan), on the
    window's worker: the vault and the goal as `samt seal` reads them, the
    list through `_seal_list` at a terminal, and per criterion whether it has
    a sealed test or why one cannot be drafted (`seal.target`, which reads
    the signatures it would send and sends nothing). The window reaches the
    vault through this function alone. No model, no process, no write."""
    index, problem = vault.read(root)
    if problem is not None:
        return SealedTab((f"samt: {problem}",))
    try:
        inputs: Inputs | None = load(root)
    except LoaderError as exc:
        inputs, goal_problem = None, str(exc)
    matched, orphans = vault.for_goal(index, inputs.phases) if inputs is not None else ([], list(index.tests))
    said: list[str] = []

    def collect(*objects: object, **_: object) -> None:
        said.extend(" ".join(str(each) for each in objects).splitlines() or [""])

    def no_answer(prompt: str) -> str:
        raise EOFError

    _seal_list(root, matched, orphans, Talk(ask=no_answer, say=collect, ask_secret=no_answer, tty=True))
    if inputs is None:
        said.append(f"samt: {goal_problem}")
    sealed = {(p, c) for p, c, _ in matched}
    rows: list[SealRow] = []
    for p, phase in enumerate(inputs.phases if inputs is not None else (), start=1):
        for c, text in enumerate(phase.criteria, start=1):
            label = f"{p}.{c}"
            if (p, c) in sealed:
                rows.append(SealRow(label, sealed=True))
                continue
            why: str | None = None
            if placeholder(text):
                why = TODO_WORDS
            else:
                try:
                    seal_module.target(root, text)
                except seal_module.SealError as exc:
                    why = str(exc)
            rows.append(SealRow(label, why=why))
    rows += [SealRow(each.id, sealed=True, orphan=True) for each in orphans]
    return SealedTab(tuple(said), tuple(rows))


def seal_screen(
    root: Path, consent: Consent, model: str, label: str, text: str, subjects: Sequence[str], first: Mapping[str, Any]
) -> screen.Screen:
    """`samt seal`'s screen before its first call: the four items of rule 3
    (docs/boundaries/screens.md) -- what happens and how many calls at
    most, the model and where it goes, what leaves the machine (the
    signatures of the files the criterion names, never their code, and the
    criterion's text: the line `seal.run` said per file until 2026-10-24),
    the most a call can cost -- then the criterion and the notes."""
    named, notes = model_item(root, consent, model, measured=False)
    cost = cost_words(
        wire(root),
        consent,
        ledger.today(root),
        price=call_price(root, consent, model),
        most=ledger.Usage(1, request_tokens(first), int(first["max_tokens"])),
        each=True,
    )
    return screen.Screen(
        f"samt seal: drafts a sealed test for {label}",
        items=(
            screen.Item(
                "Does",
                f"a model drafts a test from the criterion, up to {seal_module.MAX_CALLS} model calls; "
                "you review it, it runs once on a copy, and nothing is sealed without your second yes",
            ),
            screen.Item("Model", named),
            screen.Item("Sent", f"the signatures in {', '.join(subjects)} (no code) and the criterion's text"),
            screen.Item("Cost", cost),
        ),
        body=(screen.Row(label, text), *notes),
    )


def _seal_draft(root: Path, label: str, text: str, timeout: float, talk: Talk, *, ask_first: bool = False) -> None:
    """One sealing session: every model call announced before it is sent and
    recorded as `seal` the moment it returns, every command the pre-run makes
    recorded as a command. A typed action, so it runs in every mode. With
    `ask_first` (the window) the screen is followed by `ASK_FIRST`, and
    anything but a yes is not run, nothing spent."""
    _, env_problem = apply_env_file(root)
    if env_problem:
        talk.say(f"samt: warning: {env_problem}", file=sys.stderr)
    consent, run_tests = consent_for(root, False, say=talk.say)
    # The model before the key, as `samt .` orders them (`_resolved`).
    found = resolution(None, root)
    model = found.model
    if model == UNNAMED:
        talk.say(f"samt: {no_model(found, selected(root), root)}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)
    if not has_key():
        talk.say(f"samt: {missing_key(selected(root), root=root)}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)
    identifier = vault.sealed_id(text)
    calls = 0

    def announce(model: str, request: dict[str, Any]) -> None:
        # The screen priced the first call; every later one is priced on
        # its own line before it is sent (the agent layer, rule 5).
        nonlocal calls
        calls += 1
        if calls > 1:
            talk.tell(session_call(root, consent, model, request, calls, seal_module.MAX_CALLS))

    def record(usage: dict[str, int] | None, cost: float | None, retries: int) -> None:
        if retries:
            talk.tell(retried_line(model, retries))
        note = ledger.append(
            root,
            ledger.call(
                root, "seal", source="cli", model=model, tokens=usage, cost=cost, retries=retries, price=typed_price(consent, model, root)
            ),
        )
        if note is not None:
            talk.say(f"samt: warning: {note}", file=sys.stderr)

    def ran(runs: tuple[tuple[str, CommandRun], ...]) -> None:
        for note in spend_sealed(root, tuple((identifier, each) for _, each in runs), source="cli"):
            talk.say(f"samt: warning: {note}", file=sys.stderr)

    try:
        subjects, first = seal_module.opening(root, text, model)
        talk.say(seal_screen(root, consent, model, label, text, subjects, first).render(), file=sys.stderr, flush=True)
        if ask_first:
            try:
                answer = talk.ask(ASK_FIRST).strip().lower()
            except EOFError:
                answer = ""
            if answer not in ("y", "yes"):
                talk.say(f"samt: {screen.said('not_run')}", file=sys.stderr)
                return
        def execute(argv: tuple[str, ...], cwd: Path, env: Mapping[str, str] | None) -> CommandRun:
            talk.went("running it on a copy")
            return run_command(argv, cwd, timeout, extra_env=env)

        talk.went("drafting the test")
        sealed = seal_module.run(
            root,
            label,
            text,
            ask=talk.ask,
            say=talk.say,
            announce=announce,
            record=record,
            execute=execute,
            ran=ran,
            model=model,
        )
    except (seal_module.SealError, ProposerError, vault.VaultError) as exc:
        talk.say(f"samt: {exc}", file=sys.stderr)
        talk.say("samt: nothing was sealed", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT) from None
    if sealed is None:
        return
    count = len(sealed.checks)
    talk.say(
        f"samt: sealed for {label}: {count} check{'s' if count != 1 else ''}, kept outside the project. "
        "It runs on a copy on every full run that may run commands.",
        file=sys.stderr,
    )
    if not run_tests:
        talk.say(
            f"samt: commands may not run here yet, so {label} will read [not run: pass --run-tests] "
            "until you pass --run-tests or answer yes to tests in "
            + screen.door("samt setup", terminal="samt setup", window="setup ({place})"),
            file=sys.stderr,
        )


# --- samt doctor --------------------------------------------------------------

doctor_app = typer.Typer(add_completion=False, pretty_exceptions_show_locals=False)


@doctor_app.command()
def doctor_command(
    root: RootArgument = Path("."),
    offline: Annotated[
        bool,
        typer.Option(
            "--offline",
            help=(
                "Skip the one model call: the key is reported as present or "
                "missing, not tested, and nothing reaches the network."
            ),
        ),
    ] = False,
    json_output: Annotated[
        bool,
        typer.Option("--json", help="Print the checks as JSON instead of text."),
    ] = False,
    verbose: Annotated[
        bool,
        typer.Option(
            "--verbose",
            help=(
                "List every item behind a folded outline line (the file kinds "
                "Samt does not outline, the files that declare nothing), one per line."
            ),
        ),
    ] = False,
) -> None:
    """Can Samt run here? Checked once, before you spend a real run finding out.

    Reports where the key comes from (never the key itself), whether it works,
    whether the resolved model accepts a forced strict tool call, what that
    probe cost, whether the two input files parse and how many criteria need
    --run-tests, and which of this project's files the outline can read --
    in three groups (connection, project, outline), the status first on every
    check line, and one last line about Samt's own readiness.

    Makes one minimal model call -- a fixed probe of a few hundred tokens; no
    project content is sent -- and --offline skips it. Writes nothing, appends
    no history entry, and says nothing about the project's progress: that is
    `samt check`.

    Exit codes: 0 every check passed (warnings and skips allowed). 1 a check
    FAILed. 2 doctor could not run at all (ROOT is not a directory, or a bug).
    """
    _utf8(sys.stdout)
    _utf8(sys.stderr)
    doctor_body(root, offline=offline, json_output=json_output, verbose=verbose, talk=at_terminal())


DOCTOR_PROBE_TITLE = "samt doctor: one short call checks the key and the model"
"""The title of the probe's four items where the window asks before it
(question 11 of the plan); the command line asks nothing,
and its calling line is the one line before the call."""


def probing(talk: Talk, words: str = "1 call") -> Callable[[str], str]:
    """`talk.ask` for the probe's question: after a yes, the window's status
    row says the call is running (the plan, item 5)."""

    def ask(question: str) -> str:
        answer = talk.ask(question)
        if answer.strip().lower() in ("y", "yes"):
            talk.went(words)
        return answer

    return ask


def doctor_body(
    root: Path,
    *,
    offline: bool,
    json_output: bool,
    verbose: bool,
    talk: Talk,
    env: tuple[Sequence[str], str | None] | None = None,
    ask_first: bool = False,
    checked: Callable[[tuple[str, ...]], None] | None = None,
) -> None:
    """`samt doctor`'s body: the command line runs it with the terminal's
    `Talk`; the window's Settings, Health tab runs it online with a pane's
    (step 10 of the plan). `env` is what the window's launch
    read of `ROOT/.env` set, the key line's provenance, which a second read
    would not see; the names read now join it. With `ask_first` the probe's
    four items and `ASK_FIRST` come before its call, and a no ends the body
    with nothing spent. `checked` is handed the checks' lines once they are
    printed, so the Health tab shows this run's in place of its offline
    read. Nothing else differs."""
    if not root.is_dir():
        talk.say(f"samt: {root} is not a directory", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)
    # Same order as `run`: `.env` first, outside the try. Kept, not discarded:
    # which names it set is the provenance the key line reports.
    applied, env_problem = apply_env_file(root)
    if env is not None:
        applied, env_problem = list(dict.fromkeys((*env[0], *applied))), env_problem or env[1]
    try:
        checks = doctor_checks(
            root, offline=offline, applied=applied, env_problem=env_problem, say=talk.say, ask=probing(talk) if ask_first else None
        )
    except NotRun:
        talk.say(f"samt: {screen.said('not_run')}", file=sys.stderr)
        raise typer.Exit(code=EXIT_OK) from None
    except SnapshotError as exc:
        talk.say(f"samt: {exc}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT) from None
    except Exception:
        talk.say("samt: internal error, this is a bug in Samt", file=sys.stderr)
        talk.say(traceback.format_exc(), file=sys.stderr, end="")
        raise typer.Exit(code=EXIT_NO_REPORT) from None
    if json_output:
        talk.say(doctor.render_json(checks, version=history.version(), offline=offline))
    else:
        talk.say(doctor.render_text(checks, verbose))
        if checked is not None:
            checked(tuple(doctor.render_text(checks, verbose).splitlines()))
    raise typer.Exit(code=doctor.exit_code(checks))


def doctor_checks(
    root: Path,
    *,
    offline: bool,
    applied: Sequence[str],
    env_problem: str | None,
    say: Callable[..., None] = emit,
    ask: Callable[[str], str] | None = None,
) -> list[doctor.Check]:
    """`samt doctor`'s checks, in its order: the command's body, and the
    window's Settings, Health tab, which asks it `offline` -- one path, so
    the tab says what the command says. `applied` and `env_problem` are what
    `apply_env_file` returned when the process read `ROOT/.env`. Offline,
    nothing reaches the network and nothing is written; online, the probe's
    calling line is said on stderr before the call and its ledger line is
    written after. `say` prints those lines; with `ask` -- the window's Health
    tab -- the probe's four items (`probe_question`) and `ASK_FIRST` come
    first, and anything but a yes is `NotRun`, before anything is sent.
    Raises `SnapshotError` when the outline cannot walk ROOT."""
    checks: list[doctor.Check] = []

    def kept(check: doctor.Check) -> None:
        # Kept, and printed once every check is in, the summary first (step 8
        # of the plan; decided 2026-10-25): the one line said
        # before anything is sent is the calling line, on stderr, before the
        # SDK is touched.
        checks.append(check)

    for check in doctor.connection(root, env_applied=applied, env_problem=env_problem):
        kept(check)
    consent, _ = consent_for(root, False, say=say)
    # The gate is asked on the model as the rank names it, before any
    # list is read: a process the gate refuses touches nothing.
    permitted, held = ledger.permit(
        consent, ledger.today(root), terminal=setup_module.terminal(), wire=wire(root, listing=False)
    )
    selection = selected(root)
    if offline:
        not_probing: str | None = "--offline"
    elif selection.problem:
        not_probing = "endpoint failed"
    elif not has_key():
        not_probing = "no key"
    elif not permitted:
        # Protection 8: the probe is a model call like any other, and a
        # process with no terminal may only make one automatically.
        not_probing = held or ledger.NO_TERMINAL
    else:
        not_probing = None
    # The provider's free list, read only where a probe would follow,
    # once for the process: it confirms the derived default and says,
    # before anything is paid, whether the model is one the provider
    # has at all.
    listing, why = listing_once(selection) if not_probing is None else (None, not_probing)
    found = resolution(None, root, listing=not_probing is None)
    model = found.model
    kept(doctor.model_line(found, applied, root))
    on_list = doctor.listed(model, listing, why, selection)
    kept(on_list)
    if not_probing is not None:
        kept(doctor.skipped(not_probing))
    elif model == UNNAMED:
        kept(doctor.skipped("no model"))
    elif on_list.status is doctor.Status.FAIL:
        kept(doctor.skipped("listed failed"))
    else:
        if ask is not None and not setup_module.ask_probe(
            ask, probe_question(root, consent, selection, model, title=DOCTOR_PROBE_TITLE, question=ASK_FIRST)
        ):
            raise NotRun
        say(f"samt: {doctor.calling_line(model, selection.wire)}", file=sys.stderr, flush=True)
        probed = doctor.live(model)
        kept(probed)
        if probed.retries:
            say(f"samt: {retried_line(model, probed.retries)}", file=sys.stderr, flush=True)
        # The one call doctor makes is a model call like any other: in the
        # ledger (protection 6), outside the project -- doctor still writes
        # nothing in it and appends no history entry.
        note = ledger.append(
            root,
            ledger.call(
                root,
                "probe",
                source="doctor",
                model=model,
                tokens=probed.tokens,
                cost=probed.cost,
                retries=probed.retries or 0,
                price=typed_price(consent, model, root),
            ),
        )
        if note:
            say(f"samt: warning: {note}", file=sys.stderr)
    kept(doctor.measured(selection, model))
    for check in doctor.inputs(root):
        kept(check)
    for check in doctor.outline(root):
        kept(check)
    return checks


# --- samt agents ------------------------------------------------------------------

agents_app = typer.Typer(add_completion=False, pretty_exceptions_show_locals=False)

AGENTS_NEEDS_TERMINAL = screen.said("needs_terminal", command="agents")
AGENTS_NOT_RUN = screen.said("not_run")
AGENTS_PAUSED = screen.said("paused")
"""The three refusals `samt agents` shares with every paid command (rule 7 of
docs/boundaries/screens.md), taken from `screen.SAID` when its screen was
converted (step 6 of the plan, 2026-10-24)."""
JUDGE_NEEDS_MODEL = "--judge-provider names the judge's row; name its model too (--judge-model ID)"
JUDGE_CHOSEN = "chosen because it cleared the bar with these agents on the sample projects"
JUDGE_OWN = (
    "Findings are shown to you only and never delivered to a coding agent: {pair} judging "
    "its own findings {standing}{enable}."
)
JUDGE_OWN_AHEAD = "its findings are shown to you only, never delivered to a coding agent"
"""`JUDGE_OWN` in a clause of the `Model:` item, before the question; the
whole sentence, with the standing and the key that would enable the judge
that cleared, is the result's (decided 2026-10-24, step 6: both places)."""
JUDGE_ENABLE = "; {key} would enable {judge}, the judge that cleared the bar with these specialists"
DELIVERY_AHEAD = (
    "{they} will be handed to your coding agent once, at its next stop, where a samt stop hook is "
    "installed (`samt hooks`), as something to check, never an order."
)
"""Said in the result section below the findings it is about (step 6 of
the plan; until 2026-10-24 it came above them)."""
JUDGE_STANDING: Mapping[str | None, str] = {
    None: "is not measured on the sample projects",
    measure_module.ONCE: "cleared the bar once on the sample projects, and one run can be luck",
    measure_module.BELOW: "measured below the bar on the sample projects",
}
"""Decided 2026-10-18 (the plan, answer 12 changed): `samt
agents` never refuses a below-the-bar pair. A judge that cleared with the
specialists' destination and has its key is the computed default; else the
same-model judge runs and one line says what that means."""
CHECKS_FAILED = "The checks could not run: {why}; the agents ran without them, and the judge was told"


@dataclass(frozen=True)
class JudgeWire:
    """Where the judge's calls go: the default row and model unless
    `--judge-model` (and `--judge-provider`) named another."""

    selection: Selection
    model: str
    destination: Destination
    wire: ledger.Wire
    client: Any = None
    """A client for another row, built by `proposer.make_client`; None for
    the default row, where `complete` builds its own."""

    chosen: bool = False
    """True when code picked this judge because its pair with the
    specialists cleared the bar (`default_judge`), not the user."""

    @property
    def own(self) -> bool:
        return self.client is not None


def judge_wire(root: Path, consent: Consent, judge_model: str | None, judge_provider: str | None, *, specialists: str) -> JudgeWire:
    """The judge's destination, built as any destination is: the row (the
    selected one, or `--judge-provider`'s), the model (`--judge-model`, else
    the specialists'), the row's base URL, the key by the row's keystore
    rule, the typed price if one covers it. Typed only: no setup answer, no
    `.env` name, no file in the repo picks it. Raises `ProposerError` for a
    row Samt does not know or a row with no key."""
    if judge_provider is not None:
        if judge_model is None:
            raise ProposerError(JUDGE_NEEDS_MODEL)
        # Through `selected`, the one place that fills in the stored keys; the
        # row named here wins over the project's choice, as SAMT_PROVIDER does.
        selection = selected(root, {**os.environ, providers.PROVIDER_ENV: judge_provider})
        if selection.problem:
            raise ProposerError(selection.problem)
        if selection.provider.key_env is not None and credential(selection).value is None:
            raise ProposerError(missing_key(selection))
        client = proposer_module.make_client(selection)
    else:
        selection = selected(root)
        client = None
    model = judge_model or specialists
    where = Destination(provider=selection.provider.name, model=model, base_url=selection.base_url or "")
    key = None
    if client is not None and selection.provider.key_env is not None:
        found = credential(selection)
        if found.value is not None:
            key = keystore.digest(selection.provider.key_env, found.value)
    wire_ = ledger.Wire(selection.provider.name, model, selection.base_url, selection.provider.priced, key=key)
    return JudgeWire(selection=selection, model=model, destination=where, wire=wire_, client=client)


def default_judge(root: Path, consent: Consent, where: Destination, judging: JudgeWire, *, specialists: str) -> tuple[JudgeWire, str | None]:
    """The judge `samt agents` runs with when none was typed (decided
    2026-10-18): the first judge whose pair with `where` stands CLEARED
    (`measure.cleared_judges`) and whose row has a key -- on the selected
    row through its own key, on another row through that row's -- marked
    `chosen`; else `judging`, the same-model judge, with one line for the
    screen that says what its standing means (`JUDGE_OWN`) and, when a
    cleared judge's key is the one thing missing, which key would enable it
    (`JUDGE_ENABLE`). A same-model pair that cleared needs no line."""
    for judge in measure_module.cleared_judges(where):
        row = judge.provider if judge.provider.lower() != where.provider.lower() else None
        try:
            wired = judge_wire(root, consent, judge.model, row, specialists=specialists)
        except ProposerError:
            row_ = providers.PROVIDERS.get(judge.provider.lower())
            key_env = row_.key_env if row_ is not None else None
            enable = JUDGE_ENABLE.format(key=key_env or f"a key for {judge.provider}", judge=judge.where)
            break
        if wired.destination.base_url.rstrip("/") == judge.base_url.rstrip("/"):
            return replace(wired, chosen=True), None
        enable = ""
    else:
        enable = ""
    standing = agents_module.pair_standing(where, judging.destination)
    if standing == measure_module.CLEARED:
        return judging, None
    return judging, JUDGE_OWN.format(pair=where.where, standing=JUDGE_STANDING[standing], enable=enable)


def destination_words(found: Resolution, selection: Selection) -> str:
    """`openai/gpt-6-luna (the measured default) on openrouter (https://...)`."""
    tag = f" ({found.tag})" if found.tag else ""
    return f"{found.model}{tag} on {selection.provider.name} ({selection.base_url or '(no base URL)'})"


def _evidence_paths_of(item: CriterionReport) -> list[str]:
    """The paths of a criterion's checked evidence, never its own words."""
    paths: list[str] = []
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
            paths.extend(path for path in found if path not in paths)
    return paths


def _agent_facts(inputs: Inputs, snapshot: Snapshot, report: Report | None, *, changed: Sequence[str], candidates: Sequence[tuple[int, int]]) -> agents_module.Facts:
    """What the gate and code's drops read, taken from the checks' report:
    the met criteria, the paths their evidence names, the tests the probe
    found load-bearing, the criteria met by a sealed test. With no report
    (the checks could not run) the sets code cannot fill are empty, and the
    drops that read them never fire."""
    met: list[tuple[int, int]] = []
    unmet: list[tuple[int, int]] = []
    met_evidence: list[str] = []
    sealed_met: list[tuple[int, int]] = []
    load_bearing: dict[tuple[int, int], set[str]] = {}
    if report is not None:
        for phase in report.phases:
            for item in phase.criteria:
                if not item.met:
                    unmet.append((phase.number, item.number))
                    continue
                pair = (phase.number, item.number)
                met.append(pair)
                met_evidence.extend(_evidence_paths_of(item))
                if any(
                    isinstance(evidence, SealedTestEvidence) and result.verdict is Verdict.VERIFIED
                    for result in item.results
                    for evidence in result.claim.evidence
                ):
                    sealed_met.append(pair)
        for probe in report.probes:
            if probe.outcome == "load-bearing":
                load_bearing.setdefault((probe.phase, probe.criterion), set()).update(argv_paths(probe.argv))
    return agents_module.facts(
        inputs,
        snapshot,
        changed=changed,
        candidates=candidates,
        met=met,
        unmet=unmet,
        met_evidence=met_evidence,
        load_bearing=load_bearing,
        sealed_met=sealed_met,
    )


def _agent_shared(
    inputs: Inputs,
    snapshot: Snapshot,
    report: Report | None,
    changes: baseline.Changes | None,
    log: agents_module.GitLog | None,
    *,
    attributed: Sequence[str],
    candidates: Sequence[tuple[int, int]],
) -> agents_module.Shared:
    """What every specialist is shown, and the two role sections."""
    listed = [entry.path for entry in snapshot.files]
    changed = list(changes.paths) if changes is not None else []
    named_in_goal: list[str] = []
    for phase in inputs.phases:
        for text in phase.criteria:
            named_in_goal.extend(path for path in named_paths(text) if path not in named_in_goal)
    criteria = {
        f"{p}.{c}": text for p, phase in enumerate(inputs.phases, start=1) for c, text in enumerate(phase.criteria, start=1)
    }
    commands: list[tuple[str, str, list[str]]] = []
    unprobed: list[str] = []
    for key, text in criteria.items():
        for argv in quoted_commands(text):
            commands.append((key, " ".join(argv), argv_paths(argv)))
            if not symbol_anchors(text):
                unprobed.append(f"{key} `{' '.join(argv)}`: unpaired -- no symbol on its line, so the probe never looks")
    if report is not None:
        for probe in report.probes:
            if probe.outcome == "not probed":
                unprobed.append(f"{probe.phase}.{probe.criterion} {probe.symbol} in {probe.path}: {probe.detail}")
    unnamed = [path for path in changed if not any(path in named_paths(text) for text in criteria.values())]
    hunks = (
        [(change.path, change.kind, list(change.lines), change.why) for change in changes.files] if changes is not None else []
    )
    return agents_module.Shared(
        goal=agents_module.goal_text(inputs),
        scope_goal=agents_module.goal_text(inputs, principles=True),
        done=agents_module.done_text(inputs),
        listing=render(snapshot),
        reading=agents_module.reading_list(changed, named_in_goal, attributed, listed),
        diff=agents_module.diff_text(hunks, since=changes.since if changes is not None else None),
        git=agents_module.git_text(log, changes.commit if changes is not None else None) if log is not None else None,
        tests=agents_module.tests_text(commands, unprobed),
        scope=agents_module.scope_text(unnamed, [f"{p}.{c}" for p, c in candidates], criteria),
        principles=len(inputs.principles),
    )


def _judge_view(report: Report | None, record_lines: Sequence[str], why: str | None) -> str:
    """The checks as the judge sees them: the report as `samt .` prints it,
    each verdict line in code's words and no model's sentence (no
    `details`: the sentence is one more model's testimony,
    the plan), each probe's outcome, the notices; or why
    they could not run."""
    if report is None:
        return f"(the checks could not run: {why})"
    lines = [render_text(report).rstrip("\n")]
    if report.probes:
        lines.append("# the load-bearing probes")
        lines.extend(
            f"  {p.phase}.{p.criterion} `{' '.join(p.argv)}` with {p.symbol} in {p.path} made to fail: {p.outcome} -- {p.detail}"
            for p in report.probes
        )
    notices = [line for line in record_lines if line.startswith("notice: ")]
    if notices:
        lines.append("# notices (facts code derived from earlier runs)")
        lines.extend(f"  {line}" for line in notices)
    return "\n".join(lines) + "\n"


def agents_lines(root: Path) -> tuple[str, ...]:
    """The newest stored result of `samt agents` for `samt watch`'s own
    section (`findings.window_lines`), or nothing. Here so `watch.py` imports
    neither the store nor the agents; never raises."""
    try:
        latest = findings.latest(root)
        if latest is None:
            return ()
        try:
            inputs: Inputs | None = load(root)
        except LoaderError:
            inputs = None
        return tuple(findings.window_lines(latest, inputs))
    except Exception:
        return ()


def walked_stamps(root: Path, snapshot: Snapshot) -> dict[str, str]:
    """The stamp of each file a walk listed, by the record of work's rule
    (`baseline.stamp_of`, its digest as `reads` serves it): what a stored
    run of `samt agents` keeps (`findings.Result.looked`) so Home can count
    the files changed since. Never raises: a file not read stamps `UNKNOWN`."""
    try:
        shelf = deep_module.reads.shelf(root, snapshot)
        listing = [entry.path for entry in snapshot.files]

        def digest_of(path: str) -> str | None:
            found = deep_module.reads.digest(shelf, path)
            return found[0] if found else None

        return {path: baseline.stamp_of(path, listing, digest_of) for path in listing}
    except Exception:
        return {}


def nothing_built(root: Path, snapshot: Snapshot) -> bool:
    """Has nothing been built since the baseline? True when one was noted
    (the guide's snapshot, or the agents' first run) and no file but the two
    input files differs from it (`baseline.diff`); False with no baseline,
    where samt cannot tell. For Home's *Next step* alone: display, never an
    input to a finding, a delivery or a verdict. Never raises."""
    try:
        found, _ = baseline.read(root)
        if found is None:
            return False
        inputs = {FINAL_RESULT.casefold(), PROJECT_STATE.casefold()}
        return not [path for path in baseline.diff(root, snapshot, found).paths if path.casefold() not in inputs]
    except Exception:
        return False


def changed_since_stamps(root: Path, snapshot: Snapshot, looked: Mapping[str, str], at: str) -> int:
    """How many files differ from `looked` (a stored run's stamps): new,
    gone, or written since `at` (the run's UTC instant) with another stamp.
    A file not written since is not read again: its stamp stands."""
    listing = [entry.path for entry in snapshot.files]
    since = datetime.strptime(at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
    shelf = None
    changed = len(set(looked) - set(listing))
    for path in listing:
        if path not in looked:
            changed += 1
            continue
        try:
            written = (root / path).stat().st_mtime
        except OSError:
            changed += 1
            continue
        if written <= since:
            continue
        if shelf is None:
            shelf = deep_module.reads.shelf(root, snapshot)
        found = deep_module.reads.digest(shelf, path)
        if (found[0] if found else baseline.UNKNOWN) != looked[path]:
            changed += 1
    return changed


def changed_since_check(root: Path, listing: Sequence[str], walked: Sequence[str], at: datetime) -> int:
    """How many files changed since a check whose walk listed `walked` at
    `at` (local): new, gone, or written after it (their stat, never a read)."""
    then = at.timestamp()
    now = set(listing)
    changed = len(set(walked) - now)
    known = set(walked)
    for path in listing:
        if known and path not in known:
            # A check whose walk is not known (none kept) counts by stat alone.
            changed += 1
            continue
        try:
            if (root / path).stat().st_mtime > then:
                changed += 1
        except OSError:
            changed += 1
    return changed


def budget_words(root: Path, consent: Consent, most: float | None, *, covered: bool = True) -> str:
    """What Enter on Home's *Next step* row will do about the money:
    `fits today's budget` (it starts at once), `past today's budget, so it
    asks`, or `asks first` (no budget, or no figure)."""
    go, line = ledger.budget_line(consent, ledger.today(root), most, wire(root), others=covered)
    if go:
        return "fits today's budget"
    if line is not None:
        return "past today's budget, so it asks"
    return "asks first"


def figures_words(typical: float | None, most: float | None) -> str:
    """`about $0.03, at most $0.11`; one of them where the other is missing;
    `no price to estimate with` with neither."""
    parts = []
    if typical is not None:
        parts.append("under a cent" if typical < 0.005 else f"about {screen.money(typical)}")
    if most is not None:
        parts.append(f"at most {screen.ceiling(most)}")
    return ", ".join(parts) or "no price to estimate with"


def agents_figures(root: Path, consent: Consent, inputs: Inputs, snapshot: Snapshot) -> str:
    """The agents' row's second line on Home: their two figures
    as `samt agents`' `Cost:` item counts them now -- the same model and
    judge, the same baseline, changes and commit subjects -- and what Enter
    does about the money. Empty where no model resolves. Never raises."""
    try:
        model = resolution(None, root).model
        if model == UNNAMED:
            return ""
        _, run_tests = consent_for(root, False)
        selection = selected(root)
        where = destination(root)
        judging = judge_wire(root, consent, None, None, specialists=model)
        judging, _ = default_judge(root, consent, where, judging, specialists=model)
        found, _ = baseline.read(root)
        changes = baseline.diff(root, snapshot, found) if found is not None else None
        log = agents_module.git_log(root, found.commit) if found is not None else None
        excluded = agents_module.scope_excluded(inputs, changes.paths if changes is not None else ())
        roles = [role for role in agents_module.ROLES if not (role == "scope" and excluded)]
        listed = [entry.path for entry in snapshot.files]
        checks_model = needs_a_model(root, inputs, run_tests=run_tests, listed=listed, truncated=snapshot.truncated)
        _, _, (typical, most) = agents_cost_item(
            root, consent, inputs, snapshot, changes, log,
            roles=roles, model=model, selection=selection, judging=judging, where=where,
            run_tests=run_tests, checks_model=checks_model,
        )
        covered = judging.destination == where or (judging.chosen and not judging.own)
        return f"{figures_words(typical, most)} · {budget_words(root, consent, most, covered=covered)}"
    except Exception:
        return ""


def next_figure(root: Path, consent: Consent, inputs: Inputs, snapshot: Snapshot, report: Report | None, count: int) -> str:
    """`samt next`'s row's second line on Home: the most its calls can cost
    as its first question counts it -- the writer's picture and `count`
    instructions, the checks' call where the goal needs one -- and what
    Enter does about the money. Empty where no model resolves. Never raises."""
    try:
        model = resolution(None, root).model
        if model == UNNAMED:
            return ""
        _, run_tests = consent_for(root, False)
        newest = findings.newest(root)
        result = newest[1] if newest is not None and newest[1].complete else None
        pair, standing_words, _ = _pair_facts(result)
        picture_chars = len(
            instructions_module.picture(
                inputs,
                render_text(report) if report is not None else None,
                report_at=instructions_module.now_at(),
                checks_why="not run yet",
                result=result,
                pair=pair,
                standing=standing_words,
            )
        )
        listed = [entry.path for entry in snapshot.files]
        checks_size = None
        if needs_a_model(root, inputs, run_tests=run_tests, listed=listed, truncated=snapshot.truncated):
            request = build_request(render(snapshot), inputs, model, run_tests=run_tests)
            checks_size = (len(json.dumps(request)), request["max_tokens"])
        tokens_in, tokens_out, _ = _next_ceiling(picture_chars=picture_chars, facts_chars=[NEXT_FACTS_GUESS] * count, checks=checks_size)
        most = ledger.dollars_for(ledger.Usage(1, tokens_in, tokens_out), call_price(root, consent, model))
        return f"{figures_words(None, most)} · {budget_words(root, consent, most)}"
    except Exception:
        return ""


def step_facts(
    root: Path,
    snapshot: Snapshot | None,
    inputs: Inputs | None,
    report: Report | None,
    *,
    behind: bool,
    checked_walk: Sequence[str] = (),
    checked_at: datetime | None = None,
) -> StepFacts | None:
    """What Home's *Next step* row needs beyond the session's own facts
    (`views.next_step`), read by code on the window's worker: the files
    changed since this session's check and since the agents last looked,
    and the price words of the row that will show -- the agents' and `samt
    next`'s figures are counted only when theirs is the row, since the
    first of `next_step`'s rules that applies wins. Display only; never
    raises (None)."""
    try:
        snapshot = snapshot if snapshot is not None else take(root)
        listing = [entry.path for entry in snapshot.files]
        since_check = changed_since_check(root, listing, checked_walk, checked_at) if checked_at is not None else 0
        clock = checked_at.strftime("%H:%M") if checked_at is not None else ""
        latest = findings.latest(root)
        agents_since: int | None = None
        agents_at = ""
        if latest is not None:
            moment = screen.moment(latest.at)
            agents_at = moment[11:] if moment[:10] == datetime.now().strftime("%Y-%m-%d") else moment
            if latest.looked:
                agents_since = changed_since_stamps(root, snapshot, latest.looked, latest.at)
        agents_cost = next_cost = ""
        earlier = behind or report is None or since_check > 0 or inputs is None
        unbuilt = False
        if not earlier:
            consent = load_trust(root)[0]
            unbuilt = latest is None and report_module.criteria_counts(report)[0] == 0 and nothing_built(root, snapshot)
            if (latest is None or agents_since is None or agents_since > 0) and not unbuilt:
                agents_cost = agents_figures(root, consent, inputs, snapshot)
            else:
                named = next_candidates(root, inputs, report)
                if named:
                    next_cost = next_figure(root, consent, inputs, snapshot, report, len(named))
        return StepFacts(
            since_check=since_check,
            checked_at=clock,
            agents_since=agents_since,
            agents_at=agents_at,
            agents_cost=agents_cost,
            next_cost=next_cost,
            unbuilt=unbuilt,
        )
    except Exception:
        return None


def agents_summary(root: Path) -> HomeAgents | None:
    """The newest stored result of `samt agents` for the window's Home: its
    moment and standing in `findings.window_lines`' words, and each kept
    finding, drift first (`agents.shown_order`), where it is on the goal now
    with the older-goal note `findings.current` gives. The same store read as
    `agents_lines`, structured for "Needs you"; never raises."""
    try:
        latest = findings.latest(root)
        if latest is None:
            return None
        try:
            inputs: Inputs | None = load(root)
        except LoaderError:
            inputs = None
        opinions: list[Opinion] = []
        # `shown_order` sorts by the kind alone, which a stored finding carries.
        for stored in agents_module.shown_order(latest.findings):  # type: ignore[arg-type]
            where, note = findings.current(stored, inputs) if inputs is not None else (stored.where, None)
            opinions.append(Opinion(stored.kind, where or stored.where, stored.concern, note))
        return HomeAgents(screen.moment(latest.at), findings.standing_words(latest), tuple(opinions), at=latest.at)
    except Exception:
        return None


def on_record(root: Path) -> tuple[str, str] | None:
    """The newest history entry for the window's Home before this session's
    first check: its moment and `report.summary_line` of its report. Display,
    never an input (the history boundary); here so `watch.py` does not open
    the history. Never raises."""
    try:
        entries, _ = history.read(root, last=1)
        if not entries:
            return None
        return screen.moment(entries[-1].at), report_module.summary_line(entries[-1].report)
    except Exception:
        return None


def next_named(root: Path, inputs: Inputs | None, report: Report | None) -> int:
    """How many instructions `samt next` could write now (`next_candidates`).
    A count for the window's Home, never a verdict; never raises."""
    return len(next_candidates(root, inputs, report))


def next_candidates(root: Path, inputs: Inputs | None, report: Report | None) -> tuple[Named, ...]:
    """The instructions `samt next` could write now, by its own rules, each
    its fact's kind and phase, read from the candidate (item 11 of
    the plan), and the words its `[1 of N]` title
    names it with (`a Done line the disk disproves, 2.1`):
    the candidates from `report` -- the session's, else the newest recorded
    one, as `samt next` estimates before it runs the checks -- and the
    newest complete stored run of `samt agents`, less the ones already
    pending or deleted in the store. For the window's Home and Next panes,
    never a verdict; never raises."""
    try:
        if inputs is None:
            return ()
        if report is None:
            entries, _ = history.read(root, last=1)
            report = entries[-1].report if entries else None
        stored, _ = instructions_module.read(root)
        newest = findings.newest(root)
        result = newest[1] if newest is not None and newest[1].complete else None
        found, _ = instructions_module.candidates(
            inputs, report, report_at=instructions_module.now_at(), result=result, warning=None, pair=None
        )
        known = {each.id for _, each in stored if each.state in ("pending", "deleted")}
        return tuple(
            Named(
                kind=candidate.fact.kind,
                phase=candidate.fact.phase,
                words=f"{instructions_module.screen_kind(candidate.fact.kind)}, {candidate.fact.where}",
            )
            for candidate in found
            if candidate.id not in known
        )
    except Exception:
        return ()


def next_store(root: Path) -> NextStore:
    """`samt next`'s store read back for the window's Next pane, as `samt
    next` reads it before it proposes (`instructions.read`): each
    instruction's state, where it is, its kind in the screen's words, and
    its moments; the notes for files skipped. Display: nothing in the
    pipeline reads it, and it writes nothing -- not even the `reported`
    flag, which is `samt next`'s to set when it has said a delivery. Here so
    `watch.py` opens no store; never raises."""
    try:
        entries, notes = instructions_module.read(root)
        kept = tuple(
            KeptInstruction(
                state=each.state,
                where=each.where,
                kind=instructions_module.screen_kind(each.kind),
                at=screen.moment(each.at),
                changed=screen.moment(each.changed_at) if each.changed_at else None,
                reason=each.reason,
            )
            for _, each in entries
        )
        return NextStore(kept, tuple(notes))
    except Exception as exc:
        return NextStore((), (f"the instructions could not be read: {exc!r}",))


@agents_app.command()
def agents_command(
    root: RootArgument = Path("."),
    run_tests: RunTestsOption = False,
    timeout: TimeoutOption = None,
    judge_model: Annotated[
        str | None,
        typer.Option("--judge-model", metavar="ID", help="A different model for the judge; by default the specialists' own."),
    ] = None,
    judge_provider: Annotated[
        str | None,
        typer.Option(
            "--judge-provider",
            metavar="PROVIDER",
            help="The judge's provider when it is not the one the specialists use; needs --judge-model.",
        ),
    ] = None,
    no_git: Annotated[
        bool,
        typer.Option("--no-git", help="Send nothing of .git: no commit subjects to the specialists."),
    ] = False,
    details: DetailsOption = False,
) -> None:
    """Three specialists and a judge read the project for what no check can reach -- opinions only.

    Conformance asks whether the code does what each criterion and its Done
    line say; Tests whether the tests the goal's commands run test anything;
    Scope whether work pulls the project away from its goal or its
    principles (the `- ` bullets before the goal's first phase) and whether
    goal went untouched. A judge, shown the report of the checks and every
    finding with the lines around its citation, may only keep or drop; code
    drops what a check settled. Every finding is an observation -- a model's
    opinion, printed on stderr apart from the report -- and no verdict, tag,
    count or exit code depends on one.

    The run: the checks first, as `samt check` would with the project's setup
    answers (said in one line; the report on stdout with --details, and
    recorded in .samt/history/ always), then the three specialists one
    after another, each up to 5 model calls and 20 file reads within 120 kB
    and 120 seconds, then the judge under a fourth budget. On the first run
    the baseline is taken and kept outside the project with samt's
    settings; later runs show the
    specialists the diff since it and, on a repository, the subjects of
    what moved HEAD. Before anything is spent the screen says what will
    happen, the models, what is sent and the cost, and asks. File text
    leaves this machine, and can include secrets written into source code.
    Needs a terminal.

    Exit codes: 0 once the question was answered (yes or no), whatever the
    agents found or failed at. 2 refused before anything was spent. The
    exit code of the checks themselves is `samt check`'s to give.
    """
    _utf8(sys.stdout)
    _utf8(sys.stderr)
    agents_body(
        root,
        run_tests=run_tests,
        timeout=timeout,
        judge_model=judge_model,
        judge_provider=judge_provider,
        no_git=no_git,
        details=details,
        talk=at_terminal(),
    )


def agents_body(
    root: Path,
    *,
    run_tests: bool,
    timeout: float | None,
    judge_model: str | None,
    judge_provider: str | None,
    no_git: bool,
    details: bool,
    talk: Talk,
    checked: Callable[[Run], None] | None = None,
    stored: Callable[[str], None] | None = None,
) -> None:
    """`samt agents`' body: the command line runs it with the terminal's
    `Talk`; the window's Agents pane with a pane's, and `checked`, which is
    handed the checks' run once it is recorded, so the window's Phases pane
    takes its report as after its own check, and `stored`, which is handed
    the result's instant once it is stored, so the pane knows the newest
    stored result is this run's (item 8 of the plan).
    Nothing else differs."""
    _, env_problem = apply_env_file(root)
    if env_problem:
        talk.say(f"samt: warning: {env_problem}", file=sys.stderr)
    consent, run_tests = consent_for(root, run_tests, say=talk.say)
    timeout = timeout_for(consent, timeout)
    # Refusals before anything is spent, cheapest first.
    if not talk.tty:
        talk.say(f"samt: {AGENTS_NEEDS_TERMINAL}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)
    if consent.paused:
        talk.say(f"samt: {screen.said('paused')}", file=sys.stderr)  # the window's place for resume
        raise typer.Exit(code=EXIT_NO_REPORT)
    try:
        inputs = load(root)
    except LoaderError as exc:
        talk.say(f"samt: {exc}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT) from None
    selection = selected(root)
    if selection.problem:
        talk.say(f"samt: {selection.problem}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)
    # The model before the key, as `samt .` orders them (`_resolved`).
    found = resolution(None, root)
    model = found.model
    if model == UNNAMED:
        talk.say(f"samt: {no_model(found, selection, root)}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)
    if not has_key():
        talk.say(f"samt: {missing_key(selection, root=root)}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)
    where = destination(root)
    try:
        judging = judge_wire(root, consent, judge_model, judge_provider, specialists=model)
    except ProposerError as exc:
        talk.say(f"samt: {exc}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT) from None
    # No judge typed: the judge that cleared with these specialists when one
    # is measured and its key is here, else the same model with one line
    # saying what that means. Never a refusal (decided 2026-10-18).
    own_line: str | None = None
    if judge_model is None and judge_provider is None:
        judging, own_line = default_judge(root, consent, where, judging, specialists=model)

    try:
        snapshot = with_ignores(root, take(root))
    except SnapshotError as exc:
        talk.say(f"samt: {exc}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT) from None
    listed = [entry.path for entry in snapshot.files]
    commit = history.head(root)
    # The baseline: read, or taken now -- the first run has no change to show.
    found_baseline, note = baseline.read(root)
    if note:
        talk.warn(note)
    taken = None
    if found_baseline is None:
        try:
            taken = baseline.take(root, snapshot, commit=commit)
        except baseline.BaselineError as exc:
            talk.say(f"samt: {exc}", file=sys.stderr)
            raise typer.Exit(code=EXIT_NO_REPORT) from None
        found_baseline = taken.baseline
    changes = None if taken is not None else baseline.diff(root, snapshot, found_baseline)
    log = None if no_git else agents_module.git_log(root, found_baseline.commit)
    # The goal precheck, no model: scope may be taken out of the run here --
    # never while the goal has principles and something changed since the baseline.
    excluded = agents_module.scope_excluded(inputs, changes.paths if changes is not None else ())
    roles = [role for role in agents_module.ROLES if not (role == "scope" and excluded)]

    # The screen: the four items, the lines beneath them, then the question
    # (docs/boundaries/screens.md, rules 1 and 3; step 6 of the plan).
    calls = agents_module.DEFAULT.calls * (len(roles) + 1)
    checks_model = needs_a_model(root, inputs, run_tests=run_tests, listed=listed, truncated=snapshot.truncated)
    checks_words = ("1 model call" if checks_model else "no model call") + (
        ", the goal's test commands run" if run_tests else ", no test command: pass --run-tests"
    )
    checks_words += _probes_words(probes_ahead(inputs, run_tests))
    log_text = agents_module.git_text(log, found_baseline.commit) if log is not None else ""
    cost, cost_details, (_, most) = agents_cost_item(root, consent, inputs, snapshot, changes, log, roles=roles, model=model, selection=selection, judging=judging, where=where, run_tests=run_tests, checks_model=checks_model)

    def opening(full: bool) -> screen.Screen:
        # The screen as it is said, and as `--details` says it (`Talk.either`).
        named, notes = model_item(root, consent, model, measured=False, details=full)
        if judging.destination == where:
            named += "; judge the same model" + (f"; {JUDGE_OWN_AHEAD}" if own_line else "")
        else:
            same_row = judging.destination.provider.lower() == where.provider.lower() and judging.destination.base_url == where.base_url
            there = "there" if same_row else f"on {judging.selection.provider.label} ({judging.selection.base_url or 'no base URL'})"
            named += f"; judge {judging.model} {there}" + (f", {JUDGE_CHOSEN}" if judging.chosen else "")
        body: list[str] = [*notes, *_unasked(snapshot)]
        if taken is not None:
            body.append(baseline.taken_line(taken))
        if excluded:
            body.append(f"scope does not run: {excluded}")
        if full:
            files = f"{len(listed)} file{'s' if len(listed) != 1 else ''} listed"
            if snapshot.truncated and snapshot.notes:
                files += f" ({'; '.join(snapshot.notes)})"
            if changes is not None:
                files += f"; {baseline.changed_words(changes)}"
            body.extend([files, *cost_details])
        return screen.Screen(
            agents_module.title(roles),
            items=(
                screen.Item(
                    "Does",
                    agents_module.does_words(
                        roles,
                        calls=calls + (1 if checks_model else 0),
                        checks=checks_words,
                        principles=len(inputs.principles),
                        first_run=taken is not None,
                    ),
                ),
                screen.Item("Model", named),
                screen.Item(
                    "Sent",
                    agents_module.sent_words(
                        agents_module.DEFAULT.bytes * (calls // agents_module.DEFAULT.calls),
                        changed=baseline.changed_words(changes) if changes is not None and changes.files else None,
                        log=log,
                        log_bytes=len(log_text.encode("utf-8")),
                        since=found_baseline.commit,
                        off=no_git,
                    ),
                ),
                screen.Item("Cost", cost),
            ),
            body=tuple(body),
        )
    try:
        permit_call(root, consent, ask=talk.ask, say=talk.say)
    except Held as exc:
        talk.say(f"samt: no model call: {exc}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT) from None
    talk.either(details, opening(False).render(), opening(True).render(), file=sys.stderr, flush=True)
    # One question covers both destinations when the judge is on another row.
    question = f"Send this to {selection.label}? [y/N] "
    if judging.own and judging.selection.label != selection.label:
        question = f"Send this to {selection.label}, and the judge's calls to {judging.selection.label}? [y/N] "
    # Within today's budget the question is skipped and one line says so
    # (item 3 of the plan). The judge is covered when it is
    # the specialists' model, or the one code chose on the same row and key
    # because its pair cleared; a judge typed elsewhere keeps the question.
    covered = judging.destination == where or (judging.chosen and not judging.own)
    if budgeted(root, consent, most, talk.say, others=covered and talk.budget):
        answer = "y"
    else:
        try:
            answer = talk.ask(question).strip().lower()
        except EOFError:
            answer = ""
    if answer not in ("y", "yes"):
        talk.say(f"samt: {AGENTS_NOT_RUN}", file=sys.stderr)
        raise typer.Exit(code=EXIT_OK)

    # The checks, as samt . would run them: one line in the result, every problem
    # named, and the report on stdout under --details (decided 2026-10-21,
    # question 1); recorded in history either way.
    report: Report | None = None
    kept_record: Recorded | None = None
    record_lines: tuple[str, ...] = ()
    checks_why: str | None = None
    more: Callable[[str], None] = talk.more(details).tell
    try:
        completed = full_run(
            root, run_tests=run_tests, timeout=timeout, warn=talk.warn, tell=more, went=lambda words: talk.went(f"the checks, {words}")
        )
    except Held as exc:
        checks_why = str(exc)
    except (LoaderError, SnapshotError, ProposerError) as exc:
        checks_why = str(exc)
        if isinstance(exc, TimedOut):
            unanswered(root, consent, "propose", exc, say=talk.say)
    if checks_why is not None:
        checks_line = CHECKS_FAILED.format(why=checks_why)
    else:
        report = completed.report
        kept_record = recorded(root, completed, source="cli", run_tests=run_tests)
        record_lines = kept_record.lines()  # the judge's view reads the notices from these, as before
        if checked is not None:
            checked(completed)
        checks_line = report_module.summary_line(report)
        if details:
            talk.say(render_text(report, details=True), end="", flush=True)

    def written(problem: str | None) -> None:
        if problem:
            talk.warn(problem)

    def paid_for(role: str, wire_: JudgeWire | None) -> agents_module.Paid:
        name = wire_.model if wire_ is not None else model
        price = (
            ledger.typed(consent, wire_.wire.provider, wire_.model, wire_.wire.base_url) if wire_ is not None else typed_price(consent, model, root)
        )

        def paid(usage: dict[str, int] | None, cost: float | None, retries: int) -> None:
            if retries:
                talk.tell(retried_line(name, retries))
            written(
                ledger.append(
                    root,
                    ledger.call(root, "investigate", source="cli", retries=retries, model=name, tokens=usage, cost=cost, price=price, role=role),
                )
            )

        return paid

    def looked(result: deep_module.reads.Result) -> None:
        written(
            ledger.append(
                root,
                ledger.call(root, "read", source="cli", tool=result.tool, target=result.target, size=result.size, refused=result.refused),
            )
        )

    def permit_judge(number: int) -> str | None:
        return hold_reason(root, wire_=judging.wire) if judging.own else hold_reason(root)

    def timed_out(exc: TimedOut, judge_model_: str | None) -> None:
        unanswered(root, consent, "investigate", exc, model=judge_model_, say=talk.say)

    # Each round, under --details, as it happens. Without the flag the window
    # keeps a role's rounds beneath its line, said once the role ends.
    pending: list[str] = []

    def rounds(line: str) -> None:
        wrapped = screen.wrap(line.removeprefix("agents: "), indent=screen.INDENT * 3)
        if details:
            talk.lines(wrapped)
        else:
            pending.extend(wrapped)

    def unfold() -> None:
        if pending:
            talk.more(details).lines(list(pending))
            pending.clear()

    def finished(outcome: agents_module.Outcome) -> None:
        talk.lines(agents_module.role_line(outcome.role, agents_module.role_words(outcome)))
        unfold()
        if excluded and outcome.role == roles[-1]:
            talk.lines(agents_module.role_line("scope", "does not run on this goal (said above)"))

    # The agents: one line per role as each finishes (rule 4).
    talk.say("The agents", file=sys.stderr, flush=True)
    agented = run_agents(
        root,
        inputs,
        snapshot,
        report=report,
        record_lines=record_lines,
        checks_why=checks_why,
        found_baseline=found_baseline,
        changes=changes,
        log=log,
        roles=roles,
        model=model,
        judging=judging,
        client=None,
        judge_client=judging.client,
        permit=lambda number: hold_reason(root),
        permit_judge=permit_judge,
        paid_for=paid_for,
        looked=looked,
        tell=rounds,
        warn=talk.warn,
        timed_out=timed_out,
        finished=finished,
        went=talk.went,
    )
    outcomes, judgement, kept, ids = agented.outcomes, agented.judgement, agented.kept, agented.ids
    failed = agented.failed
    talk.lines(agents_module.role_line(agents_module.JUDGE, agents_module.judge_words(judgement, len(ids))))
    unfold()

    # The result, stored outside the repo, then said.
    dropped = agented.dropped
    result = agents_stored(root, agented, inputs, snapshot, where=where, judging=judging, commit=commit, log=log, checks_why=checks_why)
    written = True
    try:
        findings.write(root, result)
    except OSError as exc:
        written = False
        talk.warn(f"the agents' result could not be stored: {exc.strerror or exc}")
    if written and stored is not None:
        stored(result.at)
    delivered = written and bool(kept) and result.complete and agents_module.pair_standing(where, judging.destination) == measure_module.CLEARED
    withheld = sum(1 for path in listed if deep_module.reads.withheld(path) == deep_module.reads.CREDENTIALS)
    refused = sum(1 for state in found_baseline.files if state.why and not state.text and deep_module.reads.withheld(state.path) is None)
    opened = agents_module.opened_files(outcomes)

    def section(full: bool, beneath: bool = False) -> str:
        return "\n".join(
            agents_result(
                kept,
                judgement=judgement,
                judged=len(ids),
                failed=failed,
                code_dropped=sum(len(outcome.dropped) for outcome in outcomes) + len(agented.code_dropped),
                delivered=delivered,
                own_line=own_line,
                unread=agents_module.unread_words(listed, opened),
                drops=[agents_module.dropped_line(line) for line in dropped] if full else [],
                not_read=(
                    agents_module.unread_lines(
                        listed,
                        opened,
                        changes.paths if changes is not None else [],
                        notes=snapshot.notes,
                        withheld=withheld,
                        refused=refused,
                    )
                    if full
                    else []
                ),
                kept_record=kept_record,
                details=full,
                checks_line=checks_line,
                beneath=beneath,
            )
        )

    talk.either(details, section(False), section(True), kept=section(True, beneath=True), file=sys.stderr, flush=True)
    if report is not None and not details:
        # The report `--details` printed after the checks: in the window,
        # kept beneath the checks' one line, the result's last.
        talk.more(details).say(render_text(report, details=True), end="")
    raise typer.Exit(code=EXIT_OK)


def agents_stored(
    root: Path,
    agented: "AgentsOutcome",
    inputs: Inputs,
    snapshot: Snapshot,
    *,
    where: Destination,
    judging: JudgeWire,
    commit: str | None,
    log: agents_module.GitLog | None,
    checks_why: str | None,
) -> findings.Result:
    """The result of one run of the agents as the store keeps it: what
    `samt agents` and the stop hook's round both write."""
    failed = agented.failed
    judgement = agented.judgement
    return findings.Result(
        project=trust_key(root),
        at=findings.now_at(),
        commit=commit,
        specialists=where,
        judge=judging.destination,
        complete=not failed and judgement.failed is None and checks_why is None,
        failed=failed,
        judge_failed=judgement.failed,
        unchecked=judgement.unchecked,
        git_sent=log is not None and bool(log.entries),
        dropped=len(agented.dropped),
        findings=tuple(findings.stored(each, inputs) for each in agented.kept),
        looked=walked_stamps(root, snapshot),
    )


def agents_prices(
    root: Path, consent: Consent, *, model: str, selection: Selection, judging: JudgeWire, where: Destination
) -> tuple[Price | None, str, Price | None, str]:
    """The price the agents' calls are counted at before they are sent, and
    where it is from: the specialists' (the typed price, else the one the
    provider lists now), then the judge's -- the same when it is the same
    destination, else its own, by the same rule."""
    price = typed_price(consent, model, root)
    source = "the price you typed"
    if price is None:
        price = listed_price(model, selection.provider)
        source = f"the price {selection.provider.name} lists now"
    if judging.destination == where:
        return price, source, price, source
    judge_price = ledger.typed(consent, judging.wire.provider, judging.model, judging.wire.base_url)
    judge_source = "the price you typed"
    if judge_price is None:
        judge_price = listed_price(judging.model, judging.selection.provider, judging.client)
        judge_source = f"the price {judging.selection.provider.name} lists now for {judging.model}"
    return price, source, judge_price, judge_source


def agents_first_calls(
    inputs: Inputs,
    snapshot: Snapshot,
    changes: baseline.Changes | None,
    log: agents_module.GitLog | None,
    *,
    roles: Sequence[str],
    price: Price | None,
    judge_price: Price | None,
) -> float | None:
    """The most the first call of every role can cost, together, in dollars
    -- what admits a round's agents run (the closed loop binds the budget
    per call, `loop_agents`): each specialist's opening as code writes it,
    with its tool's schema, and the judge's at its per-call ceiling (its
    opening carries the findings and its context, within the byte budget),
    each output at its cap. None with no price for a side."""
    if price is None or judge_price is None:
        return None
    shared = _agent_shared(inputs, snapshot, None, changes, log, attributed=[], candidates=[])
    tokens = 0
    for role in roles:
        schema = agents_module.tool_schema(role, principles=shared.principles if role == "scope" else 0, looking=True)
        chars = len(agents_module.SPECIALIST + agents_module.ROLE_TEXT[role]) + len(agents_module.opening(role, shared, "")) + len(json.dumps(schema))
        tokens += measure_module.tokens_of(chars)
    specialists = ledger.dollars_for(ledger.Usage(1, tokens, len(roles) * agents_module.MAX_TOKENS), price)
    judge_chars = len(agents_module.JUDGE_SYSTEM) + len(shared.scope_goal) + len(shared.done) + len(shared.listing)
    judge_in = measure_module.tokens_of(judge_chars) + measure_module.tokens_of(deep_module.DEFAULT.bytes)
    judge = ledger.dollars_for(ledger.Usage(1, judge_in, agents_module.MAX_TOKENS), judge_price)
    if specialists is None or judge is None:
        return None
    return specialists + judge


def agents_cost_item(
    root: Path,
    consent: Consent,
    inputs: Inputs,
    snapshot: Snapshot,
    changes: baseline.Changes | None,
    log: agents_module.GitLog | None,
    *,
    roles: Sequence[str],
    model: str,
    selection: Selection,
    judging: JudgeWire,
    where: Destination,
    run_tests: bool,
    checks_model: bool,
) -> tuple[str, tuple[str, ...], tuple[float | None, float | None]]:
    """`samt agents`' `Cost:` item, for `--details` how it was counted, and
    its two figures in dollars, typical and most (None with no price): the
    budget holds the most, Home's *Next step* row says both.
    The figures (2026-10-18; arranged as the item on 2026-10-24): typically
    what the recorded agents runs shipped with samt spent on one project,
    at most the ceiling over this project -- the words code puts in each
    opening plus the byte budget of project text per call, every output at
    its cap, as `samt measure` counts its own -- each side at the typed
    price, else the one its provider lists now; the judge's calls at their
    own when it is another model or row. Then which source prices the
    calls, the judge's too when it is on another row, and today's spend."""
    shared = _agent_shared(inputs, snapshot, None, changes, log, attributed=[], candidates=[])
    fixed = {role: len(agents_module.SPECIALIST + agents_module.ROLE_TEXT[role]) + len(agents_module.opening(role, shared, "")) for role in roles}
    judge_fixed = len(agents_module.JUDGE_SYSTEM) + len(shared.scope_goal) + len(shared.done) + len(shared.listing)
    checks_sizes: dict[str, tuple[int, int]] = {}
    if checks_model:
        request = build_request(render(snapshot), inputs, model, run_tests=run_tests)
        checks_sizes["project"] = (len(json.dumps(request)), request["max_tokens"])
    s_in, s_out, s_caps = measure_module.agents_tokens(
        {"project": fixed}, checks_sizes, budget_bytes=deep_module.DEFAULT.bytes, calls=deep_module.DEFAULT.calls, cap=proposer_module.MAX_TOKENS
    )
    j_in, j_out, j_caps = measure_module.agents_tokens(
        {"project": {agents_module.JUDGE: judge_fixed}}, {}, budget_bytes=deep_module.DEFAULT.bytes, calls=deep_module.DEFAULT.calls, cap=proposer_module.MAX_TOKENS
    )
    specialists = measure_module.Ceiling(deep_module.DEFAULT.calls * len(roles) + len(checks_sizes), s_in, s_out, tuple(s_caps))
    judge = measure_module.Ceiling(deep_module.DEFAULT.calls, j_in, j_out, tuple(j_caps))
    price, source, judge_price, judge_source = agents_prices(root, consent, model=model, selection=selection, judging=judging, where=where)
    judge_apart = judging.destination != where
    typical, most = measure_module.agents_cost(price=price, specialists=specialists, judge=judge, judge_price=judge_price)
    priced = ledger.price_words(wire(root), consent)
    if priced.startswith("unpriced"):
        priced += ", so no limit counts it"
    elif typical is None and (price is None or judge_price is None):
        priced += " (no listed price to estimate with)"
    if judging.own:
        theirs = ledger.price_words(judging.wire, consent)
        priced += f"; the judge's calls {theirs}" + (", a typed run goes" if theirs.startswith("unpriced") else "")
    day = ledger.today(root)
    line = screen.cost_line(
        priced=priced,
        spent=day.spent,
        limit=consent.daily_limit_usd,
        typical=typical,
        most=most,
        unpriced=f"{day.unknown} unpriced{ledger.unpriced_words(day)}" if day.unknown else "",
    )
    counted = measure_module.agents_cost_details(
        price=price,
        source=source,
        specialists=specialists,
        judge=judge,
        judge_price=judge_price,
        judge_source=judge_source,
        judge_apart=judge_apart,
    )
    return line, counted, (typical, most)


def agents_result(
    kept: Sequence[Finding],
    *,
    judgement: agents_module.Judgement,
    judged: int,
    failed: Mapping[str, str],
    code_dropped: int,
    delivered: bool,
    own_line: str | None,
    unread: str,
    drops: Sequence[str],
    not_read: Sequence[str],
    kept_record: "Recorded | None",
    details: bool,
    checks_line: str,
    beneath: bool = False,
) -> tuple[str, ...]:
    """`samt agents`' result section, the last thing on stderr (rule 2 of
    docs/boundaries/screens.md): the findings first, a drift before the
    rest (`agents.shown_order`), each with its cited line; that they are
    opinions; whether they reach the coding agent; how
    many were dropped and how many files no agent read (`drops` and
    `not_read`, under `--details`, name them -- after both counts, or with
    `beneath`, as the window keeps them, each beneath its own); the notices
    and the ledger's lines; where the checks were recorded (the record of
    work's lines before it under `--details`, beneath it with `beneath`);
    and last the checks in one line, every problem named -- the one place
    it is said (decided 2026-10-25: once is enough). Until 2026-10-24 the
    findings came under a header that said "nothing above depends on them",
    after the report and before the unread block and the drops, each drop
    a warning."""
    lines = ["Result"]
    for finding in agents_module.shown_order(kept):
        lines.extend(agents_module.result_lines(finding))
    sentences: list[str] = []
    if failed:
        sentences.append(f"This result is incomplete: the {' and the '.join(failed)} agent{'s' if len(failed) > 1 else ''} failed.")
    if judgement.failed is not None:
        if judgement.unchecked == 1:
            sentences.append("The judge failed, so the finding it was to check is not shown.")
        else:
            sentences.append(f"The judge failed, so none of the {judgement.unchecked} findings it was to check is shown.")
    elif kept:
        sentences.append(agents_module.opinion_words(len(kept)))
    elif not judged and code_dropped:
        sentences.append("No findings: code dropped every one the agents raised.")
    elif not judged:
        sentences.append("No findings: no agent raised one.")
    else:
        sentences.append("No findings: the judge and code dropped every one the agents raised.")
    if delivered:
        sentences.append(DELIVERY_AHEAD.format(they="It" if len(kept) == 1 else "They"))
    if own_line:
        sentences.append(own_line)
    dropped = agents_module.dropped_words(len(judgement.dropped), code_dropped)
    sentences.extend([dropped] if dropped else [])
    if beneath:
        sentences.extend(drops)
    sentences.append(unread)
    sentences.extend(not_read if beneath else [*drops, *not_read])
    if kept_record is not None:
        sentences.extend(_recorded_sentences(kept_record, details=details, beneath=beneath))
    sentences.append(checks_line)
    for line in sentences:
        hanging = len(screen.INDENT) + len(NOTICE) if line.startswith(NOTICE) else len(screen.INDENT)
        lines.extend(screen.wrap(line, indent=" " * hanging, first=screen.INDENT))
    return tuple(lines)


def _recorded_sentences(kept_record: "Recorded", *, details: bool, beneath: bool = False) -> list[str]:
    """A result section's record lines: the notices, the ledger's lines,
    then where the checks were recorded -- the record of work's lines before
    it under `--details`, or, with `beneath`, as the window keeps them,
    beneath it."""
    work = list(kept_record.work) if details else []
    if beneath:
        return [*kept_record.notices, *kept_record.spent, *kept_record.recorded_lines(), *work]
    return [*kept_record.notices, *kept_record.spent, *work, *kept_record.recorded_lines()]


@dataclass(frozen=True)
class AgentsOutcome:
    """What one run of the four roles came to, for `samt agents` to store and
    say and for `samt measure --layer agents` to score: each specialist's
    outcome, the judge's, what code's drops left, and the facts and shared
    view the run was built on."""

    roles: tuple[str, ...]
    outcomes: tuple[agents_module.Outcome, ...]
    judgement: agents_module.Judgement
    kept: tuple[Finding, ...]
    """Approved: kept by the judge and left by code's drops, in the specialists' order."""

    code_dropped: tuple[str, ...]
    facts: agents_module.Facts
    shared: agents_module.Shared
    ids: dict[str, Finding]
    """The gated findings as the judge was given them, numbered by code."""

    cut: str | None = None
    """The role whose conversation a refused call cut short (`run_agents`'
    `afford`), or None."""

    not_run: tuple[str, ...] = ()
    """The roles, the judge included, that never started because a call was
    refused before them -- or whose first call was the one refused."""

    @property
    def failed(self) -> dict[str, str]:
        return {outcome.role: outcome.failed for outcome in self.outcomes if outcome.failed}

    @property
    def dropped(self) -> list[str]:
        """Every warning line: the gate's, the judge's, then code's."""
        return [*(line for outcome in self.outcomes for line in outcome.dropped), *self.judgement.dropped, *self.code_dropped]

    @property
    def gated(self) -> dict[str, list[Finding]]:
        """role -> the findings the gate kept, before the judge."""
        return {outcome.role: list(outcome.findings) for outcome in self.outcomes}

    @property
    def calls(self) -> int:
        return sum(outcome.calls for outcome in self.outcomes) + self.judgement.calls

    @property
    def cost(self) -> float | None:
        costs = [*(outcome.cost for outcome in self.outcomes if outcome.calls), *([self.judgement.cost] if self.judgement.calls else [])]
        return sum(c for c in costs if c is not None) if costs and all(c is not None for c in costs) else None


def run_agents(
    root: Path,
    inputs: Inputs,
    snapshot: Snapshot,
    *,
    report: Report | None,
    record_lines: Sequence[str],
    checks_why: str | None,
    found_baseline: baseline.Baseline,
    changes: baseline.Changes | None,
    log: agents_module.GitLog | None,
    roles: Sequence[str],
    model: str,
    judging: JudgeWire,
    client: Any,
    judge_client: Any,
    permit: agents_module.Permit,
    permit_judge: agents_module.Permit,
    paid_for: Callable[[str, JudgeWire | None], agents_module.Paid],
    looked: agents_module.Looked,
    tell: Callable[[str], None],
    warn: Callable[[str], None],
    timed_out: Callable[[TimedOut, str | None], None],
    finished: Callable[[agents_module.Outcome], None] | None = None,
    went: Callable[[str], None] = lambda words: None,
    afford: Callable[[str, Mapping[str, Any]], str | None] | None = None,
) -> AgentsOutcome:
    """The three specialists one after another, the gate, the judge and code's
    drops -- the one body `samt agents` and `samt measure --layer agents`
    share, after the checks have run (or failed, `checks_why`) and been
    recorded, so the record of work holds this run's stamps and the
    `untouched` candidates can be read. `client` is the specialists' (None:
    `complete` builds its own), `judge_client` the judge's; `paid_for(role,
    judging-or-None)` gives each role's ledger hook; `timed_out` is told of a
    first call no attempt answered, with the judge's model when it was its.
    `finished` is handed each specialist's outcome as it ends, for `samt
    agents`' line per role; without it (`samt measure`) `tell` is given the
    lines it always was. `went` is told where the run is -- `conformance, 1
    of 3, round 2`, `the judge` -- for the window's status row; display only.
    `afford(role, request)` is asked before each call is sent, `judge` for
    the judge's (the closed loop's per-call budget): once it refuses one,
    that call is not sent and nothing after it runs -- the roles not
    started and the judge are `AgentsOutcome.not_run`, the role it cut
    short `cut`, each failed with the refusal's words."""
    runs, note = baseline.record(root)
    if note:
        warn(note)
    candidates = (
        baseline.untouched(found_baseline, runs, inputs.phases, changes.paths, casefold=casefolds(root))
        if changes is not None
        else []
    )
    attributed = [path for run in runs[-1:] for line in run.criteria for path in line.stamps]
    facts = _agent_facts(inputs, snapshot, report, changed=changes.paths if changes is not None else [], candidates=candidates)
    shared = _agent_shared(inputs, snapshot, report, changes, log, attributed=attributed, candidates=candidates)

    # The three specialists, one after another; none sees another's conversation.
    outcomes: list[agents_module.Outcome] = []
    refused: list[str] = []
    cut: str | None = None
    not_run: list[str] = []

    def afforded(role: str) -> agents_module.Afford:
        def ask(request: Mapping[str, Any]) -> str | None:
            why = afford(role, request) if afford is not None else None
            if why is not None:
                refused.append(why)
            return why

        return ask

    for number, role in enumerate(roles, start=1):
        if refused:
            not_run.append(role)
            outcomes.append(agents_module.Outcome(role=role, failed=f"not run: {refused[0]}"))
            continue
        where = f"{role}, {number} of {len(roles)}"
        went(where)
        paid = paid_for(role, None)
        calls = 0

        def counted(*args: Any, paid: Any = paid, where: str = where, **kwargs: Any) -> Any:
            # After each of the role's calls, the round that follows.
            nonlocal calls
            calls += 1
            went(f"{where}, round {calls + 1}")
            return paid(*args, **kwargs)

        try:
            outcome = agents_module.specialist(
                role,
                root,
                snapshot,
                shared,
                facts,
                model=model,
                client=client,
                permit=permit,
                afford=afforded(role),
                paid=counted,
                looked=looked,
                tell=tell,
            )
        except ProposerError as exc:
            if isinstance(exc, TimedOut):
                timed_out(exc, None)
            outcome = agents_module.Outcome(role=role, failed=str(exc))
        if refused:
            if outcome.calls:
                cut = role
            else:
                not_run.append(role)
                outcome = agents_module.Outcome(role=role, failed=f"not run: {refused[0]}")
        outcomes.append(outcome)
        if finished is not None:
            finished(outcome)
        elif outcome.failed:
            tell(agents_module.failed_line(role, outcome.failed))
        else:
            tell(f"agents: {role}: {len(outcome.findings)} finding{'s' if len(outcome.findings) != 1 else ''} kept by code, {len(outcome.dropped)} dropped")

    # The judge, then code's drops.
    gated = [finding for outcome in outcomes for finding in outcome.findings]
    ids = agents_module.numbered(gated)
    if refused:
        not_run.append(agents_module.JUDGE)
        judgement = agents_module.Judgement(failed=f"not run: {refused[0]}", unchecked=len(ids))
        return AgentsOutcome(
            roles=tuple(roles), outcomes=tuple(outcomes), judgement=judgement, kept=(),
            code_dropped=(), facts=facts, shared=shared, ids=ids, cut=cut, not_run=tuple(not_run),
        )
    went("the judge")
    try:
        judgement = agents_module.judge(
            root,
            snapshot,
            ids,
            view=_judge_view(report, record_lines, checks_why),
            goal=shared.scope_goal,
            done=shared.done,
            model=judging.model,
            client=judge_client,
            provider=judging.selection.provider if judging.own else None,
            selection=judging.selection if judging.own else None,
            permit=permit_judge,
            afford=afforded(agents_module.JUDGE),
            paid=paid_for("judge", judging),
            looked=looked,
            tell=tell,
        )
    except ProposerError as exc:
        if isinstance(exc, TimedOut):
            timed_out(exc, judging.model)
        judgement = agents_module.Judgement(failed=str(exc), unchecked=len(ids))
    kept, code_dropped = agents_module.drops(judgement.kept, facts)
    if refused and judgement.calls:
        cut = agents_module.JUDGE
    elif refused:
        not_run.append(agents_module.JUDGE)
        judgement = agents_module.Judgement(failed=f"not run: {refused[0]}", unchecked=len(ids))
    return AgentsOutcome(
        roles=tuple(roles),
        outcomes=tuple(outcomes),
        judgement=judgement,
        kept=tuple(kept),
        code_dropped=tuple(code_dropped),
        facts=facts,
        shared=shared,
        ids=ids,
        cut=cut,
        not_run=tuple(not_run),
    )


# --- the agents layer of samt measure -----------------------------------------------------


def agents_copy(name: str) -> Path:
    """A copy of the agents golden `name` with its past, for the measure and
    for the bar test: the before tree copied under a fresh holder of Samt's
    (`replica.PREFIX`), the baseline taken from it as `samt agents` would,
    then the golden itself put in its place -- the same path, so the
    baseline is the copy's -- each given its reflog's `.git` files where the
    golden ships one (`measure.git_of`). Nothing is run in place. `agents_remove`
    takes the copy and its baseline and record away."""
    holder = Path(tempfile.mkdtemp(prefix=replica.PREFIX))
    root = holder / name
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc")
    shutil.copytree(measure_module.AGENT_BASELINES / name / measure_module.BEFORE, root, ignore=ignore)
    if name in measure_module.REFLOGS:
        _place_git(root, (measure_module.AGENT_BASELINES / name / measure_module.BEFORE_REFLOG).read_text(encoding="utf-8"))
    baseline.take(root, with_ignores(root, take(root)), commit=history.head(root))
    shutil.rmtree(root)
    shutil.copytree(measure_module.GOLDENS / name, root, ignore=ignore)
    if name in measure_module.REFLOGS:
        _place_git(root, (measure_module.AGENT_BASELINES / name / measure_module.REFLOG).read_text(encoding="utf-8"))
    return root


def _place_git(root: Path, reflog: str) -> None:
    for relative, text in measure_module.git_of(reflog).items():
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(text.encode("utf-8"))


def agents_remove(copy: Path) -> str | None:
    """Take away a copy `agents_copy` made, and the baseline and record of
    work the measure wrote for it beside trust.json: a measured copy leaves
    nothing in the config directory. Never raises; a note names what stayed."""
    for where in (baseline.directory(copy), baseline.record_directory(copy)):
        shutil.rmtree(where, ignore_errors=True)
    return replica.remove(copy)


@dataclass(frozen=True)
class AgentsMeasured:
    """One golden's agents run inside the measure: the checks' outcome, the
    four roles', and the role of each completion made, in order."""

    name: str
    outcome: AgentsOutcome
    report: Report | None
    checks_why: str | None
    checks_calls: int
    checks_cost: float | None
    roles: tuple[str, ...]
    """`checks`, then each specialist's name once per call, then `judge`: one
    per completion, the transcript's `roles`."""

    @property
    def approved(self) -> list[Finding]:
        return list(self.outcome.kept)

    @property
    def failed(self) -> str:
        """`checks: why; tests: why; judge: why`, or empty."""
        parts = [f"checks: {self.checks_why}"] if self.checks_why else []
        parts.extend(f"{role}: {why}" for role, why in self.outcome.failed.items())
        if self.outcome.judgement.failed:
            parts.append(f"judge: {self.outcome.judgement.failed}")
        return "; ".join(parts)

    @property
    def calls(self) -> int:
        return self.checks_calls + self.outcome.calls

    @property
    def cost(self) -> float | None:
        if self.checks_calls and self.checks_cost is None:
            return None
        rest = self.outcome.cost
        if self.outcome.calls and rest is None:
            return None
        return (self.checks_cost or 0.0) + (rest or 0.0)


def measure_agents(
    copy: Path,
    *,
    name: str,
    model: str,
    judging: JudgeWire,
    client: Any,
    judge_client: Any,
    run_tests: bool,
    timeout: int,
    permit: agents_module.Permit = lambda number: None,
    paid_for: Callable[[str, JudgeWire | None], agents_module.Paid] = lambda role, wire_: (lambda usage, cost, retries: None),
    paid_checks: Callable[[Any], None] = lambda completion: None,
    looked: agents_module.Looked = lambda result: None,
    tell: Callable[[str], None] = lambda line: None,
    timed_out: Callable[[TimedOut, str | None], None] = lambda exc, judge_model: None,
) -> AgentsMeasured:
    """One agents golden measured: on `copy` (`agents_copy`: the baseline
    taken from its before tree), the checks as `samt .` would run them with
    `client` -- their report recorded in the copy, which stamps the record of
    work -- then `run_agents`, with `--no-git` off: a golden that ships a
    reflog sends its subjects, as the plan's measure has it. `paid_checks` is
    told of the checks' completion the moment it is in hand. A checks reply
    that fits nothing is a measured outcome (`checks_why`); a first call that
    could not be made at all raises, the caller's refusal. Writes nothing
    into the config directory but the copy's own record of work."""
    inputs = load(copy)
    snapshot = with_ignores(copy, take(copy))
    found_baseline, note = baseline.read(copy)
    if found_baseline is None:
        raise replica.ReplicaError(note or f"the copy of {name} has no baseline")
    changes = baseline.diff(copy, snapshot, found_baseline)
    log = agents_module.git_log(copy, found_baseline.commit)
    excluded = agents_module.scope_excluded(inputs, changes.paths)
    roles = [role for role in agents_module.ROLES if not (role == "scope" and excluded)]
    report: Report | None = None
    record_lines: tuple[str, ...] = ()
    checks_why: str | None = None
    checks_calls = 0
    checks_cost: float | None = None
    seen_before = len(getattr(client, "seen", ()))
    try:
        # The checks go to the model the measure resolved (or the transcript
        # names), never to one read from the shell here: a replay sends
        # nothing and must refuse nothing.
        completed = full_run(copy, run_tests=run_tests, timeout=timeout, warn=lambda line: None, client=client, model=model)
    except ProposerError as exc:
        seen = getattr(client, "seen", None)
        if isinstance(exc, TimedOut):
            checks_calls = 1
            timed_out(exc, None)
        elif seen is None or len(seen) == seen_before:
            raise
        else:
            checks_calls = 1
            checks_cost = cost_of(seen[-1])
            paid_checks(seen[-1])
        checks_why = str(exc)
    else:
        report = completed.report
        if completed.proposed.model is not None:
            checks_calls = 1
            checks_cost = completed.proposed.cost
            seen = getattr(client, "seen", None)
            if seen is not None and len(seen) > seen_before:
                paid_checks(seen[-1])
        record_lines = record(copy, completed, source="cli", run_tests=run_tests)
    agented = run_agents(
        copy,
        inputs,
        snapshot,
        report=report,
        record_lines=record_lines,
        checks_why=checks_why,
        found_baseline=found_baseline,
        changes=changes,
        log=log,
        roles=roles,
        model=model,
        judging=judging,
        client=client,
        judge_client=judge_client,
        permit=permit,
        permit_judge=permit,
        paid_for=paid_for,
        looked=looked,
        tell=tell,
        warn=lambda line: None,
        timed_out=timed_out,
    )
    made = ["checks"] * checks_calls
    for outcome in agented.outcomes:
        made.extend([outcome.role] * outcome.calls)
    made.extend(["judge"] * agented.judgement.calls)
    return AgentsMeasured(
        name=name,
        outcome=agented,
        report=report,
        checks_why=checks_why,
        checks_calls=checks_calls,
        checks_cost=checks_cost,
        roles=tuple(made),
    )


# --- `samt lane`: one task's files, and the files changed off them --------------

lane_app = typer.Typer(add_completion=False, pretty_exceptions_show_locals=False)

LANE_OPENED = "from now, samt counts the files changed outside {files} (the lane of {key}); samt lane shows them"
LANE_CLOSED_BY = "the lane of {key} is closed; samt history keeps it"
LANE_NOT_OPENED = "no lane opened: {why}"
LANE_NEEDS_TERMINAL = (
    "samt lane {what} needs a person at a terminal: a coding agent that could move its own lane "
    "would have none (samt lane and samt lane --json read from anywhere)"
)
LANE_NONE = "no lane is open here; one opens on its own when you approve a samt next instruction"
LANE_OFF = "no lane is open here; samt setup turns on watching for drift, and then one opens on its own when you approve a samt next instruction"
LANE_FOLDER_FIRST = "the folder comes first: samt lane . {criterion}"
LANE_QUESTION = "Send the agent back, widen the lane, or ignore? Enter leaves it [b/w/i]: "
LANE_WIDENED = "the lane now also covers {files}"
LANE_IGNORED = "ignored: {files} leave the count until they change again"
LANE_LEFT = "left as it is"
LANE_LEFT_OUT = "{count} more off the lane are not in this instruction, to keep it short; samt lane lists them"
LANE_LIMIT_SET = "the limit is now {limit} files off a lane; a lost test still tells you at once"
LANE_LIMIT_UNCONFIRMED = (
    "the limit is kept with setup's answers, and none is confirmed for this folder; "
    "samt setup at a terminal records them"
)
LANE_BACK_CANCELLED = "the instruction to return to the lane of {key} is cancelled; your coding agent will not get it"
LANE_NOT_MOVED = "the lane could not be moved ({why}); it is still {key}"
LANE_JSON_READS = "--json only reads; it takes no P.C, --widen, --close or --limit"


def lane_view(root: Path, inputs: Inputs, consent: Consent, *, snapshot: Snapshot | None = None) -> tuple[Path, lane_module.Lane, LaneView] | None:
    """The open lane, its file and what is off it now: a walk and digests, no
    model, no process. None where no lane is open."""
    found = lane_module.current(root)
    if found is None:
        return None
    path, lane_ = found
    walked = snapshot if snapshot is not None else take(root)
    view = lane_module.measure(
        root,
        lane_,
        walked,
        lane_module.digester(root, walked, lane_),
        inputs,
        limit=lane_module.limit_of(consent),
        casefold=casefolds(root),
    )
    return path, lane_, view


def lane_back_words(root: Path, view: LaneView) -> str | None:
    """What became of the instruction last sent back, when the newest decision
    is one: pending, or handed over and when. None otherwise: the choices."""
    if not view.decisions or view.decisions[-1].choice != "back":
        return None
    wanted = view.decisions[-1].instruction
    entries, _ = instructions_module.read(root)
    found = [each for _, each in entries if each.id == wanted and each.kind == "lane"]
    if not found:
        return None
    last = found[-1]
    if last.state == "pending":
        return lane_module.PENDING
    if last.state == "delivered":
        return lane_module.DELIVERED.format(at=screen.moment(last.changed_at or last.at))
    return None


def lane_alert(root: Path, view: LaneView, inputs: Inputs) -> list[str]:
    """The owner's alert for stderr, first line `samt: lane 2.1: ...`; empty
    when nothing calls for one. Its last line says when `samt lane` would
    offer to move the lane (`lane.belongs`, the offer's own function);
    nothing is asked here."""
    lines = lane_module.alert_lines(view, back=lane_back_words(root, view))
    if not lines:
        return []
    found = lane_module.current(root)
    if found is not None and found[1].since == view.since and found[1].goal_version == view.goal_version:
        to = lane_module.belongs(view, found[1], inputs, casefold=casefolds(root))
        if to is not None:
            lines.append(f"  {lane_module.CAN_MOVE.format(key=to.key)}")
    return [f"samt: {lines[0]}", *lines[1:]]


def with_lane(root: Path, run: Run, consent: Consent) -> Run:
    """`run` with the open lane on its report (`Report.lane`), after the
    verifier is done: display beside the verdicts, never one. Fail-open: a
    lane that cannot be read or measured leaves the run as it was."""
    try:
        found = lane_view(root, run.inputs, consent)
    except Exception:  # a count beside a finished report must never lose it
        return run
    if found is None:
        return run
    return replace(run, report=run.report.model_copy(update={"lane": found[2]}))


def open_lane(root: Path, consent: Consent, inputs: Inputs, instruction: instructions_module.Instruction, *, talk: Talk) -> None:
    """A `samt next` instruction just approved opens its lane, on a project
    that watches for drift: its criterion, its bounds, every listed file
    stamped now. Said in one line; a lane that cannot be opened is a line
    too, never a failed approval."""
    if not consent.lanes or instruction.kind in ("drift", "lane") or instruction.phase is None or instruction.criterion is None:
        return
    try:
        walked = take(root)
        opened = lane_module.build(
            root,
            inputs,
            walked,
            lane_module.digester(root, walked),
            phase=instruction.phase,
            criterion=instruction.criterion,
            files=instruction.bounds,
            origin="next",
            instruction=instruction.id,
            at=instruction.at,
        )
        _, closed = lane_module.write(root, opened)
    except (lane_module.LaneError, SnapshotError, OSError) as exc:
        talk.body(LANE_NOT_OPENED.format(why=getattr(exc, "strerror", None) or exc))
        return
    if closed is not None:
        talk.body(LANE_CLOSED_BY.format(key=closed.key))
    talk.body(LANE_OPENED.format(files=instructions_module.files_words(opened.files), key=opened.key))


@lane_app.command()
def lane_command(
    root: RootArgument = Path("."),
    criterion: Annotated[
        str | None,
        typer.Argument(
            metavar="P.C",
            help="Open a lane by hand on this criterion, by number as the report prints it (for example 2.1). Optional: a lane opens on its own when you approve a samt next instruction.",
        ),
    ] = None,
    paths: Annotated[
        list[str] | None,
        typer.Argument(metavar="[PATH]...", help="With P.C: the files and folders the task may change. Default: the ones the criterion names."),
    ] = None,
    widen: Annotated[
        list[str] | None,
        typer.Option("--widen", metavar="PATH", help="Add a file or folder to the open lane. Repeat for more."),
    ] = None,
    close_flag: Annotated[bool, typer.Option("--close", help="Close the open lane; samt history keeps it.")] = False,
    limit: Annotated[
        int | None,
        typer.Option("--limit", metavar="FILES", help="How many files off a lane tell you (default 3: you are told at the third). A lost test tells you at once."),
    ] = None,
    json_output: Annotated[
        bool, typer.Option("--json", help="Print the open lane and the files off it as JSON (null when none is open); asks nothing.")
    ] = False,
) -> None:
    """The open lane: one task's goal line and the files it may change, and the files changed off it since it opened.

    A lane opens on its own when you approve a samt next instruction on a
    project that watches for drift (samt setup asks, one key). From then on
    samt counts, by plain code and with no model, the files changed outside
    the lane: an existing test deleted or losing test functions (anywhere),
    a file a guard: line names, any other file. At the limit -- or at once
    for a lost test -- samt check says so on stderr, and samt lane asks one
    key: b sends your coding agent back to the lane (an instruction you read
    and approve first, handed over at its next stop), w widens the lane to
    those files, i ignores them until they change again. When the words of
    one other criterion name every file off the lane, samt lane first offers
    to move the lane there; Enter leaves it. Nothing is ever sent to the
    agent on its own, and nothing samt reports depends on a lane.

    Exit codes: 0 shown or recorded. 2 refused: a change off a terminal, a
    criterion the goal does not have or that names no file, a limit out of
    range.
    """
    _utf8(sys.stdout)
    _utf8(sys.stderr)
    root = Path(root)
    if not root.is_dir():
        said = LANE_FOLDER_FIRST.format(criterion=root) if _criterion_pair(str(root)) else f"{root} is not a directory"
        emit(f"samt: {said}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)
    what = "--limit" if limit is not None else "--widen" if widen else "--close" if close_flag else "P.C" if criterion is not None else None
    if json_output and what is not None:
        emit(f"samt: {LANE_JSON_READS}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)
    tty = setup_module.interactive()
    if what is not None and not tty:
        emit(f"samt: {LANE_NEEDS_TERMINAL.format(what=what)}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)
    consent, note = load_trust(root)
    if limit is not None:
        if not lane_module.MIN_LIMIT <= limit <= lane_module.MAX_LIMIT:
            emit(f"samt: {setup_module.LANE_LIMIT_RANGE}", file=sys.stderr)
            raise typer.Exit(code=EXIT_NO_REPORT)
        if not consent.set_up or note is not None:
            emit(f"samt: {LANE_LIMIT_UNCONFIRMED}", file=sys.stderr)
            raise typer.Exit(code=EXIT_NO_REPORT)
        consent = consent.model_copy(update={"lane_limit": limit})
        try:
            trust_module.save(root, consent)
        except trust_module.TrustError as exc:
            emit(f"samt: {exc}", file=sys.stderr)
            raise typer.Exit(code=EXIT_NO_REPORT) from None
        emit(LANE_LIMIT_SET.format(limit=limit))
    try:
        inputs = load(root)
    except LoaderError as exc:
        emit(f"samt: {exc}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT) from None
    try:
        snapshot = take(root)
    except SnapshotError as exc:
        emit(f"samt: {exc}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT) from None
    if criterion is not None:
        pair = _criterion_pair(criterion)
        if pair is None:
            emit(f"samt: {CRITERION_WORDS.format(text=criterion)}", file=sys.stderr)
            raise typer.Exit(code=EXIT_NO_REPORT)
        text = lane_module.criterion_text(inputs, *pair) or ""
        try:
            opened = lane_module.build(
                root,
                inputs,
                snapshot,
                lane_module.digester(root, snapshot),
                phase=pair[0],
                criterion=pair[1],
                files=paths or lane_module.files_of(text),
                origin="owner",
            )
            _, closed = lane_module.write(root, opened)
        except (lane_module.LaneError, OSError) as exc:
            emit(f"samt: {getattr(exc, 'strerror', None) or exc}", file=sys.stderr)
            raise typer.Exit(code=EXIT_NO_REPORT) from None
        if closed is not None:
            emit(LANE_CLOSED_BY.format(key=closed.key))
        emit(LANE_OPENED.format(files=instructions_module.files_words(opened.files), key=opened.key))
    found = lane_module.current(root)
    if found is None:
        if json_output:
            emit("null")
        else:
            emit(LANE_NONE if consent.lanes else LANE_OFF)
        raise typer.Exit(code=EXIT_OK)
    path, lane_ = found
    if close_flag:
        lane_module.close(root, path, lane_, why="closed by samt lane --close")
        emit(LANE_CLOSED_BY.format(key=lane_.key))
        raise typer.Exit(code=EXIT_OK)
    if widen:
        lane_ = lane_module.widen(root, path, lane_, widen)
        emit(LANE_WIDENED.format(files=instructions_module.files_words([normalized for normalized in (instructions_module.normalized(each) for each in widen) if normalized])))
    digest_of = lane_module.digester(root, snapshot, lane_)
    view = lane_module.measure(root, lane_, snapshot, digest_of, inputs, limit=lane_module.limit_of(consent), casefold=casefolds(root))
    if json_output:
        emit(json.dumps(view.model_dump(mode="json"), indent=2))
        raise typer.Exit(code=EXIT_OK)
    for line in lane_module.screen_lines(view, lane_module.named_by(view, inputs, casefold=casefolds(root))):
        emit(line)
    back = lane_back_words(root, view)
    if back is not None:
        emit(f"  {back}")
    if not tty or view.angle == 0 or what is not None:
        raise typer.Exit(code=EXIT_OK)
    talk = at_terminal()
    lane_choose(root, path, lane_, view, inputs, snapshot, digest_of, talk=talk)
    raise typer.Exit(code=EXIT_OK)


def lane_move(
    root: Path,
    path: Path,
    lane_: lane_module.Lane,
    view: LaneView,
    inputs: Inputs,
    snapshot: Snapshot,
    digest_of: Callable[[str], str | None],
    *,
    talk: Talk,
) -> bool:
    """The offer before the three choices, only where `lane.belongs` finds
    one criterion: y moves the lane, anything else writes nothing. True when
    the owner said yes. The files the move itself would put off the lane are
    set aside, never a lost test, and an instruction to return to the lane
    moved from is cancelled first: it would undo the work moved to."""
    casefold = casefolds(root)
    to = lane_module.belongs(view, lane_, inputs, casefold=casefold)
    if to is None:
        return False

    def measured(lane: lane_module.Lane) -> LaneView:
        return lane_module.measure(root, lane, snapshot, digest_of, inputs, limit=view.limit, casefold=casefold)

    aside = lane_module.set_aside(view, measured(lane_module.moved(lane_, to)))
    for line in lane_module.move_lines(view, to, lane_module.off_paths(aside)):
        talk.say(line)
    try:
        answer = talk.ask(lane_module.MOVE_QUESTION.format(key=to.key)).strip().lower()
    except EOFError:
        answer = ""
    if answer not in ("y", "yes"):
        return False
    try:
        at = lane_module.now_at()
        sent = {each.instruction for each in lane_.decisions if each.choice == "back"}
        for waiting, each in instructions_module.pending(root):
            if each.kind == "lane" and each.id in sent:
                # Said here, so `samt next` does not say it again.
                instructions_module.mark(
                    root, waiting, each.model_copy(update={"reported": True}), state="cancelled", at=at, reason=f"the lane moved to {to.key}"
                )
                talk.body(LANE_BACK_CANCELLED.format(key=each.key))
        after = lane_module.move(root, path, lane_, to, lane_module.stamps_now(aside, digest_of), at=at)
    except OSError as exc:
        talk.warn(LANE_NOT_MOVED.format(why=exc.strerror or exc, key=lane_.key))
        return True
    talk.say(lane_module.MOVED.format(key=after.key, files=", ".join(after.files)))
    now = measured(after)
    for line in lane_module.alert_lines(now) or [lane_module.count_line(now)]:
        talk.say(line)
    return True


def lane_choose(
    root: Path,
    path: Path,
    lane_: lane_module.Lane,
    view: LaneView,
    inputs: Inputs,
    snapshot: Snapshot,
    digest_of: Callable[[str], str | None],
    *,
    talk: Talk,
) -> None:
    """The move, where one is offered (`lane_move`), then the three choices,
    one key each: b, w, i; Enter leaves it. Nothing is sent to the agent
    here: `b` shows the instruction, and only its approval stores it for the
    stop hook."""
    if lane_move(root, path, lane_, view, inputs, snapshot, digest_of, talk=talk):
        return
    try:
        answer = talk.ask(LANE_QUESTION).strip().lower()
    except EOFError:
        answer = ""
    off = lane_module.off_paths(view)
    if answer in ("w", "widen"):
        lane_module.widen(root, path, lane_, off)
        talk.body(LANE_WIDENED.format(files=instructions_module.files_words(off)))
        return
    if answer in ("i", "ignore"):
        lane_module.ignore(root, path, lane_, lane_module.stamps_now(view, digest_of))
        talk.body(LANE_IGNORED.format(files=instructions_module.files_words(off)))
        return
    if answer not in ("b", "back"):
        talk.body(LANE_LEFT)
        return
    lane_send_back(root, path, lane_, view, inputs, snapshot, digest_of, talk=talk)


def lane_send_back(
    root: Path,
    path: Path,
    lane_: lane_module.Lane,
    view: LaneView,
    inputs: Inputs,
    snapshot: Snapshot,
    digest_of: Callable[[str], str | None],
    *,
    talk: Talk,
) -> None:
    """The instruction that sends the agent back to its lane: the template
    alone, no model, code's checks on it, shown whole, then approve, edit or
    delete -- `samt next`'s answers. Approved, it is stored pending in `samt
    next`'s store, which the stop hook delivers from once; deleted or
    stopped, nothing is stored and nothing goes."""
    listed = [entry.path for entry in snapshot.files]
    casefold = casefolds(root)
    try:
        candidate, left = lane_module.back(view, inputs)
    except lane_module.LaneError as exc:
        talk.body(str(exc))
        return
    body_text = instructions_module.template(candidate)
    checked = instructions_module.check(body_text, candidate, listed, inputs, casefold=casefold)
    if checked.problem is not None:
        talk.body(f"samt's fixed text failed its own check ({checked.problem}); nothing is sent")
        return
    if left:
        talk.body(LANE_LEFT_OUT.format(count=left))
    source_words = "the template"
    while True:
        text = instructions_module.whole(body_text, candidate)
        talk.text(text, source=source_words)
        try:
            answer = talk.ask(NEXT_ANSWER).strip().lower()
        except EOFError:
            answer = ""
        if answer in ("a", "approve", "y", "yes"):
            instruction = instructions_module.Instruction(
                project=trust_key(root),
                id=candidate.id,
                kind="lane",
                phase=candidate.fact.phase,
                criterion=candidate.fact.criterion,
                bounds=candidate.bounds,
                fact=candidate.fact,
                version=candidate.version,
                text=text,
                template=source_words == "the template",
                stamps=instructions_module.stamps(candidate.fact.off, listed, digest_of, casefold=casefold),
                state="pending",
                at=instructions_module.now_at(),
            )
            try:
                instructions_module.write(root, instruction)
                lane_module.backed(root, path, lane_, instruction.id, candidate.fact.off)
            except OSError as exc:
                talk.warn(f"the instruction could not be stored ({exc.strerror or exc}); nothing is delivered, and the text is below to copy by hand")
            else:
                hooked = stop_hook_installed(root)
                talk.body(NEXT_APPROVED if hooked else NEXT_APPROVED_NO_HOOK_AS.format(hooks=talk.door("samt hooks --install")))
            talk.say(NEXT_COPY_BEGIN, file=sys.stderr)
            for line in text.splitlines():
                talk.say(line, file=sys.stderr)
            talk.say(NEXT_COPY_END, file=sys.stderr, flush=True)
            _say_local(text, say=talk.say)
            return
        if answer in ("e", "edit"):
            talk.body(NEXT_EDIT)
            edited = instructions_module.read_paragraph(talk.ask, talk.waiting)
            if not edited:
                continue
            checked = instructions_module.check(edited, candidate, listed, inputs, casefold=casefold)
            if checked.outside:
                added = tuple(each for each in checked.outside if each not in candidate.bounds)
                talk.body(f"bounds: {instructions_module.files_words(candidate.bounds)}, and now {instructions_module.files_words(added)}")
                try:
                    confirm = talk.ask(NEXT_CONFIRM_BOUNDS).strip().lower()
                except EOFError:
                    confirm = ""
                if confirm not in ("y", "yes"):
                    continue
                candidate = candidate.model_copy(update={"bounds": (*candidate.bounds, *added)})
                checked = instructions_module.check(edited, candidate, listed, inputs, casefold=casefold)
            if checked.problem is not None:
                talk.body(f"the edit failed: {checked.problem}; type it again")
                continue
            body_text = checked.text
            source_words = "your text"
            continue
        talk.body("deleted; nothing is sent" if answer in ("d", "delete") else "stopped; nothing is sent")
        return


# --- `samt next`: instructions for the coding agent (the plan, 2026-10-19) -------

next_app = typer.Typer(add_completion=False, pretty_exceptions_show_locals=False)

NEXT_TITLE = "samt next: writes instructions for your coding agent from what samt found"
"""The title of `samt next`'s screen before its question (docs/boundaries/screens.md, rule 1)."""
NEXT_NEEDS_TERMINAL = screen.said("needs_terminal", command="next")
NEXT_NOT_RUN = screen.said("not_run")
NEXT_PAUSED = screen.said("paused")
"""The three refusals `samt next` shares with every paid command (rule 7 of
docs/boundaries/screens.md), taken from `screen.SAID` when its screen was
converted (step 7 of the plan, 2026-10-24)."""
NEXT_CHECKS_FAILED = "The checks could not run: {why}; no instruction came from the report this run, and the writer was told"
NEXT_APPROVED = "approved; handed to your coding agent once, at its next stop (a samt stop hook is installed)"
NEXT_APPROVED_NO_HOOK_AS = (
    "approved; samt keeps it outside this project until a samt stop hook is installed "
    "({hooks}), and it is below to copy by hand"
)
"""`NEXT_APPROVED_NO_HOOK` with the place the hooks are installed asked of
the `Talk` (`Talk.door`, item 9 of the plan)."""

NEXT_APPROVED_NO_HOOK = NEXT_APPROVED_NO_HOOK_AS.format(hooks="`samt hooks --install`")
"""What becomes of an approved instruction, said once it is approved: until
2026-10-26 it was also a line beneath the opening's four items (rule 3:
four items, nothing else, before the question)."""
NEXT_DELETED = "deleted; not proposed again while its fact stands"
NEXT_STOPPED = "stopped: nothing after this is written; the facts stay, and `samt next` runs the checks again"
NEXT_QUESTION = "Run the checks and write? [y/N] "
NEXT_ANSWER = "Approve, edit, delete, or Enter to stop [a/e/d]: "
NEXT_MORE_QUESTION = "Write them? [y/N] "
"""Asked after the checks only when the first question was skipped within
today's budget and the instructions they found no longer fit it."""
NEXT_EDIT = "type the replacement text after the > and press Enter; Enter with nothing typed keeps the shown text"
NEXT_CONFIRM_BOUNDS = "Confirm these bounds? [y/N] "
NEXT_COPY_BEGIN = "---- the instruction, to copy by hand: from here ----"
NEXT_COPY_END = "---- to here ----"
NEXT_TEXT_BEGIN = "---- {source}, then samt's two lines ----"
NEXT_TEXT_END = "----"
NEXT_FACTS_GUESS = 600
"""Characters of facts assumed per instruction in the ceiling said before
the candidates are known; the second ceiling counts the real ones."""
NEXT_STANDING: Mapping[str | None, str] = {
    None: "are not measured on the sample projects",
    measure_module.ONCE: "cleared the bar once on the sample projects, and one run can be luck",
    measure_module.BELOW: "measured below the bar on the sample projects",
    measure_module.CLEARED: "cleared the bar on the sample projects",
}
"""How the agents and their judge behind the stored findings did on the
sample projects, in the screen's words, after "the agents and their
judge". Decided 2026-10-24 (step 7): one sentence per standing, true for
each -- one sentence for all of them was false for a judge never measured, and an instruction the
user approves is delivered whatever the standing. The words inside the
instruction itself are `JUDGE_STANDING`'s, on the wire, unchanged."""
NEXT_FROM_BELOW = "this finding is from agents and a judge that {standing}"


def _next_ceiling(*, picture_chars: int, facts_chars: Sequence[int], checks: tuple[int, int] | None) -> tuple[int, int, list[int]]:
    """The tokens a run's calls can take, as `measure.ceiling_words` counts a
    prompt: the picture's characters plus each instruction's facts at
    `CHARS_PER_TOKEN`, every output at the writer's cap; the checks' call
    (prompt characters, its cap) counted with them. Returns (in, out, caps)."""
    system = len(instructions_module.SYSTEM)
    tokens_in = sum(measure_module.tokens_of(system + picture_chars + chars) for chars in facts_chars)
    tokens_out = instructions_module.MAX_TOKENS * len(facts_chars)
    caps = [instructions_module.MAX_TOKENS] * len(facts_chars)
    if checks is not None:
        tokens_in += measure_module.tokens_of(checks[0])
        tokens_out += checks[1]
        caps.append(checks[1])
    return tokens_in, tokens_out, caps


def _next_cost_line(*, calls: int, picture_chars: int, facts_chars: Sequence[int], checks: tuple[int, int] | None, price: Price | None, source: str) -> str:
    """How the most a run can cost was counted, for `--details`: the ceiling
    in `measure.ceiling_words`' words over `_next_ceiling`'s tokens."""
    tokens_in, tokens_out, caps = _next_ceiling(picture_chars=picture_chars, facts_chars=facts_chars, checks=checks)
    if not caps:
        return "cost: nothing: no model call"
    return "cost, " + measure_module.ceiling_words(calls=calls, tokens_in=tokens_in, tokens_out=tokens_out, price=price, source=source, caps=caps)


def _pair_facts(result: findings.Result | None) -> tuple[str | None, str | None, str | None]:
    """(the pair's words, its standing's words, the warning for an instruction
    built on one of its findings -- None for a cleared pair). The writer's
    words, on the wire (the recordings store them); the screen's are
    `NEXT_STANDING`'s."""
    if result is None:
        return None, None, None
    judge = "itself" if result.judge == result.specialists else result.judge.where
    pair = f"{result.specialists.where} judged by {judge}"
    standing = agents_module.pair_standing(result.specialists, result.judge)
    if standing == measure_module.CLEARED:
        return pair, "the pair cleared the bar", None
    words = JUDGE_STANDING[standing]
    return pair, f"the pair {words}", f"this finding comes from a pair that {words}"


NEXT_SOURCE: Mapping[str | None, str] = {
    None: "its agents are not measured",
    measure_module.ONCE: "its agents cleared the bar once",
    measure_module.BELOW: "its agents measured below the bar",
    measure_module.CLEARED: "its agents cleared the bar",
}
"""`NEXT_STANDING` in the few words that keep `_agents_source` one line."""


def _agents_source(result: findings.Result) -> str:
    """`To write`'s line over the rows that came from a stored `samt agents`
    run (item 18 of the plan; it was the line
    beneath them, decided 2026-10-26): when it ran, in this machine's time,
    and how its agents did on the sample projects. The models and the whole
    sentence are `_agents_models`', under `--details`."""
    standing = agents_module.pair_standing(result.specialists, result.judge)
    return f"from samt agents, {screen.moment(result.at)}; {NEXT_SOURCE[standing]}"


def _agents_models(result: findings.Result) -> str:
    """The stored run's models and the whole standing sentence, `--details`'."""
    judge = "the same model" if result.judge == result.specialists else result.judge.where
    standing = agents_module.pair_standing(result.specialists, result.judge)
    return (
        f"The agents' findings: {result.specialists.where}, judged by {judge}; "
        f"the agents and their judge {NEXT_STANDING[standing]}."
    )


def _say(lines: Sequence[str], *, say: Callable[..., None] = emit) -> None:
    say("\n".join(lines), file=sys.stderr, flush=True)


def _say_body(text: str, *, say: Callable[..., None] = emit) -> None:
    """One body line of the section on screen, indented and wrapped."""
    _say(screen.wrap(text), say=say)


def _say_text(text: str, *, source: str, say: Callable[..., None] = emit) -> None:
    """An instruction's text, whole, on stderr between two marker lines."""
    say(NEXT_TEXT_BEGIN.format(source=source), file=sys.stderr)
    for line in text.splitlines():
        say(line, file=sys.stderr)
    say(NEXT_TEXT_END, file=sys.stderr, flush=True)
    _say_local(text, say=say)


def _say_local(text: str, *, say: Callable[..., None] = emit) -> None:
    """Beneath an instruction's text and outside its markers, the UTC time
    it holds in this machine's time (`instructions.local_line`), where it
    differs: the text keeps UTC, which the coding agent reads (item 10)."""
    local = instructions_module.local_line(text)
    if local is not None:
        say(local, file=sys.stderr, flush=True)


def write_instruction(
    root: Path,
    consent: Consent,
    model: str | None,
    candidate: instructions_module.Candidate,
    picture_text: str,
    listed: Sequence[str],
    inputs: Inputs,
    *,
    casefold: bool,
    template: bool,
    paid: Callable[[dict[str, int] | None, float | None, int], None],
    number: int = 1,
    most: int = 1,
    talk: Talk | None = None,
) -> tuple[str, bool, str | None]:
    """One instruction's body: the model's text when it passes code's checks,
    else the template with one line saying which failed. Returns (body,
    whether it is the template, that line or None). `hold_reason` first, the
    call's price line (`session_call`: call `number` of at most `most`), one
    call through `proposer.complete`, the ledger through `paid`; a text that
    fails `instructions.check` is never shown. The price line is said
    through `talk`, the terminal's when none is given."""
    talk = talk or at_terminal()
    fixed = instructions_module.template(candidate)
    if template or model is None:
        return fixed, True, None
    held = hold_reason(root)
    if held is not None:
        return fixed, True, f"no model call: {held}; the template is shown"
    request = instructions_module.request(model, picture_text, instructions_module.facts_text(candidate))
    talk.body(session_call(root, consent, model, request, number, most))
    try:
        completion = proposer_module.complete(proposer_module.chat_completion_body(request))
    except ProposerError as exc:
        if isinstance(exc, TimedOut):
            unanswered(root, consent, "next", exc, model=model, say=talk.say)
        return fixed, True, f"the model's call failed: {exc}; the template is shown"
    paid(usage_of(completion), cost_of(completion), retries_of(completion))
    try:
        text = instructions_module.parse_reply(
            proposer_module.tool_arguments(completion, instructions_module.TOOL_NAME, out_of_room=f"The model ran out of room ({instructions_module.MAX_TOKENS} tokens) before finishing the instruction.")
        )
    except (ProposerError, ValueError) as exc:
        return fixed, True, f"the model's reply failed: {exc}; the template is shown"
    checked = instructions_module.check(text, candidate, listed, inputs, casefold=casefold)
    if checked.problem is not None:
        return fixed, True, f"the model's text failed: {checked.problem}; the template is shown"
    return checked.text, False, None


@next_app.command()
def next_command(
    root: RootArgument = Path("."),
    run_tests: RunTestsOption = False,
    timeout: TimeoutOption = None,
    template: Annotated[
        bool,
        typer.Option(
            "--template",
            help="No writer call: every instruction is the fixed template built from the facts, shown, editable and approvable as any other. The checks still run.",
        ),
    ] = False,
    details: DetailsOption = False,
) -> None:
    """Instructions for your coding agent, one at a time, from what samt checks and stores -- yours to approve.

    The checks run first, as `samt check` would with the project's setup answers
    (said in one line; the report on stdout with --details, and recorded in
    .samt/history/ always). Then, from this run's report, the newest stored
    `samt agents` run and the record of work, the facts: errors first (a
    Done line the disk disproves, a guard that broke, an earlier phase's
    criterion not met, code not as claimed or a test that cannot fail, as an
    agent found), then drift from the goal, then the current phase's
    criteria not met. For each, one instruction: written by the model shown
    samt's whole picture of the project and the one fact, checked by code
    (the same criterion, every bounded file named and nothing outside it,
    no verdict word, a cap), else the fixed template; shown to you whole
    with whose fact it rests on and what may be changed. You approve, edit
    or delete each; Enter stops. An approved instruction is stored sealed
    outside the project and handed to your coding agent once, at its next
    stop, through the samt stop hook (samt hooks) -- cancelled and returned
    to you if its files or its criterion changed in between -- and printed
    to copy by hand. Nothing samt reports depends on an instruction. Needs a
    terminal.

    Exit codes: 0 once the first question was answered, whatever the checks
    or the calls did. 2 refused before anything was spent. The exit code of
    the checks themselves is `samt check`'s to give.
    """
    _utf8(sys.stdout)
    _utf8(sys.stderr)
    next_body(root, run_tests=run_tests, timeout=timeout, template=template, details=details, talk=at_terminal())


def next_body(
    root: Path,
    *,
    run_tests: bool,
    timeout: float | None,
    template: bool,
    details: bool,
    talk: Talk,
    checked: Callable[[Run], None] | None = None,
) -> None:
    """`samt next`'s body: the command line runs it with the terminal's
    `Talk`; the window's Next pane with a pane's, and `checked`, which is
    handed the checks' run once it is recorded, so the window's Phases pane
    takes its report as after its own check (`agents_body`'s rule). Nothing
    else differs."""
    _, env_problem = apply_env_file(root)
    if env_problem:
        talk.say(f"samt: warning: {env_problem}", file=sys.stderr)
    consent, run_tests = consent_for(root, run_tests, say=talk.say)
    timeout = timeout_for(consent, timeout)
    # Refusals before anything is spent, cheapest first.
    if not talk.tty:
        talk.say(f"samt: {NEXT_NEEDS_TERMINAL}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT)
    if consent.paused:
        talk.say(f"samt: {screen.said('paused')}", file=sys.stderr)  # the window's place for resume
        raise typer.Exit(code=EXIT_NO_REPORT)
    try:
        inputs = load(root)
    except LoaderError as exc:
        talk.say(f"samt: {exc}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT) from None
    try:
        snapshot = take(root)
    except SnapshotError as exc:
        talk.say(f"samt: {exc}", file=sys.stderr)
        raise typer.Exit(code=EXIT_NO_REPORT) from None
    listed = [entry.path for entry in snapshot.files]
    casefold = casefolds(root)
    checks_model = needs_a_model(root, inputs, run_tests=run_tests, listed=listed, truncated=snapshot.truncated)
    selection = selected(root)
    model: str | None = None
    found: Resolution | None = None
    if checks_model or not template:
        # A key where the checks or the writer would call a model: `--template`
        # makes the writer free; the checks still call one where the goal is
        # not anchored end to end.
        if selection.problem:
            talk.say(f"samt: {selection.problem}", file=sys.stderr)
            raise typer.Exit(code=EXIT_NO_REPORT)
        # The model before the key, as `samt .` orders them (`_resolved`).
        found = resolution(None, root)
        model = found.model
        if model == UNNAMED:
            talk.say(f"samt: {no_model(found, selection, root)}", file=sys.stderr)
            raise typer.Exit(code=EXIT_NO_REPORT)
        if not has_key():
            talk.say(f"samt: {missing_key(selection, root=root)}", file=sys.stderr)
            raise typer.Exit(code=EXIT_NO_REPORT)
    where = destination(root) if model is not None else None

    # What is stored: the instructions, and the newest complete agents run.
    entries, store_notes = instructions_module.read(root)
    for line in store_notes:
        talk.warn(line)
    newest = findings.newest(root)
    result: findings.Result | None = None
    incomplete_run: str | None = None
    if newest is not None:
        if newest[1].complete:
            result = newest[1]
        else:
            incomplete_run = f"The newest samt agents run ({screen.moment(newest[1].at)}) is incomplete: no instruction comes from its findings."
    pair, standing_words, warning = _pair_facts(result)
    standing = agents_module.pair_standing(result.specialists, result.judge) if result is not None else None

    # The screen: the four items, the lines beneath them, then the question
    # (docs/boundaries/screens.md, rules 1 and 3; step 7 of the plan).
    checks_words = ("1 model call" if checks_model else "no model call") + (
        ", the goal's test commands run" if run_tests else ", no test command: pass --run-tests"
    )
    checks_words += _probes_words(probes_ahead(inputs, run_tests))
    last_runs, _ = history.read(root, last=1)
    last_report = last_runs[-1].report if last_runs else None
    guess = instructions_module.picture(
        inputs,
        render_text(last_report) if last_report is not None else None,
        report_at=instructions_module.now_at(),
        checks_why="not run yet",
        result=result,
        pair=pair,
        standing=standing_words,
    )
    picture_chars = len(guess)
    # The candidates the store and the goal can already name: one call each, at most.
    early = 0
    if not template:
        if result is not None:
            early += sum(1 for stored in result.findings if stored.kind in instructions_module.RAISED or stored.kind == "drift")
        if last_report is not None:
            early += sum(1 for phase in last_report.phases for item in phase.criteria if report_module.tag(item) in (report_module.NOT_MET, report_module.GUARD_BROKEN))
    total = early + (1 if checks_model else 0)
    if template:
        writes = "then every instruction as samt's fixed text (--template: no model call for them)"
    elif early:
        writes = f"then one model call per instruction ({early} known so far), each priced first"
    else:
        writes = "then one model call per instruction the checks find, each priced first"
    does = f"the checks first ({checks_words}), {writes}; you approve, edit or delete each"
    notes: tuple[str, ...] = ()
    full_notes: tuple[str, ...] = ()
    if model is None:
        named = "none: the checks call no model, and --template writes every instruction from samt's fixed text"
    else:
        named, notes = model_item(root, consent, model, measured=False)
        full_notes = model_item(root, consent, model, measured=False, details=True)[1]
        if template:
            named += "; for the checks only (--template)"
    size = baseline.size_words(len(guess.encode("utf-8")))
    sent_parts: list[str] = []
    if checks_model:
        sent_parts.append(f"for the checks, {PLAIN_SENT}")
    if model is not None and not template:
        sent_parts.append(f"for each instruction, the report, the goal and its facts (about {size}), no other file text")
    sent = "; ".join(sent_parts) or "nothing: no model call"
    price = call_price(root, consent, model) if model is not None else None
    source = ""
    if model is not None:
        source = f"the price {selection.provider.name} lists now" if selection.provider.priced else "the price you typed"
    checks_size: tuple[int, int] | None = None
    if checks_model and model is not None:
        request = build_request(render(snapshot), inputs, model, run_tests=run_tests)
        checks_size = (len(json.dumps(request)), request["max_tokens"])
    day = ledger.today(root)
    first_most: float | None = None
    if total and model is not None:
        tokens_in, tokens_out, _ = _next_ceiling(picture_chars=picture_chars, facts_chars=[NEXT_FACTS_GUESS] * early, checks=checks_size)
        cost = cost_words(wire(root), consent, day, price=price, most=ledger.Usage(1, tokens_in, tokens_out))
        first_most = ledger.dollars_for(ledger.Usage(1, tokens_in, tokens_out), price)
    else:
        cost = f"nothing: no model call; today {screen.money(day.spent)} so far"
    hooked = stop_hook_installed(root)

    def opening(full: bool) -> screen.Screen:
        # The screen as it is said, and as `--details` says it (`Talk.either`).
        body: list[str] = [*(full_notes if full else notes)]
        if full:
            size_note = (
                "the newest recorded report's size; this run's may differ"
                if last_report is not None
                else "the goal's alone: no run is recorded yet, so the report's size is unknown until the checks run"
            )
            if model is not None and not template:
                body.append(f"the picture the writer is shown: about {measure_module.tokens_of(picture_chars):,} tokens ({size_note})")
                body.append(f"{early} instruction{'s' if early != 1 else ''} known so far: the stored findings, and the criteria the last recorded run has as not met")
            if model is not None:
                body.append(_next_cost_line(calls=total, picture_chars=picture_chars, facts_chars=[NEXT_FACTS_GUESS] * early, checks=checks_size, price=price, source=source))
        return screen.Screen(
            NEXT_TITLE,
            items=(screen.Item("Does", does), screen.Item("Model", named), screen.Item("Sent", sent), screen.Item("Cost", cost)),
            body=tuple(body),
        )
    if total and model is not None:
        try:
            permit_call(root, consent, ask=talk.ask, say=talk.say)
        except Held as exc:
            talk.say(f"samt: no model call: {exc}", file=sys.stderr)
            raise typer.Exit(code=EXIT_NO_REPORT) from None
    talk.either(details, opening(False).render(), opening(True).render(), file=sys.stderr, flush=True)
    # Within today's budget the first question is skipped (item 3 of
    # the plan); each instruction's approve, edit or delete
    # is still asked -- an instruction is the user's order.
    skipped = budgeted(root, consent, first_most, talk.say, others=talk.budget)
    if skipped:
        answer = "y"
    else:
        try:
            answer = talk.ask(NEXT_QUESTION).strip().lower()
        except EOFError:
            answer = ""
    if answer not in ("y", "yes"):
        talk.say(f"samt: {NEXT_NOT_RUN}", file=sys.stderr)
        raise typer.Exit(code=EXIT_OK)

    # The checks, as samt . would run them: one line in the result, every problem
    # named, and the report on stdout under --details (decided 2026-10-21,
    # question 1); recorded in history either way.
    report: Report | None = None
    kept_record: Recorded | None = None
    checks_why: str | None = None
    walked: Sequence[str] = listed
    more: Callable[[str], None] = talk.more(details).tell
    try:
        completed = full_run(
            root, run_tests=run_tests, timeout=timeout, warn=talk.warn, tell=more, went=lambda words: talk.went(f"the checks, {words}")
        )
    except Held as exc:
        checks_why = str(exc)
    except (LoaderError, SnapshotError, ProposerError) as exc:
        checks_why = str(exc)
        if isinstance(exc, TimedOut):
            unanswered(root, consent, "propose", exc, say=talk.say)
    report_at = instructions_module.now_at()
    if checks_why is not None:
        checks_line = NEXT_CHECKS_FAILED.format(why=checks_why)
    else:
        report = completed.report
        walked = completed.walked or listed
        kept_record = recorded(root, completed, source="cli", run_tests=run_tests)
        if checked is not None:
            checked(completed)
        checks_line = report_module.summary_line(report)
        if details:
            talk.say(render_text(report, details=True), end="", flush=True)

    # The facts, no model: the candidates by kind, the bounds of each.
    untouched: list[tuple[int, int]] = []
    baseline_at: str | None = None
    found_baseline, note = baseline.read(root)
    if note:
        talk.warn(note)
    if found_baseline is not None:
        baseline_at = found_baseline.at[:10]
        runs, record_note = baseline.record(root)
        if record_note:
            talk.warn(record_note)
        try:
            changes = baseline.diff(root, snapshot, found_baseline)
            untouched = baseline.untouched(found_baseline, runs, inputs.phases, changes.paths, casefold=casefold)
        except Exception as exc:  # a courtesy on a next step's facts, never a failed run
            talk.warn(f"the untouched candidates could not be read: {exc!r}")
    cands, aside = instructions_module.candidates(
        inputs,
        report,
        report_at=report_at,
        result=result,
        warning=warning,
        pair=pair,
        untouched=untouched,
        baseline_at=baseline_at,
    )

    # The store read back: delivered and cancelled since the last run, the pending.
    for path, stored in entries:
        if stored.state in ("delivered", "cancelled") and not stored.reported:
            try:
                instructions_module.rewrite(root, path, stored.model_copy(update={"reported": True}))
            except OSError as exc:
                talk.warn(f"the store could not be updated: {exc.strerror or exc}")
    pending_ids = {stored.id for _, stored in entries if stored.state == "pending"}
    deleted_ids = {stored.id for _, stored in entries if stored.state == "deleted"}
    kept = [candidate for candidate in cands if candidate.id not in pending_ids and candidate.id not in deleted_ids]
    skipped_deleted = sum(1 for candidate in cands if candidate.id in deleted_ids)
    picture_text = instructions_module.picture(
        inputs,
        render_text(report) if report is not None else None,
        report_at=report_at,
        checks_why=checks_why,
        result=result,
        pair=pair,
        standing=standing_words,
    )

    # `To write`: the candidates in the plan's order, what was set aside, and
    # the most the calls can cost now that the count is known; the writing
    # starts at once (decided 2026-10-21, question 4: no second question).
    # Under a line per source (item 18 of the plan):
    # the agents' is when they ran and how they did, once.
    to_write: list[str] = instructions_module.to_write_rows(kept, _agents_source(result) if result is not None else None)
    # What `--details` adds goes in `full` alone (`Talk.either`).
    said: list[str] = [] if kept else [instructions_module.NOTHING_TO_WRITE]
    full: list[str] = list(said)

    def both(line: str) -> None:
        said.append(line)
        full.append(line)

    if result is not None and any(candidate.fact.kind in instructions_module.RAISED or candidate.fact.kind == "drift" for candidate in kept):
        full.append(_agents_models(result))
    if incomplete_run:
        both(incomplete_run)
    for line in instructions_module.state_lines(entries):
        both(line)
    for line in aside:
        both(f"set aside: {line}")
    if skipped_deleted:
        both(f"{skipped_deleted} candidate{'s' if skipped_deleted != 1 else ''} you deleted earlier stand{'s' if skipped_deleted == 1 else ''} unchanged and {'is' if skipped_deleted == 1 else 'are'} not proposed again")
    kept_most: float | None | Literal[False] = False  # the instructions' calls at most; False: none paid
    if kept:
        count = screen.plural(len(kept), "instruction")
        if template or model is None:
            both(f"{count}, each samt's fixed text (--template); the first is shown now.")
        else:
            facts_chars = [len(instructions_module.facts_text(candidate)) for candidate in kept]
            tokens_in, tokens_out, _ = _next_ceiling(picture_chars=len(picture_text), facts_chars=facts_chars, checks=None)
            dollars = ledger.dollars_for(ledger.Usage(1, tokens_in, tokens_out), price)
            most = f"at most {screen.ceiling(dollars)} more" if dollars is not None else "no price to estimate the cost with"
            each = "one model call each" if len(kept) != 1 else "one model call"
            both(f"{count}, {each}, {most}; the first is written now.")
            full.append(_next_cost_line(calls=len(kept), picture_chars=len(picture_text), facts_chars=facts_chars, checks=None, price=price, source=source))
            kept_most = dollars
    talk.either(
        details,
        "\n".join(["To write", *to_write, *screen.body_lines(tuple(said))]),
        "\n".join(["To write", *to_write, *screen.body_lines(tuple(full))]),
        file=sys.stderr,
        flush=True,
    )
    if skipped and kept_most is not False:
        # The first question was skipped on a figure that counted only the
        # instructions known then; the checks may have found more. Where
        # what they now cost no longer fits, samt asks before writing them
        # (never overrun without asking; found building step 2).
        go, line = ledger.budget_line(consent, ledger.today(root), kept_most, wire(root))
        if not go:
            if line is not None:
                talk.say("\n".join(["", *screen.wrap(line)]), file=sys.stderr, flush=True)
            try:
                more = talk.ask(NEXT_MORE_QUESTION).strip().lower()
            except EOFError:
                more = ""
            if more not in ("y", "yes"):
                talk.say(f"samt: {NEXT_NOT_RUN}", file=sys.stderr)
                raise typer.Exit(code=EXIT_OK)

    # One instruction at a time: its title, the writer, code's checks, the text, the question.
    shelf = deep_module.reads.shelf(root, snapshot)
    digests: dict[str, str | None] = {}

    def digest_of(path: str) -> str | None:
        if path not in digests:
            digest = deep_module.reads.digest(shelf, path)
            digests[path] = digest[0] if digest else None
        return digests[path]

    def paid(usage: dict[str, int] | None, cost: float | None, retries: int) -> None:
        if retries and model is not None:
            talk.tell(retried_line(model, retries))
        problem = ledger.append(
            root,
            ledger.call(root, "next", source="cli", retries=retries, model=model, tokens=usage, cost=cost, price=typed_price(consent, model, root)),
        )
        if problem:
            talk.warn(problem)

    by_model = by_template = approved = deleted = 0
    edited_model = edited_template = 0
    fallbacks: list[str] = []
    stopped = False
    for number, candidate in enumerate(kept, start=1):
        also = instructions_module.also_words(kept, number - 1)
        title = f"[{number} of {len(kept)}]  {instructions_module.screen_kind(candidate.fact.kind)}, {candidate.fact.where}" + (f"; {also}" if also else "")
        talk.lines([title])
        if candidate.fact.warning:
            talk.body(NEXT_FROM_BELOW.format(standing=NEXT_STANDING[standing]))
        talk.went(f"writing instruction {number} of {len(kept)}")
        body_text, is_template, why = write_instruction(
            root, consent, model, candidate, picture_text, listed, inputs, casefold=casefold, template=template, paid=paid, number=number, most=len(kept), talk=talk
        )
        if is_template:
            by_template += 1
            if why:
                fallbacks.append(why.removesuffix("; the template is shown"))
        else:
            by_model += 1
        if why:
            talk.body(why)
        source_words = "the template" if is_template else "the model's text"
        from_template = is_template
        again = False
        while True:
            if again:
                talk.lines([title])
            again = True
            text = instructions_module.whole(body_text, candidate)
            talk.text(text, source=source_words)
            try:
                answer = talk.ask(NEXT_ANSWER).strip().lower()
            except EOFError:
                answer = ""
            if answer in ("a", "approve", "y", "yes"):
                stamps = instructions_module.stamps(candidate.bounds, walked, digest_of, casefold=casefold)
                instruction = instructions_module.Instruction(
                    project=trust_key(root),
                    id=candidate.id,
                    kind=candidate.fact.kind,
                    phase=candidate.fact.phase,
                    criterion=candidate.fact.criterion,
                    bounds=candidate.bounds,
                    fact=candidate.fact,
                    version=candidate.version,
                    text=text,
                    template=is_template,
                    destination=where if not is_template and source_words == "the model's text" else None,
                    stamps=stamps,
                    state="pending",
                    at=instructions_module.now_at(),
                )
                try:
                    instructions_module.write(root, instruction)
                except OSError as exc:
                    talk.warn(f"the instruction could not be stored ({exc.strerror or exc}); nothing is delivered, and the text is below to copy by hand")
                else:
                    approved += 1
                    talk.body(NEXT_APPROVED if hooked else NEXT_APPROVED_NO_HOOK_AS.format(hooks=talk.door("samt hooks --install")))
                    talk.more(details).body(f"stored in {instructions_module.directory(root)}")
                    open_lane(root, consent, inputs, instruction, talk=talk)
                talk.say(NEXT_COPY_BEGIN, file=sys.stderr)
                for line in text.splitlines():
                    talk.say(line, file=sys.stderr)
                talk.say(NEXT_COPY_END, file=sys.stderr, flush=True)
                _say_local(text, say=talk.say)
                break
            if answer in ("d", "delete"):
                record_ = instructions_module.Instruction(
                    project=trust_key(root),
                    id=candidate.id,
                    kind=candidate.fact.kind,
                    phase=candidate.fact.phase,
                    criterion=candidate.fact.criterion,
                    bounds=candidate.bounds,
                    fact=candidate.fact,
                    version=candidate.version,
                    text=text,
                    template=is_template,
                    stamps={},
                    state="deleted",
                    at=instructions_module.now_at(),
                )
                try:
                    instructions_module.write(root, record_)
                except OSError as exc:
                    talk.warn(f"deleted; it could not be remembered ({exc.strerror or exc}), so it is proposed again next time")
                else:
                    talk.body(NEXT_DELETED)
                deleted += 1
                break
            if answer in ("e", "edit"):
                talk.body(NEXT_EDIT)
                edited = instructions_module.read_paragraph(talk.ask, talk.waiting)
                if not edited:
                    continue
                checked = instructions_module.check(edited, candidate, listed, inputs, casefold=casefold)
                if checked.outside:
                    added = tuple(path for path in checked.outside if path not in candidate.bounds)
                    talk.body(f"bounds: {instructions_module.files_words(candidate.bounds)}, and now {instructions_module.files_words(added)}")
                    try:
                        confirm = talk.ask(NEXT_CONFIRM_BOUNDS).strip().lower()
                    except EOFError:
                        confirm = ""
                    if confirm not in ("y", "yes"):
                        continue
                    candidate = candidate.model_copy(update={"bounds": (*candidate.bounds, *added)})
                    checked = instructions_module.check(edited, candidate, listed, inputs, casefold=casefold)
                if checked.problem is not None:
                    talk.body(f"the edit failed: {checked.problem}; type it again")
                    continue
                body_text = checked.text
                is_template = False
                source_words = "your text"
                continue
            stopped = True
            talk.body(NEXT_STOPPED)
            break
        if source_words == "your text":
            if from_template:
                edited_template += 1
            else:
                edited_model += 1
        if stopped:
            break

    # The result, last (rule 2): what was written and what became of it, the
    # notices and the ledger's lines, where the checks were recorded, and the
    # checks' line again.
    def section(full: bool, beneath: bool = False) -> str:
        return "\n".join(
            next_result(
                kept=len(kept),
                by_model=by_model,
                by_template=by_template,
                edited_model=edited_model,
                edited_template=edited_template,
                fallbacks=fallbacks,
                template=template or model is None,
                approved=approved,
                deleted=deleted,
                kept_record=kept_record,
                details=full,
                checks_line=checks_line,
                beneath=beneath,
            )
        )

    talk.either(details, section(False), section(True), kept=section(True, beneath=True), file=sys.stderr, flush=True)
    if report is not None and not details:
        # The report `--details` printed after the checks: in the window,
        # kept beneath the checks' one line, the result's last.
        talk.more(details).say(render_text(report, details=True), end="")
    raise typer.Exit(code=EXIT_OK)


def next_result(
    *,
    kept: int,
    by_model: int,
    by_template: int,
    fallbacks: Sequence[str],
    edited_model: int = 0,
    edited_template: int = 0,
    template: bool,
    approved: int,
    deleted: int,
    kept_record: "Recorded | None",
    details: bool,
    checks_line: str,
    beneath: bool = False,
) -> tuple[str, ...]:
    """`samt next`'s result section, the last thing on stderr (rule 2 of
    docs/boundaries/screens.md): how many instructions the model wrote and
    how many were samt's fixed text, and why, said only when there were
    some -- a text you edited counted as yours, not theirs (decided
    2026-10-26); how many were approved, deleted and not reached; the notices and
    the ledger's lines; where the checks were recorded; and last the checks
    in one line, every problem named -- the one place it is said (decided
    2026-10-25: once is enough)."""
    sentences: list[str] = []
    if kept:
        written = []
        if by_model - edited_model:
            written.append(f"{screen.plural(by_model - edited_model, 'instruction')} written by the model")
        if by_template - edited_template:
            why = f" ({'; '.join(fallbacks)})" if fallbacks else " (--template)" if template else ""
            written.append(f"{by_template - edited_template} shown as samt's fixed text{why}")
        if edited_model or edited_template:
            written.append(f"{edited_model + edited_template} edited by you")
        left = kept - approved - deleted
        done = f"{approved} approved, {deleted} deleted" + (f", {left} not reached" if left else "")
        sentences.append(f"{', '.join(written)}; {done}" if written else done)
    if kept_record is not None:
        sentences.extend(_recorded_sentences(kept_record, details=details, beneath=beneath))
    sentences.append(checks_line)
    lines = ["Result"]
    for line in sentences:
        hanging = len(screen.INDENT) + len(NOTICE) if line.startswith(NOTICE) else len(screen.INDENT)
        lines.extend(screen.wrap(line, indent=" " * hanging, first=screen.INDENT))
    return tuple(lines)


HELP_ASKED = (["--help"], ["-h"], ["help"])
"""What `samt` is typed with to get the short help (step 2 of
the plan): until then `--help` printed the check's
ninety lines and `samt help` read `help` as a folder."""

HELP_START = (("samt", "open samt here; a new folder starts with setup"),)
HELP_DAILY = (
    ("samt check", "where the project stands"),
    ("samt agents", "a second look at what changed since the baseline"),
    ("samt next", "the next instruction for your coding agent"),
    ("samt lane", "files your agent changed outside the task you approved"),
)
HELP_MORE = (
    ("init", "setup", "doctor", "sync", "history", "hooks", "seal", "measure"),
    ("pause", "resume", "watch", "mcp"),
)


def short_help() -> str:
    """`samt --help`, `samt -h` and `samt help`: one short screen in
    `screen.py`'s shape -- a title, its line, then three sections naming
    every command `main` dispatches -- under 25 lines and 80 columns.
    `samt check --help` keeps the check's full text, the one help that says
    `samt .` is the same command (docs/boundaries/screens.md, rule 1)."""
    width = max(len(name) for name, _ in (*HELP_START, *HELP_DAILY)) + 2

    def rows(pairs: Sequence[tuple[str, str]]) -> tuple[str, ...]:
        return tuple(f"{name.ljust(width)} {words}" for name, words in pairs)

    sections = (
        screen.Screen(
            "samt: where is this project relative to its goal, and what is next?",
            body=("Every verdict comes from the files on disk, never from a model.",),
        ),
        screen.Section("Start", rows(HELP_START)),
        screen.Section("Every day", rows(HELP_DAILY)),
        screen.Section(
            "More",
            (
                *(f"samt {' · '.join(names)}" for names in HELP_MORE),
                "samt <command> --help says more; samt check --help lists the check's flags.",
            ),
        ),
    )
    head, *rest = sections
    return "\n".join([*head.lines(), "", *(line for shown in rest for line in shown.lines())]) + "\n"


def main() -> None:
    """Console-script entry point: `samt = "samt.cli:main"` in pyproject.toml."""
    if sys.argv[1:] in HELP_ASKED:
        _utf8(sys.stdout)
        emit(short_help(), end="")
        return
    if sys.argv[1:2] == ["agents"]:
        agents_app(sys.argv[2:], prog_name="samt agents")
    elif sys.argv[1:2] == ["next"]:
        next_app(sys.argv[2:], prog_name="samt next")
    elif sys.argv[1:2] == ["lane"]:
        lane_app(sys.argv[2:], prog_name="samt lane")
    elif sys.argv[1:2] == ["mcp"]:
        mcp_app(sys.argv[2:], prog_name="samt mcp")
    elif sys.argv[1:2] == ["sync"]:
        sync_app(sys.argv[2:], prog_name="samt sync")
    elif sys.argv[1:2] == ["hooks"]:
        hooks_app(sys.argv[2:], prog_name="samt hooks")
    elif sys.argv[1:2] == ["init"]:
        init_app(sys.argv[2:], prog_name="samt init")
    elif sys.argv[1:2] == ["watch"]:
        watch_app(sys.argv[2:], prog_name="samt watch")
    elif sys.argv[1:2] == ["history"]:
        history_app(sys.argv[2:], prog_name="samt history")
    elif sys.argv[1:2] == ["doctor"]:
        doctor_app(sys.argv[2:], prog_name="samt doctor")
    elif sys.argv[1:2] == ["setup"]:
        setup_app(sys.argv[2:], prog_name="samt setup")
    elif sys.argv[1:2] == ["pause"]:
        pause_app(sys.argv[2:], prog_name="samt pause")
    elif sys.argv[1:2] == ["resume"]:
        resume_app(sys.argv[2:], prog_name="samt resume")
    elif sys.argv[1:2] == ["seal"]:
        seal_app(sys.argv[2:], prog_name="samt seal")
    elif sys.argv[1:2] == ["measure"]:
        measure_app(sys.argv[2:], prog_name="samt measure")
    elif sys.argv[1:2] == ["check"]:
        app(sys.argv[2:], prog_name=CHECK_PROG)
    elif sys.argv[1:] == [] and setup_module.interactive():
        # Plain `samt` at a terminal: the window, as `samt watch` opens it.
        watch_app([], prog_name="samt")
    else:
        app()
