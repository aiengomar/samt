# The next boundary (`samt next`, `instructions.py`)

Samt knew three things it never turned into a sentence a coding agent could
act on: what is wrong (a Done line the disk disproves, a guard that broke, a
criterion of an earlier phase that fails, a finding of `samt agents`), where
the project drifted, and which criterion of the current phase is next. `samt
next ROOT` turns each into an **instruction** -- one task for the user's
coding agent, bounded to one criterion and its files -- shown to the person
one at a time and sent only after they approved that exact text
(the plan, the six decisions of 2026-10-19 and the six answers of
the same day; built 2026-10-19 as step 5 of the plan). The module
is `instructions.py`, not `next.py`: `next` is a builtin's name, and the plan
left the choice open. The planned rule it closes: *the next-instruction hint
is guidance, not a block; it fires once per finished task, never per edit.*
Its rules:

- **The verifier alone issues verdicts; an instruction is not a claim.** The
  writer's one strict tool is `write_instruction` with the one field `text`
  (`instructions.tool_schema`): no path, kind, criterion, evidence, claim,
  confidence or verdict has a field to go in, pinned. Nothing here reaches
  `admit_claim`, the `Report`, `--json`, `history.Entry` or an MCP result:
  there is no field for an instruction anywhere, pinned. The checks `samt
  next` runs first are `full_run`, unchanged; their report is recorded as
  `samt check` would, said on stderr in one line naming every problem it holds
  (`report.summary_line`) last in the result, once (decided 2026-10-25), and
  printed on stdout under `--details` -- the same bytes as `samt check`, pinned
  (decided 2026-10-21, question 1 of the plan; this sentence
  amended with its step 7, 2026-10-24) -- and the command's own exit code is
  0 once the question was answered, whatever the checks or the calls did. A
  hook that wants the checks' exit code runs `samt check`.
- **Three kinds, in this order: errors, drift, next steps** (decision 6),
  and within errors the proven before the raised (decided 2026-10-19). The
  table is closed (`instructions.KINDS`): `contradicted` (a CONTRADICTED
  claim, in the report's order), `guard-broken` and `behind` (a `[guard
  BROKEN]` line, a `[NOT met]` criterion in a phase before the current one,
  in the goal's order), `not-as-claimed` and `cannot-fail` (findings of the
  newest complete stored `samt agents` run, current on the goal, in the
  run's order), `drift` (the same run), `next-step` (the current phase's
  `[NOT met]` criteria, in the goal's order). One criterion gets one
  report-based instruction: a criterion the report fails as an error is
  not also a next step. A finding on a criterion the report fails is a
  second candidate with its own facts, said to be about the same
  criterion. Never a ranking: the order is the plan's and the goal's.
  An eighth kind, `lane`, is never a candidate here: `samt lane` builds it
  from the template alone, no model, when the owner sends the coding agent
  back to a task's lane, and it is stored and delivered as every approved
  instruction is (docs/boundaries/lane.md, 2026-12-21). An approval here
  also opens that instruction's lane, where the project watches for drift.
- **Every fact is code's, and the facts are the table's**
  (`instructions.Fact`, `candidates`). The report is this run's own, never
  history (decided 2026-10-19, question 1). `unclear` findings are set aside
  with a line naming FINAL_RESULT.md (a criterion with two readings is the
  user's to reword), `untouched` findings with a line (goal no work went to
  is a next step already; where the record has a current-phase criterion as
  an `untouched` candidate, its next-step facts say so). A finding on an
  older goal is set aside with the store's note. The checks failing after
  the question is one line: proven errors and next steps are then none, the
  raised errors and the drift still come, and the picture says the checks
  could not run.
- **Bounded to one criterion and its files; a drift to its cited path
  alone** (decision 4; question 2). The criterion's files are what the
  record of work attributes to it (`baseline.attributed`: the paths its own
  words name in backticks and the paths of the evidence this run checked for
  it), the cited path of a finding among them; a directory covers the files
  under it (`baseline._within`). A criterion that names no file and whose
  evidence named none has no bound, gets no instruction, and is said
  (`instructions.NO_BOUNDS`). A criterion with a bound that quotes a test
  command naming no test file is also bounded to where its tests go
  (moved 2026-11-21, from a trial: "change only notes/cli.py; touch nothing
  else" under an instruction that `uv run pytest` pass, which needs a test
  file): `instructions.test_places`, beside each bound source file for a
  runner that keeps tests there (`BESIDE`: `go test`, `npm test`), else its
  directory (`TEST_DIRS`, else `tests`) -- words, stamped `ABSENT` when
  nothing is there yet. A TODO placeholder is never a candidate; a
  `guard:` line only when BROKEN. The user may widen the bounds at an edit,
  shown and confirmed (below).
- **A pair's standing does not exclude a finding** (decided 2026-10-19,
  question 3). A finding from a pair below the bar, cleared once or never
  measured is a candidate; one plain sentence stands under its instruction's
  title on the screen (`cli.NEXT_FROM_BELOW` with `NEXT_STANDING`'s words,
  one per standing and true for each: `this finding is from agents and a
  judge that are not measured on the sample projects`; a body line, never a
  `warning:`, saying nothing of delivery, since an instruction the user
  approves is delivered whatever the standing -- decided 2026-10-24, step 7
  of the plan) and inside the delivered text's attribution line
  (`cli.JUDGE_STANDING`'s words, on the wire and unchanged: `this finding
  comes from a pair that measured below the bar on the sample projects`).
  The round count is not
  read either: a finding already handed over as "check this" may still
  become an instruction, since the two say different things.
- **The writer proposes a text; code checks it; a person reads it.** One
  model call per instruction, through `proposer.complete` alone, to the
  project's destination as `proposer.resolution` gives it (never the judge:
  writing a sentence from a picture and given facts is the proposer's kind
  of task). The writer is shown Samt's whole picture (decision 3 as changed
  2026-10-19: the goal with its principles as `agents.goal_text` renders it,
  pinned equal; this run's report as `report.render_text` prints it; a
  summary of the newest stored agents run with the pair, its standing and
  one line per kept finding; the same bytes on every call of a run) and then
  the one instruction's facts (`instructions.picture`, `facts_text`), the
  cited line and the Done line behind a gutter. Output cap
  `instructions.MAX_TOKENS` (512). No file text is sent beyond the lines the
  report and the store already hold, and the screen says so.
- **Code's checks on the text, the model's and the user's alike**
  (`instructions.check`, in order, the first failure the problem): (1)
  sanitized by `findings.sanitized`'s rule line by line, never cut -- what is
  checked is what would be delivered; (2) the cap, `INSTRUCTION_LINES` (8)
  and `INSTRUCTION_CHARS` (800), empty a failure; (3) the same criterion --
  a keyed instruction names its key at least once and no other key of the
  goal, a drift names none; (4) every bound named (a file by `same_tail`,
  the verifier's join; a directory by its name or a path under it; a bare
  word names only a bound it equals) and no listed path outside the bounds
  (a token that matches no listed file is prose), no absolute path, no `..`;
  (5) no verdict word. The fact's own quoted pieces -- the criterion's text,
  the Done line, a detail, the concern, the cited line -- are the project's
  words, not the writer's: a path or a verdict word inside one is not the
  text naming it; and the two input files are not files an instruction
  bounds (a CONTRADICTED instruction names the Done line it rests on). A
  text that fails is never shown; the template is, with one line naming
  the check (`the model's text failed: names src/other.py, outside the
  instruction's bounds; the template is shown`). On the user's edit a listed
  path outside the bounds is not a failure but the confirmation of the
  bounds as they would be (`bounds: src/auth.py, and now src/session.py`);
  on yes the bounds are those and the bound line is regenerated, on no the
  edit is asked again. The other checks still apply to the user's words.
- **Two lines are code's on every instruction, never the model's, never
  editable**: the attribution (`-- rests on: the report of <when> has 2.1
  CONTRADICTED: PROJECT_STATE.md says done and the disk disagrees`; `--
  rests on: Samt's conformance agent raised this and the judge kept it (samt
  agents, <when>); an opinion, nothing Samt reports depends on it[; <the
  warning>]`; `-- rests on: the report of <when> has 3.2 as not met`) and
  the bound (`-- change only src/auth.py and tests/test_auth.py; touch
  nothing else`; a CONTRADICTED instruction's adds `and that Done line in
  PROJECT_STATE.md`, since a Done line that no longer claims what the disk
  disproves is the other way to end a CONTRADICTED). Decision 4's "says not
  to touch anything else" is therefore code's sentence whatever was
  written, and check 4 keeps the text inside it.
- **The template is the whole instruction when the model is not asked**
  (`--template`), fails (a provider error, a timeout, a reply that is not
  the tool, a hold from the ledger) or fails a check: one fixed shape per
  kind (`instructions.template`), filled from the same facts, carrying no
  verdict word except where it attributes one to the report
  (`report_sentence`: `The report of <when> has that line CONTRADICTED`,
  the one sentence check 5 allows), and passing its own checks by
  construction -- pinned over every golden's recorded report and every kind.
  The template does not tell the agent to write a Done line for a next step:
  that is the note's job (`notes.py`).
- **The price before every call; a person at a terminal.** The screen
  (stderr, flushed, before the one question) is the shape of
  docs/boundaries/screens.md since step 7 of the plan
  (2026-10-24): the title `samt next: writes instructions for your coding
  agent from what samt found` (`cli.NEXT_TITLE`) and the four items --
  `Does:` what the checks will do (their model call, the test commands, the
  probes) and then one call per instruction, each priced before it, with
  how many samt can already name from the store and the last recorded run;
  `Model:` the model with its provider and base URL (`cli.model_item`);
  `Sent:` the checks' outline and, per instruction, the report and the goal
  with the picture's size (the newest recorded report's, said as such, or
  the goal's alone when none is recorded) and its facts, no file text beyond
  the lines the report and the store already hold; `Cost:` the most the
  calls can cost (`cli.cost_words`: the picture plus the facts at
  `CHARS_PER_TOKEN`, every output at 512, the checks' call with them, at the
  price the provider lists now or the one typed) and today's spend. Beneath
  them, where approved instructions go (`cli.NEXT_DELIVERY` where a stop
  hook is installed, `NEXT_NO_HOOK` where none is;
  `hooks.stop_hook_installed`); under `--details` the picture in tokens and
  how the most was counted (`measure.ceiling_words`). Then the question
  `Run the checks and write? [y/N]` -- or, within today's budget, the line
  that it starts (`cli.budgeted`, since 2026-11-16, item 3 of
  the plan). That first figure counts only the
  instructions known before the checks; where the checks find more and
  what they cost no longer fits, `Write them? [y/N]` is asked before the
  first is written (`NEXT_MORE_QUESTION`), so a skipped question never
  overruns the budget. Each instruction's approve, edit or delete is never
  covered by the budget: an instruction is the user's order. After the
  checks, their one line; then
  `To write`: the candidates in the plan's order, each its kind in the
  user's words (`instructions.screen_kind`; `kind_words` keeps serving the
  writer's facts, on the wire) and its criterion, under a line per
  source -- `from the report`, and `from samt agents` with when they ran
  and how the agents and their judge behind any finding did on the sample
  projects (`instructions.to_write_rows`, `cli._agents_source`; item 18 of
  the plan) -- what the store says
  since the last run, what was set aside and why, and the most the calls
  can cost now that the count is known -- and the writing starts: there is
  no second question (decided 2026-10-21, question 4; the first question's
  words and each call's line are the consent). Per instruction, its title
  (`[1 of 2]  a Done line the disk disproves, 2.1`), the sentence on agents
  that did not clear the bar, `hold_reason` with the trust file read
  afresh, the call's line (`cli.session_call`, as the draft and `samt seal`
  say each call of a session: `calling <model>: call 1 of at most 2; at
  most $0.01, ...; today $0.00 so far`), the call, the checks, the text
  whole between marker lines, and one question with four answers -- `a`
  approve, `e` edit (a paragraph, Enter on an empty line ends it, as
  `draft.describe` reads one, pinned), `d` delete, Enter stops
  (`NEXT_STOPPED`). Last, `Result` (rule 2): how many the model wrote and
  how many were samt's fixed text with each reason, said only when there
  were some; how many were approved, deleted and not reached; the notices
  and the ledger's lines; where the checks were recorded; the checks' line,
  the one place it is said. The store's path is said under `--details` and in `samt history`.
  Needs a terminal (`setup.interactive`); refused off one, under `samt
  pause`, on a loader error, and without a key where the checks or the
  writer would call a model (`--template` makes the writer free; the checks
  still call one where the goal is not anchored end to end), each before
  anything is spent, exit 2, the refusals in `screen.SAID`'s words. Every
  writer call is one ledger line of the new kind `next` (`ledger.KIND_WORDS`:
  `next instruction call`); the checks' is `propose`. Automatic mode changes
  nothing: there is no automatic `samt next`. (Nothing runs `samt next` on
  its own; only its first question is skipped within today's budget, for a
  person who started it.)
- **The store is code's, sealed, outside the repo** (`instructions.write`,
  `read`, `pending`, `mark`): one file per approved or deleted instruction
  under `<config>/samt/next/<project key>/`, sealed as the findings store is
  (`baseline.seal_document`), pruned to `KEEP` (`history.KEEP`, pinned).
  Outside the repo because the hook delivers from it: a file of
  instructions inside the project could be committed and delivered to the
  next clone's coding agent, an injection path with a better disguise than
  a finding; outside it, sealed, a file written by anything but Samt reads
  as no instruction. Each holds its id (the sha256 of the kind, the fact's
  identity -- where it is and its quoted line or detail, never its instant
  -- and the goal version, so the same fact makes the same id and a deleted
  candidate is recognised while its fact stands and returns when the fact
  changes), the kind, the criterion's numbers, the bounds (the user's
  additions included), the fact, the goal version (`findings.version_of`'s
  rule), the approved text byte for byte with the two appended lines,
  whether it is the template or the model's with the model's destination,
  the stamps of the bound paths at approval (`baseline.stamp_of` over the
  walk's listing, so a directory bound stamps its files), the state --
  `pending`, `delivered`, `cancelled`, `deleted` -- with the instant of each
  change and a cancellation's reason. Never a verdict, never file text
  beyond the stored cited line and the quoted Done line. Display and
  diagnosis only: nothing in the pipeline reads it, `history.Entry` cannot
  hold one, `samt history` says only where it is kept (`kept_line`). The
  window's Next pane shows the store as `samt next` reads it back and runs
  the command's flow word for word (`cli.next_body`), after the same four
  items and question (step 9 of the plan; until then
  `samt watch` showed nothing of it and gained no key); nothing else in
  the window reads the store. `samt next` reads it back
  before it proposes: instructions delivered or cancelled since the last
  run are said once (`reported`), a cancelled one is a candidate again from
  the facts as they are now, a pending one is said and not proposed again,
  a deleted one is not proposed again while its fact stands.
- **An approved instruction is the user's order, carried through Samt's
  channel, never Samt's** (decided 2026-10-19, question 5). Its first
  delivered line says who approved it and when (`An instruction the user
  approved at a terminal (samt next, 2026-10-19 10:02Z):`). The delivery
  is the stop hook's third part, the twelfth rule of the hooks boundary:
  the first pending instruction in the store's order, once
  (`instructions.ROUNDS`, `findings.ROUNDS`, pinned equal), after the change
  check (`instructions.drifted`: the bound files re-stamped and compared,
  the criterion's goal version re-read; a bound file changed, added or
  gone, or the criterion reworded or dropped, marks it `cancelled` with the
  reason and the next is tried -- decision 5, its scope the bound files and
  the criterion's text, question 4), marked `delivered` and sealed before
  the words go out, every line through `findings.sanitized`, never in a
  code fence; the hook calls no model and spends nothing. The order in the
  answer: the sync reason, the instruction, the findings' "check this".
- **No workflow imposed.** Samt proposes a sentence; the person decides
  whether it goes; the agent decides what to do with it; nothing in Samt
  changes when nobody acts, and Samt never waits for an answer. Nothing new
  for the user to keep: the store is code's. A plain folder runs all of it:
  no Git anywhere in the path.
- **No bar and no standing of its own** (the plan,
  "Measurement"): nothing happens without a typed approval of the exact
  text, after the person read it, so the gate is the reading. What stands
  instead: the recordings the user types (`SAMT_RECORD=1`, one per kind
  the goldens can carry, under `tests/fixtures/next/<kind>/<destination
  slug>.json`, replayed offline through the body the command runs,
  `cli.write_instruction`, each pinned to pass the checks and to rest on
  the fact the goldens yield today, and shown beside its template --
  `tests/golden/test_next_recorded.py`, step 4 of the plan, recorded
  2026-10-20 on `openai/gpt-6-luna`: six kinds, all six the model's text;
  `behind` has no golden and cannot, since the current phase is the first
  incomplete one, pinned), the fallback counted and said on the result's
  first line (`2 instructions written by the model, 1 shown as samt's fixed
  text (...)`), and
  the facts gated where they come from (the verifier, the report, the
  pair's standing said inside a finding's instruction).

`instructions.py` imports `baseline` and `findings` for the seal and the
store, `report` for the tags and `loader` for the two input files' names,
and nothing that reaches a provider, spawns a process or judges -- not
`proposer`, `agents`, `deep` or `verifier` (pinned). `hooks.py` imports it
beside `findings` and `measure`, and the hooks' import pin covers it;
`cli.py` alone runs the writer, through `proposer.complete`.
