# The consent boundary (`samt setup`, `samt pause`, `trust.py`, `ledger.py`)

Every "may Samt spend money, run code or act on its own" answer used to be a
typed flag on one command (`--run-tests`, `--report`, `--verify`, `--run`).
`samt setup` records the answer once per project, outside the repo, and every
command reads it. Three modes, chosen once and changed by re-running setup:

- **Manual** — only the always-on protections; every check is typed.
- **Balanced** — samt looks again on its own, for free (the window on save
  and at launch, the hooks); a check that runs code or costs money waits for
  you.
- **Automatic** — spends up to a daily budget without asking (said so on
  every screen since 2026-11-16, item 3 of the plan: the
  budget is the daily limit Automatic always had, renamed on screen only,
  `--limit` keeping its name). Within it, work samt starts on its own runs
  as before, and a paid step a person starts -- `samt agents`, `samt
  next`'s first question, `samt check --deep` in the window -- says its four
  items and then, where its most fits what is left of today's budget, one
  line in place of its question (`ledger.within`: Automatic, not paused,
  the destination confirmed at a terminal, no unpriced call today, today's
  spend plus the step's most -- never its typical figure -- at or under the
  budget); past it, one line above today's question. Never covered, always
  asked: `samt measure`, `samt seal`, the goal draft, setup's probe, and
  each instruction's approve, edit or delete in `samt next`.

**On a folder not set up, one screen of defaults** (decided 2026-11-10,
the plan, item 1). `samt setup` at a terminal with
no flag, on a folder whose entry has no confirmed setup, runs the guide
from its key screen on (`cli.first_run_body`), and so do plain `samt` and
`samt init --write`. In place of the questions below, the guide's last
screen says what one Enter does (`setup.ready_lines`), one line each:
the tests run -- `RUNS YOUR TESTS`, with the goal's command count -- and
the hooks; it records Balanced with them, the default timeout, and
where automatic work goes. Since 2026-11-12 (the plan,
item 2) it has no mode line: the mode is said on its status row (`All
free: nothing paid runs on its own`), on Home's status line once the
folder is set up, until the first check, and on Settings' Setup tab,
and recorded as before (`setup.GUIDE_MODE`). Since 2026-11-16 (item 3 of
the plan) one screen comes before that last one where the
provider prices its calls and lists a price for the model now
(`cli._priced_now`; elsewhere the guide asks no price): `Let samt spend up
to $0.40 a day without asking?`, the figure samt's own arithmetic on the
live price (`cli.suggested_budget`: since 2026-11-21 twenty rounds of a
check and a run of the agents at what each typically costs, rounded up to
the next 10 cents and kept between $0.10 and $0.50 -- until then three
rounds at the most each could cost, which read $1.70 a day for runs that
cost about a cent; the budget binds per call in the closed loop, so the
worst case is not what it must cover),
the mark on `n` so that Enter alone grants nothing, `y` the figure, `o`
another amount. A yes records Automatic with it as the daily limit, said
on the last screen's `budget` line and its status row; `n` leaves that
screen and what it records as they were. Where automatic work goes: the measured default on the
provider the key is for, said and not asked, the key in use bound to it.
Where a key is held and no model resolves -- nothing measured on its
provider, none chosen, no `SAMT_MODEL` -- a screen asks the model before
the goal's, whose draft needs one (`cli._guide_model`: the models
measured here, else the provider's list through `setup.candidates`), and
the last screen's `model` line says the choice or `NONE CHOSEN`; until
2026-12-22 the guide recorded such a setup with no model, and `samt
check` then said the folder was not set up. A key found only in this
folder's `.env`, which picked the provider on its own, is asked about
first (`cli._guide_env_key`: `Use the Groq key in this folder's .env for
samt?`, since 2026-12-22): it is often the project's own key. Yes uses
it; no opens the key screen, and the declined key is bound to nothing
recorded. `c` asks the questions below line by line, each with that
screen's answer as its default, the drift question excepted: the drift
screen answered it (since 2026-12-22); `n` records nothing. The probe is not offered on this
first run: it stays in `samt setup` on a folder set up and in `samt
doctor`. `trust.Consent`'s own defaults stay Manual: a folder never set up
still runs and spends nothing in CI. On a folder set up, and whenever a
flag is given, setup asks as it always has, Enter keeping each answer.

At a terminal setup opens with one screen naming its five questions, in
the order it asks them (`setup.OPENING`; step 4 of the plan,
2026-10-24 -- until then the model was asked after the hooks though init's
offer promised it second): 1, where model calls go and the key (below,
"The stored key"); 2, the model; 3, the mode; 4, whether to run the
project's tests; 5, whether to install the hooks (not asked in Manual — a
hook is an automatic check, and the screen says so under its mark; the
question names the coding agents found here, `hooks.question_words` over
`hooks.detect`, or says how to add a stop hook later when none is). Each
is a progress mark and a title (`setup.mark`: `3 of 5  How much samt does
on its own`); a follow-up -- the key after the provider, the timeout
after the tests -- is titled under its question with no number of its own
(`setup.follow`, since 2026-12-22: `4 of 5` said twice read as a count
gone wrong). Two more are
asked only where they apply, each titled `one more:` (`setup.one_more`):
a daily spend limit (required for Automatic), and — on a provider whose
row sends no price with its responses — the price: what the selected
model costs per million input and output tokens (`--price-in`,
`--price-out`). A question the environment answers (`SAMT_PROVIDER`,
`SAMT_MODEL`, a key exported) is said under its mark with what answered
it and not asked; the variables that can answer one are named once, in
the opening. Since
2026-10-13 (piece 7 of the plan) a yes typed at the
tests question has one follow-up: how long each test command may take
(`setup._ask_timeout`: Enter keeps the recorded answer, else the default,
120, said as the default, with an example; `--timeout SECONDS` answers it
by flag, and a tests answer given by flag has no follow-up, so every flag
given still asks nothing). The answer is `Consent.timeout`, read by every
door that runs a command (`setup.timeout_for`: the typed `--timeout`, else
this, else the default -- see "Command execution"), and it is a consent
answer because a longer limit lets a repository's code run longer
unattended: off a terminal a longer one is a raise and a shorter one is
not. At a
terminal it also records the **destination**: the provider, model and
endpoint a call would go to as setup runs, the project's `.env` applied,
said back on screen and sealed beside the price (`trust.Destination`);
off a terminal the recorded one is kept, whatever the environment names
now. Since 2026-10-10 no row of the providers table names a default
model (the plan), so where `SAMT_MODEL` names none
setup at a terminal asks the model question (`setup.ask_model`, offered
by `cli.model_offer`): Enter keeps the model recorded for this project,
else takes the measured default -- the best standing on the row that the
provider's list still shows. Every measured model is one numbered row
with one plain sentence (`measure.short_words`: `works`, `works; samt check
--deep sometimes fails`, `samt check --deep will not work with it`; the
counts behind it -- runs, failed replies, the bar, whether it ranks -- are
`samt doctor`'s, since 2026-10-12), then two rows of the screen's own:
*pick from all <provider> models* opens the provider's list through
Samt's hard filters (`setup.candidates`: on OpenRouter only ids served
with `tool_choice` and no variant suffix, cheapest first at Samt's own
mix; elsewhere by name, less the ids a row names as no chat model --
`Provider.not_chat`, on Groq `whisper`, `orpheus`, `tts`, `prompt-guard`,
`llama-guard` and `safeguard`, since 2026-12-22; such a model is still
typeable by name), twenty a screen, every entry labelled not
measured; *type a model name* asks for one. An id typed at the question,
`list` and `none` are still read, unadvertised; `none` leaves it unset
(`setup.NO_MODEL_CHOSEN`); end of input keeps what Samt would use; a
number beyond the rows or the list is asked again, never taken as an id
(2026-10-24: `9` was recorded as the model).
Choosing pins the model: `proposer.resolution` reads the chosen
destination before the measured default, Samt never switches it, and one
note beside the price says when the measured default outranks it. Off a
terminal nothing is asked and nothing chosen, never a guess. Every screen
setup shows keeps to the rules of docs/boundaries/screens.md (2026-10-21;
the init boundary's rule of 2026-10-12, generalized): a title, the body
indented, the question last saying what Enter does, no line wider than
80, and no internal term -- the destination is said as "automatic work
goes to <model> on <provider> and nowhere else", once every question is
answered (`setup.said_back`), and on the summary's `model` line; the word
stays in this document, the doctor and the code. The summary is one row
per answer, the most telling first, the tests' timeout on the `run tests`
row and the hook files on the `hooks` row (`setup.Applied`; what `samt
hooks --install` would say beyond them is `samt hooks`' to show,
decided 2026-10-24, since setup has no `--details`), and where the answers
are recorded on its last line, once. Setup's last question, the probe,
is the four items of every paid question (screens.md, rule 3, decided
2026-10-24) and its answer is setup's own (`setup.probe_lines`); the
strict words and the upstream stay on `samt doctor`'s provider line. The
price is for that destination. It is required for Automatic on
a row that sends none, free by default for a server on this machine
(`setup.loopback`: `localhost`, a 127.x address, `::1`; said), and a price
of 0 anywhere else — a local server off this machine included — is typed
with a confirmation that the limit will count nothing. `samt pause [ROOT|--all]` stops everything automatic until `samt
resume`. What each mode does:

| action | Manual | Balanced | Automatic |
|---|---|---|---|
| typed at a terminal: `samt check` (`samt .`), `shift+c` (check), `shift+l` (look again), `samt doctor`'s probe | runs, price announced, recorded | same | same; the step's question (where it has one: `samt agents`, `samt next`'s first, `--deep` in the window) is skipped while its most fits today's budget, the four items said; past it, asked as in the other modes; never a block |
| a model call from a process with no terminal: `samt check` in a script or an agent's shell, MCP `report`, doctor's probe off a tty | refused, exit 2, nothing spent, the reason and how to allow it on stderr | refused the same way | runs when the ledger allows, and only to the destination confirmed at a terminal; held with the reason otherwise |
| `test_passes` on a typed run | `--run-tests` typed or the setup answer | same | same |
| load-bearing probes | on a check where commands may run, for each paired line whose command came out VERIFIED; the extra runs are said before they start | same | same |
| sealed tests | run on a copy wherever commands may run; where they may not, the criterion is `[not run: pass --run-tests]` | same | same |
| probes and sealed tests during a look again | `shift+l`: sealed tests re-run when consented, the last check's probe results carried | on save: both carried, and the header says so | on save: sealed tests re-run when consented, probe results carried |
| `samt seal`: draft, show, run, remove | typed at a terminal; refused off one | same | same |
| `samt check --deep`: an investigation, up to `deep.Budget` | typed at a terminal: runs, priced before the first call; off one: refused, exit 2, nothing spent | same | off a terminal: runs while the ledger allows, asked again before every call |
| look again on save | no (the window says `shift+l`); the one read at launch that draws the screen happens in every mode | yes | yes |
| commands during an on-save recheck | — | not re-run: the last look's command results are carried and the header says so | re-run when consented |
| pre-commit and Stop hook, if installed | free check only | free check only | pre-commit: free check, then `samt check`'s run when allowed, without the probes (a commit stays quick); stop hook: the closed loop, within the budget -- after a turn that changed files, the check, then the agents when their pair cleared and every role's first call fits what is left, each later call sent only while its own most fits, at most `loop.LOOP_ROUNDS` rounds a task (docs/boundaries/hooks.md, the second rule) |
| a check in the window without a keypress | never | never | once after the launch check, then after a check that followed a change, at most once per `watch.AUTO_INTERVAL`, when the ledger allows |
| paused | — | nothing automatic; the footer and stderr say `samt resume` | same |

Beside the mode, one answer that watches the agent rather than letting
Samt act: **watching for drift** (`Consent.lanes`, `lane_limit`; 2026-12-21,
docs/boundaries/lane.md). It runs nothing, calls no model and spends
nothing, so it turns the other way at `setup.raises`: off a terminal a flag
may turn it on or lower the limit, and turning it off or raising the limit
is the raise a coding agent's shell must not grant itself. Both fields are
left out of the fingerprint while None, so no entry written before them
reads as Manual on upgrade.

## The nine protections

Nine protections hold in every mode, Automatic included:

1. **Samt never writes FINAL_RESULT.md or the Done section.** (`samt init
   --write` creates a goal file only where there is none.)
2. **Samt never commits, deletes, reverts or rolls back anything.** A
   commit a person typed may carry samt's part of PROJECT_STATE.md, which
   the pre-commit brought up to date and staged, and said so (since
   2026-11-16; the hooks boundary's first rule).
3. **Commands only from the closed runner list, quoted from the goal**
   (layers 2–5 of "Command execution", unchanged). Three things run that are
   not a model's transcription, and none widens the list: a command the goal
   quotes in backticks is run as quoted, whether or not a model claimed it
   (see "Grounding"); a probe re-runs a command the goal already quoted, on a
   copy; a sealed test runs the project's own detected runner
   (`init.detect_runner`) on the one file the user approved at a terminal,
   on a copy. Every such argv is built by code and validated by constructing
   `TestPassesEvidence`.
4. **Automatic cannot exist without a spend limit, a destination, and a
   price to count toward it** — `trust.Consent` refuses to construct an
   Automatic entry with no limit; `samt setup` at a terminal refuses to
   record one without a destination (`setup.NEEDS_DESTINATION`) or, on a
   provider that sends no price, without a typed price
   (`setup.needs_price`); and `ledger.allowed` refuses the call itself
   (`ledger.refusal`, on the `Wire` every door passes) when it is not to
   the destination confirmed at a terminal — one provider, one model, one
   endpoint, `trust.Destination`, and the key in use then as a keyed digest
   (`Consent.key_digest`), sealed under the fingerprint — or, on a
   row that sends no price, when no price is typed. Every row, OpenRouter
   included: its model id decides which vendor is forwarded the project's
   text, so a `.env` naming another model moves the text as surely as
   another server would. Where project text goes without a typed command
   is decided like the price: at a terminal, never by a file the agent can
   write. "Free by default" is for a server on this machine only
   (`setup.loopback`). Reaching the limit pauses automatic paid work and
   says so. Typed work at a terminal is the user's act and is never
   blocked: the price line naming the model, provider and endpoint is its
   protection.
5. **Consent lives outside the repo**, in the user's config directory, keyed
   by project path: `%LOCALAPPDATA%\samt\trust.json` on Windows,
   `~/Library/Application Support/samt/trust.json` on macOS,
   `${XDG_CONFIG_HOME:-~/.config}/samt/trust.json` elsewhere (local, not
   roaming: the keys are this machine's paths). A cloned repo can never
   enable anything for itself; a folder seen for the first time — or moved,
   or renamed — is Manual until the user runs setup. No environment variable
   moves the file (one lever fewer; tests redirect `trust.config_dir`).
6. **Every model call and every command Samt runs is recorded with its
   cost** — the ledger, `<config>/samt/spend/`, one line per call or command,
   read back by `samt history --spend`. A model-call line says where its
   cost came from (`priced`): `provider`, the figure on the response;
   `user`, the provider's token counts times the price the user typed, an
   estimate the spend view shows in its own column; `none`, no figure and
   no price that covered the call, which ends the automatic day as it
   always did. An investigation's reads are there
   too, one `read` line each — the tool, its target and the bytes returned,
   never the text — and they are not model calls: the day's totals count
   them apart. A line is read with the keys a withdrawn feature wrote
   dropped (`ledger.RETIRED`: `investigator`, on every line from
   2026-10-14 to 2026-10-16), never skipped for them: a skipped line is a
   call the day forgets. It sits beside the trust file, not in
   `.samt/`, so nothing inside the repo can reset the day's spend by deleting
   a directory. It holds no verdict, so the history boundary does not move.
7. **`samt pause` works from anywhere and always wins.** It is a flag in the
   trust file, read fresh before every automatic action, so a pause typed in
   another terminal lands on the next event. `samt resume` is the raise it
   undoes, so it needs a terminal (`setup.interactive`); off one it exits 2
   with the flag untouched.
8. **A model call from a process with no terminal is an automatic action.**
   Samt cannot tell a person from a coding agent, and a typed run was never
   blocked — so an agent once ran `samt .` on its own and spent money
   unasked. Now `ledger.permit` answers every paid call: at a terminal it is
   typed and goes; without one it is `allowed`'s question — Automatic mode,
   under the limit, not paused — and otherwise the call is refused before
   anything is sent, with the reason and how to allow it (run it at a
   terminal, or choose Automatic with a limit there), exit 2 for `samt check`, a
   `ToolError` for MCP `report`, a `skip` line for doctor's probe; nothing
   spent, nothing recorded. The pre-commit already asked this. The terminal
   test is stdin alone (`setup.terminal`), because a person's report may be
   piped (`samt check --json > out.json`); `setup.interactive` (both streams)
   stays the test for whether Samt may *ask*. The window always has a
   terminal, so `shift+c`, `--run`, its rows and the chat are unchanged. Known limit:
   a harness that allocates a pty passes as a person. Consequence, by
   design: CI never has a terminal and can never be granted Automatic (see
   "Non-interactive use"), so CI spends nothing; it keeps `samt sync`,
   `samt doctor --offline` and the hooks' free half.
9. **An entry in the trust file counts only while it carries Samt's
   fingerprint.** `samt setup` refuses a raise off a terminal, but the file
   is plain JSON, and an agent running as the user can edit it and hand
   itself Automatic and a limit. So every write Samt makes there — `samt
   setup`, `samt pause`, `samt resume` — also writes `trust.seal` beside it:
   one sha256 per project over the project's key and its entry
   (`trust.fingerprint`), and one over the pause-everything flag.
   `trust.load`, the one function every reader goes through, returns an
   entry whose fingerprint is missing or different as Manual, with one line
   that says why and what restores it: `samt setup` at a terminal. A
   pause-everything flag that no longer matches its fingerprint reads as
   paused until `samt resume --all`. Three rules keep the check from
   blessing an edit or locking anyone out. *Setup seals what it writes*:
   what it writes was resolved from `load`'s lowered view, so off a terminal
   it is Manual at most (`setup.raises` is unchanged), and at a terminal it
   is the person's answer — setup at a terminal always restores. *Pause and
   resume never bless*: they re-seal an entry only if it matched before the
   write, `--all` included, and every other project's fingerprint is carried
   as it was, never recomputed. *A mismatch only lowers*: a missing or
   damaged `trust.seal` is every entry Manual, never an error, and the next
   write replaces it. An entry written before fingerprints has none, so a
   project set up with an older Samt is Manual until one `samt setup` — the
   alternative, trusting an entry with no fingerprint, would let deleting
   the fingerprint undo the check. The limit, said plainly: the fingerprint
   is not a secret and not a signature. It catches the entry edited alone;
   an agent that rewrites both files is not caught, and what stops that
   agent is isolation, not a better hash (README, "Samt and an agent
   determined to cheat").

Spend is **the provider's reported cost, else the price the user typed,
never a table Samt ships**. Three sources, in order, and every model-call
line of the ledger says which (`priced`): `provider` — OpenRouter's
`usage.cost`, requested with `usage.include`, the only row that sends one;
`user` — the provider's token counts times the two numbers typed at `samt
setup` for that provider and model (`trust.Price`, `ledger.estimate`), an
estimate, counted toward the limit and shown in its own column by `samt
history --spend`; `none` — no figure and no price that covers the call,
recorded with `cost: null`, and one such call stops automatic paid work for
the rest of the local calendar day, with the reason on screen; the price
line names the day's unpriced calls by kind (`ledger.KIND_WORDS`: `(1
unpriced: 1 doctor probe)`), so the user can tell which call it was; the
kinds are `ledger.Kind`'s closed list, which gained `next` on 2026-10-19
(`samt next`'s writer call, `next instruction call`) -- a kind of its own
rather than `investigate` with a role, so a reader of that parenthesis looks
in the right place. A
reply that came back and was billed is never `none`: a probe that failed
on its reply keeps the response's count and cost (`proposer.ProbeFailed`,
2026-10-09). A table of
Samt's own would drift, and a wrong number under a hard limit is worse than
none; a number the user chose is theirs, and it is theirs for the one
destination recorded beside it. Two more facts ride on a model-call line,
recorded and never acted on (2026-10-09): `tokens.reasoning`, the part of
`out` the provider reported as the model's reasoning (inside `out`, billed
as output; `samt history --spend` says the day's sum apart), and -- on a
`measure` line -- `seconds`, how long this machine waited for the
completion, so a slow run says whether the time was the model's or this
machine's. **Every attempt the SDK makes is counted** (2026-10-09): the
SDK retries a timeout, a connection error, a 408, 409, 429 or a 5xx twice
before giving up, each a request the provider may bill, and a limit that
cannot see them is not a limit. So the client Samt builds counts its
requests (`proposer.Attempts`, `build_client`), `complete` puts the count
beyond the one that answered on the completion (`retries_of`), every
model-call line carries it (`retries`), the day's total counts each
retried attempt at its call's cost -- an upper figure, since a rejected
attempt was not billed and a timed-out one may have been -- `samt history
--spend` says the day's retries apart, and the line after the call says it
on the screen (`cli.retried_line`: `retried twice -- 3 attempts sent, each
counted toward the limit`). The SDK's retries themselves stay as they are.
Every attempt has `proposer.CALL_SECONDS` (300) to answer, on every client
Samt builds (the investigator's rounds set a smaller one per call), so one
call can take up to three timeouts. A call no attempt answered
(`proposer.TimedOut`: the seconds waited and the attempts made, said on the
screen) is a ledger line with no count and no price (`cli.unanswered`,
`deep.investigate`'s `paid(None, None, retries)`): the provider may have
billed any attempt, so the day's total is a floor, as for any unpriced
call.

**Where project text goes without a typed command is decided like the
price: at a terminal, sealed beside trust.json, never by a file the agent
can write.** The destination is one provider, one model and one endpoint,
and `ledger.allowed` holds every automatic call against it before anything
is sent (`ledger.refusal`, on the `Wire` every door builds from the shell
and the project's `.env` as they stand now): none confirmed, or another
than this call's, is refused with both named — the endpoints too when they
differ or the row is the local one. Every row, OpenRouter included: its
model id decides which vendor is forwarded the text, so a `.env` naming
another model moves the text as surely as another server would. Found
2026-10-08: a free price for the local row with no endpoint on it covered
any host `SAMT_BASE_URL` named. Then the price, on a row that sends none —
OpenAI, Anthropic, Gemini, xAI, DeepSeek, Mistral, Groq, a local server:
automatic paid work is refused *before* the day's first call, not after it,
unless a price is typed for the destination (`ledger.typed`), since that
call would otherwise be made under a limit it could never count toward.
Each refusal says what lifts it — `samt setup` at a terminal, or `samt
setup --price-in USD --price-out USD` — and a run typed at a terminal still
goes, with the price line naming the model, provider and endpoint as its
protection. A response with no usage cannot be counted even under a typed
price: the line is `none` and the day ends as it always did. The price line
before every call ends with which source will price it
(`ledger.price_words`): `priced by the provider`, `priced by you: $0.4 in /
$1.6 out per million tokens`, or `unpriced: openai sends no price and none
is typed for gpt-5`. Every door asks the same question with the same
argument: `samt check`, the pre-commit, the MCP `report` tool, the window's
automatic proposal, the doctor's probe; a test pins that each passes the
wire. `--run-tests` typed does exactly what it always did; the setup
answer can add a standing yes and never a no. Consent is read once at launch
beside the flag (the MCP server and the window capture both then), and
re-read only before an automatic action.

**The window asks the same questions** (step 5 of
the plan). Settings' `Setup` tab runs `samt setup`'s five
questions, the probe last, through setup's own functions (`setup.resolve`,
`setup.ask_key`, `setup.apply`, `trust.seal`): the same answers make the
same trust file, fingerprint and destination as at a terminal. The key is
typed into a hidden field that draws nothing of it -- not a character, not
its length, as `getpass` shows nothing -- and reaches `keystore` alone: no
transcript, no screen text handed to the chat, no kept traceback holds it.
The consent answers keep their one path; the window adds no other.

**Non-interactive use never prompts and never hangs.** Two tests, each for
its own question: a tty on both stdin and stdout (`setup.interactive`) says
whether Samt may ask; a tty on stdin (`setup.terminal`) says whether a
person typed the command (protection 8). Without the first, `samt setup`
may only *lower* consent — a lower mode, a lower limit, a shorter timeout,
run-tests off, hooks off — each as a flag, and a flag left out keeps the
current answer; raising anything (a higher mode, a higher limit, a limit
where there was none, a timeout above the recorded one or above the default
where none is, run-tests on, hooks on, any price — lower, higher or zero,
since a price is what the limit counts in — `samt resume`) needs a terminal, and
the refusal names every raise at once with nothing written
(`setup.raises`). So an agent cannot run `samt setup . --mode automatic
--limit 100` and grant itself a budget, nor `--price-in 0 --price-out 0`
and price its row free, and a first entry off a terminal can only be
Manual.
`samt init` prints the next step instead of offering setup; no other command
ever asks anything. Without the second, a model call is an automatic action: refused
in Manual and Balanced with the reason, held by the ledger in Automatic. A
folder with no entry is Manual, so CI runs nothing and spends nothing.

**An entry samt cannot confirm is said where setup will not run, never
where it will.** `trust.load` returns such an entry (fingerprint missing or
different: an older samt wrote it, or the file was edited) as Manual with
one note in a new user's words (`trust.unconfirmed_note`: what was found,
why it is ignored, what puts it right — never the word "fingerprint"). `samt
.`, the window and `samt setup --show` say it. `samt setup`'s write and
the wizard inside `samt init --write` do not: they are about to replace the
entry with a sealed one, and a warning about the thing being fixed read as
a fault on a folder seconds old (a trial, 2026-10-08, met it twice — once
from the draft offer's consent read, once before the wizard; the write path
was verified sound and the entry was an earlier run's at the same path).
`trust.unconfirmed(note)` is how a caller tells that note from the others,
which are always said. `samt init` says it once where setup will not run
now — off a terminal, or when the offer is declined — before the `next:`
line that names setup.

`trust.py` and `ledger.py` import no LLM SDK, not the proposer and not the
verifier; `setup.py` imports them and `hooks.py`, and nothing that reaches a
model. The two features whose only purpose was a paid action behind a typed
flag were retired with this boundary: `samt sync --report` (its fences are
still stripped by the loader forever and removed by the next `samt sync
--write`) and `samt hooks --install --verify` (the pre-commit is one script
in every mode, `samt hooks --pre-commit`, and the mode decides).

**The stored key** (2026-10-11, the plan). At a
terminal `samt setup` asks the provider and then its key; the key is typed
with the input hidden (`setup.read_secret`: a terminal that cannot hide it
is refused, never echoed), never carried by a flag, and stored at once by
`keystore.py` in one of two places: the OS credential store, through a
closed list of `keyring` backends (`keystore.STORES`; `get_keyring` is
never called, so no environment variable, config file or plaintext backend
chooses one), every call bounded in a worker thread -- 60 seconds at a
terminal, where a Keychain dialog has to be read, 3 off one; or, where
no store answers, a file beside trust.json created 0600 in a 0700 folder
and never chmodded after -- said when it happens, never silently (`--store
auto|keyring|file`; `keyring` fails loudly). `keys/index.json` records which
place holds each key, and a read comes from that place only: a store that
does not answer is said with what to do, never a reason to read elsewhere.
The key's sources, in order: the shell, the project's `.env`, the stored key
(`proposer.credential`, the one function that reads a key); the store is
not read while the environment holds one, and a stored value never enters
`os.environ` or a child process -- it goes to `build_client` for its own
row's base URL only. Off a terminal nothing is asked or stored; `samt setup
--forget-key` removes every stored key from anywhere (it only lowers),
alone. **The key is bound to the destination**: setup seals a keyed digest
of the key in use (`keystore.digest`, HMAC over the variable and the key
under `keys/binding.key`; never the value) as `Consent.key_digest`, left out
of the fingerprint while unset so no earlier entry is lowered; automatic
work whose key is another is refused before the call (`ledger.refusal`), a
typed run's price line says where its key came from, and Automatic on a row
that reads a key is refused at setup without one (`setup.needs_key`). The
honest limit, for both places: neither hides the key from a program running
as the user, which can read it with the OS call Samt makes or by opening the
file, as it can read the shell's environment; both keep it out of the
project and out of git. What stops that agent is isolation.

## What a `.env` can do

Moved here word for word from CLAUDE.md's "Language & stack" on 2026-11-04
(step 14 of the plan), when CLAUDE.md reached its size
cap; CLAUDE.md keeps the rule's first clause and points here.

- Those variables — one key per row, `SAMT_MODEL`, `SAMT_PROVIDER`,
  `SAMT_BASE_URL` — may also come from `ROOT/.env`, and **nothing else may**:
  `env.ALLOWED` is a closed list for the same reason `RUNNERS` is. A `.env`
  lives inside the project Samt was pointed at, so "what a `.env` can do" has
  to stay a finite statement — it fills a variable the shell left unset, and
  never overwrites one the user exported. Adding a name to that list means
  handing a cloned repository a new lever; do it on purpose or not at all.
  The list grew on purpose with the table, and the lever to know about is
  `SAMT_BASE_URL`: a `.env` can point Samt at a different *server*, which is
  why `samt doctor` and the price line print the provider and its base URL
  beside the model, before the first call. That line was the whole
  protection for a typed run until the security review of 2026-11-25
  (M2): a `.env` is in the folder, which may be a branch someone else
  wrote, so a typed run at a terminal whose provider, base URL, model or
  key comes from the project's `.env` and is not what the destination
  recorded at setup holds -- or with nothing recorded -- now says what the
  `.env` set and asks `[y/N]` before anything is sent, whatever the budget
  (`cli.permit_call`, `ledger.unconfirmed_env`; the window's `shift+c` runs
  `samt check`'s body as the Report tab's conversation to ask it). A no is
  `Held`, nothing sent. The screen says `key from ./.env` whenever the key
  is the `.env`'s: it outranks the key setup stored. Setup's probe sends
  a fixed question, no project text, and is not asked. For automatic work there is a second, found
  on 2026-10-08 when a free price for the local row covered any host a
  `.env` named: the destination — provider, model and endpoint — is
  confirmed at a terminal and sealed beside trust.json
  (`trust.Destination`), so where project text goes without a typed command
  is decided like the price, and a `.env` naming any other server or model
  is refused off a terminal, both named. The model too, on every row:
  OpenRouter forwards the request to the vendor the model id names.
