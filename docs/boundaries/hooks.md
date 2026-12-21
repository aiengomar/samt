# The hooks boundary (`samt hooks`, `hooks.py`)

Two kinds of gate, installed only when `--install` is typed — or when `samt
setup` is answered "yes" to hooks, or when a person chooses install on the
window's `Hooks` tab and confirms the list of files it writes, each of which
calls the same plan — and removed only by `--uninstall`, a later "no", or the
`Hooks` tab's remove after its confirmation (step 7 of
the plan): a git pre-commit script (skipped on a plain
folder — rule 5) and a stop hook per coding agent, in that agent's own project
file (`hooks.AGENTS`: Claude Code's `.claude/settings.local.json`, Codex CLI's
`.codex/hooks.json`, Gemini CLI's `.gemini/settings.json`, GitHub Copilot
CLI's `.github/copilot/settings.local.json`). Claude Code's file gets one more
entry of Samt's with its Stop hook, and loses it with it: a `permissions.deny`
read rule naming the sealed directory (the last rule below). Where the agent
documents no personal project file (Codex, Gemini), one marked block in
`.git/info/exclude` keeps the file Samt wrote out of git. When it runs, the
pre-commit writes PROJECT_STATE.md's block and its index entry, and nothing
else (the first rule below). These are the only
files Samt writes inside a project besides PROJECT_STATE.md, the
FINAL_RESULT.md that `samt init --write` creates when there is none (see "The
init boundary"), and its own `.samt/` (see "The history boundary"); outside
it, only the trust file with its fingerprints, the ledger, the sealed
directory (see "The consent boundary" and "The sealed boundary"), since
2026-10-18, one number in the agents' store: how many times a finding was
delivered (the eleventh rule below), and, since 2026-10-19, the state of an
instruction in `samt next`'s store: `delivered` or `cancelled` with the
reason (the twelfth rule), and, since 2026-11-17, the closed loop's count of
rounds per coding-agent session with its lock (`loop.py`, the second rule).
In Automatic mode a round also writes what `samt check` and `samt agents`
write: the history entry, the ledger lines, the agents' store, and the
baseline on their first run. Thirteen rules:

- **The pre-commit writes samt's part and nothing else; every other hook
  warns or blocks.** (Until 2026-11-16 "warn or block, never write": a
  pre-commit that wrote would have mutated the tree mid-commit with the
  staged copy still stale, and in every trial -- masroof, Flask, Rich,
  FastAPI -- the first commit was refused for it; item 1 of
  the plan.) When `sync.plan` says the derived block is
  behind, the pre-commit brings it up to date in the staged copy and the
  working file, only between the fences (`hooks.bring_up_to_date`): the
  block is derived once from the disk; the staged copy is read from its
  index entry (`git ls-files --stage`, `git cat-file blob`), given the block
  by sync's own replace-or-append rule (`sync.splice`), hashed by `git
  hash-object -w --path=PROJECT_STATE.md --stdin` (the same filters and
  line endings as `git add`) and put back with its own mode by `git
  update-index --cacheinfo`; then the working file is written as `samt sync
  --write` writes it. The index first: a failure there writes nothing; a
  working file that cannot be written after it is a `warning:` line, and
  the commit carries the block. A human's staged or unstaged edit in Done
  stays where it was, and Done is never written (the sync boundary's first
  rule). The commit goes on with one line, `samt: pre-commit:
  PROJECT_STATE.md: samt's part brought up to date and staged`, or `(not
  staged: git does not track it)` for an untracked file, which is written
  and never staged. It refuses as before, with one `why:` line above the
  fix, where it cannot do this cleanly: PROJECT_STATE.md in a merge (an
  index entry at stage 1 to 3); a commit that names its files (`git commit
  <paths>`, `--only`: git hands the hook a temporary index, so
  `GIT_INDEX_FILE` is neither `git rev-parse --git-path index` nor its
  `.lock`; `-a`, `--amend` and `--include` hand it the index's `.lock` and
  write, pinned against real git); a git call that fails; no
  PROJECT_STATE.md at all (samt writes only its part of one); or a staged
  copy whose fences do not pair. The installed script did not change for
  this, so every hook already installed does it on upgrade. The stop hook
  still never writes the state file: blocking with a reason makes the agent
  run the fix visibly and update Done itself. The only other things a hook
  writes are outside the project: the delivery count in the agents' store
  and the state of an instruction in `samt next`'s store, so that each is
  handed over once and not at every stop.
- **No model unless the project is in Automatic mode.** The pre-commit is
  one script in every mode: it runs `samt hooks --pre-commit`, which always
  does the free check (bare `samt sync`'s answer, keyless) and runs the full
  pipeline only when the project's `samt setup` answer is Automatic, the
  ledger allows it and nothing is paused (see "The consent boundary") --
  without the load-bearing probes since 2026-11-21 (`full_run(probe=False)`:
  every paired line `not probed: a commit stays quick; the closed loop and
  shift+c probe it`), so a commit never waits for `up to 7 more runs of
  your tests ... 360s in all`; the stop hook's round probes. The
  script itself never names `samt check`; the mode decides, so a cloned repo's
  hook cannot spend. (`--install --verify`, which used to add a `samt .`
  stanza, was retired with the report block.) **The stop hook calls a model
  only in Automatic mode, after a turn that changed files, within the
  budget, at most three rounds a task** (until 2026-11-17 "never: it fires
  every agent turn"; item 4 of the plan, the closed loop).
  `hooks.stop_hook_check` takes a `hooks.Loop` from `cli.py` (`cli.stop_loop`),
  as the pre-commit takes a `run`: `cli.py` decides from the trust file
  outside the repo, never from anything in the project. The round: is there
  one at all -- Automatic, not paused, the destination as confirmed, today's
  limit not reached (`ledger.permit` off a terminal, `cli.loop_gate`), and a
  file new or written since the newest check on record
  (`cli.changed_since_newest_check`; a turn that changed nothing costs
  nothing, and the answer is the one it would have been); then the check
  (`cli.full_run` with the run-tests answer and the timeout setup recorded,
  recorded as the pre-commit's run is: history source `cli`, ledger source
  `hook`), its one call, where the goal needs one, only when its most fits
  what is left of today's budget (`ledger.within`); then the agents, only
  when the pair `samt agents` would run stands `CLEARED` (anything else
  could deliver nothing), the judge the specialists' model or the one code
  chose on the same row and key, the first call of every role fits what is
  left (`cli.agents_first_calls`), and their
  time (`deep.Budget.seconds` per role) fits before the round's own
  deadline, `loop.LOOP_DEADLINE` from the stop's start, under the timeout
  written into the entry (`loop.LOOP_TIMEOUT`; the dialect table). The
  budget binds per call (2026-11-21): each of the agents' calls is priced at
  its own most -- its own request, its output at its cap -- just before it
  is sent (`agents.Afford`, `cli.loop_agents`), and sent only when that
  fits what is left; the first that does not is never sent, the run stops
  there, stored incomplete, and the user's line names what it skipped
  (`loop.stopped_words`). Until then the whole run's most had to fit first,
  so a $0.30 budget never ran agents whose most was $0.55 and whose runs
  cost a cent. The
  price before is the budget the user typed at a terminal (the agent
  layer's rule 5, its one exception); what the round spent is said after,
  on the user's line beside the answer (`loop.user_line`), and in the
  ledger. Outside Automatic the stop hook is what it was, byte for byte, and
  every failure in a round -- the store, a seal, a check that raises, a
  provider error -- is silence for the round, the answer the one it would
  have been without it. The full run's test commands get the
  limit `samt setup` recorded for the project (`setup.timeout_for`; the
  default where none is), said on stderr before the run as `samt:
  pre-commit: timeout 600s per test command, set at samt setup` -- a hook
  has no flag to type, and until 2026-10-13 it ran at a fixed 120 s, so a
  slow suite timed out on every commit and, since inconclusive never
  blocks, silently lost the command half of every check (piece 7 of
  the plan).
- **Fail open.** samt not found, exit 2, unparseable stdin, a bug in Samt:
  warn and pass. Not knowing is not proof of a lie, and a broken check must
  never hold a commit or an agent hostage. Only exit 1 — behind where the
  pre-commit could not write samt's part, or CONTRADICTED — refuses a
  commit (a failed repair is not a fail-open case: "behind" is known, only
  the repair failed), only a `block` answer holds an agent, and
  `git commit --no-verify` is always the escape. The stop line's not-found
  words (`hooks.STOP_NOT_FOUND`) are worded as a condition, `printed only
  when this stop hook finds no samt`: Claude Code shows the model the whole
  command beside a block answer, and in the Rich trial (2026-11-14) the
  older words, read there, made the agent report a hook that had run as one
  that had not. A stop that finds no samt leaves the agents' store as it
  was, so its findings go at the next stop that finds one.
- **Never clobber foreign files.** The marker line is what "ours" means: a
  pre-commit without it refuses on install and is left alone on uninstall;
  in `.git/info/exclude`, ours is the pair of marker lines. In every agent's
  JSON file ours is the entry whose command carries `samt hooks
  --stop-hook` (`hooks.STOP_COMMAND`), so a wrapper the user typed around it
  is recognised at uninstall and never rewritten; an entry Samt itself wrote
  — the first Samt's bare `samt`, the second's baked interpreter, a current
  line for another launcher — is brought up to date on the keys Samt writes,
  a key the user added beside them kept. The file is JSON-round-tripped
  with every foreign entry preserved (`version`, `disableAllHooks`, other
  events included); anything unrecognisable refuses with nothing written.
  `.codex/config.toml` is never written: Samt writes JSON it can round-trip,
  and a `[hooks]` table there is named by the status and left alone. All
  files are planned before any is written, so a refusal anywhere means no
  file anywhere changed.
- **The stop hook nags no one who has not opted in.** It answers from
  `sync.stale()`, which is False for a project with no derived block, and it
  honors `stop_hook_active` — spelled so by all four agents — so it blocks at
  most once per turn in every mode but Automatic, and in Automatic at most
  `loop.LOOP_ROUNDS` (3) times per task, counted by code outside the repo
  (`<config>/samt/loop/`, one sealed file per project and session, keyed by
  the payload's `session_id`, Copilot's `sessionId`): `stop_hook_active`
  false is round 1 of a new task, true the next round; a round with
  something to hand back blocks, the count written before anything that is
  delivered once (a count that cannot be written sends nothing from the
  round); a round with nothing lets the agent stop and clears the count;
  after the third the agent may stop and the user's line says what is still
  open (`loop.after_line`). Two runs of one stop (Copilot reading Claude
  Code's file) share a lock in the store: the second waits, finds the round
  written for its payload, and says nothing. `LOOP_ROUNDS` is per task and
  `findings.ROUNDS` per finding; a test pins both. The same opt-in holds for the findings below: a
  project nobody ran `samt agents` on has no store, and the hook is silent.
- **The stop hook's second input is the agents' store, and it delivers
  once, as "check this".** Step 4b of the plan, built
  2026-10-18. Every condition is code's (`findings.deliverable`, decided by
  `findings.py` and only asked by `hooks.stop_hook_check`): the newest
  stored run of `samt agents` alone, and only when it is complete (every
  specialist reported, the judge ruled, the checks ran); only when its
  stored (specialists, judge) pair stands `CLEARED` on the agents' measure
  (`measure.pair_standing_of`, the shipped table and the file, the stricter
  deciding — a same-model pair below the bar, an unmeasured judge, or a
  pair that cleared once delivers nothing, and the standing is read at the
  stop, so a judge that fell below since the run is read as below; the
  goldens the pair is measured on include the ones that ship a reflog, so a
  run whose commit subjects were sent is covered); only a finding whose
  goal version is the goal on disk now (`findings.current`: renumbered
  follows its text, reworded or gone is left out); and each finding
  `findings.ROUNDS` times in all — once (the plan had written two; the user
  decided once on 2026-10-18), the count written to the store before the
  answer goes out, so a count that cannot be written delivers nothing
  rather than delivering at every stop. The channel is the block answer the
  sync reason already uses — on all four agents the one documented way to
  put text in front of the agent before it stops — given only when
  `stop_hook_active` is false: one continuation carrying information, after
  which the agent may stop; "never blocks" means never prevents the agent
  from finishing, never a condition it must meet first. The sync reason,
  when there is one, comes first in the same answer, the two separated by a
  blank line (since 2026-10-19 an approved instruction sits between them,
  the twelfth rule); the answer's keys stay `STOP_ANSWER_KEYS`. The words
  are `findings.delivery_reason`: `Samt's agents (models, not checks; samt
  agents, <when>) raised N things to look at; nothing Samt reports depends
  on them. Check each and decide:` then one numbered line per finding —
  where it is on the goal now, the path, the kind, which agent raised it and
  that the judge kept it, the concern — and its cited line beneath behind a
  gutter (`|`), never inside a code fence; never Samt's order — an
  instruction the user approved at a terminal is the user's, and says so
  (the twelfth rule). Every piece of project text and
  every model sentence in it goes through `findings.sanitized`: printable
  characters only (no control character, so no ANSI escape or newline; no
  format character, so no bidirectional override and nothing zero-width), a
  run of three backticks broken, capped at the gate's own caps; the whole
  reason is written by `json.dumps` as every hook answer is. The hook calls
  no model and spends nothing here either: it reads what a run the user
  typed stored and nothing else new, and `samt agents` says below the
  findings when they will reach the agent (`cli.DELIVERY_AHEAD`, after a
  cleared run) and, before the question and again in the result, when they
  will not (`cli.JUDGE_OWN_AHEAD`, `cli.JUDGE_OWN`). Any
  failure in this half — a store that does not read, a damaged seal, a goal
  file the loader refuses, a count that cannot be written, a bug — is
  silence for this half and never touches the sync half or the exit code.
  Copilot CLI reading Claude Code's file runs the hook twice per stop; the
  second run finds the count already written and says nothing.
- **The stop hook's third input is `samt next`'s store, and it hands one
  approved instruction over per stop, once, as the user's order.** Step 5
  of the plan, the plan, built 2026-10-19 (see "The
  next boundary"). The same block answer, in this order: the sync reason
  when there is one, then the instruction, then the findings' "check this",
  blank lines between. Every condition is code's (`hooks._instruction`,
  asking `instructions.py`): the first `pending` instruction in the store's
  order -- the order the user approved them in, which is the plan's order
  of kinds -- whose facts still stand; the change check first
  (`instructions.drifted`: the hook walks the project, re-stamps the
  instruction's bound paths by the record's own rule, `baseline.stamp_of`,
  and compares them with the stamps at approval, and re-reads the
  criterion's goal version -- a bound file changed, added or gone, or the
  criterion reworded or dropped, marks the instruction `cancelled` with the
  reason, written to the store before anything else, and the next pending
  one is tried; the whole tree is not the scope, since a stop follows an
  edit); the one delivered is marked `delivered` with the instant and sealed
  before the answer goes out, so a state that cannot be written delivers
  nothing; and once (`instructions.ROUNDS`, equal to `findings.ROUNDS`,
  pinned: the planned rule's "once per finished task, never per edit").
  The words are `instructions.delivery_words`: `An instruction the user
  approved at a terminal (samt next, <when>):` (`samt lane` for the `lane`
  kind, whose change check re-stamps the files off the lane alone, since
  the task's own files change while the agent works; docs/boundaries/lane.md)
  then the approved text,
  whose last two lines are code's -- the attribution to the fact, with the
  pair's standing where it did not clear, and the bound (`-- change only
  ...; touch nothing else`) -- every line through `findings.sanitized`,
  never inside a code fence. **Never Samt's order**: the eleventh rule's
  "never an order" is reworded so -- an instruction the user approved at a
  terminal is the user's, and its first line says who approved it and when
  (decided 2026-10-19, question 5 of the plan). The hook calls no model and
  spends nothing here either; `samt next` says before its first question
  where approved instructions go (`cli.NEXT_DELIVERY`) and, where no stop
  hook is installed, that the text is there to copy by hand
  (`cli.NEXT_NO_HOOK`). Any failure in this part -- a store that does not
  read, a damaged seal, a goal the loader refuses, a walk that fails, a
  state that cannot be written, a bug -- is silence for this part and never
  touches the other two or the exit code. Copilot CLI reading Claude Code's
  file runs the hook twice per stop; the second run finds the state written
  and says nothing.
- **The stop hook's fourth input, in a round of the closed loop, is the
  report the round's check made**: its contradictions and broken guards,
  nothing about criteria not met (the agent's task is not the whole goal;
  question 2 of the plan). The round's answer is the block
  answer the other parts use, in this order: the round's first paragraph
  (`loop.HEADER`: `samt checked after your turn (round 1 of 3; samt check,
  <when>).`), the sync reason, the report's parts (`loop.report_parts`: `The
  report has a Done line the disk disproves, 2.1:`, the Done line behind a
  gutter, the verifier's detail beneath as `the disk: ...`; a broken guard
  the same under `The report has a guard that broke, 1.2:`), the approved
  instruction, the agents' findings -- each attributed, every piece of
  project text through `findings.sanitized`, times in UTC (a model reads
  them). Findings still go once each, and instructions only those the user
  approved, once.
- **A hook finds samt at run time, in one order, out loud**
  (`hooks.RESOLVE_ORDER`). It bakes at most one launcher path — `samt` on
  PATH at install, else the one beside the installing interpreter — and
  never a path under uv's or pipx's cache (`hooks.ephemeral`): a `uvx`
  environment is gone on the next release, and a hook that remembered one
  skipped silently on every commit after. When it runs it tries that
  launcher, then `samt` on the PATH of whatever ran git or the agent, then
  `uvx --from <dist> samt` only when the install itself was a uvx run
  (`SAMT_UVX`, the distribution name). Nothing found is one line naming what
  was tried — stderr for the pre-commit, the agent's own warning channel for
  a stop hook — and pass: never a block, never silence. The pre-commit
  script, every stop-hook line (`hooks.launch_line`, in sh and in
  PowerShell) and the status are generated from that one tuple, and the
  tests run the generated lines under `sh` and PowerShell against a scratch
  PATH on every OS. Bare `samt hooks` resolves the same order
  (`hooks.resolve`) and names the samt each hook would run and whether it
  is the one printing — a hook from an old clone's `.venv` is not broken, it
  is old, and the status says so.
- **One answer shape for every agent.** `samt hooks --stop-hook` blocks with
  exit 0 and `{"decision":"block","reason":"..."}` on stdout, which Claude
  Code, Codex CLI and Copilot CLI document under those names and Gemini CLI
  takes as the alias of its `deny`, and, since 2026-11-17, a
  `systemMessage` beside it or alone -- the user's line beside a round of the
  closed loop -- where the dialect documents one (Claude Code, Codex, Gemini
  CLI); on Copilot that line goes to stderr, its payload told apart by
  `sessionId`. Nothing else ever goes to stdout (Codex
  and Gemini both refuse plain text there) and the exit code is always 0 — a
  non-zero exit is a hook failure to some agents and a block to others, and
  the one thing the check must never do is block by accident. The root is
  `hooks.project_root` of the payload's `cwd`: the nearest directory upward
  holding PROJECT_STATE.md, else that cwd itself, where `stale()` is False.
  Each agent's stdin is a recorded fixture under `tests/fixtures/hooks/`,
  its fields as the tool's documentation listed them on the day in the
  fixture, and `hooks.STOP_ANSWER_KEYS` pins every answer to the documented
  set.
- **Detected, never assumed.** An agent is present when its home directory
  is on this machine (`~/.claude`, `~/.codex`, `~/.gemini`, `~/.copilot` or
  `$COPILOT_HOME`) or its directory is in the project (`.claude/`,
  `.codex/`, `.gemini/`, `.github/copilot/`); `hooks.detect` is pure over
  those three inputs. `--install` writes a stop hook for every agent
  present and the pre-commit always; a directory is created only for an
  agent found by its home or named with `--agent`; an agent absent on both
  counts gets a skip line, never a file. `--agent NAME` (repeatable) writes
  that one regardless, `--agent none` the pre-commit alone; it takes
  `--install`, so every line that names it says `samt hooks --install
  --agent NAME` (until 2026-10-25 the status rows, the install's skips and
  setup's question said `samt hooks --agent NAME`, which is refused). Setup's
  one hooks question is worded from the same detection (`hooks.question_words`).
- **Personal where the agent has a personal file, excluded from git where
  it has not.** Claude Code documents `settings.local.json` as gitignored
  and Copilot CLI documents `.github/copilot/settings.local.json` as "user
  specific"; those two are written as they are. Codex and Gemini document
  no personal project file, so Samt writes the project file and lists it in
  one marked block in `.git/info/exclude` (`hooks.EXCLUDE`) — git's own
  place for a local ignore, never `.gitignore`; removed with the hook. (The
  one `.gitignore` samt writes is the guide's, created when absent on its
  last screen's Enter, never edited -- the sync boundary; the hooks never
  touch it.) A
  plain folder has nothing to exclude and the file is just a file. A
  collaborator who receives one anyway is asked by the agent before it
  runs — Codex marks a new hook for review until `/hooks` trusts it, Gemini
  warns on a fingerprint it has not seen — and Samt neither can nor does
  pre-trust its own hook; the status line beside each says so.
- **The deny rule stops the ordinary agent, not a determined one, and it is
  Claude Code's alone.** Wherever Claude Code's Stop entry is installed —
  `--install`, or setup's "yes" — the plan also adds one `permissions.deny`
  read rule for Samt's sealed directory to `.claude/settings.local.json`,
  and `--uninstall` (or a later "no") removes exactly that rule and no
  other (`hooks.sealed_rules`). It is the same file, the same JSON
  round-trip, the same refusal on anything unrecognisable; a foreign deny
  entry is never touched and keeps its place, and "ours" is the current rule
  or one of its shape — a Read rule for a directory ending `samt/sealed` —
  so a rule written for a config directory that has since moved is replaced,
  never duplicated. The rule is written the way Claude Code reads an
  absolute path: a double leading slash, forward slashes, and on Windows the
  drive as a lower-case first component
  (`Read(//c/Users/me/AppData/Local/samt/sealed/**)`). Two rules where the
  directory sits behind a symlink (macOS's `/home`, a linked `~/.config`):
  the path as the platform rule spells it and the one it resolves to.
  Claude Code's permissions page says a deny rule matches when either the
  requested path or the file it resolves to matches, and that a rule
  written through a symlinked directory reaches the real location only
  from v2.1.268 — both spellings, so the deny holds on every build
  whichever it compares (found 2026-10-11 by CI on macOS, where a rule
  resolved alone named `/System/Volumes/Data/home/...`). What it is worth,
  said exactly: while the rule stands Claude Code will not read a sealed
  test with its file tools (Read, Grep, Glob, an `@` mention) or with the
  file commands it recognises in a shell (`cat`, `head`). It does not bind
  another harness, a script that opens the file itself, or an agent that
  edits the settings file first — the sealed directory's real protections
  are that it is outside the repo and outside every prompt and tool (see
  "The sealed boundary"). A lock on the door a well-behaved agent would have
  used, and described as nothing more. The other agents' ignore files are
  an idea in the ideas list, not a rule here. On screen it is the `claude
  file rule` (`hooks.FILE_RULE`, docs/boundaries/screens.md rule 8; "sealed
  read rule" until 2026-10-25): its status row says it `keeps Claude Code's
  file tools out of samt's sealed tests`, which claims no more than the
  paragraph above, and an install or an uninstall says `and the file rule
  added` or `removed`.

Bare `samt hooks` is the status: one row per hook (the pre-commit, a stop
hook per agent, the file rule), its words wrapped to 80 columns under the
label's column with a backtick-quoted command kept whole (decided
2026-10-25, step 8 of the plan, over the plan's "rows as they
are": rule 10 of the screens boundary), then `To change` and one command a
line (`hooks.TO_CHANGE`).

## The four dialects

Read on 2026-10-13 from each tool's own documentation; a cell that says
"not stated" is a page that did not say. Nothing here is inferred from a
third-party guide, and a live run with each agent is the user's to type on a
machine that has it — never CI's, which has none of them.

| | Claude Code | Codex CLI | Gemini CLI | GitHub Copilot CLI |
|---|---|---|---|---|
| source | code.claude.com/docs/en/hooks | developers.openai.com/codex/hooks | geminicli.com/docs/hooks/ and /hooks/reference/ | docs.github.com, Copilot CLI hooks reference |
| event | `Stop` | `Stop` | `AfterAgent` | `agentStop` |
| project file | `.claude/settings.local.json` (documented as gitignored) | `.codex/hooks.json` (excluded by Samt) | `.gemini/settings.json` (excluded by Samt) | `.github/copilot/settings.local.json` (documented as user specific), `version: 1` |
| the entry | `{"hooks":[{"type":"command","command":<sh>}]}` | the same, plus `commandWindows`: `powershell -NoProfile -Command "<PowerShell line>"` | the same, plus `"name":"samt"` | one hook dict: `type`, `bash`, `powershell`, `timeoutSec` |
| stdin | JSON: `session_id`, `cwd`, `hook_event_name`, `stop_hook_active`, ... | JSON: `session_id`, `cwd`, `hook_event_name`, `model`, `turn_id`, `stop_hook_active`, ... | JSON: `session_id`, `cwd`, `hook_event_name`, `timestamp`, `prompt`, `prompt_response`, `stop_hook_active` | JSON: `sessionId`, `cwd`, `timestamp`, `transcriptPath`, `stopReason`, `stop_hook_active` |
| to block | exit 0 + `{"decision":"block","reason"}` (or exit 2 + stderr) | exit 0 + the same JSON; "plain text output is invalid for this event" | exit 0 + `{"decision":"deny"}`, `block` an alias; no plain text on stdout | exit 0 + the same JSON; exit 2 is a warning, other non-zero fail-open |
| the not-found line | `systemMessage` in the JSON | `systemMessage` | `systemMessage` | stderr with exit 2 ("surfaced to the user", "the run continues") |
| loop guard | `stop_hook_active`; eight continuations cap | `stop_hook_active` | `stop_hook_active` | `stop_hook_active`; eight continuations cap |
| before a new project hook runs | nothing stated | review and trust through `/hooks`; project hooks load only when the `.codex/` layer is trusted | fingerprinted; a changed name or command is a new, untrusted hook | not stated |
| the shell | `sh -c`; Git Bash on Windows | not stated; `commandWindows` is the Windows override | not stated; on Windows the sh line needs Git Bash | the `bash` field and the `powershell` field |
| the session id (read 2026-11-17) | `session_id` | `session_id` ("Current Codex session id") | `session_id` | `sessionId` |
| the timeout key (read 2026-11-17) | `timeout`, seconds, default 600 | `timeout`, seconds, default 600 | `timeout`, milliseconds, default 60000 | `timeoutSec` (Samt wrote 30 until 2026-11-17) |
| what Samt writes there | `"timeout": 900` | `"timeout": 900` | `"timeout": 900000` | `"timeoutSec": 900` |
| the user's line on an answer that does not block | `systemMessage` ("Warning message shown to the user") | `systemMessage` ("Surfaced as a warning in the UI or event stream") | `systemMessage` ("Displayed immediately to the user in the terminal") | stderr |

Two caveats. Gemini CLI's pages carry a banner that it "was replaced by
Antigravity CLI on June 18th, 2026" for some tiers; the dialect is built
against the documentation that exists for the tool named Gemini CLI. Copilot
CLI also reads `.claude/settings.local.json`, so a project with both files
runs Samt's check twice per turn — both answers are the same line and
`stop_hook_active` is true for both on the continued turn, so the cost is one
duplicate line, and the status says so beside Copilot's (the findings go
once: the second run finds them counted).

`hooks.py` imports no LLM and not the proposer; for the findings it imports
`findings` (the store) and `measure` (the pair's standing), for the
instructions `instructions` (the store and the change check), `snapshot` and
`reads` (the walk and the digests the stamps are made of), for the closed
loop `loop` (the count and the words), none of which reaches a provider,
and never `agents`, `deep` or `proposer` (a test pins it, `instructions`
included): the round's paid work is `cli.py`'s, handed in as a callable,
and so is the newest report on record that the line after the last round
names what is still open from (`cli.loop_newest`): `cli.py` stays the one
module that opens the history.

Writing the timeout key changes every installed entry, so the next `samt
hooks --install` says `samt's stop hook brought up to date`. Gemini CLI
fingerprints a hook's name and command (the table above), neither of which
changes, so it should not ask again; Codex's page does not say whether a
changed hook is reviewed again.
