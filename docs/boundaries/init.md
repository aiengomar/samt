# The init boundary (`samt init`, `init.py`)

The first minute: a project that is half built and has neither input file.
`samt init --write` creates whichever is missing so the first real run says
something true. The Done rule that shaped `samt sync` decides everything here
— a Done line is the assertion the verifier judges, so init never writes one.
Seven rules, and one on how every screen of the first minute reads:

- **Written for a beginner, still exact for an expert** (2026-10-12, after
  three trials ended at a prompt that did not say what to type). Every
  screen `samt init --write` shows -- setup's offer, the provider, the key,
  the model, the mode, the tests, the hooks, the limit, the price, the
  summary, the probe, the draft's prompts, the note's questions -- and
  every `samt:` line it prints off a terminal keeps to the twelve rules of
  docs/boundaries/screens.md, which generalized this one to every command
  (2026-10-21): a title, the body indented, the question last saying what
  Enter does (`Enter keeps openrouter`, `Enter is no`, the `[Y/n]` /
  `[y/N]` convention kept as it is); one idea per line, no line wider than
  80 columns, broken between words (`screen.wrap`, `setup.wrap`; a path or
  a model id longer than the width stays whole); the user's words, never
  the internal ones (`screen.NEVER_ON_SCREEN`), the exact word kept in
  `samt doctor`. Every question that asks for free text shows one short
  example (`draft.EXAMPLE`, the price's `for example 0.40`), and so does
  its "Nothing typed" line -- except a model name on a provider whose own
  ids the screen has not shown (`setup.NAME_PROMPT`): an example from
  another vendor would mislead, so there is none (2026-10-24).
  No wording change may weaken what a line says about money, keys, or
  where project text goes: the draft's offer now says what is sent (file
  names and symbol names, never file contents), the probe's that nothing
  from the project is sent, and the key's honest limit is unchanged. The
  tests pin the width (`len(line) <= 80` over each screen) and the words.

- **The state half is `samt sync --write` on a missing file**, byte for byte:
  `sync.SKELETON` with every human line blank plus the derived block, planned
  by `sync.plan` (with `pending=` so the block already lists the goal file)
  and written by `sync.write`. Done is empty; the CLI says so on stderr.
  Init has no state-writing path of its own.
- **The goal half refuses to guess intent.** One phase, title and first
  criterion marked `TODO`; the human writes the goal. A criterion that starts
  with `TODO` is a *placeholder* in code (`models.placeholder`): the
  proposer's gate rejects every claim against it and the report never marks
  it met, so a model's true facts about the disk cannot make a stub goal read
  "reached". A goal of placeholders alone is not checkable
  (`proposer.checkable`): `samt check` calls no model, needs no key, and reports
  the TODO as the next step. Example shapes go in an HTML comment the loader
  drops, never in a bullet.
- **One derived criterion, from manifests.** The project's test command
  (`init.detect_runner`: Cargo.toml, go.mod, package.json with a real
  `scripts.test`, and since 2026-10-12 pom.xml, build.gradle(.kts) -- with
  `./gradlew test` when `gradlew` is beside it, else `gradle test` -- a
  root `*.sln` or `*.csproj`, Package.swift, composer.json with a real
  `scripts.test`, phpunit.xml(.dist) -- `vendor/bin/phpunit` when that
  file is there, else `phpunit` -- Gemfile with `spec/`, Rakefile with
  `test/` -- `bundle exec rake test` with a Gemfile.lock, else `rake test`
  -- then the pytest signals; `uv run` when uv.lock is there; first match
  wins, and the manifest decides, never the language), written as
  `` `<argv>` passes ``. The table is closed and every row constructs a valid
  `TestPassesEvidence`; the header comment names the manifest and says to
  delete the line if it is wrong. Nothing else about the goal is derived.
- **No model, no key, no `.env` in `init.py`.** It imports no LLM SDK and not
  the proposer; a test pins it. The model-drafted goal exists, but as its own
  module reached from `cli.py` alone — see "The draft boundary" below.
- **Never overwrite, nothing without `--write`.** A file that exists is a
  skip (the other half is still created); both existing is "nothing to do"
  (`screen.said`'s one message for it, since step 3 of the plan);
  a file that appears between plan and write stops the write. No `--force`.
  **Never through a link** (decided 2026-11-26, after L1 of the security
  review of 2026-11-25): a link of any kind where an input file would go --
  dangling included, which `exists()` calls absent and a write would create
  at its target -- is a skip in words (`init.LINKED`), is never read, and
  `--draft` does not start on it; `init.write`, `notes.install` and
  `draft.write` ask `loader.unwritable` before each write: a link, a hard
  link (another name for the same file) or a path that resolves outside the
  project is refused, never redirected. A link to a file inside the project
  is refused too; reading one is still the project's own (L3, `loader.outside`).
  Bare `samt init` prints one screen -- `samt init would create 2 files here
  (nothing written; pass --write)`, then one row per file saying what it
  would hold (`init.goal_words`, `init.state_words`; the state half's counts
  are `sync.Plan.kept`) and one per file already here that it leaves alone --
  and exits 1 when there is something to create, like `samt sync`. The diff
  from nothing is behind `--details`, on stdout as it always was (amended
  2026-10-21, the plan step 3: the diff was 45 `+` lines, and a
  new user read none of them). With `--write` the outcome is two sections
  printed after the questions, `Created` (one row per file written, then
  the Done-is-empty line) and `Next` (the numbered steps, then what no one
  at the keyboard was asked), so the result is the last thing on the screen
  (docs/boundaries/screens.md, rules 1 and 2); the way back to the draft,
  `samt init --write --draft`, is on the edit step when the draft ended on
  two empty lines at the description (`draft.NOTHING_TYPED`). The template
  comment in the goal file is the four shapes with one example each, the
  backtick rule in one line, and the three rules a goal file cannot do
  without; the longer explanation is the README's.
- **A folder not set up gets the guide** (decided 2026-11-10,
  the plan, item 1). `samt init --write` at a
  terminal on a folder whose trust entry has no confirmed setup
  (`cli.guided`) runs the guide's body, `cli.first_run_body` -- the screens
  the window opens on, printed one after another: the welcome, the key
  (only when none is found), the description (only while the goal is
  missing or the scaffold), and one screen of what samt will do, which one
  Enter does (`setup.ready`). The draft moves first, and its description is
  its yes: typing one is the yes to the priced call, Enter on an empty line
  writes the scaffold's goal half instead; where `init.detect_runner` finds
  no runner the closed list `init.CHOSEN` chooses one, handed to the draft
  as a detected runner is (`init.chosen_runner`; samt never runs a package
  manager). The key is stored when accepted and the goal written on the
  review's yes; the state half, `.git`, `.gitignore`, the note, the trust
  entry, the hooks and the baseline wait for the last screen's Enter, the
  state file the last write so the first commit passes. The closing *Next*
  is three lines (decided 2026-11-12): the coding agent to start, by its name and its command; the first
  message to send it (`notes.FIRST_MESSAGE`: fixed words, the goal file
  named and no project text, no verdict word, no model; samt never sends
  it); and `samt check` -- in the window, `shift+c` -- with its price.
  *Not now* on the welcome, or `n` on the last screen, writes nothing.
  Off a terminal, with `--draft`, and on a folder already set up, the rules
  below stand.
- **On a folder already set up, the first question is setup's.** Once the
  files exist, `--write` at a terminal offers `samt setup` (`setup.offer`: setup's opening screen,
  `setup.OPENING`, naming its five questions, then the question; Enter is
  yes, end of input is no) and runs the same flow as `samt setup`
  in-process, without saying the opening twice -- the provider and its
  key, the model, the mode, the tests, the hooks, the limit and the price
  where they apply, the probe -- before the draft is offered, so a
  first-timer has a key when it is
  (2026-10-11: the draft came first, and the setup offered after it recorded
  no destination); a new user types two commands: `samt init --write`, then
  `samt` (`samt watch` until step 14 of the plan: plain
  `samt` at a terminal opens the window). Off a terminal nothing is asked and
  the next line names the flags (the consent boundary's rule). A setup that
  refuses leaves the created files and exits 0; init writes no consent of
  its own. The closing line names `samt check`, with plain `samt` beside
  it for the window (`cli.CLOSING_STEP`, step 15 of
  the plan), alone whenever a setup is
  on record -- this run's or an earlier one's, read through `trust.load`'s
  lowered view -- and after `samt setup` only when none is:
  until 2026-10-12 declining the offer in a later init named setup though
  one was recorded. In the window, init's flow runs from Home with its
  questions in their order, and its closing lines are replaced by Home
  itself (step 6 of the plan).
- **The note for the agent is offered, never imposed, and goes where the
  agent already reads.** CONTRADICTED is a Done line the disk disproves, and
  nothing in Samt writes one — so a new user's agent that was never told to
  write one never does, and the check is dead for everyone but this repo's
  developer, whose own CLAUDE.md carries the rule (found 2026-10-07,
  the plan, item 6). Rule 6 puts a rule with the
  rules and rule 7 forbids a new file to maintain, so the fix is a note
  (`notes.NOTE`) in the file the agent reads its rules from: CLAUDE.md
  (Claude Code), AGENTS.md (Codex, Cursor, Copilot, OpenCode and the others that read
  it), GEMINI.md (Gemini CLI). The list is closed (`notes.NAMES`) and
  `notes.install` refuses any other name, so Samt can never write a fourth
  file. What the note says is the least that makes the check live — what
  the two files are, what a Done line is, that every Done line names the
  files it touched, that Samt checks every one against the disk — and
  nothing that helps an agent pass a check without the work: no verdict
  word, no word on how a check is made beyond "against the disk"; a test
  pins both. With `--write` at a terminal, after setup's offer and the
  draft's, init asks once per rules file that exists (Enter is yes:
  one appended section, free) or, when none of the three is here, *which
  coding agent reads this project* — a numbered list of the three, a fourth
  for *another agent* (Cline, Windsurf, Kiro and others keep their own rules
  file: the note is printed to paste, `notes.paste_lines`, and no file Samt
  does not know is written), several allowed, `none` for no file; Enter is
  asked once more with what the note is for (`notes.ENTER_AGAIN`: without
  it the agent is never told to write a Done line and Samt cannot catch a
  false "done"; the owner pressed Enter here by habit on 2026-10-12 and no
  CLAUDE.md was written), and a second Enter is none. The number typed is
  the yes (decided 2026-10-21, the plan question 5): the screen
  says a number creates that file with the note, and the `Create ...? [y/N]`
  question that followed it is gone -- Samt still never creates a file the
  user did not choose, and the choice is the typed number. Found
  by a trial run on 2026-10-08: offered AGENTS.md alone, a Claude Code user
  said yes, CLAUDE.md was never written, and the agent never read the note —
  the silent failure the note exists to end. The first-match trap, found the
  same day: OpenCode reads AGENTS.md first and CLAUDE.md only when there is
  none (opencode.ai/docs/rules), so an AGENTS.md without the note beside a
  CLAUDE.md that holds it hides the note from every agent that reads that
  way. `notes.shadowed` finds exactly that pair; init's question on
  AGENTS.md then says why (`notes.TRAP`), the off-terminal line names the
  file to add it to, and doctor's `agent` line warns in the same words. Off a terminal, or without `--write`, nothing is asked
  and no such file is touched; one stderr line per file says what a
  terminal would offer. The user's file is theirs: the note is one marked
  block (`<!-- samt:agent begin <digest> -->` … `<!-- samt:agent end -->`)
  appended at the end, every other byte kept, line endings and a BOM
  included, never reordered or rewritten. The first marker's digest is over
  the block's own lines, so a second run tells three things apart with no
  record anywhere else: Samt's block under an earlier wording (`older`,
  replaced in place without a question — the user chose that file once,
  and what changed is Samt's words), a block the user edited by hand
  (`edited`, said and left: it is their rule now), and a marker without its
  partner (`broken`, said and left). The step runs on the nothing-to-do path
  too, so a project set up before the note existed gets the offer on its
  next `samt init --write`, and it never moves the exit code. Two things in
  the plan were not built, on purpose: an `--agent-notes` flag (the choice
  is a typed answer at a terminal; off one there is nothing to choose with,
  and a file an agent could pass as a flag is a file the agent chose) and
  the two HTML comments in the state scaffold (a comment under
  `## Protected rules` would become the protected rules' text — the loader
  drops fences, not comments — and the parser does not grow for a hint the
  note already carries). Doctor says the same two facts in its own words
  ("The doctor boundary"), and the report's header says the first
  (`report.NO_DONE`) under the claim counts whenever the state file has no
  Done line: display, a count of a file's lines (`Report.done_lines`), never
  a verdict.
