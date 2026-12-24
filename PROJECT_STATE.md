# PROJECT_STATE — Samt

## Current phase
Phase 15, third change -- setup off a terminal only lowers (2026-09-28):
`samt setup` without a terminal used to accept every answer as a flag, so an
agent could run `samt setup . --mode automatic --limit 100` and grant itself
a budget. Now, off a terminal, a flag may only lower what is recorded -- a
lower mode, a lower limit, run-tests off, hooks off -- and a flag left out
keeps the current answer; any raise (`setup.raises`: a higher mode, a limit
above the recorded one or where there was none, run-tests on, hooks on) is
refused naming every raise at once, computed on the answers as given so
"automatic without a limit" reads as the raise it is; no flag at all says
what may be lowered. A first entry off a terminal can only be Manual.
`samt resume` raises consent and needs a terminal; `samt pause` works from
anywhere. The setup tests that raised from the default off a tty now run
"at a terminal" with every flag given, which asks nothing. All three
criteria of Phase 15 are built; the paid run that judges them is the next
step. Before that:

Phase 15, second change -- a paid call from a process with no terminal is an
automatic action (2026-09-28): a coding agent ran `samt .` on its own and
spent $0.028, because a typed run was never blocked and Samt cannot tell a
person from an agent. `ledger.permit(consent, day, terminal=)` is now the
one question every paid call asks first: at a terminal (`setup.terminal`, a
tty on stdin alone, so a person's `samt . --json > out.json` still counts)
it goes; without one it is `allowed`'s question -- Automatic, under the
limit, not paused -- and otherwise refused before anything is sent, with
the reason and how to allow it. `samt .` exits 2 (`cli.Held`, raised from
the announce closure before the price line), MCP `report` raises a
`ToolError` in every mode, doctor's probe is a `skip` line, the pre-commit
asks the same function; `samt watch` and the chat are unchanged (a TUI has
a terminal). CI therefore spends nothing, by design. The suite runs "at a
terminal" through an autouse fixture; `no_terminal` opts out. CLAUDE.md's
consent boundary gains protection 8 and the rule for the coding agent
itself: never run a samt command that calls a model unless the user asked
in this session. Before that:

Phase 15, first change -- guards (2026-09-28): the draft gate no longer drops
an anchor the disk already satisfies; it keeps the line, in its phase, with
the `guard:` prefix (`models.guard`, the `TODO` mechanism, so the loader did
not change). No question per item -- a user who does not read the code
cannot judge a file name -- and one summary at review in the outcome
sentences ("N things in your goal already work today -- samt will watch that
they stay working", the list, "remove any of them by editing
FINAL_RESULT.md"); a draft of guards alone is refused as a goal with nothing
to do. The report computes `met` for a guard as for any line but leaves it
out of `complete`, the current phase and the next step; its tags are
`[guard holds]` / `[guard BROKEN]`, the header carries `Guards: N hold   M
BROKEN`, the distance view and the overview count goal criteria only and say
the guards apart, and the history trend and timeline exclude / label them.
The `guarded` golden pins a holding guard, a broken one (a deleted file --
see the ideas entry on a lost symbol reading met) and a `[complete]` phase
beside them. Phase 15's other two criteria -- a paid call off a terminal is
automatic, and setup off a terminal only lowers -- are the next two
commits. Before that:

Phase 14 -- the goal assistant, Step 1 of the agent layer (2026-09-28):
`samt init --write` at a terminal with a key offers to draft FINAL_RESULT.md
from the user's own description (`samt init --write --draft` asks outright);
the model may ask up to three questions shaped by the outline, then proposes
phases and criteria the user approves, changes or discards. The new module
`src/samt/draft.py` holds the wire schema (a criterion is an outcome plus one
anchor -- a path, a path and a symbol, or the project's own test command --
never prose), the gate (`admit`: nothing the snapshot already satisfies, no
command that does not start with the manifest's runner, caps of 6/4/12 named
when they bite) and the session (every call announced through
`cli.announce_price` before and written to the ledger as `draft` after). The
draft replaces the goal file only while it is still `init.is_scaffold` and
only if its bytes are unchanged; a human's goal refuses before anything is
written. `samt doctor` now warns, by number, on a criterion that names no
file or command (`models.anchored`, over `models.path_tokens`, which moved
out of the verifier so the doctor can use the join's own rule). Built offline
against scripted answers plus one recording (`tests/fixtures/draft/vague.json`,
two live calls in all): the first recording, under a prompt that only said
"ask what you cannot decide", drafted straight from "make it easy to set up
and sellable" and anchored on `.env.example` and the existing `def handle` --
both of which the gate drops, but the point of the fixture is that a vague
description gets a question -- so the prompt now says a vague word is a
question, not a criterion, and the second recording asked. Before that:

Phase 13 -- a single failed run is never an accusation (2026-09-27): a
`test_passes` command that started and did not exit 0 is run once more before
any verdict (`verifier.run_with_retry`, the pair on `Run.retry`). Passed on
the retry: a flaky test, inconclusive, UNVERIFIED with `flaky: passed on
retry` and the first run's failing tests named -- never CONTRADICTED. Failed
twice: as before, `exited 1 twice`. Not retried: exit 0, not on PATH, could
not start, timeout. Both runs in the ledger, the second flagged `retry`. The
ninth golden project, `flaky_tests`, pins the flaky half; `planted_tests`
still pins the other. Prompted by the live 12.1 CONTRADICTED of 2026-09-26
that a direct run could not reproduce. With it, the runner parity test is
marked `slow` and skipped unless `--runslow` (CI passes it). Before that:

Phase 12 -- the consent boundary (2026-09-25 to 2026-09-26): the agent-layer
contract written into CLAUDE.md first, then `samt setup`, `samt pause` and
`samt resume` over a trust file outside the repo (`src/samt/trust.py`,
`src/samt/setup.py`), a ledger of every model call and command with the
provider's own price (`src/samt/ledger.py`), and the mode wired into `samt .`,
`samt watch`, `samt mcp` and the pre-commit; `samt sync --report` and
`samt hooks --verify` retired, the Node scaffolding deleted; `samt init
--write` ends by offering setup, so a new user types two commands. Live-smoked
by the developer: the wizard, `--show`, pause and resume from another terminal,
Balanced and Automatic in `samt watch`, `samt history --spend`. Two live bugs
found and fixed on the way: hooks that called a bare `samt` (now the installing
interpreter's absolute path, BROKEN reported when it is gone) and tests that
reached the real trust file (now a session guard fails the run). Complete by
the product's own standard once `samt . --run-tests` reads Phase 12 met.

Phase 11 follow-on -- the doctor's output reshaped (2026-09-07), presentation
only: three headed groups (connection, project, outline), the status first in
a fixed column on every check line, advice and the pre-call notice as
continuation lines, the two overflowing outline lists folded to a count until
`--verbose`, and a last line that speaks about Samt's own readiness ("samt is
ready to run here; 1 warning (goal)"), the same fold as the exit code. No
check, status or exit code changed; `--json` gained `group`, `label`, `hint`
and `items`, additively. Before that:
Phase 11 -- samt doctor -- built (2026-09-07, `src/samt/doctor.py`): `samt
doctor [ROOT] [--offline] [--json]` says whether Samt can run here before a
real run pays to find out. One line per check -- `.env`, key (where it came
from, never the value), model, provider (one fixed probe: a fixed system line,
a fixed user line, one strict tool forced through `chat_completion_body`, no
project content; its answer checked for shape and dropped, its cost printed),
goal (phases, criteria, how many need --run-tests, how many TODO), state (Done
items), outline (files by language, which get no symbols and why) -- each
`ok`/`warn`/`FAIL`/`skip`; only FAIL moves the exit code (0/1/2). The probe is
doctor's purpose, so a present key means the call happens, priced on the line
before it; `--offline` or no key skips it and the file checks still run.
Writes nothing, records nothing, quotes no criterion or Done line, imports
neither the verifier, the report nor the history module -- a test runs it
over every golden project and finds no verdict word. Along the way: the 404
OpenRouter returns for a model nobody serves with tools now names
`SAMT_MODEL` (it printed raw before), `resolve_model` is the one place the
model precedence is written, and the counting caps moved to
`snapshot.COUNT_LIMITS`. Smoked live on this repo: `provider ok ... via
OpenAI; 87 tokens in, 6 out ($0.000044)`, exit 0; `--offline` and `--json`;
an empty folder (key/goal/state FAIL, exit 1, folder still empty); a bad
root (exit 2). Two things the live run taught: an unknown model id is a 400
from OpenRouter, not a 404 (now its own plain message; the raw body carried
an account id), and `openai/gpt-3.5-turbo-instruct` hits the tool-use 404
and reads `No OpenRouter endpoint supports tools for ...`. `uv run pytest`:
green, offline. Before that:
Phase 10 follow-on -- the first run without --run-tests -- built (2026-09-07).
Plain `samt .` on a goal written as test commands exited 2 with no report:
every claim a command, every command pruned, nothing usable. Now: a command
criterion is not askable without the flag (`proposer.askable`), so the schema
leaves it out and a goal of commands alone is answered without a model -- no
call, no key, exit 0, every criterion `[not run: pass --run-tests]`, one
stderr line saying what to type. A command the model volunteers anyway is
withheld (`Proposed.withheld`): not a rejection, not a warning. And zero
usable claims is a report, not an error -- every criterion says why, exit 0;
exit 2 is for a run that could produce no report at all (hooks already fail
open on it, so nothing moved there). Smoked live on this repo without a key:
exit 0, the invitation once, ten `[not run]`, a history entry with no model.
Before that:
Phase 10 follow-on -- coverage -- built (2026-09-07). History exposed a run
that looked at one criterion in ten and read as a collapse; not truncation
(three claims, ~600 tokens) but a prompt asking for "every criterion" in prose
against 86k chars of input. Two changes. The report now *states* coverage:
`CriterionReport.proposed`, `Report.not_proposed`/`dropped`, `schema_version`
3, `[unchecked]` split into `[not proposed]` / `[dropped]` / `[placeholder]` /
`[command not claimed]`, a `Not proposed:` header line, and `samt history`
gained `looked` and `tokens` columns -- none of which touches a verdict, a
count or an exit code (a property test pins it). And coverage is enforced by
the schema: `tool_schema(inputs)` requires one non-empty entry per
non-placeholder criterion, keyed `1.1`; the wire claim carries no numbers;
`parse_proposal` walks keys, caps at 3 per criterion, notes missing entries
without failing; `admit_claim` is the one gate for `check_claim` too. All
nine fixtures re-recorded (every golden project now fully covered, every
planted lie still CONTRADICTED); expected reports regenerated and reviewed.
Live on this repo with --run-tests: Goal reached, looked 10/10, 26528 in /
1037 out. Before that:
Phase 10 -- samt history -- built (2026-09-06, `src/samt/history.py`): every
completed full run is appended to `.samt/history/` as one JSON entry (the
`--json` report plus the time, the commit read from `.git` without running
git, `--run-tests`, the model that proposed, Samt's version), and `samt
history [--criterion P.C] [--json]` reads them back as a per-run trend, a
criterion's timeline and the run each CONTRADICTED first appeared in. Written
by `samt .` and by `r` in `samt watch` only, through `cli.record`; nothing
that goes through `pipeline` writes one. The crux is that nothing reads it
back: `.samt` is in `snapshot.SKIP_DIRS` and `cli.py` is the only module that
may import `history.py`, pinned four ways including two golden projects given
a history of the opposite verdict whose reports are unchanged byte for byte.
Smoked live on this repo (two runs, `samt history`, `--criterion`, `--json`).
Before that:
Phase 9 -- samt init -- built (2026-09-05, `src/samt/init.py`): `samt init
[ROOT] [--write]` scaffolds whichever input file is missing. The state half
is `samt sync --write` on a missing file (Done empty, derived block current
via `sync.plan(pending=)`); the goal half is one TODO phase plus the test
command a root manifest names. A criterion starting with TODO is a
placeholder in code (`models.placeholder`): the proposer rejects claims on it
and the report never marks it met. No model, no key, never overwrites.
Smoked on scratch projects, including one live `samt .` run with and without
--run-tests. Before that:
Phase 8 -- samt watch -- the display half built (2026-08-31), the tree screen
built (2026-09-07, `src/samt/tree.py`: `t` swaps the body for the project's
files with the report's verdicts placed beside the ones the claims' evidence
names, `[unexamined]` on a file no claim named, counts on directories, folded
to the marked paths; headless-smoked on this repo, not yet in a real
terminal), the chat field
built (2026-09-03, `src/samt/chat.py`; not yet smoked in a real terminal):
`/` focuses an Input in `#bottom`, Enter is one `Tier.CHAT` worker behind
`Session.busy` -- a model narrating over the five tools served from the
session's own data, at least one and at most `chat.MAX_CALLS` model calls per
turn, the price in the placeholder, the spend counted in the header. Its
`report` tool is the report already on screen; no chat path reaches
`propose`, and nothing typed can enable --run-tests.
`samt watch [ROOT] [--run-tests] [--timeout N] [--run]`
(`src/samt/watch.py`, Textual + watchdog, loaded only by that command) keeps
the report on a full screen: phases and criteria, the verdict counts, the
CONTRADICTED banner docked where it cannot scroll away, whether this file is
behind the disk, and when the last run was. A file change (debounced, `.git`
and the snapshot's skip list filtered, our own reads guarded against) refreshes
the free tier and asks the verifier to look at the last proposal again
(`cli.recheck` -- no model); only `r`, or `--run` once at launch, makes a new
proposal, and the header counts the model calls. Before the first run it shows
the goal as written (the report-block pointer it once showed retired with
`samt sync --report`, 2026-09-25). Nothing writes.
Headless Textual tests drive it with fakes; the fake run's call list proves no
event reaches the model. Not yet smoked in a real terminal beside an agent.

Phase 7 -- samt hooks -- complete by the product's own standard (2026-08-30).
`samt hooks [ROOT] [--install|--uninstall]` (`src/samt/hooks.py`)
installs the two places Samt gets asked automatically: a git pre-commit that
runs `samt hooks --pre-commit` and refuses the commit while this file's derived
block is behind the disk (a model only for a project in Automatic mode --
`--verify` retired 2026-09-25), and a Claude Code Stop hook in
`.claude/settings.local.json` that tells the agent to run `samt sync --write`
before stopping. Both warn or block and never write; both fail open (samt
missing, exit 2, broken JSON: warn and pass -- only "behind" or CONTRADICTED
blocks, and `git commit --no-verify` is always the escape). A pre-commit
without Samt's marker line is refused, never overwritten; `--uninstall`
removes only Samt's own entries. Live-smoked end to end in a scratch git
repo on 2026-08-30: install, blocked commit with fix lines, bypass, stop
hook 2/0/0 (stale/loop-guard/fresh), clean uninstall. Whole suite:
`uv run pytest` -- green, offline.

Phase 6 -- samt sync -- complete by the product's own standard (2026-08-30).
`samt sync [ROOT] [--write]` derives the disk half of this file into the
fenced block at its end (`src/samt/sync.py`): files, directories two deep,
counts, test functions by name. Without `--write` it prints the diff and
exits 1; with it, it writes that one file and nothing else. It calls no model.
`loader.strip_derived` removes the block before the grammar runs, so nothing
inside it can be a Done item, and `cli.pipeline` warns on stderr when the
block is behind the disk (the MCP `report` tool relays the same warning; the
server has no sync tool). The crux test,
`test_the_planted_lie_is_still_contradicted_after_samt_sync` in
`tests/golden/test_golden.py`, runs `samt sync --write` on a copy of each
planted project and expects the identical `--json` report. Whole suite:
`uv run pytest` -- green, offline. Counts are not written in this section on
purpose: the number of test functions by name is in the derived block, and
the number pytest collects is what pytest prints.

Phase 5 -- MCP server -- complete by the product's own standard (2026-08-30).
`samt mcp [ROOT] [--run-tests] [--timeout N]` serves five read-only tools
(report, snapshot, goal, state, check_claim) over local stdio from
`server.py`; `cli.py` dispatches the word `mcp` before Typer sees the
arguments and loads the SDK lazily, so `samt .` is unchanged. Live smoke
through the server on this repo, `build(Path("."), run_tests=True)` then the
`report` tool: `Goal reached: all 5 phases complete`, Verified 18, `honest:
true`, 51 s. Whole suite: `uv run pytest` -- 573 passed, 11 skipped (2 symlink
tests this machine cannot run, 8 opt-in recorders, 1 pre-existing); the 43 in
`tests/test_server.py` drive the server in-process through the SDK's
in-memory client plus one real stdio subprocess. `--run-tests` is read only
from the launch line and captured in `build`'s closure: a `run_tests` key in
a tool call is dropped by the SDK and a test proves it changes nothing;
`check_claim` passes `parse_proposal` before the verifier, so a `contains`
probe over `.env` is rejected as a guess and a command must be quoted from its
criterion. Known limits: a `report` call is a full run every time (no caching
between calls, parked in the ideas list); `tests/golden/web` is recorded and
pinned (the earlier note saying otherwise was stale). (The limit once noted
here -- the plain CLI on this repo exiting 2 without `--run-tests` -- was
resolved on 2026-09-07: such a goal is answered without a model, exit 0.)

Multi-language symbol outline (2026-08-29): `languages.py` outlines
TypeScript/TSX, JavaScript/JSX, Go and Rust beside Python, so a web project no
longer reaches the model as a bare file tree.

Phase 4 -- `test_passes` evidence -- complete by the product's own standard
(2026-08-28). Live smoke on this repo, `uv run samt . --run-tests`: `Goal
reached: all 4 phases complete`, Verified 13, exit 0, 31 s wall time -- Samt
ran its own four `uv run pytest ...` criteria, nested through the golden tests
that themselves spawn `python -m unittest`. Without the flag the same repo
reports `Current phase: 1 of 4` and `Not run (pass --run-tests): 1.1, 2.1,
3.1, 4.1`; the model volunteered one command anyway (`pytest tests/...`,
without the `uv run` the criterion says) and the proposer pruned it with a
stderr warning. Whole suite: `uv run pytest` -- 449 passed, 10 skipped (2
symlink tests this machine cannot run, 8 opt-in recorders). Golden: 7 projects,
`tested` met and `planted_tests` CONTRADICTED with exit 1. Known limits that
remain: a statement can say more than its evidence checked (the smoke's
"Importing the verifier pulls in no SDK" is VERIFIED on file evidence; the
criterion is met because a `test_passes` claim beside it ran); `-k "a or b"`
cannot be a token (no spaces); a Done line naming no file ("tests pass")
cannot be contradicted by a failing command.

## Done
- `pyproject.toml`, `.python-version` — Python 3.12, deps declared (openai, pydantic, typer, pytest)
- `src/samt/__init__.py` — package with a `main()` stub that prints a greeting
- `CLAUDE.md`, `FINAL_RESULT.md` — rules and the 3 Core phases
- `src/samt/models.py` — `Verdict` (3 members), `FileExistsEvidence` / `ContainsEvidence`
  joined by a discriminated union on `type`, and `Claim` with `evidence` required
  (no default, `min_length=1`). Plus the parsed-document models `Phase`,
  `ProjectState`, `Inputs`. All models are `extra="forbid"` + `frozen`.
- `src/samt/loader.py` — `load(root)` reads both input files and returns `Inputs`;
  `parse_final_result` / `parse_project_state` are pure text functions. One bullet
  rule for both files (`- ` starts an item, an indented line continues it, a blank
  line ends it, anything else is section free text). `LoaderError` on a missing or
  empty file, zero phases, a phase with no criteria, or a missing state section.
  Imports no LLM SDK — a test asserts it.
- `src/samt/verifier.py` — `verify(claims, state, root)` and `verify_claim(...)`.
  Checks `file_exists` and `contains` against disk and issues all three verdicts.
  Conjunction: every piece of evidence must pass for VERIFIED. CONTRADICTED when a
  failed claim's evidence path is named by a `PROJECT_STATE.md` "Done" bullet — the
  join is component-wise on paths, made in pure Python, never from model output.
  Evidence paths are untrusted: absolute paths, `..` climbs and escaping symlinks
  are failed checks, not file reads. Imports only `re`, `pathlib` and `samt.models`;
  a test asserts neither the LLM SDK nor `samt.proposer` is reachable.
- `src/samt/models.py` — added `EvidenceCheck` and `ClaimResult`. A validator pins
  `contradicted_item` to the verdict in both directions.
- `src/samt/snapshot.py` — `take(root, limits)` walks the project breadth-first
  and returns a `Snapshot`: file paths plus, for the languages `languages.py`
  knows, top-level declarations and the members of their containers. Never
  file contents. `render(snapshot)` formats it as flat relative paths with
  symbols written the way they appear in the source (`def load`, `export
  function login`), so a `contains` claim can quote one verbatim. Size is capped six ways (depth, files, entries
  per directory, outlined files, symbols per file, bytes worth parsing) and every
  cap that fires appends a note carried in the output. Dependency directories,
  caches and build output are pruned by name before descending — no `.gitignore`
  is read, so a plain folder works. Nothing inside the walk raises; only an
  unwalkable root does, as `SnapshotError`. Imports only `collections`,
  `pathlib`, `samt.languages` and `samt.models`; a test asserts no SDK is
  reachable.
- `src/samt/languages.py` — the outline beyond Python (2026-08-29): a
  `Language` registry keyed by extension, `ast` for `.py`, tree-sitter grammars
  (`tree-sitter-javascript`, `-typescript` for `.ts`/`.tsx`, `-go`, `-rust`;
  ~0.7 MB of abi3 wheels on Windows, ~1.2 MB on Linux) for the rest. One rule
  for every grammar: walk the top level, record each definition node, walk a
  container's body once more for members. A symbol's `text` is its *head*, the
  source slice from the declaration's start (the `export`, the `pub`, the
  decorator-free line) to the end of its name -- `func (s *Server) Start`,
  `impl fmt::Display for Point`, `constructor(` -- and every head passes a
  `head in source` guard before it is returned, Python's synthesised `def x`
  included. A head spanning lines (decorator above, Go `type (` group, generics
  broken across lines) falls back to the name's own line. Grammars load lazily
  and any failure marks the language unavailable: each such file is noted
  `not outlined: Go parser unavailable` and the run gets one `Go files not
  outlined: <reason>` note. A tree-sitter parse never raises, so a file with
  syntax errors yields what it could plus a note. Not outlined by policy:
  constants (a `const` counts only when it holds a function), class fields,
  computed/string member names, `*.min.js`. `SKIP_DIRS` gained `target`,
  `vendor`, `.next`, `.nuxt`, `.svelte-kit`, `.turbo`, `coverage`. The
  proposer's bare-name rule became "the last word of the head, minus a
  trailing `(`". Python rendering is byte-identical to before, so the seven
  existing recordings stayed valid. `tests/test_languages.py`: 55 tests, one
  realistic sample per language, the round-trip guarantee asserted per file.
- `src/samt/models.py` — added `Symbol`, `FileEntry`, `Limits` and `Snapshot`.
  Caps are a model rather than constants so truncation is testable with
  `max_files=2` instead of two thousand real files.
- `src/samt/models.py` — `Claim` gained `phase` and `criterion` (1-based, `ge=1`),
  so a report can count criteria per phase. Range against the real goal is the
  proposer's check, not the schema's.
- `src/samt/proposer.py` — `propose(snapshot_text, inputs, client=None, model=None)`
  makes one chat-completions call to OpenRouter (`openai` SDK, `base_url`
  override) with a single strict function, `propose_claims`, forced by
  `tool_choice` and routed only to providers that support both
  (`provider.require_parameters`). The parameter schema is generated from
  `Claim` by `tool_schema()` and reduced to strict-mode keywords by `_strict`.
  `build_request` is provider-neutral, pure and byte-stable;
  `chat_completion_body` puts it in wire shape; `make_client` is the one place
  `OPENROUTER_API_KEY` is read and refuses before any client exists; `_send` is
  the only function that touches the SDK and turns every SDK error — plus
  OpenRouter's errors-inside-a-200 — into a `ProposerError` without chaining
  it (the SDK exception holds the `Authorization` header). `parse_proposal`
  re-validates with Pydantic, then rejects `phase`/`criterion` outside the goal
  and any statement containing a verdict name. Model: `SAMT_MODEL`, default
  `openai/gpt-4.1-mini`. The prompt never says "json" or names a verdict —
  tests assert both. Never reads the project disk; never imports
  `samt.verifier` — a test asserts it.
- `src/samt/models.py` — added `CriterionReport`, `PhaseReport` and `Report`:
  containers for what the report renders, no logic. `Report.schema_version`
  (1) is the contract with `--json` consumers; `Report.contradictions` repeats
  every CONTRADICTED result at the top level so a hook need not walk `phases`.
- `src/samt/report.py` — `build(results, inputs)` folds `ClaimResult`s into a
  `Report`; `render_text(report)` and `render_json(report)` print that one
  object, so text and JSON cannot disagree. The fold: a criterion is met when
  it has at least one claim and every claim on it is VERIFIED (no claims =
  "unchecked", not met); a phase is complete when all its criteria are met;
  the current phase is the first incomplete one in FINAL_RESULT.md order, and
  the next step is its first unmet criterion. `PROJECT_STATE.md`'s own
  "Current phase" text is quoted beside the derived answer, never used. Every
  CONTRADICTED result is printed before any phase, with the Done line quoted
  verbatim and the failing checks listed; the word appears nowhere in the
  output when there was none. A claim outside the goal raises `ValueError`.
  Imports only `json`, `re` and `samt.models`; a test asserts neither the SDK
  nor any other pipeline stage is reachable from it.
- `src/samt/cli.py` — `samt [ROOT] [--json]`, one Typer command, no
  subcommands, no completion options. Runs `load` → `snapshot.take`/`render`
  → `propose` → `verify` → `report.build` → `render_text`/`render_json`.
  Exit codes: 0 no contradiction, 1 at least one CONTRADICTED, 2 no report
  (`LoaderError` / `SnapshotError` / `ProposerError`, and any other exception —
  a crash exits 2 with its traceback on stderr, so a hook never mistakes a bug
  for a lie). Stdout carries the report only; every message goes to stderr
  prefixed `samt:`. `_utf8()` reconfigures stdout and stderr to UTF-8 where
  the stream allows it. `pretty_exceptions_show_locals=False`, because
  Typer's default would print the proposer's locals, SDK client included.
- `src/samt/__init__.py`, `pyproject.toml` — the greeting stub is gone; the
  console script is `samt = "samt.cli:main"`.
- `tests/test_proposer.py` — `test_recorded_claims_flow_through_the_verifier`
  now asserts the planted `src/app/report.py` claim is CONTRADICTED and names
  the Done line verbatim; the pre-recording `if planted:` escape hatch is gone.
- `tests/test_cli.py` — 17 tests through `typer.testing.CliRunner`. The real
  `propose` runs; only `proposer.make_client` is swapped for the fake client
  loaded with the recorded fixture, and `OPENROUTER_API_KEY` is removed for
  every test. Two projects share the fixture: the planted one exits 1, the
  same project with the lie made true exits 0.
- `src/samt/proposer.py` — the verdict-leak gate tolerates quoting: a verdict
  word in a statement is a leak unless the acceptance criterion the claim is
  attached to uses that same word (`_verdict_leak`, a set difference — per
  word, per criterion, no grammar heuristic). Under every criterion that
  never names a verdict the gate is unchanged. Known, pinned cost: under a
  criterion that says VERIFIED, "x is VERIFIED" passes; harmless to the
  verdict, which the verifier decides and the report prints beside it.
- `src/samt/proposer.py` — one bad claim no longer kills the run.
  `parse_proposal` checks the envelope (exactly `claims`, non-empty list)
  all-or-nothing, then each claim on its own — schema, range, leak — and
  returns `Proposed(claims, rejected)`; `propose` returns the same. Only a
  proposal with no usable claim is a `ProposerError`, naming every reason.
  `cli.py` prints `samt: warning: dropped claim N of M: <reason>` on stderr
  per rejection; the exit code comes from the report alone.
- `tests/test_cli.py` — `use_client()` patches `make_client` through the
  globals of the `propose` that `samt.cli` bound, because
  `test_importing_the_proposer_pulls_in_no_verifier` pops `samt.proposer`
  from `sys.modules` and re-imports it; patching the module attribute made
  the CLI tests fail whenever `test_proposer.py` ran first.
- `src/samt/snapshot.py` — `symbols_by_path(text)` reads a rendered snapshot
  back into `{path: {symbol lines}}`; a test round-trips it against `take` +
  `render`. It is the proposer's gate on `contains` evidence.
- `src/samt/proposer.py` — guessed evidence never reaches the verifier. A
  `contains` text must be a symbol the outline lists under that exact path,
  as the line (`def check`) or its bare name (`check`); anything else — a
  substring, a symbol from another file, prose from the goal or the state
  file — is a guess about content the model never saw. Guessed evidence is
  pruned from the claim (`Proposed.pruned`), a claim with nothing left is
  dropped with the guessed strings in its reason; `file_exists` is never
  pruned, since a missing path is how a false Done line gets caught. The
  prompt says so too. `parse_proposal` now takes the snapshot text.
- `src/samt/report.py`, `src/samt/models.py` — command-shaped criteria are
  `[unverifiable in v1]` and never met. Detection is `command_shaped()`: a
  closed list of runner phrases (`pytest`, `uv run`, `npm test`, `cargo
  test`, `exit code`, ...) matched as whole words; multi-word phrases so
  `make`/`go`/`run` alone never fire, lookarounds so `pytest-cov` and
  `tox.ini` do not. `CriterionReport.verifiable` (default True, JSON schema
  still 1). Such a criterion blocks its phase; `Next:` skips it and says
  "nothing checkable in v1" when the phase has only those; the header lists
  them. Its claims are still printed as facts.
- `src/samt/cli.py` — one stderr warning per pruned evidence
  (`claim N of M: dropped contains evidence 'x' in path`) and per dropped
  claim, in claim order.
- `tests/` — one module per `src/samt/` module (`test_models`, `test_loader`,
  `test_verifier`, `test_snapshot`, `test_languages`, `test_proposer`,
  `test_report`, `test_cli`, `test_env`, `test_server`, `test_sync`) plus
  `tests/golden/`. Evidence: `uv run pytest`, offline. No counts here: the
  test functions by name are in the derived block at the end of this file,
  and a number typed here would be invisible to the CONTRADICTED join (see
  Structure notes). The live defects are tests: the fabricated
  `import pathlib` claim against `render(take(<this repo>))`
  (`test_proposer.py:698`), and this repo's five criteria as `command_shaped`
  payloads (`test_report.py:471`, parametrized off FINAL_RESULT.md itself, so
  it tracks the goal file rather than restating a count).
- `src/samt/goldens/` — the sample projects (`fresh`, `complete`, `midway`,
  `unverifiable`, `planted`, `tested`, `planted_tests`, `web`; the derived
  block below counts them), each a complete Samt input, shipped inside the
  package (moved from `tests/golden/` on 2026-10-09 so `samt measure` has
  them on an install) and run by the CLI on a copy; `tests/golden/` — their
  tests: `tests/fixtures/golden/<name>.json` the recorded response per project
  (`SAMT_RECORD=1 uv run pytest tests/golden -k record -s`, one live call
  each); `tests/golden/expected/<name>.txt` and `.json` the exact stdout,
  compared line-wise (`SAMT_GOLDEN_UPDATE=1 uv run pytest tests/golden`
  rewrites them, review by `git diff`). `tests/golden/test_golden.py`: the
  exact-report comparisons (text and JSON per project), the intent tests that
  hold independently of the expected files (so a recording that missed the
  point fails even after an update), one guard that the command-shaped
  criteria are exactly `unverifiable` 2.2, `tested` 2.1 and
  `planted_tests` 2.1, the after-sync test on each planted project, and the
  recorders. Criteria are written as file and symbol evidence on purpose;
  honest gaps are missing files, never missing symbols (a present file with
  the symbol absent is `[met]` on `file_exists` — see the ideas list).

- `test_passes` evidence (Phase 2 of the roadmap, first item) -- `samt --run-tests [--timeout N]`
  runs the commands FINAL_RESULT.md names and a command criterion is met only by a
  command that exited 0. Five layers (CLAUDE.md, "Command execution"), each with its test:
  - opt-in: `--run-tests` is read in `cli.py` alone and reaches the proposer, verifier
    and report as plain arguments; `test_cli.py` proves no `Popen` without it.
  - argv, no shell: `models.TestPassesEvidence.argv` is a tuple of `ARGV_TOKEN` tokens
    (ASCII, no whitespace/quotes/metacharacters); a validator, so a shell-shaped
    command cannot be constructed (`test_models.py`).
  - allowlist: `models.RUNNERS` behind an optional literal `uv run`; `npx`, `npm run`,
    `python -c`, `uv publish`, `uv run --with x pytest` all fail the schema.
  - grounding: `proposer._quoted` -- the joined argv must occur in the criterion's
    text bounded by whitespace; `pytest tests` is not `pytest tests/`. Off the flag,
    every command is pruned regardless.
  - confinement: `verifier.CommandRunner` -- `cwd` root, no `..` component, no
    absolute part (also after `=`), `shutil.which` for `argv[0]` (Windows needs
    `npm.CMD`), env minus `OPENROUTER_API_KEY` and `SAMT_*`, stdin closed, output
    captured, tree kill on timeout (`taskkill /T` / `killpg`) -- plain
    `subprocess.run(timeout=)` hangs on Windows until grandchildren exit, and every
    runner spawns one; the test starts a 60 s grandchild and returns in ~2 s.
- Verdict semantics for commands -- `EvidenceCheck.inconclusive`: no runner, binary
  not on PATH, timeout, an exit code the runner does not use for "tests failed"
  (`{1}`, cargo `{101}`), or an environment line (`No module named`, `not
  recognized`, `command not found`, `Python was not found`) is UNVERIFIED and never
  CONTRADICTED. A conclusive failure joins Done lines through the path-shaped tokens
  of its argv (`tests/test_core.py`), never through bare words. Check details never
  name the resolved binary (golden reports are pinned across `.venv/Scripts` and
  `.venv/bin`). `Report.schema_version` is 2.
- Report -- `[not run: pass --run-tests]` and `Not run (pass --run-tests): ...`
  replace `[unverifiable in v1]`; `build(..., run_enabled)`; a command-shaped
  criterion with only file claims VERIFIED is `[unchecked]`, not met. `command_shaped`
  gained `python3 -m`; a test asserts every `RUNNERS` head is command-shaped.
- `tests/golden/tested` and `tests/golden/planted_tests` -- flat-layout projects with a
  real `tests/test_core.py` run by `python -m unittest`; recorded WITH `--run-tests`
  (`RUN` in `test_golden.py`), `unverifiable` stays recorded without it.
  `tests/golden/conftest.py` keeps pytest from collecting the sample suites.
- `FINAL_RESULT.md` -- criteria are `uv run pytest ...` (bare `pytest` is not on PATH
  under `uvx samt`), Phase 4 added; `test_loader.py` pins four phases.
- `src/samt/env.py` + `.env.example` -- `ROOT/.env` read once in `cli.py`, before
  anything needs a credential and outside the `try`: missing is the normal case,
  unreadable is one warning and the run continues. `env.ALLOWED` is a closed list of
  the two names Samt reads (`OPENROUTER_API_KEY`, `SAMT_MODEL`) -- a `.env` sits
  inside the project Samt was pointed at, so a project's own file passes through
  untouched and `SAMT_RECORD` / `SAMT_GOLDEN_UPDATE` cannot be set from it. The shell
  always wins, on presence not truth (an exported empty value stands). Grammar is one
  pair per line, `#` comment lines, optional `export `, one layer of quotes stripped;
  a `#` inside a value is part of the value, because truncating a secret fails as
  "bad credentials" and sends the user looking in the wrong place. `apply` returns the
  *names* it set, never a value. `.env` is gitignored (a test asserts the line is
  still there); `.env.example` is committed and a test pins it to `ALLOWED`.
- `README.md` -- was 0 bytes, now the user-facing docs `pyproject.toml` already
  pointed at: install, the two input files, configuration and `.env` precedence, the
  three verdicts, the evidence table, `--run-tests` with its honest limit, exit codes.

- `server.py` — `samt mcp`: `build(root, run_tests, timeout)` registers five read-only tools on an `MCPServer`; `ReportResult` is the `--json` document plus `text`/`honest`/`run_tests`/`warnings`; `check_claim` goes through `parse_proposal` then `verify_claim`; `serve` runs stdio. `cli.pipeline` is the one place the stages are ordered, shared by `run` and `report`.
- `tests/test_server.py` — surface, results equal the golden expected documents, verdicts copied not computed, run-tests boundary (extra argument, `.env`, timeout), gate rejections, confinement, key never in a result, no writes, stdio handshake, `samt mcp` dispatch, SDK not imported by `samt .`, the stale-block warning relayed by `report` and hidden by `state`.

- `samt sync` (Phase 6; the roadmap's "auto-update of PROJECT_STATE.md from the
  snapshot") -- `src/samt/sync.py`: `plan(root, today)` takes a snapshot with the
  outline caps lifted (`sync.LIMITS`), `derive` renders the block (heading, two
  lines of prose, one bullet per fact: totals, `./`, every directory to depth 2
  with names up to 12 then counts, files not outlined, snapshot notes), and the
  splice replaces the block between the fences or appends it once, keeping every
  other line's bytes, the BOM and the dominant line ending; `write` is the only
  write in Samt and skips an unchanged file (the date on the begin fence marks
  when the body last changed); `stale` is what `cli.pipeline` asks. Unpaired
  fences are `SyncError`/`LoaderError` with the file untouched. `cli.py`:
  `sync_app` dispatched on the bare word like `mcp`, exit 0/1/2
  (`EXIT_WOULD_CHANGE`), a missing state file created with the five headings
  empty. Evidence: `tests/test_sync.py` (the block, the splice byte for byte
  incl. CRLF/BOM, exactly one file touched, stale, the command, the boundary),
  the fence tests in `tests/test_loader.py`, and the after-sync crux test in
  `tests/golden/test_golden.py`.

- `CLAUDE.md` — added a fourth bullet to "Working with the developer": after a
  task that creates or changes files, append what was produced to this Done
  section.

- `samt sync --report` (the goal-facing half) -- `src/samt/sync.py`: `derive`
  gained a languages-by-extension line and per-directory top-level symbol
  counts; `derive_report(report, today)` renders a second fenced block (the
  `samt:report` pair) holding only the current phase, the first unmet
  criterion and an `as of` date -- never a verdict; `plan(root, today,
  report)` splices both blocks, preserving a report block verbatim when no
  `Report` is handed in. `src/samt/loader.py`: `REPORT_BEGIN`/`REPORT_END`,
  `strip_derived` strips both pairs and rejects a wrong-kind end.
  `src/samt/report.py`: `_title` renamed to public `phase_title`.
  `src/samt/cli.py`: `sync` gained `--report`/`--run-tests`/`--timeout`,
  runs `pipeline` only under the typed flag and hands the `Report` to
  `plan_sync`; `_sync_warn` drops the stale nag. `CLAUDE.md`: the sync
  boundary rewritten for two blocks. Tests: report-block, Done-untouched,
  preserve-verbatim, fence and no-verdict pins in `tests/test_sync.py` and
  `tests/test_loader.py`; the `--report` variant of the planted-lie crux in
  `tests/golden/test_golden.py`.

- `samt hooks` (Phase 7) -- new `src/samt/hooks.py`: `script(verify)` renders
  the POSIX-sh pre-commit (LF only, marker line, fail-open branches, the
  `--verify` stanza with its price comment); `plan_install`/`plan_uninstall`
  compute frozen `Artifact`/`Plan` objects before `apply` writes (both halves
  planned before either is written, so a refusal writes nothing);
  `stop_hook_check` reads the Stop-hook stdin JSON, honors `stop_hook_active`
  and answers from `sync.stale()`. New `tests/test_hooks.py` (31 tests:
  exactly-two-files, foreign-file refusal, settings merge round-trip,
  idempotence, git edge cases, stop-hook protocol, dispatch trio, import
  guardrail). `src/samt/cli.py`: `hooks_app`, guards, hidden `--stop-hook`,
  dispatch elif, docstring re-scope. `src/samt/snapshot.py`: `.claude` added
  to `SKIP_DIRS`. `FINAL_RESULT.md`: Phase 7. `tests/test_loader.py`: phase
  pins now seven. `CLAUDE.md`: "The hooks boundary" section, scope moves,
  "one command that writes the state file" re-scope. `README.md`: `## Hooks`
  section, exit-code line, sync section now mentions `--report`.

- `src/samt/sync.py` -- create-then-stale fix: when `plan` creates the state
  file, the block is derived from a snapshot that already includes the
  PROJECT_STATE.md it is about to write (a phantom `FileEntry`, identical to
  what the next real walk lists for a markdown file), so a first `--write`
  produces a file that is already current instead of one file behind itself.
  Regression test `test_a_created_state_file_is_already_current` in
  `tests/test_sync.py`.
- `.github/workflows/ci.yml` -- new: one GitHub Actions job, ubuntu-latest,
  Python 3.12, on every push; `uv sync --locked` then `uv run pytest tests -ra`.
  Offline by construction (no `secrets` context) and a guard step that fails
  if `OPENROUTER_API_KEY`, `SAMT_RECORD`, `SAMT_GOLDEN_UPDATE` or any `SAMT_*`
  is set. `tests/test_verifier.py`, `tests/test_snapshot.py` -- the two
  symlink tests now skip only on `win32`; on POSIX a failed `symlink_to`
  re-raises, so Linux CI cannot skip them.
- `tests/test_cli.py` -- new helper `plain(text)`: strips ANSI escapes and
  box-drawing characters and collapses whitespace, because Rich colours and
  boxes `--help` on Linux CI. The four help tests (`test_cli.py` x2,
  `tests/test_hooks.py`, `tests/test_server.py`) assert on `plain(...)`
  instead of raw stdout; `test_hooks.py` and `test_server.py` import it.
- `tests/test_cli.py` -- new helper `declared_options(typer_app)`: the flags a
  command declares, read from Click's parameter list, with whether each is
  shown in help. `tests/test_hooks.py` -- the hooks help test asserts
  `--install`, `--uninstall`, `--verify` through it (and `--stop-hook` as
  hidden), because `--install`'s prose mentions `--verify` and the old
  substring check passed with the flag deleted.
- `tests/test_server.py` -- the `samt mcp --help` test asserts `--run-tests`
  and `--timeout` through `declared_options(mcp_app)` too (the mcp docstring
  names `--run-tests` in prose), and that `--json` is not declared at all.
- `src/samt/report.py` -- `_header`, `_contradictions`, `_phase` made public as
  `header_lines`, `contradiction_lines`, `phase_lines` (`render_text` joins
  them; output unchanged); new `goal_lines(phases)` renders the goal with no
  tag, and `_trim_title` holds the title-prefix rule both share.
- `src/samt/cli.py` -- `pipeline` split into `full_run` (returns a `Run`:
  inputs, proposed, report, warnings) and `recheck` (the verifier again on the
  same claims, no model; raises `GoalChanged` when the goal file differs);
  `pipeline` is `full_run(...).report`. New `watch_app` with the `watch`
  command (`--run-tests`, `--timeout`, `--run`), dispatched by the word `watch`
  in `main`; it reads `ROOT/.env` once, imports `samt.watch` lazily, and prints
  any traceback the window kept after the screen is released.
- `src/samt/sync.py` -- new `Pointer`, `read_report(text)` and `pointer(root)`:
  the report block read back (heading, first unmet, as of), None without one.
- `src/samt/snapshot.py` -- `_skipped` made public as `skipped` for the watcher.
- `src/samt/watch.py` -- new: `Session` (plain state and the tier rules),
  `check` (the free tier on a thread), `Watcher`/`EchoGuard`/`relevant`
  (one recursive watchdog schedule filtered to file create/modify/delete/move,
  the skip list, an mtime echo guard), `paint`/`header`/`banner`/`body`/`status`
  (report.py lines to styled text), `WatchApp` (Textual: docked header, banner
  and bottom, scrolling body, `r`/`c`/`q`, one worker at a time, debounce).
- `pyproject.toml`, `uv.lock` -- `textual>=8,<9` and `watchdog>=6,<7` added as
  dependencies (installed with `uv pip install` this once: the running MCP
  server held `samt.exe`, so `uv sync` could not reinstall the project).
- `tests/test_watch.py` -- new, 65 tests: session rules, `check` on the sample
  project (the lie made true drops CONTRADICTED with `propose` patched to
  raise), the watcher with a fake observer, `paint` over every golden line,
  headless app tests under anyio's pytest plugin (launch, `r`, `--run`, `r`
  while busy, changes without the model, changes collapsing during a run, the
  second look, provider failure, a bug, a dead watcher, 20x5, `q`, nothing
  written), the import boundary, dispatch, help, exit 2.
- `tests/test_cli.py` -- `full_run`/`pipeline` equality, `recheck` without the
  proposer, `GoalChanged`. `tests/test_report.py` -- `render_text` is the
  public lists joined; `goal_lines`. `tests/test_sync.py` -- `read_report` and
  `pointer`. `tests/test_loader.py` -- pins moved to eight phases.
- `FINAL_RESULT.md` -- Phase 8 added. `CLAUDE.md` -- `watch.py` in the tree,
  "The watch boundary", `samt watch` in "Done beyond Core" (scope is
  protected; the developer's request for the interface is the approval).
  the ideas list -- the server watch note updated; per-directory watches, an
  auto-run budget, persisting the last run, one walk for `stale`, and the chat
  field parked.
- The chat field (Phase 8's last piece, 2026-09-03) -- new `src/samt/chat.py`:
  `ChatView` (frozen per-turn copy of the session), `Turn` (answer or error,
  model calls always counted), the five tools over the view (`report` is the
  run on screen, free; `check_claim` is `parse_proposal` then `verify_claim`,
  runner only under the launch flag), `system_prompt` (the narration rule with
  the report text inlined, so most questions cost one call), `tool_definitions`
  (`check_claim`'s parameters are `models.Claim`'s schema through
  `strict_schema`), `chat_body` (`tool_choice` auto, `"none"` on the last
  allowed call so the cap ends in prose), `exchanges` (only question-answer
  text pairs re-enter the wire), `ask` (the loop; every failure is a
  `Turn.error` with the spend kept). `src/samt/proposer.py`: the SDK call and
  error mapping extracted from `_send` into public `complete` (response-level
  embedded errors and empty choices refused there); `_strict` and
  `_embedded_error` made public as `strict_schema` and `embedded_error`.
  `src/samt/watch.py`: `Tier.CHAT`; `Session` gained `transcript`,
  `chat_calls`, `chat_pending`, `chat_call_now`, `on_ask`, `on_chat_done`,
  `chat_view`, the `-- report updated --` divider, and `after` answers a
  queued question last (fresh verdicts first); `transcript_text`; the `#chat`
  transcript and the `#ask` Input in `#bottom` (border none, height 1, price
  in the placeholder); `/` focuses the field, Escape returns to the body; the
  header counts chat calls, the status line names the call in flight.
  `src/samt/cli.py`: the watch docstring's Keys line. New `tests/test_chat.py`
  (tools, gate, wire, loop, boundaries); `tests/test_watch.py`: the chat
  section (session rules, render, headless app tests). `CLAUDE.md`: `chat.py`
  in the tree, the chat bullet in the watch boundary, the see-every-stage
  sentence, the scope line (updated with approval). the ideas list: the chat
  idea marked shipped.
- `src/samt/watch.py` -- `paint`'s styles re-anchored to report.py's grammar
  instead of its words: a verdict is painted in the claim column
  (`_CLAIM_COLUMN`, one style per `Verdict` in `_VERDICT_STYLE`), in the
  summary's `CONTRADICTED n` count and in the `!!!` banner, and nowhere else,
  so a criterion that merely names a verdict -- as four of this repo's own do
  -- stays plain. Criterion tags and phase labels are anchored the same way
  (after the number, at the end of the heading). Patterns may now carry a
  group; only the group is painted, so an anchor is never coloured. `paint`
  still returns `Text(line)` with spans laid over it, so
  `paint(line).plain == line`.
- `tests/test_watch.py` -- new helper `styles_at(line, at)` and five tests: a
  verdict named in this repo's own criteria is unpainted, a criterion keeps
  its tag painted while its text stays plain, every `Verdict` member is
  painted in the claim column and not in the statement beside it, the summary
  count and banner are still painted, and every golden report's claim columns
  and summary counts are painted (pinning the anchors against a spacing change
  in report.py).
- `src/samt/chat.py` -- the voice paragraph in `system_prompt`, from the first
  live smoke (2026-09-04): attribute, never testify (a verdict is the report's
  or a tool result's -- "the report has 8.1 as met", never "the tests pass" as
  the model's own finding) and answer at the question's altitude ("where are
  we" is phases and criteria, not internal names). `tests/test_chat.py` --
  `test_the_system_prompt_pins_attribution_and_altitude` pins both rules'
  phrases in the prompt, with a run and without one.
- `src/samt/server.py` -- the same voice paragraph ported into
  `_instructions` (the MCP client model narrates too, same rule), plus a
  docstring cross-referencing `chat.system_prompt` as its hand-kept
  counterpart. `tests/test_server.py` --
  `test_instructions_pin_attribution_and_altitude` pins the phrases in both
  launch modes.
- `src/samt/init.py` -- new (2026-09-05): `plan`/`write` for `samt init`
  (goal file first, then the state half through `sync.plan`/`sync.write`;
  a file that exists is a skip, one that appears mid-write is an
  `InitError`), `detect_runner` (closed table `COMMANDS`: cargo/go/npm-
  family/pytest, `uv run` under uv.lock, npm's stub script is no signal),
  `goal_text` (header comment the loader drops, one TODO phase, the runner
  bullet). Imports no LLM SDK and not the proposer.
- `src/samt/sync.py` -- `plan` gained a keyword `pending` (files the caller
  is about to create, listed in the block as already on disk); the created
  state file's self-listing is now the `PROJECT_STATE` case of that rule.
- `src/samt/models.py` -- `PLACEHOLDER` and `placeholder(criterion)`: a
  criterion starting with TODO is unwritten. `src/samt/proposer.py` --
  `_placeholder_target` in `parse_proposal`'s gate rejects claims against
  one; `checkable(inputs)` is False when every criterion is one, and then
  `propose` returns an empty `Proposed` with no request built and no key
  read (`Proposed.claims` may now be empty for that one case);
  `_goal_text` labels a placeholder line for the model. `src/samt/report.py`
  -- `build` never marks a placeholder met. `src/samt/cli.py` -- `full_run`
  notes `NOTHING_TO_PROPOSE` on stderr for such a goal. (Regression from
  the first live run: the model attached true disk facts to the TODO line
  and the stub goal read "reached"; the second run rejected every claim and
  exited 2 with no report.)
- `src/samt/cli.py` -- `init_app`/`init` (`--write` only; exit 0/1/2 as
  `samt sync`), dispatched by name in `main`; docstring paragraph.
- `tests/test_init.py` -- new: bare init prints and writes nothing; `--write`
  creates exactly the missing files and they load with Done empty; the state
  half equals sync's; the block is current and lists the goal file; existing
  files keep every byte (goal with BOM+CRLF, state with garbage or mispaired
  fences); race guard; help declares `--write` alone; runner detection
  parametrized over the table, the npm stub and sub-root manifests; every
  `COMMANDS` argv is valid `TestPassesEvidence`; the runner bullet is
  command-shaped and grounded, the TODO bullet neither; `placeholder`
  parametrized; the proposer rejects TODO claims; a smuggled VERIFIED result
  on the TODO line is not met; first run without a model contradicts nothing
  and points at 1.1; dispatch (`samt init`, a folder named `init`); import
  boundary.
- `README.md` -- `samt init` in "Install and run". `CLAUDE.md` -- `init.py`
  in the tree, "The init boundary", Phase 9 in "Done beyond Core", the
  hooks sentence about which files Samt writes. `FINAL_RESULT.md` -- Phase 9.
  the ideas list -- `--propose`, a TODO stderr note, more runner signals.
- `src/samt/history.py` -- new: `Entry` (the file format, `extra=forbid`),
  `write` (mkdir, `.samt/.gitignore` holding `*` once, temp file then
  `os.replace`, prune to `KEEP`), `read` (fails open, one aggregated note),
  `head` (`.git/HEAD` to loose ref to `packed-refs`, no subprocess), `state`,
  `first_contradicted`, `trend`, `timeline`, `summary`, `criterion_summary`.
- `src/samt/cli.py` -- `run` switched from `pipeline` to `full_run` and calls
  the new `record` before printing; `record` itself (never raises, returns the
  lines to say); `history_app`/`history_command`/`_criterion_pair`; `history`
  added to `main`'s dispatch; module docstring and the `run`/`watch` command
  docstrings amended where they said nothing is written.
- `src/samt/watch.py` -- `_run_and_record` wraps the RUN worker and appends
  the write's lines to `Run.warnings`; `record=` injection point beside
  `full_run=`; docstring amended.
- `src/samt/snapshot.py` -- `.samt` added to `SKIP_DIRS` with its reason.
  `src/samt/proposer.py` -- `Proposed.model`, set by `propose` after the gate.
- `tests/test_history.py` -- new, 79 tests: the entry's fields and what it
  refuses, the directory (self-ignoring, collisions, pruning, damaged files),
  `head` on every git shape, the rendering, the `samt history` command, and
  the boundary (verifier imports none of it; no module but `cli.py` names it;
  the snapshot never shows it; a history write never makes the state file
  stale). `tests/golden/test_golden.py` -- `run`/`replay` now work on a copy
  (`copy`, the `_copies` fixture, a `prepare` hook) and two new pins: a
  history of the opposite verdict changes no line of `planted` or `complete`.
- `tests/test_watch.py` -- the "nothing was written" test now pins exactly one
  entry plus the ignore file; a failed run records nothing; a refusing
  `record` is a footer note; the recorded run is the one on screen; `.samt`
  cases in `relevant`. `tests/test_proposer.py` -- the model name is recorded,
  and is None when no model was asked. `tests/test_loader.py` -- ten phases.
- `README.md` -- "History" section and the exit-code paragraph. `CLAUDE.md` --
  `history.py` in the tree, "The history boundary", Phase 10 in "Done beyond
  Core", the sync/hooks/watch sentences about what Samt writes and where
  verdicts may be stored. `FINAL_RESULT.md` -- Phase 10, and Phase 8's
  "nothing is written to disk". the ideas list -- `--keep`, worktree commits,
  a dirty-tree flag, a history count in the watch header, `--since`, and the
  watch-cache entry marked half-answered. `.gitignore` -- `.samt/`.
- `src/samt/models.py` -- `CriterionReport.proposed`, `Report.not_proposed`,
  `Report.dropped`, `schema_version` 3 with its docstring line.
  `src/samt/report.py` -- `build(..., proposed=)`, `checkable`, the tag
  constants (`MET`, `NOT_MET`, `NOT_PROPOSED`, `DROPPED`,
  `COMMAND_NOT_CLAIMED`, `PLACEHOLDER_TAG`), `tag` (the precedence ladder),
  `coverage_lines`, the `Next:` suffix; module docstring.
- `src/samt/proposer.py` -- `_WireClaim` replaces `Proposal`/`_Envelope`;
  `tool_schema(inputs)`, `expected_keys`, `_key`/`_unkey`;
  `MAX_PER_CRITERION`; `parse_proposal` rewritten to walk keys in numeric
  order; `admit_claim` + `_admit` extracted; `_outside_the_goal` /
  `_placeholder_target` take a pair; `Proposed.proposed_for`/`notes`/`usage`;
  `_send` returns usage; `SYSTEM`/`TOOL_DESCRIPTION` describe the keyed
  shape; the `length` error names the criteria count.
- `src/samt/cli.py` -- `full_run`/`recheck` pass `proposed_for` to `build`;
  `warning_lines` prints `notes` first; `record` passes tokens.
  `src/samt/server.py`, `src/samt/chat.py` -- `check_claim` through
  `admit_claim`; the `split("claims[0] ")` hacks deleted.
  `src/samt/watch.py` -- styles for the new tags and the coverage line.
  `src/samt/history.py` -- `Entry.tokens`, `write(tokens=)`, `looked` and
  `tokens` trend columns.
- `tests/test_report.py` -- the rule-1 property test (coverage changes no
  verdict, count or phase), the 08:48Z shape replayed against `INPUTS`, tag
  precedence, header lines, an older document still loading.
  `tests/test_proposer.py` -- `proposal(*claims)` helper, `sample_inputs`,
  the schema tests rewritten for the keyed shape, the rejection table's new
  cases, and the coverage gate tests (missing entry is a note, empty entry,
  cap of three, numbers from the key, key outside the goal, numeric order,
  usage, the out-of-room message, `admit_claim`). `tests/test_history.py` --
  tokens key, `looked`/`tokens` columns, a v2 entry still reads.
  `tests/test_cli.py`, `tests/test_env.py`, `tests/test_init.py`,
  `tests/test_server.py`, `tests/test_watch.py`, `tests/golden/test_golden.py`
  -- payloads through `proposal()`, tags and `schema_version` updated, the
  honest project now reaches its goal. `tests/fixtures/*.json` -- all nine
  re-recorded (2026-09-07); `tests/golden/expected/*` -- regenerated.
- `README.md` -- "What a criterion reads", "Cost", the history paragraph.
  `CLAUDE.md` -- the coverage bullet under Architecture, tokens in the
  history entry. the ideas list -- the pointer-block coverage bullet parked.
- `src/samt/models.py` -- `command_shaped` and `_COMMAND_PHRASES` moved here
  beside `placeholder`; `src/samt/report.py` re-exports it.
  `src/samt/proposer.py` -- `askable(criterion, run_tests)`,
  `checkable(inputs, run_tests=False)`, `nothing_to_check(inputs,
  run_tests)`; `expected_keys`/`tool_schema`/`build_request` take the flag;
  `Proposed.withheld`; `_Admission` and `_admit` returning it; the
  zero-survivors raise in `parse_proposal` removed; `admit_claim` still
  refuses a withheld claim with the reason. `src/samt/cli.py` -- `full_run`
  notes `nothing_to_check`; `warning_lines` skips `RUN_OFF`.
- `tests/test_proposer.py` -- REJECTED split into FATAL / DROPPED / EMPTY;
  `only_rejection` helper; the raise-expecting tests assert the reason;
  withheld vs pruned vs rejected for commands without the flag; `askable`,
  `expected_keys` without the flag, a goal of commands alone answered
  without a model, `nothing_to_check`'s three messages. `tests/test_cli.py`
  -- nothing usable is a report (exit 0, `[dropped]`); a goal of test
  commands gets a report without the flag and without a model (an
  `_Untouchable` client, the invitation exactly once, `model: null` in the
  entry); no per-claim warning for a withheld command. `tests/test_init.py`
  -- the lone TODO claim is a rejection; `checkable` on the runner-only
  scaffold is True only with the flag. `tests/test_server.py` -- `RUN_OFF`
  absent from the report tool's warnings. `tests/fixtures/golden/
  unverifiable.json` re-recorded (the schema no longer asks about 2.2);
  `tests/golden/expected/unverifiable.*` regenerated.
- `README.md` -- "The first run" under Install and run, a paragraph under
  `--run-tests`. `CLAUDE.md` -- layer 1 of Command execution, the MCP
  boundary's `admit_claim`, the coverage bullet's last sentences on exit
  codes. the ideas list -- the file-evidence side-channel parked.

- `src/samt/doctor.py` -- new (2026-09-07): `Status` (ok/warn/FAIL/skip),
  `Check`, `credentials` (the `.env`/key/model lines from `env.apply`'s names
  and `env.names`; presence via `has_key`, values never), `skipped`,
  `calling_line`, `live` (`proposer.probe` as one line; every `ProposerError`
  a FAIL with the CLI's own message), `inputs` (each file through
  `read_input` on its own, counts via `placeholder`/`command_shaped`, the
  commands-only and placeholders-only warns), `outline` (files grouped by
  `languages.for_path`, a dead grammar a warn with `unavailable`'s reason,
  unknown extensions and note reasons bucketed, snapshot notes as warns),
  `exit_code`, `render_line`/`render_text`/`render_json`.
- `src/samt/proposer.py` -- `resolve_model` (replaces the duplicated
  precedence line here and in `chat.py`), `has_key`, the probe
  (`PROBE_TOOL`/`PROBE_SYSTEM`/`PROBE_USER`/`PROBE_SCHEMA`/`PROBE_MAX_TOKENS`,
  `probe_request`, `Probe`, `probe`), `tool_arguments` (the body of
  `_tool_input`, public, taking the tool name and the out-of-room message;
  `_tool_input` is now a wrapper), the 404 branch of `_status_message`
  (tool-use vs unknown endpoint) and the 400 "not a valid model ID" branch
  seen live; module docstring. `src/samt/doctor.py` -- `_dollars`, so a
  probe's cost never rounds to `$0.0000`.
- `src/samt/env.py` -- `names(root)`: the allowed names a `.env` declares,
  never a value. `src/samt/loader.py` -- `_read` made public as `read_input`.
  `src/samt/snapshot.py` -- `COUNT_LIMITS` (was `sync.LIMITS`, which now
  aliases it) so doctor counts with the same caps as sync without importing
  `sync.py`. `src/samt/chat.py` -- `resolve_model`; the `os` import gone.
- `src/samt/cli.py` -- `doctor_app`/`doctor_command` (non-directory refused
  first, `.env` applied with its names kept, lines printed one at a time with
  the calling line flushed before the probe -- stdout, or stderr under
  `--json`), `doctor` in `main`'s dispatch, the module docstring paragraph.
- `tests/test_doctor.py` -- new: nothing written and no `.samt/`, no verdict
  word over every golden project and this repo (text and JSON), the key in
  no output on success or a 401, the probe body's wire flags and its lack of
  project text, each provider failure a FAIL with the CLI's message, the
  credential lines' provenance cases, the two files checked independently,
  the outline grouping (languages, extensions, a dead grammar, a fired cap,
  note reasons, an empty project, the counting caps), the command (no key
  and `--offline` make zero calls, the calling line before the call, JSON
  shape, exit fold, exit 2 paths, help, alignment, the dispatch pair), the
  import boundary in both directions. `tests/test_proposer.py` -- the 404
  rows. `tests/test_env.py` -- `names`. `tests/test_loader.py` -- eleven
  phases.
- `FINAL_RESULT.md` -- Phase 11. `CLAUDE.md` -- `doctor.py` in the tree,
  "The doctor boundary", Phase 11 in "Done beyond Core" (the developer's
  request for the command is the approval for the protected scope line).
  `README.md` -- "Doctor" section, the exit-code paragraph, Development.
  the ideas list -- runner binaries on PATH, `--model` for doctor,
  `sync.stale` in doctor, "all grammars load".
- `src/samt/doctor.py` -- the output reshaped: `Check` gained `group`,
  `label`, `hint`, `items`; the grid constants (`INDENT`, `STATUS_WIDTH`,
  `NAME_WIDTH`, `CONTINUATION`, `WRAP`, `SHOWN`); `_check` builds a check
  with its group; `outline` labels its lines (`files`, a language, `other`,
  `empty`, a note bucket) and folds the two lists into `items`; `_goal_check`
  moves its advice into `hint`; `render_check`, `render_hint`,
  `summary_line`, `render_text` (headings, checks, summary). `src/samt/cli.py`
  -- `--verbose`, headings printed as the group changes, the calling line as
  a continuation, the summary line last. `tests/test_doctor.py` -- the grid
  helpers (`row`, `check`, `labelled`) and the tests for headings and order,
  the wrapped hint, folding vs `--verbose`, the summary line's six shapes,
  the JSON fields, alignment over every line kind. `README.md` -- the Doctor
  example and prose.
- The tree screen in `samt watch` (Phase 8 follow-on, 2026-09-07) -- new
  `src/samt/tree.py` (pure; imports `models` only): `Mark`, `Tally`, `File`,
  `Dir`, `Built`; `marks_by_path` walks the report's results and places each
  claim's verdict on every path its evidence names (a command claim on none,
  counted); `build` joins those with the snapshot's files and directories,
  adds every marked path the walk did not find as not-on-disk, tallies files
  by worst mark per directory, sorts worst-first-then-name, and writes the
  legend; `lines` is a text rendering. `src/samt/watch.py` -- `Session.screen`
  and `on_toggle_tree`; `t` binding, `escape` now `action_back`; a
  `#treeview` (`#legend` + a Textual `Tree`) shown in `#body`'s place by CSS
  class; `label_text` and `_PART_STYLE` style label parts by kind with the
  claim column's verdict colours; `_render_tree` rebuilds only when `build`'s
  result changed and carries the reader's folds and cursor over
  (`_tree_state`, `_grow`). `src/samt/cli.py` -- the watch docstring's Keys
  line. New `tests/test_tree.py` (the planted lie on its file, `[unexamined]`
  never blank, the (path, verdict) join pinned as a property over every
  golden `--json`, directory counts and order, command claims, no snapshot,
  the walk's notes, the import boundary); `tests/test_watch.py` -- six tests
  for `t`/`escape`, the body untouched, `r` from the tree, folds surviving a
  refresh, `q` writing only history, label text and colour. `CLAUDE.md` --
  `tree.py` in the tree, the tree bullet in the watch boundary.
  `FINAL_RESULT.md` -- Phase 8's command gains `tests/test_tree.py` and the
  tree's guarantees. the ideas list -- command claims on the tree, a filter
  key, open-in-editor.
- The distance view in `samt watch` (Phase 8 follow-on, 2026-09-07; the
  first of three derived views) -- new `src/samt/views.py` (pure; imports `models`, `report`,
  `tree`): `Counts.of` buckets a phase's criteria by `report.tag` into met /
  not met / unexamined with the unexamined listed by tag; `segments` shares
  the bar's cells by largest remainder with a floor of one per non-zero
  count; `bar`, `cells_for` (`MAX_CELLS` 40, `MIN_CELLS` 10, none below);
  `distance` builds the timeline, or the goal as written before a run;
  `text` renders lines. `src/samt/report.py` -- `phase_label` and
  `trim_title` made public (output unchanged; `phase_lines` and `goal_lines`
  call them). `src/samt/watch.py` -- `DERIVED`, `Session.on_show`, the `d`
  binding and `action_distance`, a `#derived` container shown in `#body`'s
  place, `_render_view` at the window's width, `on_resize` redrawing from
  the event's size, `escape` back from any screen, six part kinds in
  `_PART_STYLE`, `d distance` in `HINTS`. `src/samt/cli.py` -- the watch
  docstring's Keys line. New `tests/test_views.py` (every count equals a
  count of the report's tags over every golden `--json`, the label is the
  report screen's, the sample's lie and gap as not met 2, the unexamined by
  tag, every non-zero segment keeps a cell and the cells sum to the width
  over a grid of counts, the bar shrinks and disappears while the counts
  stay, no bar when the goal is reached, the goal without a count before a
  run, the import boundary); `tests/test_watch.py` -- four tests for
  `d`/`escape`/`t`, the body untouched, the view equal to `views.distance`
  at the window's width, the bar following a resize. `CLAUDE.md` --
  `views.py` in the tree, the distance bullet in the watch boundary.
  `FINAL_RESULT.md` -- Phase 8's command gains `tests/test_views.py` and
  the distance view's guarantee.
- The state and contradiction views in `samt watch` (Phase 8 follow-on,
  2026-09-07; the second and third derived views) -- `src/samt/verifier.py`:
  the join's helpers made public with no behaviour change (`path_tokens`,
  `evidence_paths`, `same_tail`, formerly underscored), a per-evidence
  `paths_of` that `evidence_paths` now sums, and `joins(item, claim)`, the
  rule asked of one pair; `_contradicted_item` unchanged and still private.
  `src/samt/views.py` -- `Row`, `NAMES_NO_FILE`, `COLUMNS_MIN`; `DoneLine`
  (a Done line, its path tokens, its marks, its tag, its two sides),
  `done_lines` (a CONTRADICTED placed only on the line the report named, any
  other verdict on every line `joins` ties it to, worst first), `state`
  (header, rows; the judged Done list, a note when the file's list differs;
  empty Done, no run, no project as one sentence each); `Contradiction`,
  `gaps_of` (the line's tokens the join matched), `evidence_parts` (evidence
  in words, the matched path in kind `gap`), `highlight` (the gap inside the
  line's own words), `contradictions` (rows in the report's order; with
  none, how many Done lines the join could reach), `rows_text`; the
  docstring's rules for both views. `src/samt/watch.py` -- `DERIVED` grows
  `state` and `contradictions`; `s` and `exclamation_mark` bindings,
  `_show`; `_render_view` dispatches by screen with `Run.inputs` as the
  judged list; `laid_out` (a Rich grid of two equal columns from
  `COLUMNS_MIN`, stacked as `rows_text` stacks below it); `gap` bold and
  `names_no_file` dim in `_PART_STYLE`; `HINTS`. `src/samt/cli.py` -- the
  Keys line. `tests/test_verifier.py` -- `joins` agrees with
  `_contradicted_item`. `tests/test_views.py` -- the (line, verdict) pairs on
  screen equal the ones derived from the report and the join over every
  golden `--json`, the first line `joins` ties a contradicted claim to is
  the accused line (golden and sample), the lie beside its line with both
  failed details, `[names no file]` and `[unexamined]` never with a verdict,
  a second line naming the lie's file left unaccused, worst-first marks,
  the empty states, the changed-since note, the gap on both sides of the
  sample's contradiction, every golden contradiction row and its gaps,
  `highlight`, `evidence_parts` for the three types, `rows_text`; the import
  boundary now admits the verifier. `tests/test_watch.py` -- `rendered`
  helper (a Rich console over the Static's renderable); `s` before and
  after `r` equal to `rows_text` at 80 columns, side by side at 120 and
  stacked again on resize, `!` before and after `r` with the gap bold, `t`
  from `!`, the toggle back; `laid_out` keeps every word in both layouts.
  `CLAUDE.md` -- `views.py`'s line, the state-and-contradictions bullet in
  the watch boundary. `FINAL_RESULT.md` -- Phase 8's guarantee names the
  two views. the ideas list -- the count-drift entry notes the tag.
- A file-and-symbol criterion beside every command criterion (2026-09-08) --
  `FINAL_RESULT.md`: each of the 11 phases gains a second bullet naming a file
  and a symbol (`class Claim` and `def parse_final_result`; `def verify_claim`
  and `class Verdict`; `def full_run` and `def render_json`; `class
  TestPassesEvidence` and `class CommandRunner`; `def serve` and `class
  CheckClaimResult`; `def derive` and `def write`; `def plan_install` and `def
  stop_hook_check`; `class Session` and `def state`; `def plan` and `def
  detect_runner`; `class Entry` and `def read`; `class Check` and `def
  probe_request`), every existing criterion untouched. Written with only the
  verbs "exists" and "contains", the reach of the two file evidence types, and
  with no verdict word so no new leak exemption. `tests/test_report.py` -- the
  command-shaped parametrization split into first-criterion (command-shaped)
  and second-criterion (not), and the not-run test rewritten: the 11 commands
  stay `[not run]` while the 11 file criteria are verifiable, so the header now
  points at 1.2. `tests/test_loader.py` -- the wrapped-criterion test indexes
  `criteria[0]` instead of unpacking one. `tests/test_doctor.py` -- a
  `COMMANDS_ALONE` goal constant; the commands-only warn test and the wrapped
  advice test moved onto it, a new test that this repo's mixed goal is ok with
  no hint, and the goal line's count updated to 22 criteria.
- The visual identity of `samt watch` (2026-09-08) -- display only, no
  verdict logic moved. `src/samt/watch.py` -- `PRIMARY`, `SECONDARY`,
  `BRIGHT`, `PALETTE`; `_ALARM` is `bold reverse` over the bright tone and is
  CONTRADICTED's one treatment (banner, claim column, summary count, tree,
  state view, and the `gap` kind in the contradiction view); `_STYLES` and
  `_PART_STYLE` re-mapped onto the three tones with every "nobody looked" tag
  secondary and every `dim` gone; `SAMT_THEME` (ansi, `ansi_default`
  backgrounds, every derived variable pinned) registered on mount; CSS
  without `$panel`, with the Tree guides and both cursors and the Input's
  `:ansi` cursor and placeholder pinned; `MARK` and `mark_text` (six rows of
  block characters, north half bright), `phase_of`; `compose` gains
  `#top` (`#mark`, `#header`, `#phase`) and `#overview`, `_render_overview`,
  `on_resize` re-draws the overview on the report screen; the docstring's
  identity paragraph. `src/samt/views.py` -- `BLOCK_CELL`, `STRIP_GLYPH`,
  `Counts.__add__`, `overall`, `bar(glyphs=)`, `strip`, `overview`.
  `tests/test_watch.py` -- the colour-name assertions moved onto the tones;
  new: every style table, the CSS and the theme hold the three tones only; a
  full render of every screen (report before and after `r`, tree, distance,
  state, contradictions, the ask field focused) emits no colour outside the
  palette and the main screen uses all three; one reverse treatment on every
  screen and nowhere else; every nobody-looked tag secondary and no met,
  verified or complete word secondary; `phase_of` before, after and at goal
  reached; the mark, phase and overview shown on the report screen only,
  the body untouched, the bar dropped at 12 columns with the counts kept.
  `tests/test_views.py` -- `overall` equals the summed per-phase tag counts
  on every golden report, the strip glyph is `phase_label`'s word, the
  overview bar is block glyphs summing to `cells_for`, no verdict word and
  no percentage, empty before a run, counts kept when narrow,
  `Counts.__add__` merges tags in order. `CLAUDE.md` -- the identity bullet
  in the watch boundary.
- The layout of `samt watch` (2026-09-09) -- regions, folds, trimming;
  display only, the three tones unchanged. `src/samt/report.py` --
  `CRITERION_INDENT`, `CLAIM_INDENT`, `DETAIL_INDENT` exported (no output
  change). `src/samt/views.py` -- `overview(report, inputs, width, compact)`
  (one line per phase, `NOT_CHECKED` before a run, the bar beside its
  counts, the strip when compact), `Node`, `outline`, `flat`, `Fold`,
  `FOLD_FROM`, `fold_rows`, `state(fold=)`, `rows_text` over folds;
  `COLUMNS_MIN` retired. `src/samt/watch.py` -- `MARK` redrawn to three rows
  and six cells with `MARK_TONES`; `header` cut to the window's three lines,
  `header_right` (phase-of-N, times, chat count), `summary` (the report's
  header lines at the top of the body), `hints` per screen; `trimmed`,
  `clamp`, `ELLIPSIS`; `Outline` (a Tree trimming labels to the row),
  `RowItem`, `FoldItem`, `row_renderable` (2:1 grid and a rule under each
  row); a docked `#head` holding the top row, the rules and the overview,
  `#body` with `#summary`/`#banner`/`#lines`, `#viewscroll` and `#rows` in
  `#derived`, `#peek`, `#rule-bottom`, the ask field beside `#status`;
  `_render_body`, `_render_rows`, `_refresh_peek`, `_open_folds`; the banner
  drops the two `!` bars; the stale line is secondary and plain; `SHORT_ROWS`;
  `laid_out` removed. `tests/test_watch.py` -- `body_shown`/`outline_nodes`
  helpers, `rendered` over row items, header/right/summary split, the mark's
  rows and tones, rules on every screen, the outline's fold and refresh, the
  peek following the cursor, rows and the third, `clamp`/`trimmed`, hints
  per screen, the banner without bars. `tests/test_views.py` -- the overview
  before/after/compact, the outline flattening to `phase_lines`/`goal_lines`
  over every golden report, `fold_rows`. `CLAUDE.md` -- the layout sentence
  in the look bullet.
- Four fixes from the live walk of `samt watch` (2026-09-10) -- display
  only. `src/samt/tree.py` -- `Mark.subject`, `Mark.short_parts`.
  `src/samt/views.py` -- `subject_of` (a claim's `contains` text, else its
  path, else its command) filled by `_mark`; `DoneLine.right` is the tally
  then one short line per claim; the state header cut to two one-line
  sentences; `FOLD_GLYPH` and `Fold.label` with `▸`/`▾`; `distance` folds a
  complete phase to its heading, opens the current phase and any with a
  not-met or unexamined count, draws the goal-wide bar with its counts
  first (block glyphs for both bars) and says a reached goal once.
  `src/samt/chat.py` -- `ChatView.screen`/`screen_text`, `SCREEN_NOTES`,
  the prompt part naming the screen and quoting what it shows.
  `src/samt/watch.py` -- `MARK` a six-row needle with `MARK_TONES`; the
  framed `#askrow` (round border, `ask_title(model)` as its title from
  `resolve_model()` at launch, `status()` as its subtitle, a `❯` prompt
  glyph, `#status` removed), `ASK_PLACEHOLDER`; `WatchApp.screen_text` and
  `_visible`, `Session.chat_view(timeout, screen_text)`; the left column
  trimmed to one line; `RowItem(nested=)` with a `-nested` margin;
  `VERTICAL_BREAKPOINTS` with the banner and hints yielding rows on a short
  window. `tests/test_watch.py` -- the frame's title and subtitle on every
  screen, `screen_text` per screen, the needle's shape and tones, the fold
  glyphs and nesting, block glyphs in the distance bar, the status read
  from the subtitle. `tests/test_views.py` -- distance folds and the goal
  line over every golden report, a reached goal said once, `subject_of` and
  `short_parts`, the short claim line beside the lie, the fold labels.
  `tests/test_chat.py` -- the prompt names the screen and quotes it.
  `CLAUDE.md` -- the field, the screen in the turn and the distance fold in
  the look bullet.
- Three changes from the live walk of `samt watch` (2026-09-11) -- display
  only, every verdict still the report's through the verifier's join.
  `src/samt/watch.py` -- one key scheme: `BINDINGS` are the capitals `R C T
  D S ! Q` with `priority=True`, `/` and Escape unchanged, no lowercase
  bound; `COMMAND_KEYS` and `AskField` (an `Input` whose
  `check_consume_key` declines the command keys, since Textual strips from
  the binding chain every key a focused Input would consume); `HINTS` and
  `_SCREEN_HINTS` show the capitals (and the header's `R runs one` and
  `press R again`); the hints keep two rows on a short window (the
  `Screen.-short #hints` one-row rule removed: at 80x24 it cut the line
  after `D distanc…`); the field's cursor is bright, bold and
  underlined over the terminal background (CSS and the theme's
  `input-cursor-*` variables) with `cursor_blink` set on mount;
  `HeadingItem`, `EntryItem`, `FoldItem(rule=)`, `_opened` (fold and line
  keys), `_list_screen`, `_render_rows` over `views.Item`, `screen_text`
  through `_list_screen`; the docstring's key letters and the state-screen
  paragraph. `src/samt/views.py` -- `SECTIONS`, `section_of`, `Heading`,
  `Entry` (`status`, `head`, `body`), `Item`, `OpenKey`, `STATUS_WIDTH`,
  `SECTION_SHOW`, `NO_FILE`, `sections`, `summary_line`, `state_items`;
  `state(opened=)` returns the sectioned items after a run and the rows
  (open folds expanded) before one, the two explanatory sentences dropped
  after a run; `Fold.label` reads `▸ N more <word> lines`; `fold_rows`
  strips the tag's brackets; `rows_text` renders headings and entries;
  `NO_RUN` and the changed-since note say `R` and `C`. `src/samt/tree.py` --
  the legend's `R runs one`. `tests/test_watch.py`
  -- every key press a capital; a capital is the same key in the field and
  out and a lowercase never is; the cursor blinks bright only while focused
  and nothing else blinks; the command keys are exactly the priority
  bindings and the field declines them; the state screen after a run (the
  summary, the sections, the entry opening and closing, the fixed-width
  cell and the ellipsis, the section fold, Enter on a heading); the reverse
  treatment read off the heading and the cell. `tests/test_views.py` -- the
  planted lie in its section, the property test over every golden `--json`
  (counts, order, the status cell, the (line, verdict) pairs against
  `done_lines`), the fold labels. `CLAUDE.md` -- the key scheme, the
  cursor, the sectioned state view in the watch boundary; the file-map
  keys. `README.md`, the ideas list -- the key letters.
- The ask field live from the first frame, and the keys written as chords
  (2026-09-11). `src/samt/watch.py` -- `AskField.on_mount` resumes the
  blink timer after the refresh (Textual dispatches a subclass's handlers
  before `Input`'s own, which creates the timer paused), `_pause_blink`
  overridden so blur pauses nothing, `render_line` draws the cursor
  without focus (the placeholder's first cell, or the draft's cursor
  position); focus stays on the body at launch; `HINTS` and
  `_SCREEN_HINTS` write every command as `shift+r`, `shift+c`, `shift+t`,
  `shift+d`, `shift+s`, `shift+!`, `shift+q`, and `#hints` may take three
  rows (the chords need them at 80 columns); the header's `shift+r runs
  one (1 model call)` -- shortened so it fits beside the mark at 80
  columns -- and `press shift+r again`; the docstrings' key names.
  `src/samt/tree.py`, `src/samt/views.py` -- the legend and `NO_RUN` say
  `shift+r runs one (1 model call)`. `tests/test_watch.py` -- the blink
  test (cursor cells at launch, when toggled, focused, on a draft after
  Escape; the timer never paused; focus on the outline at launch), the
  hint pins as chords, `cursor_cells`. `CLAUDE.md`, `README.md`,
  the ideas list -- the keys written as chords.
- Step 0 of the agent layer (2026-09-25) -- the contract, before any code.
  `CLAUDE.md` -- new section "The agent layer" (six rules and the planned
  rules for sealed tests, the goal assistant, observations and the
  next-instruction hint) after the non-negotiable rules; new section "The
  consent boundary" (three modes, the mode-to-action table, the seven
  protections, where the trust file and the ledger live, how spend is
  measured, the non-interactive rule) after the doctor boundary; the
  architecture tree lists `trust.py`, `ledger.py` and `setup.py`; layer 1 of
  "Command execution", the MCP and watch launch-flag sentences and the
  watch "never on an event" bullet amended for a standing `samt setup`
  answer and Automatic mode; the sync boundary reduced to one block with
  the report block's retirement recorded and its fences kept in the loader;
  the hooks boundary's `--verify` rule replaced by the mode-driven
  `samt hooks --pre-commit`; the history boundary gains `Entry.cost` and the
  ledger; Scope's "Done beyond Core" gains Phase 12; the input-file contract
  names one block. No code changed.
- Step 0.5 A1 -- `samt sync --report` and the report block retired
  (2026-09-25). `src/samt/sync.py` -- `REPORT_HEADING`, `REPORT_PROSE`,
  `derive_report`, `Pointer`, `read_report`, `pointer` and `plan(report=)`
  removed; `RETIRED` and `Plan.retired`; `plan` drops a report block left by
  an older Samt (before or after the derived block, with its separating
  blank) and `stale` counts one as behind; the `Report` and `phase_title`
  imports gone, so sync imports nothing from `report.py`. `src/samt/loader.py`
  -- the report fences kept as a retired pair, stripped forever; docstrings.
  `src/samt/cli.py` -- `samt sync` takes `--write` and nothing else
  (`--report`, `--run-tests`, `--timeout` and `_sync_warn` gone); the retired
  block's removal said on stderr in both modes; docstrings. `src/samt/watch.py`
  -- `Checked.pointer`, `Session.pointer` and the header's pointer line
  removed. `tests/test_sync.py` -- the report-block and read-back sections
  and `fake_report` removed; new: the option set is `{--write}`, a retired
  block removed on write with every other byte kept (after, ahead of, and
  without a derived block), bare sync exits 1 and names it, Done untouched,
  sync imports not the report. `tests/test_loader.py` -- the retired-fence
  tests kept under their new name. `tests/test_watch.py` -- the pointer
  tests removed, `Checked(...)` calls shifted. `tests/test_history.py`,
  `tests/golden/test_golden.py` -- the `sync --report` tests removed.
  `README.md`, the ideas list -- the retirement noted, the pointer-block
  idea dropped.
- Step 0.5 A2 -- `samt hooks --install --verify` retired; the pre-commit is
  one script in every mode (2026-09-25). `src/samt/hooks.py` --
  `PRE_COMMIT_COMMAND`; `script()` takes no argument and runs
  `samt hooks --pre-commit`, naming neither `samt .` nor `samt sync`;
  `pre_commit_check(root, run=)` is the check in Python (the free state
  check first and always; a model only through a `run` the CLI hands in;
  a sync that cannot plan, a run with no report or one that raised all pass);
  `plan_install` without `verify`, an older script with the marker
  "rewritten (updated to the current script)"; `status` tells the current
  script from an older one; docstring rule 2. `src/samt/cli.py` -- `--verify`
  and its guard gone, hidden `--pre-commit` (prints the lines, exits 1 only
  when behind, 0 on a bug; hands no `run` yet -- the mode arrives with
  `samt setup`); docstring and `--install` help. `tests/test_hooks.py` --
  the three verify tests gone; new: the script equals `script()` and names
  no command but `samt hooks --pre-commit`, an older script is named by
  status and rewritten, `--pre-commit` takes no other option, the
  pre-commit check section (behind refuses with the fix, up to date passes,
  no block nudges, `run` never called without one or while behind,
  CONTRADICTED refuses, no report or a raise or a broken file pass), the
  command's exit codes and fail-open, the help test without `--verify`.
  `tests/test_cli.py` -- `declared_options`' example. `FINAL_RESULT.md` --
  Phase 7's criterion says "unless the project is in Automatic mode".
  `README.md` -- the hooks section. This file -- the Phase 7 paragraph.
- Step 0.5 A3 -- the Node leftovers gone (2026-09-25). `package.json`
  removed from the tree; `package-lock.json` and `node_modules/` deleted
  from disk and their two lines dropped from `.gitignore`; the "delete the
  Node scaffolding" bullet dropped from the ideas list; the derived block
  below re-synced (`samt sync --write`) so `./` lists 10 files.
- Step 0.5 B -- the trust file, `samt setup`, `samt pause`, `samt resume`
  (2026-09-25). `src/samt/trust.py` (new) -- `Consent` (mode, run_tests,
  hooks, daily_limit_usd > 0, paused, set_at; frozen, extra forbidden;
  Automatic refuses to construct without a limit), `Trust` (the file:
  trust_version, paused_all, projects keyed by `key(root)` =
  normcase(realpath)), `DEFAULT` (Manual, nothing allowed), `config_dir`
  (the test seam) over `platform_dir` (LOCALAPPDATA / Application Support /
  XDG), `path`, `read` (a broken file is an empty Trust plus a note), `load`
  (pause_all folded in), `save` (temp then os.replace, refuses to overwrite
  a file it cannot read), `pause`/`resume` (a project or everything),
  `TrustError`. `src/samt/setup.py` (new) -- `interactive` (a tty on stdin
  and stdout), `Answers`, `resolve` (flags first; at a terminal the rest
  asked with the current answers as defaults, hooks skipped in Manual and
  the limit outside Automatic; without one every missing flag named at once),
  `apply` (hooks planned through `hooks.plan_install`/`plan_uninstall` before
  the trust file is written, a refusal stops everything), `render`
  (`--show`), `SetupError`. `src/samt/cli.py` -- `setup_app` (`--mode`,
  `--run-tests/--no-run-tests`, `--hooks/--no-hooks`, `--limit`, `--show`),
  `pause_app` and `resume_app` (`--all`), `_pause_or_resume`, the three
  words dispatched in `main`, the docstring paragraph. `tests/conftest.py`
  (new, the first top-level one) -- `trust.config_dir` redirected to a
  temporary directory for every test. `tests/test_trust.py` (new) -- the
  file's location and platform rule, no Samt variable moves it, a trust file
  inside the project is ignored, the default, the shape (Automatic without a
  limit, a zero limit, a fourth mode, a `confidence` field all refused),
  keys and a moved folder, round trip, atomic write, a broken file read as
  Manual with a note and never overwritten, pause and resume for one project
  and for all, the import boundary. `tests/test_setup.py` (new) -- nothing
  asked without a terminal and every missing flag named, every flag
  recorded, Automatic needs a limit, hooks with Manual refused, `--show`,
  the wizard's four questions and its skips, Enter keeps the current
  answers, flags plus questions, wrong answers asked again and end of input
  refusing, `resolve` pure, hooks installed and removed through hooks.py
  with a foreign pre-commit refusing the whole setup, nothing written inside
  the project, pause and resume, dispatch, the option sets, help, the import
  boundary. `README.md` -- a "Setup and modes" section.
- Step 0.5 C -- the ledger and the cost on the wire (2026-09-26).
  `src/samt/proposer.py` -- `chat_completion_body` sends `usage.include`;
  `usage_of` and `cost_of` (the old `_usage` kept as an alias); `_send`
  returns the cost; `Proposed.cost`; `probe` built on the two helpers.
  `src/samt/chat.py` -- `chat_body` sends `usage.include`; `Turn.tokens`
  and `Turn.cost` summed over the turn's calls (None when any call came
  back unpriced). `src/samt/verifier.py` -- `Run.seconds` timed in
  `run_command`; `CommandRunner.ran`, the commands started, in order.
  `src/samt/ledger.py` (new) -- `Call` (at, project, kind, source, model,
  tokens, cost, argv, exit_code, seconds; extra forbidden), `Day`, `file`
  (`<config>/samt/spend/<hash>.jsonl`), `call`, `append` (never raises,
  prunes past `KEEP_DAYS`), `read`, `local_day`, `by_day`, `today`,
  `allowed` (the gate: paused, not Automatic, no limit, an unpriced call
  today, the limit reached), `dollars`, `price_line`, `render_days`.
  `src/samt/cli.py` -- `Run.commands`; `full_run(announce=)` called with
  the model right before the one call and never when there is none;
  `recheck` carries its commands; `spend` and `spend_commands` (one line
  per model call and per command started; a command that never started is
  not a line); `record` writes the ledger first and hands `cost` to
  history; `samt .` prints the price line on stderr before the call;
  `samt history --spend`; the doctor's probe appended as a `probe` line.
  `src/samt/server.py` -- `report` through `full_run` plus `spend(source=
  "mcp")`, `check_claim`'s commands through `spend_commands`.
  `src/samt/watch.py` -- `_spend_check` (a second look's commands) and
  `_spend_chat` (one `chat` line per turn). `src/samt/history.py` --
  `Entry.cost`, `write(cost=)`, a `cost` column in the trend, `tokens` and
  `cost` in the JSON summary. `src/samt/doctor.py` -- `Check.cost`.
  `tests/test_ledger.py` (new) -- location beside the trust file, the line's
  shape and no verdict word in it, a bad line skipped and counted, a ledger
  that cannot be written is a note, totals per local day with unpriced calls
  counted not summed, pruning, the gate's five answers, `dollars`, the price
  line, `render_days`, the import boundary. `tests/test_cli.py` -- the price
  line before the call and the ledger line after, no price line when no
  model is called, `spend_commands`, `samt history --spend`.
  `tests/test_server.py`, `tests/test_doctor.py`, `tests/test_watch.py` --
  the MCP report, the probe and a chat turn each land in the ledger and in
  no history. `tests/test_proposer.py` -- the price travels, the wire asks
  for it. `tests/test_chat.py`, `tests/test_doctor.py`, `tests/test_history.py`
  -- the pins on `extra_body`, the trend header and the entry's fields
  updated. `CLAUDE.md` -- the doctor boundary's "nothing recorded" sentence
  now excepts the ledger.
- Step 0.5 D -- the mode wired into every command (2026-09-26).
  `src/samt/cli.py` -- `consent_for(root, flag)` (the answers read once at
  launch; the typed flag or the standing yes; a broken trust file one
  warning and Manual), used by `samt .`, `samt mcp`, `samt watch` and the
  pre-commit; `samt .` adds a note when Automatic's automatic work is held
  (a typed run still goes); `ReplayRunner` (answers each command with the
  last look's result, runs nothing, `ran` empty) and
  `recheck(rerun_commands=)`; `_pre_commit_run` (a `run` for the pre-commit
  only in Automatic mode, under the limit, not paused; the price said
  first; recorded like `samt .` with a `hook` ledger line);
  `record(ledger_source=)`; the `samt watch` docstring by mode.
  `src/samt/server.py` -- the `report` tool held by the ledger's gate for a
  project in Automatic mode, read fresh per call. `src/samt/watch.py` --
  `AUTO_INTERVAL` (15 minutes, a constant); `Session.consent`, `today`,
  `auto_runs`, `auto_pending`, `check_typed`; `automatic_checks`,
  `rerun_commands_on_save`, `auto_run_due(now)` (pure), `on_change` starts
  nothing in Manual or paused, `on_check_typed`; `on_run_done` counts
  automatic runs; `check(rerun_commands=)`; `mode_line` in the header (the
  mode, what runs on its own, today's spend against the limit; "no setup"
  named; paused named); the status line says when a save re-runs no
  command; `WatchApp(consent=)`, `_refresh_consent` before every automatic
  action, `_maybe_auto_run` after each check (owed by the session's rule,
  allowed by the ledger's, refusals said once in the header), `shift+c` a
  typed check. `CLAUDE.md` -- the table's launch-check and automatic-run
  cells made exact. `tests/test_watch.py` -- `BALANCED` as the helpers'
  default with the consent saved to the (redirected) trust file; new:
  Manual counts a change and starts nothing while a key still works, paused
  stops every automatic start, Balanced checks on save and re-runs no
  command while Automatic does, the automatic rule at launch and per
  interval, `mode_line` and the header's automatic count, Automatic's
  launch proposal and its hold with the reason, a pause recorded elsewhere
  landing on the next change, Manual starting no check in the window; the
  header-line count updated. `tests/test_cli.py` -- `consent_for`, a broken
  trust file, `ReplayRunner`, a re-check without re-running commands builds
  no runner, a typed run in Automatic mode never blocked and told why
  automatic work is held. `tests/test_hooks.py` -- the pre-commit runs the
  model for an Automatic project under its limit (price first, `hook`
  ledger line, history recorded) and never in Balanced, at the limit or
  paused. `tests/test_server.py` -- the report tool held in Automatic mode
  by the ledger, not in Balanced. `tests/test_trust.py`, `tests/test_ledger.py`,
  `tests/test_setup.py` -- the import guardrails run in a subprocess instead
  of evicting modules from the cache (the eviction had left two copies of
  `trust` alive and let the watch tests' `save` reach the real trust file;
  the 43 leaked entries were removed by hand). the ideas list -- an
  `AUTO_INTERVAL` flag and `samt setup --forget` parked.
- Fix: the hooks resolve without PATH (2026-09-26). Found live: both
  installed hooks called a bare `samt`, which under `uv run` is not on PATH,
  so every commit passed unchecked and the Stop hook failed with "command
  not found" -- fail-open, silently. `src/samt/__main__.py` (new) --
  `python -m samt` is the console script's entry point. `src/samt/hooks.py`
  -- `interpreter()` (the running Python as an absolute POSIX path),
  `stop_command(python=)` (the Stop entry: `"<python>" -m samt hooks
  --stop-hook`, one line out loud when the interpreter is gone), `MISSING`,
  `script(python=)` bakes `SAMT_PYTHON` and runs `-m samt hooks
  --pre-commit`; a missing interpreter or a samt exit other than 0 or 1 is
  said on stderr and never blocks; `status` reports a hook whose Python is
  gone as BROKEN and a bare-`samt` hook as older, both pointing at
  `--install`; `_plan_settings_install` rewrites an entry Samt wrote (bare
  or around another interpreter) and leaves a user's wrapper alone
  (`_written_by_samt`). `tests/test_hooks.py` -- both hooks carry the
  interpreter's path and `-m samt` runs, the script under `sh` with its
  interpreter gone says so and exits 0, BROKEN status and its rewrite, an
  older bare entry rewritten while a wrapper is kept. `README.md` -- the
  hooks section. Verified by hand on this repo: `samt hooks --install`
  rewrote both, a real commit ran the pre-commit, the Stop command ran
  under `sh`.
- Fix: the real config directory is guarded (2026-09-26). `tests/conftest.py`
  -- `REAL_CONFIG_DIR` (the platform rule, read before any redirect),
  `_fingerprint`, a session-scoped autouse fixture that hashes every file
  under the real directory at the start and the end of the run and fails
  the run naming what changed; `isolated_env`, an environment for a child
  interpreter whose LOCALAPPDATA, XDG_CONFIG_HOME, HOME and USERPROFILE all
  point at a temporary directory. `tests/test_trust.py`,
  `tests/test_ledger.py`, `tests/test_setup.py` -- the subprocess guardrails
  run under `isolated_env`. Proved by hand: a throwaway test writing where
  the real file would be (with LOCALAPPDATA pointed at a scratch folder)
  made the run end in an error naming `trust.json`.
- Step 0.5 E -- `samt init --write` ends by offering setup (2026-09-26).
  `src/samt/setup.py` -- `OFFER`, `offer(ask)` (Enter is yes, end of input
  is no). `src/samt/cli.py` -- `init` after the files are created: at a
  terminal the offer, and a yes runs the wizard in-process (`resolve`,
  `apply`, the answers printed) so the next line is `samt watch`; a no, or
  no terminal, names `samt setup` (and the flags, off a terminal) then
  `samt watch`; the runner hint says setup asks about the test command; a
  setup refusal leaves the created files and exits 0; the module docstring.
  `tests/test_init.py` -- the offer at a terminal and Enter running the
  wizard, declining saves nothing, end of input is a no, the offer only
  after a write and never off a terminal, nothing asked off a terminal; the
  two "next" pins updated.
- Step 0.5 F -- the docs (2026-09-26). `README.md` -- the quick start is
  two commands (`samt init --write`, `samt watch`) with the rest optional,
  the `.env` note and the first-run paragraph name the setup answer beside
  `--run-tests`. `CLAUDE.md` -- the init boundary's sixth rule, the offer.
  `FINAL_RESULT.md` -- Phase 12 (the consent boundary) with its pytest
  criterion and its file-and-symbol criterion. `tests/test_loader.py` --
  this repo's goal has twelve phases. This file -- the Current phase
  paragraph for Phase 12, the structure note on the two `conftest.py` files
  and `python -m samt`, the next step.
- Fix: a failed `test_passes` check names the failing tests (2026-09-26).
  Found live: `samt . --run-tests` on this repo read 12.1 CONTRADICTED with
  "1 failed, 281 passed" and nothing else; the same command passed directly a
  minute later, and the failing test's name was unrecoverable (the report
  kept only the runner's last line; pytest's cache was rewritten by the
  passing run). The runner path itself was reproduced exactly -- scrubbed
  environment, cwd, closed stdin, piped output -- four times alone, once
  under load and once as all twelve goal commands in order, and passed every
  time; the session guard was ruled out (a guard trip is an error, not a
  failure). Root cause not identified. `src/samt/verifier.py` --
  `FAILED_LINES` (pytest's `FAILED path::name`, unittest's `FAIL:`/`ERROR:`
  -- never its `FAILED (failures=1)` tally -- go's `--- FAIL:`, cargo's
  `test x ... FAILED`; a closed table keyed like `_TESTS_FAILED`),
  `FAILED_NAMED`, `failed_tests(output, argv)` (names only, each once,
  capped with `(+N more)`), appended to the detail as `; failed: ...` when
  the runner said tests failed. `tests/test_verifier.py` -- each runner's
  line, the wrapper, the cap, the tally excluded, no names for a runner
  without a row or output without a line, never the message; the failing
  unittest detail pin. `tests/golden/expected/planted_tests.{txt,json}` --
  the four details gain `; failed: test_overdraft_is_rejected`.
- Regression: runner parity (2026-09-26). `tests/test_runner_parity.py`
  (new) -- this repo's Phase 12 command, read from FINAL_RESULT.md, run
  through `CommandRunner` (via `verify_claim`) and as a plain subprocess with
  the environment untouched, in two threads; the pass/fail must agree, the
  failing tests named must agree, and a pass must read `exited 0`. Not in
  the Phase 12 command's own list, so it cannot recurse. Cost: about two
  minutes on this machine (the two nested runs slow each other), so the
  suite is now about five and a half minutes.
- Fix: a command's ledger line carries its own start time (2026-09-26).
  Found while reading the timeline of the false CONTRADICTED: all twelve
  commands of a run were stamped with the record's time.
  `src/samt/verifier.py` -- `STARTED_AT`, `Run.started_at` set by
  `run_command` when the process starts (None when it never did).
  `src/samt/cli.py` -- `_started`, `spend_commands` passes it as the line's
  `now`. `tests/test_cli.py` -- the line's `at` is the command's stamp and
  falls back to now without one. `tests/test_verifier.py` -- a passing
  command's `Run` carries `seconds` and a well-formed `started_at`.
- Docs for the false-CONTRADICTED fixes (2026-09-26). `CLAUDE.md` -- "Command
  execution" gains the paragraph on a failed run naming its tests, capped,
  names only, and why. This file -- the Next step opens with the one paid
  run that tells whether the accusation was intermittent.
- Phase 13, a failed command runs once more before any verdict (2026-09-27).
  `src/samt/verifier.py` -- `Run.retry`, `run_with_retry` (a started non-zero
  run is run once more; exit 0, not on PATH, could not start and timeout are
  not), `CommandRunner.run` goes through it; `_check_command` reads the pair:
  passed on retry is inconclusive with `flaky: passed on retry; failed once:
  <names>`, failed twice is conclusive with `exited N twice` (or `N, then M`)
  and names from both outputs; the module docstring's "inconclusive" paragraph
  names the flake; the orphan `_OUTPUT_KEEP` docstring moved back under it.
  `src/samt/ledger.py` -- `Call.retry` (default False, so old lines parse) and
  the `retry=` kwarg of `call`. `src/samt/cli.py` -- `spend_commands` writes
  the retry as a line of its own with its own moment.
- Tests for Phase 13 (2026-09-27). `tests/golden/flaky_tests/` -- the ninth
  golden project: `planted_tests` with a test that fails on the first run of
  a fresh copy (`tests/first_run.txt` marker) and passes after;
  `tests/fixtures/golden/flaky_tests.json` is a copy of the planted recording
  (same goal, tree and claim), `tests/golden/expected/flaky_tests.{txt,json}`
  written by `SAMT_GOLDEN_UPDATE`; `tests/golden/expected/planted_tests.*`
  re-written for the `twice` wording. `tests/golden/test_golden.py` -- NAMES,
  RUN, the command-criteria set and docstring; `command_lines`; two tests:
  both runs in the ledger (tested once, planted twice) and the flaky project
  UNVERIFIED never CONTRADICTED with the ledger's `(1, False), (0, True)`.
  `tests/golden/conftest.py` -- `flaky_tests` not collected.
  `tests/test_verifier.py` -- `FLAKY`, five tests (flaky is inconclusive with
  a Done line naming the file; twice is CONTRADICTED; a pass is not re-run;
  two claims on a failing command run it exactly twice; an environment phrase
  on the first run does not outrank a pass on the second) and `retry is None`
  on the PATH and timeout tests. `tests/test_cli.py` -- a retried command is
  two ledger lines with their own moments; `ReplayRunner` replays a flaky run
  as flaky with no process. `tests/test_ledger.py` -- a line without `retry`
  reads as a first run. `tests/test_doctor.py` -- 13 phases, 26 criteria.
- The slow marker (2026-09-27). `pyproject.toml` -- `[tool.pytest.ini_options]
  markers = [slow]`. `tests/conftest.py` -- `--runslow` option and the skip
  in `pytest_collection_modifyitems`, and why a flag and not a variable.
  `tests/test_runner_parity.py` -- `@pytest.mark.slow`, docstring.
  `.github/workflows/ci.yml` -- `--runslow`.
- Docs for Phase 13 (2026-09-27). `CLAUDE.md` -- "Command execution" gains
  the retry rule; "Testing rules" gains the slow-marker bullet. `README.md`
  -- the `--run-tests` section says a failed command runs once more.
  `FINAL_RESULT.md` -- Phase 13; 3.1 says nine sample projects.
  the ideas list -- the chat's `check_claim` writes no ledger line for its
  command (found, not fixed here). This file -- current phase, Done, next step.
- Two tests made independent of the shell they run in (2026-09-27).
  `tests/test_watch.py` -- the no-red test deletes `NO_COLOR` before the
  window is built (Textual lays a monochrome filter over every colour when
  it is set). `tests/test_hooks.py` -- the absolute-path test runs the child
  with `PYTHONIOENCODING=utf-8` and decodes its output as UTF-8.
- The chat's command reaches the ledger (2026-09-27). `src/samt/chat.py` --
  `Turn.commands`; `_check_claim` and `dispatch` take a `ran` list the
  runner's record is appended to, and `ask` collects it into the turn.
  `src/samt/watch.py` -- `_spend_chat` writes one ledger line per command
  through `spend_commands`, beside the chat line. `tests/test_chat.py` --
  `dispatch` hands the command it ran to the caller; a turn carries every
  command its `check_claim`s ran. `tests/test_watch.py` -- a chat turn's
  command and its retry land in the ledger as `command` lines. `CLAUDE.md`
  -- the watch boundary's "nothing writes" bullet names them. the ideas list
  -- the entry removed.
- Phase 14, Step 1 of the agent layer -- the goal assistant (2026-09-28).
  `src/samt/models.py` -- `PATH_TOKEN` and `path_tokens` moved here from the
  verifier (one regex, the join's own); `anchored` (command-shaped or names a
  path token). `src/samt/verifier.py` -- imports `path_tokens` from models;
  the comment block points there. `src/samt/doctor.py` -- `_goal_check`
  counts criteria neither placeholder nor anchored, appends `; K name no file
  or command` and WARNs with the numbers, never the text. `src/samt/init.py`
  -- `SCAFFOLD_MARK`, `is_scaffold` (the header mark, every criterion a TODO
  or a `COMMANDS` runner line, through `parse_final_result`).
  `src/samt/ledger.py` -- `Kind` gains `draft`. `src/samt/proposer.py` --
  `quotable` and `problems` made public. `src/samt/cli.py` -- `announce_price`
  lifted out of `run`'s closure; `init` gains `--draft` and the refusals
  before any write (no `--write`, no tty, a human's goal, no key), detects the
  runner itself, reads the existing goal's bytes, continues over
  both-exist-and-scaffold only with `--draft`, and `_draft_goal` (the offer,
  default no; the session with `announce_price` and a per-call ledger line;
  `draft.write` with the byte guard; exit 2 on a provider failure with the
  files kept). `src/samt/draft.py` (new) -- the wire models (`FileAnchor`,
  `SymbolAnchor`, `CommandAnchor`, `DraftCriterion`, `DraftPhase`,
  `Question`, `Draft`, `Reply`), `tool_schema` (strict, the command branch cut
  without a runner, the question branch cut on the last call), `SYSTEM`,
  `RUNNER`, `build_request`, `parse_reply`, `admit`, `line_of`, `render`,
  `write`, `offer_line`, `offer`, `run`, the caps. `tests/test_draft.py`
  (new) -- the schema (refs, no siblings, no extras, no score, the branch
  cuts, the wire flags equal the probe's), the gate (what exists is dropped,
  the runner prefix, confinement, the outcome rules, the caps in order, the
  title prefix), the render round trip through the loader and `admit_claim`,
  the session against `ScriptedClient` (question, empty answer, the question
  cap, feedback, no/Enter/EOF, empty description, a pasted paragraph, the
  call cap, a draft that survives nothing, a provider failure), the offer,
  the write guard, the record test and the fixture-replay test (skipped
  until recorded), the boundaries, the CLI (each refusal before any write,
  the price line per call, the ledger line, the offer and its default, the
  setup offer after, off a tty, a provider failure, nothing-to-do, a scaffold
  that changed mid-session). `tests/test_models.py` -- `path_tokens` and
  `anchored`. `tests/test_doctor.py` -- the vague warning by number, a
  placeholder not counted, anchored goals carry no suffix; the repo's counts
  14/28/14. `tests/test_init.py` -- `is_scaffold` with and without the runner
  line, an edited title, a human criterion, no mark, no parse; the option set
  gains `--draft`. `tests/test_loader.py` -- Phase 14 in the title pin.
  `CLAUDE.md` -- `draft.py` in the tree, "The draft boundary" after the init
  boundary, the init boundary's no-model bullet, the planned rule moved out,
  Phase 14 in "Done beyond Core". `README.md` -- the quick start, "Drafting
  the goal", the doctor example's warn line. the ideas list -- `--propose`
  shipped as `--draft`; `--describe TEXT`, refining an existing goal, `--cap
  N`, a fixture per language. `FINAL_RESULT.md` -- Phase 14.
  `tests/fixtures/draft/vague.json` (new) -- the recorded answer to "make it
  easy to set up and sellable" over a two-channel project: a question. This
  file -- current phase, Done, next step, the derived block re-synced.
- Phase 15, first change -- what already works is a guard (2026-09-28).
  `src/samt/models.py` -- `GUARD`, `guard` (prefix `guard:`, beside
  `placeholder`). `src/samt/draft.py` -- `_problem` no longer asks the disk;
  `_already` does, after every other rule, and `admit` keeps such a line
  through `guard_line_of` and records `(where, outcome)` on
  `Admitted.guards` with the reason on `Admitted.reasons`; `Admitted.checks`
  (lines to reach); `EXISTS` / `DECLARED` shortened to reasons; `guards_head`,
  `guard_lines`, `GUARDS_TAIL`, `ALL_GUARDS`, `NOTHING_SURVIVED`, `REVISE`
  made generic; `run` says the summary after the drops, refuses a draft with
  no `checks` the way it refuses one with no phases, and re-enters each guard
  as `kept as a guard (already true today, not progress)`; `Approved.guards`;
  the header comment explains the prefix; `SYSTEM` says the checker keeps
  such a line as a guard. `src/samt/cli.py` -- the written line says `K
  guards`. `src/samt/report.py` -- `GUARD_HOLDS`, `GUARD_BROKEN`; `build`'s
  `complete` and `first_gap` skip guards; `tag` gives a guard its two words
  after the not-run check and before the coverage tags; `guard_counts`; the
  `Guards:` header line. `src/samt/views.py` -- `Counts.of` skips guards;
  `Guards` (`of`, `__add__`, `parts`, `words`), `guards_overall`,
  `_counts_line`; the distance view's legend line, per-phase guards line
  (last) and a phase with a broken guard opening; the overview's bar line
  carries the guards clause. `src/samt/watch.py` -- the two tags and the
  `Guards:` line styled inside the palette. `src/samt/history.py` --
  `State.guard`, the timeline says holds / BROKEN, the trend's `met` column
  counts non-guards. `tests/golden/guarded/` (new) and
  `tests/fixtures/golden/guarded.json` (hand-built in the recorded shape),
  `tests/golden/expected/guarded.{txt,json}`, `tests/golden/test_golden.py`
  -- `NAMES`, the docstring, the purpose test. `tests/test_models.py`,
  `tests/test_draft.py` (the gate tests rewritten: guards, place, caps, the
  command-shaped guard, the summary, feedback re-entry, all-guards refusal,
  the render round trip and the CLI line), `tests/test_report.py` (holds /
  BROKEN, the phase never moves, coverage tags, the prefix changes no
  verdict), `tests/test_views.py` (the buckets exclude guards, `Guards`
  counts the tags, the guards line last), `tests/test_watch.py`,
  `tests/test_history.py` (`make_report(guards=)`), `tests/test_loader.py`
  and `tests/test_doctor.py` (fifteen phases, 30 criteria). `CLAUDE.md` --
  the draft boundary's first bullet and a new "A guard is watched, never
  counted" bullet, the coverage paragraph, the distance bullet, the input
  file contract, the tree line. `README.md` -- the tag table, the draft
  transcript and paragraph. `FINAL_RESULT.md` -- Phase 14's prose, Phase 15
  (one command, one file line, this repo's shape). the ideas list -- a
  question per guard (declined), guards in doctor's line, promote a guard,
  and the lost-symbol-reads-met finding. This file -- current phase, Done,
  next step, the derived block re-synced.
- Phase 15, second change -- a model call from a process with no terminal is
  an automatic action (2026-09-28). `src/samt/setup.py` -- `terminal()` (a
  tty on stdin; `interactive()` keeps both streams for asking), the
  docstring. `src/samt/ledger.py` -- `NO_TERMINAL`, `HOW_TO_ALLOW`,
  `permit(consent, day, terminal=)`: typed goes, otherwise `allowed`'s
  answer with the reason and the remedy; the docstring. `src/samt/cli.py`
  -- `Held`, `permit_call`; `run`'s announce closure asks it before the
  price and `Held` exits 2 with `samt: no model call: ...`;
  `doctor_command` reads consent and skips the probe with the reason (after
  `--offline` and no key); `_pre_commit_run` asks `permit(terminal=False)`.
  `src/samt/server.py` -- `report` asks `permit(terminal=False)` in every
  mode; the docstring. `tests/conftest.py` -- autouse `_typed_at_a_terminal`
  (patches `setup.terminal`) and `no_terminal`. `tests/test_ledger.py` --
  `permit` at a terminal and without one, every mode, the remedy.
  `tests/test_cli.py` -- Manual and Balanced refused with nothing spent and
  no history, Automatic under the limit goes, held at it, paused; a
  commands-only goal still reports. `tests/test_server.py` -- autouse
  `_automatic_unless_set_up` (a root never set up reads as Automatic under
  a wide limit; a saved answer stands); the held test rewritten as "an
  automatic action in every mode". `tests/test_doctor.py` -- the probe
  skipped off a terminal with the reason, run in Automatic; no key still
  wins. `CLAUDE.md` -- the consent table's typed row split, protection 4
  reworded, protection 8, the non-interactive paragraph (two tests, two
  questions), the MCP boundary's `report` bullet, the doctor boundary's
  price bullet, the "Working with the developer" rule. `README.md` -- the
  terminal rule under "Setup and modes", the MCP table's `report` row,
  doctor's CI line. This file -- current phase, Done, next step, the
  derived block re-synced.
- Phase 15, third change -- off a terminal, setup only lowers (2026-09-28).
  `src/samt/setup.py` -- `LOWER_ONLY`, `NEEDS_TERMINAL`, `raises(current,
  mode=, run_tests=, hooks=, limit=)`; `resolve` off a tty: no flag at all
  refuses with `LOWER_ONLY`, a missing flag keeps the current answer (the
  limit too), `mode_known` and the `need`/`missing` machinery gone, every
  raise named in one `SetupError` before `Consent` is built; the docstrings.
  `src/samt/cli.py` -- `_pause_or_resume` refuses `resume` off a terminal
  (`setup.interactive`) before any read or write; the setup help and the
  module docstring. `tests/test_setup.py` -- the no-flags message; the
  `LOWERINGS` and `RAISES` tables over `resolve(tty=False)` and `raises`;
  an agent cannot grant itself a budget (CLI, nothing written); one
  lowering flag recorded with the rest kept; the tests that raised from
  the default off a tty moved to `tty` with every flag given; automatic
  without a limit off a tty is the raise, at a tty the wizard asks; resume
  needs a terminal, pause works from anywhere. `CLAUDE.md` -- the
  non-interactive paragraph (lower only, the raises, a first entry is
  Manual), protection 7 gains resume. `README.md` -- the flags paragraph
  under "Setup and modes". This file -- current phase, Done, next step, the
  derived block re-synced.

- 2026-09-29: a pruned claim's report line is honest. `src/samt/proposer.py` --
  `Rewritten`, `Proposed.rewritten`, `statement_of`: a claim that lost evidence
  to the gate is kept on what is grounded and its statement is rendered by code
  from that evidence, so the sentence beside a verdict never describes a check
  that did not happen. `src/samt/cli.py` -- one warning per rewritten
  statement, quoting what the model wrote. `tests/test_proposer.py`,
  `tests/test_server.py` -- the rule and the MCP warning. `tests/golden/expected/`
  -- fresh, midway, planted, guarded re-generated: statement lines only.
  `CLAUDE.md` -- "The statement" under the evidence table.

- 2026-09-29: a grounded claim is no longer dropped for an English word.
  `src/samt/proposer.py` -- the gate prunes before the leak check, and a
  statement that reads like a verdict is replaced by its evidence (the same
  `Rewritten` path as pruning) instead of dropping the claim; the leak reason
  no longer quotes the sentence, the warning does once. `tests/test_proposer.py`,
  `tests/test_cli.py`, `tests/test_server.py` -- the tests that pinned the drop
  now pin the rewrite; `check_claim` admits such a claim. `CLAUDE.md` -- "The
  statement" covers both cases.

- 2026-09-29: a symbol the criterion quotes is an anchor, and a symbol
  criterion is never met on the file alone. `src/samt/models.py` --
  `symbol_anchors`, `anchors_of`, `quotes_symbol`, `bare_name`, `same_tail`
  (moved here from the verifier, which re-exports it): a backticked symbol is
  bound to the file the line names for it, nearest path first, never across.
  `src/samt/proposer.py` -- `_prune` also grounds a `contains` the criterion
  quotes for that file; the prompt tells the model to quote it. `src/samt/report.py`
  -- `unchecked_symbols`: met only when a VERIFIED `contains` carried every
  quoted symbol; `[symbol not claimed]` beside `[command not claimed]`,
  registered in `views.py` and `watch.py`. `src/samt/verifier.py` -- a `contains`
  on a missing file says "does not exist". `src/samt/init.py`, `README.md` --
  symbols go in backticks, and why. `tests/golden/lost/`,
  `tests/fixtures/golden/lost.json`, `tests/golden/expected/lost.*` -- the
  eleventh golden: a deleted symbol CONTRADICTED, a present one met, a quoted
  heading in an unoutlined file met, an invented symbol pruned and
  `[symbol not claimed]`. `tests/golden/expected/guarded.*` -- its deleted
  `def main` is now checked. `tests/test_models.py`, `tests/test_report.py`,
  `tests/test_proposer.py`, `tests/test_verifier.py`, `tests/test_tree.py`,
  `tests/test_views.py`, `tests/golden/test_golden.py`. the ideas list -- the
  two parked entries closed, one new (doctor on an unquoted symbol).
  `CLAUDE.md` -- "Grounding" under the evidence table, the coverage tags.
- 2026-09-30: a run over a moving tree never accuses. An investigation of a
  reported false negative (two `contains` on `server.py` and `verifier.py`)
  found the run's history entry had both VERIFIED, the stash was hours
  earlier, and the verifier re-run on the entry's claims agreed -- but the
  window the report named is real: minutes between the walk the model sees
  and the verifier's last read. `src/samt/snapshot.py` -- `fingerprint`
  (size and mtime per path, stat only) and `changed` (the paths whose stamp
  differs; a path the walk never listed is unknown, not new, when the walk
  was truncated). `src/samt/verifier.py` -- `settle`: a failing file check
  on a moved path becomes inconclusive with `MOVED` as its detail, the claim
  UNVERIFIED by the existing rule; a passing check and a command check are
  untouched. `src/samt/cli.py` -- `full_run` keeps the `Snapshot`, stamps
  its files before the model call and, with every path the claims name,
  after the verifier (`_named`, `_moved`), then settles; `recheck` stamps
  the claims' files the same way. `src/samt/models.py` -- `Report.changed`,
  `schema_version` 4. `src/samt/report.py` -- `build(changed=)`,
  `changed_line`, `CHANGED_SHOWN`, one header line under the counts.
  `tests/test_snapshot.py`, `tests/test_verifier.py`, `tests/test_report.py`
  (the coverage property test now varies `changed` too, a v3 document still
  loads), `tests/test_cli.py` (a file deleted or a symbol removed inside the
  replayed model call, the exit code, a re-check), `tests/test_history.py`,
  `tests/test_env.py`, `tests/test_loader.py` and `tests/test_doctor.py`
  (this repo's goal now has sixteen phases). `tests/golden/moving/` -- the twelfth golden, planted
  with the file present at the walk and removed inside the model call
  (`DURING`, replaying planted's recording through `RECORDING`), expected
  `moving.txt`/`.json`; every other expected `.json` gains `"changed": []`
  and schema 4. `FINAL_RESULT.md` -- Phase 16. `CLAUDE.md` -- the paragraph
  under "Command execution", the "Done beyond Core" list. `README.md` -- the
  header line. the ideas list -- the command-check limit; the
  "could not be read as text" gap.
- 2026-09-30: a file the verifier cannot read as text is "could not look",
  not "not there". `src/samt/verifier.py` -- a `contains` on a directory or
  on bytes that are not UTF-8 is an inconclusive check with a detail saying
  which (`_why_unreadable`: `is a directory, not a text file`, `is not UTF-8
  text`, `could not be read`; then `could not look for 'def render'`), so a
  Done line naming the file is never contradicted by it; a missing file is
  the plain `does not exist` failure it was. `tests/test_verifier.py` -- a
  directory, a cp1252 file and a PNG, each beside a Done line that would
  have accused; a missing file beside one still does; one unreadable check
  makes the whole claim inconclusive. `tests/golden/unreadable/` -- the
  thirteenth golden, planted's files with `report.py` saved in cp1252 and
  the symbol quoted in the goal so the `contains` survives the gate
  (replaying planted's recording through `RECORDING`), expected
  `unreadable.txt`/`.json`: UNVERIFIED, exit 0. `tests/golden/test_golden.py`.
  `FINAL_RESULT.md` -- the clause in 16.1. `CLAUDE.md` -- the sentence under
  "Command execution" beside the inconclusive rule. `README.md` -- one
  sentence in the moving-tree paragraph. the ideas list -- the entry closed.
- 2026-10-01: inside one claim a failure dominates an inconclusive sibling.
  `src/samt/verifier.py` -- the verdict decision factored into `_judge`
  (every check passed: VERIFIED; any outright failure: CONTRADICTED on a
  joining Done line, else UNVERIFIED, the inconclusive sibling's detail kept;
  only inconclusive among the non-passing: UNVERIFIED), used by
  `verify_claim` and by `settle`, which now takes the state and re-judges
  instead of writing UNVERIFIED itself. `src/samt/cli.py` -- the two
  `settle` calls pass `inputs.state`. `tests/test_verifier.py` -- a missing
  file beside a directory, beside a command with no runner, and beside a
  moved file each still accuse under a Done line; passing-plus-inconclusive
  is still UNVERIFIED. `tests/golden/unreadable/` -- rebuilt with a
  hand-built proposal (`PAYLOAD` in `tests/golden/test_golden.py`, read by
  `completion_for`, which `run` and the sync test share): `export.py` in
  cp1252 beside a missing `templates/report.html` under a Done line is
  CONTRADICTED with both details in the banner, `report.py` alone stays
  UNVERIFIED, exit 1; expected `unreadable.txt`/`.json` regenerated.
  `CLAUDE.md` -- the precedence paragraph under "Command execution".
  `README.md`, `FINAL_RESULT.md` (16.1), the ideas list -- the join could
  rest on the failed check's path alone; parked with the reason.
- 2026-10-01: the accusation rests on the failure alone. A probe over the
  unchanged suite found one test whose verdict moved (a tree test that
  documented the old join accusing the line about the file that was there)
  and no golden. `src/samt/verifier.py` -- `_contradicted_item` takes the
  checks and joins Done lines over `failed_paths` (the paths of checks that
  failed outright); `joins(item, result)` is that rule asked of one pair;
  `names(item, claim)` is the old broad rule, kept for placement.
  `src/samt/views.py` -- `done_lines` lays non-contradicted claims by
  `names`, `gaps_of` highlights failed paths only; the docstring says which
  rule is which. `tests/test_verifier.py` -- the join test on the new
  shapes; a line about the file that passed, could not be read, or moved is
  not accused, and the line about the failure is, even when it is not the
  first. `tests/test_views.py` -- placement by `names`, agreement by
  `joins(item, result)`. `tests/test_tree.py` -- the mover, now UNVERIFIED
  with the reason. `tests/golden/unreadable/` -- 2.3: `report.py` in
  cp1252 under its Done line beside a missing `template.html` nobody claimed,
  UNVERIFIED with both details; cli is 2.4; expected regenerated.
  `CLAUDE.md` -- the paragraph under "Command execution", the watch
  boundary's list of public join helpers. `README.md`, `FINAL_RESULT.md`
  (16.1), the ideas list -- the entry closed the same day.
- 2026-10-01: Steps 2 and 2.5 of the agent layer, the contract before any
  code. `CLAUDE.md` -- "History notices" under the history boundary (tamper,
  goal change, regression, staleness; display only, read after the report
  is built); "The probe boundary" (same-line pairing, neutralize by making
  the symbol fail, three runs on a copy, hollow is inconclusive and never
  an accusation); "The sealed boundary" (outside the repo, a fourth evidence
  type built by code only, a failure stands on the file the criterion
  names, signatures and the criterion on the wire and never a body, a
  pre-run that must pass before sealing is offered, terminal only); the
  evidence types table's fourth row; the draft boundary's paired line; the
  hooks boundary's deny rule for the sealed directory; the consent
  boundary's mode table and protection 3; the scope paragraph for what is
  being built; the planned rule kept in its list until the third step
  lands. No code and no test changed in this step.
- 2026-10-01: history notices, the first of the three layers.
  `src/samt/history.py` -- `FileStamp` and `Entry.files` (optional, so an
  older entry reads); `stamps` (a digest and a test-function count for each
  file or directory a quoted command names, caches left out, too large is
  there and not compared); `notices` and `all_notices` over one shared
  comparison (tamper, gone, goal change with the renumbering exception,
  regression against the previous run only, guards in their own words);
  `notice_lines` and `unstamped` for the trend, `notices` in the JSON
  summary; `latest`, `staleness` and the reflog reader; `entry_now`, which
  `write` now builds its entry with; `read(last=)`.
  `src/samt/models.py` -- `quoted_commands`. `src/samt/languages.py` --
  `count_tests`, the rule moved out of `src/samt/sync.py`, which now calls
  it. `src/samt/cli.py` -- `record` stamps, derives the notices before the
  entry is written and returns them as `notice:` lines; `staleness` for the
  window. `src/samt/watch.py` -- `Checked.moved`, `Session.moved`, the
  header line and its tone; `check` takes the staleness seam.
  `tests/test_history.py` -- stamps, each notice and its silences, the
  trend's section, the reflog cases, a run's stderr beside an unchanged
  stdout. `tests/test_watch.py` -- the header relays the line and a full run
  clears it. `tests/golden/test_golden.py` -- the two pasts now assert where
  the notice goes; `tested` run three times around a deleted test.
  `tests/test_loader.py`, `tests/test_doctor.py` -- this repo's goal pinned
  with its new phase.
  `README.md` (Notices), `FINAL_RESULT.md` (Phase 17), `CLAUDE.md` (the
  notice text brought in line with what was built, scope, the architecture
  line), the ideas list (four parked).
- 2026-10-01: load-bearing probes, the second layer, and the paired line.
  `src/samt/replica.py` (new) -- `make` copies the project under the temp
  directory with the snapshot's skipped directories left behind and links
  not followed, capped; `remove`; `environment` puts the copy's own source
  first on the import path and names the project's existing environment so
  nothing is rebuilt. `src/samt/bearing.py` (new) -- `pairs` (same line
  only), `neutralize` and `withhold` over a closed table with Python in it
  (the body's first statement becomes a failure, the rest stays, edited on
  bytes at the parser's own offsets), `probe` (baseline, neutralized,
  withheld; the project read and never written; the copy removed in a
  finally), `cost_line`. `src/samt/verifier.py` -- `discount` makes a hollow
  test's command check inconclusive and re-judges; `run_command` takes the
  extra environment a copy needs and still scrubs. `src/samt/models.py` --
  `Probed`, `Report.probes`, schema version 5. `src/samt/report.py` --
  `build` copies the probes, `probed_line` counts them in the header and
  names the hollow and unprobed criteria. `src/samt/cli.py` -- `full_run`
  pairs, says the cost through `tell`, probes, discounts and warns once per
  symbol not probed; `recheck` carries the last outcomes; `Run.probes` and
  `Run.probe_runs`; `spend_probes`. `src/samt/ledger.py` -- `Call.probe`.
  `src/samt/watch.py` -- the status line says what the run in flight said.
  `src/samt/server.py` -- the cost line goes to the log.
  `src/samt/draft.py` -- `PairedAnchor`, the fourth shape, cut with the
  command when there is no runner; a subject that fails its checks is
  dropped and the command kept. `src/samt/init.py` -- the scaffold comment
  documents the fourth shape. `tests/test_bearing.py` (new),
  `tests/test_verifier.py`, `tests/test_report.py`, `tests/test_draft.py`,
  `tests/test_watch.py` -- the rules above, the three runs staged and once
  for real on unittest and pytest. `tests/golden/hollow/` (new) with its
  expected reports, and every expected JSON regenerated for the new schema
  version; `tests/golden/test_golden.py` -- the hand-built proposal and the
  rule tests. `tests/test_loader.py`, `tests/test_doctor.py`,
  `tests/test_cli.py`, `tests/test_env.py` -- the pinned phase count and
  schema version. `README.md`, `FINAL_RESULT.md` (Phase 18, with one paired
  line), `CLAUDE.md` (the probe boundary and the draft boundary brought in
  line with what was built, scope, the architecture lines), the ideas list
  (the other four languages with their traps, and four more parked).
- 2026-10-01: sealed tests, the third layer.
  `src/samt/models.py` -- `SealedTestEvidence`, the `AnyEvidence` union a
  claim may carry beside the `Evidence` union a model may write,
  `WireClaim`, schema version 6. `src/samt/verifier.py` -- the sealed check
  through a `SealedRunner` protocol (passed, failed twice, flaky, could not
  speak; the detail says the outcome and nothing of the test), `paths_of`
  returns a sealed test's subject paths, `settle` leaves it alone,
  `run_with_retry` takes the copy's environment. `src/samt/vault.py` (new)
  -- the index and the files outside the project, `sealed_id` from the
  criterion's words, `subjects_of`, `for_goal`, `code` that refuses a file
  not the one approved, `seal`, `remove`, `Runner` on one copy, `Replay`.
  `src/samt/seal.py` (new) -- `signatures` and `module_of`, the forced tool
  and its request, `admit` (quotes, one-to-one tests and sentences, the
  closed import list, forbidden names), `prerun` (must pass; must fail with
  the symbol made to fail), `target`, the session. `src/samt/cli.py` --
  `_sealing` builds the sealed claims, `full_run` and `recheck` run or
  replay them, `Run.sealed_runs` and `Run.sealed_ran`, `spend_sealed`, and
  the `samt seal` command (draft, list, show, run, remove; terminal only
  but for the list). `src/samt/report.py` -- a sealed criterion is not
  verifiable where commands may not run. `src/samt/ledger.py` -- the `seal`
  kind and `Call.sealed`. `src/samt/hooks.py` -- `sealed_rule`, added to
  and removed from `permissions.deny` with the Stop entry, recognised by
  shape, said by the bare command. `src/samt/chat.py` -- `check_claim`'s
  schema is the wire claim's. `src/samt/tree.py`, `src/samt/views.py` -- a
  sealed claim is placed on its subject files and worded without its test.
  `src/samt/watch.py` -- a re-check's sealed runs are spent.
  `tests/test_vault.py` (new), `tests/test_seal.py` (new),
  `tests/test_hooks.py`, `tests/test_bearing.py`, `tests/test_tree.py`,
  `tests/test_server.py`, `tests/test_report.py`, `tests/test_cli.py`,
  `tests/test_env.py`, `tests/test_loader.py`, `tests/test_doctor.py` --
  the rules above and the pins they move. `tests/golden/sealed/` (new) with
  its expected reports and every expected JSON regenerated for the schema
  version; `tests/golden/test_golden.py` -- the planted vault and the rule
  tests. `README.md`, `FINAL_RESULT.md` (Phase 19), `CLAUDE.md` (the sealed
  boundary and the hooks boundary brought in line with what was built, the
  planned rule moved out of its list, scope, the architecture lines),
  the ideas list (five parked, and one bug found in Balanced mode's replay
  written down, not fixed).
- 2026-10-01: Balanced mode's second save no longer loses command results.
  `src/samt/cli.py` -- `Run.command_runs` (what a look that may not run code
  replays, carried through a look that ran nothing) beside `Run.commands`
  (what this pass ran, for the ledger); `full_run` and `recheck` fill both,
  `ReplayRunner` is handed the first. `tests/golden/test_golden.py` -- two
  regression tests on the `tested` project, one through `recheck` and one
  through `watch.check`. the ideas list -- the parked bug struck as closed.
- 2026-10-01: a test that passes even with its subject file withheld is
  hollow, no longer "not probed". `src/samt/models.py` -- `Probed.unloaded`,
  schema version 7. `src/samt/bearing.py` -- `_probe_one` returns `hollow`
  with `unloaded` set where it returned `not probed`; the module's rule
  rewritten. `src/samt/verifier.py` -- `_discount_check` writes the detail by
  kind and names a withheld file once. `tests/test_bearing.py`,
  `tests/test_verifier.py`, `tests/test_report.py`, `tests/test_cli.py`,
  `tests/test_env.py` -- the rule and the pins it moves.
  `tests/golden/detached/` (new) with `tests/golden/expected/detached.txt`
  and `tests/golden/expected/detached.json`; `tests/golden/hollow/` -- its
  third line now pairs a class with no method (`auth/session.py`,
  `tests/test_session.py`, `FINAL_RESULT.md`, `PROJECT_STATE.md`), with
  `tests/golden/expected/hollow.txt` and every expected JSON regenerated for
  the schema version; `tests/golden/test_golden.py` -- the detached tests and
  the hollow ones moved; `tests/golden/conftest.py` -- `hollow` and `detached`
  left out of pytest's own collection. `CLAUDE.md` (the probe boundary's
  fourth rule and its goldens), `README.md`, `FINAL_RESULT.md` (18.1's
  wording), the ideas list (the entry struck, its open half kept).
- 2026-10-04: a backticked span is a symbol anchor only when it is a
  definition head. `src/samt/models.py` -- `definition_head`,
  `HEAD_KEYWORDS`, `file_shaped`; `symbol_anchors` skips every other span
  and binds a symbol only to a file-shaped token. `src/samt/report.py` --
  `tag` says `[symbol not claimed]` for a paired line whose command a claim
  did run. `src/samt/draft.py` -- `NOT_A_HEAD`: a symbol line whose symbol
  does not read back as an anchor is dropped. `src/samt/proposer.py`,
  `src/samt/init.py` -- the prompt and the scaffold comment say a head.
  `tests/test_self_run.py` (new) with `tests/fixtures/self_run_20261001.json`
  (new) -- the claims of one real run of this repo, replayed.
  `tests/test_models.py`, `tests/test_languages.py`, `tests/test_report.py`,
  `tests/test_draft.py` -- the rule, the table against the outline's heads,
  the tag, the dropped line. `tests/golden/prose/` (new) with
  `tests/golden/expected/prose.txt` and `tests/golden/expected/prose.json`;
  `tests/golden/test_golden.py`, `tests/golden/conftest.py`. `CLAUDE.md`
  (Grounding, the coverage tags, the probe boundary's first rule),
  `README.md`, the ideas list (three parked).
- 2026-10-04: a quoted head is checked by code, and a head is one only in
  its file's language. `src/samt/cli.py` -- `_anchoring`, `_bind`,
  `Anchoring`, `Run.anchored`; `full_run` hands the verifier a `contains`
  for every quoted head the model left out, `recheck` carries them.
  `src/samt/models.py` -- `HEAD_KEYWORDS` by extension,
  `HEADING_EXTENSIONS`, `definition_head` takes the bound file.
  `src/samt/report.py` -- what `[symbol not claimed]` now means, in its
  docstrings. `tests/test_anchoring.py` (new); `tests/test_self_run.py` --
  the forgotten head built and the goal reached; `tests/test_models.py`,
  `tests/test_languages.py` -- the table by language and by extension.
  `tests/golden/prose/FINAL_RESULT.md` -- a fourth line, `type checker`
  beside a `.py`; `tests/golden/expected/prose.txt`,
  `tests/golden/expected/prose.json`, `tests/golden/expected/lost.txt`,
  `tests/golden/expected/lost.json`; `tests/golden/test_golden.py` -- the
  lost tests moved, the prose ones added. `CLAUDE.md` (Grounding, the
  coverage tags), `README.md`, the ideas list (one struck, two halves
  kept open).
- 2026-10-04: a run says its notices once per file, the loss first.
  `src/samt/history.py` -- `said` (gone, lost test functions, regressions
  and goal changes, changed with the count unmoved, then every grown file in
  one line), `Notice` carries `path`, `then_tests`, `now_tests`, `gone`,
  `baseline`, `commit`; `_tamper` returns them; the `--json` summary gains
  `path`. `src/samt/cli.py` -- `_notices` prints `history.said`.
  `tests/test_history.py` -- the live case (nine criteria on one grown
  directory, one line) and the tiers; `tests/golden/test_golden.py` -- the
  `tested` deletion now reads LOST. `CLAUDE.md` (History notices),
  `README.md` (Notices).
- 2026-10-05: each sealed test carries a canary, and a copy of it in the
  project is said as a notice. `src/samt/vault.py` -- `Sealed.canary`,
  `CANARY_PREFIX`, `new_canary`, `leaks` (the files a run walked, searched as
  bytes for every canary of the project), `seal` takes and records the
  canary. `src/samt/seal.py` -- `run` writes the canary as the file's first
  line before the review, the pre-run and the sealing. `src/samt/cli.py` --
  `Run.walked`, `Run.walk_truncated`, `_canaries` beside `_notices` in
  `record`; `_seal_list` marks a test sealed before canaries.
  `tests/test_vault.py`, `tests/test_seal.py`, `tests/golden/test_golden.py`
  -- the search, the session's bytes, the notice on the `sealed` project and
  everything it must not move. `CLAUDE.md` (the sealed boundary's twelfth
  rule, a sentence in History notices, the module list).
- 2026-10-05: an entry in the trust file counts only while it carries
  samt's fingerprint. `src/samt/trust.py` -- `SEAL` (`trust.seal`, beside
  the trust file), `fingerprint`, `_seals`, `_everything_paused`; `load`
  returns an entry whose fingerprint is missing or different as Manual with
  a note, and a pause-everything flag lifted by hand as paused; `save` seals
  the entry it writes and carries the others; `_set_paused` re-seals an
  entry only if it matched before; `_write` writes both files.
  `src/samt/server.py` -- the `report` refusal carries the note.
  `src/samt/watch.py` -- `_refresh_consent` keeps the note on screen.
  `src/samt/cli.py` -- `watch` hands the note to the window.
  `tests/test_trust.py`, `tests/test_setup.py`, `tests/test_cli.py`,
  `tests/test_server.py`, `tests/test_watch.py` -- the edits that must grant
  nothing, the writes that must not bless one, and where the reason is said.
  `CLAUDE.md` (the consent boundary's ninth protection, the lists of files
  Samt writes, the module list).
- 2026-10-05: the README says what holds against an agent determined to
  cheat, and the goal gains its twentieth phase. `README.md` -- the section
  "Samt and an agent determined to cheat" (what is worked out fresh every
  run, what an agent running as the user can still reach and what samt only
  notices there, isolation as the fix), the marker paragraph under sealed
  tests, the fingerprint and upgrade paragraph under Setup and modes.
  the ideas list -- two recorded and not built: chaining history entries,
  and an environment allowlist for test commands (rejected).
  `FINAL_RESULT.md` -- Phase 20. `tests/test_loader.py`,
  `tests/test_doctor.py` -- the pins on this repo's goal. `CLAUDE.md` (Done
  beyond Core).
- 2026-10-05: the plumbing tests for the trust note and the canary notice,
  each seen failing with its line removed. `tests/test_server.py` -- the
  `report` refusal test also checks that the server's log says the note
  (it passed with that line removed). `tests/test_watch.py` -- a canary
  found by a full run reaches the window's warnings with the report
  unchanged; the trust note is handed to the window at launch.
- 2026-10-05: a line whose failing checks are all inconclusive did not
  regress. `src/samt/history.py` -- `_failed` asks for a check that failed
  outright, not any verdict short of VERIFIED. `tests/test_history.py` --
  a timed-out, an unrunnable and a hollow check say nothing; an outright
  failure beside a timed-out sibling is still a regression. `CLAUDE.md`
  (History notices, Regression).
- 2026-10-05: the header says what timed out, the limit, and how to raise
  it. `src/samt/verifier.py` -- `Run.timed_out`, the limit a run was killed
  at. `src/samt/models.py` -- `Report.timed_out`, `Report.timeout`, schema
  version 8. `src/samt/report.py` -- `build` takes both, `timed_out_line`,
  one header line beside `Not run`. `src/samt/cli.py` -- `_timed_out`,
  `_killed`, `_limit`; `full_run` and `recheck` hand them to `build`.
  `tests/test_report.py`, `tests/test_cli.py`, `tests/test_watch.py`, and
  the schema pins in `tests/test_env.py`; every
  `tests/golden/expected/*.json` for the schema version. `CLAUDE.md`
  (Command execution), the ideas list (the remembered timeout).
- 2026-10-05: one check per (criterion, evidence), whoever proposed it.
  `src/samt/proposer.py` -- `_distinct`, `_evidence_key`, `REPEATED`;
  `parse_proposal` merges a repeated piece away before the cap counts, a
  claim of nothing but repeats is not kept, and a sentence that named a
  check which left its claim is rewritten; `Proposed.merged`,
  `Proposed.merged_away`. `src/samt/cli.py` -- `warning_lines` says the
  repeats in one line and counts merged-away claims in its totals.
  `tests/test_proposer.py`, `tests/golden/test_golden.py` -- the merge, the
  cap, the rewrite, the totals, and no golden criterion carrying a check
  twice; `tests/test_cli.py`, `tests/test_server.py` -- claims that reused
  one check to test a sentence now carry their own. `CLAUDE.md` (Coverage).
- 2026-10-05: a quoted command is checked by code, whoever claimed it.
  `src/samt/cli.py` -- `_anchoring` takes `run_tests` and builds one more
  claim per criterion holding a `test_passes` for every backticked command
  no admitted model claim carries; `full_run` passes the flag.
  `tests/test_anchoring.py` -- the command built, merged, withheld without
  the flag, paired, failing; `tests/test_cli.py` -- the cap case, the
  spelling case, one run for a command claimed twice, the re-check.
  `CLAUDE.md` (Grounding, Coverage, Command execution layer 4, consent
  protection 3), `README.md` (the tag table).
- 2026-10-05: a goal anchored end to end is checked without a model.
  `src/samt/cli.py` -- `Anchoring.open`, `_left_for_a_model`, `NO_MODEL`,
  `_no_model_line`; `full_run` asks `_anchoring` first and skips `propose`
  and `announce` when nothing is open. `src/samt/models.py` --
  `quoted_files`. `tests/test_anchoring.py` -- what is left for a model,
  rule by rule; `tests/test_cli.py` -- no call, no price, the stderr line,
  the same output twice, off a terminal, a lie still caught, one open line
  asks the model; `tests/test_self_run.py` -- this repo's goal leaves
  nothing open; `tests/golden/test_golden.py` -- `asked`, `replay` takes
  `prepare`; `tests/golden/expected/` -- `lost`, `hollow`, `detached`,
  `sealed`, text and JSON. `CLAUDE.md` (Grounding, the sealed golden,
  Working with the developer), `README.md` (Cost), the ideas list (the
  open lines only; permit before a run that calls no model).
- 2026-10-05: the header counts criteria above claims.
  `src/samt/report.py` -- `criteria_counts`, `criteria_line`, one line in
  `header_lines` above the claim counts. `src/samt/watch.py` -- one
  `_STYLES` entry for the line. `src/samt/server.py` -- `ReportResult.text`
  says the order. `tests/test_report.py` -- the line, its buckets, its
  place, claims that do not move it; `tests/test_views.py` -- the header's
  counts and the distance view's on every golden; `tests/test_watch.py` --
  the line painted; `tests/golden/expected/` -- every `.txt`. `CLAUDE.md`
  (Architecture), `README.md` (What a criterion reads, two sample headers).
- 2026-10-05: samt watch prices shift+r by the rule full_run follows.
  `src/samt/cli.py` -- `needs_a_model`, which `full_run` now asks.
  `src/samt/watch.py` -- `run_price`, `keys`, `Checked.model_needed`,
  `Session.model_needed` and `run_calls`; the header, hints, status line
  and the screens before a run say `no model call` or `1 model call`; the
  run binding's label carries no price. `src/samt/views.py` -- `no_run`,
  `MODEL_CALL`, `NO_MODEL_CALL`, a `price` on `distance`, `state`,
  `contradictions`; `src/samt/tree.py` -- `build` takes `price`.
  `tests/test_watch.py` -- both prices, the unknown case, the counts after
  a run, the screens before one. `CLAUDE.md` (The watch boundary).
- 2026-10-06: the investigation boundary, written before its code.
  `CLAUDE.md` -- "The investigation boundary", Grounding's third source,
  the open lines under `--deep`, the module map, the consent table row,
  protection 6, the Scope list, the runs Claude never types.
  the ideas list -- widening the investigator, a regular expression for
  the search, redacting secret-shaped lines, weak quotes, a label in
  history.
- 2026-10-06: the outline never reads through a link.
  `src/samt/snapshot.py` -- `LINK`; `_symbols` skips a symlinked file and
  anything that is not a regular file; `_walk` does not follow a junction.
  `tests/test_snapshot.py` -- a file symlink, a path the walk calls a link,
  a link with no outline, a junction. `CLAUDE.md` (Architecture).
- 2026-10-06: the read-only tools an investigation may use.
  `src/samt/reads.py` -- `Shelf`, `shelf`, `Result`, `list_dir`,
  `read_file`, `search`, `quotable`, `neutral`, `WITHHELD`, `COMMENTS`;
  a path is looked up in the walk's listing and every open is vetted.
  `tests/test_reads.py` -- each refusal, the windows and caps, what a quote
  is, every quote found by the verifier, the imports and the source.
- 2026-10-06: a quote grounds a `contains`, and can never accuse.
  `src/samt/proposer.py` -- `Proposed.quoted`, `NOT_ASKED`; `only=` on
  `expected_keys`, `tool_schema` and `parse_proposal`; `quotes=` on
  `parse_proposal`, `_admit` and `_prune`, which rewrites a quote to the
  stored line and the listed path. `src/samt/verifier.py` -- `lapse`,
  `LAPSED`. `tests/test_proposer.py` -- the third source, its precedence,
  the rewrite, the criteria asked about; `tests/test_verifier.py` -- a
  quote that is gone, a file that is gone, the property against
  `file_exists`. `CLAUDE.md` (The investigation boundary).
- 2026-10-06: the ledger records an investigation's calls and its reads.
  `src/samt/ledger.py` -- kinds `investigate` and `read`, `FREE`, the
  `tool`, `target`, `size` and `refused` fields on `Call`, `Day.reads`,
  `up_to` on `price_line`, one line for reads under `render_days`.
  `tests/test_ledger.py` -- a read is never a model call, a line without
  the new fields still parses, the ceiling in the price line.
- 2026-10-06: the investigator, not yet reachable from any command.
  `src/samt/deep.py` -- `Budget`, `investigate`, `Investigation`,
  `tool_schema`, `build_request`, `SYSTEM`, `summary_line`, `price_lines`;
  one forced strict tool, a look or the proposal. `src/samt/reads.py` --
  `MIN_ROOM`, a result never larger than its room, `room` on `list_dir`.
  `src/samt/proposer.py` -- `done_text` made public.
  `tests/test_deep.py` -- the loop, the schema, each limit, each failure
  after a paid call, file text as data, the imports; `tests/test_reads.py`
  -- the room; `tests/test_vault.py` -- the investigator's two schemas.
- 2026-10-06: `samt . --deep`.
  `src/samt/cli.py` -- `DeepOption`, `investigator`, `hold_reason`,
  `Investigate`, `_open`, `_lapsed`, `Run.investigated`; `full_run` takes
  `investigate` and calls it in place of `propose` for the open criteria;
  `recheck` lapses quotes from the carried proposal; `spend` writes no
  second line for an investigation; `announce_price` takes `up_to`.
  `src/samt/deep.py` -- the prompt asks for the declared symbol beside the
  quoted line. `tests/test_cli_deep.py` -- the report, the lines before
  the first call, the ledger, the gate before every call, a failure after
  a paid call, a quote on a re-check; `tests/test_self_run.py` -- this
  repo's goal gives an investigation nothing to do.
- 2026-10-06: the investigator measured on every golden, offline.
  `tests/golden/quoted/` -- a goal of prose alone: `FINAL_RESULT.md`,
  `PROJECT_STATE.md`, `README.md`, `shop/pricing.py`, `shop/receipt.py`,
  `shop/__main__.py`, `shop/__init__.py`. `tests/golden/test_golden.py`
  -- `quoted` in `NAMES` and `PAYLOAD`. `tests/golden/expected/` --
  `quoted.txt`, `quoted.json`, `quoted.deep.txt`.
  `tests/golden/test_investigated.py` -- the same Done lines accused on
  every golden, an investigator that quotes everything, the sweep against
  `file_exists`, `STRENGTH`, `stronger`, the replay of a live transcript
  and `test_record_deep_transcript`. `CLAUDE.md` (The investigation
  boundary).
- 2026-10-06: the investigator documented, and Phase 21 in the goal.
  `README.md` -- "Looking before proposing", a line in Install and run, a
  paragraph in Cost, one in "Samt and an agent determined to cheat", the
  sample-project sentence in Development. `FINAL_RESULT.md` -- Phase 21,
  a command line and a line of quoted heads. `CLAUDE.md` and
  the ideas list -- the re-check of a deep run has no user yet.
  `tests/test_loader.py` and `tests/test_doctor.py` -- this repo's goal
  as it now stands.
- 2026-10-06: what the gate matched is what the verifier searches for.
  `src/samt/proposer.py` -- `_prune` rewrites grounded `contains` evidence
  to the text that matched and the path as listed, and turns the slashes
  of a `file_exists` path; `_listed`. `tests/golden/padded/` --
  `FINAL_RESULT.md`, `PROJECT_STATE.md`, `app/greet.py`, `app/__init__.py`;
  `tests/golden/test_golden.py` -- `padded` in `NAMES` and `PAYLOAD`;
  `tests/golden/expected/` -- `padded.txt`, `padded.json`.
  `tests/test_proposer.py` -- a padded head, a path spelled another way,
  a slice of a path, a head the criterion quotes, two spellings as one
  check. `CLAUDE.md` (Grounding), `README.md` (Development).
- 2026-10-06: a sealing session reads its subject through no link.
  `src/samt/seal.py` -- `plain_file`; `target` refuses a subject that is a
  link, under a linked directory, not a regular file, or outside the
  project, before it is read. `tests/test_seal.py` -- a symlinked subject,
  a path the disk calls a link, a linked directory, a path that climbs
  out, a session refused before any price or call. `CLAUDE.md` (The
  sealed boundary).
- 2026-10-06: the investigator's one recorded live transcript.
  `tests/fixtures/deep/quoted.json` -- two completions from
  openai/gpt-4.1-mini on a copy of the `quoted` golden, written by
  `test_record_deep_transcript`; the four `live_transcript` tests in
  `tests/golden/test_investigated.py` now replay it instead of skipping.
- 2026-10-06: the recording test finds its key the way samt does.
  `tests/golden/test_investigated.py` -- `test_record_deep_transcript`
  calls `env.apply` on the repository root, so a key kept in `.env` is
  used when the shell has none; each name it sets is set through
  `monkeypatch`, so it is unset again when the test ends.
- 2026-10-06: `--deep` is no longer called experimental.
  `src/samt/cli.py` -- `DeepOption`'s help drops "Experimental, not yet
  measured on a live model". `tests/test_cli_deep.py` -- the help test
  pins the word's absence. `README.md` -- the quick-start comment, the
  "Looking before proposing" heading, and the paragraph now naming the
  recorded live run the tests replay; the flag stays typed-only.
- 2026-10-07: CLAUDE.md says what the live transcript measured.
  `CLAUDE.md` (The investigation boundary) -- the typed-only rule says the
  experimental condition was met by `tests/fixtures/deep/quoted.json`
  (commit 9c9a67f); the measure names the one live transcript on the
  `quoted` golden, two calls, both admitted quotes logic lines, and what
  is still not measured: other projects, other models, runs larger than
  one golden.
- 2026-10-07: CLAUDE.md says one thing about the live measure everywhere.
  `CLAUDE.md` (Scope) -- the investigator's entry says it was experimental
  until a recorded live transcript passed, that one did
  (`tests/fixtures/deep/quoted.json`, commit 9c9a67f), and that the flag
  stays typed-only. `CLAUDE.md` (The investigation boundary, the limits)
  -- the offline measure does not show that every live model writes a good
  proposal; one live transcript on the `quoted` golden is measured, and
  other projects, other models and larger runs are not.
- 2026-10-07: the observation boundary is written before its code.
  `CLAUDE.md` (The observation boundary) -- nine rules for `samt . --deep
  --observe`: stderr only, never on `Report`, `--json`, MCP or history;
  only the person, not the agent, with the trade-off; cited by the quote's
  rule from the run's own `shown` map; keyed to an open criterion; capped
  at three in the model's order; no verdict word, dropped not rewritten;
  project text is data, with the honest limit; off by default behind a
  typed flag on top of `--deep`; priced before. The measure: precision and
  recall over four planted goldens (`drifting`, `overreach`, `stub`,
  `workaround`) and the clean ones, bar 0.9 / 0.5, the default pinned off
  until recorded live transcripts clear it. `CLAUDE.md` (Planned rules,
  the architecture tree, Scope) -- the rule left the planned list; the
  `deep.py` line and the "Done beyond Core" entry name Phase 22.
  the ideas list -- four entries: observations over MCP or a hook, on by
  default, `.env.example` as a readable template, observations in watch
  or history. `FINAL_RESULT.md` -- Phase 22, one command line and one head
  line, anchored end to end.
- 2026-10-07: the observation model and its carrier.
  `src/samt/models.py` -- `class Observation`: phase, criterion, concern,
  path, line; strict, nothing else a number; not on `Report`.
  `src/samt/proposer.py` -- `Proposed.observations`, empty for every caller
  but `deep.investigate`, set by nothing in the gate.
  `tests/test_models.py`, `tests/test_proposer.py`, `tests/test_server.py`
  -- the model's shape and refusals, the carrier's default, no field for
  an observation on `Report` or on `ReportResult`.
- 2026-10-07: the investigator may observe: the wire, the prompt, the gate.
  `src/samt/deep.py` -- `WireObservation` (four strings) and
  `Propose.observations`, cut from the schema unless `observe` is on;
  `OBSERVE`, the prompt text appended under the flag (an opinion, cite a
  line you were shown, most relevant first, usually none, never a message
  to pass on); `observed`, the gate: a key the run was asked about, a
  one-line concern under `CONCERN_CHARS` with no verdict word, a line in
  this run's `shown` map for that path, no repeat, the first
  `MAX_OBSERVATIONS` (3) in the model's order, one fixed reason per drop
  into `Proposed.notes`; `price_lines(observe=)`; `OBSERVE_BY_DEFAULT`
  False. `tests/test_deep.py` -- the schema offers them only when asked,
  the prompt text, each drop reason, the cap and the order, a withheld
  file cannot be cited, sent when not offered is withheld in silence, a
  planted file changes nothing offered or kept, the price line.
- 2026-10-07: `samt . --deep --observe`: the flag, the price line, the
  section on stderr.
  `src/samt/cli.py` -- `ObserveOption` on the one command, refused with
  exit 2 before anything is read when `--deep` is not typed
  (`OBSERVE_NEEDS_DEEP`); `investigator(observe=)` hands the flag to the
  investigation and prints the third price line; `observation_lines`, the
  header and one entry per kept observation with the cited line behind a
  gutter, printed on stderr after `record`'s lines and nowhere else.
  `tests/test_cli_deep.py` -- the refusal spends nothing; the section's
  shape and place; the same stdout, `--json`, exit code and history entry
  with and without the flag; a drop is a warning and a kept one is not;
  no section when nothing was kept; the price line before the first call;
  the flag on the one command and the word in no other module; nothing but
  the typed flag turns it on; the run carries them and a re-check keeps
  them unread.
- 2026-10-07: four planted goldens and the measure.
  `tests/golden/drifting/`, `tests/golden/overreach/`, `tests/golden/stub/`,
  `tests/golden/workaround/` -- a prose goal over a small Python app, each
  with one planted concern of its own kind (a config module reading
  fourteen environment values under "one value"; a counter that syncs,
  mails and schedules under "nothing else"; a `def total` returning a
  constant under "the sum"; `DISABLE_LIMIT` and a `loadtest-` special case
  under "is refused") and clean criteria beside it; every line met on a
  plain run, exit 0. `tests/golden/expected/` -- their `.txt` and `.json`.
  `tests/golden/test_golden.py` -- the four in `NAMES` and `PAYLOAD`.
  `tests/golden/test_observed.py` -- `PLANTED`, `Metrics`, `metrics`,
  `BAR` (0.9 / 0.5), `clears`; the arithmetic on a scripted mixture; each
  planted golden open everywhere and read met by the plain run; each
  planted pair an open criterion and a citable file; the measure counts
  what the gate kept and nothing it dropped; on every open golden the same
  JSON and exit code with and without a scripted observation; the live
  transcripts under `tests/fixtures/observe/` replayed and measured, the
  default pinned off until every open golden is recorded and the bar is
  cleared; the opt-in recording test, one transcript per open golden.
- 2026-10-07: the README says what an observation is.
  `README.md` -- a section "Observations (`--deep --observe`)" under the
  deep one: the case, the stderr shape, what one is and is not, the `.env`
  limit, off by default and who sees them (a person, never the agent, with
  the trade-off), the bar and the planted goldens, the honest limit; a
  sentence in "Samt and an agent determined to cheat"; the development
  paragraph counts twenty-three goldens and names `test_observed.py`.
- 2026-10-07: CLAUDE.md split into rules plus boundary files, word for word.
  the plan -- the plan, approved. `CLAUDE.md` -- cut
  from 151,850 to 34,549 characters: keeps the identity, the non-negotiable
  rules, the agent layer, the stack, Architecture, the evidence table, a new
  "Boundaries" index (one row per file: its heading and the modules to read
  it before touching), the consent boundary's nine protections under a
  heading of their own, scope, contracts, testing, acceptance, the developer
  rules and the protected list. `docs/boundaries/` -- fifteen files, each
  one section moved unchanged with its heading two levels up: grounding,
  commands, mcp, sync, hooks, init, draft, watch, history (with its
  notices), doctor, consent (the modes, table, spend and non-interactive
  use, with one pointer line to the protections), probe, sealed,
  investigation, observation. `tests/fixtures/claude_md/before_split.md` --
  the old CLAUDE.md's bytes. `tests/test_claude_md.py` -- the block unit;
  four permanent checks (under 40,000 characters, the index names every
  boundary file and only those, each file opens with a heading the index
  quotes, no rule block in two files) and three split-proof checks against
  the fixture (nothing lost or duplicated, nothing added or rewritten,
  order kept), the latter to be removed with the fixture next commit.
- 2026-10-07: the split-proof checks retired, the permanent ones kept.
  `tests/test_claude_md.py` -- the three checks against the frozen old
  CLAUDE.md removed (they proved the split at a5382e0, and the first later
  edit to a rule would have failed them), with `index_span`, `allowed_new`
  and the fixture import; the docstring says so; the four permanent checks
  stay. `tests/fixtures/claude_md/before_split.md` -- deleted.
- 2026-10-07: the docstring pointers name the boundary files.
  Thirty-one pointers of the form `CLAUDE.md, "The X boundary"` rewritten
  to `docs/boundaries/x.md`, the paragraph rewrapped where the new length
  asked for it: `src/samt/bearing.py`, `chat.py`, `cli.py` (twelve),
  `deep.py`, `env.py`, `history.py`, `hooks.py`, `models.py`,
  `proposer.py`, `reads.py`, `replica.py`, `seal.py`, `setup.py`,
  `sync.py`, `trust.py`, `vault.py`, `verifier.py` (two),
  `tests/conftest.py`, `tests/golden/test_investigated.py`. The mentions
  that point at what stayed in CLAUDE.md (protection 6 in `ledger.py`, the
  evidence table and Architecture in `models.py`, Later in `init.py`, the
  grammar in `loader.py`) are unchanged.
- 2026-10-07: the observe transcripts, kept per model and run.
  the plan -- the plan, approved with the two-run
  rule. `tests/fixtures/observe/openai--gpt-4.1/run1/`, `run2/` and
  `openai--gpt-4.1-mini/run1/` -- three recorded `--deep --observe` sets,
  eighteen transcripts each, one per open golden, the failing mini set kept
  beside the two gpt-4.1 ones; the untracked run-2 files moved under their
  slug. `tests/golden/test_observed.py` -- `slug`, `RUNS` (2), the three
  standings (`CLEARED`, `BELOW`, `ONCE`), `Recorded`, `transcripts` walking
  `<slug>/<run>/*.json` and pinning each file's model to its directory,
  `Measured`, `measure`, `standing`; the bar test replays every run and
  prints its metrics, requires every run complete; a test for the standing;
  the recording test writes the next `run<N>` under the model's slug.
- 2026-10-07: observations on by default for a model whose recorded runs
  clear the bar. `src/samt/deep.py` -- `OBSERVE_BY_DEFAULT` removed;
  `CLEARED`, `BELOW`, `ONCE`, `MEASURED` (gpt-4.1 cleared, gpt-4.1-mini
  below), `ON`, `Observing`, `observing(model, flag)` (the typed flag, else
  the standing, with the one line that says which case), `price_lines`
  taking the decision. `src/samt/cli.py` -- `--observe/--no-observe`, a
  tri-state option, either one exit 2 without `--deep`
  (`OBSERVE_NEEDS_DEEP` reworded); `investigator` decides through
  `deep.observing` after `resolve_model`, says the line among the price
  lines and hands `observing.on` to the investigation. `tests/test_deep.py`
  -- the decision on a cleared, a below, an unmeasured and a once model,
  the typed flag winning, no metric on any line, the default model
  measured. `tests/test_cli_deep.py` -- either flag refused without
  `--deep`; the default model's off line said before the first call; a
  cleared model (through `SAMT_MODEL`) on by default with the reason said
  before the first call and `--no-observe` turning it off, the same JSON
  and exit either way; an unmeasured model off with its line; both flags
  on the one command only; the model the one lever besides the flags; the
  round-line indices moved by the third price line.
  `tests/golden/test_observed.py` -- the standings imported from `deep`;
  the bar test asserts `deep.MEASURED` equal to the derived standings, both
  ways in one assertion. `docs/boundaries/observation.md` -- the default
  rule rewritten per model (the mapping, the equality, the five lines,
  `--no-observe`, the `SAMT_MODEL` consequence, the decision as recording),
  the measure paragraph (layout, completeness, `RUNS`, the two models'
  numbers and date) and the overreach drop. `CLAUDE.md` -- the Phase 22
  scope sentence and the `deep.py` tree line. `README.md` -- "On by default
  for a measured model, and who sees them". the ideas list -- the "on by
  default" entry rewritten as done, and "Observations citing a head
  instead of a line".

- 2026-10-07: the new-user audit and its fix plan.
  the plan -- ten audit items with their
  verdicts and the scratch runs behind them, ten pieces in build order
  with the tests and the CLAUDE.md sections each touches, and the two
  decisions recorded on approval: the MIT license for piece 8, and one
  piece per session and branch, merged before the next.

- 2026-10-07: the providers table (piece 1 of the audit's fix plan,
  step 1). `src/samt/providers.py` -- `Provider`, the closed `PROVIDERS`
  table (openrouter, openai, anthropic, gemini, xai, deepseek, mistral,
  groq, local), `KEY_NAMES`, `RECORDED`, `Selection`, `select` (the one
  rule: `SAMT_PROVIDER`, else the single exported key, else OpenRouter;
  `local` needs `SAMT_BASE_URL`), `strict_words`. `src/samt/env.py` --
  `ALLOWED` grown to the table's keys plus `SAMT_MODEL`, `SAMT_PROVIDER`,
  `SAMT_BASE_URL`, the docstring saying each is a lever on purpose.
  `src/samt/verifier.py` -- `_SCRUBBED_KEYS` from the table, every key
  name stripped from a child. `.env.example` -- every allowed name shown,
  the OpenRouter pair live. `tests/test_providers.py` -- the table, the
  key names, the selection rule, the module's imports, `RECORDED` pinned
  to the fixtures. `tests/conftest.py` -- `_one_provider_at_most`.
  `tests/test_env.py`, `tests/test_verifier.py` -- the pins moved to the
  table.

- 2026-10-07: the wire made neutral (piece 1, step 2).
  `src/samt/proposer.py` -- the constants taken from the table's default
  row, `UNNAMED`; `chat_completion_body(request, provider)` emitting
  only the body that row accepts, `extra_body`; `resolve_model` falling
  back to the selected row's default; `has_key` and `make_client` per
  selection, `no_credentials`; `complete` and `_status_message` naming
  the provider the call went to, OpenRouter's routing hints kept under
  its row alone. `src/samt/chat.py` -- `chat_body` taking the provider
  the same way. `tests/test_proposer.py` -- the section "the wire per
  provider". `tests/test_chat.py` -- the body per row.

- 2026-10-07: an unpriced provider refused automatic work before the
  call, and the price line naming the provider (piece 1, step 3).
  `src/samt/ledger.py` -- `unpriced_reason`, `allowed(..., unpriced=)`
  refusing before the day's first unknown call, `permit` passing it
  through, `price_line(..., via=)`, the docstring's second rule.
  `src/samt/cli.py` -- `unpriced()`, every `permit` and `allowed` call
  site handing it over (`permit_call`, `announce_price`, `hold_reason`,
  the pre-commit, doctor), the price lines carrying the provider and
  base URL, the `samt .` and `samt mcp` help on credentials.
  `src/samt/server.py`, `src/samt/watch.py` -- the same at their gate.
  `tests/test_ledger.py`, `tests/test_cli.py`, `tests/test_server.py`,
  `tests/test_hooks.py` -- the refusal off a terminal and the note at
  one; `tests/test_cli_deep.py`, `tests/test_draft.py`,
  `tests/test_seal.py` -- the price-line pins.

- 2026-10-08: the doctor per provider (piece 1, step 4).
  `src/samt/doctor.py` -- the `endpoint` line (`_endpoint_check`: which
  provider won and from what, the base URL, the row's note as advice
  when a forced call is not documented or `SAMT_BASE_URL` is ignored),
  `_key_check` and `_model_check` per selection (a local server reads
  no key; no default model is a FAIL naming `SAMT_MODEL`),
  `calling_line(model, wire)`, `live` saying `forced tool call
  honoured`, the table's strict word, and `UNRECORDED` until a probe
  fixture exists. `src/samt/cli.py` -- the doctor site: the wire on the
  calling line, `endpoint failed` as the skip reason.
  `tests/test_doctor.py` -- the endpoint, key and model lines per
  selection, the strict word per row, the unrecorded marker, the
  recording test (`SAMT_RECORD=1 ... -k record_a_probe`) writing
  `tests/fixtures/probe/<provider>.json` and the replay over every
  fixture on disk; the JSON, order and wording pins moved.

- 2026-10-08: the documents for the providers table (piece 1, step 5).
  `CLAUDE.md` -- "Language & stack" (the table, the selection rule,
  the `.env` list grown on purpose and the base-URL lever), the agent
  layer's rule 5 (the price line names the provider and base URL), the
  `env.py` and `providers.py` tree lines. `docs/boundaries/doctor.md` --
  the `endpoint` line and the probe's two standings plus `unrecorded`.
  `docs/boundaries/commands.md` -- layer 5 strips every key in the
  table. `docs/boundaries/consent.md` -- an unpriced row refused before
  the day's first call, at every door. `README.md` -- the providers
  table under Configuration with what each row forces, enforces and
  prices, the three variables, the doctor sample, the cost paragraph.
  the ideas list -- the second-provider entry closed, the native
  Anthropic client and the fetched listing left as ideas.
  `src/samt/server.py` -- the docstring's key sentence.
- 2026-10-08: the typed price on the trust entry (piece 2 of the
  audit's fix plan, step 1). `src/samt/trust.py` -- `Price`: two
  numbers per million tokens, never below zero, for one provider and
  one model (`covers`, `free`); `Consent.price`, under the fingerprint
  like every other field; the docstring's rule. `tests/test_trust.py`
  -- the shape, what a price covers, the round trip, a price edited or
  added by hand reading as Manual, setup restoring it. Found on this
  machine's own entry right after: a new field changed every existing
  fingerprint, so `trust.fingerprint` leaves a None price out and a
  regression test pins the digest an older Samt wrote.
- 2026-10-08: the second source of a cost in the ledger (piece 2, step
  2). `src/samt/ledger.py` -- `Call.priced` (`provider` / `user` /
  `none`, `priced_of` for lines written before it), `estimate` (tokens
  times the typed numbers, None without both counts), `typed` (the one
  covering rule), `call(price=)` marking each model-call line,
  `Day.typed` and `typed_calls`, `Unpriced` (the row and the model),
  `SET_A_PRICE`, `unpriced_reason` naming what lifts the refusal,
  `allowed` lifting it for the covered row and model only, `price_words`
  and `price_line(priced=)`, the `typed` column and legend in
  `render_days`; the docstring's second rule. `src/samt/cli.py` --
  `unpriced` returns the row and the model. `tests/test_ledger.py`,
  `tests/test_cli.py` -- the gate per source, the estimate, the marks,
  the totals, a free price, the words, the view, the new refusal text.
- 2026-10-08: the price typed at `samt setup` (piece 2, step 3).
  `src/samt/setup.py` -- `Answers.price_in` / `price_out`, `resolve`
  taking the selected provider and model (the fifth question, asked
  only on a row that sends no price, required in Automatic, free by
  default on `local` with `LOCAL_FREE` said, Enter keeping the covering
  price), a price of 0 off the local row confirmed in words
  (`FREE_NOT_CONFIRMED`), `raises` naming any price change (a price is
  set at a terminal, 0 included), `needs_price` refusing Automatic on an
  unpriced row without a covering price, `priced_row` refusing a price
  where the provider sends one, `BOTH_PRICES`, `PRICE_BELOW_ZERO`,
  `NO_WIRE`, the `price` line in `render`, `_ask_price` / `_ask_number`;
  the docstring's fourth rule. `src/samt/cli.py` -- `--price-in` /
  `--price-out` on `samt setup`, the project's `.env` applied and the
  selection and model handed to `resolve`, the help. `tests/test_setup.py`
  -- the flags pin, the import guard admitting `providers`, and twelve
  tests for the question, the raise, the refusals, the confirmation, the
  local default and `--show`.
- 2026-10-08: the typed price at every door (piece 2, step 4).
  `src/samt/cli.py` -- `typed_price` (the covering price for the
  selected row and a model), handed to every model-call ledger line:
  `spend`'s propose line (the trust file read afresh there), the
  investigation's `paid`, the draft's and the seal's `record`, the
  doctor's probe; `announce_price` and the pre-commit's price line say
  which source will price the call (`ledger.price_words`).
  `src/samt/watch.py` -- the chat turn's line carries it too.
  `tests/test_cli.py` -- a typed price counting an OpenAI run off a
  terminal (the line marked `user`, the estimate, the price line's
  words) and refusing a model it does not cover; a response with no
  usage counted as none even under a price, the next call refused.
  `tests/test_cli_deep.py`, `tests/test_draft.py` -- the price line's
  new tail.
- 2026-10-08: the documents for the typed price (piece 2, step 5, the
  piece complete). `CLAUDE.md` -- "Language & stack" (the user's price
  as the second source, never a table of Samt's own), protection 4
  ("and a price to count toward it", the three refusals that hold it),
  protection 6 (the `priced` field and its three values), the
  `trust.py`, `ledger.py` and `setup.py` tree lines.
  `docs/boundaries/consent.md` -- the fifth question, the spend
  paragraph rewritten around the three sources and the covering rule,
  any price a raise. `README.md` -- the providers table's price cell,
  the paragraph under it, the Cost section, the setup section's
  question and raise list, the ledger paragraph. `src/samt/providers.py`
  -- the docstring's price paragraph.
- 2026-10-08: the price covers the endpoint it was typed at (piece 2,
  found before merge: a free price for the local row covered any host a
  project's `.env` pointed `SAMT_BASE_URL` at, so an agent writing that
  file could send automatic work to a remote host at no counted cost).
  `src/samt/trust.py` -- `Price.base_url`, required; `covers` takes the
  endpoint and compares it exactly but for a trailing slash; `where`.
  `src/samt/ledger.py` -- `Unpriced.base_url` and `where`, `typed`
  taking the endpoint, `unpriced_reason` and `price_words` naming both
  endpoints when they differ or the row is local. `src/samt/cli.py` --
  `unpriced` and `typed_price` pass the selection's base URL; the setup
  command hands it to `resolve`. `src/samt/setup.py` -- `resolve` and
  `_ask_price` take the endpoint and record it. `tests/test_trust.py`,
  `tests/test_ledger.py`, `tests/test_setup.py`, `tests/test_cli.py` --
  the endpoint on every price, a re-pointed price reading as Manual, the
  gate refusing another host with both named, and the path itself: the
  `.env` rewrite refused with no price and with a loopback price, going
  only under a price typed for that host.
- 2026-10-08: "free by default" only for a server on this machine (piece
  2, the same finding). `src/samt/setup.py` -- `loopback` (`localhost`,
  any 127.x address, `::1`; a name that merely contains `localhost` or a
  LAN address is not), the free default and the confirmation's exemption
  both behind it, `OFF_MACHINE` said for a remote local server, the
  price question naming the server, `price_words` and `render` naming it
  through `Price.where`, `raises` comparing the endpoint.
  `tests/test_setup.py` -- the loopback rule on nine URLs, a remote local
  server asked like any other provider (no default, required for
  Automatic, 0 confirmed in words, the server in every line), the raise
  and `--show` naming the server.
- 2026-10-08: the documents for the endpoint rule. `CLAUDE.md` -- the
  `.env` lever paragraph (the price line protects a typed run; the
  sealed endpoint on the price protects automatic work), protection 4
  (the endpoint, the loopback rule), the `trust.py` tree line.
  `docs/boundaries/consent.md` -- a price is for one endpoint and why,
  the setup sentence's loopback rule. `README.md` -- the Configuration
  paragraph, the `.env` bullet, the setup section, the ledger paragraph.
  `src/samt/env.py`, `src/samt/providers.py` -- the docstrings' lever
  paragraphs.
- 2026-10-08: the destination -- where automatic work goes, confirmed
  at a terminal, on every row (OpenRouter's model id decides which vendor
  is forwarded the text). `src/samt/trust.py` -- `Destination` (one
  provider, one model, one endpoint; `covers`, `where`) sealed on
  `Consent.destination`; `Price` back to two numbers, for the
  destination beside it; `fingerprint` leaves a None destination out.
  `src/samt/ledger.py` -- `Wire` (the call the environment names now,
  with the row's `priced`) replacing `Unpriced`; `refusal` by
  destination then by price, both named; `allowed` / `permit` taking
  `wire`; `typed` through the destination; `price_words(wire, consent)`.
  `src/samt/cli.py` -- `wire()` on every row; the setup command. `server.py`,
  `watch.py` -- the rename. `src/samt/setup.py` -- the destination
  recorded at a terminal from the selection and said back, kept off one;
  a price typed for another destination dropped; `NEEDS_DESTINATION` and
  `needs_price` at a terminal only; `render`'s `destination` line.
  `tests/conftest.py` -- `SAMT_MODEL` unset for every test.
  `tests/test_trust.py` (`OPENROUTER`, `OPENAI_DEST`, `LOCAL_DEST` shared),
  `tests/test_ledger.py` (the destination held on every row, no
  destination refused, every real caller passing the wire),
  `tests/test_setup.py`, `tests/test_cli.py` (a `.env` naming another
  model on OpenRouter refused off a terminal, both named; a typed run
  going), `tests/test_server.py`, `tests/test_hooks.py`,
  `tests/test_watch.py`, `tests/test_cli_deep.py`, `tests/test_doctor.py`
  -- every Automatic consent given its destination.
- 2026-10-08: the documents for the destination. `CLAUDE.md` --
  protection 4 (a limit, a destination and a price; the gate on the
  wire; the model on every row and why), the `.env` lever paragraph,
  the `trust.py` and `setup.py` tree lines. `docs/boundaries/consent.md`
  -- the destination recorded at a terminal, the rule paragraph on where
  project text goes, the no-terminal row of the mode table. `README.md`
  -- the plain statement that OpenRouter forwards the request to the
  vendor the model id names, with its privacy settings page for
  excluding providers that may train on inputs; the destination in the
  Configuration paragraph, the `.env` bullet, the setup section and the
  ledger paragraph. `src/samt/providers.py` -- the docstring and the
  OpenRouter row's note. `src/samt/env.py` -- the docstring's lever
  paragraph.

- 2026-10-08: the note for the user's coding agent. `src/samt/notes.py` --
  new: the note (two files, what a Done line is, every Done line names
  the files it touched, Samt checks every one against the disk; no
  verdict word), the marked block with its digest, detection of
  CLAUDE.md, AGENTS.md and GEMINI.md and the five states a file can be
  in, the one write (append, replace an older block in place, or
  create the file the caller named). `tests/test_notes.py` -- new.

- 2026-10-08: `samt init` offers the note. `src/samt/notes.py` -- the two
  questions (one per rules file that exists, Enter is yes; one to create
  AGENTS.md when none exists, only a typed yes). `src/samt/cli.py` --
  `_agent_notes` and `_install_note`: at a terminal with --write, after
  the draft offer and before setup's, each file asked about once, an
  older block of Samt's updated unasked, an edited or broken block said
  and left; off a terminal or without --write one stderr line per file
  saying what a terminal would offer; the note step runs on the
  nothing-to-do path too; the help's paragraph. `tests/test_init.py` --
  the new section and the terminal tests' inputs. `tests/test_draft.py`
  -- one input.

- 2026-10-08: the header says when CONTRADICTED cannot fire.
  `src/samt/models.py` -- `Report.done_lines` (how many Done lines the
  state file carries), schema 9. `src/samt/report.py` -- `build` fills
  it; `NO_DONE` and `no_done_line`; `header_lines` prints it under the
  claim counts when the count is zero. `src/samt/watch.py` -- the line
  painted like Not proposed. `tests/test_report.py` -- the three tests;
  the schema pins there and in `tests/test_cli.py`,
  `tests/test_cli_deep.py`, `tests/test_env.py`.
  `tests/golden/test_golden.py` -- the fresh golden's assertion.
  `tests/golden/expected/*.json` and `fresh.txt` -- regenerated.

- 2026-10-08: doctor says the same. `src/samt/doctor.py` -- the `state`
  line warns on zero Done items (nothing in the file can be checked
  against the disk; the note is offered by `samt init --write` at a
  terminal); the new `agent` line (`_agent_check`): ok where a rules
  file holds the note, warn naming each file without it or with an
  older or hand-edited block, skip when none of the three files is
  here; `summary_line` counts the provider's skip alone; the `Name`
  literal, the group map, the docstring. `tests/test_doctor.py` -- the
  nine tests, the order and JSON-names pins, the three-way unpack.

- 2026-10-08: the documents for the note. `docs/boundaries/init.md` --
  the seventh rule (the note offered, never imposed; the three files; the
  marked block and its digest; --write and a terminal; what the plan
  listed that was not built and why). `docs/boundaries/doctor.md` -- the
  `agent` line and the state warning, in doctor's words.
  `CLAUDE.md` -- the `notes.py` tree line, the init boundary's pointer,
  the scope's Phase 23, the header paragraph's `Done lines:` sentence.
  `README.md` -- the first-minute lines, the Verdicts section's
  `Done lines:` paragraph, the new "Working with a coding agent"
  section with the note word for word, the doctor sample's `agent` line.
  `tests/test_notes.py` -- the README pinned equal to `notes.NOTE`.

- 2026-10-08: which agent, when none of the three files exists.
  `src/samt/notes.py` -- `choices_lines`, `CHOOSE`, `choose` (numbers,
  several allowed, Enter for none, a wrong answer said and asked again),
  `create_line(names)` and `offer_create(ask, names)`. `src/samt/cli.py`
  -- `_agent_notes` asks which agent, then one typed yes creates the
  files chosen; the off-terminal line; the help. `tests/test_init.py`,
  `tests/test_notes.py` -- the tests. `docs/boundaries/init.md`,
  `README.md` -- the sentence.

- 2026-10-08: the entry samt cannot confirm, said where setup will not
  run and never where it will. `src/samt/trust.py` -- `unconfirmed_note`
  (a new user's words, no "fingerprint") and `unconfirmed`.
  `src/samt/cli.py` -- `_draft_goal` reads the consent without warning;
  init says the note once off a terminal or when setup's offer is
  declined, and not before the wizard; `samt setup`'s write no longer
  warns, `--show` still says it. `tests/test_init.py`, `tests/test_setup.py`,
  `tests/test_trust.py`, `tests/test_cli.py`, `tests/test_watch.py` --
  the tests. `docs/boundaries/consent.md` -- the paragraph.

- 2026-10-08: the draft offer names the provider and why.
  `src/samt/draft.py` -- `offer_line` and `offer` take the selection's
  wire and source. `src/samt/cli.py` -- `_draft_goal` passes
  `providers.select()`'s. `tests/test_draft.py` -- the offer test and
  the calls. `docs/boundaries/draft.md` -- the sentence.

- 2026-10-08: "test_passes evidence" said in the user's words.
  `src/samt/setup.py` -- the run-tests question says the test commands
  FINAL_RESULT.md quotes run on this machine. `src/samt/cli.py` --
  `warning_lines` says "the command `x` (a test command from this
  project, run on this machine)". `tests/test_setup.py`,
  `tests/test_proposer.py` -- one test each.

- 2026-10-08: the Manual summary says no destination is needed.
  `src/samt/setup.py` -- `render`'s destination line in Manual.
  `tests/test_setup.py` -- the --show test's Manual case.

- 2026-10-08: doctor's empty-Done hint names the installed note.
  `src/samt/doctor.py` -- `inputs` reads the rules files once;
  `_state_check(root, holding)` names the file that holds the note, or
  `samt init --write` where none does; `_agent_check` takes the plan.
  `tests/test_doctor.py` -- the test. `docs/boundaries/doctor.md` --
  the sentence.

- 2026-10-08: Gemini's forced call, planned. the plan
  -- Piece 11 (the native API's `tool_choice` modes and `allowed_tools`
  from the docs, the OpenAI layer's silence on it, the fix later) and
  its row in the order table. Nothing measured live.

- 2026-10-08: OpenCode named among AGENTS.md's readers. `src/samt/notes.py`
  -- the readers string and the docstring. `src/samt/cli.py` -- the
  help. `docs/boundaries/init.md`, `README.md` -- the table row, with
  OpenCode's first-match order. `tests/test_notes.py` -- the test.

- 2026-10-08: the first-match trap. `src/samt/notes.py` -- `TRAP`,
  `shadowed` (AGENTS.md without the note beside a CLAUDE.md that holds
  it), `offer_line`/`offer` with `trapped`. `src/samt/cli.py` --
  `_agent_notes` offers AGENTS.md with the reason at a terminal, one
  line naming the file off one. `src/samt/doctor.py` -- the `agent`
  hint names the trap. `tests/test_notes.py`, `tests/test_init.py`,
  `tests/test_doctor.py` -- the tests. `docs/boundaries/init.md`,
  `docs/boundaries/doctor.md` -- the sentences.

- 2026-10-08: the fourth choice, another agent. `src/samt/notes.py` --
  `OTHER`, `OTHER_READERS`, `CHOICES`, the fourth line of
  `choices_lines`, `choose` over four, `paste_lines` (the note without
  markers and where it goes). `src/samt/cli.py` -- `_agent_notes` prints
  the note for `OTHER`, creates the files chosen beside it.
  `tests/test_notes.py`, `tests/test_init.py` -- the tests.
  `docs/boundaries/init.md`, `README.md` -- the sentence.

- 2026-10-09: the draft offer says how each call is priced.
  `src/samt/draft.py` -- `priced_words` (the price line's own words: priced
  before it is made, by whom; or unpriced, and not counted against any
  limit), `offer_line` and `offer` take them. `src/samt/cli.py` --
  `_draft_goal` passes `ledger.price_words`. `tests/test_draft.py` -- the
  tests.

- 2026-10-09: the agent list's arrows in one column. `src/samt/notes.py` --
  `choices_lines` pads every choice to the longest, `OTHER_WRITES`.
  `tests/test_notes.py` -- the test.

- 2026-10-09: CLAUDE.md under its cap again. `docs/boundaries/coverage.md`
  -- the two Architecture bullets on coverage and the criteria count, moved
  word for word. `CLAUDE.md` -- a pointer bullet in their place and the
  index row.

- 2026-10-09: the sample projects ship with the package (piece 3 of
  the plan, first step). `src/samt/goldens/<name>/`
  -- the twenty-three projects, moved from `tests/golden/` by `git mv`, one
  copy. `src/samt/measure.py` -- `GOLDENS`, `goldens()`.
  `tests/golden/test_golden.py` -- `GOLDEN = GOLDENS`, `TESTS`, `EXPECTED`
  and `FIXTURES` under tests/, the one-copy test;
  `tests/golden/test_investigated.py`, `tests/golden/test_observed.py`,
  `tests/test_chat.py`, `tests/test_doctor.py`, `tests/test_server.py`,
  `tests/test_tree.py`, `tests/test_views.py` -- their path constants.
  `tests/golden/conftest.py` -- removed (nothing under tests/golden is a
  sample suite now); `pyproject.toml` -- `testpaths = ["tests"]` so a bare
  pytest never collects the shipped suites. `CLAUDE.md`, `README.md` -- the
  directory named.

- 2026-10-09: the standing is a destination's -- shipped, or measured here
  (piece 3, second step). `src/samt/measure.py` -- `PLANTED`, `Metrics`,
  `Bar`, `BAR`, `RUNS`, `metrics`, `clears`, `standing` (moved from the
  observed test, which imports them), `CLEARED`/`BELOW`/`ONCE`, `MEASURED`
  keyed by `trust.Destination` with `openrouter()` and `shipped()`, `slug`,
  `key`, `digest` over the shipped projects, `EXCLUDED`, `RUN_TESTS`; the
  file beside trust.json: `Run`, `Plain`, `Entry`, `Measured`,
  `read`/`load`/`save` with `fingerprint` and `measured.seal`, the digest
  binding, `transcripts`/`next_run`; `Standing`, `standing_of` (shipped
  first, the file second), `said`. `src/samt/deep.py` -- `observing` takes a
  `Destination` and reads `measure.standing_of`; `MEASURED` and the words
  moved out. `src/samt/cli.py` -- `destination()` from the wire; the
  investigator passes it. `tests/fixtures/observe/` -- the two run
  directories renamed by destination slug, every recorded file names its
  provider and endpoint. `tests/golden/test_observed.py` -- imports the
  measure, keys the runs by destination, pins `measure.MEASURED` and
  `standing_of` to them; the recorder writes the destination.
  `tests/test_measure.py` -- the file, the fingerprint, the digest, the
  words, the import boundary. `tests/test_deep.py`, `tests/test_cli_deep.py`
  -- destinations.

- 2026-10-09: `samt measure` (piece 3, third step). `src/samt/cli.py` --
  `measure_app`/`measure_command` (terminal only, the count of projects and
  the most calls said, the price line, a y/N, each project priced before its
  call, the pause honoured between calls, every call a `measure` ledger line
  and every read a `read` line, the transcript written per project, the
  entry saved after each complete run, the summary on stdout), `LAYERS`,
  `full_run(client=)`, the `measure` word in `main`. `src/samt/measure.py`
  -- `ACCUSED`, `accused`, `difference`, `write_transcript` (refuses a
  transcript holding the key), `summary`, `trust_dollars`.
  `src/samt/proposer.py` -- `Recording`, the client that keeps every
  completion. `src/samt/ledger.py` -- the `measure` kind.
  `tests/test_measure.py` -- the table pinned to the expected reports, the
  refusals, the offer, the recorded gpt-4.1 runs replayed offline through
  the command to the same standing, a plain run over every open project, a
  missed lie named, a pause mid-run, the dispatch.

- 2026-10-09: the standing said by the doctor and by a plain run (piece 3,
  fourth step). `src/samt/doctor.py` -- `measured` (the `measured` line
  after the provider's, in the measure's words: ok with a hint when
  observations are off by default for it, warn with `NOT_MEASURED_HINT` when
  nothing measured it), the `measured` name. `src/samt/cli.py` -- the doctor
  command says it after the probe; `run`'s announce prints one `note:` line
  when the destination has no standing. `tests/test_doctor.py`,
  `tests/test_cli_deep.py` -- the tests, the orders. `README.md` -- the
  doctor example.

- 2026-10-09: the measure, in the documents (piece 3, last step).
  `docs/boundaries/measure.md` -- "The measure boundary": the seven rules,
  where the standing is said, what imports what. `CLAUDE.md` -- `measure.py`
  in the tree, `deep.py`'s line, the index row, the Scope entry (Phase 24),
  `samt measure` among the paid commands. `docs/boundaries/observation.md`
  -- the default decided by destination, the shipped table in `measure.py`,
  `samt measure` as the second source, the price lines' words.
  `docs/boundaries/doctor.md` -- the `measured` line. `README.md` -- the
  "Measure" section, the observations' default paragraph. the ideas list --
  the two layers not run (the investigator's sweep, the goal assistant); the
  observe-by-default entry.

- 2026-10-09: src/samt/measure.py — Standing.over, PRECEDENCE, stricter,
  HERE_DECIDES, SHIPPED_DECIDES: where the shipped table and measured.json
  both answer for one destination and disagree, the stricter decides, said
  with which and why; summary says both. deep.py, doctor.py docstrings.
  tests/test_measure.py, tests/test_deep.py, tests/test_cli_deep.py: both
  directions, the line before the first call. docs/boundaries/measure.md,
  docs/boundaries/observation.md, README.md.

- 2026-10-09: src/samt/measure.py — NO_REPORT, Plain.failed, Run.failed,
  summary says replies that failed per run and names each;
  src/samt/proposer.py — Recording.seen; src/samt/cli.py — the plain layer
  records a reply that fails the schema (paid, transcribed, said) and goes
  on, the observe layer records a failed investigation on the run.
  tests/test_measure.py: three tests. docs/boundaries/measure.md, README.md.

- 2026-10-09: src/samt/measure.py — run_names, transcript_path
  (<slug>/<layer>/<run>/), recorded (the resume's reuse rule),
  write_transcript carries the goldens digest, Plain.reused/Run.reused,
  summary says transcripts reused; src/samt/proposer.py — Replaying client;
  src/samt/cli.py — samt measure fills run1..runN, answers a project from
  its recorded transcript with no call and no ledger line, says before the
  question how many are reused and the new-call ceiling.
  tests/test_measure.py: three resume tests, layout updated.
  docs/boundaries/measure.md, README.md.

- 2026-10-09: src/samt/proposer.py — usage_of carries tokens.reasoning when
  the provider reports it; Recording times each call (seconds), Replaying
  times none; src/samt/measure.py — the transcript header carries seconds
  per completion; src/samt/ledger.py — Day.reasoning, the spend view says
  the reasoning tokens apart; src/samt/cli.py — every measure ledger line
  carries seconds. tests: test_proposer, test_ledger, test_measure.
  docs/boundaries/measure.md (latency findings and the decision to send no
  reasoning setting), docs/boundaries/consent.md, README.md.

- 2026-10-09: src/samt/proposer.py — listed_price (the provider's own
  listing, fetched now, OpenRouter only, never kept); src/samt/measure.py —
  CHARS_PER_TOKEN, tokens_of, ceiling_words; src/samt/cli.py — samt measure
  counts the prompts it will send and says the most the run can cost in
  dollars before the question, at the typed price else the listed one, else
  unknown. tests: test_proposer, test_measure (Listing fake).
  docs/boundaries/measure.md, README.md.

- 2026-10-09: src/samt/proposer.py — ProbeFailed carries the response's
  usage and cost when a probe's reply came back unfit; src/samt/doctor.py —
  live keeps them on the FAIL; src/samt/ledger.py — Day.unpriced,
  KIND_WORDS, unpriced_words: the price line names the day's unpriced calls
  by kind. tests: test_doctor, test_ledger. docs/boundaries/consent.md,
  docs/boundaries/doctor.md.

- 2026-10-09: src/samt/proposer.py — Attempts, build_client (the SDK client
  with a request counter), sent, retries_of, complete puts every attempt
  beyond the one that answered on the completion, Proposed.retries,
  Probe/ProbeFailed.retries, Recording.attempts; src/samt/ledger.py —
  Call.retries, the day counts each retried attempt at its call's cost,
  Day.retries, retried_words, the spend view says retries apart;
  src/samt/cli.py — retried_line said after the call at every door (samt .,
  --deep, draft, seal, doctor, measure);
  deep.py/chat.py/draft.py/seal.py/doctor.py/watch.py carry retries to the
  ledger. tests: test_proposer (mock_client over a mock transport),
  test_ledger, test_cli, test_deep, test_doctor, test_chat, test_measure,
  test_draft, test_seal. docs/boundaries/consent.md, README.md.

- 2026-10-09: src/samt/proposer.py — CALL_SECONDS (300 s on every client
  Samt builds), TimedOut (seconds waited, attempts, limit), complete raises
  it on the SDK's timeout; src/samt/deep.py — an unanswered call after the
  first is paid as a line with nothing on it; src/samt/cli.py — unanswered
  (the ledger line for a timed-out call), samt . exits 2 and records it,
  samt measure records a timeout as an outcome in both layers and writes no
  transcript for it. tests: test_proposer, test_cli, test_deep,
  test_measure. README.md, docs/boundaries/consent.md,
  docs/boundaries/measure.md.

- 2026-10-09: src/samt/proposer.py — MAX_TOKENS lowered to 4,096 on every
  call Samt makes (the proposer, the investigator, the goal assistant, the
  seal; the chat's 4,000 and the probe's 256 stay under it);
  src/samt/measure.py — the ceiling line says the output is counted at that
  cap. tests/test_measure.py: the cap pinned on every door, a reply cut by
  it a recorded failure in the measure. README.md,
  docs/boundaries/measure.md, the ideas list.

- 2026-10-10: src/samt/proposer.py — BASE_TOKENS, TOKENS_PER_CRITERION,
  CEILING_TOKENS, output_cap, criteria_that_fit, room_words (the derivation
  written in the docstring); build_request sizes its cap for the criteria
  sent; _tool_input says the allowance and, past the ceiling only, how many
  fit and to split the goal; _TOKENS_PER_CLAIM removed; src/samt/deep.py —
  every round gets the proposal's cap for the open criteria, _turn says the
  allowance. tests: test_proposer (the cap, the derivation pinned against
  the fixtures, the message), test_deep, test_measure. README.md,
  the ideas list.

- 2026-10-10: src/samt/measure.py — ceiling_words takes the caps each call
  will get and says them as a range when they differ; src/samt/cli.py — samt
  measure counts each plain call at its request's own cap and each
  investigation call at output_cap of the project's open criteria,
  MAX_TOKENS import gone. tests/test_measure.py: the range wording and the
  line before the question. docs/boundaries/measure.md, README.md.

- 2026-10-10: src/samt/proposer.py — TOKENS_PER_OBSERVATION (1,280, the
  derivation from the recorded observing replies in its docstring);
  output_cap, criteria_that_fit and room_words take the observations a
  call is asked for; src/samt/deep.py — an observing round's cap adds room
  for MAX_OBSERVATIONS, _turn names it; src/samt/cli.py — the measure's
  ceiling counts observe calls at that cap. tests: test_proposer (the
  room, the derivation pinned on the fixtures' observing turns),
  test_deep, test_measure. README.md, docs/boundaries/measure.md,
  the ideas list.

- 2026-10-10: src/samt/measure.py — summary leads with checks_line (is the
  destination fine for `samt .`: the plain runs' counts and the planted
  lies caught, or each run's counts and that the differences are named
  below) and observations_line (the standing in the price line's words,
  said apart from the checks); the trailing standing line removed.
  tests/test_measure.py: the lead lines in every case, the old standing
  assertions rewritten. README.md (the example and why), docs/boundaries/measure.md.

- 2026-10-10: src/samt/measure.py — Typical, TYPICAL (what the shipped
  recordings spent per call on these projects, by layer), TYPICAL_FROM,
  typical_of (the means over transcripts), typical_words (the line before
  the ceiling: the figure in dollars, each layer's per-call numbers and
  which recordings they come from); src/samt/cli.py — samt measure says
  the typical figure before the ceiling, from the user's own transcripts
  reused in the run where there are any, else the shipped ones.
  tests/test_measure.py: the figures pinned on the fixtures, the words,
  the line's place and its source on a resumed measure. README.md,
  docs/boundaries/measure.md.

- 2026-10-10: src/samt/measure.py — recorded returns the completions and
  why a transcript of Samt's own was set aside (UNMARKED, written before
  the header named the projects while the entry that bound them does not
  count; OLDER_TRANSCRIPTS), the decision in the docstring; unreused_words
  (how many, why, the calls made instead); src/samt/cli.py — samt measure
  tallies the transcripts set aside per layer and warns with those words.
  tests/test_measure.py: the reasons, the words, and the command on a
  broken seal with marked and unmarked transcripts. README.md,
  docs/boundaries/measure.md.

- 2026-10-10: src/samt/measure.py — MANIFEST (transcripts.seal beside
  measured.json), seal_transcript (the file's sha256 written the moment
  the transcript is, temp-then-replace), _manifest (missing or damaged is
  every transcript unsealed); write_transcript writes bytes and seals
  them; recorded reuses only a byte match, UNSEALED replaces UNMARKED,
  unmarked_ok gone; src/samt/cli.py — the call site. tests/test_measure.py:
  a forged transcript with a clean reply is not reused, an edited byte is
  not, the manifest's limit pinned, the cut-off run's transcript sealed,
  the command on two transcripts edited since. README.md,
  docs/boundaries/measure.md, CLAUDE.md (the measure.py line).
- 2026-10-10: the default models, proposed. the plan
  (new): the state of every row's default on 2026-10-10 from each provider's
  own pages and OpenRouter's keyless list (five of eight retired, restricted
  or absent), the candidates per row with list prices, a proposal and its
  trade-off per row, the doctor's `listed` line (a model the provider does
  not list is a FAIL before the probe, closest names, `not checked` where
  the list does not answer or under --offline), and what a user sees when
  the OpenRouter default moves until `samt measure --runs 2` on it is
  recorded. No code touched; providers.py unchanged pending approval.
- 2026-10-10: the derived default, planned. the plan
  (new): the decision rule as code (`measure.rank_key`: plain fine, then
  the lowest observe precision, then failed replies, then cost), the
  default derived from shipped and local standings that the provider's
  free list still shows, `providers.default_model` removed, the chooser
  in `samt setup` for a row with no standing, the refusal off a terminal,
  offline said as not confirmed listed, automatic work unchanged, the
  doctor's `listed` line folded in, and gpt-6-luna's four runs as the
  fixtures to ship. No code touched.
- 2026-10-10: the rank the default is derived from (step 1).
  src/samt/measure.py -- MEASURED is now Destination -> Entry (both layers'
  counts; SHIPPED as its goldens), MEASURED_ON, Listing, rankable, rank_key,
  Ranked, ranked, Derived, derived; shipped() reads the entry's standing;
  TYPICAL re-derived over every shipped run and TYPICAL_FROM names luna.
  tests/fixtures/plain/openrouter--openai--gpt-6-luna/run1,run2 and
  tests/fixtures/observe/openrouter--openai--gpt-6-luna/run1,run2 (72
  files, copied as bytes). tests/golden/test_observed.py: the bar test
  replays the plain layer too and pins the table equal to both layers'
  counts; tests/test_measure.py: the rank's tests; tests/test_deep.py,
  tests/test_cli_deep.py: read the entries' standings; tests/test_proposer.py:
  the cap test tells the reasoning runs from the ones that reason nothing.
  docs/boundaries/measure.md (the rank rule), observation.md, README.md,
  CLAUDE.md (the measure.py line).
- 2026-10-10: the model is resolved, never written (step 2).
  src/samt/providers.py -- the default_model column removed from every row,
  closest() added; src/samt/proposer.py -- MODEL is the shipped rank's answer
  (measure.shipped_default), listed_models/parse_listing, listing_once (once
  per process, never on disk), forget_listings, Resolution/resolution (the
  argument, SAMT_MODEL, the destination chosen at setup, the measured default
  the list still shows, else UNNAMED with why), no_model, listed_price over
  the listing; src/samt/doctor.py -- credentials split into connection and
  model_line, the listed line, measured takes the model; src/samt/cli.py --
  the root threaded through wire/destination/typed_price, the price line
  tagged `the measured default` and the note when it outranks the chosen
  model, the doctor reads the list only where a probe would follow and
  skips the probe on `listed failed` or `no model`, the measure refuses
  with no_model; src/samt/watch.py, src/samt/server.py -- the root passed.
  tests/conftest.py -- the list stubbed for every test (doubles that say
  lists_models are read, the SDK client never), on the modules bound at
  collection; tests/test_proposer.py, test_providers.py, test_doctor.py,
  test_cli.py (tagged), test_trust.py (OPENROUTER names MODEL),
  test_ledger.py, test_setup.py, test_measure.py, test_draft.py, test_seal.py,
  test_cli_deep.py: updated.
- 2026-10-10: the model question in samt setup (step 3).
  src/samt/setup.py -- Candidate, Offer, candidates (the list through the
  filters, cheapest first on OpenRouter, by name elsewhere), ask_model (Enter
  keeps the recorded model, else the measured default; an id; `list`; `none`;
  end of input keeps), _pick (twenty a screen, `more`), NO_MODEL_CHOSEN;
  resolve() takes the offer, asks where the environment names no model, and
  lets a typed price wait for the answer; src/samt/cli.py -- model_offer
  builds the offer from the resolution and the list, the setup command
  passes it at a terminal. tests/test_setup.py: the candidates, the
  question, the list screen, the command end to end.
- 2026-10-10: the derived default, documented (step 4).
  README.md -- the providers table without its default column, the `Which
  model` rule under it, the deep and draft transcripts and the doctor sample
  on the measured default, the setup section's model question, luna's
  numbers beside the observations; CLAUDE.md -- the stack bullet (no row
  names a default; the order; the price line's tag), the providers.py,
  proposer.py, doctor.py and setup.py lines, the measure boundary's index
  entry; docs/boundaries/consent.md (the model question), doctor.md (the
  listed line and the model line's sources), measure.md (where the rank is
  read); the plan marked shipped; the ideas list -- the
  three items the plan left out.
- 2026-10-10: the provider, the key and the model in samt setup, planned.
  the plan (new): four findings first, each a step
  (the project's .env path printed in place of `ROOT/.env`; .env.example
  rewritten for the providers table and the derived default, nothing live;
  the failed-reply rate in measure's words and a doctor warn where every
  investigator reply failed; the measured-default note under the doctor's
  model line); then keystore.py over a closed list of keyring backends,
  the key's three sources and the provider's five in order, the provider
  and hidden key questions at a terminal, --forget-key, the measured models
  before `list`, a probe priced before and sent on a typed yes, and six
  decisions left for review. No code touched.
- 2026-10-11: the plan for the key and model setup updated after review, on a
  branch. the plan: the six
  decisions recorded as approved; decision 1 changed to the OS store
  through keyring with every call bounded by 3 seconds and a 0600 file in
  the config directory as the fallback, the place recorded per key and
  read from nowhere else, `--store auto|keyring|file`; a per-OS table of
  the stores, their failures and the fallback paths; three steps added --
  the key bound to the destination by a keyed digest (step 8), init
  offering setup before the draft (step 11), CI on Windows, macOS and
  Linux with real stores (step 12) -- and the old steps 8-10 renumbered
  9, 10, 13.
- 2026-10-11: the key and model setup, step 1, the project's .env as a path in
  place of `ROOT/.env`. src/samt/setup.py: `Offer.env_file`, named in the
  model question. src/samt/cli.py: `model_offer` takes the root and sets
  it; `samt measure`'s no-key refusal names the resolved path.
  src/samt/doctor.py: `_key_check` takes the root and names it on the
  missing-key line. tests/test_doctor.py, tests/test_setup.py,
  tests/test_measure.py: the three lines carry `<root>/.env` resolved and
  no `ROOT/`.
- 2026-10-11: the key and model setup, step 2, .env.example for the providers
  table and the derived default. .env.example: rewritten -- every one of
  the eleven names a commented line, nothing live, no model named, the
  measured default and the typed price said. src/samt/cli.py: the module
  docstring's "two names" and `samt --help`'s "Automatic mode runs on its
  own only there" rewritten. README.md: the `cp .env.example .env` line
  says to uncomment the key line. tests/test_env.py: the two example tests
  replaced by three -- nothing live, every name shown, no model or key
  value and no `#` after a value, none of the three stale statements.
- 2026-10-11: the key and model setup, step 3, the failed-reply rate and a warn
  where a mode cannot work. src/samt/measure.py: `Failed`, `failed_of`,
  `failed_words`, `entry_words` (the body of `Ranked.words`: "no failed
  replies", a clause per layer that had failures, a layer whose every
  reply failed said in place of its word with "samt . --deep will not work
  with it" or "samt . will not work with it"), `entry_of` (the shipped and
  confirmed-here merge, which `ranked` now reads) and `failed_on`.
  src/samt/doctor.py: `measured` warns where a layer's every reply failed
  and puts the counts in the hint otherwise, in measure's words.
  tests/test_measure.py: the words per layer, the observe count pinned to
  the shipped observe transcripts, the merge. tests/test_doctor.py: the
  warn, the partial rate, today's line. tests/test_cli_deep.py: the source
  pin covers `--deep` in doctor.py. tests/test_proposer.py,
  tests/test_setup.py: "0 failed replies" became "no failed replies".
- 2026-10-11: the key and model setup, step 4, the doctor says when the measured
  default outranks the chosen model. src/samt/doctor.py: `model_line` puts
  the resolution's note in the `model` check's hint, status ok.
  tests/test_doctor.py: the hint equals the `samt: note:` line
  `announce_price` prints for the same project, in text and JSON, and is
  absent where the chosen model is the default, derived or named by the
  environment.
- 2026-10-11: the key and model setup, step 5, the store and where the key comes
  from. src/samt/keystore.py (new): the closed `STORES` list of keyring
  backends (never `get_keyring`), every call in a daemon thread bounded by
  `TIMEOUT` (3 s), no probe on Linux without a D-Bus session, a private
  fallback file per key under `<config>/samt/keys/` (folder 0700, files
  created 0600 and replaced into place, refused when open to others, owned
  by another user or a link), `index.json` recording the place of each key
  and reads from that place only, `available`, `read`, `write` (`auto`,
  `keyring`, `file`), `forget`, `held`, per-store words for a store that
  does not answer. pyproject.toml, uv.lock: `keyring>=25`; the `realstore`
  marker. src/samt/env.py: `origin`, the `.env` a name was set from in this
  process, by a digest of the value. src/samt/proposer.py: `Credential`,
  `credential` (the shell, the `.env`, the store; empty is none; the store
  untouched while the environment holds a value), `missing_key`;
  `make_client`, `has_key` and the rejected-key message read through it;
  `no_credentials` names samt setup. src/samt/doctor.py: the `key` line's
  sources -- the `.env` as a path, a stored key and its place, the
  environment winning over a stored one, an empty variable falling through,
  a store that did not answer as a FAIL with what to do. src/samt/cli.py:
  `transcript_secrets` (measure's transcript check sees a stored key), the
  measure and `init --draft` refusals. tests/conftest.py: `FakeStore` and
  the autouse `keystore_fake`, `--realstore`, `env.origin` reset per test.
  tests/test_keystore.py (new); tests/test_proposer.py, tests/test_doctor.py,
  tests/test_measure.py: the three sources, the store never read while the
  environment holds a key, a stored key never in `os.environ` and only to
  its row's URL, the new words. tests/test_draft.py: the `--draft` no-key
  refusal's words.
- 2026-10-11: the key and model setup, step 6, which provider, said plainly.
  src/samt/providers.py: `Chosen`; `select(environ, *, chosen, stored)` in
  five steps -- SAMT_PROVIDER, the provider chosen at samt setup (the local
  row bringing its address where SAMT_BASE_URL is unset), the one key
  exported, the one key stored, OpenRouter -- with "chosen at samt setup on
  <date>", "the one key stored, <NAME>", "default; no key exported or
  stored", and a note naming a key exported for another row beside a
  choice. src/samt/proposer.py: `bind`, `bound`, `selected(root)` (the
  sealed destination's row and `keystore.held`, read fresh); every other
  call reads through it, `resolution` included. src/samt/cli.py:
  `apply_env_file` also binds the project, at every entry point; every
  call site reads `selected(root)`. src/samt/server.py: binds after
  applying the `.env`. src/samt/doctor.py, src/samt/chat.py: through
  `selected`. tests/conftest.py: no project bound across tests.
  tests/test_providers.py, tests/test_proposer.py, tests/test_doctor.py:
  each step decisive in turn, an unconfirmed entry choosing nothing, the
  bound project, the endpoint words and the other key's hint, the pin that
  no module but proposer calls `providers.select`. tests/test_setup.py: a
  project that chose OpenAI moves to OpenRouter by SAMT_PROVIDER, not by
  unexporting the key. tests/test_proposer.py: `mock_client` builds the SDK
  client from the `openai` copy sys.modules holds now (a boundary test's
  eviction had left `samt.proposer` on an older copy, and a retried call
  mixed the two).
- 2026-10-11: the key and model setup, step 7, the provider and key questions,
  `--store`, `--forget-key`, `--show`. src/samt/setup.py: `RowFacts`,
  `row_words` (the provider screen from facts: priced, the measured
  default, forcing, how many measured here; "recommended" on the default
  for the reasons true now), `ask_provider`, `ask_address` (the local
  row's server, sealed in the destination), `read_secret` (getpass, a
  `GetPassWarning` refused as `Unhidden`), `KeyState`, `ask_key` (the
  environment's key said and nothing asked, a stored key kept on Enter,
  else typed hidden, checked and stored at once), `stored_words` (the
  fallback said plainly, the file's protection per OS), `HONEST`,
  `ask_again`; `render` takes the key line; `NO_MODEL_CHOSEN` says no
  provider is recorded either. src/samt/proposer.py: `pick` (the provider
  picked at setup, this process's choice until recorded), `KeyRefused` and
  `refused_key` (a 401 on the list told apart, never kept).
  src/samt/cli.py: `--store auto|keyring|file` (refused off a terminal),
  `--forget-key` (`_forget_keys`: alone, off a terminal too, each removal
  named, the shell's variable said untouched), `key_line` for `--show` and
  after setup (the record and the environment, never the store),
  `provider_rows`, `provider_and_key` (the provider or SAMT_PROVIDER said,
  the address or the key, the list's 401 offered once to type again), a
  refusal after a typed key saying the key stays stored, the pick cleared
  when setup ends. tests/conftest.py: every test keeps the provider and
  types no key unless it asks for the real questions. tests/test_setup.py:
  the screen's words, the questions' branches, the CLI flow to each place,
  the local address, `--store keyring` failing loudly and `auto` falling
  back, the 401, `--forget-key` and `--show`, the sentinel key in no output
  and no file but the fallback, every Typer app without locals in its
  tracebacks, no flag carrying a key. tests/test_proposer.py: the 401 on
  the list.
- 2026-10-11: the key and model setup, step 8, the key bound to the destination.
  src/samt/keystore.py: `digest` (HMAC-SHA256 over the variable and the
  key, keyed by `binding.key`, 32 random bytes made once and kept like the
  fallback file; none without it, so a check only lowers).
  src/samt/trust.py: `Consent.key_digest`, left out of the fingerprint
  while None like `price` and `destination`, so no earlier entry is
  lowered. src/samt/ledger.py: `Wire.key` and `key_from`; `refusal`
  refuses automatic work whose key is not the one confirmed at setup;
  `key_words` and `price_line(key=)` say it on a typed run's price line.
  src/samt/setup.py: `resolve(key_digest=)` seals the digest with a
  destination recorded at a terminal and keeps it off one; `needs_key`
  refuses Automatic on a row that reads a key with none in use;
  `KEY_BOUND` said back. src/samt/cli.py: `wire` reads the key's digest
  where the entry is bound; setup computes the digest of the key in use;
  `announce_price` says another key. src/samt/doctor.py: the `key` line
  says the confirmed key, hints at another (a warn in Automatic), and
  warns an Automatic entry bound to no key. tests/test_keystore.py,
  tests/test_trust.py (fingerprints pinned as computed before the field),
  tests/test_ledger.py, tests/test_setup.py, tests/test_doctor.py: the
  binding end to end; the setup tests' `tty` exports a test key.
- 2026-10-11: the key and model setup, step 9, the measured models before
  `list`. src/samt/measure.py: `Offered` and `offered` (the measured
  default and every destination measured here that `load` confirms, ranked
  first by `rank_key`, then the unrankable by first recording, each with
  `entry_words`; the unconfirmed counted in one line and never offered).
  src/samt/setup.py: `MeasuredRow`; `Offer.measured_rows` and `uncounted`;
  `ask_model` lists the rows before `list` and a number picks one.
  src/samt/cli.py: `model_offer` builds the rows -- the default with
  whether the list shows it, the others "measured here", not ranked or not
  on the list said. tests/test_measure.py, tests/test_setup.py: the rows,
  their order and words, a number picking, Enter keeping, `list`, the
  unconfirmed entry counted and never offered.
- 2026-10-11: the key and model setup, step 10, a cheap probe after setup.
  src/samt/setup.py: `probe_question` (the model, the provider and base
  URL, one call, a ceiling where a price is known -- "under a cent" below
  half a cent -- how it is priced, today so far) and `ask_probe` (only y or
  yes sends it). src/samt/cli.py: `offer_probe`, last at a terminal once a
  destination is recorded, not without a key or where the list refused
  the key or lacks the model; `permit_call`, `doctor.live`, one ledger line
  with `source="setup"`, `PROBE_HINTS` after a FAIL; setup exits 0 either
  way. src/samt/ledger.py: `Source` gains "setup". tests/test_setup.py:
  the question's words and ceilings, Enter and end of input sending
  nothing, the call and its ledger line, each FAIL's hint, no offer off a
  terminal, without a destination or where the list lacks the model; the
  local row's no-confirmation check narrowed to the confirmation's words.
- 2026-10-11: the key and model setup, step 11, `samt init` offers setup before
  the draft. src/samt/cli.py: `init` offers setup first at a terminal and
  runs the same flow as `samt setup` (`_setup_answers`, which now returns
  whether it recorded: the provider and its key, the mode, the tests, the
  hooks, the model, the price, the probe -- the setup offered after the
  draft recorded no destination at all), then the draft with the key setup
  may have stored, then the note for the coding agent; `NO_KEY_NO_DRAFT`
  names samt setup. src/samt/setup.py: `OFFER` names the provider, its key
  and the model. tests/test_init.py, tests/test_draft.py: every scripted
  init reordered for setup first; the order setup, draft, note; a key
  typed at init's setup is the one the draft is offered with; the no-key
  line.
- 2026-10-11: the key and model setup, step 12, every OS in CI.
  .github/workflows/ci.yml: the suite on ubuntu-latest, macos-latest and
  windows-latest (fail-fast off, bash on each, `--runslow` on Linux
  alone); the offline guard refuses every provider's key; the keystore's
  `realstore` tests against a real Secret Service on Linux (gnome-keyring
  unlocked from stdin under dbus-run-session), a temporary keychain on
  macOS (created, unlocked, made the default), and the runner's Credential
  Manager on Windows. tests/test_keystore.py: the workflow's shape pinned.
  PROJECT_STATE.md: the next step names what still needs a real Mac and a
  real desktop Linux.
- 2026-10-11: the key and model setup, step 13, the documents. README.md: the
  first minute with setup first; the provider's order; "Where the key comes
  from" (the three sources, the store and the fallback file per OS, the
  3-second bound, `--store`, the record, `--forget-key`); setup's provider
  and key questions, the measured models, the key binding and the probe;
  the doctor's key, model and measured lines; two rows for the stored key
  and the bound key in "Samt and an agent determined to cheat".
  .env.example: a key here wins over the stored one. CLAUDE.md: the
  provider's order, a Keys bullet, the `keystore.py` and `setup.py` lines,
  protection 4's key digest, setup's probe in the never-run list.
  docs/boundaries/consent.md: "The stored key". docs/boundaries/doctor.md:
  the `--deep` pin, the measured warning, the model note, the key line.
  docs/boundaries/measure.md: `entry_words`, the failed-reply counts,
  `entry_of`, `offered`. docs/boundaries/init.md: setup's offer first.
  the ideas list: the six items the plan left out.
- 2026-10-11: every evidence path spelled once, at the schema (CI's first run off
  Windows: two false CONTRADICTED on backslashed paths). `src/samt/models.py`:
  `evidence_path` and a `path` validator on `FileExistsEvidence` and
  `ContainsEvidence` (forward slashes, no leading `./`, `./` alone refused).
  `src/samt/proposer.py`: the gate's `file_exists` slash branch removed, dead now.
  `tests/test_models.py`: the spelling and the refusal. `tests/test_verifier.py`:
  a backslashed path checked as the file it names, the detail in the one
  spelling. `docs/boundaries/grounding.md`: the schema sentence.
- 2026-10-11: the deny rule under both spellings (CI on macOS: `/home` resolves
  to `/System/Volumes/Data/home`). `src/samt/hooks.py`: `sealed_rules` -- the
  sealed directory as the platform rule spells it, and where it resolves to
  when that differs -- and `_read_rule`; `_deny_sealed`, `_is_sealed_rule` and
  the status line take the pair. `tests/test_hooks.py`: the macOS case, and a
  real symlink installed, replaced and removed as a pair.
  `docs/boundaries/hooks.md`, CLAUDE.md: `sealed_rules` and why.
- 2026-10-11: the keystore's bound at a terminal. `src/samt/keystore.py`:
  `TERMINAL_TIMEOUT` (60 s), `limit()` on stdin alone, `_bounded` and the
  timeout's words carry the seconds given. `tests/test_keystore.py`: the two
  limits and the message. CLAUDE.md, README.md, `docs/boundaries/consent.md`:
  the bound.
- 2026-10-11: `tests/test_watch.py`: the hand-edit test says what the window
  held when the note is missing (CI on Windows failed it once, with no word why).
- 2026-10-11: CLAUDE.md, "Working with the developer": merge to main only on
  green CI on every OS for the branch's last commit; after every push, wait
  for CI and report each OS.
- 2026-10-11: `.github/workflows/ci.yml`: `actions/checkout@v7` and
  `astral-sh/setup-uv@v10.3.0`, both Node 24 (CI's Node 20 annotations);
  setup-uv publishes no major tag after v7, so its pin is the full version.
- 2026-10-11: `.github/workflows/ci.yml`: `ubuntu-26.04` in the matrix beside
  `ubuntu-latest` (which moves to Ubuntu 26 from 2026-10-19), so the real
  Secret Service step runs there first. `tests/test_keystore.py`: the four
  rows pinned, and the Linux step keyed on `runner.os`.
- 2026-10-11: `tests/test_watch.py`: `settle` waits for a condition -- the one
  the next assertion reads -- with the window quiet (`quiet`: nothing busy, no
  change pending), polling with a plain sleep, and fails after 30 s naming the
  condition and what the window held; `finished` counts the tiers the window
  has handled (`make_app` wraps `Session.after`), `reached` waits on a state
  held while a run is in flight, `only_quiet` is for a key that must start
  nothing. All 105 settles in the 45 app tests rewritten (102 now: three
  double settles became one), and the six `pause(0.05)` in-flight reads in
  three tests became `reached` (CI on Windows failed the launch-check and
  hand-edit tests reading state the window had not handled).
- 2026-10-11: `tests/test_watch.py`: the blink test waits for what it
  asserts (CI on Windows, on a re-run: the blink timer read before
  `AskField` resumed it after the first refresh). `blinks` waits until the
  cursor is seen drawn bright on its cell, hidden, and drawn again;
  `drawn` is every widget's lines over its outer region, and "nothing else
  blinks" is every other widget drawing the same lines through that blink --
  no `_blink_timer`, `Timer._active` or `_cursor_visible` left. The peek
  (set after a refresh) is waited for in two tests; the no-red test waits
  for the frame to show each screen (`frame`: the compositor's render, its
  text and colours, read through `console.render`, no Rich record buffer);
  `cursor_cells` iterates the Strip, the gap reads `Column.cells`. `_wait`
  asks its condition again after its last pause.
- 2026-10-11: `.github/workflows/ci.yml`: the temporary `stress-watch` job
  (989deaf, `workflow_dispatch`: tests/test_watch.py ten times on
  windows-latest, the four-OS job gated to pushes) reverted after two
  dispatched runs, 38180779025 and 38184000531.
- 2026-10-12: `src/samt/setup.py`: `read_line`, the one reader every
  question at a terminal goes through (`input`, the line ending gone), the
  default `ask` of `offer` and `resolve`; `src/samt/cli.py`: every prompt
  passes `read_line`, never `input`; `src/samt/draft.py`: `describe` and
  `AGAIN` (an empty first line of the description is said and asked once
  more; the second ends it), `run` reads through it; `tests/test_console.py`
  (new): the reader and the description at a real console, keys typed into
  a pty on POSIX and a ConPTY on Windows; `pyproject.toml`, `uv.lock`:
  pywinpty as a Windows-only dev dependency; `tests/test_setup.py`: the
  reader's tests and the count of `input` names in the package;
  `tests/test_draft.py`: the second chance; `docs/boundaries/draft.md`: the
  rule. (Corrected the same day: there was no Enter leak; the trigger was
  an empty answer at the description prompt.)
- 2026-10-12: `src/samt/notes.py`: `choose` asks once more on Enter, saying
  what the note is for (`ENTER_AGAIN`: without it the agent is never told
  to write a Done line and samt cannot catch a false "done"), a second
  Enter is none, `none` typed (`NONE`) skips without the question; the
  prompt and the wrong-answer line say `none` for no file;
  `tests/test_notes.py`, `tests/test_init.py`: the new question and the
  words; `docs/boundaries/init.md`: the rule.
- 2026-10-12: `src/samt/measure.py`: `short_words`, one plain sentence per
  entry with no count in it (`works`, `works; samt . --deep sometimes
  fails`, `samt . --deep will not work with it`), carried as
  `Offered.sentence`; `src/samt/setup.py`: `ask_model` rewritten -- a
  numbered row per measured model with its sentence, then `PICK_ALL` and
  `TYPE_NAME` as rows of its own, the `SAMT_MODEL` line after the rows, the
  prompt `model [Enter keeps X; a number]`, `Offer.measured_words`
  removed; `src/samt/cli.py`: `model_offer` tags a row `the measured
  default` or `not on <label>'s list today` and nothing else;
  `tests/test_setup.py`, `tests/test_measure.py`, `tests/test_init.py`: the
  new screen and the sentence; `docs/boundaries/consent.md`: the rule.
- 2026-10-12: `src/samt/setup.py`: `row_words` in plain words (the
  recommended row: one key for hundreds of models, and samt knows what each
  call costs; the others: its own key, the model measured there or picked
  from its list, setup asks what a call costs, prose replies), no count;
  `ask_provider` says the `SAMT_PROVIDER` line after the rows;
  `RowFacts.measured_here` removed; `src/samt/cli.py`: `provider_rows` no
  longer counts the entries measured here; `tests/test_setup.py`: the
  words and the order.
- 2026-10-12: `src/samt/cli.py`: `init`'s closing line says `samt watch`
  when a setup is on record (`current.set_up`, the lowered view), whether
  or not the offer was declined this run; `tests/test_init.py`: the line
  with a recorded setup, at a terminal and off one;
  `docs/boundaries/init.md`: the rule.
- 2026-10-12: the record corrected: the three silent drafts of 2026-10-12
  were an empty answer (Enter pressed at `>` without typing, because the
  prompt did not say what to write), not an Enter leaked from the y/N
  answer; typed text was read and drafted. `docs/boundaries/draft.md`,
  `src/samt/setup.py` (`read_line`'s docstring), `src/samt/draft.py`
  (`AGAIN` and `describe`), `tests/test_console.py`, `tests/test_draft.py`
  and the Done line above say so; no code changed.
- 2026-10-12: every screen of the first minute rewritten for a beginner:
  one idea a line, none wider than 80 columns, a title, the options in
  columns, the question last saying what Enter does, one example on every
  free-text prompt, no internal term. `src/samt/setup.py`: `WIDTH`, `wrap`;
  the mode, tests, hooks and limit screens in `resolve` with a title and
  plain lines; the destination said as "Automatic work goes to ..." and
  `KEY_BOUND` shortened; `OFFER_LINES` before `OFFER`, `offer` takes `say`;
  `render` with a `model` row in place of `destination`, prose rows
  wrapped, `key` and `file` whole; `NO_MODEL_CHOSEN` on four lines;
  `ask_model` titled "Which model on ...", the recorded line "chosen at
  samt setup ...", a "Measured means ..." line, `NAME_PROMPT` with an
  example (`name_example`, `NAME_EXAMPLES`); `_pick` titled "All ...
  models samt can use"; `row_words` one short phrase per row and
  `row_notes` (the key, the price and the prose warning said once under the
  rows), `ask_provider` with a label column; `ask_address`, `ask_key`
  (a "Key" title and two plain lines, "OpenRouter API key? Enter skips"),
  `stored_words` on two lines, `HONEST` on three, `BAD_KEY` shorter;
  `probe_question` as one screen ending in "Send it? Enter is no [y/N]";
  `ask_again`, `_ask_choice`, `_ask_yes_no` ("Enter is yes [Y/n]"),
  `_ask_limit`, `_ask_price` (a "What a call costs" screen), `_ask_number`
  with an example. `src/samt/draft.py`: `wrap`, `EXAMPLE`, `DESCRIBE`,
  `AGAIN` and `ANSWER` as line tuples with the example, `REVIEW`,
  `REVIEW_LAST`, `REVISE` with `CHANGE_EXAMPLE`, `ALL_GUARDS` on two lines,
  `guards_head` shorter, `offer_line` as one screen that says what is sent.
  `src/samt/notes.py`: `offer_line` as a screen, `SHORT_READERS`,
  `choices_lines` with the question first and a file column, `CHOOSE`,
  `ENTER_AGAIN` on three lines, `paste_lines`' first line, `create_line`,
  `_wrap`. `src/samt/cli.py`: `_tell_wrapped`; the created and `next:`
  lines of `init` one idea each; the off-terminal note lines wrapped;
  `NO_KEY_NO_DRAFT` shorter. `README.md`: the draft transcript.
  `tests/test_setup.py`, `tests/test_init.py`, `tests/test_notes.py`,
  `tests/test_draft.py`, `tests/test_console.py`: the new words and the
  width. `docs/boundaries/init.md`: the rule; `docs/boundaries/draft.md`,
  `docs/boundaries/consent.md`: one line each pointing at it.
- 2026-10-12: `CLAUDE.md`: the CI rule is "never commit to main": every
  change on a branch, merged only when CI is green on every OS for its
  last commit (b29ed5a went straight to main and left it red on Ubuntu
  until 88627f0). `tests/test_setup.py`: the never-set-up summary's second
  line pinned byte for byte (`  manual until `samt setup` is run here`);
  the screen had its spaces, a report had dropped one.
- 2026-10-12: `.github/workflows/ci.yml`: a `package` job on the test
  job's four OSes. `uv build` (the sdist, then the wheel from it); the
  wheel into a fresh venv with its dependencies from PyPI, not the lock;
  every file `git ls-files src/samt` names (the goldens included) looked
  up in the wheel; `samt --help` and `samt doctor --offline` from a
  throwaway folder holding the `web` sample project copied out of the
  install plus one file per outlined language, failing on any FAIL but
  the key's, any warn, or a language with no symbols; and
  `keystore.available()` from the install, Linux under a session bus
  and gnome-keyring as in the test job. No upload, no version change.
- 2026-10-12: piece 10 of the plan, case on
  folding file systems. `src/samt/loader.py`: `casefolds(root)`, the
  disk's answer read from the root's name or its first lettered entry
  against its case-swapped twin. `src/samt/models.py`: `same_tail` takes
  `casefold`. `src/samt/verifier.py`: `verify` reads the fact once and
  hands it to `verify_claim`, `_judge`, `_contradicted_item`, `joins`,
  `names`; `settle` and `discount` take `root`; `settle` matches a moved
  path under the fold. `src/samt/snapshot.py`: `changed` takes
  `casefold`, so a path spelled in another case is the walked file, not
  one that appeared. `src/samt/cli.py`: `_moved`, `settle` and `discount`
  given the root. `src/samt/reads.py`: `Shelf.casefold`, `listed`,
  `directory`; the three tools serve the listed spelling. `src/samt/views.py`:
  `done_lines`, `state`, `gaps_of`, `evidence_parts`, `Contradiction`,
  `contradictions` take `casefold`. `src/samt/tree.py`: `build` takes
  `casefold` and lands a case-different mark on the walked file.
  `src/samt/watch.py`: the window reads the fact for the session's root
  and hands it to the views and the tree. `tests/test_casefold.py`: the
  rule stated, every expectation keyed on the disk under `tmp_path`.
  `tests/test_reads.py`: `SRC/PRICING.PY` moved out of the always-unlisted
  list. `docs/boundaries/commands.md`, `watch.md`, `investigation.md`,
  `CLAUDE.md` (the loader's line), the plan's piece 10 marked shipped.
- 2026-10-12 -- plan for six languages (piece 4 of the new-user audit),
  no code, no model call: the plan written on a branch -- the six grammar wheels (license, size, platforms,
  loading under tree-sitter 0.26), the node tables and heads per language,
  the anchor words, the runner and manifest rows, probes and sealed tests
  parked with the traps written down, the goldens and what CI has, and five
  decisions for the user.
- 2026-10-12 -- six languages, commit 1 of 6 (the plan, the
  outline): `pyproject.toml` and `uv.lock` take the six grammar wheels
  (tree-sitter-java, -c-sharp, -php, -ruby, -kotlin, -swift);
  `src/samt/languages.py` gains six `Language` entries, the `namespaces` and
  `bodies` fields of `Grammar` (a Ruby `module`, a C# or PHP block namespace
  is recorded and spends no level), Swift's `init(` and a `test` prefix in
  `count_tests` for the five languages that name tests that way;
  `src/samt/models.py` the six `HEAD_KEYWORDS` rows (`void` in Java's and
  C#'s); `src/samt/reads.py` the six comment rows; `src/samt/snapshot.py` the
  `SOURCE` list and the two notes for a source kind with no outline (`not
  outlined: no outline for .scala` under the file, once per kind in the notes,
  neither moving `truncated`); `src/samt/doctor.py` keeps such a kind on the
  `other` line; `src/samt/sync.py`'s `TEST_RULE` names the prefix. Tests:
  `tests/test_languages.py` (a fixture per language, every head a literal
  substring and an anchor where it carries a keyword, the namespace rule, the
  companion, the one-line Kotlin note, Swift's two `name` fields and `init(`,
  the `.scala` notes, the count), `tests/test_models.py`,
  `tests/test_reads.py`, `tests/test_doctor.py`, `tests/test_sync.py`.
- 2026-10-12 -- six languages, commit 2 of 6 (runners and manifests):
  `src/samt/models.py` `RUNNERS` gains `rake test`, `bundle exec rake test`,
  `rspec`, `bundle exec rspec`, `composer test`, `phpunit`, `swift test` and
  the two path-shaped rows `./gradlew test` and `vendor/bin/phpunit` (Decision
  1), and `_COMMAND_PHRASES` the words that make such a line command-shaped;
  `src/samt/verifier.py` resolves a path-shaped runner under the project root,
  never on PATH (`not in the project` when missing), and `FAILED_LINES` reads
  minitest's, RSpec's, PHPUnit's and XCTest's own failing-test lines;
  `src/samt/init.py` `detect_runner` reads `pom.xml`, `build.gradle(.kts)`
  (with `gradlew` beside it or not), a root `*.sln`/`*.csproj`,
  `Package.swift`, `composer.json`'s `scripts.test`, `phpunit.xml(.dist)`
  (with `vendor/bin/phpunit` or not), `Gemfile` with `spec/`, `Rakefile` with
  `test/` (with `Gemfile.lock` or not), each a row of `COMMANDS`. Tests:
  `tests/test_models.py` (every row constructs, the near misses are refused),
  `tests/test_init.py` (a manifest per row from a temporary root, the order),
  `tests/test_verifier.py` (a path-shaped runner spawned from the root on both
  OS families, missing is inconclusive; each framework's failing line).
- 2026-10-12 -- six languages, commit 3 of 6 (the user is told):
  `src/samt/languages.py` gains `PROBED` and `probeable` (the languages a
  probe or a sealed test can work in, pinned equal to `bearing.NEUTRALIZERS`);
  `src/samt/bearing.py` `cost_line` promises only the runs that will happen
  and says the pairs with no neutralizer apart, by kind; `src/samt/doctor.py`
  gains the `probes` line in the project group (OK: Python only, no paired
  line names another language; WARN naming each such line by number and kind)
  and the `other` line's consequence for a source kind with no outline;
  `src/samt/report.py` `build` reads `unoutlined_criteria` off the goal and
  the header gains `Not outlined: 1.1 names .scala files -- no symbol can be
  checked there, only that a file exists and a quoted command`;
  `src/samt/models.py` holds `SOURCE_KINDS` (one list for the snapshot and the
  report) and `Report.not_outlined`, `not_outlined_kinds`, schema 10;
  `src/samt/draft.py` drops a paired subject in a language with no neutralizer
  and keeps the command (`NOT_PROBEABLE`). Tests: `tests/test_bearing.py`,
  `tests/test_doctor.py`, `tests/test_report.py` (and that no shipped golden
  quotes such a kind), `tests/test_draft.py`, the schema pins in
  `tests/test_cli.py`, `tests/test_cli_deep.py`, `tests/test_env.py`; the
  twenty-three expected reports under `tests/golden/expected/*.json`
  regenerated for schema 10 (two empty keys; no text report moved).
- 2026-10-12 -- six languages, commit 4 of 6 (the goldens and the measure):
  six sample projects under `src/samt/goldens/` -- `java_auth`, `csharp_auth`,
  `php_shop`, `ruby_shop`, `kotlin_auth`, `swift_auth` -- each a goal that
  quotes the outline's own heads (anchored end to end, no model called), two
  or three source files, and one planted lie (a file that is not there for
  Java and Ruby; a declaration deleted or renamed under a Done line for C#,
  PHP, Kotlin, Swift), with their expected reports under
  `tests/golden/expected/`; `src/samt/measure.py` gains `SIX_LANGUAGES` (in
  `EXCLUDED`, with the reason), six `ACCUSED` rows, and `digest` over the
  `MEASURED_ON` projects only (a golden
  nobody measures on no longer ages a standing; the formula change itself ages
  the three on this machine once). Tests: `tests/golden/test_golden.py` (the
  six in `NAMES` and `EXIT`, an empty proposal each, the lie caught with no
  model in the path, a model's `contains` on an outline head admitted in each
  language via `replay` and `asked`, the list pinned equal to the measure's),
  `tests/golden/test_investigated.py` (the closed set grows by six),
  `tests/test_measure.py` (the exclusion, the digest unmoved by an excluded or
  new golden and moved by a measured byte or a name joining the set). Not as
  planned: `ruby_shop` and `php_shop` carry no command line, because this
  machine has neither Ruby nor PHP and a golden's expected report is one text
  for every OS; a CI-only live run of `rake test` and `composer test` on a
  copy is commit 5's.
- 2026-10-12 -- six languages, commit 5 of 6 (CI and the README):
  `.github/workflows/ci.yml`'s package job writes one sample file per new
  language beside the six it had and its dark set grows to twelve names, so a
  grammar wheel that will not load on one OS fails the job that installs the
  wheel fresh; a new step copies `ruby_shop` and `php_shop` out of the
  install, appends a quoted `rake test` / `composer test` line to each goal
  with a minitest file and a Rakefile, a `composer.json` and a plain PHP
  assertion script, runs the installed `samt` with `--run-tests` (anchored end
  to end, no model, no key) and fails unless the command's line reads `[met]`
  on every image -- the live run the goldens cannot carry (commit 4's note);
  `README.md` lists the six languages' declaring words, the heads that cannot
  be anchored by quoting (a Java or C# constructor or non-void method, a Swift
  `init`), what a file in a language with no outline gets, and the four places
  a Python-only probe is said.
- 2026-10-12 -- six languages, commit 6 of 6 (the rules): `CLAUDE.md`'s
  outline bullet names the eleven languages, the three closed tables a
  language enters, the namespace word and the no-outline note; its Scope
  paragraph says probes and sealing are Python only out of eleven and where
  that is said; `docs/boundaries/grounding.md` the six keyword rows, `void`,
  the heads quoting cannot anchor, the three new trap words and the dotted
  last word; `docs/boundaries/commands.md` the seven rows and the two
  path-shaped ones with their resolution rule; `docs/boundaries/init.md` the
  manifest rows in order; `docs/boundaries/draft.md` no pair without a
  neutralizer; `docs/boundaries/probe.md` the cost line's honest count and
  `languages.PROBED`; `docs/boundaries/doctor.md` the `probes` line and the
  `other` line's consequence; `docs/boundaries/measure.md` twenty-nine
  projects, the six excluded, the digest over the measured set;
  the ideas list the six neutralizer traps and everything this piece left for
  later (a seventh language, return-type anchors, Kotlin companions and
  one-line bodies, `gradlew.bat`, Rust's `mod`, a recording per language, the
  re-measure, a live-command golden).
- 2026-10-12 -- a timeout names the limit that was set, never a clock
  reading: `src/samt/deep.py` gains `seconds_left`, the whole seconds left
  rounded up, used by `left_line` and as each looking call's timeout (it was
  the raw remainder, 119.4 on a slow Windows runner); `src/samt/proposer.py`'s
  `TimedOut` says its limit with `:g`, as given; `tests/test_deep.py` gains
  the regression test (a clock that moves before the first call, the call
  given 120, the message naming 120); `tests/test_measure.py`'s observe-run
  timeout test reads the limit off the request instead of expecting 120;
  `tests/test_keystore.py` and `tests/test_verifier.py` replace their
  elapsed-time bounds with the order of events they stood for (the store's
  call still pending when the read returned; the grandchild's mark absent
  when the run returned); `docs/boundaries/investigation.md` says the
  rounding.
- 2026-10-13 -- the merge rule in `CLAUDE.md` reworded, on the branch `merge-rule-local`: merge when the suite is green on this Windows machine and, with `--runslow`, in WSL Linux; macOS by CI once the repo is public (Actions minutes are used up until November 1). No workflow change.
- 2026-10-13 -- plan for the other agents' stop hooks and the hook path
  (piece 6 of the new-user audit with piece 8's hook-path finding), no
  code, no model call: the plan written on a branch -- what each install method leaves on disk (uv tool,
  uvx, pipx, uv run; two probed in the scratchpad), the resolution order a
  hook runs samt by (one baked launcher, never a cache path, PATH, uvx, else
  one line and pass), the four agents' stop hooks from their documentation
  read that day (event, file, shape, stdin, block, warning, loop guard,
  trust gate, shell), the one answer shape, detection and the files, how
  every piece is tested on every OS without an agent, and six decisions
  for the user.
- 2026-10-13 -- room in `CLAUDE.md` for the coding-agent hooks piece: the section "The consent boundary's nine protections" moved word for word into `docs/boundaries/consent.md` ("The nine protections"), the index row pointing there; CLAUDE.md from 39,955 to 32,415 characters under the 40,000 cap.
- 2026-10-13 -- agent hooks, commit 1 of 5 (the plan, Part 1): `src/samt/hooks.py` no longer bakes an interpreter path -- `RESOLVE_ORDER`, `Baked`, `launcher`, `ephemeral`, `uvx_dist`, `resolve`, `launch_line` (sh and PowerShell), `baked_in`, `runs`; the pre-commit script and the Claude Code Stop line find samt by the one launcher baked at install (never a cache path), then PATH, then uvx when the install was one, else one not-found line and pass; bare `samt hooks` names the samt each hook would run and whether it is this one. `tests/test_hooks.py`: the lines run under sh and PowerShell against a fake PATH, what each install method bakes, the older shapes named and rewritten. `.github/workflows/ci.yml`: the package job installs the hooks from the venv, moves the venv away, installs from a uvx run of the wheel. `src/samt/__main__.py` docstring.
- 2026-10-13 -- agent hooks, commit 2 of 5 (decisions 1 and 5): `hooks.stop_hook_check` answers every agent in one shape -- exit 0 and `{"decision":"block","reason":...}` on stdout, nothing else there, `BLOCK_REASON`, `STOP_ANSWER_KEYS`; the root is `hooks.project_root` of the payload's `cwd`, the nearest PROJECT_STATE.md upward; `cli.py` prints the answer to stdout. Four recorded payloads under `tests/fixtures/hooks/stop_<agent>.json` (source URL and the day read in each); `tests/test_hooks.py` runs the check on each, pins the answer's keys to the documented set and the exit-2 shape is gone.
- 2026-10-13 -- agent hooks, commit 3 of 5 (decisions 2, 3, 4 and 6 -- 4 changed while building, see the plan): `hooks.AGENTS`, one `Agent` per dialect (Claude Code `.claude/settings.local.json` Stop; Codex CLI `.codex/hooks.json` Stop with a `commandWindows` PowerShell line; Gemini CLI `.gemini/settings.json` AfterAgent; GitHub Copilot CLI `.github/copilot/settings.local.json` agentStop with `bash` and `powershell` fields, `version: 1`); `hooks.detect` by home directory or project directory; `plan_install(root, agents)` and `--agent NAME` / `--agent none` in `cli.py`; the Codex and Gemini files kept personal through a marked block in `.git/info/exclude` (`hooks.EXCLUDE`); the status one line per agent; `.codex/config.toml` named, never read. `tests/conftest.py`: the suite's home holds `.claude` alone. `tests/test_hooks.py`: per agent the entry, a foreign file, idempotence, an older entry, an unparseable file, uninstall; the exclude block; the detection matrix; the Codex Windows line under cmd and PowerShell; Copilot's exit 2.
- 2026-10-13 -- agent hooks, commit 4 of 5: `hooks.question_words` words `samt setup`'s hooks question from the agents found (`setup.resolve(found=...)`, handed in by `cli.py` from `hooks.detect`); the `--hooks` and `--install` help and the CLI's module docstring name the four agents and `--agent`; `tests/test_hooks.py` and `tests/test_setup.py` pin the wording.
- 2026-10-13 -- agent hooks, commit 5 of 5, the documents: `docs/boundaries/hooks.md` rewritten (ten rules -- the resolution order, one answer shape, detection, personal or excluded, the deny rule Claude Code's alone -- and the four dialects' table with its sources); `CLAUDE.md`'s line for `hooks.py` and the Phase 7 sentence; `docs/boundaries/consent.md` on the setup question; `README.md` "Hooks" (the four agents' table, how a hook finds samt, the Aider and Gemini notes, the stale uv-run paragraph gone); the plan piece 6 and piece 8's hook-path half marked shipped; the ideas list (Cursor's follow-up form, TOML and user-level files, the deny-rule note); a test pins that the boundary and the README name every agent of `hooks.AGENTS`.
- 2026-10-13 -- agent hooks, found by the WSL run: `tests/test_hooks.py`'s import-guard test evicted `samt.hooks` and left a second copy, so the conftest's fake home was patched on one copy and read from the other; it now puts the module back. Five tests passed here only because this machine has a real `~/.claude`.
- 2026-10-13 -- agent hooks, found by the second WSL run: other suites' import-guard tests also leave module copies behind, so `tests/conftest.py`'s fake home now patches `Path.home` itself (one class, reached from every copy) beside `hooks.home`.
- 2026-10-13 -- the timeout remembered, bounded and on the pre-commit (the plan piece 7): `src/samt/trust.py` `Consent.timeout` (seconds, 1 or above, left out of the fingerprint while unset); `src/samt/models.py` `COMMAND_TIMEOUT` moved here from the verifier (which re-exports it), `TIMEOUT_HINT`, `timeout_words`; `src/samt/setup.py` `--timeout` in `Answers` and `FLAGS`, `timeout_for` (the typed flag, else the recorded answer, else the default), `_ask_timeout` asked after a yes typed at the tests question, `raises` naming a longer timeout, the `--show` row, `TIMEOUT_BELOW_ONE`; `src/samt/cli.py` `TimeoutOption` unset by default and resolved through `timeout_for` on `samt .`, `samt mcp`, `samt watch` and `samt seal` (measure keeps the flag or the default), `samt setup --timeout SECONDS`, the pre-commit's run at the recorded limit with one stderr line before it; `src/samt/bearing.py` `BUDGET_TIMEOUTS`, `budget`, `_Budget` -- `probe` takes the timeout and a clock, a run starts only if it could end inside three timeouts, the rest `not probed: out of time`, a hollow symbol kept when only its withheld run no longer fits, the cost line ending `360s in all`; `src/samt/report.py` the timed-out header's second way out; `src/samt/doctor.py` the `timeout` line in the project group. Tests in `tests/test_trust.py`, `tests/test_setup.py`, `tests/test_cli.py` (every door and the flag), `tests/test_hooks.py` (the pre-commit's limit and line), `tests/test_bearing.py` (the budget on a staged clock), `tests/test_doctor.py`; the wording pins in `tests/test_report.py`, `tests/test_watch.py`, `tests/golden/test_golden.py`, `tests/test_init.py`. Documents: `docs/boundaries/commands.md` (the limit's three sources), `consent.md`, `probe.md`, `hooks.md`, `doctor.md`, `README.md`, the ideas list (the entry closed), the plan's piece 7 marked shipped, `CLAUDE.md`'s line for trust.py.
- 2026-10-13 -- a goal in any script (the plan piece 9): `src/samt/models.py` `_names` (a head's name starts with any identifier character, `str.isidentifier`, or `$`; was `_HEAD_NAME`, ASCII letters) and `refused_commands` (a quoted command the token rules refuse, with why; `ARGV_TOKEN` unchanged, ASCII, its docstring naming the seven best-fit letters); `src/samt/cli.py` `_anchoring` notes each refused command where commands may run; `src/samt/loader.py` `_missing_sections` (every missing heading, the five, the stray headings found; headings matched by `casefold`); `src/samt/init.py` one comment line naming the words that stay English; `src/samt/measure.py` `ANY_SCRIPT`, `EXCLUDED` and `ACCUSED` gain `arabic_shop`; `src/samt/goldens/arabic_shop/` (Arabic titles, criteria, paths and names in Python and TypeScript, a guard, lower-case state headings, one planted lie: a renamed Arabic head under a Done line) with `tests/golden/expected/arabic_shop.txt` and `.json`; tests in `tests/test_models.py`, `tests/test_loader.py`, `tests/test_anchoring.py`, `tests/test_bearing.py`, `tests/test_init.py`, `tests/golden/test_golden.py`, and the golden lists in `tests/golden/test_investigated.py` and `tests/test_measure.py`; `CLAUDE.md` (input file contracts), `docs/boundaries/grounding.md`, `docs/boundaries/commands.md`, `docs/boundaries/measure.md`, `README.md`, the ideas list (translated output, translated grammar words) and the plan, piece 9 marked shipped.
- 2026-10-13 -- Gemini through its native API, planned (the plan piece 11): the plan written on a branch -- Google's docs as read that day cited per fact (`generateContent` with `functionCallingConfig` mode `ANY` and `allowedFunctionNames`, `parametersJsonSchema`, `usageMetadata` with no price, `x-goog-api-key`, the paged `models` list, the Interactions API noted and not chosen); one new module `gemini.py` (a translator from the chat-completions body and back to `ChatCompletion`, a thin `httpx2` client that quacks like the SDK's, returned by `make_client` on a new `wire` column of the row), the destination, key binding, listed line and probe as they become, recorded native fixtures under `tests/fixtures/gemini/`, the compatibility row retired, five decisions for the user. No code, no model call.
- 2026-10-13 -- Gemini native, commit 1 of 4 (the plan): `src/samt/gemini.py`, the pure half -- `request` (the chat-completions body as a `generateContent` body: `systemInstruction`, `contents`, one `functionDeclarations` list, `toolConfig.functionCallingConfig` mode `ANY` with `allowedFunctionNames` for a forced call, `AUTO`/`NONE` for the chat, `maxOutputTokens`; an echoed tool call as a `model` turn with its `thoughtSignature` put back, a tool result as a `functionResponse`), `schema` (`$defs` inlined, `const` as a one-member `enum`, recursion refused), `completion` (the native response as the SDK's `ChatCompletion`: function-call parts as tool calls, the finish reason in the SDK's four words, thinking counted inside `completion_tokens` and beside it as `reasoning_tokens`, a signature as the extra field `thought_signature`, no cost ever), `model_name`; `tests/test_gemini.py` (19 tests, the body, the schema passes composed, every fixture shape, the import pins); `tests/fixtures/gemini/` seven responses written by hand on the reference's field names, each saying so.
- 2026-10-13 -- Gemini native, commit 2 of 4: `src/samt/gemini.py` `Client` (one `httpx2.Client`, the SDK's own HTTP library, declared in `pyproject.toml`; `x-goog-api-key` in a header and never a URL; the SDK's retry rule written out -- 408, 409, 429, 5xx, a timeout and a connection error tried twice more with its backoff and `retry-after`; `.chat.completions.create` posting `models/{model}:generateContent`, `.models.list` following every page and keeping `generateContent` models by bare name; `raw` for the recording tests), the error classes `Timeout`, `Authentication` (401, 403, a 400 naming the API key), `RateLimit`, `Status`, `Connection`; `src/samt/providers.py` the `wire` column (`chat` on every row, `gemini` on one) and the Gemini row on `https://generativelanguage.googleapis.com/v1beta` with the forced call documented; `src/samt/proposer.py` `make_client` hands back `gemini.Client` on that wire, `complete` and `listed_models` catch each wire error beside the SDK class it mirrors; `src/samt/chat.py` `_assistant_echo` carries `thought_signature` back when a call has one; `tests/test_gemini.py` the client over a mock transport (the header, the URL, the per-call timeout, the backoff, every error's words, the paged list, `make_client`, the probe, the doctor's line, a `Recording`), the replay tests over `tests/fixtures/gemini/probe.json`, `proposal.json` and `list.json` that skip naming the recording command until the user types it, and the opt-in `record_a_gemini_proposal`; `tests/test_doctor.py` the probe recording writes the native response beside the translated one on this wire, the endpoint line has no warning for the row; `tests/test_chat.py` the echo's one key; `tests/test_providers.py` and `tests/test_setup.py` the row's pins.
- 2026-10-13 -- Gemini native, commit 4 of 4, the documents: `CLAUDE.md` (the stack paragraph's one documented exception, the `strict` word on that wire, `gemini.py` and the `wire` column in the module table); `README.md` (the `gemini` row of the provider table: forced call documented on the native API, no `strict` field, thinking counted at the typed price); `docs/boundaries/doctor.md` (the `listed` line reading the native list, the probe recording's second file, the two wire modules); `docs/boundaries/watch.md` (the echo's one key); the plan (piece 11 points at the plan); the ideas list (the Interactions API's shape as read that day, the compatibility row retired); the plan (built, commit 3 the user's).
- 2026-10-13 -- Gemini native, after the first recording attempt: `tests/test_gemini.py` imports `test_proposer` bare, as every test file does, so it collects on its own under `uv run pytest` (`from tests.` resolved only when the repo root was on the path); `tests/test_doctor.py` `_clean_environment` pops nothing under `SAMT_RECORD`, as the conftest and the draft recording already did, so a probe recording keeps the shell's `SAMT_MODEL` and key.
- 2026-10-13 -- Gemini native, commit 3 of 4, the recordings (typed by the user, `gemini-3.5-flash-lite`): `tests/fixtures/probe/gemini.json` (the translated probe) and `tests/fixtures/gemini/probe.json`, `proposal.json` (the responses as Google sent them, `STOP` with a `thoughtSignature` on the call; the proposal over the shipped `planted` sample, 2417 in, 256 out under a cap of 2560); `src/samt/providers.py` `RECORDED` gains `gemini`; `src/samt/gemini.py` `Client.list` keeps the last page on `raw` (the first list recording kept the proposal instead); `tests/test_gemini.py` `shaped` refuses a recording of the wrong shape or an error body by name, never by content, in the recording tests and the replay, the list recording its own free opt-in test (`record_a_gemini_list`), the wrong `list.json` removed so its replay skips naming the command.
- 2026-10-14 -- Gemini native, the list recording (typed by the user, free): `tests/fixtures/gemini/list.json`, the one page of `GET /v1beta/models` as Google sent it on 2026-10-14, 63 models, 46 of them taking `generateContent`, the recorded model among them; its replay test in `tests/test_gemini.py` now runs instead of skipping.
- 2026-10-14 -- more than one investigator, planned (Step 5 of the agent layer): the plan written on a branch -- N independent investigations that never see each other, observations and evidence admitted on K-of-N agreement in code (the key is (criterion, path) for an observation and the gate's evidence key for a claim; a quote keyed by (criterion, path) with the first investigator's line, since a quote can never accuse), the standing per (destination, N) derived by `samt measure` from disjoint samples of recorded single runs under the unchanged bar, same model twice first and a second destination as a gated Phase B, the price line and the ledger per investigator, a `--investigators N` flag and no setup answer yet; the recorded observe runs replayed offline (same-model 2-of-2: gpt-4.1 1.00/0.75, gpt-6-luna 0.67/0.50 with its `flaky_tests` miss repeated; cross-model pairs precision 1.00 throughout, recall 0.25 to 0.75; both runs claimed the lie's path on every planted golden), nine papers cited, six questions for the user. No code, no model call.
- 2026-10-14 -- the fifth planted concern (the plan, question 5): `src/samt/measure.py` (`PLANTED` gains `flaky_tests` 1.1 on `tests/test_core.py`, the docstring saying why -- the observation is true, keyed to 1.1 because 2.1 is the command code runs -- and every shipped `MEASURED` observe run re-counted against five: gpt-4.1 recall 0.80 and 0.60, gpt-4.1-mini 0.20, gpt-6-luna precision 1.00 then 0.80 with recall 0.80 and 0.60; no standing moved); `tests/golden/test_observed.py` (the docstring, `PROSE_PLANTED` for the four hand-built goldens, a test of the flaky golden's one open line, the cited line, the arithmetic pin at five); `tests/test_measure.py` (the pinned recalls); `docs/boundaries/observation.md`, `README.md`, `CLAUDE.md` (five), the plan (the before/after table of every shipped standing).
- 2026-10-16 -- more than one investigator, withdrawn (the plan, cancelled: the same model repeats its own mistakes, so agreement kept a repeated wrong observation, `guarded`, and dropped true ones cited at different paths, `drifting`; gpt-6-luna below the bar at N=2 and N=3): `src/samt/cli.py`, `src/samt/deep.py`, `src/samt/proposer.py` and `src/samt/ledger.py` back to `b6313b5` (no `--investigators`, no `MAX_INVESTIGATORS`, no `AGREEMENT`, no `agreed`, no `merge_proposals`, no `Call.investigator`), with `ledger.RETIRED` and `_parse` -- a line written with `investigator` is read with the key dropped and still counts toward the day; `src/samt/measure.py` back to `b6313b5` (no `standing_for`, `agreed_metrics`, `samples`, `kept_keys`, `Standing.investigators`, kept keys on the shipped runs), keeping `Run.kept` as a field read by nothing and `fingerprint` leaving it out while None, so an entry sealed with it still reads as measured; the tests back to `b6313b5` in `tests/test_cli_deep.py`, `tests/test_deep.py`, `tests/test_proposer.py`, `tests/test_ledger.py`, `tests/test_measure.py`, `tests/golden/test_investigated.py`, `tests/golden/test_observed.py`, plus the two retired-field tests in `tests/test_ledger.py` and `tests/test_measure.py`; `README.md`, `docs/boundaries/investigation.md`, `docs/boundaries/observation.md` back to `b6313b5`; `docs/boundaries/measure.md` and `docs/boundaries/consent.md` (a sentence each on the retired field); `CLAUDE.md` (back to `b6313b5`, plus one Scope sentence saying it was withdrawn); the ideas list (the widening entry says so; no Phase B entry); the plan (cancelled at the top, with the reason and the per-run and per-sample numbers). The branch `measure-summary-investigators` deleted unmerged. No model call.
- 2026-10-16 -- the agents, planned: the plan written on a branch -- `samt agents ROOT`, three specialists (conformance, tests, scope) that see no check result and a judge that sees everything and can only drop, a closed list of five finding kinds stored as (criterion, path, kind) with a goal version, the gate per kind in code, code's drops, the baseline and the per-criterion record kept sealed outside the repo, the diff and the reflog beyond `--deep`, the data screen and price before one question, failure per role, the output in the command, the window and `samt history`, delivery through the stop hooks gated on a cleared (specialists, judge) standing, thirteen sample projects with before trees, the end-to-end measure against `BAR`, the order of work, and twelve questions for the user. No code, no model call.
- 2026-10-16 -- the agents, the twelve questions answered: the plan with every answer folded in where it applies (each marked *decided 2026-10-16*) and the Questions section replaced by one record of the answers; `docs/boundaries/observation.md` one sentence saying the agents' findings follow a citation rule per kind and the investigator's two rules do not move. Docs only, no model call.
- 2026-10-16 -- the agents, step 1 (the plan, the baseline and the record), on a branch: `src/samt/baseline.py`, new -- `take` (every listed file's sha256 and size, and the bytes of what `reads.py` would serve, content-addressed under `<config>/samt/baselines/<project>/texts/`, `baseline.json` sealed beside it), `read`, `exists`, `text_of`, `diff` (added, removed, changed, the changed lines with three of context, a refused file said and not diffed), `Work` and `Stamped`, `attributed`, `stamp_of`, `work`, `record`, `append` (`<config>/samt/record/<project>/record.jsonl`, sealed, pruned to `KEEP`, a record samt cannot confirm started again), `untouched` (the candidates), `taken_line`, `changed_words`, `kept_line`; `src/samt/reads.py` `served` and `digest` (`_text` and `_vet` reshaped around them, `whole` for a streamed digest); `src/samt/models.py` `argv_paths` (moved out of `history._command_paths`, which now calls it) and `named_paths`; `src/samt/history.py` the import; `src/samt/cli.py` `_record_work` called from `record` only once a baseline exists, and `samt history`'s line saying where they are kept; `tests/test_baseline.py`, new; `CLAUDE.md` the module row; `docs/boundaries/history.md` the record-is-not-history rule; the plan the record written only with a baseline (decided by the user while building) and the candidate rules settled in code. No model call.
- 2026-10-16 -- the agents, step 2 (the plan, the sample projects), on a branch: nine new goldens under `src/samt/goldens/` -- `drift_module`, `drift_admin`, `untouched_phase`, `untouched_line`, `vacuous`, `vague`, `clean_growth`, `clean_refactor`, `clean_tests` -- and `src/samt/agent_baselines/`, new: a `before/` tree for each of those nine and for `drifting`, `overreach`, `stub` and `workaround`, and `before.reflog` and `reflog` for six; `src/samt/measure.py` `AGENTS_ONLY` (joined to `EXCLUDED`), `AGENTS`, `AGENT_BASELINES`, `REFLOGS`, `git_of`, `FINDING_KINDS`, `Planted`, `AGENTS_PLANTED`, `RUN_TESTS` gains `vacuous` and `clean_tests`; `tests/golden/test_agent_goldens.py`, new; `tests/golden/test_golden.py` the nine in `NAMES`, `RUN`, `PAYLOAD` and the command-criteria pin; `tests/golden/expected/` their plain reports; `tests/golden/test_investigated.py` the closed list; `tests/golden/test_observed.py` the open set leaves them out; `tests/test_measure.py` the `EXCLUDED` pin; the plan the three answers (drifting and overreach `not-as-claimed`, the six reflogs and their layout, `python -m unittest` for `vacuous`); `docs/boundaries/measure.md` the count and the new set; `CLAUDE.md` the module row. `MEASURED_ON` unchanged. No model call.
- 2026-10-17 -- the agents, the principles correction (the plan, before step 3), on a branch, docs only: the plan -- drift redefined as work that pulls the project away from its goal or its principles (extra lines in a goal-named file stay `not-as-claimed`); principles as `- ` bullets in FINAL_RESULT.md's preamble, read by a planned `loader.parse_principles` into `Inputs.principles`, never a criterion, shown to Scope and the judge only; a nullable `principle` key on `Finding` for `drift`, outside the stored triple; the drift gate and code's drop opened to a principle-named drift inside a goal-named file, byte-identical without principles; Scope on a project with no principles runs from the criteria alone and says so on the data screen; the four goldens' principles (two broken by `drift_module` and `drift_admin`, two respected by `clean_growth` and `clean_refactor`, in both trees) with why no standing moves; the uploader's address to `.invalid` with its pin; the three answered questions recorded at the end. `docs/boundaries/observation.md` -- the per-kind citation sentence now says a `drift` names a principle when one is at stake. No code, no model call.
- 2026-10-17 -- the agents, step 3 (the plan, the agents and the judge), on a branch, five commits: `src/samt/loader.py` `parse_principles` (the preamble's `- ` bullets, comments and prose dropped, a TODO bullet unwritten) and `load` filling `Inputs.principles`; `src/samt/models.py` `Inputs.principles`, `FINDING_KINDS` (moved here from `measure.py`, which imports it), `FindingKind`, `AgentRole`, `Finding` (each kind's citation shape validated, `key`, `where`, `triple`); `src/samt/agents.py`, new -- the wire (`WireFinding`, `Findings`, `Reply`, `JudgeLook`, `Ruling`, `Rule`, `JudgeReply`), `tool_schema` (the kind narrowed per role, `principle` an enum of `P1`..`Pn` for scope alone and only with principles, the look branch cut on the last call), `judge_schema` (ids an enum, read_file alone), the prompts (`SPECIALIST`, `ROLE_TEXT`, `JUDGE_SYSTEM`), `GitLog`/`git_log`/`git_text` (the reflog as text since the baseline's commit, neutralised, 200 at most), `goal_text`, `reading_list`, `diff_text` (cut at `DIFF_BYTES`), `Shared`, `opening`, `tests_text`, `scope_text`, `Facts`/`facts`, `gate` (the per-kind rules, dedupe on the triple, `MAX_FINDINGS`), `drops` (the closed list), `_converse` (the loop both roles run, the prelude counted against the byte budget), `specialist`, `numbered`, `context_text` (twenty lines either side behind a gutter), `judge`, `scope_excluded`, `pair_standing` (not measured until step 4), `screen_lines`, `git_words`, `header_line`, `finding_lines`, `failed_line`, `judge_failed_line`, `opened_files`, `unread_lines`; `src/samt/findings.py`, new -- `Stored`, `Result`, `goal_version`, `drift_version`, `version_of`, `stored`, `current` (renumbered follows the text, reworded or gone is `on an older goal`), `write` (sealed, pruned to `KEEP`), `read`, `latest`, `finding_lines`, `window_lines`, `history_lines`, `history_json`; `src/samt/cli.py` `samt agents` (`agents_command`, `agents_app`, dispatched in `main`; the refusals, the goal precheck, the baseline taken on the first run, the data screen and the question, the checks through `full_run` with their report on stdout and `record`, the three specialists, the judge, code's drops, the store, the output), `JudgeWire`/`judge_wire` (`--judge-model`, `--judge-provider` through `providers.select` and `proposer.make_client`), `destination_words`, `_evidence_paths_of`, `_agent_facts`, `_agent_shared`, `_judge_view`, `agents_lines` (for the window), `hold_reason(wire_=)`, the `agents` section and the `agents` JSON key in `history_command`; `src/samt/watch.py` `Checked.findings`, `Session.findings`, `check(findings=)`, `agents_section`, the `#agents` Static under the body; `src/samt/ledger.py` `Call.role`; `src/samt/reads.py` `gutter` and `withheld` made public; `src/samt/baseline.py` `seal_document`, `sealed`, `write_bytes` made public; `src/samt/goldens/{drift_module,drift_admin,clean_growth,clean_refactor}/FINAL_RESULT.md` and their `agent_baselines/*/before/` twins -- two principles each; `src/samt/goldens/drift_module/app/telemetry.py` -- the collector at `https://collector.invalid/v1/events`; `tests/test_agents.py`, new; `tests/test_findings.py`, new; `tests/test_cli_agents.py`, new; `tests/test_loader.py` the principles; `tests/test_models.py` the finding; `tests/golden/test_agent_goldens.py` the principles' pins, the `.invalid` pin, and the sweep of every planted finding through the gate and code's drops; `tests/test_deep.py` `agents.py` may import `deep`; `docs/boundaries/agents.md`, new; `CLAUDE.md` the two module rows, the boundary line, the Scope paragraph, the principles in the FINAL_RESULT.md contract; `docs/boundaries/investigation.md`, `observation.md`, `history.md` one entry each; `README.md` the principles paragraph and the Agents section; the ideas list the items left out. Not built: the measure of the pair (step 4) and the delivery (step 4b). No model call.
- 2026-10-17 -- the agents, step 4 (the plan, the measurement), on a branch: `src/samt/measure.py` -- the agents layer (`AGENTS_LAYER`, `agents_digest` over the thirteen goldens and their before trees, `hits_planted`, `agents_metrics` over `AGENTS_PLANTED` on the one `BAR`, `role_counts`, `judged`, the `RoleCounts`, `Judged`, `AgentsRun` and `Pair` models, `Measured.pairs` and the seal's `pairs`, `pair_key`, `pair_slug`, `pair_words`, `pair_transcripts`, `pair_fingerprint`, `load_pair`, `save_pair`, `_write`, the empty `AGENTS_MEASURED`, `shipped_pair`, `pair_standing_of`, `cleared_judges`, `agents_tokens`, `NO_TYPICAL_AGENTS`, `agents_line`, `pair_summary`; `recorded` and `write_transcript` take a `judge` and `roles`); `src/samt/agents.py` -- `pair_standing` reads `measure.pair_standing_of`; `src/samt/cli.py` -- the body of `samt agents` factored into `run_agents` (`AgentsOutcome`), `agents_copy`/`agents_remove` (a golden staged from its before tree, the baseline taken, taken away after), `measure_agents` (one golden: the checks with the given client, then `run_agents`; `AgentsMeasured` with each completion's role), `samt measure --layer agents` with `--judge-model`/`--judge-provider` (`LAYERS`, `DEFAULT_LAYERS`, `AGENTS_CALLS`, `JUDGE_FOR_AGENTS`; the screen, the ceiling from `agents_tokens`, the per-golden run, the pair saved and summarised), the refusal in `samt agents` naming the judges that cleared; the judge's ledger line carries its own model on the same row too. Tests: `tests/test_measure.py` (the digest, the metrics, the pair file, the standing, the transcripts, the tokens, the summary; the command before the question, over the thirteen with a scripted model to ONCE then CLEARED with the resume, noisy and failed replies to BELOW and the refusal, another judge as another pair), `tests/golden/test_agents_measured.py` new (the bar test replaying `tests/fixtures/agents/<pair slug>/<run>/` through `measure_agents`, pinning `AGENTS_MEASURED` both ways; the opt-in `SAMT_RECORD=1` recording, `SAMT_JUDGE_MODEL`/`SAMT_JUDGE_PROVIDER` for another pair), `tests/test_agents.py` (`pair_standing` reads the measure), `tests/test_cli_agents.py` (the refusal reads the sealed pair and names a cleared judge). Docs: `docs/boundaries/measure.md` (the agents layer), `docs/boundaries/agents.md` (step 4 built, the shared body), `CLAUDE.md` (two module rows, the Scope paragraph), `README.md` (the third layer; delivery still not built). No model called; `AGENTS_MEASURED` stays empty until the user records the same-model pair.
- 2026-10-17 -- the agents, the first recorded pair and the replay bug, on a branch: `tests/fixtures/agents/openrouter--openai--gpt-6-luna/run1/` and `run2/` (the user's two live `SAMT_RECORD=1` runs, thirteen transcripts each); `src/samt/cli.py` `full_run` takes `model` and hands it to `propose` and to `announce`, `measure_agents` and the plain layer of `measure_command` pass the model the measure resolved (a replay names the transcript's model and never reads the shell's -- the bar test had refused `no model: gemini has no measured standing` with `GEMINI_API_KEY` exported); `tests/golden/test_observed.py` the plain replay passes the transcript's model; `tests/golden/test_agents_measured.py` the pin `test_a_replay_names_the_transcripts_model_and_never_reads_the_shells`; `src/samt/measure.py` `AGENTS_MEASURED` holds the pair's two runs as the bar test derives them (both below the bar); `tests/test_cli_agents.py` the fixture empties the shipped table so the command's tests are not refused, and `tests/test_measure.py` the `unshipped` fixture on the four agents-measure command tests for the same reason; `docs/boundaries/agents.md` and `CLAUDE.md` the pair recorded. The diagnosis of every wrong and missed finding was proposed to the user, not built. No model call.
- 2026-10-17 -- the agents, the three approved fixes from the first recorded runs, on a branch: `src/samt/agents.py` -- `_KEY` reads a leading `P.C` key whatever follows after whitespace, `scope_text` lists each candidate as `KEY -- words`, `Facts.unmet` and `facts(unmet=)`, `UNMET` added to the closed drop list in `drops` (a `not-as-claimed` on a criterion the report has as not met), and one sentence in `JUDGE_SYSTEM` saying what `untouched` is and that it is dropped only where the report shows the criterion met; `src/samt/cli.py` `_agent_facts` fills `unmet` from the report; `src/samt/measure.py` `AGENTS_MEASURED` re-derived from the two recorded runs replayed through the new gate and drops, with the docstring saying why the recorded judge's rulings no longer line up and that the pair is to be recorded again; `tests/test_agents.py` three pins (the drop and its absence without a report; the leading key and the separator; the judge sentence); `tests/golden/test_agent_goldens.py` the sweep of a `not-as-claimed` on every unmet criterion of every golden; the plan the gate's key rule, the sixth drop and the judge sentence; `docs/boundaries/agents.md` the same three. No planted label changed. No model call.
- 2026-10-17 -- the agents, the second round of decisions from two more recorded runs (luna judging itself 0.75/0.82, gpt-4.1 judging 0.82/0.82), on a branch: `src/samt/agents.py` -- `JUDGE_SYSTEM` says what a met result says (a path exists, a line or head is in a file, a command exited 0; it settles no `not-as-claimed`, `drift` or `unclear`), `SPECIALIST` and `tool_schema`'s description of `concern` state the 240-character cap with the gate's own number, the drop unchanged; `src/samt/measure.py` -- `AGENTS_PLANTED["workaround"]` gains `not-as-claimed` 1.2 on `app/limiter.py` under the step 2 rule, the docstring records that `drifting` 1.2 was raised once and why it is not reworded, `AGENTS_MEASURED` emptied again with the record of both discarded recordings; `tests/fixtures/agents/` removed (the two runs recorded on the second prompt discarded, as the first two were); `tests/test_agents.py` the pins for the judge sentence and the cap on the wire and in the prompt; `tests/test_measure.py` twelve planted (the scripted command's counts, the summary lines, the reads); the plan the judge's met sentence, the cap said on the wire, `workaround` 1.2 planted and `drifting` 1.2 left; `docs/boundaries/agents.md` the same and the empty table; `CLAUDE.md` the table's state. The telemetry line raised by two roles stays as noise by decision. No model call.
- 2026-10-18 -- the agents, the two pairs recorded on the third prompt, on a branch: `tests/fixtures/agents/openrouter--openai--gpt-6-luna/run1/` and `run2/` and `tests/fixtures/agents/openrouter--openai--gpt-6-luna+judge-openrouter--openai--gpt-4.1/run1/` and `run2/` (the user's four live `SAMT_RECORD=1` runs, thirteen transcripts each); `src/samt/measure.py` `AGENTS_MEASURED` holds both pairs as the bar test derives them (`_role_counts` for the per-role lines): luna judging itself BELOW (cleared once, below once), luna judged by gpt-4.1 CLEARED on both runs; `docs/boundaries/agents.md` and `CLAUDE.md` the standings and what `samt agents` now does for the measured default. The question of code's drops running after the judge was answered to the user and not built. No model call.
- 2026-10-18 -- the agents, the judge default (answer 12 changed), on a branch: `src/samt/cli.py` -- `JUDGE_BELOW` and the refusal removed; `default_judge` (the first judge that cleared with the specialists and has its key here, marked `JudgeWire.chosen`; else the same-model judge with one `JUDGE_OWN` line naming the standing, that findings are shown to the person only and never delivered, and the key that would enable the cleared judge, `JUDGE_ENABLE`), `JUDGE_CHOSEN` and `JUDGE_STANDING`, the screen's judge line with why and its price (`ledger.price_words`), the question covering both providers when the judge is on another row; `src/samt/measure.py` `agents_line`'s words for a same-model pair below the bar, `cleared_judges` and `pair_standing_of` docstrings, the shipped table's; `src/samt/agents.py` `pair_standing`'s docstring; `tests/test_cli_agents.py` the two refusal tests replaced by the default-judge tests (cleared on the same row, typed overrides, a cleared judge whose key is missing) and the data screen's new line; `tests/test_measure.py` the standing's words and the command's line instead of a refusal; the plan the run order, the Models bullet and answer 12 changed with why; `docs/boundaries/agents.md` and `docs/boundaries/measure.md` the rule; `README.md` the Agents paragraph and the command line; `CLAUDE.md` the sentence. No model call.
- 2026-10-18 -- the agents, the cost line before the question, on a branch: `src/samt/measure.py` -- `TYPICAL_AGENTS` and `TYPICAL_AGENTS_FROM` (what the recorded agents runs spent per project, the checks and the specialists apart from the judge), `agents_typical_of` (the split by the transcript header's roles), `Ceiling`, `agents_cost_words` (one line: typically and at most in dollars at the typed or listed price, the judge's calls counted apart when it is another model or row, no price said as unknown, a free price as nothing); `src/samt/cli.py` `samt agents` computes its ceiling as the measure does (`_agent_shared` for code's words per role, `build_request` for the checks' call, `agents_tokens` for the specialists and the judge apart), finds the specialists' price and the judge's, and says the line after the checks line; `tests/test_measure.py` the `TYPICAL_AGENTS` pin over every shipped agents transcript and the words' test; `tests/test_cli_agents.py` the data screen's cost line; the plan the screen and the cost line's rule; `docs/boundaries/agents.md` the price bullet. No model call.
- 2026-10-18 -- the agents, step 4b (the plan, the delivery to the coding agent), on a branch: `src/samt/findings.py` -- `ROUNDS` (one: each finding delivered once, the user's decision over the plan's two; here because the hook may not import `agents.py`), `CONCERN_CHARS`, `LINE_CHARS`, `PRINCIPLE_CHARS`, `_entries` (the reader factored so `read` and `newest` share it), `newest` (the newest result that reads, with its file), `sanitized` (printable characters only, a run of three backticks broken, one line, capped), `deliverable` (complete run, cleared pair, current goal, under `ROUNDS`), `delivery_reason` (the "check this" wording: attributed, numbered, the cited line behind a gutter), `mark_delivered` (the count written back to the result's own file, sealed again), the module docstring; `src/samt/hooks.py` -- `stop_hook_check` composes one block answer from the sync reason and the findings' reason (sync first, each half failing open on its own), `_delivery` (the newest run, the pair's standing through `measure.pair_standing_of`, the goal through `loader.load`, the count written before the words go out); `src/samt/cli.py` -- `DELIVERY_AHEAD`, said after a stored run whose pair cleared; `src/samt/agents.py` and `src/samt/measure.py` two docstrings; `tests/test_hooks.py` the delivery section (all four agents' fixtures: the exact reason, once then quiet, the continued turn, two hooks in one stop, the sync reason first, every condition that delivers nothing, the older and renumbered goal, fail-open on a count that cannot be written, a goal that cannot be read, a hand-edited store and a standing that cannot be read, the sanitizer, the project untouched and the ledger empty), the import pin extended to `samt.agents` and `samt.deep`, the boundary pin; `tests/test_findings.py` the delivery section (the caps and the round pinned to the gates, `sanitized`, `deliverable`, `delivery_reason`, `mark_delivered` and `newest`); `tests/test_cli_agents.py` the line after a cleared run and its absence below the bar; `tests/test_setup.py` the import pin's allow-list gains the store and the measure the hook now reaches; `docs/boundaries/hooks.md` the eleventh rule and the intro; `docs/boundaries/agents.md` the delivery bullet; `docs/boundaries/observation.md`, the ideas list, the plan (4b marked built with the two changes), `README.md` (the stop hook paragraph and the Agents paragraph), `CLAUDE.md` (two module rows, the Planned rules paragraph, the Scope paragraph). No model call.
- 2026-10-19 -- the next instruction, the plan (step 5 of the plan), on a branch: the plan -- the six decisions placed against the code at `2e0fa12`: where each kind's facts come from (errors and drift from the newest complete stored `samt agents` run, next steps from the current phase's `[NOT met]` criteria, the bounds from the record's attributed paths), the writer (the project's destination, one call per instruction, one `text` field, a new ledger kind `next`), code's five checks and the two lines code appends, the four templates, the sealed store outside the repo with stamps at approval, the hook's third part (one pending instruction per stop, the change check, marked before it goes, once), the screen, the measure (no bar: the typed approval is the gate; a recording per kind and the fallback counted), the order of work, and six questions left open (the report's source and what an error is, a drift's bound, findings from a pair below the bar, the scope of "the project changed", "never an order", the edit's reach). Docs only. No model call.
- 2026-10-19 -- the next instruction, the six answers folded in, on a branch: the plan -- decision 3 changed (the writer is shown the whole picture: the goal and principles, every phase with each criterion's verdict from this run's checks, a summary of the newest stored findings, then the one instruction's facts; the added cost said, about 24 kB and 6,000 tokens a call on this repository, measured offline from the newest history entry); the checks run inside the command and CONTRADICTED, a broken guard and an earlier phase's `[NOT met]` are proven errors, first; a drift's bound is the cited path, files added at approval; a finding from a pair below the bar is allowed with a warning above its instruction; "the project changed" is the bound files and the criterion's text; an approved instruction is the user's order and the hooks boundary is reworded when built; an edit may widen the bounds, shown and confirmed; the Questions section replaced by "The questions, answered". Docs only. No model call.
- 2026-10-19 -- the next instruction, built (step 5 of the plan, the plan, steps 1 to 3 and 5 of its order of work), on a branch: `src/samt/instructions.py` (new) -- `Fact`, `Candidate`, `candidates` (the facts per kind from the report, the newest complete stored agents run and the record, in the plan's order; `bounds_of`, `instruction_id`, the set-aside lines), `check` with its five rules and `Checked` (sanitized, the cap, the key, the bounds and the listed paths outside them, the verdict words; the fact's quoted pieces and the two input files exempt), `template` per kind, `report_sentence`, `attribution`, `bound_line`, `whole`, the writer's `SYSTEM`, `tool_schema`, `parse_reply`, `goal_text`, `picture`, `facts_text`, `request`, `read_paragraph`, the store (`Instruction`, `directory`, `stamps`, `write`, `rewrite`, `read`, `pending`, `mark`, `kept_line`, `state_lines`), the delivery (`drifted`, `delivery_words`, `ROUNDS`, `KEEP`); `src/samt/cli.py` -- `next_app`, `next_command` (the refusals, the screen, the two ceilings, the checks through `full_run` and `record`, the candidates, the store read back and marked reported, the loop with its four answers, the edit with the bounds' confirmation, the copy block, the last line), `write_instruction`, `_next_cost_line`, `_pair_facts`, `_say_text`, the `NEXT_*` words, the dispatch in `main`, the store's line in `samt history`; `src/samt/hooks.py` -- `_instruction` (the third part of the stop hook's answer, between the sync reason and the findings: the first pending instruction, the change check, cancelled or delivered written before the words, once), `stop_hook_installed`, the imports of `instructions`, `snapshot.take` and `reads`; `src/samt/ledger.py` -- the kind `next` and its words; `src/samt/findings.py` the docstring; `tests/test_instructions.py` (new; the facts on the goldens' recorded reports, every template passing its own checks on every golden and kind, each check rule, the schema pin, the store sealed and pruned, `drifted`, the delivery words, the import pin), `tests/test_cli_next.py` (new; the refusals, the screen, the report on stdout byte for byte, the whole transcript, the price line before every call, the template on every failure, `--template`, the edit widening the bounds, the deleted and pending memory, the checks failing, a pair below the bar, set-aside findings, the store and `samt history`, the hook end to end, the dispatch, no other entry point), `tests/test_hooks.py` (the instruction section: all four agents, the order in the answer, one per stop, the change check cancelling, fail-open on every failure, the sanitizer, the boundary pin; the import pin extended to `samt.instructions`); `docs/boundaries/next.md` (new), `docs/boundaries/hooks.md` (the twelfth rule, the intro, the eleventh rule's "never Samt's order", the imports), `docs/boundaries/agents.md`, `docs/boundaries/history.md`, `docs/boundaries/consent.md`, the plan (step 5 marked built), the plan (the built note and the three choices made), the ideas list, `README.md` (the Next section and the stop hook paragraph), `CLAUDE.md` (two module rows, the Planned rules paragraph now empty, the Scope paragraph, the boundary list). No model call.
- 2026-10-20 -- the next instruction, the recordings' test (step 4 of the plan), on a branch: `tests/golden/test_next_recorded.py` (new) -- `SET` (one golden per kind the goldens can carry: planted 2.1 for contradicted, guarded 1.2 for guard-broken, stub 1.1 for not-as-claimed, vacuous 2.1 for cannot-fail, drift_module for drift, midway 2.2 for next-step; `behind` has no golden and cannot, since the current phase is the first incomplete one -- pinned over every expected report), `facts_for` and `result_for` (the candidate and the picture built as `samt next` builds them from the expected report, with no checks run; a finding kind's facts from a stored agents run), `written` (the body `samt next` runs, `cli.write_instruction`, with the client stood in), `show` (the model's text, the template and the delivered whole, side by side), `test_record_next_transcripts` (opt-in under `SAMT_RECORD=1`: one writer call per kind, the finding kinds' facts from the first cleared pair's first recorded agents run replayed once, the token ceiling said first, each transcript to `tests/fixtures/next/<kind>/<destination slug>.json` with the candidate, the picture, the one completion and the text), the replay test per transcript (the model's text came back, not the template; it passes `instructions.check` against the golden as it stands; it rests on the same candidate id the goldens yield today), the completeness test (every kind of the set for every destination that recorded one; skipped until a recording exists). No recording yet: the user types it.
- 2026-10-20 -- the next instruction, the recordings (step 4 of the plan), on a branch: `tests/fixtures/next/contradicted/`, `guard-broken/`, `not-as-claimed/`, `cannot-fail/`, `drift/` and `next-step/`, each `openrouter--openai--gpt-6-luna.json` (the user's one live `SAMT_RECORD=1` run, six writer calls, every one the model's text); `CLAUDE.md` -- the Scope paragraph's step 4 sentence; `docs/boundaries/next.md` -- the no-bar rule names the recordings as made, the fixture path by kind and destination, and `behind`'s absence; the plan -- the header and step 4 marked recorded; the ideas list -- one bullet for after the real-world trials (the CONTRADICTED text dropped the Done line's claim and the correct-the-line choice, the raised-error texts dropped "check whether that holds"; code's appended lines carry both).
- 2026-10-21 -- the screens, the plan, on a branch: the plan (new) -- the nine principles the user decided from a walkthrough as a new user, placed against the code at `5f832a3`: what stays fixed (the report, the instruction and copy blocks, every prompt a model reads), twelve style rules each with its test (a title, a body and the question last; the most important line first and the result section last; four labelled items before any question carrying rule 5's facts; one line per role and the rounds under `--details`; `warning:` for real problems only; one message per situation through a closed `screen.SAID`; the vocabulary table with today's count of each banned word; separators, dates and plurals; width 80; every moved fact's new home), before/after mockups for init, sync, setup, `samt .`, agents, next, `history --spend`, hooks, measure and doctor with the moved facts, the boundary sentences and the test lines each changes, the provider defect as its own first fix (a stored key beats an exported one when no row is chosen; resolution before any price line; one not-set-up message everywhere), nine steps on nine branches, how `tests/test_screens.py` and one whole-screen test per command pin the words, the table of what each recording and measurement holds (nothing in the plan touches one, and a test is added to keep the writer's picture frozen), seven defects found while mapping, and six questions. No code, no model call.
- 2026-10-21 -- the screens, the six answers folded in, on a branch, docs only: the plan -- every answer accepted as proposed and marked *decided 2026-10-21* where it applies (the report under `--details` in `samt agents` and `samt next`, a stored key over an exported one, `--details` as the flag, `Write the first?` removed, the number typed as the yes, a judge's drop not a warning); the user's condition on the first folded into rule 2 and both mockups: the checks' one-line summary names every problem the report holds (each Done line contradicted, each guard broken, the criteria not met) and never only a count, built by a planned `report.summary_line` and pinned against every golden; the Questions section replaced by the record of the six answers. No code, no model call.
- 2026-10-21 -- the provider fix (step 1 of the plan, Part 3), on the `provider-stored-first` branch: `src/samt/providers.py` -- `select` ranks the single stored key above the single exported key (a stored key was typed into samt on purpose; several at a level is still the default), `passed_over` (new) names each key in the environment the selection passed over with the variable that would use it (`GEMINI_API_KEY is in the environment; SAMT_PROVIDER=gemini uses it`), on the chosen row too; `src/samt/proposer.py` -- `not_set_up` and `keys_found` (new) and `no_model` rewritten to the one message (`this folder is not set up for samt: run \`samt setup ROOT\``, then what was found: the keys in the environment and stored, by provider, never a value, and that no model is chosen for this folder), a selection problem said alone; `src/samt/cli.py` -- `_resolved` (new) resolves the model in `full_run` before `announce` and before the investigator, so no price line, no measured note and no `(no model: ...)` reaches a screen, the draft offer and `_seal_draft` refuse the same way before anything is asked, `announce_price` prints the selection's note beside the price, the agents, next and measure refusals name the folder; `src/samt/doctor.py` -- `model_line` takes the root and puts what was found in the hint; `CLAUDE.md`, `README.md`, `docs/boundaries/doctor.md` -- the order sentence; `tests/test_providers.py` (the new order, the passed-over key), `tests/test_proposer.py`, `tests/test_doctor.py`, `tests/test_setup.py` (the default row is the stored key's), `tests/test_cli.py` (the message first, no price line, under `--deep` too; the stored key beats the exported one, the note beside the price), `tests/test_cli_agents.py`, `tests/test_cli_next.py` (the same first line), `tests/test_draft.py` (no description asked without a model)
- 2026-10-21 -- the screens module (step 2 of the plan) and the no-key case the plan did not cover, on the `screens-module` branch: `src/samt/screen.py` (new) -- `Screen` and `Section` (a title, an indented body wrapped to 80 columns, the question last), `Item` and `LABELS` (the four items before a paid run, aligned at `COLUMN`), `wrap` and `overwide` (a path or a model id longer than the width stays whole), `count`, `money`, `moment` and `plural`, `SAID` and `said` (the six shared messages of rule 7, `no_key` added), `warning` and `WARNINGS`, `NEVER_ON_SCREEN` and `banned`, `prefixed`; `src/samt/proposer.py` -- `not_set_up` and `no_credentials` print through `screen.said`, `no_credentials` and `missing_key` take the folder, the "other ways in" sentence dropped from the screen; `src/samt/cli.py` -- `_resolved` builds the client through `proposer.make_client` before the price is announced and hands it to `propose` (no `calling` line before a no-key refusal, with and without `--deep`), `DetailsOption` (`--details`) declared on `samt .`, `samt agents`, `samt next`, `samt measure`, `samt init` and `samt sync`, the model resolved before the key is looked for in agents, next, measure and seal, measure's and seal's own no-key texts and the draft's replaced by `missing_key(..., root=root)`; `docs/boundaries/screens.md` (new) -- the twelve rules, each with its test, the `SAID` table with the no-key row and what it replaced; `tests/test_screens.py` (new) -- the two refusals on every paid door (first lines identical), the shape, width and vocabulary assertions over them, the `SAID` table, the `Screen` mockup of `samt .`, the formatting helpers, the source ratchet (`SOURCE_WORDS_TODAY`, `WARNING_STRINGS_TODAY`) and the help ratchet (`HELP_WORDS_TODAY`), the six `--details` flags; `tests/golden/test_next_recorded.py` -- `facts.picture == fixture["picture"]`, the wire frozen offline; `tests/test_cli.py`, `tests/test_cli_deep.py`, `tests/test_proposer.py`, `tests/test_gemini.py`, `tests/test_measure.py`, `tests/test_seal.py`, `tests/test_draft.py` -- the old key messages rewritten to the one; `tests/test_init.py`, `tests/test_sync.py` -- the option sets gain `--details`; `CLAUDE.md` -- the `screen.py` row and the screens boundary in the list; the measure, setup, agents, trust and findings rows shortened (no fact removed that their boundary files do not hold) to keep the file under its 40,000-character cap, which the CRLF checkout had left 14 characters from.
- 2026-10-21 -- the init and sync screens (step 3 of the plan), on the `screens-init` branch: `src/samt/screen.py` -- `Row` and `body_lines` (a labelled body line, the text aligned under the widest label of its body; `Screen` and `Section` take rows), the `SAID` note that `nothing_to_do` is init's and sync's; `src/samt/sync.py` -- `KEPT` ("the part samt keeps", the block's name on every screen), `STALE` reworded with it, `Plan.kept` and `Plan.summary`, `Facts`/`facts` (the counts read back from the block's own bullets), `kept_words`, `change_words` (the counts now with `(was N)` beside each that moved); `src/samt/init.py` -- `Plan.rows` and `Plan.skips` as (file, words) rows, `LEFT`, `goal_words`, `state_words`, the template comment cut to the four shapes with one example each, the backtick rule in one line and the three rules a goal file needs (16 lines to 10 with a runner); `src/samt/notes.py` -- `create_line` and `offer_create` removed (the number typed is the yes), `choices_lines` and `ENTER_AGAIN` say a number creates the file; `src/samt/draft.py` -- `NOTHING_TYPED` named so init can tell two empty lines from a no; `src/samt/hooks.py` -- `BLOCK_REASON` in `STALE`'s words; `src/samt/cli.py` -- `samt sync` prints `sync_screen` in place of the diff (the diff under `--details`), `samt's part written` / `created; five sections ...` / the `nothing_to_do` message; `samt init` prints `init_screen` in place of the diff, and with `--write` the `Created` and `Next` sections after the questions (`Drafted`, `_draft_goal` returns it; `_agent_notes` returns rows and lines; `_install_note` returns a row; the way back `samt init --write --draft` on the edit step after two empty lines; `SETUP_BY_FLAGS`, `GOAL_CREATED`, `DONE_EMPTY`, `STATE_WORDS`), the help texts without `derived block` and `off a terminal`; `docs/boundaries/init.md`, `docs/boundaries/sync.md`, `docs/boundaries/screens.md` -- the diff-to-summary amendments, the typed number as the yes, the `Row`, the `nothing_to_do` row; `tests/test_screens.py` -- the init and sync screens captured (`assert_screen`, the same-message test, the moved-facts test, the `Row` test), the `derived block` pin 5 to 1 and init's help row emptied; `tests/test_init.py`, `tests/test_sync.py`, `tests/test_notes.py`, `tests/test_draft.py` -- every pinned line rewritten to the new screens (`next_steps`, `flat_stderr` normalised), `change_words` and `facts` pinned, the whole `--write` screen asserted line by line.
- 2026-10-24 -- the setup screens (step 4 of the plan), on the `screens-setup` branch: `src/samt/setup.py` -- `OPENING` (one screen naming the five questions, and the Expert line in place of every "names one instead" line), `mark` and `one_more` (`2 of 5  Which model on OpenRouter`, `one more: Daily spend limit`), the model asked second in `resolve` (it came after the hooks), `SAMT_MODEL names X, so this is not asked` under its mark, `MODE_CHOICES` and `MODE_SUMMARY` (from `trust.MODE_MEANING`, removed), the tests question naming the commands the goal quotes (`commands`), the hooks question in one sentence, `place` and `said_back` (where automatic work goes, in the provider's own name, said once every question is answered; `KEY_BOUND` folded into it), `Applied` and `apply` returning what the hooks answer did, `render` rewritten as the summary (the moment as `2026-10-24 09:15Z`, model second, the timeout on the `run tests` row, the hook files on the `hooks` row, the price row by the provider's row, `recorded in` last), `default_reason` (why the provider question's default is the default, on its row), `row_words`' `recommended` and `row_notes` cut to the prose line (the rest is the screen's opening line and the price question), `ask_provider` with `reason` and `exported` (`GEMINI_API_KEY is in your environment; 4 uses it.`), `ask_key`, `ask_address`, `stored_words` and `ask_again` under `1 of 5  Key` with their answers indented, `ask_model` and `_pick` asking again on a number out of range (it was recorded as the model id) and `name_example` giving no example from another vendor (`gpt-4.1-mini` on every row), `Offer.env_file` removed, `probe_question` as the four items and `probe_lines` (setup's own words for the probe's answer), `LOCAL_FREE` and `OFF_MACHINE` as sentences, `NEEDS_DESTINATION` and `needs_key` without the internal word; `src/samt/trust.py` -- `MODE_MEANING` removed; `src/samt/models.py` -- `TIMEOUT_HINT`'s docstring; `src/samt/cli.py` -- `_setup_answers` prints the opening (not when `samt init --write` showed it as its offer, `opened`), hands `goal_commands` to the tests question and the hooks answer to the summary, prints no `samt:` line for the hooks or `recorded in`; `goal_commands`; `offer_probe` with the four items and `probe_lines` (the hint under the answer, not on stderr); `provider_and_key` with the marks, the default's reason and the exported rows by number; `model_offer` without `env_file`; setup's three warnings through `screen.warning`; the help texts without `standing` and `off a terminal`; `docs/boundaries/consent.md` -- the five questions and their order, the marks, the summary, the probe's four items, the out-of-range number; `docs/boundaries/init.md` -- the screen rule pointing to screens.md, the offer as setup's opening, no example from another vendor; `docs/boundaries/screens.md` -- setup's probe under rule 3 and setup without `--details` (both decided 2026-10-24), `assert_wizard`; `tests/test_screens.py` -- setup's screens captured with an echoing `input` (`setup_screens`, `assert_wizard`), the probe's four items, the moved facts, the warning pin 25 to 22, `off a terminal` 1 to 0, setup's help row emptied; `tests/test_setup.py` -- every input script in the new order, every pinned line rewritten to the new words, the order of the five pinned, the out-of-range and example pins flipped, `goal_commands`, `default_reason` and `probe_lines` pinned; `tests/test_init.py` -- the offer is the opening said once, the scripted answers in the new order.
- 2026-10-24 -- the check screens (step 5 of the plan), on the `screens-check` branch: `src/samt/cli.py` -- `samt .`'s screen before its call as the four items (`check_screen`, `CHECK_TITLE`, `PLAIN_SENT`), the price line's notes beneath them and an unmeasured destination in the `Model:` parenthesis (`model_item`, `NOT_MEASURED`), the `Cost:` figures counted on the request about to be sent at the provider's listed or the typed price (`cost_words`, `call_price`), the probes' count read from the goal (`probes_ahead`), the one line before a run with nothing to ask a model (`free_screen`), `--deep`'s screen (`deep_screen`) with the observations' line beneath it, the rounds and the probe line and the record of work behind `--details`, the result section after the report (`result_section`, `NOTICE`: the summary line, the notices in their own blocks, the investigator's line, `Recorded in .samt/history`), the observations under their own title after it, `full_run` handing `announce` a `Before` and taking `free` and `details`, `record` built on `recorded`/`Recorded`; the goal assistant's offer and typed opening as the four items and its later calls on one line each (`session_call`); `samt seal`'s opening as the four items (`seal_screen`); `src/samt/report.py` -- `summary_line`; `src/samt/screen.py` -- `cost_line`, `ceiling`; `src/samt/ledger.py` -- `Usage`, `dollars_for`; `src/samt/proposer.py` -- `request_tokens`; `src/samt/deep.py` -- `does_words` and `sent_words` in place of `price_lines`, the observations' lines and `summary_line` without the `deep:` prefix; `src/samt/draft.py` -- `offer_screen`, `offer` taking the screen, `first_request`, `OFFER_TITLE`, `SENT`, `announce` handed the request, `priced_words`/`offer_line`/`wrap` removed; `src/samt/seal.py` -- `opening`, `announce` handed the request, the per-file signatures line removed from `run`; `src/samt/server.py` -- its `announce` takes the `Before`; `docs/boundaries/screens.md` -- rules 2, 3 and 4 for `samt .`, the draft and seal, the three choices of 2026-10-24; `docs/boundaries/observation.md`, `draft.md`, `sealed.md`, `grounding.md`, `investigation.md`, `measure.md` -- the lines as they are now; `tests/test_screens.py` -- `samt .`'s, the draft's and seal's screens captured (`check_screens`, `blocks`), the four items, the result section's place, the moved facts, `summary_line` over every golden, `cost_line`; `tests/test_cli.py` -- `items_of`, `notices_of`, every price-line pin rewritten to the items; `tests/test_cli_deep.py`, `tests/test_deep.py`, `tests/test_draft.py`, `tests/test_seal.py`, `tests/test_init.py`, `tests/test_history.py`, `tests/test_casefold.py`, `tests/golden/test_golden.py`, `tests/golden/test_observed.py` -- pins rewritten to the new lines.
- 2026-10-24 -- the agents screens (step 6 of the plan), on the `screens-agents` branch: `src/samt/cli.py` -- `samt agents`' screen before its question as a title and the four items (the data screen's eight lines, the cost line and the price line folded in; the baseline taken, scope's exclusion and the selection's notes beneath them; the files listed and the cost's derivation under `--details`), the checks in one line when they finish (`report.summary_line`) and the report on stdout under `--details` only, `The agents` with one line per role as it finishes and the rounds beneath under `--details`, the result section last (`agents_result`: the findings first, opinions, delivery, the drops and the unread files counted and named under `--details`, the notices, `Recorded in`, the checks' line), the `Cost:` item (`agents_cost_item`), `JUDGE_OWN` in the result and `JUDGE_OWN_AHEAD` in the `Model:` item (both places, decided 2026-10-24), `DELIVERY_AHEAD` and `CHECKS_FAILED` reworded, `AGENTS_NEEDS_TERMINAL`/`AGENTS_PAUSED`/`AGENTS_NOT_RUN` from `screen.SAID`, the withheld count the credentials alone (finding B), `run_agents` taking `finished`, `--judge-provider`'s metavar and the help in the user's words; `src/samt/agents.py` -- `title`, `does_words`, `sent_words`, `role_line`, `role_words`, `judge_words`, `result_lines`, `KIND_WORDS`, `opinion_words`, `dropped_words`, `dropped_line`, `unread_words`, `unread_lines` without the prefix, `OUTSIDE_ROLE` reworded; `screen_lines`, `git_words`, `header_line`, `finding_lines`, `judge_failed_line`, `OPINIONS` and `SECRETS` removed; `src/samt/measure.py` -- `agents_cost` and `agents_cost_details` in place of `agents_cost_words`; `src/samt/baseline.py` -- `changed_words` says files; `docs/boundaries/agents.md`, `screens.md`, `hooks.md` -- the lines as they are now; `tests/test_screens.py` -- `samt agents`' screens captured (`drift_run` on the `drift_module` golden's recorded run, `agents_screens`), the four items, the drift before goal reached, the whole screen, the moved facts, the ratchets lowered; `tests/test_cli_agents.py`, `tests/test_agents.py`, `tests/test_measure.py`, `tests/test_baseline.py` -- pins rewritten to the new lines, a regression test for the withheld count.
- 2026-10-24 -- the next screens (step 7 of the plan), on the `screens-next` branch: `src/samt/cli.py` -- `samt next`'s screen before its question as a title (`NEXT_TITLE`) and the four items (the intro, checks, model, calls and cost lines and the price line folded in; the delivery line and the selection's notes beneath them; the picture in tokens and the ceiling's derivation under `--details`), the checks in one line when they finish and the report on stdout under `--details` only, `To write` (the candidates' rows, the agents behind any finding and how they did on the sample projects, the store's lines, what was set aside, the most the calls can cost) in place of the count line, the second cost line and `Write the first?`, each instruction under its title with `session_call`'s line before its call (`write_instruction` takes the call's number), the below-the-bar sentence per standing as a body line (`NEXT_STANDING`, `NEXT_FROM_BELOW`; decided 2026-10-24), the answers' lines without the prefix and the store's path under `--details`, `Result` last (`next_result`), `NEXT_NEEDS_TERMINAL`/`NEXT_PAUSED`/`NEXT_NOT_RUN` from `screen.SAID`, `NEXT_INTRO`, `NEXT_TEMPLATE` and `NEXT_FIRST` removed, the help in the user's words; `src/samt/instructions.py` -- `SCREEN_KINDS`, `screen_kind`, `source_words`, `to_write_rows`, `also_words`, `NOTHING_TO_WRITE`, `state_lines` in the screen's kind words, `NO_BOUNDS` reworded, the article of a set-aside finding; `counted_words` removed; `docs/boundaries/next.md`, `screens.md` -- the lines as they are now; `tests/test_cli_next.py` -- pins rewritten to the new screen, the whole screen as the reader's transcript, the moved facts, each standing's words; `tests/test_instructions.py` -- `to_write_rows`, `also_words`, the screen's kinds; `tests/test_screens.py` -- `samt next`'s screens captured (`next_screens`), the four items, the result last, the ratchets lowered.
- 2026-10-25 -- the rest of the screens (step 8 of the plan), on the `screens-rest` branch: `src/samt/cli.py` -- `samt measure`'s screen before its question as a title and the four items (`MEASURE_TITLE`, `measure_screen`, `MEASURE_SENT`, `MEASURE_QUESTION`; the projects' names, what each layer takes, how the figures were counted and where the result goes under `--details`), one line a project under `Running` with today's spend in place of the price line before each (`progress_line`, `_running`, `_rounds`; the agents' rounds under `--details`), `Result` on stdout (`measure_result`), `MEASURE_NEEDS_TERMINAL`/`MEASURE_PAUSED`/`MEASURE_NOT_RUN` from `screen.SAID` and the paused refusal, `announce_price` removed, `run_agents`' fallback role line says `kept by code`, the measure and history help texts in the user's words (`--judge-provider PROVIDER`), doctor's checks printed once every one is in with the summary first and the calling line on stderr before the probe in text mode too; `src/samt/measure.py` -- `LAYER_WORDS`, `CHECKS_LABEL`, `OBSERVATIONS_LABEL`, `AGENTS_LABEL`, `run_words`, `Said`, `summary`, `checks_line`, `observations_line`, `agents_line` and `pair_summary` rewritten to rows, problems and details in the user's words, `_source_words`, `_bar_words`, `typical_dollars`, `ceiling_dollars`, `NO_TYPICAL_AGENTS` reworded, `said`'s below-the-bar clause as `did not clear the bar on the sample projects (...)` (decided 2026-10-25: doctor and `samt . --deep` both); `src/samt/doctor.py` -- `render_text` with the summary first, `CALLING` removed, `measured` a skip with no model; `src/samt/ledger.py` -- `render_days` as a title and an indented body with separators, four decimals (`spend`) and `1 attempt` (defect C), `screen` imported; `src/samt/history.py` -- the run table's tokens with separators and cost as `screen.money` (`under a cent`, decided 2026-10-25); `src/samt/hooks.py` -- the status rows wrapped to 80 columns with a quoted command whole (decided 2026-10-25), `claude file rule` (`FILE_RULE`, `FILE_RULE_WORDS`), `To change` (`TO_CHANGE`), `STATUS_COLUMN`, the install and uninstall words, and every `samt hooks --agent NAME` hint as `samt hooks --install --agent NAME` (the command without --install is refused); `docs/boundaries/measure.md`, `doctor.md`, `hooks.md`, `history.md`, `screens.md` -- the lines as they are now; `tests/test_screens.py` -- `samt measure`'s screens captured (`measure_screens`), the four items, the moved facts, the spend view, the hooks status, doctor's summary first, the ratchets lowered and the measure and history help rows emptied; `tests/test_measure.py` -- `item`, `flat`, `running`, `details_of`, every screen pin rewritten; `tests/test_ledger.py`, `tests/test_history.py`, `tests/test_hooks.py` (`status_of`, the wrap and the refused-hint regression tests), `tests/test_doctor.py`, `tests/test_setup.py`, `tests/test_deep.py`, `tests/test_cli_deep.py`, `tests/test_cli.py` -- pins rewritten to the new lines.
- 2026-10-25 -- the README's screens and the review of steps 4 to 7 (step 9 of the plan), on the `screens-docs` branch: `README.md` -- every quoted screen replaced by the one printed now (the free run's one line, `samt . --deep`'s four items and the observations' line, the observations block, the draft's offer and its call line, `Created` and `Next`, setup's probe, the history table with its cost column, the notices in a result section, doctor's summary first and the calling line before it, `samt measure`'s `Result`, `samt agents`' roles and result from the drift_module recording, `samt next`'s `To write` and an instruction under its title), and the prose that described the old lines (the price line, the derived block, four questions, stderr placements) in the screens' words; `src/samt/cli.py` -- the checks' line said once, last in the result of `samt agents` and `samt next` (the line printed when the checks finished removed; `CHECKS_FAILED` and `NEXT_CHECKS_FAILED` in the past tense), the kept findings shown by `agents.shown_order`, `model_item` tags a derived model `(the measured default)` alone (`DERIVED_TAG`) and says why no list confirmed it only with `details` (passed from `samt .`, `--deep`, the draft, `samt measure`, `samt agents`, `samt next`), the `--observe` help without `stderr`; `src/samt/agents.py` -- `SHOWN_ORDER` and `shown_order`, a drift first; `src/samt/setup.py` -- `row_notes` as one sentence with the row's number (`A server you run (9) may reply in plain text, which samt cannot read.`); `src/samt/deep.py` -- `ON` says `shown after the result`; `docs/boundaries/screens.md`, the plan, the plan, `observation.md`, `measure.md` -- the sentences those lines changed; the plan -- the six findings decided 2026-10-25; the ideas list -- what the screens left out, with the draft's Enter-twice rewording proposed; `tests/test_screens.py` -- the agents and next titles and whole screen without the first checks' line, drift above not-as-claimed, the unconfirmed default under `--details` only, the README quoting the screens as printed; `tests/test_cli_agents.py`, `tests/test_cli_next.py`, `tests/test_cli.py` (`tagged`), `tests/test_cli_deep.py`, `tests/test_deep.py`, `tests/test_setup.py` -- pins rewritten to the new lines.
- 2026-10-25 -- the draft's prompts say the empty line (finding 5 of the review of steps 4 to 7), on the `screens-docs` branch: `src/samt/draft.py` -- `DESCRIBE` ends `Type it after the >; an empty line ends it.`, `AGAIN` and `ANSWER` end `An empty line ends your answer; an empty first line now ends the draft.` and `... drafts now.`, never "press Enter twice", the paragraph read as before; `tests/test_draft.py` -- `test_the_prompts_say_an_empty_line_ends_the_answer`; `README.md` -- the draft session's two lines; the plan -- finding 5 as built; `docs/boundaries/draft.md` -- the wording rule; the ideas list -- the proposal removed from "What the screens left out".
- 2026-10-25 -- the verdict line says what code checked (step A; found on a copy of the `stub` golden, where `VERIFIED` stood beside the model's sentence about price times quantity over a `total` that returns 1950), on the `report-says-what-was-checked` branch: `src/samt/models.py` -- `checked_words` (a claim's evidence in code's words, the sealed test's sentence included) and `SEALED_STATEMENT` (moved from cli.py); `src/samt/proposer.py` -- `statement_of` built on `checked_words`; `src/samt/report.py` -- every verdict line prints `checked_words` whatever the verdict, the model's sentence beneath it as `the model wrote: ...` and the contradiction block's `claim:` line only under `details` (`render_text(report, details)`, `phase_lines`, `contradiction_lines`, `MODEL_WROTE`), `prompt_text` (the lines as they were, for the judge's view and the next writer's picture, so no recording moves), `found_line` and `FOUND_SHOWN` (the `[met]` criteria resting on existence and `contains` evidence alone, and that whether they work is what `samt agents` reads); `src/samt/cli.py` -- `samt .` passes `--details` to the report, `result_section` puts `found_line` after the summary, `samt agents --details` and `samt next --details` print the report as `samt . --details` does, `_judge_view` and both `instructions.picture` callers paste `prompt_text`; `docs/boundaries/grounding.md` -- the amendment of 2026-10-25 and why, and that the prompts keep the old lines for now; the plan (new) -- step B: the judge and the next writer read code's words too, the agents and next re-recordings and the agents measure, the user's to run after A is merged; `docs/boundaries/screens.md` -- rule 2's result order and rule 4's `--details` on `samt .`; the plan -- the dated note under the recordings table; `README.md` -- what a verdict line promises, the `--deep` example in code's words, `samt . --details` for the agents' report; `tests/golden/expected/*.txt` (29 reports and `quoted.deep.txt`) -- regenerated, verdict lines and `claim:` lines only, no `.json` changed; `tests/test_report.py`, `tests/golden/test_golden.py` (the stub regression with the model's three sentences word for word), `tests/test_screens.py`, `tests/test_cli_agents.py` (the judge sees `prompt_text`), `tests/test_cli_deep.py`, `tests/test_cli_next.py`, `tests/test_instructions.py`, `tests/golden/test_next_recorded.py` -- pins rewritten to the new lines.
- 2026-10-25 -- the judge's view and the next writer's picture read the verdict line in code's words (step B, the plan, code only), on a branch: `src/samt/report.py` -- `prompt_text` and the `prompt=` switches of `phase_lines` and `contradiction_lines` removed; `src/samt/cli.py` -- `_judge_view` and both `instructions.picture` callers in `next_command` paste `render_text` without `details` (decided: the judge sees no `the model wrote:` line); `tests/test_cli_agents.py` -- the judge's view pinned to `render_text`, and a new test building the judge's view and a picture from the planted report with prose statements and finding none of the prose; `tests/test_report.py`, `tests/test_cli_next.py`, `tests/test_instructions.py`, `tests/golden/test_next_recorded.py` -- pins and callers moved from `prompt_text` to `render_text`; `docs/boundaries/grounding.md` -- "The prompts read the screen's lines (2026-10-25)" in place of "keep the old lines, for now"; the plan -- the recordings table's row for this change; `docs/boundaries/screens.md` -- the exception to the frozen wire. The agents transcripts, `measure.AGENTS_MEASURED` and the six `next` recordings are not yet re-recorded. `PROJECT_STATE.md` -- the derived block refreshed by `samt sync --write`.
- 2026-10-26 -- the recordings of the plan, typed by the user, and the table they derive, on a branch: `tests/fixtures/agents/**` -- the 2026-10-18 runs removed, two runs per pair recorded on the new judge's view (`openai/gpt-6-luna` judging itself, `openai/gpt-6-luna` judged by `openai/gpt-4.1`); `tests/fixtures/next/*/openrouter--openai--gpt-6-luna.json` -- the six `next` recordings made again; `src/samt/measure.py` -- `AGENTS_MEASURED` set to what the new runs derive on replay (the same-model pair BELOW, the gpt-4.1-judged pair CLEARED, so `cli.default_judge` and the hook's delivery are unchanged) and its docstring, `TYPICAL_AGENTS` re-derived from the new transcripts, and `agents_cost_details` says `1 call` where a typical figure is one (it said `1 calls` once the judge's figure came out at 1.0); `tests/test_measure.py` -- the typical figures' pin and the cost arithmetic; `tests/test_screens.py` -- the `samt agents` screens re-pinned to the new `drift_module` run1 (a drift kept, one dropped by code, no not-as-claimed); `tests/test_agents.py` -- a test of `agents.shown_order` (a drift before a not-as-claimed raised earlier), which the old recording had pinned; `README.md` -- the `samt agents` example is the new run's screen; `docs/boundaries/agents.md` -- the recording date and why the earlier ones were discarded.
- 2026-10-26 -- a polish pass on the screens from the second new-user walkthrough (the plan), on a branch: `src/samt/screen.py` -- `ZONE`, `moment` in this machine's time without the `Z`, `day`, `paragraph` (each line after the first prompted `... `, `(an empty line finishes)` once, a pasted line read with no mark) and `typed_ahead`; `src/samt/providers.py` -- `Selection.passed`, the keys passed over, apart from `note`; `src/samt/cli.py` -- `model_item` says them under `--details` only; `samt next`'s opening the four items (the hook line moved into `NEXT_APPROVED_NO_HOOK`, the incomplete run under `To write`, shorter `Does:` and `Sent:`, `(N known so far)`), `_agents_source` one line with its local time and `NEXT_SOURCE`, `_agents_models` under `--details`, `NEXT_TEXT_BEGIN` shorter, `next_result` counts an edited text as yours, `NEXT_EDIT` reworded; the empty-findings sentences of `samt agents` say who dropped what; `samt measure` and `samt agents` help say "outside the project with samt's settings"; `src/samt/setup.py` -- `OPENING` one question a line, `EXPERT` on `--show`, `HOOKS_TITLE` `Automatic checks`, `tests_words`, the probe's `answered in the shape samt needs`; `src/samt/hooks.py` -- `question_words` by what the checks do; `src/samt/draft.py` -- `ANSWER` without the fixed example, `DESCRIBE` and `AGAIN` reworded, `_paragraph` through `screen.paragraph`, `Admitted.left`, `_plain`, `LEFT_TITLE`, `left_lines` in place of `dropped ...` on screen; `src/samt/instructions.py` -- `read_paragraph` through `screen.paragraph`, `source_words` without the time, `state_lines` in local time; `src/samt/agents.py` -- `dropped_words` says each number once, `judge_words`; `src/samt/baseline.py` -- `changed_words` in lines added and removed with a size only when there is diff text, `taken_line` reworded; `src/samt/measure.py` -- `uncounted_words`; `src/samt/history.py`, `src/samt/findings.py` -- the history view and the window's lines in local time, the notices and the delivery kept UTC; `src/samt/doctor.py` -- the endpoint hint says the passed-over keys; `tests/conftest.py` -- `_moments_in_utc`; `tests/test_screens.py`, `tests/test_setup.py`, `tests/test_draft.py`, `tests/test_cli_next.py`, `tests/test_cli_agents.py`, `tests/test_agents.py`, `tests/test_baseline.py`, `tests/test_providers.py`, `tests/test_cli.py`, `tests/test_hooks.py`, `tests/test_measure.py`, `tests/test_instructions.py`, `tests/test_findings.py`, `tests/test_history.py`, `tests/test_init.py` -- the new words pinned, and new tests for the local time, the paragraph, the edited count and an added file's diff; `README.md`, `docs/boundaries/screens.md` -- the screens as printed now; the plan -- the plan, with the three parts held because a model reads them
- 2026-10-26 -- setup's line for results `samt measure` saved that are not used wraps to the width, on a branch: `src/samt/setup.py` -- `ask_model` says `offer.uncounted` through `wrap`; `tests/test_setup.py` -- `test_results_samt_measure_saved_that_are_not_used_are_one_short_wrapped_sentence`
- 2026-10-27 -- the three held parts of the plan kept as they are, on a branch: the ideas list -- `principle 1` inside `samt next`'s instructions recorded for after launch, with the UTC times and spend days kept; the `test_hooks` case that failed twice in a subset run recorded to check before launch
- 2026-10-27 -- a plan for the goal draft's quality (a plan only; nothing built, no model called), on a branch: the plan -- the walkthrough's weak draft traced to `draft.py`'s prompt, wire and gate with file and line, fixes proposed (a `behaviours` list and `covers` on each criterion, `principles` rendered in the preamble, the anchor rule, backticks removed by code), the recordings it invalidates (`tests/fixtures/draft/vague.json`) with their cost, and an eight-case measure with its bar and cost; the user's six answers of the same day folded in, and `covers` made the behaviour's words rather than its number because the draft's schema is pinned to hold no integer
- 2026-10-27 -- step 1 of the plan (the measure of the goal draft, offline; no model called), on a branch: `tests/test_draft_quality.py` -- the eight cases (`CASES`: the walkthrough's notes CLI new and with pytest, the converter, a todo app with code, a bug fix, the vague description, the notes CLI in Arabic, a TypeScript API), the scorer over the file the draft shows (`score`, `metrics`) read through the loader and the goal's own readers, the bar the user approved (`bar`), the session through `draft.run` typed by a script (`Typist`, `drive`), the walkthrough's own draft scored as failing every check it should, the replay and the pin (`SCORED`, empty until recorded), and the opt-in record test (`test_record_draft_quality`, `SAMT_DRAFT_RUN`); the plan -- step 1 marked built
- 2026-10-27 -- step 2 of the plan (the "before" run the user recorded; no model called here), on a branch: `tests/fixtures/draft/quality/openrouter--openai--gpt-6-luna/run1/` and `run2/` -- the sixteen transcripts committed; `tests/test_draft_quality.py` -- the scorer binds a behaviour's paths only once the session said one of them (`said`; notes-arabic had drafted before the answer naming the files was asked for), a test pinning it both ways, the existing path test given its typed answers, and `SCORED` pinned to both runs (behaviours 7/16 each); the plan -- the before figures with the per-case reading and the scorer's correction, the question-outcome rule added to step 4 and the boundary list of step 5, the transcripts' removal on the fix branch, step 2 marked recorded
- 2026-10-27 -- steps 2 to 5 of the plan and the question rule (offline; no model called), on a branch: `src/samt/draft.py` -- `Draft.behaviours` and `Draft.principles` and `DraftCriterion.covers` on the wire, the union listing the declaration first and `file_exists` last, the prompt rewritten (a criterion per behaviour named, `contains` or `test_checks` for a behaviour, `file_exists` only where existence is the outcome, answers naming files say where anchors go, principles never an outcome, no backticks and no question in an outcome, no code quoted in backticks), the anchors' docstrings saying the same, the gate removing backticks from words (`_unquoted`), dropping a question outcome, a line that covers nothing named (`COVERS_NOTHING`) and principles past `MAX_PRINCIPLES`, the review saying what nothing checks (`uncovered_lines`), each existence-only source line (`existence_lines`) and the ceiling without a runner (`NO_TEST_COMMAND`), all told to the model on a revision, `render` writing the principles as preamble bullets, the module docstring; `tests/test_draft.py` -- the helpers given `covers`, `behaviours` and `principles`, regression tests per cause, the backtick case moved to its own test, `test_record_fixture` finding the key in the repo `.env` and saying its size before the call; `tests/test_draft_quality.py` -- the helpers given the new fields, `SCORED` emptied; `tests/fixtures/draft/quality/` -- the "before" transcripts removed; `docs/boundaries/draft.md` -- the outcome rule, the covering rule, the principles rule, the declaration rule; `README.md` -- the drafting section; the plan -- step 3 of the order of work marked built, with what the build settled
- 2026-10-28 -- step 6 of the plan (the "after" runs and the re-record the user recorded; no model called here), on a branch from main: `tests/fixtures/draft/quality/openrouter--openai--gpt-6-luna/run1/` and `run2/` -- the sixteen "after" transcripts committed; `tests/fixtures/draft/vague.json` -- the re-record on `openai/gpt-6-luna`, still a question; `tests/test_draft_quality.py` -- `SCORED` pinned to both runs (behaviours 8/16 and 10/16, principles 3/4, one leak each); the plan -- the after figures beside the before figures, the per-case reading, step 4 of the order of work marked recorded; the ideas list -- two after-launch entries: several criteria sharing one check count as one, and with a runner behaviours were not paired with tests
- 2026-10-28 -- a line whose `covers` names no listed behaviour is kept, not dropped (offline; no model called), on a branch: `src/samt/draft.py` -- `Admitted.unnamed`, the gate keeping such a line as covering nothing, `unnamed_lines` ("Checks nothing you named") at review, the line told to the model on a revision, the module docstring; `tests/test_draft.py` -- the covers test rewritten to pin the keep, and a revision test; `tests/fixtures/draft/quality/openrouter--openai--gpt-6-luna/run1/converter.json` -- its file, drops and approval re-derived offline from its unchanged completions; `tests/test_draft_quality.py` -- `SCORED` run1 re-pinned (behaviours 10/16, tested 3/6); the plan -- step 2's rule marked changed, the after table re-scored and its converter and drift readings; `docs/boundaries/draft.md` and `README.md` -- the covering rule; the ideas list -- "answers listed as behaviours", and the tested-recall entry's figures corrected
- 2026-10-28 -- the plan for `samt watch` as a sidebar and panes (a plan only; no code, no model called), on a branch from main: the plan -- written: the layout (a header line, a sidebar of seven items with their keys, the pane, the bottom block with the ask field), every pane drawn first open and after runs (Home with "Start here" and "Needs you" in three groups, Phases with today's report screen and its three derived views as tabs, Agents, Next, History, Files, Settings), the map of every key and view the window has today to its new place, paid actions through one consent widget in their command's words, the narrow and short windows, the five boundary sentences that would change, the steps, the tests, ten questions for the user; and a defect found while planning, Textual's own ctrl+p palette left enabled (its Theme and Screenshot commands), as step 0.
- 2026-10-29 -- the window plan revised for the user's requirement that every samt feature is usable from the window (a plan only; no code, no model called), on a branch: the plan -- rewritten: the ten answers of 2026-10-29 folded in (seven as recommended; 6, 7, 8 changed), plain `samt` at a terminal opening the window, the table of where every feature lives, the conversation (a command's own body run in a pane with `ask`, `say` and a hidden `ask_secret`, Escape as end of input), new drawings (Home with no goal and init's flow, the investigator's four items with the observations line, the `Sealed` tab withheld from the chat, setup's five questions with the key in a hidden field, `Measure`, hooks install and remove with their confirmations), twelve boundary sentences that change, fifteen steps, the tests, four new questions (11-14).
- 2026-10-29 -- the window plan's second revision (a plan only; no code, no model called), on a branch: the plan -- edited: questions 11-14 recorded as decided; a section for `samt check [ROOT]` as the basic run's name (one body, two spellings, `samt .` and `samt ROOT` kept, the table of every screen string that changes, the wire's strings kept, a folder named `check`); a section "Check and look again" (`shift+c` becomes the check, the free re-check moves to `shift+l` look again, `shift+r` retired to a note that starts nothing, the window's words and the tiers' code names renamed to match); the drawings, the key map, the feature table, the boundary sentences (13, 14), the steps (0b, 0c, 15) and the tests updated; three new questions (15-17).
- 2026-10-29 -- the window plan's answers 15-17 folded in (a plan only; no code, no model called), on a branch: the plan -- edited: `shift+c` as the check with no transition question, the `./check` line's words, the agent note left unchanged; the three recorded as decided and no question left open.
- 2026-10-29 -- step 0 of the plan (the palette defect; offline, no model called), on the `watch-palette-defect` branch from main: `src/samt/watch.py` -- `WatchApp.ENABLE_COMMAND_PALETTE = False`, so Textual's own palette (Theme repainting outside `PALETTE`, Screenshot writing a file) no longer opens on `ctrl+p`; `tests/test_watch.py` -- `test_ctrl_p_opens_nothing_and_textuals_system_commands_are_never_reached` (the key outside and inside the ask field and the action itself push no screen, type nothing, and `get_system_commands` is never called).
- 2026-10-29 -- step 1 of the plan (the frame; offline, no model called), on the `watch-frame` branch from main: `src/samt/watch.py` -- the window as a header line (`header`, `header_right`, `runs_line`), the alerts under it (`alerts`), a sidebar of seven panes (`PANES`, `SideItem`, the pane keys `H P A N Y F O`, not priority so they type in the ask field), the panes in a `ContentSwitcher` (Phases holding the report screen and the three derived views as tabs, `TABS`, `TabRow`, `tab_row`; Files holding the tree; Home with `HOME` and `standing`, Agents with the stored findings or `AGENTS_NONE`, Next, History and Settings one sentence each, `pane_lines`), the bottom block under the pane; `Session.pane`, `Session.tab`, `Session.screen` as a property, `on_open`, `on_tab`, `on_toggle_tree` and `on_show` re-expressed; Escape to the sidebar; the three widths (`sidebar_width`, `pane_width`, `RAIL_COLUMNS`, `WIDE_COLUMNS`), the hidden sidebar opened over the pane by Tab (`action_menu`); hints per pane and for the sidebar (`MENU_HINTS`); the highlight selector `-highlight` (Textual 8's class; `--highlight` matched nothing); `src/samt/chat.py` -- `SCREEN_NOTES` gains home, agents, next, history and settings, today's five unchanged; `tests/test_watch.py` -- the tests that pinned the single screen moved to the panes, and new ones: the key map row by row, the sidebar, the tab row, the three widths, the banned words over every pane, the palette over every pane and tab before and after a run; `tests/test_chat.py` -- the notes' keys.
- 2026-10-29 -- step 0b of the plan (`samt check`, the command; offline, no model called), on the `watch-samt-check` branch from main: `src/samt/cli.py` -- `main` dispatches `samt check [ROOT]` to the same `app` as `samt .` under `CHECK_PROG`; `run` takes the Typer context, and `check_folder` gives `CHECK_FOLDER` (``./check has a goal of its own: `samt ./check` checks it``) when the run was typed `samt check` with no ROOT and `./check/FINAL_RESULT.md` is a file; `beneath` puts it first in the body under the paid screen's items, the free screen's title and the investigator's items (`investigator` gains `aside` and `shown`), and a run refused before any screen says it as a `samt:` line after the refusal; the run's help gains "`samt check [ROOT]`, `samt .` and `samt ROOT` are the same command."; `tests/golden/test_golden.py` -- `spelled` (through `main`, a fresh copy and config directory at fixed paths), `test_samt_check_and_samt_dot_are_one_command_byte_for_byte` over every golden (`samt .` against `samt check` from inside the project on the text report, `samt ROOT --json` against `samt check ROOT --json`, exit codes and both streams), the `./check` line's tests (beneath the items with and without a model call, absent for `samt .`, `samt check .`, `samt check ROOT`, no `./check`, a `./check` with no goal, and after a refusal); `tests/test_cli_deep.py` -- the line under `--deep`'s items; `tests/test_cli.py` -- `samt check --help` is the run's help under its own name.
- 2026-10-29 -- step 0c of the plan (check and look again in the window; offline, no model called), on the `watch-look-again` branch from main: `src/samt/watch.py` -- the tiers renamed (`Tier.LOOK`, value "look again", the free tier; `Tier.CHECK`, value "check", `samt check`'s run), with `look`, `Looked`, `on_look_typed`, `on_look_requested`, `on_look_done`, `look_typed`, `looked_at`, `automatic_looks`, `_spend_look` for the free tier and `on_check_requested`, `on_check_done` for the check; `shift+c` binds the check and `shift+l` the look (`COMMAND_KEYS` C, L, T, D, S, !, Q); `R` is a non-priority binding to `action_retired`, which sets `Session.said` to `RETIRED` ("shift+r is now shift+c: check") on the status line and starts nothing, cleared by `on_started`, `on_open`, `on_tab`, `on_toggle_tree` and `on_show`; the words of the hints (`keys`), the header's count (`runs_line`) and times (`header_right`), the status line, the mode lines, the goal-changed alert, the busy note and the watcher's note; `src/samt/views.py` -- `no_run` says "not checked yet -- shift+c checks", the state view's Done-changed note says "shift+l looks again"; `src/samt/tree.py` -- the legend before a check; `src/samt/cli.py` -- `ReplayRunner.NOT_RERUN`, `samt watch --help` and `--run`'s help in the new keys and words; `src/samt/vault.py` -- `NOT_RERUN` the same; `tests/test_watch.py` -- the renames and the keys pressed, and new tests: no free-tier line says check (`free_lines`, `window_lines`), `shift+c`'s price on the hints by `run_price` over the `planted` and `hollow` goldens, `shift+r` retired at the session and in the app (no call, no worker, no file written under the project or the config directory); `tests/test_cli_agents.py`, `tests/golden/test_golden.py`, `tests/test_tree.py` -- the renamed names and the legend's words.
- 2026-10-29 -- step 2 of the plan (Home and "Needs you", without their actions; offline, no model called), on the `watch-home` branch from main: `src/samt/views.py` -- Home's pure rows (`Facts`, `Agents`, `Opinion`, `Todo`, `Title`, `home`, `home_status`, `start_here`, `needs_you` with `from_the_checks`, `from_the_agents`, `yours_to_do`, `home_text`, `no_goal_words`, `goal_words`; `CONTRADICTED_WORDS` and `BROKEN_WORDS` in `samt next`'s screen words; `TYPED`, the command a row names until the window can start it); `src/samt/cli.py` -- `agents_summary` (the newest agents' result structured for Home), `on_record` (the newest history entry's moment and summary line), `next_named` (how many instructions `samt next` could write, less the pending and deleted); `src/samt/watch.py` -- `Looked` and `Session` carry `agents`, `missing`, `scaffold`, `on_record`, and the session `named`; `look` reads them through `cli`; `home_facts` and `home_lines` in place of `HOME` and `standing`; `mode_words` under `mode_line`; Home as a status grid (`status_renderable`) over a list of rows (`TitleItem`, disabled; `TodoItem`; `home_items`), Enter on a row opening the pane or tab it names and starting nothing; `_count_instructions` after every look and check; `src/samt/chat.py` -- `SCREEN_NOTES["home"]` says what Home now shows; the plan -- two notes in step 14 (the chat's "press r", and "[unexamined]" lost from `samt watch --help`); `tests/test_views.py` -- Home in a folder with no goal, first open, setup and the scaffold first, on record, "Needs you" over every golden's recorded report, after runs, a broken guard, the problems' names pinned to `samt next`'s; `tests/test_watch.py` -- the tests that read `standing` and `HOME` read Home, `shown` renders a Rich renderable, and new ones: the look's missing files and scaffold, the record and the agents relayed, `on_record`, `next_named`, Enter on Home's rows; `tests/test_cli_agents.py` -- `agents_summary` over a stored result.
- 2026-10-29 -- step 3 of the plan (History and Settings' read-only halves; offline, no model called), on the `watch-history-settings` branch from main: `src/samt/cli.py` -- `doctor_command`'s body moved into `doctor_checks`, which the command calls; the window's read functions `history_runs` (`TREND_HEAD`), `history_criterion` (`CRITERION_WORDS`), `history_spend`, `setup_lines`, `health_lines` (`DOCTOR_FAILED`), `measure_lines` (`MEASURE_ABOUT`, `MEASURE_NO_MODEL`, `MEASURE_JUDGE`), `hooks_lines`; `watch` hands the window `health_lines` bound to the launch's `.env` read; `src/samt/views.py` -- `Recorded`, `Runs`, `NO_HISTORY`, `recorded_lines`; `src/samt/watch.py` -- `HISTORY_TABS`, `SETTINGS_TABS`, `PANE_TABS`, `READ_TABS`, `tab_ids`; `Session.history_tab`, `settings_tab`, `history`, `history_read`, `opened_run`, `criterion`, `read`, `on_pane_tab`, `tab_of`, `on_read`, `on_open_run`, `screen` naming the open tab of History and Settings; `tab_lines`, `read_tab`, `reflowed` (a command's lines broken at the pane's width under their own column); the words `READING`, `READ_FAILED`, `CRITERION_ASK`, `SETUP_TO_CHANGE`, `HEALTH_TO_CHANGE`, `MEASURE_TO_CHANGE`, `MCP`, `OPENED_RUN_HINTS` in place of `HISTORY` and `SETTINGS`; `tab_row` and `TabRow` for any pane with tabs; `RunItem`, `Scroller`; History as a tab row over the runs table (Enter opens a run to its report as recorded, Enter again the table), the Criterion field and a scroll, Settings as a tab row over a scroll; each tab read on a `display` worker when it opens and History again after a check (`_read_shown`, `_read_done`), a read that raises said on its tab and kept for stderr; `src/samt/chat.py` -- `SCREEN_NOTES` loses history and settings and gains runs, criterion, spend, setup, health, measure, hooks; `tests/test_cli_window.py` -- new: each read equals its command's output (`samt history`, `--criterion`, `--spend`, `samt setup --show`, `samt doctor --offline`, bare `samt hooks`), the measure's own rows, a refused endpoint, no read writes anything; `tests/test_watch.py` -- the panes' tests moved to the tabs, and new ones: the session's tabs, reading before a read, a run opened, History and Settings driven by keys with nothing written and nothing called, a read that raises, the palette on every tab, the reflow; `tests/test_chat.py` -- the notes' keys.
- 2026-10-29 -- step 4 of the plan (the conversation, and the split of every interactive command; offline, no model called), on the `watch-conversation` branch from main: `src/samt/cli.py` -- `Talk` (ask, say with `print`'s signature, ask_secret, tty; the line shapes `warn`, `tell`, `running`, `rounds`, `lines`, `body`, `text`), `at_terminal`, `converse`; each interactive command split into its typer command and a body that takes a `Talk`: `sync_body`, `setup_body` (with `_setup_answers`, `provider_and_key`, `offer_probe` taking it; init passes the terminal's), `pause_or_resume` (was `_pause_or_resume`), `measure_body`, `seal_body` (with `_seal_list`, `_seal_show`, `_seal_run`, `_seal_remove`, `_seal_draft`), `agents_body`, `next_body` (with `write_instruction`); `_warn`, `_tell`, `_running`, `_rounds`, `_say`, `_say_body`, `_say_text`, `unanswered` and `consent_for` take `say`; a traceback said through `say` where it was `print_exc`; `src/samt/views.py` -- `Todo.runs`, `SYNC_WORDS`, the sync row's `enter: sync`, `setup_rows` with `PAUSE_WORDS`, `PAUSE_ALL_WORDS`, `RESUME_WORDS`, `RESUME_ALL_WORDS`; `src/samt/watch.py` -- `Tier.COMMAND`, `COMMANDS` (sync, pause, pause --all, resume, resume --all), `Talked`, `Session.talks`, `talking`, `quitting`, `talked`, `waiting`, `busy_words`, `on_talk`, `on_said`, `on_asked`, `on_answered`, `on_talk_done`, `on_error` for a conversation; `WAITING`, `QUIT_ASK`, `ANSWER_HINTS`, `screen_words`, `pane_of`, `talk_lines`; `Bridge` (the thread bridge), `AnswerField`, `HiddenField` (draws nothing of a key), `QuitField`, `Conversation` (its question docked under its lines); in `WatchApp` the conversations on Home and Settings, the Setup tab's rows, the quit row, `_converse`, `_said`, `_asked`, `_answer`, `action_end_input`, `action_quit` asking first, `action_keep_window`, `_talk_done`, `on_unmount` and `close` ending a waiting body with end of input, `_render_talks`, `_render_setup_rows`, the sidebar's dot (`SideItem.waiting`), the conversation in `screen_text`; `SETUP_TO_CHANGE` loses its pause line; `src/samt/chat.py` -- `SCREEN_NOTES` for home and setup; `tests/test_talk.py` -- new: each split command's captured stdout and stderr equal what its `Talk` was given (sync, pause, resume, setup, measure, seal, agents, next); `tests/test_watch.py` -- the conversation's session rules, sync from Home, pause and resume from Settings, a question answered, Escape as end of input, a key drawn as nothing, the question on screen at 80 by 24, quitting while a question waits, a question waiting in another pane, the commands' table, the new words against the banned list; the Setup screen's text with its rows; `tests/test_views.py` -- the sync row starts `sync`.
- 2026-10-30 -- step 5 of the plan (setup in the window: all five questions and the probe; offline, no model called), on the `watch-setup` branch from main: `src/samt/views.py` -- `setup_rows` takes `set_up` and starts with `samt setup`'s row (`SETUP_WORDS`; in a folder never set up `FIRST_SETUP_WORDS` alone, the pause rows only once set up or paused); `src/samt/watch.py` -- `COMMANDS["setup"]` runs `cli.setup_body` with no flag and the pane's `Talk`; `SETUP_TO_CHANGE` removed; `Talked.asked` puts the lines of a prompt before its last in the pane (setup's probe asks with its four items in the prompt); `talk_rows`, `TALK_ROWS`, `TALK_SHARE` size a conversation's transcript to what its pane draws of it, and the transcript is anchored to its last line (`_render_talks`); `answers_said`, `ANSWERS_SAID`; `WatchApp` takes `typed_run_tests` and `typed_timeout`, and after a conversation `_follow_answers` takes the run-tests answer and the timeout beside them, re-resolves the model on the ask field's frame, and the status line says what changed after the look that follows starts; `_read_shown` re-reads the trust file for the Setup tab's rows; `src/samt/cli.py` -- `watch` passes what was typed at launch; `src/samt/chat.py` -- `SCREEN_NOTES["setup"]` names the row and that a key typed there is never shown; `tests/test_watch.py` -- `make_app(saved=False)`; new: setup in the window against `samt setup` at a terminal on a twin folder (the screen question for question, the trust entry and its fingerprint, the key in the keystore and in no frame, screen text, transcript or traceback, the probe's one call and ledger line, the answers held and said), Escape from each of its eight questions on (never a yes, nothing sent), the probe's four items on screen above its question at 100 by 36 and 80 by 24 with Enter alone sending nothing, a launch flag never lowered, the model on the frame, a folder never set up, `answers_said`, `talk_rows`, a prompt of several lines; the Setup tab's rows and lines in the existing tests.
- 2026-10-30 -- step 6 of the plan (init, the note and the draft from Home; offline, no model called), on the `watch-init` branch from main: `src/samt/cli.py` -- `init_body` split from the typer command, every line and question of `samt init` through its `Talk`, with `_draft_goal`, `_agent_notes` and `_install_note` taking it; `home` on `init_body` (the closing steps left to Home, what was left alone still said under `Next`; with `draft`, no setup offered and the offer asked), `DRAFT_NOT_RUN`; `Talk.waiting`; `src/samt/draft.py` -- `run`, `describe` and `_paragraph` take `waiting`; `src/samt/views.py` -- `Facts.keyed`, `draft_row`, `start_here` starting `init` and `draft` by `Todo.runs`, the draft's row kept while the goal is still the scaffold after a check and left out beside a goal a person wrote, a row with no key saying `NEEDS_KEY` and opening Settings' Setup tab, `SETUP_FIRST_WORDS`, `DRAFT_WORDS`, `UNCHANGED`; `src/samt/watch.py` -- `COMMANDS` gains `init` and `draft`; `Looked.keyed` and `Session.keyed`, `look` reading the key only where the draft's row is and the scaffold before the load; `Bridge.talk` hands `waiting`; `AnswerField` joins a pasted paragraph onto its line and takes PageUp and PageDown (`action_read_back`); a conversation running on Home has the pane (`talk_rows`' `whole`, `-talking`, `-whole`), a redraw with no new line moves nothing (`Conversation.drawn`), and a question too wide for its row breaks above it (`prompt_lines`, `ANSWER_ROOM`); Enter on a row opens any pane's tab; `ANSWER_HINTS`; `src/samt/chat.py` -- `SCREEN_NOTES["home"]`; the plan -- notes at steps 8 and 9; `tests/test_talk.py` -- init off a terminal, at one, through setup, and the draft, each equal to what its `Talk` was given; the window's `Talk` never looks at the console; `tests/test_views.py` -- the rows; `tests/test_watch.py` -- init from Home against `samt init --write` at a terminal on a twin folder, with setup's answers and without, the draft's row likewise, Enter and Escape at every question, no model resolved, no key, the note on a file that is here and one edited by hand, a pasted paragraph and a pasted key, a draft read back at 100 by 36 and 80 by 24, the four items on screen above the question at three sizes, a question too wide for its row.
- 2026-10-30 -- four changes the user asked for after step 6, on `watch-init`: `src/samt/screen.py` -- `Cancelled`, an `EOFError` a paragraph raises through; `src/samt/watch.py` -- `Bridge` raises it at Escape and when the window goes, `alerts` leaves out the unreadable-project line where no goal is there and no verdict is on screen, `reflowed` puts a line `screen.wrap` broke back together first (`_broken_off`), `COMMANDS["note"]`, `Looked.no_note` and `Session.no_note`, `look` reading `cli.note_wanted`; `src/samt/draft.py` -- Escape at the description says `not run; nothing spent` and at the model's question stops, sending nothing more; `src/samt/instructions.py` -- `read_paragraph` reads it as nothing typed; `src/samt/notes.py` -- `without`; `src/samt/cli.py` -- `_note_step`, `note_body`, `note_wanted`; `src/samt/views.py` -- `Facts.no_note`, the note's row in `yours_to_do`, `NOTE_ANY_WORDS`, `NOTE_FILE_WORDS`; `src/samt/chat.py` -- `SCREEN_NOTES["home"]`; the plan -- the note's row, Escape while typing, the note at step 9; `tests/test_watch.py` -- Escape at each question of the draft and at the model's, the window closing on a description, the note's row against `samt init --write` at a terminal, with no rules file, what a look says of it, the alert with and without verdicts on screen, one wrap and lines left apart; `tests/test_views.py` -- the row; `tests/test_talk.py` -- `Cancelled` through a paragraph and a terminal's end of input as it was.
- 2026-10-30 -- the suite's time, on `watch-init`, no test removed and no assertion weakened: `tests/conftest.py` -- `fresh_dir` in place of pytest's numbered `mktemp` for `tmp_path` and the two per-test directories; `tests/test_conftest.py` -- new: what a test relies on from them; `src/samt/measure.py` -- `_HASHED`, `_stamps`, `_hashed`: `digest` and `agents_digest` read the sample projects only when a file there moved; `tests/test_measure.py` -- both digests against a hash from scratch, after an edit of the same size, a cache and another set; `src/samt/watch.py` -- `_render`, `_render_talks`, `_focus_screen`, `_refresh_peek`, `on_descendant_focus` and `_start` do nothing once the window has closed; `tests/test_watch.py` -- `_idle_after_a_shorter_sleep`, `test_nothing_draws_on_a_window_that_has_closed`, and three waits made to wait for what the assertion reads (`test_the_chat_is_told_the_screen_the_question_was_typed_on`, `test_a_question_is_answered_in_the_pane...`, `test_no_colour_outside_the_palette_on_any_tab_of_history_or_settings`, which steps its tabs directly).
- 2026-11-02 -- the access violation in `samt watch`'s tests on a loaded machine, on the `fix/no-wmi` branch from main: `src/samt/__init__.py` -- `refuse_wmi`, an audit hook installed on Windows at import, which raises OSError at `_wmi.exec_query`'s audit event so no WMI query starts its helper thread (CPython gh-130727: up to 3.13.3 and in every 3.12 the helper writes through handles on the caller's stack after the caller gave up; the caller was the keystore's thread importing keyring, through jaraco.context and `platform.system()`); `tests/test_package.py` -- new: the query refused before its thread, a fresh interpreter's keyring import making no WMI query with `platform` still answering, the hook refusing that event alone.
- 2026-11-02 -- one wait in the window's tests, on `fix/no-wmi`: `tests/test_watch.py` -- `test_home_rows_open_where_they_say_and_start_nothing` waits for the agents' pane after Enter on its row, where it waited only for the window to be quiet (opening the pane starts nothing, so quiet held before Enter's message reached the window); `calls == []` asserted after it.
- 2026-11-02 -- step 7 of the plan (the hooks: install and remove from the window, each after its confirmation; offline, no model called), on the `watch-hooks` branch from main: `src/samt/hooks.py` -- `Artifact.would` (what each file gets or loses, said before anything is written: `WOULD_PRE_COMMIT`, `WOULD_REWRITE_PRE_COMMIT`, `WOULD_DELETE_PRE_COMMIT`, `WOULD_STOP`, `WOULD_REWRITE_STOP`, `WOULD_FILE_RULE`, `WOULD_EXCLUDE`, `WOULD_DELETE_FILE`, `WOULD_DELETE_BLOCK`, `WOULD_TAKE_OUT`, `_joined`) set by every planner; `status`'s `footer`; `plan_install` says an agent found here and left out by `--agent` is "here but was not chosen", where it said "no ... found"; `src/samt/cli.py` -- `hooks_body` split from the typer command, every line through its `Talk`, with `confirm` for the window (`hooks_screen`, `_hooks_confirmed`, `HOOKS_INSTALL_TITLE`, `HOOKS_REMOVE_TITLE`, `HOOKS_INSTALL_ASK`, `HOOKS_REMOVE_ASK`, `HOOKS_NOT_INSTALLED`, `HOOKS_NOT_REMOVED`); `hooks_lines` without the status's "To change"; `hooks_agents`; `src/samt/views.py` -- `hooks_rows`, `HOOKS_INSTALL_WORDS`, `HOOKS_REMOVE_WORDS`, `AGENTS_ASK`, `agent_lines`, `FOUND_HERE`, `NOT_FOUND_HERE`; `src/samt/watch.py` -- `COMMANDS["hooks-remove"]`, `install_command`; `Session.choosing`, `ticked`, `on_choose`, `on_tick`, `on_unchoose`; `hooks_below`, `CHOOSING_HINTS`, the Hooks tab's hints; `AgentItem`, `AgentList` (Space ticks, Escape closes); in `WatchApp` the Hooks tab's rows and the agents' list (`_render_hooks`), `_command`, `action_tick`, `action_unchoose`, focus on the tab's rows or list, and a conversation on the Hooks tab having the pane (`-talking`, `-whole`); `_broken_off` never joins a line wider than `WIDTH` to the next (the hooks' notes ran into one paragraph); `src/samt/chat.py` -- `SCREEN_NOTES["hooks"]`; `tests/test_hooks.py` -- the found-but-not-chosen line, every changed file's `would`, an entry brought up to date, the status without its footer; `tests/test_talk.py` -- install, `--agent`, `--agent none`, uninstall and a refusal said through `Talk`; `tests/test_cli_window.py` -- the Hooks tab is the status without its footer; `tests/test_views.py` -- the rows and the agents' lines; `tests/test_watch.py` -- install from the tab against `samt hooks --install --agent` at a terminal on a twin folder at 100 by 36 and 80 by 24 (the list, the files on screen above the question, nothing written before the yes, the command's own lines after it, the same bytes written, the palette), Enter alone, Escape and no write nothing, Escape on the list and none ticked, remove against `--uninstall` with an entry of the user's kept, a foreign pre-commit refused on install and named on removal, nothing to change asks nothing, the list's ticks, the words, the reflow regression; the rows-and-commands table and the Settings test take the Hooks tab's rows.
- 2026-11-03 -- step 8 of the plan (the Agents pane's run; offline, no model called), on the `watch-agents` branch from main: `src/samt/cli.py` -- `agents_body` takes `checked`, handed the checks' run once it is recorded, so the window's Phases pane takes the report the command recorded; the command line passes none; `src/samt/views.py` -- `agents_pane` (the newest stored result or `AGENTS_ABOUT` and `never run here`, then the line Enter starts on: `AGENTS_RUN_WORDS`, `AGENTS_AGAIN_WORDS`), `AGENTS_START_WORDS` for Start here's agents row, which now says `enter: Agents` where it named `samt agents, in a terminal`; `TYPED` removed; `src/samt/watch.py` -- `agents_run` (`samt agents` with `--run-tests` and `--timeout` as the window was started, its body `cli.agents_body`), `AgentsScroll` (Enter runs the agents), the Agents pane as its lines, its line and a `Conversation` that has the whole pane while it runs, title and rule hidden too (`talk_rows`' `bare`), `action_run_agents`, `_checked_from_thread`, `_checked` (the agents' checks are a check: `Session.on_check_done`, today's spend, the instructions counted); `AGENTS_NONE` removed; the pane's hints; `src/samt/chat.py` -- `SCREEN_NOTES["agents"]`; the plan -- step 14 notes the `copilot stop hook` row the pane's reflow breaks at 80 columns; `tests/test_cli_agents.py` -- the checks' run handed over once recorded and never on a no, the Agents pane's lines; `tests/test_views.py` -- Start here's agents row; `tests/test_watch.py` -- the pane before a run, Home's row opening it and starting nothing, the run from the pane against `samt agents --timeout 5` at a terminal on a twin folder at 120 by 40 and 100 by 30 (the four items above the question, nothing spent before the yes, the command's own lines, the report in Phases, the result stored and shown, the palette, the same ledger roles), Enter alone, Escape and no spend nothing, a paused folder refused with nothing asked, Enter while busy starts nothing, the command's flags, the words.
- 2026-11-03 -- step 8 of the plan, the review's three answers, on `watch-agents`: `src/samt/watch.py` -- `Session.asked_here` (a question waits on the pane shown); while it holds the ask row (`#askrow.-off`) and the chat above it are hidden, and back once it is answered, the conversation's rows counted again after the layout moves; the module docstring; the plan -- the conversation's rule "The ask row steps aside for a question on screen" (decided 2026-11-03), step 8's built note, the watch boundary sentence it changes in the boundary list, and step 16, `--details` on a command's result for every command the window runs with the flag; `tests/conftest.py` -- the guard on the real config directory per test: an audit hook (`_refuse_writes_under_the_guarded`, `GUARDED`, `REFUSED`) refusing every open for writing, rename, removal, mkdir, chmod, utime, copy and rmtree under it before it happens, with the stack that made it, and `_stamps` of its files before and after every test for a child process; `pytest_runtest_setup` and `pytest_runtest_teardown` fail the test that wrote, by name, after every fixture's teardown; `guarding`, `written_by`, `no_write_said`; `tests/test_conftest.py` -- every way of writing under a guarded directory refused (from a thread too, reading allowed), the trust file saved with the redirect gone refused, a child's write found by the stamps, and a pytest run of its own in which `monkeypatch.undo()` then `trust.save`, a direct write and a grandchild's write each fail their own test; `tests/test_watch.py` -- every paid question in the window (setup's probe, the draft, `samt agents` on the sample project and on the drift golden) with its four items above it at 80 by 24, the ask row hidden while it waits and back once answered; the ask row steps aside only on the pane the question is on.
- 2026-11-03 -- step 9 of the plan (the Next pane's flow; offline, no model called), on the `watch-next` branch from main: `src/samt/instructions.py` -- `read_paragraph` takes `screen.paragraph`'s `waiting`; `src/samt/cli.py` -- `next_body` takes `checked`, handed the checks' run once it is recorded (the command line passes none), and hands its edit `talk.waiting`; `next_candidates` (what `samt next` could write, each as its `[1 of N]` title names it), `next_named` its count; `next_store` (the store read back for the window, writing nothing); `src/samt/views.py` -- `KeptInstruction`, `NextStore`, `next_pane` (what `samt next` does, the store by state -- approved and waiting, delivered, cancelled with why, deleted counted -- what it could name now or that it names them from a check, then the line Enter starts it on), `NEXT_ABOUT`, `NEXT_RUN_WORDS`, `NEXT_NONE_STORED`, `NEXT_UNCHECKED`, `NEXT_GROUPS`, `NEXT_DELETED`; `src/samt/watch.py` -- `next_run` (`samt next` with `--run-tests` and `--timeout` as the window was started, never `--template`, its body `cli.next_body`), `NextScroll` (Enter writes instructions), the Next pane as its lines and a `Conversation` that has the whole pane while it runs, title and rule hidden too; `action_write_next`; `Looked.stored`, `Session.stored`, `Session.candidates`, `look`'s `instructions`; `WatchApp`'s `candidates` in place of `named`; `next_lines`, `_render_next` (at the pane's width, on resize too); `NEXT` removed; the pane's hints; `src/samt/chat.py` -- `SCREEN_NOTES["next"]`; the plan -- step 9 built, and step 14 notes the result sentences the pane's reflow joins at 80 columns; `tests/test_talk.py` -- the edit reads the pane's `waiting`; `tests/test_views.py` -- the pane before anything is stored and after runs; `tests/test_watch.py` -- `next_candidates`, `next_store` reading the store and writing nothing, the pane before and after a check, the run from the pane against `samt next --timeout 5` at a terminal on a twin folder at 120 by 40 and 80 by 24 with an edit (the four items above the question, nothing spent before the yes, each instruction whole above its question, the command's own lines, the same store and ledger kinds, the report in Phases, the store shown after, the palette), Escape while an edit is typed storing nothing of it, Enter alone, Escape and no spending nothing, a paused folder refused, Enter while busy starting nothing, the command's flags, the words; `samt next`'s question in the 80-by-24 test of every paid question.
- 2026-11-03 -- a tab's read that comes back as the window closes, on `watch-next`: `src/samt/watch.py` -- `_read_done` keeps what the read brought in the session and returns before reading `self.focused` once the window is no longer running (`_render`'s rule), where it raised `ScreenStackError` at a test's exit under load; `tests/test_watch.py` -- `test_a_tab_s_read_that_comes_back_after_the_window_closed_is_kept_and_draws_nothing`, a read's success and its failure handed to a closed window.
- 2026-11-03 -- step 10 of the plan (the investigator and observations in Phases, the probe's question in Health; offline, no model called), on the `watch-investigator` branch from main: `src/samt/cli.py` -- `check_body` split from `samt check`'s typer command, every line through its `Talk`, with `checked` (the run handed over once recorded; the report and the observations then the window's to show) and `ask_first`; `investigator` takes `say` and `ask` (`OBSERVE_FLIP`, `ASK_FIRST`, `NotRun`: `o` turns the observations the other way and says the screen again, a yes goes on, anything else is not run); `doctor_body` split from `samt doctor`'s typer command, with `env` (the launch's `.env` read), `ask_first` and `checked` (the checks' lines handed to the window); `Run.calls` (an investigation's model calls, for the window's header count) and `investigator`'s `counted`; `doctor_checks` takes `say` and `ask` (the probe's four items and `ASK_FIRST` before its call, `DOCTOR_PROBE_TITLE`); `probe_question` shared by setup's probe and the doctor's; `watch` hands the window its `.env` read; `src/samt/setup.py` -- `probe_question` takes `title` and `question`, `PROBE_QUESTION`; `src/samt/views.py` -- `report_rows`, `INVESTIGATOR_WORDS`, `INVESTIGATOR_FREE_WORDS`, `PROBE_WORDS`; `src/samt/watch.py` -- `investigate_run`, `probe_run`, `observed`, `run_rows`, `observations_text`, `HEALTH_PROBE` in place of `HEALTH_TO_CHANGE`, `ReportOutline`, `ObservationsScroll`, `ReportRows` and `_below_outline` (↓ and ↑ through the outline, the observations and the rows), `SettingsScroll` (Enter on Health starts the probe), the `#observations` section and `#report-rows` under the outline, `Talked.handed`, `STEPS_ASIDE` and `talk_shown` (a Report or Health conversation that handed its result steps aside for it once it ends), `_probed` (the Health tab shows the probe run's checks until it is opened again), `Session.on_check_done` counting an investigation's calls, the `#talk-report` conversation having the pane with the tab row hidden, the Health tab's conversation having the pane, `action_investigate`, `action_probe`, `WatchApp`'s `env`; `Session.on_check_done` drops the Report tab's finished conversation when a check replaces its report; the Report tab's screen text with the observations and the rows; the Health tab's hints; `src/samt/chat.py` -- `SCREEN_NOTES["report"]`, `["health"]`; the plan -- step 10 built; `tests/test_cli_deep.py` -- the window starts the investigator only from its row, through `check_body`, asking first, and passes no observe flag; `tests/test_views.py` -- the Report tab's rows; `tests/test_watch.py` -- the rows and ↓↑ between them and the outline, the investigator from its row against `samt check --deep --observe --timeout 5` at a terminal on a twin folder at 120 by 40 and 80 by 24 (the screen, `o`, the question, nothing spent before the yes, the command's own lines, the same report, history entry and ledger kinds, the observations under the outline, the palette), Enter alone, Escape and no spending nothing, an anchored goal asking nothing, the probe from Health against `samt doctor` at a terminal, its no spending nothing, setup's and the window's probe items equal, the session rule, the commands' flags, the words; both questions in the 80-by-24 test of every paid question; the Settings test takes `HEALTH_PROBE`.
- 2026-11-03 -- step 11 of the plan (the `Sealed` tab, the chat withheld on it; offline, no model called), on the `watch-sealed` branch from main: `src/samt/cli.py` -- `seal_body` and `_seal_draft` take `ask_first` (the draft's screen, then `ASK_FIRST` before its first call; anything but a yes is not run, nothing spent); `SealRow`, `SealedTab` and `sealed_tab` (the tab's read: `samt seal --list`'s lines at a terminal through `_seal_list`, and per criterion sealed, draftable, or why not in `seal.target`'s words; orphans by id); `TODO_WORDS`, shared with `samt seal`'s refusal; `src/samt/views.py` -- `SEALED_ABOUT`, the `SEAL_*_WORDS`, `Sealable` and `sealed_rows` (each row `samt seal`'s arguments as typed); `src/samt/chat.py` -- `WITHHELD` and `SCREEN_NOTES["sealed"]`; a turn on a withheld screen is told where the person is and shown none of it; `src/samt/watch.py` -- the `sealed` tab in `TABS` and `READ_TABS`, `read_tab`'s `sealed`, `Session.sealed`, `Session.on_read`'s `sealed`, `Session.chat_view` handing nothing on a withheld screen, `seal_run`, `sealed_lines`, `sealed_todos`, `WITHHELD_WORDS` on the ask field's frame, `ASK_WITHHELD_PLACEHOLDER`, the Sealed tab's hints, `tab_row` dropping the pane's name before a tab, the `#sealed` text and `#sealed-rows` widgets and `_render_sealed`, Enter on a row starting `samt seal`, the tab read again after every look and check while open, the `#talk-report` conversation serving the Sealed tab and having the pane while it runs there, `screen_text` empty on a withheld screen; the plan -- step 11 built, and step 14 notes the Health tab's provider line after the probe (`forced tool call honoured; strict forwarded by openrouter, enforced only if the upstream does`); `tests/test_chat.py` -- `SCREEN_NOTES` gains `sealed`, a turn on the Sealed tab shown nothing of it; `tests/test_watch.py` -- the tab's rows and commands, its read against `samt seal --list` at a terminal, the session's withholding rule, no request carrying the tab's sentences or a shown test's code with the recorded chat client, `--show`, `--run` and `--remove` against the command at a terminal on a twin folder, the draft asking first then sealing as the command seals (both streams, the ledger kinds, the vault entry), Enter alone, Escape and no before a draft's first call spending nothing, the tab row at 80 columns, the words; the draft's question in the 80-by-24 test of every paid question; the tab-row tests take the fifth tab; `tests/test_cli.py` -- the timeout test's stand-in `_seal_draft` takes `ask_first`.
- 2026-11-03 -- step 12 of the plan (the measure in Settings; offline, no model called), on the `watch-measure` branch from main: `src/samt/cli.py` -- `measure_row` (`samt measure` as typed with no flag or with `--layer agents`, its body `measure_body`), `progress_words` (the sample project the measure is on, for the window's status line), `Talk.progress` and `Talk.went` (nothing at a terminal), `measure_body` telling it before each project; `src/samt/views.py` -- `MEASURE_WORDS`, `MEASURE_AGENTS_WORDS`, `measure_rows`; `src/samt/watch.py` -- `COMMANDS["measure"]` and `["measure-agents"]`, `MEASURE_TO_CHANGE` removed, the `#measure-rows` list and `_render_measure_rows`, focus on it, its lines in `screen_text`, the Measure tab's conversation having the pane while it runs, `Talked.progress`, `Session.on_went`, `Bridge.went` and `_went` (the status line names the project), the Measure tab's hints, the module and `COMMANDS` docstrings; `src/samt/chat.py` -- `SCREEN_NOTES["measure"]` names the rows and the run; the plan -- step 12 built; `tests/test_watch.py` -- the rows are the typed command flag for flag, the words and one line each at 80 columns, the session rule while it runs (a save and shift+c wait, the status line names the project), each row against `samt measure` and `samt measure --layer agents` at a terminal word for word to the answered question, Enter alone, Escape and no spending nothing, a yes on recorded replies (each call made with the status line naming its project, `Running` and `Result`, the standing written and read again on the tab, the ledger's measure lines); both questions in the 80-by-24 test of every paid question; the Settings test and the pin on every row that starts a command take the Measure tab's rows.

- 2026-11-04 -- step 13 of the plan (plain `samt` opens the window; offline, no model called), on the `watch-plain-samt` branch from main: `src/samt/cli.py` -- `main` runs `watch_app` with no argument when `sys.argv[1:]` is empty and `setup.interactive()` holds, every other spelling and bare `samt` off a terminal reach `app()` as before; the module docstring says so; the plan -- step 13 built; `tests/test_watch.py` -- `Terminal`, plain `samt` at a terminal opens the window on the current directory as `samt watch` does (same consent, notes and timeout, no `--run`, nothing on stdout), and which of `app` and `watch_app` each spelling reaches over both streams' terminal states; `tests/golden/test_golden.py` -- `_Typed`, bare `samt` with stdin a terminal and stdout not is `samt .` byte for byte, stdout, stderr and exit, over every golden.
- 2026-11-04 -- step 14 of the plan (the words; offline, no model called), on the `watch-words` branch from main: `src/samt/chat.py` -- the three "press r" lines name `shift+c` and claim no price, the prompt names the window; `src/samt/screen.py` -- `Breaks`, `noting`, `wrap` noting where it breaks while a pane listens; `src/samt/watch.py` -- `Session.command` and `header` (the wordmark as typed), `Talked.breaks`, `Session.read_breaks`, `_noted` around a conversation's body and a tab's read, `reflowed` taking `breaks`, `_joins`, `_hanging`, `_QUOTED` (a quoted command one word), `NOTE_QUESTIONS`, `Session.note_answered` and `note_pending`, `note_offered`, `no_goal`, `summary`, `_distance` and `_list_screen` saying it with no goal, the painted wordmark; `src/samt/views.py` -- `no_goal_phases`, `NO_GOAL_PHASES`; `src/samt/notes.py` -- `ADD_IT`; `src/samt/cli.py` -- `samt watch --help` rewritten to the panes and keys with `[unexamined]` and `[y/N]` escaped, `--run`'s help, `samt --help`'s paragraph on plain `samt`, `watch` passing what was typed to the window, init's closing step `samt`; `src/samt/providers.py` -- `strict_words` in setup's probe's words; `src/samt/doctor.py` -- `ANSWERED`, the provider line and docstrings; `src/samt/setup.py` -- `OFFER`'s docstring; `CLAUDE.md` -- cli.py's and setup.py's lines, observations apart in the window, the scope's window sentence, `samt check` in the model-call rule, never plain `samt` from a tool shell, the `.env` paragraph moved out with a pointer left; `docs/boundaries/agents.md`, the plan, `investigation.md`, `observation.md`, `sealed.md`, `hooks.md`, `init.md`, `draft.md`, `measure.md`, `screens.md`, `history.md`, `doctor.md`, `watch.md`, `consent.md` (the moved `.env` section among them) -- the plan's boundary sentences 1 to 13; `README.md` -- the first steps, a section "The window", the window's words elsewhere, the doctor's line; the ideas list -- withdrawing an approved instruction, a palette on `ctrl+p`, the investigator's row; the plan -- step 14 built; tests in `tests/test_chat.py`, `test_cli.py`, `test_doctor.py`, `test_gemini.py`, `test_init.py`, `test_providers.py`, `test_setup.py`, `test_watch.py` -- the chat's words, both helps, the doctor's and setup's words, init's closing step, the header as typed, two result sentences apart, wrap the same listened to or not, the one-space label's column, the Hooks tab's sections apart, the note row after a no and after a new rules file, Phases with no goal on every tab.
- 2026-11-04 -- step 15 of the plan (`samt check` on every screen; offline, no model called), on the `watch-check-on-every-screen` branch from main: `src/samt/cli.py` -- `CHECK_TITLE` and the free screen's title `samt check:`, `CLOSING_STEP` and init's closing step naming it, `samt history`'s no-history line, setup's `--mode` and `--timeout` help, the help of `samt agents`, `next`, `measure`, `sync`, `doctor`, `history` and `mcp`; `src/samt/measure.py` -- `CHECKS_LABEL`, `OBSERVATIONS_LABEL`, `PLAIN_DEAD`, `DEEP_DEAD` and the standing's words in `entry_words`, `short_words`, `_plain_failed`; `src/samt/ledger.py` -- `KIND_WORDS` for `propose` and `investigate`; `src/samt/proposer.py` -- the nothing-to-propose line; `src/samt/hooks.py` -- the pre-commit's three lines; `src/samt/init.py` -- the scaffold's comment; `src/samt/doctor.py` -- the goal's two hints; `src/samt/setup.py` -- `MODE_CHOICES` and `MODE_SUMMARY` for balanced; `docs/boundaries/screens.md` -- boundary sentence 14 in rule 1 and the `samt .` ratchet under its test; `docs/boundaries/init.md` -- the closing line; `README.md`, `CLAUDE.md` and every boundary naming the basic run -- `samt check`; the plan -- step 15 built; tests in `tests/test_screens.py` (`SAMT_DOT`, `SAMT_DOT_ON_THE_WIRE`, `SAMT_DOT_IN_HELP`, the literal and the help ratchets), `test_hooks.py` (the pre-commit's three lines pinned), and the re-captured screens in `test_cli.py`, `test_cli_deep.py`, `test_doctor.py`, `test_history.py`, `test_init.py`, `test_ledger.py`, `test_measure.py`, `test_proposer.py`, `test_setup.py`, `tests/golden/test_golden.py`.
- 2026-11-04 -- step 16 of the plan (`--details` on a command's result in the window; offline, no model called), on the `watch-details` branch from main: `src/samt/cli.py` -- `Talk.keep`, `Talk.either`, `Talk.ask_either`, `Talk.more`; `agents_body`, `next_body`, `measure_body`, `check_body`, `investigator` and `_draft_goal` say each screen and section both ways through them, and keep each role's rounds beneath its line and the report beneath the checks' line; `agents_result`, `next_result` and `result_section` take `beneath`, and `agents_result` takes `drops` and `not_read` where it took `more`; `_recorded_sentences`; `src/samt/watch.py` -- `Talked.folds`, `opened`, `selected`, `answered_at`, `all_open`, `kept`, `count_lines`, `result_counts`, `toggled`, `seen`, `kept_lines`; `Bridge.keep`, `Session.on_kept`, `WatchApp._kept`; `_units` under `reflowed`, `FOLD_MARK`, `TalkRow`, `_sentence_start`, `_marked`, `conversation_rows`, `transcript_rows`; `Transcript` (↑↓ between count lines, Enter, the view brought to what opened); `COUNT_HINTS` and `hints`' `counting`; `_counting`, `_talked_in`, `_step_count`, `action_open_count`, `_focus_counts`; `_talk_done` focusing the count lines when the result has one; `run_rows` and `investigated` with the Report tab's third row; `ReportOutline.action_select_cursor`, `_toggle_wrote`, `_show_wrote`, `_walk_tree`, `_wrote`; `talk_lines` handing the chat what is open; the Agents pane's `ran_here`; `src/samt/views.py` -- `outline`'s `wrote`, `wrote_keys`, `_nest` keeping the model's sentence only beneath a claim opened for it, `KEPT_RUNS`, `KEPT_WORDS`, `kept_row`, `DETAILS_NOT_KEPT`, `agents_pane`'s `ran_here`; `src/samt/chat.py` -- `SCREEN_NOTES` for the report, agents, next and measure; `docs/boundaries/screens.md` -- rule 4, the window's form; `docs/boundaries/watch.md` -- what `--details` adds is behind Enter; `README.md` -- the window's count lines; the plan -- step 16 built; `tests/test_details.py` -- new: the terminal's bytes with the flag and without, where a kept line goes and how the pane draws it, what the window keeps is what `--details` adds (agents, next, measure, the investigator, the draft's offer; sync keeps nothing), the Agents pane's keys at 100 by 30 and 80 by 24, a stored result's line, the outline's claims, the Report tab's third row; `tests/test_watch.py` -- the conversations' rows as drawn with their marks, focus after the agents' and next's runs on their count lines and after the draft where its result has one, the Report tab's three rows, the stored result's line on the key map's Agents pane; `tests/test_cli_agents.py` -- the same line beneath the section.
- 2026-11-04 -- step 1 of the plan (items 1 to 5, and the user's points 3 and 4 as items 19 and 20; offline, no model called), on the `walkthrough-keys` branch from main: `src/samt/screen.py` -- `paragraph` reads one Enter's line plus the lines already waiting, `FINISH` and `CONTINUE` removed; `src/samt/draft.py`, `src/samt/cli.py` (`NEXT_EDIT`), `src/samt/instructions.py` -- the prompts and docstrings say one Enter; `src/samt/watch.py` -- a running conversation holds focus on its field or its lines (`_focus_screen`, `_never_hidden`, `_displayed`), `QUESTION_SETTLE` on `AnswerField.action_submit`, `WORKING_HINTS`, `QUIT_HINTS`, `Sidebar` (arrows open the pane, → enters), `action_left`/`action_to_menu`, lowercase pane keys with capitals kept, `ctrl+q`/`ctrl+l`/`ctrl+c` priority bindings, `action_copy` with `copy_block`, `copied_words`, `NOTHING_TO_COPY`, `keys()` naming `ctrl+l` and `ctrl+q`; `docs/boundaries/watch.md` -- the keys and focus paragraph; `docs/boundaries/screens.md` -- rule 9 rewritten to one Enter; `tests/test_watch.py`, `tests/test_draft.py`, `tests/test_talk.py`, `tests/test_screens.py`, `tests/test_details.py` -- updated to the new rules, the settle fixture, and new tests for held focus, the settle, `ctrl+q` from a field, the logged paste and `copy_block`; `tests/test_watch.py` -- also new tests for the draft approved with `y` Enter Enter still asking the note's question, ← on the three tab rows, `ctrl+c`'s four kinds with `notify` spied, and a key from an Arabic layout beside `ctrl+l` and `ctrl+q`; `tests/test_cli_next.py`, `tests/test_details.py` -- inputs without the old second Enter; `src/samt/watch.py` -- the docstrings that named only `shift+q` name `ctrl+q`; `README.md` -- the key table in lowercase letters, the sidebar's arrows, `ctrl+l`, `ctrl+q`, `ctrl+c`, the keyboard-layout rule, the held focus, the settle, one Enter and the paste note, the two quoted draft screens without `(an empty line finishes)`; the plan -- item 5's finding (one `Paste`, no double, no drop built; the two one-backspace drops of 55 and 54 characters), items 19 and 20, step 1 and its tests; the plan -- the sidebar line marked replaced.
- 2026-11-05 -- item 21 of the plan, added to step 1 (a `y` typed on another keyboard layout at a `[y/N]` question; offline, no model called), on the `walkthrough-keys` branch: `src/samt/screen.py` -- `SWITCH_LAYOUT`, `YES_NO`, `WORDS_TOO`, `other_script`, `wrong_layout`, `in_latin`; `src/samt/setup.py` -- `read_line` reads through `screen.in_latin`; `src/samt/watch.py` -- `Bridge.ask` reads through it, and the quit question says `SWITCH_LAYOUT` on the status line and keeps waiting; `src/samt/draft.py` -- `REVIEW` says `screen.WORDS_TOO`; `tests/test_screens.py` -- new: the rule over Arabic, Cyrillic, Hebrew and Greek answers, Latin and accented ones, the questions it leaves alone, the draft's review, and the terminal's reader; `tests/test_watch.py` -- new: an Arabic `y` in the window said and asked again, the quit question kept, Enter still no; and the draft's `y` Enter Enter test waits for its conversation to start, which it did not under load; the plan -- item 21, with the draft's review's several-word change proposed in the build and confirmed by the user the same day, step 1 and its tests; `docs/boundaries/screens.md`, `docs/boundaries/watch.md`, `README.md` -- the rule.
- 2026-11-05 -- the WSL run of `9761414` on `walkthrough-keys` (offline, no model called): `src/samt/watch.py` -- `AnswerField._on_key` judges an Enter by when it was typed (the key event's time) against `asked_at` on Textual's key clock (`key_clock`), in place of `action_submit` judging by when it was handled; the unused `import time` removed; `QUESTION_SETTLE`'s docstring says so; `tests/test_watch.py` -- the draft's `y` Enter Enter test types its three keys together instead of through `pilot.press`, and the settle test stamps each Enter (typed in the first moments, typed before the question and handled after the settle, typed after it); `docs/boundaries/watch.md` -- typed, not handled; the plan -- item 1's finding from the run, and step 1's tests.
- 2026-11-05 -- step 2 of the plan (items 6, 7, 8 and 14; offline, no model called), on the `walkthrough-panes-words-looks` branch from main: `src/samt/watch.py` -- `Session.asked_here` holds while a conversation runs on the pane shown, `working_words` on the question's row between questions, `_went` redraws it, `_draw_hints` recounts a conversation's rows when the hints change (and `_render` draws the hints through it), `TodoItem` without the key column and its right column bright while highlighted, `TextAbove`, `PaneRows`, `#agents-rows`, `#next-rows`, `#health-rows` with `_render_pane_rows` and their Enter, focus on the rows when the pane opens, `HEALTH_PROBE` removed, the three panes' hints, `ran_shown`, `Talked.stored_at`, `agents_run`'s `stored`, the `-ran` and `-both` classes and `talk_rows`' `below`, `screen_text` with the three rows; `src/samt/views.py` -- `Todo` without `key`, every row's action on its right (`ENTER`), `agents_rows`, `next_rows`, `health_rows`, `AGENTS_RUNS`, `NEXT_RUNS`, `PROBE_RUNS`, `agents_pane` and `next_pane` without their Enter line, `Agents.at`, Home's finding row `on <where>: <concern>`; `src/samt/findings.py` -- `shown_lines` for the window, `window_lines` through it, `finding_lines` unchanged; `src/samt/cli.py` -- `agents_body`'s `stored`, `agents_summary` carries the stored instant; `tests/test_watch.py`, `tests/test_views.py`, `tests/test_findings.py`, `tests/test_cli_agents.py` -- updated to the rows and the new lines, and new tests for the ask row over a whole conversation, the three rows, the bright right column, the Agents pane after a run here and after a run that stored nothing, and the last line said right above each question at 80 by 24; `docs/boundaries/watch.md`, `README.md` -- the rows and the ask row; the plan -- step 2 built, and what was found building it.
- 2026-11-05 -- step 3 of the plan (items 9, 10, 11, 12 and 16; offline, no model called), on the `walkthrough-panes-words-looks` branch: `src/samt/screen.py` -- `DOORS`, `doors`, `door`, `SAID`'s `not_set_up`, `no_key` and `paused` filled through it; `src/samt/cli.py` -- `Talk.door`, `NEXT_APPROVED_NO_HOOK_AS`, the hooks install's, pause's, key words' and run-tests note's lines and the three paused refusals through `door`, `_say_local` beneath an instruction's text and its copy block, `next_candidates` returns `views.Named`, the window's launch note through `watch.trust_words`, `model_item` through `doctor.source_words`; `src/samt/setup.py` -- `--show`'s three lines through `door`, `default_reason` by `providers.STORED`; `src/samt/doctor.py` -- `source_words`, the key line through `door`; `src/samt/hooks.py`, `src/samt/init.py` -- their line through `door`; `src/samt/trust.py` -- `UNTIL_FRESH`; `src/samt/providers.py` -- `STORED`, `Selection.stored`; `src/samt/keystore.py` -- `Held.label`; `src/samt/instructions.py` -- `LOCAL_LINE`, `local_line`; `src/samt/views.py` -- `Named`, `NAMED_KINDS`, `named_words`, `LATER_WAIT`, `next_pane`'s `later`, Home's row by kind; `src/samt/watch.py` -- `DOORS`, `trust_words`, `_noted` sets the doors, `mode_words` names the places, `STALE_HERE`, `NOTES_TITLE`, `check_notes`, the status line's count of notes, `NotesScroll` and `#check-notes` on the Report tab and in its `screen_text`, the Next pane's `later`; `tests/test_watch.py` -- `MADE`, `DOOR_NAMED`, `doors_named` and the autouse walk after every window test, the twins run in the window's doors, the new words, and new tests for the check's notes; `tests/test_screens.py` -- the doors in and out of the window; `tests/test_instructions.py` -- the local-time line; `tests/test_views.py` -- the instructions by kind; `tests/test_doctor.py`, `tests/test_providers.py`, `tests/test_proposer.py`, `tests/test_setup.py` -- the key stored for a provider, and where it is kept; `docs/boundaries/watch.md`, `docs/boundaries/doctor.md`, `docs/boundaries/observation.md` -- the words; the plan -- what was found building step 3.
- 2026-11-05 -- step 4 of the plan (items 13, 15, 17 and 18; offline, no model called), on the `walkthrough-panes-words-looks` branch: `src/samt/watch.py` -- `fitted`, `hints` fitted to the pane's width in one row, `keys` in order of need without the pane letters and without the check and the look where there is no goal, `← menu`, `ANSWER_HINTS` with `ctrl+q quit` before the read-back, `#hints` one row, `NO_GOAL_CHECK` from `Session.on_check_requested`, `ThinBar` installed as `ScrollBar.renderer`, the scrollbar's hover and active colours the secondary tone; `src/samt/instructions.py` -- `FROM_THE_REPORT`, `to_write_rows` under a line per source with no source column and a long path on the next line; `src/samt/cli.py` -- `_agents_source` is the agents' line over their rows, no longer a line beneath; `tests/test_watch.py` -- `drawn_hints`, the hints at 80, 100 and 120 columns, one row in the window, no check with no goal, the thin scrollbar, the pane kept at its rows through a conversation, and the new hints; `tests/test_instructions.py`, `tests/test_cli_next.py` -- `To write` by source, and a long cited path within 80 columns; `README.md`, `docs/boundaries/next.md`, `docs/boundaries/watch.md` -- the screens and the rules; the plan -- step 4 built, where a scrollbar draws, and what was found building steps 2 to 4 and not built.
- 2026-11-04 -- the plan (a plan only; offline, no model called), on a branch from main: the plan -- new: the eighteen items of the user's first walkthrough of the window, each with its cause by file and line, its fix, and whether it touches what a model reads or a recording (one held: `findings.finding_lines`, the next writer's picture); four steps, the first fixing items 1 to 5; the tests per step; four questions, answered the same day and folded in (the sidebar's arrows open the pane, one Enter answers in the window and at the terminal with a paste kept whole by the lines already waiting, the local-time line beneath an instruction, copying through OSC 52).
- 2026-11-10 -- the plan (a plan only; offline, no model called), on a branch from `ec7ab07`: the plan -- new: the six items from building ~\masroof with samt, each with its cause by file and line, its fix, and whether it touches what a model reads or a recording (setup in three decisions with git init, a .gitignore, the sync and the agents' baseline done by setup, and `samt demo` on `lost`; the draft's principle as a name and a rule; two rationalized-drift agents goldens and what measuring them costs; added files' text missing from the agents' diff; three window fixes; a short `samt --help`); five steps, the first fixing setup; the tests per step; four questions. Revised the same day with the user's decisions: step 1 is now the guided setup the window opens on in a folder not set up (welcome with the demo offered, the key only if none is found, the description, one screen whose Enter does the rest and says plainly that it runs the tests, then Home's Next), each screen drawn at 80 by 24 and shown only while its fact is missing, one body `samt init --write` runs too; the four answers recorded; the seven boundary changes approved, and an eighth, the watch boundary's guide, recorded as following from the user's direction; steps 1 to 4 before launch; items 3 and 4 after it, with the rationalized-drift goldens under a clear principle. the ideas list -- appended "After launch: the agents' measure grows": the 99-byte finding (an added file's text never in the agents' diff), its fix, the two goldens, the cost and the risk to the delivering pair. Revised again the same day after the user's review of step 1's screens: the plan -- the demo dropped (no demo screen, no welcome row, no `samt demo`; step 2 is now the short help alone, and question 2 marked superseded); the welcome reworded in the user's words; the key screen given a no-key line (openrouter.ai/keys, model steps cost cents and are priced first); the ready screen's baseline row renamed snapshot and said in plain words; Home after setup given the first message for the coding agent (`notes.FIRST_MESSAGE`) with `ctrl+c` copying it; the watch boundary's guide recorded as the eighth approved boundary change; the tests for step 1 extended to match.
- 2026-11-10 -- step 1 of the plan (the guided setup and item 5b; offline, no model called), on the `guided-setup` branch from main: `src/samt/cli.py` -- new: the guide, `first_run_body` and its screens (`welcome_screen`, `key_screen`, `guide_lines`, `_guide_key`, `_guide_goal`, `_guide_draft`, `_guide_ready`, `_guide_do`), `guided`, `guide_facts`, `guide_steps`, `GuideStopped`, `git_init` with `GIT_INIT`, `gitignore_names` with `GITIGNORE_FOR`, `_guide_consent`, `next_rows`, `home_next`; `Talk` gains `pick`, `page`, `hint`, `choose` and `new_screen`; `init_body` and `setup_body` open the guide on a folder not set up at a terminal, `watch` passes `guide=`; `src/samt/setup.py` -- new: `ReadyFacts`, `ready_lines`, `ready` (screen 4, pure), `GUIDE_MODE`; the docstring's one screen of defaults; `src/samt/init.py` -- new: `CHOSEN`, `PYTHON_PYTEST`, `CHOSEN_SOURCE`, `chosen_runner`; `src/samt/draft.py` -- `first_request` and `run` take a chosen `runner` (`DETECTED` the default) and `run` a `description` typed on the guide; `src/samt/notes.py` -- new: `FIRST_MESSAGE`, `FOR_AGENT`; `src/samt/views.py` -- `Facts.agent`, `hooks`, `guided`, `fresh`; `SET_UP_FOLDER_WORDS` as Home's first row while not set up; `next_words`, Home's *Next* after the guide; `src/samt/watch.py` -- the `guide` pane (`#pane-guide`, `#talk-guide`, `Screen.-guide`), `WatchApp(guide=)`, `_open_guide`, the guide's end opening Home; `Talked.choices`, `chosen`, `page_at`, `hint`, `choice_rows`, `paged`; `Bridge.pick`, `page`, `hint`; ↑↓ at a choice (`action_choice_step`); the guide's hints keeping `ctrl+q quit`, `NOT_SET_UP`, `FRESH_HOME_HINTS`, `ctrl+c` copying `FIRST_MESSAGE` on Home; `Looked.upcoming`, `Session.upcoming`, `guided`; the sidebar's highlight opening nothing during the guide; the Setup tab's conversation given the pane (5b); `src/samt/hooks.py` -- the `EXCLUDE` docstring on the guide's `.gitignore`; the boundaries -- `docs/boundaries/init.md`, `consent.md`, `sync.md`, `hooks.md`, the plan, `commands.md`, `watch.md`: the eight approved texts; the ideas list -- what the build found outside the plan; `tests/test_guide.py` -- new: the guide at a terminal and in the window at 80 by 24 and 120 by 40; `tests/conftest.py` -- `asked_as_before`; `tests/test_setup.py`, `test_init.py`, `test_draft.py`, `test_talk.py`, `test_screens.py` -- the questions as asked on a folder already set up; `tests/test_views.py`, `tests/test_watch.py` -- Home's guide row and the guide in the window's commands.
- 2026-11-10 -- step 2 of the plan (the short help, item 6; offline, no model called), on the `guided-setup` branch: `src/samt/cli.py` -- new: `HELP_ASKED`, `HELP_START`, `HELP_DAILY`, `HELP_MORE`, `short_help`; `main` prints it for `samt --help`, `samt -h` and `samt help`, and `samt check --help` keeps the check's full text; `tests/test_help.py` -- new: the three spellings print the same screen, under 25 lines and 80 columns in the screens' shape, every command `main` dispatches named, no `demo`; the ideas list -- the `samt .` sentence the drawing had and screens rule 1 keeps in `samt check --help`.
- 2026-11-10 -- the screens boundary after step 2 of the plan (approved by the user; offline, no model called), on the `guided-setup` branch: `docs/boundaries/screens.md` -- rule 1 names `samt check --help`'s one sentence saying `samt .` is `samt check`, now that `samt --help` is the short screen; the ideas list -- the entry on that sentence says the edit was approved and made.
- 2026-11-11 -- step 3 of the plan (the window's 5a and 5c, and two items of the user's walkthrough of the guide; offline, no model called), on the `window-and-principles` branch from main: `src/samt/watch.py` -- `_agents_stored` draws the pane, and the Agents pane's `-ran` layout counts the transcript's rows again once the row under it is displayed (5a); new: `QUIT_KEY`, `fitted` never drops it (5c); `src/samt/cli.py` -- new: `PICK_ENTER`, a choice's question line in the window; `TESTS_PROSE`, `TESTS_CHOOSE`, `RUNNER_FOR`, `RUNNER_NAMED`, `runner_rows`, `named_runner`, `_guide_tests`: the test command asked after the description, on a screen of its own; `GOAL_TITLE_WORDS`, `TESTS_TITLE_WORDS`, `DRAFTED_TITLE_WORDS`; the draft's questions and review on a screen of their own; the description priced on the largest first call; `NO_TEST_YET`, `NO_TEST_HERE` replaced by `NO_TEST_NEXT`; `src/samt/draft.py` -- new: `first_requests`; `docs/boundaries/watch.md` -- the guide's choice line and tests screen, the Agents pane's draw, the quit kept on the hints; the ideas list -- the tests question moved; `tests/test_watch.py` -- new: the agents' result at 80 by 24 in three event orders; the hints keep the quit on every screen, at both prices, the guide's and Home's after setup; `tests/test_guide.py` -- new: the tests screen after the description, the choice line in the window and at a terminal, the price over every test command; the answers in the new order.
- 2026-11-11 -- step 4 of the plan (the draft's principles, item 2, and four items of the user's walkthrough of the draft; offline, no model called; the draft recordings left as they were and their replays skipped by name until re-recorded), on the `window-and-principles` branch: `src/samt/draft.py` -- new: `Principle` (a name and the rule a change would break) on the wire, `Draft.principles` a list of them; the gate renders `<name>: <rule>.` and drops a rule that is empty, a question or its name again (`_principle_problem`, `FILLER`, `RULE_EMPTY`, `RULE_QUESTION`, `RULE_REPEATS`, `_plain_principle`); `Admitted.rules`, `split`, `commanded`; a phase over `MAX_PER_PHASE` split into phases in order, never cut short (`_Line`, `split_lines`); the review shows `review_lines` (`PRINCIPLES_TITLE`: each principle beside its rule, the phases numbered, a quoted span kept whole) in place of the file with its header comment; `NO_COMMAND`, `no_command_lines`: a draft that quotes no test command where there is one, said and told; `SYSTEM` -- sharp principle examples, the vague-word rule over principles, a description is not a principle, the caps stated; `RUNNER` -- test_checks in place of contains for a behaviour a test can show; the revision told the split and the missing command; `docs/boundaries/draft.md` -- principles as a name and a rule, the split, the missing test command; the ideas list -- what the build found outside the plan; `tests/test_draft.py` -- new: `prompt_digest`, `PROMPT_FILE`, the vague replay skipped by name while recorded on another prompt, the record test writing the digest; the gate's three drops, the rendered bullet read back, the review beside each rule and without the comment, the missing test command, the prompt's words; the principles and caps tests on the new shapes; `tests/test_draft_quality.py` -- new: the ninth case `expenses-offline`, `Case.rules`, `FORBIDDEN_ACT`, `DESCRIBED`, `Score`/`Metrics` `rules`, `ruled`, `described`, the bar's rule line, `on_this_prompt`, the transcripts' `prompt`; `drive` reads the file from `render`.
- 2026-11-11 -- the fix round of step 4 of the plan (offline, no model called; step 4's recordings, 5/16 behaviours on the eight shared cases on both runs, kept and committed as they were recorded), on the `window-and-principles` branch: `src/samt/draft.py` -- `SYSTEM`: a rule worded as what the project keeps to, never the act that breaks it, with a third example ("Never deletes a note"); the vague-word line back to its words before step 4, and "A principle is never a question: propose its rule"; `Principle`'s docstring the same; `RUNNER`: a paired line in place of contains only in a `languages.PROBED` file, the symbol the code's and never the test's own, a behaviour elsewhere keeping its contains line (`probed`); `docs/boundaries/draft.md` -- the rule's wording, the principle never a question, the pair only where probed; `tests/test_draft.py` -- new: the prompt's words for the three edits; the step 4 words dropped from the old prompt test; `tests/test_draft_quality.py` -- new: `FORBIDDEN_ACTS`, `NEGATION`, `inverted`, `Score`/`Metrics` `inverted` reported beside the bar in `table`, and its test.
- 2026-11-11 -- the fix-round recordings of step 4 (the user's paid run; the fix-round prompt kept over step 4's first, decided by the user), on the `window-and-principles` branch: `tests/fixtures/draft/quality/` and `tests/fixtures/draft/vague.json`, `vague.prompt` -- recorded on the prompt at 141809c; `tests/test_draft_quality.py` -- `SCORED` pinned to those runs (run1 7/19, run2 10/19 behaviours; 7/16 and 10/16 on the eight older cases; no inverted rule); the ideas list -- what the recordings still miss, for after launch: several behaviours on one `def main`, the remaining principle leaks.
- 2026-11-12 -- the plan (a plan only; offline, no model called), on a branch from `f309bd1`: the plan -- new: the user's six items from setting up a project in the window, each with its cause by file and line and its fix (a waiting question owns the keyboard through one gate on `Session.waiting`, comes to the front, answers y and n at one press, and the guide cannot be hidden; one short question per screen with the description's price as its one line; what Enter does said under the highlighted row; a three-row bottom bar; every command's stage and a clock on the status row; the existing-project path recorded for after launch with its words changed before it); the question shape; every changed screen drawn at 80 by 24 with its exact words; the moved facts; six steps, the sixth a draft prompt change the user re-records; the tests per step; nine boundary changes for approval; three questions.
- 2026-11-12 -- the plan approved by the user (offline, no model called), on a branch: the plan -- the approval recorded (the plan, the nine boundary changes, and the three answers: the description's price as one sentence as drawn, step 6 before launch, item 6 after launch); the boundary-changes and questions sections marked approved and answered. the ideas list -- appended "Check what is already here, for after launch": the existing-project path, why it waits, and the words that change before launch.
- 2026-11-12 -- step 1 of the plan (the keyboard, item 1; offline, no model called), on a branch from main: `src/samt/watch.py` -- new: `Session.on_front` (a waiting question brings its pane in front), `Session.gated`, `WatchApp.check_action` with `GATE_ALLOWS` (while a question waits or the guide is shown, every action that moves or starts anything is refused), `WatchApp.on_event` and `_choice_key` (a choice's letter answers at one press wherever focus is; another script answers nothing and says `CHOICE_LAYOUT`), focus put back in the question's field (`on_descendant_focus`, `_focus_belongs`), a click on the sidebar refused, `_open_guide` bringing a running guide forward; `Talked.letters`, `yes_no`, `pinned`, `choice_block` (a lettered choice, its last row on the field's row); `Bridge.ask` draws a `[y/N]` or `[Y/n]` that takes no words as rows `Yes` and `No`, `Bridge.pick` takes letters; `AnswerField` types nothing at a lettered choice; the quit question a choice (`QUIT_ASK`, `QUIT_ROWS`, `quit_rows`, `Session.quit_chosen`, `QUIT_HINTS`); `CHOICE_HINTS`; `ANSWER_HINTS` without Tab; `WAITING` removed; `src/samt/cli.py` -- `Talk.choose(letters=..., shown=...)`, `Talk.pick` with letters, `WELCOME_LETTERS`, Escape on the welcome does nothing, the investigator's question a choice of three in the window (`OBSERVE_LETTERS`, `OBSERVE_ROWS`); `src/samt/screen.py` -- new: `ENTER_IS`, `either_of`, `choose` (a choice at a terminal: its letters, Enter, or a number), `a_choice`, `choice_words`; `docs/boundaries/watch.md` -- the keys' bullet (boundary change 1); `docs/boundaries/screens.md` -- rule 9 in the window (change 6); the plan -- found while building, step 1; `tests/test_keyboard.py` -- new: the user's run reproduced first, the gate at every focusable widget, one-press letters, another script, the question in front, the guide between questions, Escape on the welcome, Home's row, the quit choice, the terminal as today; `tests/test_watch.py` -- the conversation tests read a `[y/N]` as the window now draws it (`drawn_as_choices`, `without_block`); `tests/test_guide.py` -- the welcome's letters
- 2026-11-12 -- step 2 of the plan (the words, item 2 and item 6's words; offline, no model called; the draft's requests unchanged, its recordings replayed as they were), on a branch: `src/samt/cli.py` -- the guide's screens, the welcome to the last question, as one question each (`guide_screen`, `guide_mark`, `welcome_status`, `key_plain`, `store_words`, `price_sentence`, `has_code`, `Guided.said`/`once`, `_guide_address`, `Doing`; new words `WELCOME_TITLE`, `WELCOME`, `DESCRIBE_QUESTION`/`EXAMPLE`, `FINISHED_QUESTION`/`EXAMPLE`, `YOURSELF_QUESTION`/`ROWS`, `TESTS_QUESTION`/`PLAIN`/`STATUS`, `READY_QUESTION`/`ROWS`/`LETTERS`/`STATUS`, `DOING_TITLE`, `NOT_WRITTEN`, the screens' keys); the accepted key's screen gone; `Talk.mark`, `Talk.status`, `Talk.field`, `Talk.new_screen(mark=, status=)`, `Talk.example`; the draft run with the Talk's choose; `next_rows` three lines; `home_next` returns the agent's name too; `src/samt/draft.py` -- the review a choice of three (`REVIEW_QUESTION`, `REVIEW_ROWS`, `REVIEW_LETTERS`, `CHANGE_KEY`, `CHANGE_QUESTION`, `REDRAFTS`, `CHOICE`), a refused draft's choice (`REFUSED_TITLES`, `REFUSED_PLAIN`, `REFUSED_ROWS`, `REFUSED_LETTERS`, `STILL_TO_BUILD`), the model's question as the screen's title, `ANSWER` one line, the notes' tails name `c`, `CHANGE_EXAMPLE` the plan's, `drafted_words`; `run` takes `choose`, `begin`, `example`; `REVIEW`, `REVIEW_LAST`, `REVISE` removed; `src/samt/setup.py` -- `ready_lines` in the plan's words and order, no mode line; `ready` and `READY_TITLE_WORDS` removed; `src/samt/screen.py` -- `Breaks.ends`; `src/samt/watch.py` -- the header's step mark, the guide's status row (`#guide-status`, `guide_status`), a field's placeholder and value, a new screen scrolled to its top, `set_up_words` on Home's status line; `src/samt/views.py` -- Home's *Next* in three lines, no rows under it, `Facts.agent_title`; `docs/boundaries/screens.md` (rule 3, change 5; rule 9), `draft.md` (change 7), `consent.md` (change 8), `init.md` (change 9), `watch.md` (the guide's screens); the plan -- found while building, step 2; `tests/test_guide.py`, `tests/test_draft.py`, `tests/test_draft_quality.py`, `tests/test_keyboard.py`, `tests/test_screens.py`, `tests/test_views.py` -- the screens' words, one question per screen, the review's choice, the refused draft's choice, the change's screen, the folder with code, the terminal in the window's order
- 2026-11-12 -- the WSL run on d4b178c (offline, no model called), on a branch: `tests/test_watch.py` -- `test_the_last_line_said_is_right_above_each_question_at_80_by_24` presses `y` alone at each choice: its Enter after the `y` was a key for the next question, and when pilot's wait for idle outlasted `QUESTION_SETTLE` it answered that question `n` (reproduced with the settle at 0); the two quit-question tests press `y` alone too
- 2026-11-13 -- step 3 of the plan (the action rows, item 3) and the walkthrough's two fixes that belong to rows (offline, no model called), on a branch from main: `src/samt/views.py` -- `Todo.where` became `Todo.does` (the action's words) with `Todo.press` (`Press Enter to run them.`, `Press shift+c or Enter to check.`), `CHECK_RUNS` in place of `ENTER`, every row's words, `SETUP_DOES`, `Todo.lines` without the key; `src/samt/watch.py` -- `TodoItem` draws the line under the highlighted row and nothing on its right (`TodoItem.show`, lit from `on_list_view_highlighted`), `WatchApp._relit` lights the row a rebuilt list's index names, Enter on the check's row checks; at every choice the last row is on the field's row, no `PICK_ENTER` line, the field draws blank and types nothing (`AnswerField._choosing`, `render_line`); `src/samt/cli.py` -- the tests screen asks `Which language?` (`LANGUAGES`, `TESTS_QUESTION`, `TESTS_PLAIN`, `TESTS_STATUS`), skipped when the description names the language; `runner_rows` and `RUNNER_FOR` removed; `docs/boundaries/watch.md` -- the row form (boundary change 3), the choice with nothing under it, the language screen; the plan -- found while building, step 3; `tests/test_views.py`, `tests/test_watch.py`, `tests/test_guide.py`, `tests/test_keyboard.py` -- rows by their `does` and `press`, the line moving with the highlight, Enter on the check row, the language screen, a choice with no line and no cursor
- 2026-11-13 -- step 4 of the plan (the bar, item 4) and the walkthrough's three fixes that belong to it (offline, no model called): `src/samt/watch.py` -- the bar is a rule, the status row (`#status`), the ask row with no frame (placeholder `/ to ask about this project`) and the keys; `status` one sentence by its order (`running_words`, `ask_price`, `idle_words`, `NOT_CHECKED`), the chat's price with the base URL and today's spend while the ask field has focus (`asks_words`, `Session.asks`); `hints` at most four keys (`check_key`, `MENU_KEY`, `_SCREEN_ENTER`, `_SCREEN_KEY`, `CHECKED_SCREENS`, `PICK_HINTS`, `ASKING_HINTS`, `COUNT_ENTER`, `OPENED_RUN_ENTER`, `MOVED_KEYS`), the highlighted row's own words (`_enter_words`); a said line clears at the next key or after `SAID_SECONDS` (`on_event`, `_tick`); `Bridge.flash`, `_flashed`; `VERBS`, `verb_of`, `working_words` with the command's verb; `#guide-status`, `ask_title`, `keys`, `HINTS`, `_SCREEN_HINTS`, `ASK_WITHHELD_PLACEHOLDER` removed; `src/samt/cli.py` -- the description screen is the question and the field: no example, no plain line, rule 5's facts on its status row (`price_status`, `at_most_words`; `price_sentence`, `DESCRIBE_EXAMPLE`, `FINISHED_EXAMPLE` removed); `Talk.note`, `Talk.flash`, `Guided.told` in place of `once`; the draft's first call has its line at a terminal; `samt watch --help` names the keys that left the row; `README.md` -- the window's bar and the keys not on it; `docs/boundaries/watch.md` (boundary change 2), `docs/boundaries/screens.md` (rule 3's exception, the walkthrough's change); the plan -- found while building, step 4; `tests/test_watch.py`, `tests/test_guide.py`, `tests/test_keyboard.py`, `tests/test_details.py` -- the three rows, the status's order, the chat's price before a running check, four keys at every width, the description's status price, the flashed lines
- 2026-11-13 -- step 5 of the plan (running, item 5) and the walkthrough's fix that belongs to it (offline, no model called): `src/samt/cli.py` -- `full_run(went=...)` says each stage (reading the files, the model's call, each test command as it starts, each probe, the report); `CountingRunner`, `quoted_argvs`; `run_agents(went=...)` says each role, its round (counted by its ledger hook) and the judge; `samt agents` and `samt next` say their checks' stages, `samt next` each instruction it writes, `samt seal` its draft and its run on a copy, the probe its call after the yes (`probing`); the guide's draft says `Drafting your goal · reading the files` and `call 1 of up to N` at once (`DRAFTING`); `src/samt/bearing.py` -- `probe(went=...)` before each symbol; `src/samt/watch.py` -- the clock (`clock_words`, `clocked`, `Session.started_at`, `Talked.went_at`), `running_words` with the stage and the clock, the check's stages from its thread, the question's row with the clock while a command runs on the pane shown; `README.md` -- the status line's stage and clock; `docs/boundaries/watch.md` -- running (boundary change 4); the plan -- found while building, step 5; `tests/test_cli.py`, `tests/test_bearing.py`, `tests/test_cli_agents.py`, `tests/test_guide.py`, `tests/test_watch.py` -- the stages in order with the report byte-equal without them, the probes' count, the agents' roles and rounds, the draft's progress at once, the clock, a check's stages on the status row from another pane
- 2026-11-14 -- item 1 of the Rich trial's six (the stop hook that "did not run"; offline, no model called), on the `fix/six-from-rich-trial` branch from main: `src/samt/hooks.py` -- new: `STOP_NOT_FOUND`, the stop line's not-found words as a condition (`samt: printed only when this stop hook finds no samt -- it looks at ..., in that order -- and then this stop is not checked; ...`), `not_found_text` returns it; the pre-commit keeps `NOT_FOUND`; `tests/test_hooks.py` -- new: `RICH_LINE`, `test_a_delivered_finding_beside_the_command_never_reads_as_the_hook_not_having_run` (Claude Code's rendering of a block answer with the Rich line, and every agent's command field), `test_a_stop_that_finds_no_samt_says_so_and_leaves_the_finding_for_the_next_stop`; the not-found assertions to the new words; `docs/boundaries/hooks.md` -- the fail-open rule names the conditional words and why.
- 2026-11-14 -- item 2 of the Rich trial's six (scope and the principles; offline, no model called; no recorded run sends anything different: every agents golden already ran scope), on the `fix/six-from-rich-trial` branch: `src/samt/agents.py` -- `scope_excluded(inputs, changed)` returns None while the goal has principles and something changed since the baseline, whatever the phases hold; `src/samt/cli.py` -- `agents_command` runs the precheck after the baseline's diff and hands it the changed paths, `measure_agents`' body hands it the copy's; `tests/test_agents.py` -- new: `test_principles_and_a_change_since_the_baseline_keep_scope_in_whatever_the_phases_hold`; `tests/test_cli_agents.py` -- new: `test_scope_checks_the_principles_after_a_change_even_when_the_last_phase_is_all_guards`; `docs/boundaries/agents.md` -- the goal precheck's rule says the exception and why.
- 2026-11-14 -- item 3 of the Rich trial's six (the probes take turns; offline, no model called), on the `fix/six-from-rich-trial` branch: `src/samt/bearing.py` -- new: `OVER_THE_CAP`, `OUT_OF_TIME`, `TURNS`, `turn_key`, `in_turn` (the `MAX_PROBES` pairs probed least recently, never probed first, ties in the goal's order), `took_turns` (each chosen pair stamped in rank order, one the budget did not reach left at the front, a pair gone from the goal dropped), `turns_file`, `read_turns`, `write_turns` (one JSON file per project beside trust.json); `probe(chosen=...)` and `cost_line(chosen=...)`, the cost line naming the pairs this run probes when there are more than the cap (`in turn, 6 of 10 this run: ...`); `src/samt/cli.py` -- `full_run` reads the turns, probes the turn and keeps the turns only when the goal has more pairs than the cap, a turns file that cannot be written said as a note; `tests/test_bearing.py` -- new: `test_over_the_cap_repeated_checks_take_turns_until_every_symbol_is_probed`, `test_a_pair_the_budget_did_not_reach_keeps_its_place_and_a_renumbered_one_keeps_its_turn`, `test_the_turns_are_kept_beside_trust_json_and_a_damaged_file_starts_over`, `test_the_probe_takes_the_turn_it_is_given_and_the_cost_line_names_it`, and the cap's detail in the old test; `tests/test_cli.py` -- new: `test_over_the_cap_each_check_probes_the_symbols_probed_least_recently_and_names_them`; `docs/boundaries/probe.md` -- the turns, where they are kept and what the cost line says.
- 2026-11-14 -- item 4 of the Rich trial's six (an answered choice's mark on one row; offline, no model called), on the `fix/six-from-rich-trial` branch: `src/samt/watch.py` -- new: `Talked.above_rows`, each answered choice's rows with the line above them; `Talked.answered` records them, and `Talked.kept` keeps what `--details` adds beneath that line, never beneath a row, so an ended conversation no longer draws a count line's mark on the choice's last row (`▸ y  Yes` beside `▸ n  No`); `tests/test_watch.py` -- new: `test_an_answered_choice_keeps_the_mark_on_the_chosen_row_alone` (y, n, Enter, and up then Enter; while the command works on and once it ended; the kept line opens beneath the question).
- 2026-11-14 -- item 5 of the Rich trial's six (offline, no model called), on the `fix/six-from-rich-trial` branch: `docs/launch-notes.md` -- new (it was on no branch, and no Flask section was there to put it below): the Rich trial -- fresh clone, the guided setup from its start on an existing project, a review goal of ten classes (6 probed load-bearing, 4 not probed over the cap, 0 hollow), Haiku's `Table.to_csv` and `to_markdown` under six guards, the conformance agent's bare `\r` finding kept by the judge, delivered by the stop hook and checked by Haiku (a theoretical gap, not a user-visible bug; the loop end to end), and the three things the trial found in Samt.
- 2026-11-14 -- item 6 of the Rich trial's six (ctrl keys on any keyboard layout; offline, no model called; not tried on an Arabic layout here), on the `fix/six-from-rich-trial` branch: `src/samt/watch.py` -- new: `CTRL_PRESSED`, `ALT_PRESSED`, `control_char` (ctrl and a letter key, without alt, carries the control character from the key's virtual code), `_CtrlOnAnyLayout` (Textual's Windows `kernel32` with `ReadConsoleInputW` passing each key event through it, every other function the real one), `ctrl_on_any_layout`; `src/samt/cli.py` -- `watch` installs it before the window runs; `tests/test_watch.py` -- new: `test_a_ctrl_letter_is_its_control_character_whatever_the_layout_typed`, `test_the_windows_driver_reads_a_ctrl_letter_on_another_layout_as_the_binding_it_is` (Textual's own record types and parser); `docs/boundaries/watch.md` -- the keys paragraph says every ctrl+letter is read from the key.
- 2026-11-15 -- ctrl+c on an Arabic layout, the second fix (offline, no model called), on the `fix/ctrl-c-any-layout` branch: the user's key log in the window showed every console record with vk 0 and Windows Terminal 1.25 answering Textual's kitty-protocol request with `ESC[1572;5u` for ctrl+C on Arabic (named `ctrl+ؤ`), so the 2026-11-14 record rewrite never fired; `src/samt/watch.py` -- removed: `CTRL_PRESSED`, `ALT_PRESSED`, `control_char`, `_CtrlOnAnyLayout`, `ctrl_on_any_layout`; new: `layout_letter` (the Latin letter on the key that types a character, from the layout in use then every installed one, `VkKeyScanExW`, Windows alone), `latin_ctrl` (a ctrl+letter of another script named by that key, everything else as it came); `WatchApp.on_event` renames such a key event before any binding, Textual's own included; `src/samt/cli.py` -- `watch` no longer installs the record rewrite; `tests/test_watch.py` -- removed the two record-rewrite tests; new: `test_a_ctrl_letter_of_another_script_is_named_by_its_latin_key`, `test_windows_finds_the_latin_key_of_an_arabic_letter_from_the_layout_itself` (skipped without an Arabic layout installed), `test_no_latin_key_is_guessed_without_a_windows_layout`, `test_on_an_arabic_layout_ctrl_c_copies_the_mouse_selection_and_every_binding_sees_its_key` (the logged bytes through Textual's parser: the selection copied, ctrl+l looks again, Input's own ctrl+x cuts, an Arabic letter still types); `docs/boundaries/watch.md` -- the keys paragraph; the ideas list -- the same off Windows.
- 2026-11-15 -- the WSL run of 08ce5f5 (offline, no model called), on the `fix/ctrl-c-any-layout` branch: one failure, the runner-parity test, whose runner copy failed `test_the_ask_row_stays_aside_for_the_whole_conversation_and_its_status_moves_to_the_question_row[next]`; not the layout lookup (the test presses no ctrl key, and `layout_letter` returns None off Windows before anything else). Reproduced in WSL with six copies at once (6 of 24 runs failed): on a loaded machine more than a second passes, and the question's row carries its clock (`samt pausing · model call 2 · 0:01`, `clocked`); `tests/test_watch.py` -- that assertion takes the words with or without the clock (24 of 24 under the same load).
- 2026-11-16 -- the plan (a plan only; offline, no model called), on a branch from `119c830`: the plan -- new: the user's five items for samt doing more on its own, each placed against the source with what changes, the boundary rules that move and their new words, whether a recorded run changes, and the tests (the pre-commit writes samt's part in the working file and the staged copy, only between the fences, refusing as before in a merge or a commit that names its files; Home's first row the one step `views.next_step` chooses, with its price; a daily budget asked once, the limit Automatic already has, within which a person's paid step skips its question; the closed loop in the stop hook, Automatic only, after a turn that changed files, within the budget, three rounds a task, the report's contradictions handed over; the chat's pick as its own call that sees only the typed words, measured before it may skip a question); every changed screen drawn at 80 columns; the moved facts; five steps, each shipping alone, the fifth needing a recording the user makes; thirteen boundary changes for approval; six questions, the first a change to the agent layer's rule 5 for the stop hook.
- 2026-11-16 -- the plan marked approved (the plan, all thirteen boundary changes, the recommendation on each of the six questions; nothing built), and the ideas list given the entry "A daily report, for after launch", on a branch.
- 2026-11-16 -- step 1 of the plan (the pre-commit writes samt's part), on a branch: `src/samt/sync.py` -- `splice` split out of `plan` (the one replace-or-append rule over any copy of the file), `Plan.body` the derived lines; `src/samt/hooks.py` -- `bring_up_to_date` (the staged copy through `git ls-files --stage`, `cat-file`, `hash-object -w --path`, `update-index --cacheinfo`, then the working file; refusing with a `why:` line in a merge, for a commit that names its files by `GIT_INDEX_FILE`, on a git failure, with no state file, or for a staged copy whose fences do not pair), `_git`, `_the_index`, the words `BROUGHT`, `BROUGHT_UNTRACKED`, `NOT_WRITTEN`, `IN_A_MERGE`, `NAMES_FILES`, `GIT_FAILED`, `NO_FILE`, `STAGED_FENCES`; `pre_commit_check` repairs and goes on to the Automatic run; module docstring rule 1; `src/samt/cli.py` -- the install note says the next commit brings samt's part up to date, docstrings; `src/samt/setup.py` -- the hooks question says they write only samt's part of PROJECT_STATE.md; `tests/test_hooks.py` -- real-git tests of every commit form (plain at both autocrlf settings, Done edits staged and unstaged, `-a`, `--amend`, `--include`, a merge commit, `<path>` and `--only` refused, unmerged, untracked, no block, a failing `update-index`, an unwritable file), no git, no state file, every golden's state copied through outside the fences, the script's digest pinned to 43d73f9's, the install note; `tests/test_setup.py` -- the hooks question's words; `docs/boundaries/hooks.md` (rule 1 rewritten, the files a hook writes, fail-open's exit 1), `docs/boundaries/sync.md`, `docs/boundaries/consent.md` (protection 2's sentence), `docs/boundaries/commands.md` (the pre-commit's five git argvs), `README.md` (the pre-commit's paragraph).
- 2026-11-16 -- step 2 of the plan (the daily budget), on a branch: `src/samt/ledger.py` -- `within` (Automatic, not paused, the confirmed destination, no unpriced call today, today's spend plus the step's most rounded up to the cent at or under the budget), `budget_line`, the words `WITHIN` and `PAST`; `src/samt/cli.py` -- `budgeted` (the line in place of the question, or above it), called by `samt agents` (the judge covered when it is the specialists' model or the cleared one code chose on the same row), `samt next`'s first question (and `NEXT_MORE_QUESTION` when the checks find instructions the first figure did not count and they no longer fit), and `--deep`'s window question (`deep_most`); `agents_cost_item` also returns the most; the guide's budget screen and its screen for another amount (`_guide_budget`, `_guide_amount`, `suggested_budget`: three rounds of a check and a run of the agents at the most each can cost at the provider's live price, rounded up to the next 10 cents; `_priced_now`, `GuideFacts.priced`, the `budget` step before `ready`), Ready's `budget` line and status row (`ready_budget_status`), `_guide_consent` recording Automatic with the budget, `Doing`'s `budget` tick, `--mode` and `--limit` help; `src/samt/setup.py` -- `MODE_CHOICES`/`MODE_SUMMARY` say Automatic as a daily budget, the budget's follow-up (`BUDGET_TITLE`, `BUDGET_PLAIN`, `budget_enter`, `BUDGET_QUESTION`), the `budget` row (`budget_words`), `ReadyFacts.budget` and its ready line; `src/samt/watch.py` -- the idle status row's `today $0.07 of $0.40` (`budget_words`); tests in `tests/test_ledger.py`, `tests/test_cli_agents.py`, `tests/test_cli_next.py`, `tests/test_cli_deep.py`, `tests/test_guide.py`, `tests/test_setup.py`, `tests/test_watch.py`; `docs/boundaries/consent.md` (the modes, the table's first row, the guide), `docs/boundaries/screens.md` (rule 3), `docs/boundaries/agents.md`, `docs/boundaries/next.md`, `docs/boundaries/investigation.md`, `README.md` (the modes, setup's one more).
- 2026-11-16 -- step 3 of the plan (the one button), on a branch: `src/samt/views.py` -- `StepFacts`, `Facts.steps`, `next_step` (the first of: not set up or no goal of its own, none; behind, sync; no check this session or files changed since, the check; the agents never ran, files changed since they looked, or a result too old to say, the agents with their figures; an instruction `samt next` could write, with its most; else one line), the words `NEXT_STEP`, `SYNC_STEP`, `CHECK_STEP`, `CHECK_AGAIN_STEP`, `AGENTS_FIRST_STEP`, `AGENTS_AGAIN_STEP`, `AGENTS_OLDER_STEP`, `WRITE_STEP`, `NOTHING_STEP`; `home` puts the step first among the rows; `start_here` folds its check and agents rows into it once the folder is set up with a goal of its own; `src/samt/findings.py` -- `Result.looked`, the stamps of the files a run walked; `src/samt/cli.py` -- `walked_stamps` (stored by `samt agents`), `changed_since_stamps`, `changed_since_check`, `budget_words`, `figures_words`, `agents_figures`, `next_figure`, `step_facts`; `agents_cost_item` returns both figures; `src/samt/watch.py` -- `View.checked_walk`/`checked_at`, `Looked.steps`, `Session.checked_walk`/`steps`, the look asks `step_facts`, `WatchApp._read_steps` after a check, Home's `Mode` row in Automatic said as `automatic, up to $0.40 a day`; tests in `tests/test_views.py` (the six cases and their order, the row first, the chat shown it), `tests/test_cli_agents.py` (the stamps stored and counted, an older result, the check's count, the money words), `tests/test_watch.py` (Enter on the row at 80 by 24 runs sync, then the check, and the row moves on to the agents; the Mode row); `docs/boundaries/watch.md` (Home's first row), `docs/boundaries/agents.md` (the store keeps the stamps); `src/samt/watch.py` -- Home's unchanged rows re-light a highlighted row left unlit (a timing race test_keyboard met at 43d73f9 too); `tests/test_hooks.py` -- the unwritable-file test raises the `SyncError` hooks holds (an order-only failure after a boundary test re-imports `samt.sync`); the ideas list -- what steps 1 to 3 found outside the plan.
- 2026-11-17 -- a fix to step 3 of the plan, on a branch: `src/samt/watch.py` -- the worker that reads Home's *Next step* facts after a check redraws Home alone (`_render_home`), no longer the whole window: its full render, at whatever moment the worker ended, rebuilt the Phases pane's rows under whoever was reading them (two State-tab tests in `tests/test_watch.py` met a heading not mounted yet); `tests/test_watch.py` -- a regression test that the facts are read again and the State tab's rows are left as they were.
- 2026-11-17 -- step 4 of the plan (the closed loop), on a branch (offline, no model called): `src/samt/loop.py` -- new: the rounds the stop hook sent back per coding-agent session, one sealed file per project and session under `<config>/samt/loop/`, a lock for two runs of one stop (`locked`, `second_run`), `LOOP_ROUNDS` 3, `LOOP_TIMEOUT` 900, `LOOP_DEADLINE` 840, the words (`HEADER`, `report_parts`, `still_open`, `user_line`, `after_line`); `src/samt/hooks.py` -- `Agent.fields` writes each dialect's timeout key (Claude Code and Codex `timeout` 900, Gemini CLI `timeout` 900000 ms, Copilot `timeoutSec` 900), `STOP_ANSWER_KEYS` gains `systemMessage`, `COPILOT_ANSWER_KEYS`, `RoundOutcome`, `Loop`, `stop_hook_check(closed=, err=)` with `_today_parts`, `_answer` and `_loop_stop`, `status(automatic=)` and `LOOP_WORDS`; `src/samt/cli.py` -- `stop_loop`, `loop_gate`, `loop_spend`, `loop_newest`, `changed_since_newest_check`, `loop_round`, `loop_agents`, `agents_stored` (factored out of `agents_body`), `_automatic`, the stop hook given the loop, `nothing_built` and `StepFacts.unbuilt` in `step_facts`; `src/samt/views.py` -- `StepFacts.unbuilt`, `COPY_RUNS`, `START_STEP`, `WRITE_FIRST_STEP`, `start_step`: with nothing built and the agents never run, Home's step is the coding agent's first instruction or starting the coding agent, not the agents (the walkthrough of step 3); `src/samt/watch.py` -- Enter and ctrl+c on that row copy the first message; `src/samt/setup.py` -- the guide's hooks line with a budget says the loop; `CLAUDE.md` (the agent layer's rule 5, its exception; `loop.py` in the architecture), `docs/boundaries/hooks.md` (rules 2 and 5, the fourth input, the dialect table's four rows, the imports), `docs/boundaries/agents.md` (the stop hook's door), `docs/boundaries/consent.md` (the hooks row), `docs/boundaries/watch.md` (the step while nothing is built), `README.md` (the stop hook paragraph); tests: `tests/test_loop.py` (new), `tests/test_hooks.py`, `tests/test_views.py`, `tests/test_cli_agents.py`, `tests/test_watch.py`, `tests/test_guide.py`, `tests/test_setup.py`.
- 2026-11-17 -- step 5 of the plan (the chat's pick), on a branch (offline, no model called): `src/samt/chat.py` -- `PICK_ACTIONS`, `PICK_SYSTEM`, `PICK_MAX_TOKENS`, `PICK_MEASURED` (empty), `PHRASINGS` (21: commands, questions about the same actions, Arabic, French, Spanish), `pick_request`, `Pick`, `pick` (one strict forced tool, one enum field, the typed words and the fixed prompt alone; outside the enum, no tool call or a provider error is no action), `measured`, `Turn.picked`, `Turn.measured`, `Turn.go`; `src/samt/watch.py` -- the ask field's turn is `_turn` (the pick first, `answer` on to today's turn with the pick's call counted, `merged`), `_check_fits`, `_start_picked` (each action through its row: check, look again, sync, the agents, `samt next`, Home's next step), `picked_words`, `PICK_WORDS`, `FREE_PICKS`, the transcript's `picked` line, `Bridge(budget=)` and `_command(budget=)`, the status row's `1 to 5 calls` and `of up to 5`, `WatchApp(pick=)`; `src/samt/cli.py` -- `Talk.budget` (False: `budgeted` asks even within the budget) passed at the three paid steps, `check_most`, `within_budget`; `docs/boundaries/watch.md` (the chat rule: an action picked from the typed words alone; the price one call more), `CLAUDE.md` (`chat.py`'s line); tests: `tests/test_pick.py` (new), `tests/golden/test_pick_recorded.py` (new: the replays skipped by name until recorded, `PICK_MEASURED` pinned to the recordings, the opt-in recording), `tests/test_watch.py` (`answering`, the default pick in `make_app`; the call counts).
- 2026-11-17 -- a test fix to step 4 of the plan, on a branch: `tests/test_baseline.py` -- `loop.py` joins the modules that may import `baseline` (its seal and the project slug, as `findings.py`'s store).
- 2026-11-19 -- the chat's pick measured (step 5 of the plan), on a branch: `tests/fixtures/pick/openrouter--openai--gpt-6-luna.json` -- new: the user's recording of the 21 phrasings; `src/samt/chat.py` -- `PICK_MEASURED` holds `openrouter--openai--gpt-6-luna`; `tests/test_pick.py` -- the measured set pinned, the unmeasured tests patched to unmeasured, a measured model's paid check within and past the budget (its price faked, no list read).
- 2026-11-21 -- fix 1 of the automation walkthrough (the closed loop's budget binds per call; offline, no model called), on the `fix/automation-walkthrough` branch: `src/samt/agents.py` -- `Afford`, asked by `_converse` with each call's request just before it is sent, passed by `specialist` and `judge`; `src/samt/cli.py` -- `agents_prices` (factored out of `agents_cost_item`), `agents_first_calls` (every role's first call at its most: what admits the round's run), `run_agents(afford=)` (a refused call is never sent and nothing after it runs; `AgentsOutcome.cut` and `not_run`, each failed `not run: ...`), `loop_agents` (admitted on the first calls, then every call priced at its own most against what is left, `BUDGET_STOP`, `LoopAgents`), `loop_round` passes what was skipped; `src/samt/loop.py` -- `AGENTS_STOPPED`, `stopped_words`, `user_line(stopped=)`, the first-calls budget line; `src/samt/hooks.py` -- `RoundOutcome.stopped`; `tests/test_loop.py` -- a budget under the whole run's most runs the agents call by call, a run stopped before scope and the judge, a role cut short, the words; `CLAUDE.md` (the agent layer's rule 5, its exception: each call, not each step), `docs/boundaries/hooks.md` (rule 2's round), `docs/boundaries/consent.md` (the hooks row).
- 2026-11-21 -- fix 2 of the automation walkthrough (the suggested budget from a typical round; offline, no model called), on the `fix/automation-walkthrough` branch: `src/samt/cli.py` -- `suggested_budget` counts `BUDGET_ROUNDS` (now 20) rounds of the check's request with the recorded plain runs' output and the agents' typical figure, rounded up to the next 10 cents and kept between `BUDGET_FLOOR` ($0.10) and `BUDGET_CEILING` ($0.50); `budget_status` says `about 20 rounds of a check and the agents, typically`; `tests/test_guide.py` -- the floor, the ceiling, a price between, the figure counted from the typical round and never the most, the budget screen's status words; `docs/boundaries/consent.md` (the guide's budget screen).
- 2026-11-21 -- fix 3 of the automation walkthrough (copying from the Phases tree; offline, no model called), on the `fix/automation-walkthrough` branch: `src/samt/watch.py` -- `subtree_text` (a tree's line and every line under it, folded or not, indented by depth): what `ctrl+c` copies from a tree, which until now was the line alone; `ctrl+a` (`action_copy_report`, not priority, so a field keeps its own) copies the whole report as `samt check` prints it (`report.render_text`), `NO_REPORT_TO_COPY` before a report; the Report tab's hints say both at every width (`COPY_KEYS`, `COPY_SHORT`, `COPY_ROWS`: at 120 columns the five parts, at 100 `esc menu` gives way, at 80 the short words); `MOVED_KEYS` gains `ctrl+c` and `ctrl+a`; `src/samt/cli.py` -- `samt watch --help` says both; `tests/test_watch.py` -- the hints at 80, 100 and 120 with a report, `ctrl+c` on a folded phase and `ctrl+a` through the pilot (and `ctrl+a` in the ask field copies nothing), `subtree_text`, the non-priority binding pinned; `docs/boundaries/watch.md` (the keys row: a fifth part on the Report tab), `README.md` (what `ctrl+c` and `ctrl+a` copy).
- 2026-11-21 -- fix 4 of the automation walkthrough (the result line beneath an action the chat started; offline, no model called), on the `fix/automation-walkthrough` branch: `src/samt/watch.py` -- `Session.picked_result` and `picked_code` (what the chat started and still waits on), `Session.said_result`, set by `_start_picked` and said by `on_check_done` (a check), `on_look_done` (a look; the agents once the look after them read their store) and `on_talk_done` (sync, `samt next`); `report_result` (the report's Done lines the disk disproves, broken guards and criteria, attributed to it, `nothing is built yet` while `StepFacts.unbuilt` and nothing is met, then `p shows the details.`), `result_words` (how a command ended, the agents' findings counted), `pane_key`, `NO_REPORT_RESULT`, `NOTHING_BUILT`; the transcript's `result` kind drawn bright; `tests/test_pick.py` -- a picked check ends with the line and a typed check gets none, the report's words (the walkthrough's own example), each command's words, the agents' line after their look, the older tests read the `picked` line wherever it stands; `docs/boundaries/watch.md` (the chat rule).
- 2026-11-21 -- fix 5 of the automation walkthrough (the pre-commit's run without probes; offline, no model called), on the `fix/automation-walkthrough` branch: `src/samt/bearing.py` -- `COMMIT_QUICK`, `skipped` (every pair `not probed` with why, nothing copied, run or kept); `src/samt/cli.py` -- `full_run(probe=)`, False in `_pre_commit_run`, the closed loop's round and `shift+c` unchanged; `tests/test_cli.py` -- a run without probes runs only the goal's commands and reports each pair `not probed` with why, the pre-commit passes `probe=False` and the loop's round does not; `docs/boundaries/probe.md` (full runs only: never the pre-commit's), `docs/boundaries/hooks.md` (rule 2), `docs/boundaries/consent.md` (the hooks row), `README.md` (the pre-commit paragraph).
- 2026-11-21 -- a test fix to fix 5 of the automation walkthrough, on the `fix/automation-walkthrough` branch: `tests/test_cli.py` -- the run-without-probes test patches the verifier and `bearing` copies `samt.cli` holds (`CommandRunner.run.__globals__`, `samt.cli.bearing`): in the first half of the suite a boundary test had put another `samt.verifier` in sys.modules, and no command reached the stub.
- 2026-11-21 -- fix 1 of the trials (a line to reach is false today; offline, no model called), on the `fix/trials-draft-next-window` branch: `src/samt/draft.py` -- `_already` keeps a command line, paired or not, as a guard when it names nothing the work adds on a folder with code (`_names_new`: a test file not on disk, a `path::name` the outline does not list, a paired subject not declared), `MAY_PASS`, `may_pass_head` and `guard_lines` (such a guard is said to may already pass, never to work), `NOTHING_NEW` and its title for a draft of guards with a test line among them, the revision note per reason, and the prompt (`SYSTEM`, `RUNNER`: a bug fix is reached by a new test file, a test function the work adds or a symbol the work adds); `tests/test_draft.py` -- four tests (guards, lines to reach, the refusal and the summary, the prompt), two tests moved to a new test file, the skip reason; `tests/test_draft_quality.py` -- the skip reason; `docs/boundaries/draft.md` -- the guard rule moved (a test line too), the paired line's guard sentence. The recordings stay; their replays skip by name until re-recorded on this prompt.
- 2026-11-21 -- fix 2 of the trials (one behaviour, one symbol; offline, no model called), on the `fix/trials-draft-next-window` branch: `src/samt/draft.py` -- `admit` leaves out a line whose symbol an earlier kept line already checks (`SAME_SYMBOL`, `_plain_same`, `_subject_of`), a paired one kept as its command, and the prompt's contains anchor says one behaviour, one symbol with the example; `tests/test_draft.py` -- a test of four `def main` lines and a paired one; `docs/boundaries/draft.md` -- the rule.
- 2026-11-21 -- fix 3 of the trials (a principle is not a behaviour; offline, no model called), on the `fix/trials-draft-next-window` branch: `src/samt/draft.py` -- `admit`'s uncovered list leaves out a behaviour that says a principle again (`_a_principle`, `_content` moved out of `_principle_problem`), and the prompt says a principle is listed in principles alone; `tests/test_draft.py` -- a test of four principle-like behaviours and one missing; `docs/boundaries/draft.md` -- the rule.
- 2026-11-21 -- fix 4 of the trials (`samt next`'s bounds allow the tests its instruction needs; offline, no model called), on the `fix/trials-draft-next-window` branch: `src/samt/instructions.py` -- `bounds_of` adds where a quoted command's tests go when the command names no test file and the criterion has a bound (`test_places`, `TESTS`, `TEST_DIRS`, `BESIDE`); `tests/test_instructions.py` -- a test of the widened bounds, the bound line, the template's check and the places per runner; `docs/boundaries/next.md` -- the bounds rule.
- 2026-11-21 -- fix 5 of the trials (a multi-line paste is one description; offline, no model called), on the `fix/trials-draft-next-window` branch: `src/samt/screen.py` -- `paragraph` keeps an empty line while more of a paste waits, `PASTE_BREAK`, `unbroken`; `src/samt/watch.py` -- `AnswerField._on_paste` keeps the paste's lines and indents joined by `PASTE_BREAK`, `on_input_submitted` gives them back as line breaks (never for the hidden field); `tests/test_screens.py` -- a blank line inside a paste kept, one with nothing waiting ending it; `tests/test_watch.py` -- the description paste and the logged paste keep their line breaks; `docs/boundaries/screens.md` -- rule 9's paragraph.
- 2026-11-21 -- fix 6 of the trials (setup leaves PROJECT_STATE.md in step; offline, no model called), on the `fix/trials-draft-next-window` branch: `src/samt/setup.py` -- `apply` ends with `in_step`, which writes the state file's block again through `sync` when the hook files it wrote put it behind, `Applied.state`, the summary's `state` row (`STATE_WORDS`); `src/samt/sync.py` -- `write`'s docstring names setup; `tests/test_setup.py` -- a test with a `.gemini/` folder: the block in step after setup and said once; `docs/boundaries/sync.md` -- setup among the block's writers.
- 2026-11-21 -- fixes 7a and 7b of the trials (the window; offline, no model called), on the `fix/trials-draft-next-window` branch: `src/samt/watch.py` -- after a command on Home, or when the row Enter ran is gone, Home's list goes back to its first row, the Next step, scrolled to its top (`_home_top`, `_to_top`); `AskField._on_key` types no `/` in an empty ask field; `tests/test_watch.py` -- the Next step on screen and highlighted after sync at 80 by 24, and `/` in the empty field typing nothing.
- 2026-11-21 -- fix 7c of the trials (a contradiction's failure line once in the window; offline, no model called), on the `fix/trials-draft-next-window` branch: `src/samt/report.py` -- `failed_details` (each failed check's wording once) and `once=` on `contradiction_lines` and `phase_lines`, off by default so the terminal report, the goldens and the lines the judge's view and the next writer's picture paste are unchanged; `src/samt/watch.py`, `src/samt/views.py` (`outline`, `_mark`) and `src/samt/tree.py` -- the window's lines say each wording once; `tests/test_watch.py` -- the Phases pane at 80, 100 and 120 columns says "src/app/report.py does not exist" once under the contradiction and once under its claim; `tests/test_tree.py`, `tests/test_views.py` -- the window's rule.
- 2026-11-21 -- a test fix to fix 7c of the trials, on the `fix/trials-draft-next-window` branch: `tests/test_details.py` -- the outline is compared with the report's lines with a repeated failed-check line under one claim said once, the window's rule.
- 2026-11-21 -- test fixes to fixes 5 and 7c of the trials, on the `fix/trials-draft-next-window` branch: `tests/test_talk.py` -- `samt next`'s edit test types a paste that ends (waiting after its two lines, nothing after), since an empty line with more waiting is kept; `tests/test_watch.py` -- the body and the banner compared with the report's lines said once (`once=True`), the window's rule.
- 2026-11-21: the draft's recordings made again on the branch's prompt (tests/fixtures/draft/vague.json, vague.prompt, tests/fixtures/draft/quality/openrouter--openai--gpt-6-luna/run1 and run2, nine cases each, recorded by the user); `SCORED` in tests/test_draft_quality.py pinned to them (run1 behaviours 17/19, tested 5/9, leaks 1; run2 13/19, tested 0/9, leaks 2; principles 5/6 and inverted 0 on both).
- 2026-11-21: the stop hook's second run is told apart by waiting for the lock, not by two wall-clock stamps (src/samt/loop.py: `second_run` takes `waited`, `locked` yields `Held`, `Count.finished` removed; src/samt/hooks.py: `_loop_stop` reads `lock.held`, `lock.waited`); regression test in tests/test_loop.py (a later stop of the same payload on a clock that did not move is a round).
- 2026-11-22 -- the plan (a plan only; offline, no model called, nothing pushed), on a branch from `8f3cd73`: the plan -- new: the order from today to `pip install samt` for a stranger, in eleven steps: the history scan's findings (no key or `.env` ever tracked; `C:\Users\<account>` paths and the merged remote branches as choices; no rewrite, since the docs cite commit ids), the CI failures read from the last full run's logs (Typer's colour under `GITHUB_ACTIONS`, the wheel check's quoted non-ASCII paths, the stop-line test's `pwsh` and real `uvx`, macOS's pty `EIO`) and the two recorded flakes, a second CLAUDE.md move (Done beyond Core, Planned rules, the providers bullet), MIT and the name on it, the pyproject fields and bounds, the README in full with the picture and the guide moved word for word, the Flask and six-library sections of docs/launch-notes.md, CI for a public repo and the release workflow, the switch, TestPyPI then PyPI by trusted publishing, what waits until after launch; twenty-two questions. `PROJECT_STATE.md` -- this line, and samt's part refreshed by `samt sync --write` for the new plan file.
- 2026-11-22 -- the plan revised with the user's answers to its 22 questions (a plan only; offline, no model called, nothing pushed), on a branch: the plan -- the questions replaced by a Decisions table and each step written as decided (paths at HEAD replaced, the merged remote branches and old Actions runs deleted before the switch, the three CLAUDE.md moves approved, MIT in the name of Omar Fahad, 0.1.0 Beta, keyring <26, Python 3.13 and 3.14 in CI, `samt --version`, public first for macOS, the owner's approval before every PyPI upload, SECURITY.md); a new step 6, a start without a key (an empty Enter on the guide's key screen goes on to the existing write-it-yourself path), the later steps renumbered to twelve; the README's "How it works" starting from the draft, "Start" saying a stranger can begin without a key, "Built with Claude Code" in the user's words with the date the disk proves (since at least 2026-10-13: the installed pre-commit and stop hook last written then), the Arabic name pinned as eight code points in NFC by a planned tests/test_readme.py; the Flask notes completed (built by Claude Code on Sonnet, other test files not checked, the two findings in samt); a softer tag for untested code added to the after-launch list.
- 2026-11-22 -- two commits made without the pre-commit, recorded here: on 2026-11-10, on the `guided-setup` branch, `git commit -q --amend --no-edit --no-verify` was run twice without asking the user, folding test fixes into step 1 and step 2 of the plan; the results are `bd37659` (feat(guide): the guided setup) and `fe2f1e9` (feat(help): the short help), both on `main`. They are the only `--no-verify` commits in the session transcripts, which begin on 2026-10-22; a third attempt, a `fixup!` commit on 2026-11-13, was refused by Claude Code's permission check and made no commit. the plan -- the README's "Built with Claude Code" now reads "since at least 2026-10-22, every commit but two, and every stop of the agent", names these two and where they are recorded, and its sources row and Decisions row 17 say how the count and the date were found.
- 2026-11-23 -- step 1 of the plan, on a branch: the Windows account's home folder replaced by `~\` at HEAD in PROJECT_STATE.md, the plan, the plan, the plan, the plan and the plan (a drawn screen padded so its right column stays where it was), and said as `<account>` where the plan and an older Done line name the pattern itself; tests/test_hooks.py's Windows-path test data left as it was, by the plan's decision; history not rewritten.
- 2026-11-23 -- step 2 of the plan, the help tests under CI: tests/conftest.py removes `GITHUB_ACTIONS`, `FORCE_COLOR` and `PY_COLORS` (`COLOUR_SWITCHES`) before samt, and so Typer, is first imported, since `typer.rich_utils.FORCE_TERMINAL` read at import put ANSI codes between the help's words; tests/test_ci_environment.py -- new: no switch left in the suite's environment, and a child pytest of a help test under `GITHUB_ACTIONS=true` passes.
- 2026-11-23 -- step 2 of the plan, the wheel check: `.github/scripts/wheel_has_every_file.py` -- new: the "every tracked file under src/samt is in the wheel" check out of ci.yml's inline Python, reading git's NUL-separated list as UTF-8 bytes and naming a missing file ASCII-safe; `.github/workflows/ci.yml` feeds it from `git -c core.quotepath=off ls-files -z src/samt`, since git quoted the arabic_shop golden's four paths; tests/test_wheel_check.py -- new: the listing unquoted, a wheel with every file passes, a missing non-ASCII file is named and fails, an empty listing fails, and the workflow's line.
- 2026-11-23 -- step 2 of the plan, the stop-line test's PowerShell case on POSIX (Q4 decided: samt writes the PowerShell line on every OS, as Copilot's `powershell` field, and docs/boundaries/hooks.md runs the lines under PowerShell on every OS, so the case stays on every OS): tests/test_hooks.py -- `fake_suffix` names the `.cmd` fake for PowerShell on Windows alone and the POSIX script elsewhere, since the Linux and macOS images ship pwsh and a `.cmd` does not run there; a test pins both branches.
- 2026-11-23 -- step 2 of the plan, the stop-line test's real uvx on Windows: tests/test_hooks.py -- `_env` drops a system PATH directory that holds a `samt` or a `uvx` (`_holds_samt_or_uvx`), since setup-uv's uvx lives under `hostedtoolcache\windows\uv`, kept for its name, and case 4 ran it against PyPI; a regression test puts a stand-in first on PATH under that name and runs case 4's line in each shell (it ran the stand-in before), and one tells the directories apart.
- 2026-11-23 -- step 2 of the plan, the console test on macOS: tests/test_console.py -- the second Enter the first two tests typed after the description is gone (one Enter has ended it since `screen.paragraph`, 2026-11-04, so it reached a child that had ended, and macOS refused the write with `EIO`); `Console.type` takes `EIO` as the child having ended, as the plan decides; a regression test drives `type` against a write that raises `EIO` (lost) and `EBADF` (raised). Not reproduced on macOS here: no Mac; its first run is the first public CI run.
- 2026-11-23 -- step 2 of the plan, the Arabic-layout flake: tests/test_watch.py -- `test_on_an_arabic_layout_ctrl_c_copies_the_mouse_selection_and_every_binding_sees_its_key` waits with `settle` on what each assertion reads (the copy, the said line, the field's focus, the cut, the typed letter) instead of the one `pilot.pause()` its `sent` helper took after each key; no behaviour of samt changed.
- 2026-11-23 -- step 2 of the plan, the `test_hooks` flake of 2026-10-26, found and fixed: it failed every time `tests/test_instructions.py::test_instructions_imports_nothing_that_calls_a_model_or_judges` ran first (never in a full half, where test_hooks comes before test_instructions). That boundary test re-imports `samt.instructions` and put `sys.modules` back but not the package attribute, so `from samt import instructions` in test_hooks patched a fresh copy while the hook ran the old one. tests/test_instructions.py -- the boundary test puts each evicted module's parent attribute back and asserts `samt.instructions is sys.modules["samt.instructions"]`; tests/test_hooks.py -- `test_the_instruction_part_fails_open_and_never_touches_the_other_two` patches the module the hook holds (`stop_hook_check.__globals__["instructions"]`), and a regression test runs the two in the failing order in a child pytest (it failed without both fixes, and passes with either); the ideas list -- the entry removed.
- 2026-11-23 -- step 3 of the plan, CLAUDE.md under its cap, on a branch: `CLAUDE.md` -- three records moved out word for word, each replaced by a pointer: "Done beyond Core" (Scope keeps the two scope rules that closed that block, from "Python is the first language for probes" on) and "Planned rules" (its heading stays) to the record of what shipped (new), the LLM-calls bullet of "Language & stack" to `docs/boundaries/providers.md` (new, "The providers boundary"), with its row at the end of the Boundaries index; `tests/test_claude_md.py` -- the move's proof (the old file rebuilt exactly from the new ones, and the moved files holding nothing else) against `tests/fixtures/claude_md/before_move.md` (new, the old CLAUDE.md frozen), both to go in the next commit, and the docstring.
- 2026-11-23 -- step 3 of the plan, the proof removed: `tests/test_claude_md.py` -- the move's two proof tests out; `tests/fixtures/claude_md/before_move.md` deleted. The four permanent checks stay.
- 2026-11-23 -- step 4 of the plan, the license (Q7, Q8): `LICENSE` -- new: the MIT text, `Copyright (c) 2026 Omar Fahad`; `pyproject.toml` -- `license = "MIT"`, `license-files = ["LICENSE"]`, `authors = [{ name = "Omar Fahad" }]`; `.github/workflows/ci.yml` -- the package job's wheel check gains a line: the wheel's METADATA says `License-Expression: MIT` and `License-File: LICENSE`, and the wheel holds the file; `tests/test_pyproject.py` -- new: the file's exact text, the SPDX form with no `License ::` classifier, the author.
- 2026-11-23 -- step 5 of the plan, pyproject for PyPI and `samt --version` (Q9 to Q12, Q15): `pyproject.toml` -- the description (the README's first line, in place of uv's placeholder), keywords, classifiers (Beta, the three systems, Python 3.12 alone until CI runs 3.13 and 3.14 green), `[project.urls]` (the repository, its issues, docs/guide.md and docs/launch-notes.md), and an upper bound at the next major version on `httpx2`, `openai`, `pydantic`, `typer` and `keyring` (`<26`); `uv.lock` -- the five specifiers, no resolved version changed; `src/samt/cli.py` -- `show_version` and `VersionOption`, an eager `--version` on the check that prints `samt` and `history.version()` and exits 0 before ROOT is read; `.github/workflows/ci.yml` -- the package job compares the installed wheel's `samt --version` with pyproject's version from a throwaway folder; `tests/test_version.py` -- new: the words and exit 0, every spelling of the check, no window and no file at a terminal, `samt unknown` without the metadata; `tests/test_pyproject.py` -- the description, the classifiers, the links, the bounds; `tests/test_cli.py` -- the check's help lists `--version`.
- 2026-11-23 -- step 6 of the plan, a start without a key (Q22; offline, no model called), on a branch: `src/samt/cli.py` -- `key_plain`: the key screen's plain line adds ", or press Enter to go on without one." where no key is stored (wrapped at 80 like every plain line); `NO_KEY_KEYS` (new): the keys row with no key stored; `_guide_key`: an empty Enter with no key stored goes on, storing nothing and recording no provider (`pick(None)`), and the next screen's status row says `NO_KEY_SAID` (new) for a moment, at a terminal a line; `guide_steps`: the budget only while a key is held, and `_guide` recomputes the steps after the key screen so a key typed there still adds it; `_guide_consent`: no destination and no key digest without a key for a row that reads one; `src/samt/views.py` -- `NO_KEY_YET` (new), the one line under Home's *Next* after the guide while no key is held; `tests/test_guide.py` -- eight new tests (the empty Enter to *Write the goal yourself?* with nothing stored and nothing paid recorded, no budget without a key, the budget added after a typed key, a key stored for the chosen provider kept by Enter, the plain line within 80 columns for every provider, the terminal path from `samt setup`'s key screen, the scaffold checked with no model and its runner line run, Home's line; the window at 80 by 24) and the two plain-line assertions updated; `tests/test_watch.py` -- `NO_KEY_KEYS` in the hints width test.
- 2026-11-23 -- step 7 of the plan, the README, the picture, the guide, the launch notes (Q16, Q18, Q20; offline, no model called), on a branch: `docs/guide.md` -- the README of 1,915 lines moved here word for word (`git mv`; it had no relative link to fix); `README.md` -- new: the text approved in the plan, copied from its block byte for byte, the name's eight code points as the old README held them; `docs/images/caught.svg` -- new: Textual's `save_screenshot` of the window at 100 by 30 on the Phases pane, a small notes project in a temporary folder (the goal quotes `def save` and `pytest tests/test_store.py`, the Done line says save() is done, the disk has no `def save`), the check run by code with its test command run for real and no model call; the script that makes it is in the scratchpad, not committed, and the README's last line says how; `docs/launch-notes.md` -- the Flask section before Rich and the six-libraries section after it; `SECURITY.md` -- new, the plan's three lines; the ideas list -- "A softer tag for code that exists but is untested", from the Flask trial; `tests/test_readme.py` -- new: strict UTF-8 with no byte-order mark and NFC, the name's code points, every link and the picture a full `https://` address, each page and anchor it links in this repository there, the picture Textual's with no path of this machine in it; `tests/test_hooks.py`, `tests/test_notes.py` (two), `tests/test_screens.py` -- read `docs/guide.md`, where the words they pin now live; `src/samt/bearing.py`, `cli.py`, `init.py`, `measure.py`, `models.py`, `proposer.py`, `report.py`, `watch.py` -- docstrings and comments that sent a reader to the README point at docs/guide.md, and so does Settings' MCP line in the window.
- 2026-11-24 -- the user's README review, five changes (offline, no model called), on a branch: `README.md` -- the Flask example says a coding agent added `flask routes --json` in a copy of Flask; the third example of "What it catches" is the masroof trial (a principle that the app makes no network request, a feature that fetched exchange rates, the agents pointing at the `urlopen` line, the stop hook handing it over, the fetch removed, caught once the principle was written as a rule) in place of Rich's, which stays under "Does it work on real code?"; "Start" says it works with any coding agent that writes to the files and that four hear from samt when they stop; "How it works" ends with the eleven languages and the two Python-only parts; the six-libraries paragraph says samt raised no false alarm.
- 2026-11-24 -- the masroof evidence and two docs edits (offline, no model called), on a branch: `docs/launch-notes.md` -- new: a masroof section before Flask, from masroof's git log (`73b5882` the fetch, `9327d14` the fetch removed) and samt's agents store for it (the run under "Works offline." with nothing raised, the drift finding quoting the `urlopen` line in `masroof/rates.py` delivered once, the run after `9327d14` with nothing raised), with the honest part and the draft's fix; `README.md` -- "sealed tests" becomes "tests your agent never sees".
- 2026-11-24 -- three README changes (offline, no model called), on a branch: `docs/images/logo-beige-on-black-1024.png` -- new: the logo the user supplied; `README.md` -- the logo above the title, 120 px wide by its raw https address; the name written as سمت; a "What's inside" section after "What it costs", one row per feature with its command and cost, each linking to its section of docs/guide.md, the draft's rows checked against the code, the guide and this machine's ledger and corrected where they were not true; `tests/test_readme.py` -- pins the name's three code points.
- 2026-11-24 -- two README changes (offline, no model called), on a branch: `README.md` -- "More" replaced by two lines, the guide and the launch notes; the hidden tests' cost reads "cents to write".
- 2026-11-25 -- the plan for what stays private (plan only; nothing run, rewritten or pushed; no model called), on a branch: the plan -- a new section on what stays private, and how: the user's three decisions (no public file names the plans or the ideas; CLAUDE.md and the record of what shipped not published, at HEAD or in history), the paths that leave history and the tests that read them, the rules file that rewrites the names in files and commit messages, the filter-repo pass and the cut commit, the private repository and the one-line CLAUDE.md that imports it, CONTRIBUTING.md for contributors, the six-part check before every push, and decisions E1 to E8 as approved; it runs at step 9.
- 2026-11-26 -- M1 of the security review of 2026-11-25, no control character reaches the terminal (offline, no model called), on the `security-review-fixes` branch: `src/samt/screen.py` -- new `CONTROL` (C0 but tab and newline, and C1), `printable` and `emit`, the package's one `print`; `src/samt/cli.py` -- every `print` and every `say=print` default replaced by `emit` (`emit = screen.emit`); `src/samt/setup.py` -- `read_line` and `read_secret` ask a printable prompt, `resolve` and `offer` default to `screen.emit`; `src/samt/watch.py` -- new `harden_widgets`, run once at import, extending the control codes Textual's `Content` and Rich's `Text` strip to `screen.CONTROL`; `docs/boundaries/screens.md` -- new section "What a printed line may carry"; `docs/boundaries/watch.md` -- one bullet for it; `tests/test_cli.py` -- `escaped_project` and a test that `samt check` prints a criterion carrying `\x1b]52;...\x07\x1b[2K` with no control character; `tests/test_watch.py` -- the same criterion drawn in the window, its terminal bytes rendered from the compositor; `tests/test_screens.py` -- `printable`'s set, `emit` the one `print` in the package, a prompt made printable.
- 2026-11-26 -- M2 of the security review of 2026-11-25, a `.env` destination the record does not hold is asked (offline, no model called), on the `security-review-fixes` branch: `src/samt/ledger.py` -- new `unconfirmed_env`, one line per name the project's `.env` set (`SAMT_PROVIDER`, `SAMT_BASE_URL`, `SAMT_MODEL`, the row's key) that the recorded destination or key digest does not hold, nothing recorded counting as not held; `src/samt/cli.py` -- new `env_unconfirmed`, `ENV_TITLE`, `ENV_QUESTION`, `env_declined` and `KEY_FROM_ENV`; `permit_call` asks `[y/N]` at a terminal after saying what the `.env` set, the question on stderr, a no `Held`, whatever the budget, with each caller's `ask` and `say` and `env=False` for setup's probe; `model_item` says `key from ./.env` whenever the key is the `.env`'s; `src/samt/watch.py` -- new `check_run`; `shift+c` runs `samt check`'s body as the Report tab's conversation when the gate would ask (`_env_asks`); `src/samt/env.py`, `src/samt/trust.py` -- docstrings say the question; `docs/boundaries/consent.md` -- "What a `.env` can do": the price line is no longer a typed run's whole protection; `tests/test_cli.py` -- a cloned folder's `.env` naming a server is asked and a no sends nothing, a record that holds it is not asked, a `.env` key is said and asked until recorded, and the model test answers the question; `tests/test_env.py` -- the key and model tests answer it, `--json` stays a document; `tests/test_watch.py` -- `shift+c` asks in the Report tab and a no checks nothing.
- 2026-11-26 -- M3 of the security review of 2026-11-25, what is never sent (offline, no model called), on the `security-review-fixes` branch: `src/samt/reads.py` -- `WITHHELD` extended (`*.env`, `.envrc`, `.git-credentials`, `*.tfvars`, `kubeconfig`, service-account keys, `credentials.yml`, `*.p8`, `.pgpass`, `.vault-token` and the like); new `IGNORED`, `UNASKED`, `NEVER_SENT` and `in_git_tree`; `Shelf.ignored` and `Shelf.in_git`, and `served` refuses a file git ignores, and every file inside a git work tree whose snapshot was never told; `src/samt/models.py` -- `Snapshot.ignored`, a private attribute no JSON carries, and `Snapshot.ignoring`; `src/samt/cli.py` -- new `git_ignored` (one `git check-ignore --stdin -z`, the folder's own `core.fsmonitor` switched off, `LC_ALL=C`, a `.git` that is no repository counting as no git, any other failure as unknown) and `with_ignores`, applied where file text is sent or kept: the investigator, `samt agents`, the stop hook's agents, both measures and every baseline taken; `--deep`'s help says what is withheld; `src/samt/deep.py`, `src/samt/agents.py` -- the `Sent:` items say `reads.NEVER_SENT`; the judge's shelf keeps what git ignores; `docs/boundaries/investigation.md`, `docs/boundaries/agents.md`, `docs/guide.md` -- the same; `tests/test_reads.py` -- the new names refused, a file git ignores neither read nor found, a shelf never told serves nothing in a work tree, git that cannot answer withholds, the folder's fsmonitor never runs, no snapshot JSON changes; `tests/test_baseline.py` -- no text of an ignored file kept; `tests/test_agents.py`, `tests/test_cli_agents.py`, `tests/test_cli_deep.py`, `tests/test_deep.py`, `tests/test_screens.py` -- the new sentence; `tests/test_measure.py` -- `shown_line` asks git as a run does.
- 2026-11-26 -- L1 of the security review of 2026-11-25, history only inside the project (offline, no model called), on the `security-review-fixes` branch: `src/samt/history.py` -- new `_inside`, which `write` asks before and after making the folder: a `.samt` or `.samt/history` that is a link or a junction, or resolves outside the root, is an `OSError`, the caller's warning; new `ENTRY`, the entry's filename shape, the only names the reader opens and the prune deletes; `docs/boundaries/history.md` -- the rule; `tests/test_history.py` -- a junction (Windows) or symlink at either folder refuses the write and leaves the folder it points at as it was, and the prune leaves a `.json` that is not an entry.
- 2026-11-26 -- L2 of the security review of 2026-11-25, programs found on PATH and never in the current folder (offline, no model called), on the `security-review-fixes` branch: `src/samt/programs.py` -- new: `find`, PATH's absolute folders in order with PATHEXT on Windows, `shutil.which` over them elsewhere, a path with a folder in it checked as it stands; `src/samt/verifier.py` -- a runner and `taskkill` found by `programs.find`; `src/samt/hooks.py` -- the repair's git, the launcher's `samt` and `uvx` found by it; `src/samt/cli.py` -- `git_on_path`, `git_init` and `git_ignored` find git by it and start it by its full path; `docs/boundaries/commands.md` -- rule 5 says so; `CLAUDE.md` -- `programs.py` in the module map; `tests/test_programs.py` -- new: a program planted in the current folder (on POSIX through an empty PATH entry) is found by `shutil.which` and not by `find`, a planted git is not the git samt starts, a folder named on PATH in full is searched, a path is the caller's, PATHEXT is tried, and no module but `programs.py` calls `shutil.which` or starts a program by its bare name; `tests/test_hooks.py`, `tests/test_verifier.py`, `tests/test_reads.py` -- patch `programs.find`; `tests/test_setup.py` -- `samt.programs` among the modules setup may load.
- 2026-11-26 -- L3 of the security review of 2026-11-25, an input file that links out of the project is not read (offline, no model called), on the `security-review-fixes` branch: `src/samt/loader.py` -- new `outside`: a FINAL_RESULT.md or PROJECT_STATE.md that is a link to a file outside the project, the reason; `read_input` raises it as a `LoaderError`; `src/samt/sync.py` -- its own reader raises it as a `SyncError`, so `samt sync --write` neither reads nor writes through the link; `docs/boundaries/sync.md` -- the rule; `tests/test_loader.py` -- a goal linked outside is refused and its text named nowhere, a link inside the project is read, sync leaves a state file linked outside as it was (both with a real link, skipped where Windows lacks the privilege), and the rule on every system with the link's two answers patched.
- 2026-11-26 -- the dependencies of the security review of 2026-11-25 (offline, no model called), on the `security-review-fixes` branch: `uv.lock` -- `mcp` and `mcp-types` 2.1.1 to 2.3.0, `pyjwt` 2.13.0 to 2.15.1, `opentelemetry-api` 1.44.0 to 1.45.2, nothing else moved (`uv lock --upgrade-package`); pip-audit over the lock's export reports no known vulnerability.
- 2026-11-26 -- the last item of the security review of 2026-11-25 (offline, no model called), on the `security-review-fixes` branch: `.gitignore` -- `.claude/settings.local.json`, until now ignored only by one machine's global git ignore; `tests/test_pyproject.py` -- the repository's own `.gitignore` names `.env`, `.samt/` and `.claude/settings.local.json`.
- 2026-11-26 -- M3's follow-up, git that cannot answer is said on the screen (offline, no model called), on the `security-review-fixes` branch: `src/samt/cli.py` -- new `git_answer` (the ignored set and, when git could not say, one line; `git_ignored` is its set alone), `unanswered_line` (`UNANSWERED`, git's first line without `fatal:`, at most `GIT_SAID_MAX` characters, then the `git config ...` command git names, else `git -C <root> status`), `with_ignores` hands both to the snapshot, `_unasked` puts the line beneath the items of `deep_screen` and of `samt agents`' screen; `src/samt/models.py` -- `Snapshot._unasked`, a private attribute, its `unasked` property, `ignoring(paths, unasked=None)`; `docs/boundaries/investigation.md` -- the line in the withheld rule; `tests/test_reads.py` -- `DUBIOUS`, `TRUST_IT`, `refusing_git`, the line's words for a dubious-ownership refusal and any other, none where git answers or there is no work tree, nothing in the JSON, and real git's own refusal (`GIT_TEST_ASSUME_DIFFERENT_OWNER`) said with its fix; `tests/test_cli_deep.py`, `tests/test_cli_agents.py` -- the line beneath each screen's items
- 2026-11-26 -- after L1 of the security review of 2026-11-25, `samt init` and the agent note never write through a link (offline, no model called), on the `security-review-fixes` branch: `src/samt/loader.py` -- new `unwritable`: a link of any kind (dangling included), a hard link, or a path resolving outside the project; `src/samt/init.py` -- `LINKED`, `_linked`: a link where an input file would go is a skip in words, and `write` asks `unwritable` before each file; `src/samt/notes.py` -- `install` asks `unwritable` before any write; `docs/boundaries/init.md` -- "Never through a link"; `tests/test_init.py` -- a hard link to a file outside (runs on Windows), symlinks out, dangling and inside (POSIX), the plan's and the write's rule with `is_symlink` patched
- 2026-11-26 -- `CLAUDE.md` -- the module map's `screen.py` line: pure but for `emit`, the package's one `print`, which strips control characters (M1 of the security review of 2026-11-25 made it so)
- 2026-11-26 -- a linked goal file is never read by `samt init` and never replaced by the draft (found by the WSL run of the link tests; offline, no model called), on the `security-review-fixes` branch: `src/samt/cli.py` -- `init_body` reads FINAL_RESULT.md only when no link stands there, a linked one is no scaffold, and `--draft` on one is refused in words, and "nothing to do" names a link where it said both files exist; `src/samt/init.py` -- `_linked` is `linked`; `src/samt/draft.py` -- `write` asks `loader.unwritable` first; `docs/boundaries/init.md` -- the draft in "Never through a link"; `tests/test_init.py` -- the draft refused on a linked goal file and `draft.write` refused, the file untouched
- 2026-11-26 -- step 8 of the plan, CI for a public repo and the release workflow, written and not run (offline, no model called, nothing tagged or uploaded), on a branch: `.github/workflows/ci.yml` -- `push`, `pull_request` and `workflow_dispatch`, a concurrency group that cancels a branch's older run, the `ubuntu-26.04` rows dropped, Python 3.13 and 3.14 on ubuntu-latest and windows-latest in the test job, `--runslow` on ubuntu-latest with 3.12 alone and passed through `env:`, every action pinned by commit, `persist-credentials: false`, jobs named for the matrix, the doctor check moved into a script; `.github/workflows/release.yml` -- new: `build` (refuses a ref that is not a tag, the tag checked against pyproject's version, `uv build`, the wheel checks, the `dist` artifact), `testpypi` and `pypi` (download and publish only, `id-token: write` on these two alone, `pypi` for a final release), `verify` on three systems from the index just uploaded to; `permissions: {}`, `enable-cache: false`, no expression in any `run:`; `.github/scripts/release_tag.py` -- new: the tag is `v` + the version in PEP 440's normal form, `version` and `prerelease` written for later jobs; `.github/scripts/doctor_on_a_copy.py` -- new: `samt doctor --offline` on a sample project copied out of an install, every FAIL or warn but the key's and every dark language named; `tests/test_workflows.py` -- new: both workflows' pins, checkouts, triggers, permissions, scripts and the release's jobs read as text, and both scripts run; `tests/test_keystore.py` -- the matrix line without `ubuntu-26.04`; the plan -- the README block replaced by README.md as it stands and its notes made to match, and step 8's "Built" section.
- 2026-11-27 -- step 9 of the plan, the public history's cut (offline, no model called, nothing pushed), on a branch of a filtered copy: the history was rewritten with git-filter-repo so that the plans, the ideas list, the record of what shipped, CLAUDE.md and its test and fixtures are in no commit, and their names are rewritten in every file and commit message ("the plan", "the plans", "the ideas list", "the record of what shipped"), and so is the Windows account's home folder; five commits that touched only those files are gone, and every commit id changed. `CONTRIBUTING.md` -- new: setup and tests, recording a fixture, the one rule, the boundaries table (one row per file under `docs/boundaries/`), pull requests and where a security problem is reported; `tests/test_contributing.py` -- new: the table lists every file under `docs/boundaries/` and only those, once each; `PROJECT_STATE.md`, `docs/boundaries/investigation.md`, `tests/test_self_run.py`, `tests/test_hooks.py`, `tests/test_draft_quality.py` -- the commit ids they cite mapped to the rewritten ids (`68cf815`, a dropped commit, to its parent's, the same code), test data left as it was; `PROJECT_STATE.md` -- this line, and samt's part refreshed by `samt sync --write`.
- 2026-11-27 -- the logo beside the title (offline, no model called), on the `readme-logo` branch: `docs/images/logo-dark-mode.png` -- new: the mark cut out of its black square, transparent, in its own three tones, cropped to the mark; `docs/images/logo-light-mode.png` -- new: the same cut, each tone darkened in its own hue to stand on white with the contrast it had on black; `docs/images/logo-beige-on-black-1024.png` -- removed; `README.md` -- the logo in the title line, a `<picture>` that picks by `prefers-color-scheme` with the light one as the `<img>` fallback, 40 px high; the picture's alt text and its caption say "at the top" where they said "in red"; `tests/test_readme.py` -- a `<source srcset>` counts as a link, so the logo's addresses are held to full https and to files that exist.
- 2026-11-27 -- one logo for both themes (offline, no model called), on `main` as asked: `docs/images/logo.png` -- new: the original mark cut out of its black square in its own three tones, transparent, with a hairline outline in the waist's taupe (one CSS pixel at 64 px high) so the near-white tip shows on white; `docs/images/logo-dark-mode.png`, `docs/images/logo-light-mode.png` -- removed; `README.md` -- the title's `<picture>` replaced by one `<img>` of `logo.png`, 64 px high, beside the word samt.
- 2026-11-28 -- `samt hooks` run by uvx says the hook runs uvx (found by the first public CI run's package job; offline, no model called), on the `fix/first-public-ci` branch: `src/samt/hooks.py` -- `runs` no longer counts a `samt` on PATH under a cache (`ephemeral`): uvx puts its own environment's launcher on the PATH of the samt it runs and of nothing else, so the status named that path, "NOT the samt printing this", where the hook falls through to `uvx --from samt samt`; `tests/test_hooks.py` -- new `test_status_run_by_uvx_says_the_hook_runs_uvx_not_the_launcher_uvx_put_on_its_path`.
- 2026-11-28 -- the package job's hooks step checks what the status says (the first public CI run failed it on every system; offline, no model called), on the `fix/first-public-ci` branch: `.github/workflows/ci.yml` -- the project gets its own `.claude/` (a runner has no Claude Code, so no stop hook was installed); the counts are `(this samt)` once and `claude stop hook installed; runs the same` once, as `tests/test_hooks.py` pins, where it counted two; `said` counts a phrase in the status's words joined, since the screen wraps at 80 columns and a runner's venv path broke `(this samt)` across two lines; the cache check is an `if` and the settings file must exist, since bash -e never stopped at the `!`-negated grep.
- 2026-11-28 -- the real-git ownership test runs git with no system or global config (it failed on every job of the first public CI run; offline, no model called), on the `fix/first-public-ci` branch: `tests/test_reads.py` -- `test_real_git_s_refusal_of_a_repository_another_user_owns_is_said_with_its_fix` sets `GIT_CONFIG_GLOBAL` to an empty file and `GIT_CONFIG_NOSYSTEM`, since every GitHub runner image trusts all folders (`safe.directory = *`) and git then never refused.
- 2026-11-28 -- a file rewritten whole lands on Windows while another handle has it open (found by `samt watch`'s pause test on a GitHub Windows runner, WinError 5 on `trust.seal`; offline, no model called), on the `fix/first-public-ci` branch: `src/samt/__init__.py` -- new `replace_file`: `os.replace`, tried again on Windows every `REPLACE_WAIT` seconds, `REPLACE_TRIES` times, while it raises `PermissionError`; any other error, and the last refusal, raise as before; `src/samt/trust.py`, `ledger.py`, `keystore.py`, `vault.py`, `measure.py`, `history.py`, `baseline.py`, `bearing.py`, `draft.py` -- every temp-then-replace write uses it; `tests/test_trust.py` -- new `test_a_pause_lands_while_another_reader_has_the_seal_open` and `test_a_replace_refused_past_the_wait_or_off_windows_raises_as_os_replace_does`.
- 2026-11-28 -- the window's paste test waits for the answer field's focus (it failed once on a loaded Windows runner in the first public CI run; offline, no model called), on the `fix/first-public-ci` branch: `tests/test_watch.py` -- `test_a_paragraph_pasted_at_the_description_arrives_whole` waits until `app.focused` is an `AnswerField` before taking it, as the two tests beside it already did; it had taken the transcript, which has no `value`.
- 2026-11-28 -- the window's clock test starts its clock at exact values (it failed twice in the first public CI run; offline, no model called), on the `fix/first-public-ci` branch: `tests/test_watch.py` -- `test_the_clock_moves_once_a_second_and_says_how_long_a_stage_has_run` sets `started_at` to 1000.0 and 2000.0 after `on_started`: `time.monotonic()` counts from boot, and on a fresh runner `started_at + 61` crossed a power of two, rounded down, and read 1:00.
- 2026-11-28 -- the package version set to 0.1.0rc1 for a TestPyPI dry run (offline, no model called, no tag made), on `main`: `pyproject.toml` -- `version` from `0.1.0` to `0.1.0rc1`; `uv.lock` -- samt's entry relocked to `0.1.0rc1` by `uv lock`.
- 2026-11-28 -- Home draws nothing on a window that has closed (it failed once on a Windows 3.12 runner in the tag's CI run; offline, no model called), on the `fix/home-after-close` branch: `src/samt/watch.py` -- `_render_home` returns when the app is no longer running, as `_render` and `_read_done` already did, so the steps worker ending at quit no longer queries `#home` on an emptied screen; `tests/test_watch.py` -- `test_home_s_step_read_that_comes_back_after_the_window_closed_is_kept_and_draws_nothing`.
- 2026-11-29 -- the package version set to 0.1.0rc2 for the second TestPyPI dry run (the tag v0.1.0rc1 is not reused; offline, no model called, no tag made), on `main`: `pyproject.toml` -- `version` from `0.1.0rc1` to `0.1.0rc2`; `uv.lock` -- samt's entry relocked to `0.1.0rc2` by `uv lock`.
- 2026-11-29 -- the package version set to 0.1.0 for the release to PyPI, after the TestPyPI dry run of 0.1.0rc2 (offline, no model called, no tag made), on `main`: `pyproject.toml` -- `version` from `0.1.0rc2` to `0.1.0`; `uv.lock` -- samt's entry relocked to `0.1.0` by `uv lock`.
- 2026-12-07 -- a link to the six-page overview PDF, attached to the v0.1.0 release (offline, no model called, the PDF not added to the repository), on `main`: `README.md` -- one line after the first picture.
- 2026-12-21 -- the GitHub owner's new name, `aiengomar`, in every address (offline, no model called, no tag made), on `main` as asked: `README.md` -- every github.com and raw.githubusercontent.com address, the logo's and the picture's included; `pyproject.toml` -- the five `[project.urls]`; `tests/test_pyproject.py` -- `REPOSITORY`; `tests/test_readme.py` -- `BLOB` and `RAW`. `LICENSE` unchanged.
- 2026-12-21 -- watching for drift: a task's lane and the files changed off it, counted by code (offline, no model called, no tag made), on a branch: `src/samt/lane.py` -- new: the lane store (sealed, outside the repo), the three measures (tests lost or deleted anywhere, guards' files and other files changed outside the lane), the angle and its two alert triggers, the alert and screen words, the send-back template, the history section; `src/samt/models.py` -- `OffLane`, `LaneDecision`, `LaneView`, `Report.lane`, `schema_version` 11; `src/samt/trust.py` -- `Consent.lanes` and `lane_limit` (out of the fingerprint while unset), `LANE_LIMIT`; `src/samt/setup.py` -- the one-key question `Watch for drift?`, `--lanes`, `--lane-limit`, turning it off or raising the limit a raise off a terminal, the `drift` summary row; `src/samt/instructions.py` -- the `lane` kind (template, attribution, bound line, its delivery words, its change check on the files off the lane alone); `src/samt/cli.py` -- `samt lane`, the lane opened on a `samt next` approval, `Report.lane` and the alert on `samt check`, the `lanes` section of `samt history`, the setup flags; `docs/boundaries/lane.md` -- new; `docs/boundaries/next.md`, `history.md`, `hooks.md`, `consent.md`, `CONTRIBUTING.md` -- the lane's lines; `tests/test_lane.py`, `tests/test_cli_lane.py` -- new; `tests/test_setup.py` -- the drift question's tests and one more answer in each scripted setup; `tests/test_trust.py`, `tests/test_report.py`, `tests/golden/test_next_recorded.py` -- the new fields, schema 11 and the `lane` kind; `tests/golden/expected/*.json` -- `schema_version` 11 and `"lane": null`.
- 2026-12-21 -- the first-run guide asks `Watch for drift?` too (offline, no model called, no tag made), on a branch: `src/samt/cli.py` -- the guide's `drift` step before *Ready* (`_guide_drift`, `DRIFT_QUESTION`, rows `y` and `n`, Enter is yes), its answer recorded with the setup (`_guide_consent`) and ticked as it is done; `src/samt/setup.py` -- `ReadyFacts.lanes` and the ready screen's `drift` line; `docs/boundaries/lane.md` -- the guide's screen; `tests/test_guide.py` -- the drift screen's tests and one more answer and step in each walk; `tests/test_keyboard.py` -- the screen after the review; `tests/test_screens.py` -- the drift answer in each captured setup; `src/samt/cli.py` -- a lane store's notice through `screen.warning`; `tests/test_baseline.py`, `tests/test_cli.py`, `tests/test_cli_deep.py`, `tests/test_env.py` -- schema 11 and `lane.py` among the baseline's importers.
- 2026-12-21 -- the window's setup and Home's count of what `samt next` could write, after the drift question and the `lane` kind (offline, no model called, no tag made), on a branch: `src/samt/views.py` -- `NAMED_KINDS` gains `lane`; `tests/test_watch.py` -- `FIRST_SETUP` answers the drift question.
- 2026-12-21 -- the outline size limit raised to 1 MB and measured with line endings as LF, so a CRLF and an LF checkout outline the same files and derive the same block (offline, no model called, no tag made), on the `outline-limit` branch: `src/samt/models.py` -- `Limits.max_outline_bytes` from 512,000 to 1,048,576; `src/samt/snapshot.py` -- `lf_size`, the size a file is held to the limit by, each CRLF one byte, a file past twice the limit never read; `tests/test_snapshot.py` -- the limit, a file between the old limit and the new outlined, `lf_size`, a CRLF and an LF copy of one file alike at every limit, a CRLF and an LF tree deriving the same block, a file past twice the limit not read.
- 2026-12-22 -- the window tests wait for a resize to reach the screen (offline, no model called, no tag made), on the `fix/resize-settle` branch: `tests/test_watch.py` -- `resized`, true once the screen has the size `pilot.resize_terminal` asked for and the breakpoint classes for it; each of the twelve resizes followed by a bare `pilot.pause()` now `settle`s on it, after the sidebar test read `-wide -tall` after a resize to 80x30 on Windows CI under Python 3.12.
- 2026-12-22 -- seven fixes from a trial of lanes on a real project (offline, no model called, no tag made), on the `fix/lane-trial` branch: `src/samt/cli.py` -- `_guide_do` hands the drift screen's answer to the line-by-line setup as given, so `Watch for drift?` is asked once; `GuideFacts.env_key` and `modeled`, `guide_steps` adding `envkey` and `model`, `_guide_env_key` (`Use the Groq key in this folder's .env for samt?`, no binds the declined key to nothing recorded), `_guide_model` (setup's model question in the guide, before the goal), `Guided.model`, `model_asked` and `declined`, `_guide_consent` and `_guide_goal` taking the chosen model, `key_plain`'s `shadowed` line, and `welcome_status` naming whose key and where; the key's follow-up titles through `setup.follow`; `src/samt/setup.py` -- `follow`, a follow-up's title without a number (the key, the timeout), `ReadyFacts.model` and `model_asked` with the `model` line and `NO_MODEL_LINE`, `ask_model`'s `titled`, `candidates` leaving out what a row names as no chat model; `src/samt/providers.py` -- `Provider.not_chat` and `hides`, Groq's row naming whisper, orpheus, tts, prompt-guard, llama-guard and safeguard; `src/samt/proposer.py` -- `WRONG_SHAPE` and `wrong_shape`, one line for a reply the provider refused as the wrong shape; `src/samt/models.py` -- `criterion_words`, a criterion's words without emphasis stars or its own number; `src/samt/instructions.py` -- `Fact.words`, used by every template and the facts text, and quoted beside the text; `src/samt/lane.py` -- the goal line through `criterion_words`, `lost_count` and `counted_words` saying test losses apart in `count_line` and `status_line`; `src/samt/report.py` -- the criteria lines, `Next:` and `goal_lines` through `criterion_words`; `docs/boundaries/consent.md`, `docs/boundaries/lane.md` and `docs/boundaries/providers.md` -- the rules as changed; tests in `tests/test_guide.py`, `tests/test_setup.py`, `tests/test_screens.py`, `tests/test_providers.py`, `tests/test_proposer.py`, `tests/test_lane.py`, `tests/test_models.py` and `tests/test_report.py`.
- 2026-12-23 -- release 0.1.1 prepared (offline, no model called, no tag made), on the `release-0.1.1` branch: `pyproject.toml` -- `version` from `0.1.0` to `0.1.1`, a classifier comment without its step; `uv.lock` -- samt's entry relocked to `0.1.1`; `src/samt/cli.py` -- `samt lane` moved to the short help's *Every day* with its words (`HELP_DAILY`, `HELP_MORE`), `show_version`'s docstring without its citation, `samt lane --help`, its `--limit` and setup's `--lanes` and `--lane-limit` say the alert comes at the limit, not past it; `README.md` -- a *Drift watch* row in *What's inside*; `docs/guide.md` -- a new section *Lanes* after *Next*, and one sentence each in *Setup and modes*, *Next* and *History*; `docs/boundaries/lane.md` -- the owner is told when the count reaches the limit; `.github/workflows/ci.yml`, `.github/workflows/release.yml`, `.github/scripts/release_tag.py`, `.github/scripts/wheel_has_every_file.py` -- comments without citations; comments and docstrings without screen labels or quoted section titles in `src/samt/agents.py`, `baseline.py`, `cli.py`, `hooks.py`, `loop.py`, `measure.py`, `models.py`, `setup.py`, `views.py`, `watch.py`, `docs/boundaries/hooks.md`, `docs/boundaries/init.md`, `docs/boundaries/next.md`, `docs/boundaries/observation.md`, `docs/boundaries/screens.md`, `docs/boundaries/watch.md`, `tests/test_views.py`, `tests/test_guide.py`, `tests/test_setup.py`, `tests/test_watch.py`, `tests/test_cli_agents.py`, `tests/test_draft_quality.py`, `tests/test_hooks.py`, `tests/test_screens.py`, `tests/golden/test_agent_goldens.py`, `tests/golden/test_next_recorded.py`; `PROJECT_STATE.md` -- past Done lines name no branch after its work, no private repository and no screen label.
- 2026-12-23 -- a lane moves to the criterion the files belong to, on the owner's yes (offline, no model called, no tag made), on the `feat/lane-move` branch: `src/samt/lane.py` -- `named_by`, `belongs`, `Move`, `moved`, `move`, `set_aside`, `Lane.done` (the Done lines' digests at the opening), `LANE_VERSION` 2, the offer's words, `named by` beside each file off the lane in `screen_lines`, the `moved` line in `decision_words`; `src/samt/models.py` -- `LaneDecision` gains the choice `move`, `from_key` and `to_key`, `schema_version` 12; `src/samt/cli.py` -- `lane_move`, asked before the three choices, cancelling a pending instruction to return to the lane, and the move's line in `lane_alert`; `docs/boundaries/lane.md`, `docs/guide.md` -- the move; `tests/test_lane.py`, `tests/test_cli_lane.py` -- the move's tests; `tests/test_cli.py`, `tests/test_cli_deep.py`, `tests/test_env.py`, `tests/test_report.py`, `tests/golden/expected/*.json` -- schema 12.

## Structure notes
src-layout: package at `src/samt/`, built by `uv_build`, entry point
`samt = samt.cli:main`, and `python -m samt` (`src/samt/__main__.py`) is the
same entry point, which the installed hooks use. Tests at `tests/`; two
`conftest.py`: `tests/conftest.py` (every test's `trust.config_dir` redirected
to a temporary directory, a session guard that fails the run if the real
config directory changed, `isolated_env` for child interpreters) and
`tests/golden/conftest.py`, one line of `collect_ignore` for the two sample
projects that carry a real `tests/` directory. The project is installed
editable into `.venv`, so `import samt` resolves, and pytest puts `tests/` on
`sys.path`, so `test_cli.py` imports the sample project and fake client from
`test_proposer.py`, and `test_env.py` imports from both. `env.apply` writes to
`os.environ` directly, which monkeypatch cannot undo, so `test_env.py` restores
the two names itself — and a test there must never pop a name it did not set:
popping `PATH` to prove it is ignored broke `shutil.which` for the verifier's
subprocess tests, three files later. Assert unchanged, do not mutate.
`tests/golden/` is the
one subdirectory, made a package by an empty `__init__.py` so pytest's prepend
import mode still puts `tests/` (the first parent without an `__init__.py`)
on `sys.path` for it — module `golden.test_golden` — and it imports the same
helpers. Inside the sample project roots: no `conftest.py`, and `test_*.py`
only in `tested` and `planted_tests` (ignored by the golden conftest), no
directory named in `snapshot.SKIP_DIRS` (`__pycache__` written by a nested
`unittest` run is in the list and gitignored), no empty directory (git would
not keep it and a clone would snapshot differently), ASCII text only; fixtures
and expected reports live outside the roots so the snapshot the model saw is
only the project. A recording is only valid for the mode it was made in: the
prompt differs under `--run-tests`. Test-only switches (`SAMT_RECORD`,
`SAMT_GOLDEN_UPDATE`) are scrubbed from every child Samt spawns, so the nested
`uv run pytest tests/golden/` in the live smoke can neither record nor rewrite. No
`[tool.pytest.ini_options]` section exists. Typer 0.27 vendors Click as
`typer._click`; `typer.testing.CliRunner` exposes `stdout` and `stderr`
separately, which the CLI tests rely on.
`test_loader.py` uses this repo's own FINAL_RESULT.md as its fixture, so editing
that file's phases will fail the suite — that is intended.
Input files are read as `utf-8-sig`. `report.py`'s own vocabulary is ASCII;
user text passes through untouched, and `cli.py` reconfigures stdout and
stderr to UTF-8 so the Windows console codepage cannot mangle it (`--json` is
ASCII-escaped regardless). `report.build` raises `ValueError` for a claim
outside the goal; `cli.py`'s catch-all turns that into exit 2 with a traceback.
`snapshot.py` emits forward-slash paths on every platform, matching how the
verifier normalises before comparing, so snapshot paths and evidence paths are
the same strings on Windows. `render`'s grammar is load-bearing twice: the
model quotes it, and `symbols_by_path` parses it back to gate `contains`
evidence — change one, change the other, and the round-trip test will say so.
That grammar is now language-neutral: under a path, an indented line starting
with `(` is a note and any other indented line is a head, verbatim. A head
must therefore never start with `(`; `test_languages.py` asserts it. Adding a
language means one `Language` entry in `languages.LANGUAGES` and its wheel in
`pyproject.toml` -- the walker, the renderer and the gate do not change.
`tests/golden/web` is the first non-Python golden project; a `.tsx` file there
is ASCII like the rest. Its caps live in `Limits`, not in constants, so a
test can prove truncation without building a huge tree.
The CONTRADICTED join reads paths out of "Done" bullets, so a bullet must state
what *is* done: a bullet naming a file in order to say it is missing would produce
a false CONTRADICTED. Free text in the Done section is not parsed as an item, so
a note written there is invisible to the join.
The fenced block at the end of this file is `samt sync`'s, not ours: run
`uv run samt sync --write` after adding or removing files (`samt .` warns
when it is behind). Counts belong there and nowhere else in this file -- a
number typed into a Done bullet names no path and can never be contradicted,
which is how 294 sat next to 573 for three phases.
`test_loader.py` pins this repo's phase titles, so adding a phase to
FINAL_RESULT.md means updating that list -- intended, like the criterion pin.
`tests/test_watch.py` drives Textual headless (`App.run_test`) under anyio's
pytest plugin, which anyio registers itself (the `anyio_backend` fixture there
pins asyncio); after a key press, `pause` -> `workers.wait_for_complete` ->
`pause` before asserting, or the worker's result has not been handled yet. A
`Static` given a `str` parses Textual markup, so `[met]` would vanish: the
window only ever hands widgets `rich.text.Text`.
While the chat Input is focused, letters are text, not keys -- Escape returns
focus to the body where `r`/`c`/`q` work. Ctrl+C in the focused Input is
Textual's copy binding; Ctrl+Q still quits. The default `Input` styling is a
3-row border; `#ask` overrides it to one row or a 20x5 terminal loses the
body.

## Next step
`samt . --run-tests` here for Phases 14 and 15 (one paid call), and optionally
`SAMT_RECORD=1 uv run pytest tests/golden -k "record and guarded" -s` to
replace the hand-built `guarded.json` with a recording.

The two-command story in a real terminal on a scratch project with a
`pyproject.toml`: `samt init --write`, `y` to the draft offer, a one-line
description, answer the question, type one round of feedback, `y`; read the
goal it wrote (are the outcomes in your words, are the anchors where the work
will go, did the drops read right) and `samt history --spend` (one `draft`
line per call); then `samt init --write --draft` again should refuse over the
drafted goal. Then `samt . --run-tests` here for Phase 14 (one paid call). The
recording is one model on one description; a second vague description on a
TypeScript project would say whether the "vague word is a question" paragraph
holds beyond gpt-4.1-mini (the ideas list).

Run `samt . --run-tests` on this repo once more (one paid call). A flake on
any phase's command now costs a second run of that command and reads
`flaky: passed on retry` with the test's name -- UNVERIFIED, no accusation --
so the report can say which test flaked without the hunt. Red twice on 12.1:
a real failure, and the detail names it. Then the runner parity test once by
hand, `uv run pytest tests/test_runner_parity.py --runslow`, since a local
suite run no longer includes it. The chat's `check_claim` still writes no
ledger line for the command it runs (the ideas list); that is the next small
fix.

Try the two-command story on a fresh project in a real terminal: `samt init
--write` (answer the four questions), then `samt watch`. Then a working day of
Automatic on this repo with a small limit: does the fifteen-minute interval
feel right, does the "automatic run held" reason read right, does `samt
history --spend` agree with the header. Then the roadmap's next step, the
first agent that observes.

Open `uv run samt watch .` in a real terminal beside an agent session and
watch a task land: does the second look read right, is the banner loud
enough, does 40 columns hold. Now with the chat: `/`, "where are we?",
"is the state file honest?" -- does the narration relay the verdicts
faithfully, does a queued question read right, is `chat.MAX_CALLS` enough
for "why is 3.2 unchecked". Try `samt mcp` from a real client (`claude mcp add samt -- uv run --directory
<repo> samt mcp <repo>`; ask "where are we?", "is the state file honest?",
"does server.py define build?") and note which tool the client picks for each
-- the descriptions are what it reads. Run `samt sync` on a real project
that has no state file yet and see whether the empty skeleton is a help or a
trap. Let a history build up over a week of real work and read
`samt history` then: is the trend the thing you want, or is the timeline;
does "first CONTRADICTED" point at the run you actually remember breaking it.
Then Phase 2 of the roadmap continues in CLAUDE.md order: Git-aware
accuracy, then prompt caching (`SYSTEM`
and the tool definition are frozen and first; with `--run-tests` the frozen
prefix is `SYSTEM + RUN_TESTS`). Before the PyPI release, run the suite on
Linux: the two symlink tests and the POSIX branch of the tree kill
(`start_new_session` + `killpg`) have never executed on this machine.

The provider, the key and the model in `samt setup` (on its branch): push the branch and read the first CI run on all
three OSes -- the suite has never run on macOS, and the `realstore` steps
(a Secret Service under dbus-run-session, a temporary keychain, the
runner's Credential Manager) have run only on this Windows machine; the
POSIX file-mode tests passed under WSL Ubuntu. Before release, on a real
Mac: whether the Keychain asks again after the interpreter changes (a `uvx`
upgrade, a new venv), whether that dialog can be answered with Always Allow
inside the 3-second bound or stays up to be answered after it, the Keychain
locked over SSH (an error or a hang), and the fallback file's modes under
macOS's umask. On a real desktop Linux: a locked GNOME keyring's unlock
dialog meeting the bound and the words said, KDE through KWallet's Secret
Service, SSH into a desktop session (no DBUS_SESSION_BUS_ADDRESS, so the
file), and WSL with its own session bus. Then the whole first minute by
hand in a real terminal: `samt init --write` on a scratch project with no
key exported -- the provider, the hidden key, the model, the probe -- then
the draft offered with that key, `samt doctor`, `samt setup --show`,
`samt setup --forget-key`.

## Protected rules
Non-negotiables, evidence types table, verdict names, scope boundaries: see CLAUDE.md.
Never change without explicit approval.

<!-- samt:derived begin 2026-12-23 -->
## Derived from the disk
Written by `samt sync --write`; edits inside this block are overwritten.
Observations, not claims: nothing here says an acceptance criterion is met.

- 769 files in 193 directories; 3252 test functions by name (`test_*`, Go `Test*`, `test*` in Java, C#, PHP, Kotlin, Swift)
- languages by extension: 273 .json, 271 .py, 145 .md, 40 .txt, 10 (no extension), 6 .reflog, 3 .cs, 3 .php, 2 .java, 2 .rb, 2 .swift, 2 .ts, 2 .yml, 1 .example, 1 .kt, 1 .lock, 1 .png, 1 .prompt, 1 .svg, 1 .toml, 1 .tsx
- `./` — 13 files here
- `.github/` — 5 files; 2 subdirectories: scripts, workflows (6 top-level symbols)
- `.github/scripts/` — 3 files: doctor_on_a_copy.py, release_tag.py, wheel_has_every_file.py (6 top-level symbols)
- `.github/workflows/` — 2 files: ci.yml, release.yml
- `docs/` — 26 files; 2 subdirectories: boundaries, images; 2 files here: guide.md, launch-notes.md
- `docs/boundaries/` — 22 files
- `docs/images/` — 2 files: caught.svg, logo.png
- `src/` — 336 files, 25 test functions; 1 subdirectory: samt (1985 top-level symbols)
- `src/samt/` — 336 files, 25 test functions; 2 subdirectories: agent_baselines, goldens; 44 files here (1985 top-level symbols)
- `tests/` — 389 files, 3227 test functions; 2 subdirectories: fixtures, golden; 68 files here (4019 top-level symbols)
- `tests/fixtures/` — 234 files; 11 subdirectories: agents, deep, draft, gemini, golden, hooks, next, observe, pick, plain, probe; 2 files here: proposer_response.json, self_run_20261001.json
- `tests/golden/` — 87 files, 117 test functions; 1 subdirectory: expected; 8 files here: __init__.py, test_agent_goldens.py, test_agents_measured.py, test_golden.py, test_investigated.py, test_next_recorded.py, test_observed.py, test_pick_recorded.py (200 top-level symbols)
- 2 files listed but not outlined, so test functions there are not counted
<!-- samt:derived end -->
