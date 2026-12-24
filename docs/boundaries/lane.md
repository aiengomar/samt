# The lane boundary (`samt lane`, `lane.py`)

`samt next` bounds one task to one criterion and its files. Nothing watched
the other side: the files the task was not meant to touch. A coding agent
told "change only src/auth.py" that also rewrote src/db.py, deleted two
tests and edited the file a `guard:` line protects was drifting, and the
owner learned it from the next full check at best. A **lane** is a task's
goal line and the files it may change; Samt counts, by plain code, the
files changed **off the lane** since it opened, tells the owner when that
count reaches a limit, and offers three choices. Built 2026-12-21. Its rules:

- **Optional, and off until the owner turns it on.** One question in `samt
  setup`, one key, Enter is yes: `Watch for drift? Enter is yes [Y/n]`
  (`setup.LANES_QUESTION`; the everyday word here, *off the lane* in every
  line after it, since `drift` is also a kind of `samt next` and of the
  agents' scope specialist, and there it is a model's opinion). The guide
  on a folder not set up (the window's, `samt init --write`'s and `samt
  setup`'s from the key screen) asks the same question as a screen of its
  own just before *Ready* (`cli._guide_drift`): rows `y` and `n`, one
  press in the window, the mark on `y`; the answer is recorded only with
  the setup, so `n` at *Ready* records nothing; *Ready*'s `c` (line by
  line) takes that answer as given and does not ask it again (found
  2026-12-22: asked twice in one `samt init`). `--lanes`
  and `--no-lanes` off a terminal; the answer is `trust.Consent.lanes`,
  None for an entry never asked, which is off, and left out of the
  fingerprint while None, as the timeout is. A project that never answered
  prints what it printed before, byte for byte; `--json` says `"lane":
  null` (pinned over every golden).
- **It opens on its own; nobody writes one by hand.** When the owner
  approves a `samt next` instruction on a project that watches for drift,
  its lane opens in the same act (`cli.open_lane`): the instruction's
  criterion, its bounds as stored (the owner's added paths included), the
  sha256 of every file the walk lists and the test functions of each file
  that has some (`languages.count_tests`), stamped at the instant of
  approval. A `drift` instruction (no criterion) opens none. Opening a lane
  closes the one before it: one lane per project, said in one line. `samt
  lane ROOT P.C [PATH]...` sets one by hand, the files the criterion names
  when no path is given (`lane.files_of`, `instructions.bounds_of`'s rule
  without a run's evidence); a guard, a TODO placeholder or a criterion that
  names no file is refused. `samt lane` is optional: the whole loop works
  without typing it.
- **Three measures, all code, no model, no process, no Git**
  (`lane.measure`). Digests of the walk against the lane's start, as
  `baseline.diff` compares, a file not written since the lane opened not
  read again (`lane.digester`). *A lane licenses a change, never a loss.*
  **Tests**: a file that had a test function when the lane opened, gone or
  with fewer test functions, anywhere -- in the lane too; changed with its
  count unmoved or not countable (mid-edit, no outline), outside the lane
  only; one that only grew is listed and never counted. **Guards**: a file
  a `guard:` line names in its own words (`models.named_paths`), changed
  outside the lane: touched, never broken -- only the report says broken.
  **Outside**: any other file added, changed or removed outside the lane.
  Each file counts once, in the first of the three. PROJECT_STATE.md is
  never off a lane; FINAL_RESULT.md is, unless the lane names it. A file
  the walk did not list because it was cut short is not called removed
  while it is on disk.
- **The goal line is printed as the report prints it**
  (`models.criterion_words`, since 2026-12-22): markdown's emphasis stars
  off outside backticks, and a leading number that is the criterion's own
  key dropped -- `4.1 **4.1** Wire...` read twice -- in `samt lane`, the
  instruction `b` builds and every `samt next` template. The lane stores
  the goal's words as written, and its version digest is theirs.
- **The angle is a count, never a verdict.** The number of files off the
  lane, always printed with its unit and its three counts, never a bare
  number, a weight, a degree or a percentage. It sits on no claim and in no
  phase (`Report.lane`, beside them), changes no verdict, tag, count or
  exit code, and carries no verdict word (pinned: the planted and complete
  goldens print the same bytes and exit the same with a lane at 0 and at
  40 files off). `LaneView` has no confidence, score or probability field.
- **Two triggers, the owner's.** The alert is said when the angle reaches
  the project's limit (`trust.LANE_LIMIT`, 3, unless `samt setup
  --lane-limit` or `samt lane --limit` set one, 1 to 999), and at once,
  whatever the limit, when an existing test is gone or lost test functions
  (`LaneView.alert`: `limit` or `test`). A test file only edited outside
  the lane counts toward the limit like any file.
- **The alert is the owner's, never the agent's.** On `samt check`'s
  stderr, after the result section (`cli.lane_alert`: `samt: lane 2.1: 4
  files changed off the lane since ...`; a test file gone or with fewer
  test functions is said apart, since it counts in the lane too --
  `lane 2.1: 1 test file lost tests, 2 other files changed off the lane`,
  `lane.counted_words`, since 2026-12-22 -- then the files -- tests, then guards,
  then the rest, six named -- and the choices), never on stdout beside the
  report; on `samt lane`. Never in the stop hook's answer, the pre-commit's
  output, an MCP result (the pipeline never sets `Report.lane`, so MCP's
  `report` carries `null`, pinned), the agent note or PROJECT_STATE.md.
  An agent that runs `samt check` itself reads stderr as it reads every
  verdict: that is the agent pulling, not Samt sending.
- **Three choices, one key each; nothing is sent on its own.** `samt lane`
  at a terminal asks `Send the agent back, widen the lane, or ignore? Enter
  leaves it [b/w/i]`. **w** adds every file off the lane to its files.
  **i** takes them out of the count at their digest now (`Lane.ignored`):
  changed again, a file counts again. **b** builds a `samt next`
  instruction of the kind `lane` (`instructions.KINDS`' eighth, which
  `samt next` itself never proposes) from the template alone, no model
  (`lane.back`, `instructions.lane_text`): the criterion, the lane's files,
  the files off it to put back (as many as fit the instruction's cap, tests
  first, the rest said as left out), the tests to restore, and code's two
  lines -- `-- rests on: samt counted 4 files changed off the lane of 2.1
  since ...; a count of changed files, not a check` and `-- change only
  <lane>, and to put them back <files>; touch nothing else`. Shown whole,
  checked by `instructions.check` like every instruction, then approve,
  edit or delete as in `samt next`. Approved, it is stored pending in `samt
  next`'s store and delivered once by the stop hook (the hooks boundary's
  twelfth rule, unchanged but for one thing: a `lane` instruction's change
  check re-stamps the files off the lane alone, since the task's own files
  change while the agent works; its delivered first line names `samt
  lane`). Deleted or stopped, nothing is stored and nothing goes. Leaving
  the alert unanswered changes nothing; Samt never waits and never blocks.
- **A lane may move to the criterion the files belong to, on the owner's
  yes** (since 2026-12-23). An owner who hands the agent the next task by
  hand leaves the lane on the last one, and good work reads as drift. When
  every file off the lane, apart from tests gone or with fewer test
  functions, is named by the words of one and the same other criterion
  (`lane.belongs`, over `files_of`; never a guard or a TODO placeholder),
  `samt lane` at a terminal says so with the goal's own line and asks,
  before the three choices, `Move the lane to 4.2? Enter leaves it [y/N]`.
  Enter, `n` and end of input write nothing, and the three choices follow.
  Where several criteria match, a Done line written since the lane opened
  chooses if the new lines name exactly one of them, else nothing is
  offered: a Done line is the agent's testimony, so it only chooses among
  criteria that match, and is never why one is offered (`Lane.done` keeps
  the lines' digests from the opening; a lane without them has none known).
  The match says whose words name the files, never that the work is done.
  **Yes** gives the lane that criterion's goal line, version and files
  (`lane.move`). *Its start stays*: a test lost before the move still
  alerts after it. The files already changed for the criterion moved from
  are set aside at their digest now, as an ignore's, and said before the
  question (`lane.set_aside`); a test file that lost functions, or whose
  functions cannot be counted, never is. A pending instruction to return to
  the lane is cancelled, since it would undo the work moved to; a pending
  `samt next` instruction is not. Recorded as a decision with both
  criteria: `moved <when>: 4.1 -> 4.2 (<files>)`.
- **Which criteria name a file is shown, and does nothing.** `samt lane`
  prints `named by 4.2` or `named by no other criterion` beside each file
  off the lane (`lane.named_by`), a partial match included, which gets no
  offer. It changes no count and no alert. `samt check` cannot ask, so its
  alert only gains the line `samt lane can move the lane to 4.2`, from the
  same `belongs`, exactly when `samt lane` would offer it.
- **Every change is the owner's at a terminal, and recorded.** Opening by
  hand, `--widen`, `--close`, `--limit`, the move and the three choices need a
  terminal (`setup.interactive`) and are refused off one with exit 2 and
  nothing written: an agent that could move its own lane would have none.
  Off a terminal `samt setup` may turn the watch on or lower the limit,
  never turn it off or raise the limit (`setup.raises`: the watch is on the
  agent, so those are the raises). Protection 8's known limit holds -- a
  harness that allocates a pty passes as a person -- so every widen, ignore,
  move and send-back is recorded with its instant and shown by `samt lane` and
  `samt history`. `samt lane` and `samt lane --json` read from anywhere.
- **The store is code's, sealed, outside the repo** (`lane.read`, `write`,
  `close`, `widen`, `ignore`, `move`, `backed`): one file per lane under
  `<config>/samt/lanes/<project key>/`, sealed as the next store is
  (`baseline.seal_document`), pruned to `KEEP` (the next store's, pinned
  equal). Outside the repo for the reason the findings and next stores
  are: a lane file the agent could write -- a lane widened to everything,
  an ignore it typed itself -- would end the count; a file not written by
  Samt reads as no lane. Digests and test counts, never file text.
- **Kept in history, never in the state file.** `samt history` prints a
  section `lanes` (one line per lane, one per decision) and `--json` a key
  `lanes` (no stamps), and says where the store is kept; a full run's
  history entry carries the lane in its report. Nothing in the pipeline
  reads any of it. PROJECT_STATE.md is never written.
- **No workflow imposed.** Nothing new to keep: the lane is code's, opened
  by an approval the owner already gave. A project that never turns it on
  is checked as before.

`lane.py` imports `baseline`, `instructions`, `languages`, `reads`,
`screen`, `trust`, the loader's two file names and models, and nothing that
reaches a provider, spawns a process or judges -- not `proposer`, `agents`,
`deep`, `verifier` or `history` (pinned). `cli.py` alone composes it with
the report, `samt next` and `samt history`; `setup.py` reads only the limit
constants from `trust.py`.
