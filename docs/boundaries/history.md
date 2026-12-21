# The history boundary (`samt history`, `history.py`)

A monitor that forgets every run cannot say when something broke. Each
completed full report is appended to `.samt/history/` and read back by
`samt history` — one line per run, one criterion's timeline, and the run each
CONTRADICTED first appeared in. The whole feature rests on one rule:

- **The verifier never reads history, and neither does anything else in the
  pipeline.** A past verdict that shaped a present one would make Samt trust
  itself instead of the disk — the exact failure it exists to expose. This is
  structural, not promised: `.samt` is in `snapshot.SKIP_DIRS` (so the walk
  never enters it and the model is never shown it), the loader reads the two
  input files only, and `cli.py` is the one module that may import
  `history.py`. Four tests pin it, including the one that matters most: a
  `planted` golden project with a history full of VERIFIED entries still
  prints its expected report byte for byte, and `complete` with a history full
  of CONTRADICTED still prints its own. `samt check` does open the directory now,
  for the notices below — after the `Report` exists, frozen, and only to
  print lines beside it. The rule did not move: nothing read from history
  can reach a claim, a check, a verdict, a tag, a count or an exit code.
- **An entry is the report plus the circumstances, and nothing else.** The
  `--json` payload (so `schema_version` says which contract it was written
  under), the UTC instant, the source (`cli` or `watch` — the schema admits no
  third), HEAD's commit when there is one, whether `--run-tests` was on, the
  model that proposed, the tokens the provider counted and the cost it
  reported (`cost`, optional, so every entry written before it parses), Samt's
  version, and the stamps of the test files the goal's commands name
  (`files`, optional for the same reason — see the tamper notice). Never the
  key, never the snapshot, never the proposal's dropped claims, never a
  file's contents. `Entry` forbids extra fields.
- **Only a fresh proposal judged is recorded here**: `samt check` and `shift+c`
  (or `--run`) in the window, and the pre-commit's run in Automatic mode,
  through `cli.record`. Not a re-check, not the MCP tools or chat — everything
  that goes through `pipeline` records no *report* — and not a run that
  produced no report. The *ledger* is a different file with a different rule:
  every model call and every command, wherever it ran, one line each with its
  cost, beside the trust file outside the repo (see "The consent boundary").
  It holds no verdict, so nothing in the pipeline reading it would matter,
  and nothing in the pipeline reads it either. What the two views say, since
  step 8 of the plan (2026-10-25; docs/boundaries/screens.md
  rule 9): the run table keeps its columns, its tokens with a separator at
  every thousand (`21,837/612`) and its cost in prose money (`$0.04`, and
  `under a cent` below it, decided that day so a priced run never reads as
  free; the exact figure stays in the entry); `samt history --spend`
  (`ledger.render_days`) is a title naming the project and the window, the
  table indented beneath it (`model calls`, `test commands`, `tokens in /
  out` with separators, `cost` at four decimals, `typed` only when a typed
  price was used, `unpriced`), then what the figures are -- the provider's,
  the calls with no price, the reasoning, the SDK's attempts sent again (`1
  attempt`, never `1 attempts`), an investigation's reads by day -- and the
  ledger's path last.
- **The record of work is not history** (`baseline.py`, step 1 of
  the plan). At `cli.record`'s moment, after the report is
  frozen, a project with a `samt agents` baseline also gets one line in
  `<config>/samt/record/<project>/`: for each criterion, its goal version
  and the stamps of the files attributed to it -- the paths its own words
  name in backticks and the paths of the evidence the run checked for it,
  whatever the verifier said of them. Never a verdict, a tag or a count;
  outside the repo and sealed, because it decides which criteria `samt
  agents` may call untouched; not written at all while there is no baseline
  (decided 2026-10-16), so a user who never runs `samt agents` gets no such
  file. A record that cannot be written is a line on stderr, as history's
  is. Nothing in the pipeline reads it or the baseline, and `samt history`
  only says where they are kept.
- **The agents' store is not history either** (`findings.py`, step 3 of
  the plan, 2026-10-17). A run of `samt agents` is one sealed
  file under `<config>/samt/agents/<project>/` -- what the judge kept, which
  role failed, how many findings went unchecked -- outside the repo, where a
  committed findings file could not reach the next clone's coding agent.
  `samt history` prints a section `agents' findings`, one line per stored
  run (when, the destinations, complete or which role failed, how many
  kept), and with `--json` a key `agents` beside the entries; a file whose
  seal does not match is a warning and no line. Never in `history.Entry`,
  which stays verdicts and circumstances, and read by nothing in the
  pipeline.
- **`samt next`'s store is not history either** (`instructions.py`, step 5
  of the plan, 2026-10-19). An approved or deleted instruction
  is one sealed file under `<config>/samt/next/<project>/`, outside the
  repo for the reason the findings store is; `samt history` says only where
  it is kept (`instructions.kept_line`, one line beside the baseline's; no
  section -- `samt next` lists the store's state itself), and `--json` has
  no key for it. `samt next` runs the checks itself and records that run
  through `cli.record` as `samt agents` does: a history entry like any full
  run's, never an entry that holds an instruction.
- **The lanes are not history either** (`lane.py`, 2026-12-21). A lane
  -- a task's goal line and files, the stamps of every file when it opened,
  and the owner's widenings, ignores and send-backs -- is one sealed file
  under `<config>/samt/lanes/<project>/`, outside the repo for the reason
  the findings store is. `samt history` prints a section `lanes`, one line
  per lane and one per decision, and with `--json` a key `lanes` with no
  stamps, and says where the store is kept. A full run's entry carries the
  open lane inside its report (`Report.lane`, display beside the verdicts);
  nothing in the pipeline reads it (docs/boundaries/lane.md).
- **Writing it can never change an outcome.** `record` returns lines to say
  and raises nothing; a failed write is a stderr note or a footer line, with
  every verdict and exit code exactly as they were. One file per run, written
  temp-then-`os.replace`, pruned to `history.KEEP`; the trend says what the
  window still holds. Only inside the project (the security review of
  2026-11-25, L1): a `.samt` or `.samt/history` that is a link or a
  junction, or resolves outside the root, is refused as a failed write
  (`history._inside`), and the reader and the prune take only names in the
  entry's own shape (`history.ENTRY`), so no other `.json` is ever deleted.
- **It is Samt's own directory and it ignores itself.** The first write drops
  `.samt/.gitignore` holding `*` — the convention pytest and ruff use — so
  history never reaches `git status` and Samt never edits a file the user
  wrote. No `.git` check anywhere: Git stays an enhancer (rule 5), and the
  commit is simply None without one.
- **`samt history` exits 0 or 2, never 1.** Hooks read exit codes, and a
  CONTRADICTED from last week must not be able to fail a build today. The
  command calls no model, reads no key and writes nothing.

## History notices

Samt trusted any test that passed, and the research on coding agents is
plain that they weaken or delete tests to get a pass. History is the one
place that remembers what a test file, a criterion and a verdict looked like
the last time things were good, so four *notices* are derived from it — by
code, with no model — and every one is display (a fifth, a sealed test's
canary found in the project, is the vault's and not history's: it follows
the same placement rules and is described in "The sealed boundary"):

- **Tamper.** A test file named in a command criterion's quoted argv changed
  since the run where that criterion was last met: `tests/test_auth.py
  changed since 3.1 was last met (2026-09-30 14:03Z, a1b2c3d); 12 test
  functions then, 9 now -- review: git diff a1b2c3d -- tests/test_auth.py`.
  The comparison is `Entry.files` (`history.stamps`): for each argument of a
  command the criterion quotes that is a file or a directory on disk
  (`models.quoted_commands` — the goal's words, so a run that ran no command
  stamps the same files as one that did), the sha256 of its bytes and its
  count of test functions (`languages.count_tests`, `samt sync`'s rule); a
  directory stands for the files under it with the snapshot's skipped
  directories left out, and a path too large to read is recorded as there
  and never compared. Stamped by `cli.py` after the verifier's last read. A
  file that was stamped then and is not on disk now is said as gone.
  Content, not mtime and not Git, so it works on a plain folder (rule 5);
  without a commit the line gives the date and no `git diff`. It says
  *review*, never *weakened*: a test file also changes when tests are added,
  and code cannot tell which.
- **Goal change.** A criterion's text differs from the run where it was last
  met — the other way to make a check pass is to ask for less. Matched by
  number, as claims are, and not said when the old text still stands
  elsewhere in the goal: that line was renumbered, not rewritten.
- **Regression.** Met in the previous run, and a check on it *failed
  outright* in this one, with the previous run's commit as the last good
  one. Only when this run finished its look: a line that is `[not run]`,
  `[not proposed]` or `[dropped]` now did not regress — the tool did not
  look — and neither did a line whose every failing check is inconclusive
  (a command that timed out or could not start, a file that could not be
  read or moved during the run, a test the probe found hollow): the
  verifier's own rule, a known failure is proof and the unknown is its
  absence, applied to the notice. Found live on 2026-10-05: four commands
  timed out at the default limit and each line was said to have regressed;
  at a longer limit every one was met. A line whose text
  changed gets the goal-change notice instead. A `guard:` line is said in
  its own words, held then and BROKEN now.
- **Staleness.** `samt watch`'s header says how far the tree has moved since
  the last full run: the newest entry's commit against `.git/logs/HEAD`,
  read as text — Samt still runs no Git, and the verifier is still the only
  module that spawns a process. `3 commits since the last full run` when
  every move since was a commit; `HEAD moved since the last full run` with
  no number when a pull, rebase or reset is among them or the commit is not
  in the log; no line at all on a plain folder. The window asks
  `cli.staleness`, so `watch.py` still does not import `history.py`.

**A run says them once per file, the loss first** (`history.said`).
`notices` says one per criterion, and `samt history` keeps exactly that. A
run printing it verbatim said `tests/golden` nine times — once per criterion
naming it — and every time that it had *more* tests (found live on
2026-10-04): noise of the kind that teaches a reader to skip every notice.
So every tamper notice about one path is one line naming every criterion it
touches, in the worst of its tiers, in this order: gone (`tests/x.py is
GONE`); lost test functions (`tests/x.py LOST 3 of 12 test functions since
2.1 and 3.1 were last met`, against the baseline with the biggest loss, said
when the criteria's baselines differ) — the reward hack these notices exist
for; then the regressions and goal changes, one line each as before; then a
file changed with its count unmoved or not countable, one line each, since
an assertion may have been weakened; and last, every file that only grew,
folded into one quiet line (`samt history` has the detail). What triggers a
notice did not change; only how a run says it. `Notice` carries the facts
the line is built from (`path`, `then_tests`, `now_tests`, `gone`,
`baseline`), so grouping reads data, never prose.

Five rules hold for all four:

- **None changes a verdict, a tag, a count or an exit code.**
  `history.notices` takes the finished run — an `Entry` built in memory
  around its frozen `Report`, before anything is written, so a run is never
  its own baseline — and the earlier entries (the newest `history.LOOKBACK`
  of them), and returns lines; it is called after `report.build`, by
  `cli.record` alone, and what it returns goes to stderr (`samt: notice:
  ...`), to the window's footer, and to a section of `samt history` (and its
  `--json`). Never to
  stdout beside the report, never into `Report`, never into `samt check
  --json`. The planted and complete golden tests run over an empty history,
  one full of VERIFIED and one full of CONTRADICTED, and the report's bytes
  and the exit code are the same three times.
- **A notice is code's fact, not an observation.** The agent layer's
  observations are a model's opinions and stay off by default; a notice is a
  comparison of two recorded facts. It follows the same placement rule
  anyway — apart from the verdicts, never on a verdict's line — and it
  carries no verdict word of its own: it attributes ("the run of 2026-09-30
  had 3.1 as met").
- **It never fails a run.** Reading the past is fail-open, as it always was:
  a damaged entry is skipped, an unreadable directory is one stderr note,
  and the report is printed as if there were no history.
- **What it cannot see, it says.** A command that names no file (`pytest
  -q`) has nothing to stamp, so no tamper notice is possible for it, and
  `samt history` says which criteria those are. An entry written before
  `files` existed is a baseline for nothing. A run says a notice for as long
  as it is true — until the criterion is met again, which makes that run the
  new baseline — and `samt history` lists each once, at the run that first
  said it, for as long as the window holds both runs.
- **Alone it is not enough.** A notice tells a person where to look; it
  does not know whether the change was honest. The probe asks whether the
  test still means anything, and the sealed test is the check that could not
  be edited — the three ship together.

`history.py` imports no LLM, not the proposer and not the verifier.
