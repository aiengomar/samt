# The screens boundary (`screen.py`)

Every screen samt prints, organized for a new user. The twelve style rules
of the plan (Part 1, decided 2026-10-21) live here, each with
the test that pins it, and `screen.py` is their pure half: a `Screen` and
a `Section` that render a title, a body and the question last, with a
`Row` (a file name or a numbered step before its words, the text aligned
under the widest label of its body, as the report puts a path before its
words); the four
items before a paid run; the table of shared messages (`SAID`); the
registry of warnings (`WARNINGS`); the words that may not reach a screen
(`NEVER_ON_SCREEN`); and the number, money and date formatting. The module
imports nothing of samt and is read by `proposer`, `cli` and the rest.
Nothing it says is read by a model, and nothing it renders is a verdict, a
tag, a count or an exit code: the report (`report.render_text`) is
untouched, the instruction and copy blocks of `samt next` are untouched,
and every prompt a model reads is frozen (pinned by `tests/golden/test_next_recorded.py`'s `picture` check).
One exception, on purpose: since the plan the judge's
view and the next writer's picture paste the report's own lines
(`render_text`, no `details`), so a change to the report's lines is a
re-recording.

The rules generalize the one screen rule that already existed, init.md's
"Written for a beginner, still exact for an expert", to every command.
They are introduced by step 2 of the plan (the `screens-module` branch)
and turned on command by command as each screen is converted (steps 3 to
8): a conversion is done when its command's screens are rows of
`tests/test_screens.py`'s captured set. Until a command is converted its
old screen stands; the ratchets below make sure it gets no worse.

## The twelve rules

1. **A screen is a title, a body, and the question last.** One title line
   at column 0, body lines indented two spaces, and -- when it asks
   something -- the question last, saying what Enter does. Section titles
   are fixed words: `samt <command>: <one clause>` before the run --
   `samt check:` for the basic run, under every spelling of it (`samt .`
   and `samt ROOT` are the same command, and their screens say `samt
   check`; step 15 of the plan) -- nothing
   for the checks (the report is the section, on stdout), `The agents`,
   `Result`. A `samt:` prefix stays only on a line that stands alone
   outside a screen: a refusal, a `warning:`, a `notice:`, the pre-commit's
   and the stop hook's lines. A body line never carries it. The streams do
   not change: screens on stderr, the report and `--json` on stdout,
   questions on stdout (they are `input()` prompts).
   *Test:* `assert_shape` over every captured screen; `Screen.lines`; the
   `samt .` ratchet: no string literal and no `--help` text names `samt .`
   but `samt check --help`'s one sentence saying it is `samt check`, and every
   string a model reads that still does is listed by name
   (`SAMT_DOT_ON_THE_WIRE`: the next writer's picture, frozen with its
   recordings).
2. **The most important line comes first, and last.** Within the result
   section: a contradiction, a broken guard, a finding of the agents, then
   everything else, then the checks' one-line summary, then what to do
   next; the result section is the last thing on the screen. The summary
   line (`report.summary_line`, built in step 5) names every problem the
   report holds -- each Done line contradicted with its number, each guard
   broken, the criteria not met -- never only a count (the user's condition
   on question 1). The report keeps its own order. `samt check`'s result
   section (step 5, `cli.result_section`) opens with that line -- the same
   words `samt agents` and `samt next` will print (decided 2026-10-24, in
   place of the plan's mockup sentences, rule 7) -- then, since
   2026-10-25, one line naming the `[met]` criteria that rest on files and
   symbols alone and saying that whether they work is what `samt agents`
   reads (`report.found_line`, docs/boundaries/grounding.md) -- then the notices, each
   its own block under its word, what the investigator used, what the
   ledger or the history had to say, and last where the run was recorded;
   only a deep run's observations come after it, under their own title,
   apart. `samt agents`' result section (step 6, `cli.agents_result`) puts
   the kept findings first, a drift before the rest (`agents.shown_order`),
   then that they are opinions, whether they reach the coding agent, the
   drops and the unread files counted, the notices and where the checks were
   recorded, and the same summary line last -- the one place it is said
   (decided 2026-10-25: until then it was said once more when the checks
   finished, before the agents ran) -- and the report itself is printed
   under `--details` (decided 2026-10-21, question 1). `samt next`'s (step 7, `cli.next_result`) opens with what
   was written -- by the model, as samt's fixed text and why, approved,
   deleted, not reached -- then the notices, the ledger's lines and where
   the checks were recorded, and the same summary line last, the one place
   it is said (decided 2026-10-25). `samt measure`'s (step 8,
   `cli.measure_result`, on stdout where its summary always was) opens with
   one row per measure -- `the checks (samt check)`, `observations (samt check
   --deep)`, `the agents (samt agents)`, each in the user's words -- then
   each difference and each reply that failed, by project and run, then
   what the run made and spent and where it is recorded; each run against
   the bar is `--details`'. `samt doctor`'s summary line comes first since
   step 8: it is the verdict on whether samt can run here.
   *Test:* `test_the_summary_line_names_every_problem_the_report_holds`
   over every golden; `test_the_result_section_comes_after_the_report_and_names_the_problem_first`;
   `test_the_drift_finding_comes_before_goal_reached_and_the_result_is_last`
   (the `drift_module` golden's recorded run);
   `test_the_result_of_samt_next_is_last_and_ends_on_the_checks_line`.
3. **Four items before a question.** (Since 2026-11-16, item 3 of
   the plan: within the daily budget, the line `Within
   today's budget: $0.07 of $0.40 spent, at most $0.11 more. Starting.`
   stands where the question stood, after the same four items; past it,
   `Past today's budget: ...` stands above today's question;
   `ledger.budget_line`, `cli.budgeted`.) Between a before-the-run title and
   its question there are exactly four items with fixed labels, `Does:`,
   `Model:`, `Sent:`, `Cost:` (`screen.LABELS`, `screen.Item`): what will
   happen and how many model calls; the model, the provider and its base
   URL (and the judge's); what leaves this machine, with the withheld
   files named in the same words everywhere; the cost, typical and at
   most, and today's spend. The agent layer's rule 5 is these lines;
   nothing of it goes behind a flag. Setup's probe is one of these
   screens (decided 2026-10-24, step 4: the plan's mockup of it had two
   lines of prose and no base URL; rule 3 and rule 5 won). Step 5 made
   `samt check` (plain and `--deep`), the goal assistant's offer and its typed
   opening, and `samt seal`'s opening these screens, with the price line's
   facts in them and its `note:` lines beneath them; `samt check` asks
   nothing, so its items are the whole screen but for those lines. Three
   choices were the user's, on 2026-10-24: the `Cost:` figures are counted
   on the request about to be sent -- typically its prompt and what the
   recorded runs got back (`measure.TYPICAL`), at most its prompt and its
   output cap (under `--deep`, every call of the budget carrying all the
   text it may read), at the price the provider lists now or the one typed
   (`cli.cost_words`, `ledger.Usage`); with no price, no figure. The
   probes' count in `Does:` is a ceiling read from the goal
   (`cli.probes_ahead`: which symbols are probed is known only after the
   checks). And the cost line reached the draft and `samt seal` too, whose
   later calls each get one line (`cli.session_call`). Step 8 made `samt
   measure`'s opening these items (`cli.measure_screen`): the projects, the
   layers, the runs and the most calls with the transcripts reused; the
   model with the judge's for the agents layer; the sample projects as all
   that is sent; the typical and the most-it-can-cost figures
   (`measure.typical_dollars`, `ceiling_dollars`) with today's spend; the
   question no longer repeats the count, and the price line before each
   project is gone -- each project's line under `Running` carries today's
   spend (`cli.progress_line`), the one rule-5 fact that moves while the
   screen stands. `cli.announce_price` went with it, its last caller. The
   pre-commit's price line stays as it is: a hook's line, standalone under
   rule 1, which the plan's Part 2 does not reword. Step 6
   made `samt agents`' data screen these items (`agents.does_words`,
   `agents.sent_words`, `cli.agents_cost_item`), its `Cost:` figures each
   side at its own price, the judge's beside the specialists'
   (`measure.agents_cost`), and how they were counted under `--details`
   (`measure.agents_cost_details`). Step 7 made `samt next`'s opening these
   items, its `Cost:` the most the checks' call and the instructions samt
   can already name can cost (no typical figure: no recorded `samt next`
   run measures one), and each writer call's line `cli.session_call`'s, as
   the draft's and `samt seal`'s later calls are said (decided 2026-10-24,
   in place of the plan's shorter mockup line, rule 7); its second question,
   `Write the first?`, is gone (decided 2026-10-21, question 4).
   One screen says them otherwise, on purpose (decided 2026-11-12,
   the plan, item 2, question 1; changed 2026-11-13, the
   user's walkthrough): the guide's description screen is the question and
   its field only, and rule 5's facts are its status row, one short line
   (`cli.price_status`): the most a call can cost at the largest first
   call's size, in whole cents rounded up (`at most 1 cent a call`), where a
   price is known, else which source prices it; the model and the host its
   base URL names; today's spend. How many calls is said on the same row as
   Enter starts the draft (`Drafting your goal · call 1 of up to 4`), before
   the first call is sent, and at a terminal each call's line says it. The
   full base URL is Settings', Setup tab. Every other paid screen keeps the
   four items, the draft's typed `--draft` opening and Home's draft row
   among them.
   *Test:* `test_a_screen_is_a_title_four_items_and_the_question_last`;
   `test_the_description_screens_status_is_rule_5s_price_and_the_review_writes_the_goal`;
   per command as converted (`test_setups_probe_is_the_four_items_before_its_question`,
   `test_samt_dot_is_the_four_items_before_its_call`,
   `test_the_draft_and_seal_screens_are_the_four_items`,
   `test_samt_agents_is_the_four_items_before_its_question`,
   `test_samt_next_is_the_four_items_before_its_question`,
   `test_samt_measure_is_the_four_items_before_its_question`).
4. **One line per role; the rounds behind `--details`.** The flag is
   `--details` (decided 2026-10-21, question 3), one flag on `samt check`,
   `samt agents`, `samt next`, `samt measure`, `samt init` and `samt sync`
   (`cli.DetailsOption`). It hides nothing a rule names: never a rule-5
   fact, a warning, a notice, a verdict, a finding or a refusal. Declared
   and plumbed by step 2; a command's screen reads it once that screen is
   converted, and until then the flag folds nothing on it. `samt setup`
   has none (decided 2026-10-24, step 4): the hooks' install lines it
   folded into the summary's `hooks` row are `samt hooks`' to show. On
   `samt check` (step 5) it shows the probe line (its count stays in `Does:`),
   the investigator's rounds (its one line is the result section's) and
   the record of work's lines; since 2026-10-25, in the report, each
   claim's own sentence beneath its verdict line (`the model wrote: ...`)
   and the contradiction block's `claim:` line. The verdict line itself
   says what code checked (docs/boundaries/grounding.md). The report
   `samt agents` and `samt next` print under `--details` is that one. On `samt agents` (step 6) it shows the
   report on stdout, the files listed and how the cost was counted beneath
   the items, each role's rounds beneath its line in `The agents`
   (`conformance  read 4 files; raised 1` is the line without it), each
   drop and the unread block in the result, and the record of work's
   lines; the counts of the drops and the unread files stay without it. On
   `samt next` (step 7) it shows the report on stdout, the picture in tokens
   and how each most-it-can-cost was counted, where an approved instruction
   is stored, and the record of work's lines. On `samt measure` (step 8) it
   shows, beneath the items, the projects' names, what each layer takes and
   how the figures were counted, and where the result and the transcripts
   go; under `Running`, each agent's rounds and its line for the agents
   layer; in the result, each run against the bar with its diagnostics and
   where the transcripts are. The differences and the failed replies stay
   without it. In the window the flag is never typed (step 16 of
   the plan, 2026-11-04): a command run in a pane prints
   what it prints without it, and hands the window beside it what `--details`
   would have printed in its place (`cli.Talk.keep`, through `Talk.either`,
   `Talk.ask_either` and `Talk.more`); once the run ends, each line that has
   something kept beneath it is a count line marked `▸`, and Enter opens
   what is kept, `▾`, or closes it. Kept beneath the line it follows at the
   terminal, or the line it stands in place of -- and, where `--details`
   prints two blocks together, each beneath its own count (the drops beneath
   how many were dropped, the unread block beneath how many files no agent
   read, the record of work beneath where the checks were recorded, the
   report beneath the checks' one line, each role's rounds beneath its line).
   For the run that just ended only, and nowhere but in memory: after a
   restart nothing opens, and the Agents pane says so beneath a stored
   result. The terminal's bytes do not change, with or without the flag.
   *Test:* `test_details_is_one_visible_flag_on_the_six_commands_and_nowhere_else`;
   in the window, `test_watch.py`'s count-line tests.
5. **The report is the model.** New sections copy its habits: a label, two
   spaces, the words; counts as `2 of 3`; a quoted line behind the gutter
   `|`; a path before a symbol. No boxes, no rules of dashes except the two
   marker lines of `samt next`.
   *Test:* `tests/golden/expected/*.txt` unchanged (`test_golden.py`).
6. **`warning:` only for a real problem.** Something that went wrong that
   the user did not ask for and should look at now keeps `samt: warning:`
   (`screen.warning`). Not a warning: a finding dropped by the judge or by
   code (decided 2026-10-21, question 6 -- the result says how many,
   `--details` says which), an observation dropped the same way, a claim
   merged with another, and the `note:` lines that are information, which
   become body lines of their section. `screen.WARNINGS` enumerates every
   warning text by its constant as its command is converted. `samt agents`
   (step 6) prints no drop as a warning any more: the result counts them,
   `--details` names each as `dropped by code: ...` or `dropped by the
   judge: ...` (`agents.dropped_line`); its own warnings are a ledger, a
   store, a baseline or a record that cannot be read or written. `samt
   next` (step 7) prints no `next: warning:` above a finding's instruction
   any more: one body line under its title says how the agents and their
   judge did on the sample projects, in words true for each standing
   (`cli.NEXT_STANDING`, decided 2026-10-24); an instruction that cannot be
   stored or remembered is its warning.
   *Test:* the `warning:` ratchet in `test_no_new_line_brings_an_internal_word_back_into_the_source`.
7. **One situation, one message.** `screen.SAID` holds the messages every
   command shares, and every command prints them through `screen.said`:

   | situation | the one message |
   |---|---|
   | no model resolves for this folder | `this folder is not set up for samt: run \`samt setup <root>\`` and one indented line saying what was found (`proposer.no_model`) |
   | no key for the provider (added 2026-10-21 with step 2) | `no key for <provider>: none in the environment and none stored` and one indented line, `run \`samt setup <root>\` at a terminal to store one, or set <variable>` (`proposer.missing_key`) |
   | a paid command without a terminal | `samt <command> spends money and asks first, so it needs a person at a terminal` |
   | paused | `paused: nothing automatic runs until \`samt resume\`` |
   | the user answered no | `not run; nothing spent` |
   | nothing to do | `<file>: nothing to do` |
   | internal error | unchanged |

   The first two are printed by every paid door today (`samt check`, with and
   without `--deep`; `samt agents`; `samt next`; `samt measure`; `samt
   seal`; `samt init --write --draft`), in the same order everywhere: the
   model is resolved before the key is looked for, so a folder with
   neither gets the not-set-up message. The no-key message is the first
   screen most new users see: it replaced `No OpenRouter credentials
   found. Run samt setup ...` (printed after a `calling` line and a
   measured note), measure's `no key for OpenRouter: samt setup at a
   terminal stores one, or set ... in the shell or <root>/.env` and seal's
   `no key, so no test can be drafted (set ...)`. The other ways in it
   used to list (another provider's key, a local server) are `samt
   setup`'s first question and the providers table in the README. In
   `samt check` the key is settled by `cli._resolved`, which builds the client
   through `proposer.make_client` (the one place a key is read for a call)
   before the price is announced, and hands it to `propose`; the
   investigator and the measure build their own. `nothing_to_do` is
   `samt init`'s and `samt sync`'s since step 3 (one line, the fact
   beneath it indented: `both exist, and samt init never overwrites a
   file`, `the part samt keeps is up to date`); the other three rows take
   their commands as those are converted. `samt agents` took them in step 6:
   `samt agents spends money and asks first, so it needs a person at a
   terminal`, `paused: nothing automatic runs until \`samt resume\``, and
   `not run; nothing spent` after an N (`cli.AGENTS_NEEDS_TERMINAL`,
   `AGENTS_PAUSED`, `AGENTS_NOT_RUN`); `samt next` in step 7
   (`cli.NEXT_NEEDS_TERMINAL`, `NEXT_PAUSED`, `NEXT_NOT_RUN`); `samt
   measure` in step 8 (`cli.MEASURE_NEEDS_TERMINAL`, `MEASURE_PAUSED`,
   `MEASURE_NOT_RUN`).
   *Test:* the two `..._is_the_same_two_lines_on_every_paid_door` tests.
8. **The user's words.** `screen.NEVER_ON_SCREEN` is the table of words
   that may not reach a screen or a `--help` text, and what is said
   instead: pair, standing, row, gate, derived block, sealed read rule,
   the checks' N, P1, destination, off a terminal, proven error, raised
   error. Model text is shown as the model wrote it; a prompt a model
   reads is not a screen. `screen.banned` finds them as whole words.
   *Test:* `assert_shape`, `assert_screen` and `assert_wizard` (setup's
   marks, bodies and questions) over every captured screen; the help ratchet
   (`HELP_WORDS_TODAY`, one row per command, a row never grows); the
   source ratchet (`SOURCE_WORDS_TODAY`) over the four words that appear
   in no prompt, pinned at the counts of 2026-10-21 and allowed only to
   fall.
9. **Numbers, money and dates.** A count of a thousand or more carries a
   separator (`screen.count`); money is `$0.04` in prose and "under a
   cent" below it (`screen.money`; the spend table keeps four decimals and
   the ledger the exact figure); a moment is `2026-10-21 02:15`, in this
   machine's time (`screen.moment`, `screen.day`; decided 2026-10-26: a UTC
   time with a `Z` showed a user tomorrow's date or the wrong hour), while
   what is stored stays UTC, and so does every time a model reads -- the
   writer's picture, an instruction's text and its `-- rests on:` line, the
   stop hook's delivery, the history notices the judge is shown
   (`instructions.when`, `history._when`, `findings._when`); `screen.ZONE`
   is the zone, pinned to UTC by the suite; plurals are right
   (`screen.plural`). Step 8 brought
   `samt history`'s run table (tokens with separators, cost as prose money,
   `under a cent` below a cent -- decided 2026-10-25 in place of the plan's
   `$0.00`, which reads a priced run as free) and `samt history --spend`
   (`ledger.render_days`: a title and an indented body, the money at four
   decimals through `ledger.spend`, `under $0.0001` below that, `1 attempt`
   -- defect C).
   *Test:* `test_numbers_money_and_moments_read_as_the_plan_says`;
   `test_a_moment_is_shown_in_this_machines_time_and_stored_in_utc`;
   `test_the_spend_view_is_a_title_and_an_indented_body`.

   A paragraph typed at a prompt -- the draft's description and answers,
   `samt next`'s edit -- is read by one function, `screen.paragraph`, and
   one Enter answers it, in the window and at a terminal (decided
   2026-11-04, the plan, item 3, replacing
   2026-10-26's lines until an empty one): the first line after `> `, then,
   with no prompt, only the lines already waiting (the rest of a paste,
   `screen.typed_ahead`), so a pasted paragraph arrives whole; it ends when
   nothing waits, or at an empty line with nothing waiting -- an empty line
   inside a paste is kept (moved 2026-11-21, from a trial: a GitHub issue's
   first blank line ended the description and its rest answered the
   questions after it). No mark is printed after the first line, and the
   intros say Enter. In the window nothing waits and the field keeps a
   pasted paragraph in its one line with its line breaks shown as
   `screen.PASTE_BREAK`, given back as line breaks in the answer (until
   2026-11-21 joined with a space, which broke a pasted issue's code). A paste that reaches a
   terminal slower than its first line is read ends at the lines that had
   arrived, and the next question reads the rest, as a terminal's buffer
   always has it: a line of prose at a `[y/N]` question is a no.
   *Test:* `test_one_enter_answers_a_paragraph_and_a_paste_waiting_is_read_whole`.

   A `[y/N]` or `[Y/n]` question answered in another script -- Arabic or
   any letter that is not Latin, what a `y` becomes on another keyboard
   layout -- is no answer (decided 2026-11-05, the plan,
   item 21): `screen.SWITCH_LAYOUT` is said and the same question is asked
   again, never a yes. One rule, `screen.in_latin`, in the two readers every
   question goes through, `setup.read_line` at a terminal and
   `watch.Bridge.ask` in the window; the window's quit question says it on
   the status line and stays. Enter alone and end of input keep their
   meaning. A yes-or-no that also takes words (`screen.WORDS_TOO`) asks
   again only a one-word answer in another script, and a change of several
   words in any language is a change. The draft's review was the one such
   question until 2026-11-12; it is a choice of three since
   (docs/boundaries/draft.md), its change typed on a screen of its own.
   *Test:* `test_a_y_or_n_typed_on_another_layout_is_said_and_asked_again_and_never_a_yes`.

   In the window (decided 2026-11-12, the plan, item 1),
   a `[y/N]` or `[Y/n]` question that takes no words (`screen.a_choice`) is
   a *choice*: its question without its mark (`screen.choice_words`), then
   rows `y  Yes` and `n  No`, the `▸` on the one Enter is. A letter answers
   at one press; a letter in another script answers nothing, and the window
   says `switch the keyboard to English letters, or use ↑↓ and Enter` with
   the question still waiting -- never a re-ask, never a yes. At a terminal
   nothing changes: the line typed is read by `setup.read_line` as above. A
   choice a body names (`Talk.choose(letters=...)`, the guide's welcome) is
   printed at a terminal with its letters, and a letter, Enter or a number
   answers it.
   *Test:* `tests/test_keyboard.py`.
10. **Width and one idea per line.** No line wider than 80 columns, broken
    between words (`screen.wrap`); a path or a model id longer than that
    stays whole, and a line is excused only when one such word accounts
    for the overrun (`screen.overwide`). `samt hooks`' status rows wrap
    under their label's column, a backtick-quoted command kept whole
    (decided 2026-10-25 over rows printed as they were, which
    reached 130 columns).
    *Test:* `assert_shape`; `test_the_width_rule_excuses_one_whole_path_or_model_id_and_nothing_else`;
    `test_samt_hooks_status_wraps_to_the_width_and_says_the_users_words`.
11. **Every fact keeps a home.** A fact that leaves a default screen has a
    named new home: `--details`, the result section's count, `samt
    history`, `samt doctor` or `samt setup --show`. The plan's moved-facts
    table lists each; no fact is dropped, and the verdicts, tags, counts,
    exit codes, history entries and ledger lines do not change.
    *Test:* one assertion per moved fact, in the per-command tests as
    converted.
12. **Help follows.** `--help` texts use the same words and the same shape:
    one clause of what the command does, then the flags.
    *Test:* the help ratchet.

## What a printed line may carry

Added by the security review of 2026-11-25 (M1). A line samt prints at a
terminal carries no control character but tab and newline:
`screen.printable` drops C0 (ESC among them) and C1, and `screen.emit`,
the package's one `print`, applies it to every value it prints -- the
report, a screen, a warning, a hook's line, a prompt (`setup.read_line`,
`setup.read_secret`). What is left of an escape sequence is its visible
tail. The rule is applied where a line is printed, never to what a
verifier checks or a model reads: `report.render_text` and every prompt
are unchanged, so no recorded transcript moves. `tests/test_screens.py`
pins that `emit` is the only `print`; the window holds the same set
(`docs/boundaries/watch.md`). The MCP server's results are data for a
client and are not changed: `check_claim` takes heads copied from
`snapshot` byte for byte.

## What this boundary does not touch

The report (its verdict lines changed on 2026-10-25 under
docs/boundaries/grounding.md, not under this boundary), the instruction
and copy blocks, and every prompt: the
proposer's, the specialists' openings, the judge's view, the writer's
picture. Where a function serves both a screen and a prompt, the screen
gets a function of its own and the prompt keeps the old one, because a
recorded transcript measures the prompt it was recorded on. The chat and
the MCP server are out of the plan (the watch and MCP boundaries); the one
string of theirs it touches is `sync.STALE`. The window's own lines stay
the watch boundary's, but a command's screen shown in one of its panes --
the command's body run as a conversation (the plan,
step 4 onward) -- comes under rules 1 to 3, 6 to 8, 10 (at the pane's
width: the pane breaks a line again only where the command did not, by
where `screen.wrap` broke it, `screen.noting`) and 11.
