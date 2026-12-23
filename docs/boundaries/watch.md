# The watch boundary (`samt watch`, `watch.py`)

The report on a full screen, open beside the agent's terminal, kept current as
files change -- since the plan, a sidebar of seven panes from
which a person runs every samt command, opened by plain `samt` at a terminal or
by `samt watch`. The same pipeline, the same verdicts, one new question: what
does a refresh cost? Three tiers -- *look again* (free, `shift+l`), *check*
(`shift+c`, what `samt check` does: one model call, or none on a goal code
checks end to end) and *chat* -- and the rules that keep the window from
becoming a second judge or a quiet spender:

- **A folder not set up opens on the guide** (decided 2026-11-10,
  the plan, item 1 and screens 1 to 5). Before the
  seven panes, while the trust entry has no confirmed setup (`cli.guided`),
  the window opens on a pane of its own, `guide`, with the whole window but
  the header and the hints: the conversation of `cli.first_run_body`, the
  body `samt init --write` runs at a terminal. It is a conversation like any
  other: it judges nothing, and it spends only on the description's typed
  yes, priced before the call. Each screen replaces the last (`Talk.page`),
  says its own keys (`Talk.hint`, `ctrl+q quit` always kept), and a choice
  is rows with a mark that ↑↓ move (`Talk.pick`), never a question that
  reads as if something must be typed (the walkthrough of 2026-11-10);
  since 2026-11-13 nothing is drawn under its rows -- its last row stands on
  the field's own row, the field draws no cursor and types nothing, and the
  hints row says what Enter does (the walkthrough of 2026-11-13: `Enter
  chooses the one marked` and a blinking cursor stood under every list);
  Escape goes back one screen. Since 2026-11-12 (the plan, item 2) each
  screen is one question, its title, with at most one plain line under it
  (`cli.guide_screen`); its step stands on the header's right
  (`Talk.mark`, `step 2 of 3`), and what the screen would have said in
  prose sits on the status row above its keys (`Talk.status`,
  `watch.guide_status`) -- the guide has no ask row. What was said of the
  screen before (a key stored, the scaffold written) is said there for a
  moment (`Talk.flash`), as anything just said is. A field's example is its placeholder
  (`Talk.example`), gone at the first key. Where no test command is found,
  the screen after the description asks `Which language?` (Python,
  JavaScript or TypeScript, Rust, Go, Not sure) and picks the command from
  the answer (`cli.LANGUAGES`; since 2026-11-13, the walkthrough: a person
  knows the language, not the test command); where the description names
  the language that screen is not shown and its command is taken
  (`cli.named_runner`). The command is handed to the draft as a detected one
  is, so its model has the language; `Not sure` hands it none. The
  description's price covers the largest first call any of them makes;
  since 2026-11-13 (the walkthrough) it is the status row's, the screen
  being the question and a field with no example in it (screens rule 3). *Not now* opens Home with *Set up this folder* as its first row,
  which opens the guide again. Once the guide sets the folder up, Home says
  what to do next until the first check: the coding agent to start, the
  first message to send it (`notes.FIRST_MESSAGE`), the check; `ctrl+c`
  there copies the message, as one line, when nothing else is selected.
  `samt setup` from the Setup tab on a folder not set up runs the guide's
  screens there, and that tab's conversation has the pane (item 5b).
- **While a question waits, it owns the keyboard** (decided 2026-11-12,
  the plan, item 1: at the draft's review a `y` typed with
  focus on the transcript opened History over the guide, and the only way
  out was quit). A waiting question is always in front: one that arrives
  while another pane is open brings its pane forward (`Session.on_front`),
  and what was typed in the ask field stays there, so no line under the
  header says a question waits elsewhere. One gate, not focus: while a
  question waits, or the guide's pane is shown -- a question waiting or a
  model call running -- `WatchApp.check_action` refuses every action that
  moves or starts anything (the pane letters, the command keys, `/`, Tab,
  ←, Escape to the sidebar) and a click on the sidebar is refused too;
  what still works is `GATE_ALLOWS`: the question's own keys, PgUp and
  PgDn, `ctrl+c` and `ctrl+q`, which asks first. A refused key goes on to
  the focused widget as if unbound, so a field still types its letter, and
  focus that leaves the question's field (a click, a wheel scroll on the
  lines) is put back in it. A question with a few fixed answers is a
  *choice*: rows, each with its letter, the `▸` on the one Enter takes; the
  letter answers at one press wherever focus is (`WatchApp.on_event`, before
  any binding), ↑↓ move the mark and Enter takes it on every keyboard
  layout; a letter in another script answers nothing and is said on the
  hints row (`CHOICE_LAYOUT`), and a letter typed in the question's first
  `QUESTION_SETTLE` seconds answers nothing, as an early Enter does. Every
  `[y/N]` and `[Y/n]` a body asks that takes no words (`screen.a_choice`)
  is drawn so by `Bridge.ask` -- its question, then `y  Yes` and `n  No`
  -- and the body reads the letter as if typed; a `[y/N]` that also takes
  words keeps its field (none does since the draft's review became a
  choice of three, `y`, `c`, `n`, step 2 of the same plan). The quit
  question is one too (`QUIT_ASK`, `QUIT_ROWS`): `y` or `ctrl+q` again
  quits, `n`, Escape or Enter on its mark keeps both. The guide is left only
  by *Not now* or `ctrl+q`: Escape on its welcome does nothing, Escape on a
  later screen still goes back one screen, and Home's *Set up this folder*
  brings a guide already running forward instead of saying busy.
- **Verdicts are displayed, never recomputed.** Every line of report content
  on screen is a `report.py` line (`header_lines`, `contradiction_lines`,
  `phase_lines`, `goal_lines`), coloured by pattern with the text untouched.
  The window computes no met, no tag, no verdict; a test pins that its body is
  exactly `report.py`'s output.
- **The model runs on a keypress, never on an event.** A file change refreshes
  the free tier (inputs, disk, stale check) and asks the verifier to *look
  again* at the last proposal (`cli.recheck`: same claims, current disk, no
  model). Only `shift+c` — or `--run`, once, at launch, or a row a person
  starts after its own question (the investigator's) — makes a new proposal,
  and the header counts them; `shift+r`, the check's key until step 0c of
  the plan, says `shift+r is now shift+c: check` and
  starts nothing. **Home's first row, once the folder is set up with a goal
  of its own, is the one step `views.next_step` chose** (since 2026-11-16):
  the first of -- the state
  file behind the disk (sync, free); no check this session, or files
  changed since it (the check, at `shift+c`'s price); the agents never ran,
  or files changed since they last looked (their typical and most figures
  and what Enter does about the money: `fits today's budget`, `asks first`,
  `past today's budget, so it asks`) -- except while nothing is built (no
  criterion met, the agents never ran, and a baseline noted with no file
  but the two input files changed since it, `cli.nothing_built`), when the
  agents would read an empty project and spend for nothing: then the step
  is the coding agent's first instruction where `samt next` could write
  one, else `Start your coding agent: nothing is built yet` with the first
  message beneath, which Enter or `ctrl+c` copies (found in the
  walkthrough of step 3, 2026-11-17); an instruction `samt next` could
  write (its most); else one line that there is nothing to do. The counts
  and figures are read by code on the look's worker, and on a worker of
  their own after a check (`cli.step_facts`, `views.StepFacts`). Enter on it
  runs the same body its pane's row runs, through `watch.COMMANDS` (the
  four items, then the question or, within the budget, the line that it
  starts); when it ends, the look that follows recomputes it. Start here's
  check and agents rows fold into it; Start here before the guide, the
  guide's *Next*, and *Needs you* stay as they were: the row suggests and
  requires nothing (the agent layer's rule 6). Every place the window prices `shift+c` (the hints, Home's
  Start here and *Next step*, the status line while it runs, the line every screen shows
  before the first check) says what that check will cost by the rule
  `full_run` follows (`cli.needs_a_model`): `no model call` on a goal code
  checks end to end, `1 model call` otherwise and while it is not known
  yet — never a lower price than it may pay. The header counts the model
  calls the session's runs actually made. Found live on 2026-10-05: on this
  repo the status line said "no model called" under a header pricing the
  run at one call. The ask field keeps its own price: a question always
  calls the model. Nothing makes that automatic but **Automatic mode**,
  chosen by `samt setup` with a daily spend limit — the number — never on by
  default, never from a file in the project (see "The consent boundary"): then
  a check that followed a change may be followed by one proposal, at most once
  per `watch.AUTO_INTERVAL`, only while the ledger allows, and the header
  counts it like any other. In Manual mode a file change does nothing at all;
  in Balanced it refreshes the free tier and re-runs no command.
- **The second look is the verifier's word, labelled as such.** It cannot
  over-report (evidence must be on disk); it can under-report (no claim exists
  for what the model never saw), and the header says "verifier looked again".
  It is refused when the goal file changed (claims point at criteria by
  number; `GoalChanged` inside `recheck`, not only in the window) and skipped
  when nothing observable changed, so a `--run-tests` re-check whose tests
  wrote an artifact converges instead of cycling.
- **The window writes what the commands it starts write, each only after a
  person chose it, never on an event.** The window reads the disk; it keeps
  no cache and writes no file of its own. What it writes is what the command
  a row starts writes, through that command's own functions: the history
  entry and ledger lines a check leaves, the agents' stores and baseline,
  the next store, the derived part of PROJECT_STATE.md, the scaffold and the
  draft's goal file, the note in the agent's file, the trust file and the
  key, the hooks' files, a sealed test, the measure's result (steps 4 to 12
  of the plan; until then it wrote the history entry and
  the ledger line alone). A completed `shift+c` is recorded through
  `cli.record` on the worker thread (see "The history boundary"); a look
  again and a check that failed record nothing, a chat turn records only its ledger
  lines — the call's, and one per command a `check_claim` ran (`Turn.commands`,
  the runner's own record, written by the window like a second look's) — and
  no verdict on screen ever comes from there. `--run-tests` is a
  launch flag captured once — typed, or the project's `samt setup` answer read
  at that moment — as in `server.py`.
- **The chat narrates; the window still never judges.** The field `/` focuses
  runs one `chat.py` turn per Enter: the same five tools as `samt mcp`, served
  from the session's own data — its `report` tool is the report already on
  screen, never a new pipeline run — and `check_claim` is the admission gate
  plus the verifier on the live disk. A turn is at least one model call and at
  most `chat.MAX_CALLS` + 1 (the pick's, below), priced in the field's placeholder before, the status
  line during, and the header's count after. Nothing typed can enable
  `--run-tests` (the launch flag is captured in the frozen `ChatView`;
  `check_claim`'s schema is `models.Claim`'s, so a smuggled key fails the
  schema), no tool writes, and no chat path reaches `propose` — a fresh
  proposal is still only `shift+c`, or a row a person starts, **or an action
  picked from what the person typed, by a call that sees nothing else,
  started through the same row** (since 2026-11-17, item 5 of
  the plan). Before the narrating turn, one call
  (`chat.pick`) with strict function calling and one tool whose only field
  is an enum (`chat.PICK_ACTIONS`: `check`, `look_again`, `agents`, `next`,
  `sync`, `next_step`, `answer`); its context is a fixed prompt
  (`chat.PICK_SYSTEM`) and the typed words -- no report, no screen text, no
  history -- so a planted line in a Done line or a file name cannot pick an
  action. `answer` goes on to today's turn, byte for byte, with today's
  history; any other ends the turn, the transcript says `→ <the action>
  (picked from what you typed; 1 call, <its price>)`, and the window starts
  it as Enter on its row does (`watch._start_picked`): its pane, its four
  items, its question. A free action (look again, sync, a check with no
  model call) starts at once. A paid one asks even within the budget until
  the destination's recorded picks over `chat.PHRASINGS` are every one
  right (`chat.PICK_MEASURED`, empty until the user records; `Talk.budget`
  False carries that to `cli.budgeted`), and the line says `(asks: picks
  by this model are not measured yet)`; a paid check, which has no
  question in the window, is not started and the line says `(asks: press
  shift+c to check, ...)`. A reply outside the enum, no tool call or a
  provider error starts nothing, and the turn says it could not tell. Once
  what the chat started is done, one plain line beneath it says the
  result (`watch.result_words`, 2026-11-21: until then only `-- report
  updated --`): for a check or a look the report's own counts, attributed
  to it -- `The report has 3 of 3 criteria not met: nothing is built yet.
  p shows the details.` (`watch.report_result`); for a command how it
  ended, and for the agents what their stored result holds, each with the
  key of the pane that shows the rest. Code's words, never a model's, and
  never re-sent on the wire (`chat.exchanges` keeps questions and
  answers alone). The
  pick is a ledger line of kind `chat`, counted in the turn. The pick
  issues nothing: the chat narrates, and the window still never judges. The echo of a tool-calling turn
  (`chat._assistant_echo`) is rebuilt by hand and carries one extra key
  when the Gemini row's wire set it, `thought_signature`, so the next call
  can hand Google its thought back (the plan,
  2026-10-13); no other row ever sets it, and no other row's body changes. History re-enters each turn as question-answer
  text, never as past tool payloads; a dim divider in the transcript marks
  where the report changed beneath the conversation. A queued question is
  answered after the pending check, against the fresh verdicts.
- **The tree screen places verdicts; it issues none.** The Files pane
  (`shift+f`, or `shift+t` as before) shows the project's files (`tree.py`, pure: it imports `models` and nothing else
  of Samt, no widget library) built from the two objects the session already
  holds — `Session.snapshot` and `Session.report` — joined on the evidence
  path. A file's line carries the verdicts of the claims whose evidence names
  it, the report's own words counted worst first; expanding it shows each
  claim and the verifier's `detail` for every check on that file that did not
  pass. No per-file "fine" is derived from `check.ok`. A file no claim named
  is `[unexamined]` — a tag in the report's grammar, never blank, never green:
  a verdict is a property of a claim and there is no claim here. A directory
  carries counts of its files by mark, the unexamined count always among
  them, and never a verdict word of its own. A path a claim names that the
  walk did not find still appears, flagged not on disk, with the report's
  detail; a command claim is placed on no file (an argv token is not evidence
  about a file) and counted on the legend. Directories fold by default unless
  a claim named something below; the snapshot's cap is the tree's cap and is
  said on the legend. A property test pins that the (path, verdict) pairs on
  screen equal the ones derived from the report and that a verdict word
  appears on no unexamined file. The report body it hides is not edited, and
  nothing on the screen writes.
- **The distance view counts the report's words; it computes nothing else.**
  `shift+d` opens Phases on its Distance tab: the phases as a timeline (`views.py`, pure: it
  imports `models`, `report` for its tags and labels, `tree` for `Part`, and
  no widget library), built from `Session.report` and `Session.inputs`. A
  phase's label is `report.phase_label`'s word; its criteria are counted by
  `report.tag` into three buckets and never two — *met* is `[met]`, *not met*
  is `[NOT met]`, *unexamined* is every other tag, listed by tag beneath so
  the bucket cannot hide why. The current phase gets one bar with three
  segments and no percentage: a single number would hide how much is unknown.
  Every non-zero count keeps at least one cell, and the counts stand beside
  the bar in words, so a window too narrow for the bar (`views.MIN_CELLS`)
  loses the picture and keeps the numbers — the width is the only thing the
  window adds. Before a run the goal is shown as written with no count and no
  label. A `guard:` line is in none of the three buckets and in no bar: the
  guards are counted apart (`views.Guards`: hold, BROKEN, unexamined) on a
  line of their own under the goal bar and under a phase that has one, and a
  phase with a broken guard opens. A test over every golden `--json` pins
  that each count equals a count of the report's tags and that no verdict
  word appears on the screen; the report body and the tree are untouched,
  and nothing on the screen writes.
- **The state and contradiction views place claims by the verifier's join;
  they issue nothing.** `shift+s` lays every Done line of PROJECT_STATE.md beside
  the claims tied to it, `!` lays each CONTRADICTED as the Done line on one
  side, the failed checks on the other, and the path both name as the gap.
  The report ties a Done line to a claim in one place (`contradicted_item`),
  so anything else beside a line has to come from the verifier's own rule,
  made public for that purpose and nothing else: `verifier.joins` (the
  accusation: the line's path tokens against the paths a result's checks
  *failed outright* on, `failed_paths`), `verifier.names` (placement: the
  same tokens against every path the claim's evidence names), `path_tokens`,
  `paths_of`, `evidence_paths`, `same_tail` — the same trailing-slice match
  `_contradicted_item` applies, which stays private and stays the only
  place the join becomes a verdict. The join's case rule is the disk's
  (`loader.casefolds`, see "Command execution"): the window reads it for
  the session's root and hands it to `views.state`, `views.contradictions`
  and `tree.build` as `casefold`, so a placement, a gap and a mark on the
  tree fall where the verifier's join put them, and a mark whose path is
  spelled in another case than the walk's lands on the walked file, never
  on a ghost beside it. The views and the tree take it as a flag and read
  no disk. A test over every golden `--json` pins
  the agreement: the first Done line `joins` ties a contradicted result to
  is the line the report accused; non-contradicted claims are laid beside
  every line that `names` one of their files, and the gap a contradiction
  row highlights is a failed path. The
  words placed are the tree's (`Mark`, `Tally`, the verifier's `detail`); a
  CONTRADICTED lands only on the line the report named; the view never says
  "confirmed" — a claim naming the same file is not a claim about the line.
  A line whose files no claim named is `[unexamined]`; a line with no
  path-shaped token is `[names no file]`, said out loud because the verifier
  can never contradict it (the count-drift limit in the ideas list, shown
  where the line is written). Neither is a verdict, and a verdict word
  appears in no legend, so a screen before any run carries none. After a
  run the state screen sorts the lines by the worst word beside each,
  worst first, in sections (`views.SECTIONS`, `section_of`): CONTRADICTED,
  UNVERIFIED, VERIFIED, UNEXAMINED, NAMES NO FILE — five and never four,
  because a line whose worst claim is UNVERIFIED belongs to neither
  neighbour (rule 3); a section with no line is left out of the body and
  its zero stays on the summary line at the top, which carries every count
  and the one clause "a claim beside a line is not a claim about the line".
  Each section has a heading with its count, rows sorted by the first path
  the line names, and a fold after `views.SECTION_SHOW` rows. A row
  (`views.Entry`) is a fixed-width status cell — the worst verdict and how
  many claims carry it, `unexamined`, `no file` — a fold glyph, and the
  line as written, trimmed to the row; Enter opens it to the paths it names
  and one short line per claim (verdict, criterion, symbol or path — never
  the sentence). A property test over every golden `--json` pins that every
  count is a count of `section_of`, that every (line, verdict) pair an open
  row shows is one `done_lines` gave, and that no verdict word sits on an
  unexamined or no-file row. Before a run the view stays as it was: rows
  with no claim beside them. Empty Done, no contradiction, no run and no
  project each get one sentence, never a blank -- and a folder with no
  goal, on every tab of Phases, Home's sentence and where the two files come
  from (`views.no_goal_phases`, 2026-11-04). Every derived view follows one
  rule: its own key, a tab of Phases, the same key again back to the Report
  tab, nothing started, nothing written.
- **The look is three tones and one block; it decides nothing.** The window
  emits `watch.PALETTE` and nothing else — the text, a secondary tone for
  hints and for every tag that means nobody looked (`[unexamined]`, `[not
  proposed]`, `[not run: ...]`, `[names no file]`, so "no verdict" can never
  read as approval), a bright tone for headings and VERIFIED — over the
  terminal's own background, with no red anywhere. CONTRADICTED is reverse
  video, dark text on a light block, by one constant (`_ALARM`) in the
  banner, the claim column, the tree and both two-sided views. The mark, the
  phase-of-N and the strip and bar above the banner (`views.overview`) are
  display over the report's own words — the strip's glyph is `phase_label`'s
  word, the bar's counts are `views.overall`'s, a count of tags. A test walks
  every style table and a full render of every screen and finds no colour
  outside the palette. The layout is four regions on every pane — a header
  line with the alerts beneath it, a sidebar of seven panes (Home, Phases,
  Agents, Next, History, Files, Settings), the pane, and the bottom block
  under it (the peek, the chat transcript, the ask field in its frame, the
  hints) — and it hides lines but never rewrites one: the Phases pane's
  Report tab is the report's lines as an outline (`views.outline`, nested by
  `report.py`'s own indentation constants) with the current phase open and
  the rest folded to a heading, and `views.flat` of it is the flat body; a
  line that does not fit its row ends in an ellipsis and shows in full in
  the peek while highlighted (the widget's geometry, never the text's, so
  `paint(line).plain == line` still holds); before a run the state screen's
  rows fold a long run of same-tag Done lines behind one line
  (`views.fold_rows`) and a line with a claim beside it is never folded.
  What `--details` adds is behind Enter, never on by default (step 16 of
  the plan): on the Report tab, Enter on a claim's verdict
  line opens the line `report.py` prints beneath it under `--details`, the
  model's sentence (`views.outline`'s `wrote`), and nothing else changes in
  the outline; a command run in a pane keeps what `--details` would have
  printed beneath the line it belongs under, marked `▸` once the run ends
  (`Talked.folds`, `conversation_rows`), the investigator's on a third row of
  the Report tab since its lines step aside for the report (`views.kept_row`).
  Kept for the run that just ended, in memory only; a check since drops the
  investigator's.
  Arrows, Enter, Escape and the `ctrl+` chords carry the window; a letter
  is an extra (decided 2026-11-04, the plan: on an
  Arabic layout `shift+q` arrived as `arabic_fatha`, so every Shift +
  letter key failed, while `ctrl+q` arrived as `ctrl+q`; and a `y` typed at
  a `[y/N]` question on such a layout is said and asked again, never a yes,
  `screen.in_latin` in `Bridge.ask`, decided 2026-11-05; since 2026-11-12 a
  `[y/N]` in the window is a choice, where such a letter answers nothing and
  is said, the question staying). Every ctrl+letter is named by its
  Latin key, not the layout's letter (`watch.latin_ctrl` in
  `WatchApp.on_event`, before any binding, Textual's own included;
  2026-11-15, logged in the window: with the kitty keyboard protocol
  Textual asks for, Windows Terminal 1.25 sends ctrl+C on the Arabic
  layout as `ESC[1572;5u`, named `ctrl+ؤ`, so `ctrl+c` copied nothing):
  the letter's key comes from the keyboard layouts installed on Windows
  (`layout_letter`); elsewhere such a name stays as it came. `ctrl+q` quits
  from anywhere, a field included, asked first while a command waits for
  an answer (`QUIT_ASK`, where `ctrl+q` again is a yes); `ctrl+l` looks
  again; `ctrl+c` copies -- the mouse selection, the focused field's, on
  the Next pane the latest instruction shown to copy by hand without its
  markers, else the highlighted line -- through the terminal alone (OSC 52,
  so a terminal that ignores it copies nothing and samt cannot tell), and
  never offers to quit. ↑↓ on the sidebar open the highlighted pane, focus
  staying there; → or Enter moves focus into the pane; ← from a pane
  returns to the sidebar wherever ← does nothing else (a field keeps it for
  its cursor, a tab row for its tabs until its first). Every paid action
  and every pane is reached by these keys alone: a pane from the sidebar, a
  tab from its row, a check from its row on Home and the Report tab.
  The commands' Shift + letter keys remain. Seven mean the same
  thing whether the ask field has focus or not (`watch.COMMAND_KEYS`,
  declined by `AskField.check_consume_key` so Textual does not hand them to
  the field): `shift+c` check, `shift+l` look again, `shift+t` the files,
  `shift+d` distance, `shift+s` state, `!` contradictions, `shift+q` quit.
  The seven pane letters (`h` Home, `p` Phases, `a` Agents, `n` Next, `y`
  History, `f` Files, `o` Settings, the capital too) open their pane from
  anywhere outside a field and type their letter in one, so a question can
  start with "How" -- but never while a question waits or the guide is
  shown (the gate above); in a command's answer field every key types but
  Enter, Escape, PgUp, PgDn and the `ctrl+` chords, and at a choice its
  letters answer. `/` focuses the ask field and
  Escape leaves it; Escape in a pane returns to the sidebar. Any other
  lowercase letter types in a field and does nothing outside it, so a stray
  `c` never spends, and the hints write each command as the chord that types
  it (`shift+c check`), never a bare capital. A conversation running on the
  pane shown holds focus from its first line to its end: its question's
  field while one waits, else its lines, which ↑↓ and PgUp PgDn scroll; no
  focus ever rests on a widget that is not displayed, and a question's field
  takes no Enter typed in its first 0.3 s (`QUESTION_SETTLE`), so an Enter
  typed before the question was drawn answers nothing. Typed, not handled:
  the key event's own time is compared, so a busy machine that handles an
  early Enter late does not make it an answer (found 2026-11-05). No paid action has a key of its own but `shift+c`: each is a row
  in its pane that Enter starts, and it says what it does, sends and costs,
  then asks, before it spends. Under every pane is the bar (since
  2026-11-13, the plan, item 4): a rule, then three rows
  and no frame -- the status row, one plain sentence (`watch.status`); the
  ask row, the prompt glyph and the field, whose placeholder is `/ to ask
  about this project`; the keys row. The status row says the first of these
  that applies: on the guide, the guide's own; a key just said at a question
  (a letter in another script); while the ask field has focus, the chat's
  price, rule 5's facts in one line -- the model, the base URL, 1 to
  `chat.MAX_CALLS` + 1 calls (`1 to 5`, the pick's call included since
  2026-11-17), today's spend (`ask_price`), first so that it is
  on screen before Enter even while a check runs and the question would
  wait for it (the frame's title said the model and the calls, never the
  base URL or today's spend); what is running (`running_words`), and a
  question queued; something just said, which clears at the next key or
  after `SAID_SECONDS` (the walkthrough of 2026-11-13: `copied 134
  characters` stayed on the bar across several screens); a watcher that
  could not start; else when the project was last checked and what since
  (`idle_words`: `Not checked yet`, `Checked 14:02 · last change 14:05`, the
  check's notes and where), or on Home after the guide what it set up.
  `watching` is never said: only its failure is. What is running is said
  by its stage and a clock, on every pane, until it ends (since 2026-11-13,
  the plan, item 5): `Checking · running the tests, 3 of
  10 · 0:42`. The check's stages come from `cli.full_run`'s `went` --
  reading the files, the model's call, each test command as it starts out
  of those the claims quote (`cli.CountingRunner`, `quoted_argvs`), each
  probe (`bearing.probe`'s `went`), the report; a command run in a pane
  says its verb (`watch.VERBS`) and the stage its body tells `Talk.went`
  (the agents' role and round, the judge; each instruction `samt next`
  writes; the seal's draft and its run on a copy; the probe after its yes;
  the measure's project); the guide's draft says `Drafting your goal ·
  reading the files`, then each call, at once after the Enter that started
  it. The clock is the time since the work began (`Session.started_at`;
  on the guide, since its stage began, `Talked.went_at`), shown from the
  first second and moved once a second (`WatchApp._tick`): a clock, not a
  blink. Display only: no stage's words reach a verdict, a history entry
  or the ledger, and nothing a model is sent changes. While a command's
  conversation runs on the pane shown, the status row steps aside with the
  ask row (below), the question's row saying what it does, with the clock,
  and a key just said at its question comes first on the keys row. The ask field's cursor
  blinks — the bright tone, bold and
  underlined, never the block, which is CONTRADICTED's — from the first
  frame, focused or not (`AskField` draws it without focus and keeps the
  blink running through blur), so the field reads as live without being
  discovered; focus itself stays on the body at launch, since an Input with
  focus takes Enter and lets ↑↓ reach no outline. Nothing else on the
  screen blinks. One exception to the ask row (step 8 of
  the plan, 2026-11-03): while a command's conversation
  runs on the pane shown, the ask row and the chat step aside from its
  first line to its end, not only while a question waits (item 6 of
  the plan, 2026-11-05: coming back between two
  questions they moved the pane by three rows each time), so the question's
  four items stay on screen above it; between questions the question's row
  says what the command does (`working_words`), in the status line's words.
  Every line Enter starts or opens is a row of a list, with the highlight
  (item 7): the Agents pane's, the Next pane's and the Health tab's rows
  are lists of their own under their text, focused when the pane opens,
  and ↑ on the first goes up into the text. Every row has one form (item
  14): its words, and under the highlighted row alone one line in the
  bright tone saying what Enter does there, in a sentence (`Todo.press`:
  `Press Enter to run them.`, `Press Enter to open Agents.`), which moves
  with the highlight; nothing on the right (the plan,
  item 3, 2026-11-13: at 80 columns the key on the far right was not seen).
  A row the check's key starts says `Press shift+c or Enter to check.`, and
  Enter on it checks (`views.CHECK_RUNS`). Once a run of
  `samt agents` in this window ended and the newest stored result is that
  run's (`ran_shown`, by the instant the body hands back), the run keeps
  the pane and the stored section is not drawn above it; when the stored
  result is another run's, both are shown (item 8). The run's instant is
  drawn the moment it arrives (`_agents_stored`), and the layout is counted
  again once the row under the run is displayed: arriving after the look
  that follows, it was drawn by nothing until a key, and the result
  vanished (item 5a of the plan). The window's finding
  lines put the concern on its own line (`findings.shown_lines`);
  `findings.finding_lines`, which `samt next`'s writer is shown, stays byte
  for byte. No pane names a command typed in a terminal for what the
  window does (item 9): a line that tells a person to run a command the
  window has a door for (`watch.DOORS`: `samt hooks --install`, `samt
  setup`, `samt sync --write`, `samt resume`) says the place that runs it
  there, through `screen.door` -- `Talk.door` in a body -- which the
  window sets on the worker a body or a tab's read runs on (`_noted`); at
  a terminal the same line's bytes are unchanged. A test at the end of
  every window test refuses one in any conversation, pane, tab, alert or
  status line (`doors_named`); a command's own title and its first line,
  the command as typed, are not pointers. An instruction's text keeps its
  UTC time, and one line beneath it, outside its markers, says it in this
  machine's (`instructions.local_line`, item 10). What `samt next` could
  write is said by kind (`views.Named`, item 11), and where a later phase
  has a criterion not met, the Next pane says those wait for their phase.
  The check's notes (`Run.warnings`) have a block of their own on the
  Report tab, apart from every verdict, and the status line names how many
  and where (item 12). The keys row is one row, always (item 15), of at
  most four keys (the plan, item 4): what Enter does
  here -- the highlighted row's own words (`enter run them`), else the
  screen's --, the screen's one command key (`shift+c` with its price on
  Home and the Report tab, a derived view's own key back), how back (`esc
  menu`), and `ctrl+q quit`, which is never dropped (`QUIT_KEY`, item 5c of
  the plan: at 80 columns it fell off seven panes);
  on the Report tab with a report, a fifth: the copy keys (`watch.COPY_ROWS`,
  2026-11-21: `ctrl+c` the highlighted line and what is folded under it,
  `ctrl+a` the whole report as `samt check` prints it -- a tree's lines
  cannot be dragged over), said at every width, `esc menu` giving way first
  and then the short words;
  at a question, in the ask field, in the sidebar and in a conversation's
  lines, the keys of that place. The keys that left the row (`ctrl+l look
  again`, `pgup pgdn read back`, `/`, Tab) are `watch.MOVED_KEYS`, in
  `samt watch --help` and the README's window section; the pane letters
  are the sidebar's to show. With no goal file the keys offer no check, and
  `shift+c` starts nothing and says `no goal yet: Home starts one` (item 13). Every scrollbar is a thin line in the secondary
  tone, hovered, grabbed or not (`watch.ThinBar`, item 17). A chat turn is handed the screen the
  question was typed on and what it shows (`ChatView.screen`,
  `screen_text`, `WatchApp.screen_text` — the folded stays folded), so a
  question about "this file" is about a line in front of the user. The
  distance screen folds a complete phase to its heading and opens the
  current phase and any with a not-met or unexamined count, under the goal's
  own bar; a reached goal is said once.
- **Textual and watchdog live in `watch.py` only**, loaded lazily by `cli.py`,
  so `samt check` never pays for either. A watcher that cannot start is a footer
  note; `shift+l` and `shift+c` still work. The pipeline stays synchronous: one thread
  worker at a time, gated by `Session.busy`, never cancelled mid-call.
- **No control character reaches the terminal** (the security review of
  2026-11-25, M1). Every string a widget draws becomes a Textual `Content`
  or a Rich `Text`, and `watch.harden_widgets`, run once when `watch.py` is
  imported, extends the control codes both strip to `screen.CONTROL` (C0
  but tab and newline, ESC among them, and C1). A goal line, a file name,
  a model's words or a command's output is drawn without its escape
  sequences, in every pane, a pane added later included.
  `tests/test_watch.py` renders the window's terminal bytes and pins it.
