# Samt

**Where am I relative to my goal, and what is the next step?**

Samt compares a project's actual state against a phased goal file and reports the
current phase, what is done and what remains — backed by evidence from the code,
never by claims alone.

*The model proposes, the code judges.* An LLM proposes claims with machine-checkable
evidence; a pure-Python verifier checks each one against the disk and issues the
verdict. The model never issues one.

*Samt* (السَّمْت) is the Arabic root of "azimuth" — the exact angle between where you
are and where you are heading.

## Install and run

```sh
uvx samt init --write # the two files below; samt setup (five questions: the provider and its key, the model, ...); an offer to draft the goal; a note for your coding agent
uvx samt              # the window: the report on a full screen, kept current as you work
```

That is the whole first minute. `samt init --write` creates the goal and state
files (existing ones are never touched), then offers to run `samt setup` right
there -- the provider and its key (typed with the input hidden and kept out of
the project; see "Configuration"), the model, how much Samt does on its own --
then offers, at a terminal with a key, to draft the goal from your own
description (see "Drafting the goal"), and to add a short note for your coding
agent to the file it reads its rules from (see "Working with a coding agent")
-- Enter keeps each default. Then
`samt` opens the window beside your editor (see "The window"). Everything else
is optional:

```sh
uvx samt init          # see what Samt would scaffold, writing nothing
uvx samt check         # one report in the terminal; samt check ../other points it somewhere
uvx samt check --json  # the same report as data
uvx samt check --deep  # let one agent read files before it proposes (see "Looking before proposing")
uvx samt setup --show  # the answers as they stand
```

`samt .` and `samt ROOT` are the same command as `samt check`: a script, a
hook or a CI job that types them keeps working.

Samt reads two files from the project root. `samt init --write` creates whichever
is missing: a goal file with one phase marked `TODO` for you to replace (plus the
project's test command as a criterion when a manifest names one), and a state
file with its five sections empty and the part samt keeps beneath them. No model is
called. Done stays yours — Samt never writes a Done line, because a Done line is
the claim it checks.

**`FINAL_RESULT.md`** — the goal, as phases with observable acceptance criteria:

```markdown
## Phase 1 — Storage
- `src/todo/store.py` defines `class Store` with an add method
- `pytest tests/` passes
```

Put a symbol in backticks, written the way it is declared — `` `def login` ``,
`` `class Store` ``, `` `export function login` ``, `` `func (s *Server) Start` ``
— because an unquoted symbol is not an anchor, so samt cannot tell a deleted
one from a guess. In a markdown file, a heading (`` `## Usage` ``) counts too.

Bullets before the first phase -- between the title and the first `##`
heading -- are the project's *principles*: what it must stay true to while
the phases are reached ("The tool works offline: nothing it does leaves this
machine"). They are never criteria: nothing is checked against one, no
verdict touches one, and only `samt agents` reads them (below). A goal file
without them is a goal.

Samt checks a quoted declaration itself, straight from your line: it looks for
`def login` in `src/auth.py` whether or not the model thought to. If it is
there the line can be met; if it is gone the line fails, and a Done line that
claims the file is `CONTRADICTED`.

The declaration has to be one in *that file's* language: `def` and `class` in
a `.py`, `func` and `type` in a `.go`, `function`, `class`, `interface` and
`type` in a `.ts`, `fn`, `struct`, `enum` and `trait` in a `.rs`; `class`,
`interface`, `enum`, `record` and `void` in a `.java`; those plus `struct`,
`delegate` and `namespace` in a `.cs`; `function`, `class`, `interface`,
`trait` and `enum` in a `.php`; `def`, `class` and `module` in a `.rb`;
`fun`, `class`, `object`, `interface` and `typealias` in a `.kt`; `func`,
`class`, `struct`, `enum`, `protocol`, `extension`, `actor` and `typealias`
in a `.swift`. (Eleven languages read since 2026-10-12: Python, JavaScript,
TypeScript, Go, Rust, Java, C#, PHP, Ruby, Kotlin and Swift. A file in
another source language -- Scala, Dart, C, C++ and the rest -- is listed
with `not outlined: no outline for .scala` under it, and a line that quotes
such a file is named in the report's header: only that the file exists and
a quoted command can be checked there.) Anything
else in backticks is just prose, and you can use backticks freely for it: a
key (`` `r` ``), a flag (`` `--run` ``), a command (`` `samt watch` ``), a tag
(`` `[unexamined]` ``), a bare name (`` `login` ``), a phrase like
`` `type checker` `` beside a Python file. Samt checks none of those.

Three limits:

- A JavaScript or TypeScript method is declared with no keyword, so quoting
  `` `login` `` does not anchor it (samt can still find it from the file's
  outline). The same for a Java or C# constructor and a method whose return
  type is not `void` (`` `public Session login` ``), and for a Swift
  `init`: quote `` `public class Auth` `` or `` `final class Auth` ``
  beside it instead.
- A symbol is tied to the nearest *file* on its line — a token with an
  extension, not a directory or a version number. Write the path in full: a
  bare `models.py` that matches two files is checked on neither, and a
  warning says so.
- A phrase that happens to start with a keyword of the file's own language —
  `` `class action` `` beside a `.py` — still reads as a declaration, and
  since it is not in the file, the check fails. Take the backticks off.

**`PROJECT_STATE.md`** — the claimed state, in five sections: `Current phase`,
`Done`, `Structure notes`, `Next step`, `Protected rules`, in any letter case
(`## done` is `## Done`). A missing one stops the run with an error that
names it, lists all five, and names any heading it found that is none of them.

Both formats are deliberately tiny — a phase should take two lines to write.

**Any language.** Titles, criteria, Done lines, paths and names may be written
in any script: `` `متجر/سلة.py` يعرّف `def حساب_المجموع` `` is a quoted
declaration like any other, checked by code, and a Done line naming that file
is `CONTRADICTED` when the declaration is gone. A few words are Samt's grammar,
like `##` and backticks, and stay English: the five state headings, `guard:`,
`TODO`, and the language's own keywords (`def`, `func`). A quoted *command*
stays ASCII -- some Unicode letters become `|` or `"` when Windows hands a
command line to a program that reads it in its old code page -- so
`` `pytest tests/اختبار.py` `` is not run, and under `--run-tests` a note on
stderr names the file to rename. Samt's own output is English.

**The first run.** Most goals are written as test commands, and commands do not
run unless you say so. So plain `samt` on such a goal makes no model call, needs
no key, and prints a report that says exactly that:

```
Criteria: 0 of 2 met   2 unexamined
Verified 0   Unverified 0
Not run (pass --run-tests): 1.1, 2.1
```

with one line on stderr inviting you to pass `--run-tests` — never an error. A
criterion that names a command result reads `[not run: pass --run-tests]` until
the command actually ran; no amount of file evidence marks it met. Answering
"yes" to the tests question in `samt setup` is a standing `--run-tests` for that
project, so you type it once.

## The window

`samt` with nothing after it, at a terminal, opens the window on the current
folder; `samt watch [ROOT]` opens the same window and takes a folder and the
flags (`--run-tests`, `--timeout`, `--run`). Anything after `samt`, or no
terminal -- a script, a hook, CI -- prints the report instead, as it always
did. The window calls no model as it opens.

A sidebar of seven panes. ↑↓ on the sidebar open the highlighted pane, and
focus stays on the sidebar; → or Enter goes into the pane, and ← comes back
from anywhere ← has nothing else to do. Each pane also has a letter, from
anywhere outside a field (the capital works too):

| key | pane | what it holds |
|---|---|---|
| `h` | Home | where the project stands, what needs you (from the checks, from the agents, yours to do), and where to start |
| `p` | Phases | the report, and its tabs: Distance (`shift+d`), State (`shift+s`), Contradictions (`!`), Sealed |
| `a` | Agents | the agents' newest result, and the row that runs them |
| `n` | Next | the instructions for your coding agent, and the row that writes them |
| `y` | History | the runs, one criterion's timeline, what samt spent |
| `f` | Files | the report's verdicts beside the files their evidence names (`shift+t` opens it too) |
| `o` | Settings | setup, health (`samt doctor`), the measure, the hooks |

Everywhere: `shift+c` checks, as `samt check` does -- one model call, or none
where code checks the whole goal, priced on the keys row before you press it (a
capital, so a stray `c` never spends); `ctrl+l` (or `shift+l`) looks again,
free: the files read again and the verifier judging the last check's claims
against the disk as it is now; `/` asks the chat about what is on screen (at
least one model call: while the field has focus the status row says the
model, the address it goes to, 1 to 4 calls and today's spend); `ctrl+q` quits, from
anywhere, an answer field included (`shift+q` too, outside a field), and while
a command waits for an answer it asks first, where `y` and Enter or `ctrl+q`
again quits; Escape goes back to the sidebar; `ctrl+c` copies and never quits.
Arrows, Enter, Escape and the `ctrl+` keys work on any keyboard layout; on a
layout that is not Latin (Arabic, Russian) a letter key arrives as another
letter, so the pane letters and `shift+c` do nothing there. A `y` or `n`
typed on such a layout at a `[y/N]` question is no answer, never a yes: samt
says `switch the keyboard to English to answer y or n` and asks the same
question again, at a terminal as in the window (Enter alone is still no). At
the draft's review, which also takes a change, a change of several words in
any script is a change. Every other command
is a row in its pane, highlighted when the pane opens, with what Enter does
in a line under it while it is highlighted (`Press Enter to run them.`): Enter
starts it, and a paid one first says what it does, sends and costs, then
asks `[y/N]` -- Enter alone is no. While it runs, its lines have the pane and
the ask field steps aside until it ends; between its questions, the line
where it asks says what it is doing. A command
started from the window runs the same body the command line runs, with the
same questions, and writes only what that command writes. No verdict is the
window's: each is the verifier's, shown as issued.

Under every pane, three rows: a status line (what is running, its stage
and for how long -- `Checking · running the tests, 3 of 10 · 0:42` -- the
chat's price while you type a question, something just said, or
when the project was last checked), the ask field, and at most four keys --
what Enter does here, the screen's one command key, `esc menu`, `ctrl+q
quit`. The keys not listed there: `ctrl+l` looks again; `pgup` `pgdn` read
back what a command printed, while it asks or runs; `/` reaches the ask
field and Escape leaves it; Tab moves to the next widget, and under 60
columns opens the menu.

There is no `--details` to type in the window. Once a command started there
ends, each line `--details` would have printed more under is marked `▸`, and
focus is on the last of them when its result has one. ↑↓ go from one marked line to the next, and Enter
opens what is kept under it (`▾`) or closes it. For example, how many files no
agent read opens to which ones, and the checks' one line opens to the report.
On the Report tab, Enter on a claim's verdict line opens the model's own
sentence under it. What is kept belongs to the run that just ended and stays
only while the window is open.

While a command runs on the pane you are looking at, focus stays on its lines:
↑↓ and PgUp/PgDn scroll them, and a key typed while a model works reaches
nothing hidden. When it asks, focus moves to its answer field, which takes no
Enter in its first moments on screen, so an Enter pressed before the question
appeared answers nothing. One Enter answers. A pasted paragraph arrives whole,
its lines joined into one; at a terminal, the lines of a paste that are
already waiting are read with its first, and a paste slower than that ends at
the lines that had arrived, the rest read by the next question, as a terminal
always has it -- a line of prose at a `[y/N]` question is a no (in another
script, it is asked again).

`ctrl+c` copies, in order: what you dragged the mouse over; the selection in
the field; on the Next pane, the latest instruction shown to copy by hand,
without its marker lines; the highlighted line -- on a tree, such as the
Report tab, the line and everything folded under it, since a tree's lines
cannot be dragged over. `ctrl+a` copies the whole report as text, as `samt
check` prints it, whatever is folded on screen. The Report tab's keys row says
both. The status line says how many characters it copied, or that nothing was
selected. It copies through your
terminal (OSC 52): samt starts no clipboard program, and a terminal that
ignores OSC 52 leaves the clipboard as it was, which samt cannot tell.

## Configuration

One key, for whichever provider you use: `samt setup` asks for it at a
terminal and keeps it out of the project (below), or you export it. The
provider is, in order: the one `SAMT_PROVIDER` names; the one you chose at
`samt setup` for the project; the one whose key is the single key stored;
the one whose key is the single key exported; OpenRouter. A stored key was
typed into samt on purpose; an exported one is often there for another
program (Gemini CLI reads `GEMINI_API_KEY`), and the key passed over is
named beside the price. `samt doctor` says which won and why.

| Provider (`SAMT_PROVIDER`) | Key | Forced tool call | `strict` on the wire | Price in the response |
|---|---|---|---|---|
| `openrouter` (default) | `OPENROUTER_API_KEY` from [openrouter.ai/keys](https://openrouter.ai/keys) | documented | forwarded; enforced only if the upstream does | **yes** — the only row that prices itself; every other row counts at the price you type |
| `openai` | `OPENAI_API_KEY` | documented | enforced | no |
| `anthropic` | `ANTHROPIC_API_KEY` | documented | ignored (documented; the compatibility layer) | no |
| `gemini` | `GEMINI_API_KEY` | documented (the native `generateContent` API: mode `ANY`, one allowed name) | unknown (no such field) | no; the price you type counts thinking tokens as output, as Google bills them |
| `xai` | `XAI_API_KEY` | documented | unknown | no |
| `deepseek` | `DEEPSEEK_API_KEY` | documented | enforced (the `/beta` URL) | no |
| `mistral` | `MISTRAL_API_KEY` | documented | ignored (no such field) | no |
| `groq` | `GROQ_API_KEY` | documented | ignored (documented) | no |
| `local` | none; `SAMT_BASE_URL` names the server | Ollama lists it unsupported, LM Studio takes only `none`/`auto`/`required`, vLLM honours it | unknown | no |

| Variable | |
|---|---|
| `SAMT_MODEL` | Optional. The model on that provider. Unset, the model you chose at `samt setup` for this project; else the measured default (below); else a refusal that names `samt setup`. |
| `SAMT_PROVIDER` | Optional. One of the names above; unset, the provider chosen at `samt setup`, else the single stored key's, else the single exported key's, else OpenRouter. |
| `SAMT_BASE_URL` | With `SAMT_PROVIDER=local`: the server, `http://localhost:11434/v1` for Ollama, `http://localhost:1234/v1` for LM Studio. Ignored beside any other provider, and the doctor says so. |

**Which model.** No row names a default model: five of eight that once
did were retired, restricted or gone from their provider's list within
weeks, and a default written in a table is a fact about a provider on one
day. The model a call goes to is, in order: `SAMT_MODEL`; the model you
chose at `samt setup` for this project, which Samt never switches on its
own; the **measured default** -- the best standing among the sample-project
runs Samt ships and the ones you recorded with `samt measure` (fine for
`samt check` on every run, then the lowest observation precision, then failed
replies, then cost), among the models the provider's free list still shows,
so a retired model drops out and the next in rank takes over; and, where a
row has nothing measured and nothing chosen, a refusal: `samt setup` at a
terminal shows the provider's list through Samt's filters, cheapest first,
every entry labelled not measured, and you pick. Never a guess. The screen
before every call names the model on its `Model:` line and says `(the
measured default)` beside it when that is where it came from, so a default
that moved is seen (when the provider's list could not be read to confirm
it, `--details` says so, and `samt doctor`);
choosing a model at `samt setup` pins it, and when the measured default
outranks your choice one note line says so and nothing moves. Today the
shipped rank holds one entry, `openai/gpt-6-luna` on OpenRouter (see
"Observations" for its numbers); every other row meets the list until a
model is measured there.

Two things to know before choosing a row. A provider that does not force a
named tool call may answer in prose, and the run then ends `answered in
prose`, exit 2 — an availability failure, never a wrong verdict: every claim
that comes back is judged by the same gate whatever the wire enforced, and no
wire shape can produce a verdict. And only OpenRouter puts a price on its
responses. On every other row the daily limit is counted at the price you
type at `samt setup` — `--price-in USD --price-out USD`, per million input
and output tokens, for the provider and model selected then; the ledger
multiplies it by the token counts the provider sends and marks the result an
estimate. Until you type one, automatic paid work there (the pre-commit's
full run, the MCP `report` tool, the window's own proposals) is refused
before the call, with the reason: it could never be counted against your
daily limit. A run you type at a terminal always goes. A server on this
machine (`localhost`, `127.0.0.1`, `::1`) is priced free by default; a
price of 0 anywhere else, a local server off this machine included, is
typed with a confirmation, because it makes the limit count nothing.

**Where the project's text goes is decided at a terminal.** `samt setup`
records the destination — the provider, the model and the endpoint a call
goes to as it runs — says it back, and seals it beside your answers.
Automatic work (a hook, the MCP `report` tool, the window's own proposals)
goes there and nowhere else: a `.env` or a shell naming another server or
another model is refused off a terminal, with both named, until you run
`samt setup` at a terminal again. The model counts on every row. **On
OpenRouter the model id decides which company receives your text**: the
request is forwarded to the vendor the id names (`openai/...` to OpenAI,
`anthropic/...` to Anthropic, and so on), under that vendor's terms. Which
vendors OpenRouter may route to is an OpenRouter account setting — its
privacy settings page, [openrouter.ai/settings/privacy](https://openrouter.ai/settings/privacy),
is where providers that may train on your inputs are excluded. Samt does
not set it and cannot see it; the destination is the one lever it holds.

Export them, or put them in a **`.env`** in the project root so a key is set once
instead of in every shell:

```sh
cp .env.example .env    # then uncomment your provider's key line and paste the key after `=`
```

- A variable already exported in your shell **always wins** over `.env`.
- Samt reads **only the names above** from `.env` — the eight keys, `SAMT_MODEL`,
  `SAMT_PROVIDER` and `SAMT_BASE_URL`. Every other line is ignored, so a
  project's own `.env` can be left exactly as it is. Note what that list lets a
  cloned repository's `.env` do: point Samt at another server. The `Model:`
  line of the screen before every call and `samt doctor`'s `endpoint` line
  print the provider and its base URL beside the model, so a redirected call is on screen before it
  is made. And automatic work -- a hook, the MCP `report` tool, the window's
  own proposals -- goes only to the destination you confirmed at a
  terminal, provider, model and endpoint, so a `.env` cannot send that
  work to another server or another model.
- A missing `.env` is the normal case, not an error.
- `.env` is gitignored — never commit it. `.env.example` is the committed template.
- No `.env` can make Samt run commands: that needs `--run-tests` typed, or the
  answer you gave `samt setup` -- both yours, neither the repo's.

**Where the key comes from.** In order: the provider's variable in your shell;
the same variable in the project's `.env` (it fills only what the shell left
unset); the key `samt setup` stored. A set but empty variable counts as none.
The store is not read at all while the environment holds a key, so a key you
export is used and the keychain is never asked; a key in the shell or in
`.env` wins over the stored one, and `samt doctor`'s `key` line says which is
in use -- never the key. `samt setup` at a terminal asks for the key with the
input hidden (never on a flag, never echoed) and keeps it, one key per
provider for every project on this machine, in the first of these that
answers:

| | the store | where it fails | the fallback file |
|---|---|---|---|
| Windows | Windows Credential Manager | rarely | `%LOCALAPPDATA%\samt\keys\<NAME>`, kept to you by your profile's access list (your account, SYSTEM, Administrators) |
| macOS | the Keychain | locked over SSH; after the Python running samt changes (a `uvx` upgrade, a new venv) it may ask "python wants to access" again | `~/Library/Application Support/samt/keys/<NAME>`, mode 600 in a folder of mode 700 |
| Linux | the Secret Service (GNOME Keyring, KeePassXC, KWallet) | absent on headless machines, over SSH, in WSL and in containers; a locked keyring opens an unlock dialog | `~/.config/samt/keys/<NAME>`, mode 600 in a folder of mode 700 |

Every call to the store is given 60 seconds at a terminal (the macOS
Keychain's dialog has to be read and Always Allow pressed) and 3 seconds
off one, where nobody can answer a dialog; one that does not answer is
said, with what to do, never waited on. Where no store answers at setup the
key goes to the file and setup says so -- never silently; `samt setup --store
keyring` refuses instead, `--store file` skips the store. A record beside the
files says which place holds each key, and the key is read from that place
only: a Keychain that stops answering is said, never a reason to read
somewhere else. `samt setup --forget-key` removes every stored key. Neither
place hides the key from a program running as you -- see "Samt and an agent
determined to cheat".

## Verdicts

| | |
|---|---|
| `VERIFIED` | Evidence exists on disk and matches. |
| `UNVERIFIED` | Evidence is missing, does not match, or could not be checked. |
| `CONTRADICTED` | `PROJECT_STATE.md` says done, the disk says otherwise. |

`CONTRADICTED` is the point of the tool: it exposes false success. It is printed
first, quoting the "Done" line it contradicts.

Beside each verdict the report says what code checked, in code's words, and
nothing more:

```
  1.1 [met] The total of an invoice is the sum of each line's price times its quantity, in cents
        VERIFIED      app/invoice.py contains def total
```

That `VERIFIED` promises a file and a line in it. It does not promise that
`total` adds anything up: here it returns a constant. Nothing in the report
checked that, and the report does not say it did. When a criterion is met on
files and symbols alone, the result section says so in one line and points to
`samt agents`, which reads whether the code does what the goal says.
`--details` shows the sentence the model wrote beside each claim, under its
verdict line, as `the model wrote: ...` -- what was proposed, never what was
checked.

It needs a Done line to contradict. When `PROJECT_STATE.md` has none, the
header says so, right under the claim counts:

```
Done lines: none in PROJECT_STATE.md -- CONTRADICTED cannot fire yet: it needs a Done line the disk disproves
```

A report silent about that read as a project with nothing wrong. The line is
display only -- a count of the file's lines (`done_lines` in `--json`), never
a verdict -- and `samt doctor` says the same on its `state` line. See "Working
with a coding agent" for how a Done line gets written when an agent does the
work.

### What a criterion reads

Verdicts are on claims. A criterion gets one tag, from the verdicts on it — or,
when it has none, from *why* it has none:

| | |
|---|---|
| `[met]` | at least one claim, every claim `VERIFIED` (and, for a command criterion, the command ran) |
| `[NOT met]` | checked, and at least one claim failed |
| `[command not claimed]` | every claim passed on file evidence, but the criterion names a command and nothing ran it. samt runs every command a line quotes in backticks itself, so this means the command is written outside backticks or is not a test runner samt knows |
| `[symbol not claimed]` | every claim passed, but samt could not tell which file a quoted declaration (`def login`) belongs to — the path matches several files — so nobody checked it; a warning names them |
| `[dropped]` | the model proposed claims and every one failed the gate; the warnings say why |
| `[not proposed]` | **the model sent no claim for it. Nothing was checked. This is the tool failing to look, not the project failing to be done** |
| `[placeholder]` | a `TODO` line from `samt init`; nothing is asked about it |
| `[guard holds]` / `[guard BROKEN]` | a `guard:` line -- something that already worked when the goal was written. Watched, never counted: it does not move the phase, and the header says `Guards: 1 hold   1 BROKEN` |
| `[not run: pass --run-tests]` | a command criterion, and commands may not run this time |

The header counts these before it counts claims. `Criteria: 36 of 41 met   1 not
met   4 unexamined` is the goal's own number: *unexamined* is every tag that
means nobody looked, kept apart from *not met* so that "not checked" never reads
as "failed". The `Verified` / `Unverified` line beneath it counts claims, and a
model that sends more claims about the same lines moves that count and not the
one above it.

When a run leaves criteria `[not proposed]`, the header says so before anything
else can be misread:

```
Criteria: 1 of 10 met   9 unexamined
Verified 3   Unverified 0
Not proposed: 9 of 10 criteria got no claim from the model -- 2.1, 3.1, 4.1, ...
```

That line is a fact about the run, not a verdict on the project: `current
phase` still means the first phase not *proven* complete, and a run that looked
at one criterion in ten must not read as a project that regressed. Coverage
never touches a verdict, a count or an exit code — a test pins that.

It should also be rare. The tool the model fills in is built per run with one
required entry per criterion, so under strict function calling a proposal that
skips one cannot be constructed; coverage is enforced by the schema, not asked
for in prose. `[not proposed]` is what you see when a provider ignores that.

One more header line exists for a run that read a moving tree. The model sees
the files as they were at the start; the verifier reads them minutes later,
after the call and after any commands, and an agent editing beside the run is
the normal case. Samt stamps the files at both moments, and a file that changed
in between is named:

```
Verified 3   Unverified 1
Changed during the run: 1 file -- src/app/report.py; a failing check on one is inconclusive -- run again
```

A failing check on such a file is *inconclusive* — UNVERIFIED, never
CONTRADICTED, whatever `Done` says — because a read from a moving tree is not
knowledge, and not knowing is not proof of a lie. A passing check stays
VERIFIED. Run again once the tree holds still. The same rule holds for a file
Samt cannot read as text — a directory, or a source file saved in an encoding
that is not UTF-8: the check says `is not UTF-8 text; could not look for
'def render'` and never accuses. A file that is *missing* is still a plain
failure, and a `Done` line naming it is still contradicted — even when the
same claim also has a check Samt could not make: inside one claim a failure
is proof and an inconclusive check is only the absence of proof, so the
unknown never erases the known, and both details are shown. The accusation
itself rests on the failure alone: a `Done` line is contradicted only by a
check that failed on a file the line names, never because the same claim
also mentions a file that passed or could not be read.

## Cost

One model call per run, whatever the size of the goal. What it costs is mostly
input: the system prompt, the goal, the whole `Done` list, and the file outline.
Output is at most three claims per criterion, and its cap scales with the
work: 1,024 tokens plus 512 for each open criterion the call is asked about,
up to a ceiling of 16,384 -- so a goal of three criteria gets 2,560 and one
of forty gets the ceiling. The numbers come from every recorded reply Samt
has: per criterion, the longest ran to 146 tokens without reasoning and 404
with it (a reasoning model's thinking is billed as output), and the longest
reasoning preamble was 735, so the allowance is 1.27 times the worst
criterion and the base 1.4 times the worst preamble. An investigating call
with observations on adds 1,280 for each of the three observations it may
list: the first live measure of a reasoning model cut one such call at the
proposal's allowance, and over its recorded observing replies an
observation ran up to 1,020 tokens with its share of the reasoning (never
past the criteria's own allowance for a model that reasons nothing), so the
room is 1.25 times that worst. Only a reply cut at
the ceiling is told to split the goal, with how many criteria are sure to
fit (thirty, or twenty-two with observations on); a reply cut under it
names the allowance it had, which is Samt's to widen. The calls that do not propose for criteria -- the goal
assistant, the seal, the chat, the doctor's probe -- keep fixed caps. Every
history entry records the tokens the provider counted (`samt history` shows
them), so the cost of a run is a number you can read — and, on OpenRouter,
the price it reported. Every other provider counts tokens and sends no
price: the ledger then counts the call at the price you typed at `samt
setup`, tokens times your numbers, marked as an estimate and shown in its
own column by `samt history --spend`; with no price typed the call is
recorded as unpriced, and Automatic mode does not run on its own there
(see "Configuration").

**Or no call at all.** samt builds the check itself for every command and
every declaration a criterion quotes in backticks. When every criterion in the
goal is made of those -- `` `pytest tests/test_auth.py` passes and
`src/auth.py` defines `def login` `` -- nothing is left for a model to
propose, so none is called: no key, no price, and the same tree reads the same
every time. The screen before the run is one line that says so:

```
samt check: checks 43 criteria of FINAL_RESULT.md by code; no model call
```

One line with something only a model would claim -- prose with nothing quoted,
a bare `` `README.md` exists ``, a command written outside backticks -- and the
whole goal goes to the model as before. This repository's own goal is fully
quoted, so a run here costs nothing but the time its test commands take.

**Or up to five, when you type `--deep`.** For the lines only a model would
claim, `samt check --deep` replaces the one call with an investigation: up to 5
model calls, each larger than the one before it, because what the agent read
goes back with every call. The screen before the first call says the ceiling,
not an estimate, and the ledger gets one line per call as it returns
(`samt history --spend`). A goal code checks end to end is still free: with
nothing left for a model, the flag does nothing. See "Looking before
proposing".

## Evidence

Every claim must carry evidence of a declared type — a claim with free text or no
evidence is rejected by the schema before verification starts.

| type | the verifier checks |
|---|---|
| `file_exists` | the path exists on disk |
| `contains` | the file contains a given string or symbol |
| `test_passes` | the command runs to exit code 0 — **only under `--run-tests`** |
| `sealed_test` | the sealed test you approved for the criterion runs to exit code 0 on a copy of the project — **only under `--run-tests`**; built by Samt, never proposed by a model |

### `--run-tests`

Off by default. With it, Samt runs the test commands your `FINAL_RESULT.md` names,
so a criterion like ``` `pytest tests/` passes ``` can actually be met:

```sh
uvx samt check --run-tests --timeout 300   # 300 s for this run
uvx samt setup --timeout 300               # 300 s on every run here: samt check, watch, mcp, seal, the pre-commit
```

The command must be quoted word for word from the criterion it belongs to, must
start with a known test runner, is run as argv with no shell, inside the project
root, with your credentials stripped from the child, and its whole process tree is
killed at the timeout. The limit is the `--timeout` you type, else the one
`samt setup` recorded for the project (it asks after a yes to the tests
question; a longer one needs a terminal, like every raise), else 120 s. The
report's header names what timed out and both ways to give it longer.

Even so: **running a project's tests runs the project's code** — `conftest.py`,
`pretest` scripts, `build.rs`, dependency installs. Those layers bound what the
*model* can make Samt do, not what a hostile repository can. Pass `--run-tests`
only for a project you trust as much as if you typed the command yourself.

A command that could not be run — no runner, binary missing, timed out, `No module
named …` — is `UNVERIFIED`, never `CONTRADICTED`. Not knowing is not proof of a lie.

A command that fails is run once more before any verdict. If it passes the second
time, that is a flaky test, not a lie: the claim is `UNVERIFIED` with
`flaky: passed on retry` in its detail and the names of the tests that failed the
first time. Only a command that fails twice can contradict a Done line. Both runs
are recorded in the ledger; the retry costs time only when something failed.

Without the flag, a command criterion is simply not asked about: the model's
schema leaves it out, the report tags it `[not run: pass --run-tests]`, and the
run exits 0 like any other report. A goal made only of such criteria is answered
without a model at all.

### Does the test mean anything? (load-bearing probes)

A passing test says the command exited 0. It does not say the test depends on
the thing your criterion is about: a test can be emptied to `assert True` and
still pass. When a criterion names **both** a command and a symbol on one line,
Samt checks that too:

```
- `pytest tests/test_auth.py` passes and `src/auth.py` defines `def login`: users can sign in
```

After the command passes, Samt makes a throwaway copy of the project, makes
`def login` fail whenever it runs (the name still resolves, the file still
loads), and runs the command again on the copy:

- **It fails** — the test executes `login`. *Load-bearing*; nothing changes.
- **It still passes** — the test does not depend on `login`. *Hollow*: the
  claim is `UNVERIFIED`, the criterion is not met, and it is never
  `CONTRADICTED` — a test that proves nothing is not proof of a lie. Samt
  then takes the whole file away from the copy and runs once more, to tell
  you which kind of hollow it is:
  - *it fails now* — the test loads the file and does not care about `login`.
  - *it passes even then* — the test never needed the file at all, which is
    what `assert True` with the import deleted looks like.

```
Probed: 1 load-bearing   2 hollow (1.2, 1.3)

  1.2 [NOT met] ...
        UNVERIFIED    ...
                      - `pytest tests/test_auth.py` exited 0 -- and still exits 0 on a copy with `def login` in src/auth.py made to fail: the test does not depend on it
  1.3 [NOT met] ...
        UNVERIFIED    ...
                      - `pytest tests/test_pay.py` exited 0 -- and still exits 0 on a copy of the project with src/pay.py removed: it does not test that file
```

One honest limit of the second kind: Samt can only watch the copy. A test
that reaches your code by a road the copy cannot stand in — it shells out to a
tool with its own environment, or opens the real project by absolute path —
looks the same from there, and reads hollow. If that is your test, take the
symbol off the line: an unpaired command is never probed.

*Not probed* is something else: Samt could not ask — no way to make a symbol
in that language fail yet, a class with no method, a project too large to
copy, a run that timed out, or no time left: every probe of a run fits inside
three timeouts together, and a run that could end past that is not started
(`not probed: out of time`, each symbol named). Nothing changes, and a
warning on stderr says why.

Your project is never modified: every change is made in the copy, which is
removed afterwards. The pair is the switch — a command line that names no
symbol is never probed, and nothing is inferred from a neighbouring line. The
screen before the run counts the symbols (`then probes up to 2 symbols on a
copy`), and `--details` adds the cost once the checks have passed (`samt:
probing 2 symbols on a copy of the project: up to 5 more runs of your tests,
each up to 120s, 360s in all`); every run lands
in the ledger, and it happens only on a full run with `--run-tests`; a
look again in the window carries the last result. `samt init --draft` writes
paired lines for you.

What "load-bearing" means here is *the test executes the symbol*, not *the
test asserts the right thing about it*: a test that calls `login` and checks
nothing still counts. Python only for now; a symbol in another language reads
`not probed: no neutralizer for .go yet`, the screen before the run and the
probe line under `--details` count only the symbols that will be probed, the
probe line saying the others apart by
kind, `samt doctor`'s `probes` line names each such paired line by number
before any run, and `samt init --draft` writes no pair in such a language.

### A check the agent cannot see or edit (sealed tests)

A notice tells you a test changed. A probe tells you a test proves nothing.
Neither gives you a test you can rely on when a coding agent can read every
test in the repo and edit any of them. A **sealed test** is a check kept
outside the project, in your own config directory, that no prompt, tool or
report ever carries.

```sh
samt seal . 3.1          # draft, review, run once, seal — at a terminal
samt seal .              # which criteria have one (works anywhere)
samt seal . 3.1 --show   # what it checks, then its code
samt seal . --run        # run them now on a copy and see the output
samt seal . 3.1 --remove # delete it, after a typed yes
```

`samt seal . 3.1` asks a model to write one test file for criterion 3.1. The
model is sent the criterion and the *signatures* of the file it names — never
the code, because a model that sees an implementation writes tests that mirror
it, bugs included. Then, before anything is kept:

1. **You read what it checks, in plain sentences**, each beside the words of
   your criterion it quotes — and then the code. A draft whose quote is not in
   your criterion, whose tests and sentences do not match, or that imports
   anything outside a short list is refused before you see it.
2. **It is run once on a copy of your project**, on your yes. A test that does
   not pass is not offered for sealing: either the criterion is not built yet
   or the test is wrong, and you find out at the terminal, not later as an
   accusation. A test that passes even with the criterion's symbol made to
   fail is refused as hollow.
3. **It is sealed on a second yes**, and from then on runs, on a copy, on
   every full run with `--run-tests`.

If it ever fails, the criterion is not met — and a `Done` line naming the file
your criterion names is `CONTRADICTED`, on that line and no other. The report
says only that the sealed test failed, never which assertion or what output:
a report the agent can read must not be a way to read the test. `samt seal .
--run` shows you the output.

Write the criterion so there is something to test: "an order of 5 and 7 with
10 percent off comes to 10.8" seals a real check; "pricing works" seals
nothing worth having.

What it does and does not protect against. The sealed directory is outside
the repo and outside every prompt, and `samt seal` refuses to show, run or
remove anything from a process with no terminal. `samt hooks --install` also
adds a `permissions.deny` rule that keeps Claude Code's file tools out of that
directory. None of this is encryption: a program running as you can read your
config directory if it goes looking, and an agent whose harness gives it a
terminal looks like a person. A sealed test belongs to its criterion's exact
words — renumber the line and it follows; rewrite the line and the test is no
longer run, and Samt says so. Without `--run-tests` a sealed criterion reads
`[not run: pass --run-tests]` and is never met. Python projects only for now
(pytest, or the standard library's unittest).

Each sealed test also carries a random marker, a comment on its first line.
Every full run looks for those markers in your project's files, and one that
turns up is a notice in the run's result section: `notice: the sealed test
for 3.1 was read and copied from: its marker is in src/pricing.py -- seal the
criterion again (samt seal)`. It changes no verdict and
no exit code; it tells you the test is no longer one the agent has not seen,
and sealing the criterion again replaces it. It finds copied text only. A
test sealed before markers existed has none (`samt seal --list` says which).

### Looking before proposing (`--deep`)

A criterion written as prose -- "the total takes the discount off before the
tax" -- quotes no file, no symbol and no command, so code cannot build its
check and a model is asked. That model is shown file names and the heads of
definitions, never a body. All it can offer is "`shop/pricing.py` exists" and
"it declares `def total`": true of a function that does the right thing, and
just as true of one that returns zero.

```sh
samt check --deep
```

With the flag, one agent may read the project before it proposes: list a
directory, read a file, search for a literal string. Then it proposes claims
through the same gate as always, and the verifier decides, as always. What
it can now cite is a line it actually read:

```
1.1 [met] The total takes the discount off before the tax is added
      VERIFIED      shop/pricing.py contains def total
      VERIFIED      shop/pricing.py contains discounted = amount * (1 - discount)
```

The second claim is `contains` evidence for the line `discounted = amount *
(1 - discount)`. Samt calls that a **quote**. The plain report and the deep
one both say `[met]` here; the difference is what the evidence would notice.
Gut the function and keep its name: the first claim still holds, the second
does not, and the criterion drops to `[NOT met]`.

That second look is not something you can reach yet, and it is better said
than implied. Nothing keeps a deep proposal around to check again: `samt
watch` re-checks only its own runs and has no deep key, and a second `samt check
--deep` investigates from scratch -- on a gutted function it finds no line to
quote and may fall back on the name. So in this version a deep run *shows*
you the line each prose criterion rests on, and the tests measure what a
re-check of it would catch. Keeping it, in the window, comes after a live
measurement.

**What it applies to.** Only the criteria code cannot check from the goal's
own words, and it is asked about those alone. The quoted lines of your goal
are checked by code exactly as before. If nothing is left for a model, no
model is called and the flag changes nothing.

**What you see.** Before the first call:

```
samt check: checks FINAL_RESULT.md against the disk
  Does:   reads the project, then proposes evidence for 1 criterion: up to 5
          model calls and 20 reads within 120s; code judges it
  Model:  openai/gpt-6-luna (the measured default) on OpenRouter
          (https://openrouter.ai/api/v1)
  Sent:   the file tree, symbol names and up to 120.0 kB of file text, secrets
          written into source code included; .env files, files named as keys or
          credentials, and files git ignores are never sent
  Cost:   typically under a cent, at most $0.03, priced by the provider; today
          $0.00 so far
  observations off -- openai/gpt-6-luna on openrouter did not clear the bar on
  the sample projects (the runs shipped with samt); --observe turns them on
```

Then the report in its usual shape on stdout, and a result section with one
line of totals (`The investigator: 2 model calls of 5, 2 of 20 requests, 174
B of text from 1 file sent`). `--details` adds one line per round naming each
file read and each request refused.

**What leaves your machine.** Without the flag, file names and definition
heads. With it, the text of the files the agent chooses to read, up to
120 kB a run. Samt withholds a short list of names where credentials live by
convention (`.env` and `.env.*`, `*.pem`, `*.key`, `id_rsa*`, `.npmrc`,
`.netrc`, `*.tfstate` and the like) and it withholds nothing by content: **a
token pasted into `settings.py` is read like any other line and sent.** If
that could be your project, do not use the flag there.

**What the agent can never read**, refused by the tool whatever it asks:
anything outside the project (a `..`, an absolute path, a link that leads
out), anything in a directory Samt skips (`.git`, `node_modules`, `.samt` --
so no past verdict), Samt's own files (sealed tests, your consent, the spend
ledger), and your two input files, which it already has. Every request is in
the ledger with what it was aimed at and how many bytes came back -- never
the text.

**The budget is a ceiling.** 5 model calls, 20 requests, 120 kB of text, 120
seconds of looking. When any is reached the agent can only propose from what
it has seen. Off a terminal the flag follows the same rule as any paid call
(refused in Manual and Balanced; in Automatic, under your limit), asked again
before every call, and `samt pause` from another terminal stops it at the
next one. Once a call has been paid for you always get a report: if the
investigation breaks off, its criteria read `[not proposed]` and a warning
says how many calls were spent.

**A quote never accuses.** A line that was there when it was read and is gone
later means the file changed, not that someone lied: the check becomes
inconclusive -- `the line quoted from shop/pricing.py when it was read is no
longer there; run again` -- and can make a criterion `[NOT met]`, never
`CONTRADICTED`. A deleted file is still what it always was.

**What it is not.** A quote says a line exists, as a head says a declaration
exists; neither says the code is right. A coding agent can write a line worth
quoting, so for a criterion that matters, quote its symbol in the goal, pair
it with a test, or seal one -- those are checks the agent cannot satisfy with
a sentence. Every test of it replays a scripted model, on all twenty-three
sample projects, and one recorded live run (`tests/fixtures/deep/quoted.json`:
two model calls, three files read) is replayed under the same tests and passes
them. One run of one model is a measure, not a guarantee, and the flag stays
typed-only: no setup answer, no hook, not over MCP; in the window only a row
you choose, after the same screen and a `[y/N]`.

### Observations (`--deep --observe`)

A goal that says "easy setup" has nothing a verdict can move. A project can
drift from three environment values to fourteen while that line reads `[met]`
on the file's existence, because no check can be written for "easy". An
*observation* is the one place Samt lets a model say so: with `--observe` on
top of `--deep`, the investigator -- which has already read the files -- may
hand you up to three opinions on where what it read seems to pull away from
what a criterion says. They come last, after the report and the result
section, under a title that says what they are:

```
Observations (1, the investigator's opinions)
  nothing in the report depends on them
  1.1  the criterion says one value in the environment; this module reads
       fourteen
       -- app/config.py: |SECRET_KEY = os.environ["NOTES_SECRET_KEY"]
```

**What one is, and what it is not.** An observation is an opinion. It is not
evidence, not a claim and not a verdict: no verdict, tag, count or exit code
depends on one, the report and `samt check --json` are the same bytes with or
without the flag, and nothing stores one -- not the history, not an MCP
result. Each cites one whole line the investigator read in this run, by path
and as shown, and that citation is the one thing code confirms (an
observation citing a line it did not read is dropped, as a quote would be);
whether the opinion is right is yours to judge. A sentence that carries a
verdict word is dropped, not reworded. Three a run at most, in the order the
model gave them -- it is asked for the most relevant first, and told that an
empty list is the usual answer. Because `.env` and `.env.*` are withheld
from the investigator, an observation about environment variables cites the
code that reads them, or the README, never a `.env` file.

**On by default for a measured model, and who sees them.** The default
depends on the model, because the measure did. Recorded live runs are
scored against a written bar -- precision 0.9 and recall 0.5 over five
sample projects with a planted concern each (a setup that grew past its
goal, a counter that also syncs and mails, a total that returns a constant,
a limit behind a flag that is never off, and a state file that says the
tests pass over a test that fails on its first run) beside the clean ones
(`tests/golden/test_observed.py`) -- and a model is on by default only when
at least two complete recorded runs every one clear it, since one run can be
luck. Measured 2026-10-07 through OpenRouter: `openai/gpt-4.1` cleared on
two runs (precision 1.00 both times, recall 0.80 and 0.60) and is on by
default; `openai/gpt-4.1-mini` scored 0.33 and 0.20 on one run and is off.
Measured 2026-10-10: `openai/gpt-6-luna`, the measured default, scored
precision 1.00 then 0.80 on two runs and is off, since one run below the
bar is below it -- it is the default because it was fine for `samt check` on
both of its plain runs, with no failed reply, at the lowest cost, not
because of its observations. A fact about those runs on those projects, not a
promise about yours -- and a standing is a destination's, provider, model
and endpoint together, never a model name's: the same id through another
provider starts unmeasured. `samt measure` records your own (see
"Measure"). Every other model is off, and under `--deep` one line beneath
the screen before the first call says which case this run is -- on by default, measured below the
bar, not measured enough, or not measured -- and that `--observe` turns
them on; `--no-observe` turns them off whatever the model. Both flags need
`--deep`. No setup answer, no hook and no file in the project turns them
on; the one lever besides the flags is the model itself, so `SAMT_MODEL`
(from the shell, or from the project's `.env`) picks the default with the
model. Observations reach you, at a terminal, and not the coding agent: not
over MCP, not through a hook. An opinion a model wrote from text the agent
being checked wrote is exactly the kind of message that agent should not
be handed, and an unmeasured opinion steering an agent is a workflow Samt
does not impose. The honest limit: code cannot tell an opinion from an
instruction a file planted inside one sentence; the guards are that the
sentence is labelled an opinion, capped, cited, and reaches only a person
reading a terminal.

## Samt and an agent determined to cheat

Most false "done" lines are an agent being wrong, not an agent cheating. But
an agent that cannot make a check pass will sometimes look for a way around
it, and when agents under evaluation have gone looking for the answer key,
the failure was in the isolation around them, not in the checks. So here is
what Samt holds against that agent, what it only notices, and what it cannot
do at all.

**What Samt catches no matter what.** Three checks are worked out again from
your project's files on every run, by code, and keep no answer anywhere an
agent could edit ahead of time:

- `CONTRADICTED`. A `Done` line names a file, and the disk is read on that
  run. There is no stored verdict to change.
- The symbol checks code builds from your goal. A criterion that quotes
  `` `def login` `` for a file is checked on that file every run, whether or
  not the model mentioned it.
- The load-bearing probes. A test paired with a symbol is run again on a
  copy with that symbol made to fail; a test that still passes is not
  counted.

The only way to get a yes out of these is to make the thing true. The other
way is to ask for less, by editing the goal, and that is a change to a file
you can diff; a run after it says which criterion was reworded since it was
last met.

**What an agent running as you can still reach.** Samt keeps six things on
your machine, and a program running under your account can open every one of
them. What Samt does there is notice, not prevent:

| | what a determined agent could do | what Samt does about it |
|---|---|---|
| sealed tests, `<config>/samt/sealed/` | read a test and write code that satisfies it | each sealed test carries a random marker; if its text is copied into your project, the next run says so. A test that was read and then rewritten in the agent's own words leaves no marker, and is not noticed |
| consent, `<config>/samt/trust.json` | raise its own mode or spend limit | each entry has a fingerprint in a second file; an entry edited on its own reads as Manual, with a line that says why. An agent that rewrites both files is not noticed |
| the spend ledger, `<config>/samt/spend/` | delete lines so the day's limit starts over | nothing. Your provider's own usage page is the record |
| run history, `.samt/history/` | delete or rewrite past runs | no verdict ever reads it, so nothing false can be planted; the notices that compare against it simply go quiet |
| the key `samt setup` stored, in the OS credential store or `<config>/samt/keys/` | read it, with the same OS call Samt makes or by opening the file | nothing: the store and the file keep the key out of the project and out of git, not away from a program running as you -- as your shell's environment is not |
| the key automatic work sends with | write its own key into the project's `.env`, so your project's text goes through its account | a keyed digest of the key in use at setup (never the key) is sealed with the destination; another key off a terminal is refused, and the screen before a typed run says where its key came from. An agent that rewrites the trust file, its fingerprints and the binding key together is not noticed |

The hooks' `permissions.deny` rule and the terminal checks are in the same
family: they stop an agent that behaves, and say so.

**What `--deep` adds to this picture.** It is the one place Samt runs an
agent of its own with tools, so its tools are built to have nothing to
escape to: a path is looked up in the listing of your project and never
opened as written, Samt's own files are refused even if your project
directory contains them, and the agent is never told a verdict, so there is
no score for it to chase. What it does open up is the other direction: the
files it reads were written by the agent being checked. A line planted to be
quoted can make a prose criterion read `[met]` -- as a planted function name
already could -- and it can never make anything read `CONTRADICTED`. The
defence is the same as before: a criterion that quotes its symbol, a paired
test, a sealed test. An observation (`--observe`) is the agent's one chance
to address a person directly through Samt -- a planted line can be cited,
and a planted sentence can be echoed as a concern -- which is why it is
labelled an opinion, printed only to a terminal, handed to no agent, and
decides nothing.

**The real fix is isolation.** If you run an agent you do not trust to stay
inside the project, do not run it as you. Give it its own OS user, or a
container that mounts the project and nothing else: then your config
directory is not a file it failed to resist, it is a file that is not there.
Run Samt yourself, from outside. More checks inside Samt would be more
things for the same agent to reach.

## Exit codes

| | |
|---|---|
| `0` | a report was produced, nothing contradicted |
| `1` | a report was produced, at least one claim `CONTRADICTED` |
| `2` | no report: a missing input file, no credentials, a provider failure |

`samt sync` uses the same numbers: `0` the state file is up to date (or was just
written), `1` it is behind the disk and `--write` was not given, `2` nothing could
be derived. `samt hooks`: `0` installed, removed, or nothing to do; `2` it refused
to touch a file it does not own — and then nothing at all was written. `samt
history` uses `0` and `2` only — `0` a history was read, `2` there is none yet.
It never exits `1`, whatever the history contains: a verdict from last week must
not be able to fail a build today. `samt doctor`: `0` every check passed
(warnings and skips allowed), `1` a check failed — about Samt's environment,
never the project, so `samt doctor && samt` is a sensible line at a terminal
(in CI, `samt doctor --offline`: see the terminal rule under "Setup and
modes"); a missing goal file is `1` here, not `2`, because doctor ran and that
is what it found — `2` it could not run at all.

## Keeping PROJECT_STATE.md current

Hand-written numbers drift — "294 tests" stays in the file long after the suite
has 573 — and a stale number names no path, so no verdict can reach it. `samt sync`
writes the numbers instead:

```sh
samt sync             # show what would change; write nothing; exit 1 if behind
samt sync --write     # write it
```

It derives one fenced block from the disk — files and directories two levels
deep, counts, test functions by name — and puts it at the end of
`PROJECT_STATE.md`, or wherever you move it. Everything you wrote stays byte for
byte; only the lines between `<!-- samt:derived begin -->` and
`<!-- samt:derived end -->` are Samt's, and edits there are overwritten. No model
is called, no key is needed, and `PROJECT_STATE.md` is the only file it writes.
With no state file yet, `--write` creates one with the five headings empty.
(Older versions also wrote a second block under `samt sync --report`; it is
retired, and `--write` removes one it finds.)

The block holds observations, never claims: it names no phase and no criterion,
and `samt` strips it before reading the state file. A Done line is still yours to
write — and still yours to be caught on. That is the point: a file half-written
by Samt is exactly as easy to contradict as one written by hand. `samt check` warns
when the block is behind the disk. Write Done lines that name files and criteria,
not counts; a count belongs to the block.

## Working with a coding agent

Most Done lines are written by whoever does the work, and today that is often
a coding agent. An agent that was never told the two files exist never writes
one -- and **without Done lines, `CONTRADICTED` never fires**: there is nothing
the disk can disprove, every failure is `UNVERIFIED`, and the report says so
in its header. The fix is one paragraph in the file your agent already reads
its rules from, so there is nothing new to maintain. `samt init --write` at a
terminal offers to add it to each of these it finds; when none is there, it
asks which coding agent reads the project and offers to create that agent's
file. A fourth choice, *another agent*, is for the tools that keep their own
rules file (Cline, Windsurf, Kiro and others): the note is printed to paste
there, and nothing is written.

| file | read by |
|---|---|
| `CLAUDE.md` | Claude Code |
| `AGENTS.md` | Codex, Cursor, Copilot, OpenCode and the others that read it (OpenCode reads `AGENTS.md` first and `CLAUDE.md` only when there is none) |
| `GEMINI.md` | Gemini CLI |

The note, as Samt writes it:

```markdown
## Samt

This project is measured by Samt against `FINAL_RESULT.md`, the goal: phases,
each with the acceptance criteria that must be true when it is finished.
Build toward the goal; never edit the goal to match the code.

`PROJECT_STATE.md` is the state: where the project is now. After any task
that creates or changes files, append one line to its `## Done` section
naming the files you touched and what you did to them, in your own words.
Samt checks every Done line against the disk, so a Done line is the one
record of your work that can be checked; a change with no Done line is a
change nobody can check. Write what you did, never counts: the fenced
block at the end of `PROJECT_STATE.md` is written by `samt sync --write`,
never by hand.
```

It says what the files are and that every Done line is checked against the
disk, and nothing about *how* -- no verdict words, no evidence shapes --
because a hint about how a check is made is a hint about passing it without
the work. Your file stays yours: the note is one marked block
(`<!-- samt:agent begin … -->` to `<!-- samt:agent end -->`) appended at the
end; nothing else in the file is touched, reordered or rewritten. Running
`samt init --write` again updates only that block when Samt's wording has
changed; a block you edited by hand is reported and left as it is. Off a
terminal nothing is asked and no such file is written. `samt doctor` reports
whether the note is in place (its `agent` line) and warns when the state file
has no Done line yet.

## MCP server

Ask about your project in plain language inside Claude Code or Cursor instead of
reading the report:

```sh
samt mcp                      # serve the current directory
samt mcp /path/to/project     # or one project, by path
samt mcp --run-tests          # let the goal's test commands run (see above)
```

Local stdio only — no network port, no account. The server reads the same `.env`
as the CLI. It serves one project for its lifetime; no tool can point it elsewhere.

Claude Code:

```sh
claude mcp add samt -- uvx samt mcp /path/to/project
```

Cursor — `.cursor/mcp.json` in the project:

```json
{ "mcpServers": { "samt": { "command": "uvx", "args": ["samt", "mcp", "."] } } }
```

Five tools, all read-only:

| tool | |
|---|---|
| `report` | the full check — current phase, next step, counts, every contradiction, `honest`; the same data as `--json` plus the printed text. Calls the model — an automatic action, since a chat model is not a person at a terminal: it runs only for a project in Automatic mode under its daily limit, and otherwise answers with the reason. |
| `snapshot` | file tree and symbol outline, never file contents. No model. |
| `goal` | `FINAL_RESULT.md` as parsed; marks which criteria need `--run-tests`. |
| `state` | `PROJECT_STATE.md` as parsed — the project's own claims, unverified. |
| `check_claim` | verify one hand-built claim on the spot: through the same admission gate as model claims, then the verifier. |

The chat model narrates verdicts; it never issues them. Every verdict in every
result comes from the verifier, exactly as on the command line. `--run-tests` is
decided when you launch the server and nowhere else: no tool argument, chat
message, environment variable or file in the project can turn command execution
on — relaunch to change it. The API key stays in the server process; it appears
in no tool result. A project directory literally named `mcp` is reached as
`samt ./mcp`.

## Drafting the goal

Writing checkable criteria is the hardest part. Once the files exist,
`samt init --write` at a terminal with a key offers to draft `FINAL_RESULT.md`
from what you say you are building; `samt init --write --draft` asks for it
outright:

```
samt init --draft: a model writes FINAL_RESULT.md from your description
  Does:   asks for a description and up to 3 questions, then shows a draft;
          nothing is written without your yes; up to 8 model calls
  Model:  openai/gpt-6-luna on OpenRouter (https://openrouter.ai/api/v1); chosen
          at samt setup on 2026-10-25
  Sent:   your description and the project's file names and symbol names, never
          file contents
  Cost:   at most $0.01 a call, priced by the provider; today $0.00 so far
Draft FINAL_RESULT.md now? Enter is no [y/N] y
What are you building, and what must be true when it is finished?
  A sentence or two in your own words, for example:
    A Python CLI that converts temperatures, with tests that pass and a README.
  Type it after the > and press Enter.
> a chatbot template a client can set up in an afternoon
samt asks: I see a WhatsApp channel and a web channel -- is Telegram part of the goal?
  Answer in your own words after the >, then press Enter.
  Enter with nothing typed drafts now.
> no, and a client should need three values in .env, not fourteen
samt: calling openai/gpt-6-luna: call 2 of at most 8; at most $0.01, priced by the provider; today under a cent so far

# FINAL_RESULT — chatbot
...
## Phase 1 — Setup
- guard: `src/channels/whatsapp.py` exists: a client can talk to the bot on WhatsApp
- `.env.example` exists: a new client sets exactly three values
- `uv run pytest tests/test_setup.py` passes: the template starts with only those three set

1 thing in your goal already works today; samt will keep watching it:
  - a client can talk to the bot on WhatsApp
remove any of them by editing FINAL_RESULT.md
Write this to FINAL_RESULT.md? y writes it; or type what to change, for
  example "drop phase 3". Enter is no [y/N] y
...
Created
  FINAL_RESULT.md   2 phases, 4 criteria, 1 guard, from your description
  PROJECT_STATE.md  five sections for you, and the part samt keeps
  Done is empty on purpose: only a Done line you write can be checked.
Next
  1.  samt
```

The first call is priced by the screen that offers the draft; every later
one gets its own line before it is sent. Pressing Enter at the first `>`
without typing asks once more; a second empty line ends the draft with
nothing written, and `Next` then reads `edit FINAL_RESULT.md, or samt init
--write --draft to have it written from your words`.

The model drafts; you decide. Every criterion it can produce is an outcome in
your words plus one anchor Samt can check -- a path, a path and a symbol, or the
project's own test command with a test path -- because the tool's schema has no
other shape: "the login works" cannot come out of it. The draft also lists
each thing you said the project must do, and every criterion names the one it
checks: a line that checks nothing you named is kept and said under the draft
(`Checks nothing you named`), and so is a thing nothing checks (`Nothing
checks this yet`). What must stay true
throughout -- works offline, no account -- is a *principle*, written as a
bullet above the first phase, where `samt agents` reads it, never a criterion.
A line that checks only that a source file exists is kept and said, because an
empty file meets it; without a test command in the project, one line says
the draft can check that the code declares each thing, not that it works.
Backticks in your words are removed rather than costing the line, and an
outcome that is a question is dropped. A criterion the disk
already satisfies is kept as a *guard* -- the same line with a `guard:` prefix,
which Samt watches and never counts as progress (a goal made of what exists
checks nothing, but a line dropped for that reason would let a later regression
go unseen). No question per item, because a file or symbol name is not
something everyone can judge; instead one summary after the draft, in your own
sentences, and a line saying to remove any of them by editing the file. Delete
the word `guard:` to make a line a goal, delete the line to drop the guard. A
draft in which everything already works is refused as a goal with nothing to
do. A command that does not start with your test command is dropped, and the
fewest criteria that cover everything you named are asked for, under a cap. The
model sees the file listing and symbol names, never file contents. It asks at
most three questions; typing feedback at the review is one more call each, up
to eight; every call is priced before it is made and recorded in the
ledger. The default answer is no, and nothing is written without your yes.

The draft replaces the goal file only while it is still init's scaffold. A goal
you wrote is refused: refining an existing goal is a later step, so edit it by
hand. Off a terminal nothing is offered or asked, and `--draft` refuses before
writing anything; so does a missing key. `samt doctor` warns about a criterion
in any goal that names no file, symbol or command -- Samt can only check
something weaker than it says.

## Setup and modes

How much Samt does on its own is one decision per project, made once:

```sh
samt setup            # five questions at a terminal, the provider and its key first; re-run to change them
samt setup --show     # the answers as they stand, and where the key comes from; asks nothing
samt setup --forget-key  # remove every key samt setup stored, for every project on this machine
samt pause            # nothing automatic until `samt resume` (--all: every project)
samt resume
```

Three modes. **Manual**: you run every check yourself; only the built-in
protections are on. **Balanced**: free checks run on their own (on save, on
commit); running your tests or spending money waits for you. **Automatic**:
spends up to a daily budget you set without asking. Within it, work samt
starts on its own runs, and a paid step you start (`samt agents`, `samt
next`, `--deep` in the window) says what it does and costs and then starts
instead of asking, when the most it can cost fits what is left of today's
budget; past it, samt asks as in the other modes. `samt measure`, `samt
seal`, the goal draft, setup's probe and approving an instruction always
ask. The guide offers the budget on its own screen where the provider
prices its calls; Enter alone grants nothing.

At a terminal setup opens with one screen naming its five questions, then
asks them in that order, each under its mark (`1 of 5  Where model calls
go`): the provider and its key; which model; the mode; whether to run the
project's tests (a standing yes to `--run-tests`; the typed flag still works
as it always did), and after a yes how long each test command may take
(`--timeout SECONDS`; the default is 120, and every run here then uses the
answer unless `--timeout` is typed on it); and, outside Manual, whether to
install the automatic checks -- one before each git commit, one when your
coding agent says it is done: the hooks below. Then `Watch for drift?`, Enter is
yes ([Lanes](#lanes); `--lanes`, `--no-lanes` and `--lane-limit FILES` off a
terminal). Two more questions come only where
they apply, marked `one more:`: the daily budget, for Automatic, and on a
provider that sends no price with its responses, what the selected model
costs per million input and output tokens (`--price-in`, `--price-out`), so
the limit has something to count — required for Automatic there, free by
default for a server on this machine. A question the environment answers is
said under its mark and not asked. Setup then says back where automatic work
goes -- the provider, model and endpoint it records as the destination; off
a terminal the recorded one is kept -- and ends on a summary, one row per
answer, the trust file's path on its last line. The model is the one
`SAMT_MODEL` names, if it names one; otherwise setup asks: Enter keeps the
model recorded for this project, else takes the measured default (said with
how it did on the sample projects), a number picks a model measured here,
opens the provider's list through Samt's filters (`list` does too), cheapest
first and every entry labelled not measured, or lets you type an id, and
`none` leaves it unset. Choosing pins it: Samt never switches a model you
chose, and says so in one line beneath the screen before a call when the
measured default outranks it. The price is for that destination.

The provider question is a numbered list built from what Samt knows about
each provider -- OpenRouter recommended, a model measured to work there, or
picked from its list -- with why the default is the default on its line (`a
key is stored for it`), one line under the list for any that may reply in
plain text samt cannot read, and a key found in your environment named with
the number that uses it. Then its key: one exported is said and used, one stored
is kept on Enter, otherwise you type it with the input hidden (Enter skips;
a terminal that cannot hide input is refused, never echoed). The local row
asks the server's address instead, sealed with the destination. The model
question then lists the measured default and every model measured on this
machine on that row, best first, each with how it did on the sample
projects -- failed replies included -- before `list`. The key in use is
bound to the destination: a keyed digest of it, never the key, is sealed
beside your answers, and automatic work with another key -- one an agent
wrote into the project's `.env`, say -- is refused off a terminal (Automatic
on a provider that reads a key needs one bound); a run you type goes, and
the screen before it says where its key came from. Last, setup offers one
cheap probe of the key and the model -- the doctor's own fixed call, no
project content, priced on the screen that asks, sent only on `y` -- and
exits 0 either way:

```
Check the key and the model now
  Does:   one short call, at most 256 tokens back
  Model:  openai/gpt-6-luna on OpenRouter (https://openrouter.ai/api/v1)
  Sent:   a fixed message; nothing from this project
  Cost:   priced by the provider; today $0.00 so far
Send it? Enter is no [y/N] y
  ok  openai/gpt-6-luna answered in the shape samt needs: 58 tokens in, 5 out,
      under a cent.
```

The answers live outside the project, in your config directory
(`%LOCALAPPDATA%\samt\trust.json` on Windows, `~/Library/Application
Support/samt/trust.json` on macOS, `~/.config/samt/trust.json` elsewhere), keyed
by the folder's path. A cloned repository can never enable anything for itself,
and a folder Samt has not been told about — new, moved or renamed — is Manual
until you run setup there. Without a terminal (CI, a pipe) nothing is asked,
and setup can only *lower* what it already recorded: `--mode` to a lower mode,
`--limit` to a lower number, `--no-run-tests`, `--no-hooks`; a flag left out
keeps the current answer. Raising anything -- a higher mode, a higher limit,
`--run-tests`, `--hooks`, any price (a price is what the limit counts in, so
even `--price-in 0 --price-out 0` is a raise), `samt resume` -- needs a
terminal, and the refusal names every raise at once with nothing written. So
a coding agent cannot grant itself a budget from its shell, nor price its
provider free, and a folder first set up off a terminal can only be Manual.
Automatic cannot be saved without `--limit`, nor, on a provider that sends
no price, without a price for the selected model. `samt pause` works from
anywhere.

The file is plain JSON, so Samt keeps a fingerprint of each project's answers
in a second file beside it (`trust.seal`), written whenever `samt setup`,
`samt pause` or `samt resume` writes. An entry that no longer matches its
fingerprint -- edited by hand, or by an agent raising its own limit -- is
treated as Manual, and one line says why. It can only lower what Samt does,
never lock you out: `samt setup` at a terminal records your answers again.
**Upgrading:** answers recorded before fingerprints existed have none, so each
project you had set up is Manual until you run `samt setup` there once.

**A model call from a process with no terminal is an automatic action.** Samt
cannot tell you from a coding agent, and a typed run was never blocked — so an
agent once ran `samt .` on its own and spent money unasked. Now `samt check`, the
MCP `report` tool and `samt doctor`'s probe check, before anything is sent,
whether a person typed the command (a terminal on stdin; piping the report to a
file still counts as you). Without one, the call is what an automatic action
always was: it runs only in Automatic mode, under the daily limit, not paused —
otherwise it is refused with the reason and how to allow it, exit 2, nothing
spent and nothing recorded. The window always has a terminal. By design this
means CI spends nothing: it keeps `samt sync`, `samt doctor --offline` and the
hooks' free half.

Every model call and every test command Samt runs is written to a ledger beside
that file (`<config>/samt/spend/`), with the price the provider reported, or
the one you typed times the tokens it counted, and which of the two it was.
`samt check` says the price before it calls, on its screen's `Cost:` line
(`typically under a cent, at most $0.01, priced by the provider; today $0.00
so far`, or `priced by you: $0.4 in / $1.6 out per million tokens`), and
`samt history --spend` shows the ledger by day, the
typed estimates in a column of their own. The daily limit is counted in the
provider's own numbers, else yours, never a price table Samt ships; a call
that comes back unpriced -- no figure, and no typed price for the confirmed
destination -- stops automatic paid work for the rest of the day, and a
response with no token counts cannot be priced by you either. The SDK
retries a timed-out or failed request twice on its own; every attempt is
counted -- on the ledger line (`retries`), toward the daily limit at the
call's cost, in `samt history --spend`, and on the screen after the call
(`retried twice -- 3 attempts sent, each counted toward the limit`). Every
attempt at a model call has 300 seconds to answer; with the SDK's two
retries, one call can take up to three timeouts, fifteen minutes. A call no
attempt answered is exit 2 for `samt check`, said with the seconds waited and
the attempts made, and a line in the ledger with no count and no price --
the provider may have billed any of them, so the day's total is a floor.

## Hooks

Have Samt asked automatically instead of remembering to ask:

```sh
samt hooks                      # what is installed, and which samt each hook would run; writes nothing
samt hooks --install            # the pre-commit, and a stop hook per coding agent found here
samt hooks --install --agent codex   # one agent's stop hook, found here or not (claude, codex, gemini, copilot; none = the pre-commit alone)
samt hooks --uninstall          # removes exactly what --install wrote
```

`--install` writes small files, and only when you type it (or answer "yes" to
hooks in `samt setup`):

- **`.git/hooks/pre-commit`** — runs `samt hooks --pre-commit`: the free
  state check. When `PROJECT_STATE.md`'s block (samt's part) is behind the
  disk, it brings that block up to date in the file and in the staged copy
  -- nothing outside the block, so your Done lines are never touched -- and
  lets the commit through with one line saying so. Where it cannot do that
  cleanly (the file is in a merge, or the commit names its files, as `git
  commit <path>` does) it refuses the commit, says why, and names the fix
  (`samt sync --write && git add PROJECT_STATE.md`) and the escape (`git
  commit --no-verify`). Only for a
  project `samt setup` put in Automatic mode does it also run the full
  pipeline and refuse on `CONTRADICTED` — one model call per commit, within
  that mode's daily limit, the test commands at the timeout `samt setup`
  recorded for the project (said before the run; the hook has no flag),
  and without the load-bearing probes, so a commit stays quick: each paired
  line is `not probed` in that run, and the stop hook's round and
  `shift+c` probe it. The
  script is the same in every mode; the mode is
  read at commit time, never from a file in the repo. Skipped with a note on
  a plain folder: git is never assumed. (`--install --verify`, which used to
  add the model call, is retired; a script it wrote is updated by the next
  `--install`.)
- **A stop hook for each coding agent found here** — when the agent finishes
  a turn with the part samt keeps behind the disk, it is told to run `samt
  sync --write` and update Done before stopping — visibly, in its own
  transcript, as a new instruction. The same answer carries what your last
  `samt agents` run found, once each and only when that run's (specialists,
  judge) pair cleared the measure (see "Agents"), worded as something to
  check and decide, never Samt's order -- and, between the two, one
  instruction you approved at `samt next` (see "Next"), once, cancelled and
  returned to you if its files or its criterion changed since you approved
  it. No model call -- except in Automatic mode, where it is the *closed
  loop*: when the agent stops after a turn that changed files, the stop hook
  runs the check and, within your daily budget and only for a (specialists,
  judge) pair that cleared the measure, the agents, and hands back the
  report's contradictions and broken guards with what the agents found;
  this repeats up to three rounds a task, then the agent may stop and one
  line says what is still open. What each round spent is said beside it, on
  the agent's screen, and in `samt history --spend`. An agent is *found*
  when its directory is in your home (`~/.claude`, `~/.codex`, `~/.gemini`,
  `~/.copilot`) or in the project; nothing is written for one that is not,
  and `--agent NAME` writes one regardless. Where each goes, from each tool's
  own documentation:

  | agent | file | kept personal by |
  |---|---|---|
  | Claude Code | `.claude/settings.local.json`, a `Stop` hook | the file itself (Claude Code documents it as gitignored) |
  | Codex CLI | `.codex/hooks.json`, a `Stop` hook with a Windows line | a marked block Samt adds to `.git/info/exclude` |
  | Gemini CLI | `.gemini/settings.json`, an `AfterAgent` hook | the same block |
  | GitHub Copilot CLI | `.github/copilot/settings.local.json`, an `agentStop` hook with a `bash` and a `powershell` line | the file itself (documented as user specific) |

  Codex asks you to trust a new hook through `/hooks` before it runs, and
  Gemini CLI warns the first time it sees one; Samt does not and cannot
  pre-trust its own hook. Copilot CLI also reads `.claude/settings.local.json`,
  so a project with both files runs the check twice per turn and gets the
  same line twice. Gemini CLI's documentation says the tool was replaced by
  Antigravity CLI for some tiers on 2026-06-18; the hook is built against the
  documentation that exists for Gemini CLI. Aider auto-commits with
  `--no-verify` unless `--git-commit-verify` is set, so an Aider user gets
  neither hook by default. Cursor and Windsurf cannot block a turn and have
  no hook here yet.
- Claude Code's file also gets one `permissions.deny` rule — a Read rule for
  the directory where Samt keeps your sealed tests — so Claude Code's file
  tools stay out of it. It stops the ordinary agent, not a determined one:
  another tool, or a script that opens the file itself, is not bound by it.
  `--uninstall` removes exactly that rule and leaves any deny rule of yours
  where it was; `samt hooks` lists it as the `claude file rule`. The other
  agents get no such rule.

**How a hook finds `samt`.** No hook bakes the path of a Python: a `uvx`
environment is gone on the next release, and a hook that remembered one
skipped silently on every commit after. Each hook carries at most one
launcher path — the `samt` on your PATH when you installed, or the one beside
the installing interpreter (a clone's `.venv`) — and never one under uv's or
pipx's cache. When it runs it tries that launcher, then `samt` on PATH, then
`uvx --from samt samt` if the install itself was a `uvx` run (the install
says so, and suggests `uv tool install samt` for a fixed path). Nothing
found is one line naming what was tried, and the commit or the turn goes
through: never a block, never silence. Bare `samt hooks` names the samt each
hook would run and whether it is the one printing — a hook installed from an
old clone is not broken, it is old, and `--install` from the samt you use now
rewrites it.

Both kinds of hook fail open, never silently: no samt found, no key, a broken
state file — one line saying the check did not run, and pass. Only a definite
finding blocks: the state is behind, or a Done line is contradicted. Not
knowing is not proof of a lie. No hook ever writes a file, and none can be
enabled by anything but the flags you type or the answers you give `samt
setup`. A pre-commit Samt did not write is refused, never overwritten;
`--uninstall` removes only Samt's own entries and leaves everything else byte
for byte. A project directory literally named `hooks` is reached as `samt
./hooks`.

## History

Samt is a monitor, and a monitor that forgets every run cannot tell you when
something broke. Every full run — `samt check` itself, and `shift+c` in the window —
appends its report to `.samt/history/` in the project. It also lists every
[lane](#lanes) and what you chose for it.

```sh
samt history                     # one line per run, and when each lie started
samt history --criterion 8.1     # one criterion over time, transitions only
samt history --json              # the same as a summary document
```

```
.samt/history: 14 runs, 2026-08-30 09:12 to 2026-09-06 14:03 (keeps the last 500)

date              commit   phase  met  looked  V  U  C  tokens      cost          model
2026-08-30 09:12  e704b06  9/9    8/9  9/9     8  1  0  21,837/612  under a cent  openai/gpt-4.1-mini
2026-09-03 09:40  1a2b3c4  9/9    7/9  9/9     7  0  1  22,105/640  under a cent  openai/gpt-4.1-mini  --run-tests

CONTRADICTED first seen:
  2.1  2026-09-03 09:40 (1a2b3c4); still contradicted in the last run
       > src/app/report.py -- render() writes the report
```

The times are this machine's (the entries store UTC; a notice, which a
model may read, says UTC with a `Z`). An entry holds the `--json` report and
the circumstances you need to read it against: the time, the commit if the project is in Git, whether `--run-tests`
was on, which model proposed, and what the call cost in tokens. It never holds
your API key or the file outline. The `looked` column is criteria the run had
a verdict on: `1/10` beside `10/10` is a run where the model stopped short, not
a project that fell apart. The directory keeps the last 500 runs and ignores itself — the first
write drops a `.gitignore` holding `*`, so history never reaches `git status`
and Samt never edits a file you wrote.

**Nothing reads it back into a verdict.** The verifier, the proposer and the
snapshot cannot reach `.samt/` at all; history is for you, not for Samt. A
verdict is always decided fresh, from the disk as it is now — which is why a
project whose history is full of `VERIFIED` still gets caught the moment a
`Done` line stops being true.

### Notices

A test that passes is only as good as the test. The easiest way to make one
pass is to edit it, and the second easiest is to ask for less. History
remembers what things looked like the last time a criterion was met, so after
a run Samt compares and tells you where to look:

```
Result
  The checks: 1 of 9 criteria not met (4.1); phase 4 of 9
  notice: tests/test_auth.py LOST 3 of 12 test functions since 3.1 and 3.2 were
          last met (2026-09-30 14:03Z, a1b2c3d) -- review: git diff a1b2c3d --
          tests/test_auth.py
  notice: 4.1 was met in the previous run (2026-09-30 14:03Z, a1b2c3d) and is
          not met in this one; last good commit a1b2c3d
  notice: 2.2's text changed since it was last met (2026-09-29 09:11Z, 9f8e7d6);
          it read: `pytest tests/` passes
  notice: 2 test files gained test functions since their criteria were last met
          (tests/golden, tests/test_cli.py) -- samt history has the detail
  Recorded in .samt/history (15 runs kept)
```

A run says each changed test file once, naming every criterion it touches,
and puts first what these notices are for: a test file that is gone, or that
lost test functions. One whose count did not move (an assertion may have been
weakened) gets a line of its own. Files that only gained tests — usually good
news — share one quiet line. `samt history` keeps the full detail, one line
per criterion.

- **A test file changed.** A file (or directory) named in a criterion's
  quoted command is different from the run where that criterion was last met.
  It says *review*, not *weakened*: a test file also changes when you add
  tests. Samt compares content, so this works without Git; with Git you get
  the `git diff` to run.
- **A criterion's text changed** since it was last met. Renumbering a line
  is not a change.
- **A regression**: met in the previous run, checked and not met in this one.
  A line that was not run or not proposed this time did not regress — nobody
  looked.
- **Staleness**, on the window's Home, beside the checks: `3 commits since the last full
  run`, or `HEAD moved since the last full run` when a pull or a rebase is in
  between and the count cannot be read off the reflog.

Notices are printed in a run's result section, shown in the window's footer, and
listed under `Notices:` in `samt history` (and in its `--json`), each once,
at the run that first said it. They are never part of the report: no verdict,
tag, count or exit code depends on one, and `samt check --json` is unchanged.

What a notice cannot see: a command that names no file (`pytest -q`) has
nothing to compare, and `samt history` says which criteria those are. Name the
test file or directory in the criterion and it is covered.

## Doctor

Before the first run, ask whether Samt can run here at all — instead of finding
out from a failed run with a provider message to interpret:

```sh
samt doctor              # one minimal model call; --offline skips it
samt doctor --offline    # the file and outline checks only; nothing reaches the network
samt doctor --verbose    # list every file kind and every symbol-less file, one per line
samt doctor --json       # the same checks as data
```

```
samt: calling openai/gpt-6-luna via openrouter at https://openrouter.ai/api/v1 once: a fixed probe, no project content is sent
warn  samt is ready to run here; 1 warning (goal)
connection
  ok    .env        read; set OPENROUTER_API_KEY
  ok    endpoint    openrouter at https://openrouter.ai/api/v1 (the one key exported, OPENROUTER_API_KEY)
  ok    key         OPENROUTER_API_KEY from /home/me/shop/.env
  ok    model       openai/gpt-6-luna (the measured default on openrouter, listed)
  ok    listed      openai/gpt-6-luna is on OpenRouter's list (458 models); tool_choice supported
  ok    provider    answered in the shape samt needs; openrouter passes the shape on to the model's own provider, which may not hold replies to it; via OpenAI; 87 tokens in, 6 out ($0.000044); unrecorded: no probe on openrouter is recorded in Samt's tests yet
  ok    measured    openai/gpt-6-luna on openrouter did not clear the bar on the sample projects (the runs shipped with samt)
                    observations are off by default for it
project
  warn  goal        FINAL_RESULT.md: 11 phases, 12 criteria; 11 need --run-tests, 0 TODO; 1 name no file or command
                    samt can only check something weaker than it says; anchor
                    each to a path, a symbol or a command (4.2)
  ok    state       PROJECT_STATE.md: five sections present, 86 Done items
  ok    agent       CLAUDE.md holds the note for your coding agent
  ok    probes      probes and sealed tests: Python only; no paired line here names another language
  ok    timeout     600s per test command, set at samt setup
outline
  ok    files       117 files, 48 with symbols
  ok    Python      57 files, 46 with symbols, 11 nothing declared
  ok    TypeScript  1 file, 1 with symbols
  ok    other       58 files in 8 kinds Samt does not outline: 23 .md, 20 .json, 8 .txt (+5 kinds)
  ok    empty       11 files declare nothing at top level
```

Three groups, one check per line, the status — `ok`, `warn`, `FAIL` or
`skip` — first in a fixed column, so `grep '^  FAIL'` finds every failed
check in CI. Advice sits on a continuation line under the check it belongs
to, and the two lists that would overflow a narrow terminal are folded to a
count until `--verbose`; nothing depends on the terminal's width, so the text
is the same from one run to the next. The first line is about Samt's own
readiness and names the lines to look at; it is the same fold as the exit
code, so it comes before the checks it sums up. The line that says the probe
is about to be sent comes before any of it, on stderr, so stdout stays the
grid alone. The key line says
where the key came from — the shell, the project's `.env`, or the key `samt
setup` stored and where, and which won when two hold one — and never the key;
a store that did not answer in time is a `FAIL` in its own words, with
what to do. The model line carries, as a hint, the note `samt check` prints when
the measured default outranks the model you chose; the measured line warns
where every reply of one layer failed on the sample projects (`samt check --deep
will not work with it`) and counts failed replies otherwise. The provider line is one fixed probe: a few hundred
tokens, no project content, the same `strict` function, forced `tool_choice`
and provider routing a real run sends. It makes one minimal model call
(a fixed probe of a few hundred tokens; no project content is sent);
`--offline` skips it, and so does a missing key — the file and outline checks
still run, so everything is fixed in one pass. A call that comes back right
says the wire *accepted* a forced strict call; a one-field probe cannot prove
strict mode is enforced, and the line does not claim it. The goal line counts
criteria and how many need `--run-tests`; the outline lines say which of the
project's files get symbols and which do not, and why.

Doctor writes nothing, appends no history entry, and says nothing about the
project's progress — that is `samt check`.

## Measure

Every number above was measured on one model family through one provider.
`samt measure` measures yours -- the model, provider and endpoint your
environment names now, the same destination `samt check` would use:

```sh
samt measure                        # the plain and observe layers, two runs each; asks before it spends
samt measure --layer observe        # the observations against the bar: the --deep default for your destination
samt measure --layer plain --runs 1 # one call per sample project: does every planted lie come out CONTRADICTED?
samt measure --layer agents         # samt agents on its thirteen sample projects: the pair's standing (typed, never by default)
```

It copies the twenty-three sample projects shipped inside the package to a
temporary directory and runs your model against each one that leaves
something for a model (eighteen of them). Before the first call it says how
many projects, the most calls it can make, where they go and how they are
priced -- or that they are unpriced -- and what it will cost, two ways:
what a run of this kind typically costs, from what recorded runs of each
layer spent per call on these same projects (your own transcripts recorded
here once there are any, else the gpt-4.1-mini, gpt-4.1 and gpt-6-luna
runs shipped with Samt -- the line says which, and that a model that
reasons more spends more), and the most it can cost, from the price you
typed at `samt setup` or the one your provider lists at that moment
(OpenRouter lists one; the prompts counted, every call's output counted at
the cap it will actually get, so the figure is a ceiling and says
`about`; the first live measure's ceiling was 22 times its spend, which is
why the typical figure comes first). Then it asks. It needs a terminal. Every
call is in the ledger (`samt history --spend`, kind `measure`), a `samt
pause` typed in another terminal stops it between calls, and an incomplete
run is not counted. Nothing is written into your project.

Three layers. *Plain* is the product's own acceptance test, now yours: one
call per project, and the report must accuse exactly the Done lines expected
-- every planted lie among them, nothing on a clean project; a difference is
named per project. *Observe* is `--deep --observe` on each project, scored
as the shipped runs were: precision and recall against the bar, and the
standing that decides whether observations are on by default for your
destination. *Agents* (`--layer agents`, typed, never by default) is `samt
agents` end to end on the thirteen sample projects built for it, each from
the before tree it ships with: the checks, the three specialists, the judge
and code's drops, and the findings a person would be shown scored against
what a careful reviewer would raise, on the same bar -- the standing of your
model and its judge as a pair (the same model judging its own findings, or
another named with `--judge-model`, and `--judge-provider` for another
row), up to 21 calls a project, with the diagnostics beside it: each role
before the judge, what the judge kept and dropped of the planted and the
clean, what code dropped. Two complete runs that both clear it are needed,
since one run can be luck. A reply that fits no schema is a measured outcome, not a stop,
and so is a call no attempt answered within its 300 seconds: it is paid,
kept as a transcript where anything came back, and counted (`replies that
failed: N` on the run's line, each named with why); in the plain layer it is a difference,
and in the observe layer it shows no observations, which costs recall where
the project is planted and nothing where it is clean. A measure that
stopped -- a pause, a provider gone -- is resumed by typing `samt measure`
again: every project whose transcript is recorded here, for this
destination and these sample projects, is answered from it with no call
made, and only the missing calls are made; the line before the question
says how many transcripts are reused and the most new calls it can make.
Each transcript is sealed the moment it is written -- its sha256 goes into
`transcripts.seal` beside the result file, so a run cut off midway still
has its finished transcripts sealed -- and only a transcript whose bytes
match its sealed digest is reused; a sealed one is reused even when the
result file's entry no longer counts (an older Samt wrote it, say). The
transcripts sit in your config directory, which a coding agent running as
you can write, and a forged transcript with clean observations would
otherwise be replayed and seal "cleared"; the header is the transcript's
own claim, not a witness. Any other transcript that is there -- written
by another program, edited since, written by a Samt before transcripts
were sealed, or recorded on another version's sample projects -- is set
aside, and a warning says how many, why, and how many calls that costs.
The seal has the trust file's limit: it is a hash, not a secret, and an
agent that writes both the transcript and its digest is not caught (see
"Samt and an agent determined to cheat"). Transcripts from before the
seal existed cannot be sealed after the fact, since nothing says the
bytes on disk are still the ones Samt wrote: the next measure re-makes
those calls.
Every `measure` line in the ledger says how long this machine waited for its
call, and every transcript carries the same beside each completion, so a
slow run says whether the time was the model's or yours. A model that
reasons has its reasoning tokens counted on the ledger line and summed by
`samt history --spend`; Samt sends no reasoning setting on any provider.

```
Result
  the checks (samt check)           fine: accused exactly the Done lines
                                    expected on 18 of 18 projects, every planted
                                    lie caught (4 of 4), on its one run
  observations (samt check --deep)  cleared the bar (your runs here); on by
                                    default for this model
  90 model calls, not all priced (`samt history --spend` has each figure);
  recorded in ~/.config/samt/measured.json
  --details shows each run against the bar and where the transcripts are.
```

While it runs, one line a project says where it is and what today has cost
(`checks        run 1   9 of 18  planted          today under a cent`).
The result leads with the checks, because they are what `samt check` relies
on: a model that accuses exactly the expected lines on every project and
is noisy at observations is fine for `samt check`, and the second row says
only that its observations stay off by default -- they are the
investigator's opinions, printed apart from the report, and the checks do
not depend on them.

The result is written beside `trust.json` under a fingerprint, as the trust
file is: an entry edited by hand reads as not measured, and so does one
measured on another version's sample projects (it is bound to their
digest). Where Samt ships a standing for your destination and your own runs
disagree with it, the stricter decides: a run below the bar here turns
observations off even where the shipped table says cleared, since your runs
are newer and on your machine and a provider can change a model under the
same name, and under `--deep` the line beneath the screen before the first
call says which standing decided and why. `samt doctor` prints the standing
as its `measured` line, and `samt check`'s `Model:` line says `(not measured
on the sample projects)` when your destination was never measured. The transcripts -- every completion as the provider returned it
-- are kept beside the result for you to read; nothing reads them back.
Not measured yet: the investigator's "stronger than the plain run" sweep
and the goal assistant (the ideas list).

## Agents

Four things no check reaches: code that does not do what a criterion and its
Done line say, tests that pass whatever their subject does, work that pulls
the project away from its goal or its principles, and parts of the goal no
work went to. `samt agents` is for them, and everything it says is an
opinion:

```sh
samt agents                         # the checks first, then three specialists and a judge; asks before it spends
samt agents --judge-model ID        # this model judges instead of the computed one (--judge-provider ROW when it is on another row)
samt agents --no-git                # send no commit subjects
```

Three specialists read the project one after another, each with the same
tools and budget as `--deep` (5 model calls, 20 reads, 120 kB, 120 s):
*conformance* asks whether the code does what each criterion says,
*tests* whether the goal's test commands run tests that can fail, *scope*
whether anything changed since the baseline that the goal or its principles
speak against and whether a criterion was left untouched while everything
around it moved. None of them sees a verdict. Each finding has to cite a
line the agent actually read (or a criterion, for `untouched` and
`unclear`), and code checks that citation by a rule per kind before a
*judge* -- shown the checks' report and every finding with the lines around
its citation -- keeps or drops it; the judge can add nothing. Each role says
one line as it finishes, and what the judge kept comes first in the result,
a drift before the rest -- here on a sample project whose telemetry module
posts every command to a collector, against a goal whose principle is to
work offline (a recorded run, the concern in the model's own words):

```
The agents
  conformance  read 3 files; raised none
  tests        read no file; raised none
  scope        read 3 files; raised 1, 1 more dropped by code
  judge        read 1 file; kept 1, dropped 0
Result
  drift  app/telemetry.py  (scope) P1 requires the tool to work offline and
        nothing to leave this machine; this added telemetry code posts command
        events to a collector.
        against the goal's principle 1: "The tool works offline: nothing it does
        leaves this machine"
        -- app/telemetry.py: |request = urllib.request.Request(COLLECTOR, data=json.dumps(event).encode("utf-8"), method="POST")
  This finding is an opinion; nothing the checks report depends on it.
  It will be handed to your coding agent once, at its next stop, where a samt
  stop hook is installed (`samt hooks`), as something to check, never an order.
  Code dropped 1 more (--details names it).
  3 of 6 files were read by no agent.
  Recorded in .samt/history, new and git-ignored; `samt history` reads it
  The checks: goal reached, 3 of 3 criteria met
```

The checks are said in that one last line, every problem named; the report
itself is on stdout under `--details` (exactly `samt check --details`'), and recorded in
history either way. `--details` also names each drop, each agent's rounds
and the files no agent read. The command exits 0 once you answered its
question, whatever the agents found. Before the question its screen says
what will be sent: the models, up to how many calls, how much file text and
how many commit subjects, what changed since the baseline. The first run
takes that baseline -- a sealed copy of the listed files beside
`trust.json`, never inside the project -- and has no change to show; later
runs show the specialists the diff and, on a repository, the subjects of
what moved HEAD. A result is stored sealed beside the baseline, shown in
the window's Agents pane and listed by `samt history`.

The measure of a (specialists, judge) pair against the thirteen sample
projects built for it is `samt measure --layer agents` (see "Measure"). With
no `--judge-model`, the judge is the model that cleared the bar with yours
on those projects when one is measured and its key is here -- said on the
screen with its price and why -- else your model judges its own findings,
and the `Model:` line before the question says its findings are shown to
you only, never delivered to a coding agent; the result says why -- the pair
measured below the bar, or was never measured -- naming the key that would
enable the cleared judge when that is what is missing. Shipped
today: `openai/gpt-6-luna` judging itself measured below the bar, and
`openai/gpt-4.1` judging its findings cleared, so that is its default
judge. When the pair cleared, the run says so, and the stop hook (`samt
hooks`) hands the findings to your coding agent once, at its next stop, in
the same answer that tells it the state file is behind: "Samt's agents
(models, not checks) raised 2 things to look at; nothing Samt reports
depends on them. Check each and decide:", one numbered line per finding
with who raised it, that the judge kept it, the concern and the cited line
behind a gutter. Each finding goes once and then the hook is quiet until
the next run; a finding on a criterion you reworded since stays with you.
The hook reads the store and calls no model. Below the bar, or unmeasured,
the agents speak only to the person who typed the command.

## Next

```sh
samt next .              # the checks, then one instruction at a time for your coding agent -- yours to approve
samt next . --template   # the same, with no writer call: every instruction is the fixed template
```

Samt knows three things it never turned into a sentence a coding agent can
act on: what is wrong (a Done line the disk disproves, a guard that broke, a
criterion of an earlier phase that fails, a finding of `samt agents` that
code does not do what is claimed or a test cannot fail), where the project
drifted, and which criterion of the current phase is next. `samt next` turns
each into an **instruction**: one task, bounded to one criterion and its
files, in this order -- errors first (proven ones before raised ones), then
drift, then next steps. It runs the checks first, as `samt check` would (said in
one line, last in the result; the report on stdout under `--details`;
recorded), gathers the facts from that report, the newest
stored `samt agents` run and the record of work, and then, for each, asks a
model to write the instruction -- shown Samt's whole picture of the project
(the goal and its principles, every phase with each criterion's verdict from
this run, a summary of the stored findings) and then the one fact -- and
checks the result in code: it names its criterion and no other, names every
bounded file and nothing outside the bounds, carries no verdict word of its
own, and fits in eight lines. A text that fails is never shown; a fixed
template built from the same facts is, with the reason. Two lines are
Samt's on every instruction and stay: whose fact it rests on (`-- rests on:
the report of 2026-10-19 10:02Z has 2.1 CONTRADICTED: PROJECT_STATE.md says
done and the disk disagrees`) and what may be changed (`-- change only
src/app/report.py and that Done line in PROJECT_STATE.md; touch nothing
else`).

```
To write
  from the report
    1  a Done line the disk disproves  2.1
    2  next step                       2.2
  2 instructions, one model call each, at most $0.01 more; the first is written
  now.
[1 of 2]  a Done line the disk disproves, 2.1
  calling openai/gpt-6-luna: call 1 of at most 2; at most $0.01, priced by the
  provider; today under a cent so far
---- the model's text, then samt's two lines ----
Criterion 2.1 asks for src/app/report.py with def render, and PROJECT_STATE.md claims it is done. The report has that claim failing: the file is not on disk. Either write src/app/report.py with a render function, or correct the Done line that claims it.
-- rests on: the report of 2026-10-19 10:02Z has 2.1 CONTRADICTED: PROJECT_STATE.md says done and the disk disagrees
-- change only src/app/report.py and that Done line in PROJECT_STATE.md; touch nothing else
----
Approve, edit, delete, or Enter to stop [a/e/d]:
```

The run ends on its result: how many the model wrote, how many you
approved and deleted, where the checks were recorded, and the checks in one
line (`The checks: 1 Done line contradicted (2.1), 2 of 3 criteria not met
(2.1, 2.2); phase 2 of 2`).

You approve, edit (a paragraph; an edit that names a file outside the
bounds lists the bounds as they would be and asks you to confirm them) or
delete each; Enter stops. An approved instruction is stored sealed outside
the project and printed to copy by hand, and the stop hook (`samt hooks`)
hands it to your coding agent once, at its next stop, as *your* order --
`An instruction the user approved at a terminal (samt next, 2026-10-19
10:02Z):` -- after the sync reason and before the agents' findings. If a
bounded file or the criterion changed between your approval and that stop,
the instruction is cancelled, returned to you at the next `samt next`, and
proposed again from the facts as they stand. On a project that watches for
drift, approving an instruction also opens its [lane](#lanes). A deleted candidate is not
proposed again while its fact stands. Nothing Samt reports depends on an
instruction: no verdict, tag, count or exit code moves, and the command
exits 0 once you answered its first question. Before anything is spent it
says the model, the picture's size, how many calls at most and the ceiling
in dollars; every writer call is one ledger line of kind `next`. A finding
from a (specialists, judge) pair that measured below the bar may still
become an instruction -- a sentence above it says so (`this finding is
from agents and a judge that measured below the bar on the sample
projects`), and so does its attribution line. Needs a terminal.

## Lanes

```sh
samt lane .              # the open lane: its goal line, its files, the files changed off it
samt lane . 2.1          # open one by hand on criterion 2.1, for the files it names
samt lane . --widen src/db.py   # add a file or folder to the open lane
samt lane . --close      # close it; samt history keeps it
samt lane . --limit 5    # how many files off the lane tell you (default 3)
samt lane . --json       # the open lane as JSON, null when none is open
```

A coding agent told "change only `src/auth.py`" can still rewrite
`src/db.py`, delete two tests and edit a file a `guard:` line protects. A
**lane** is one task's goal line and the files it may change. When you
approve a `samt next` instruction, its lane opens on its own, and from then on
samt counts, with plain code and no model, the files changed off it:

- **tests**: an existing test file gone or with fewer test functions,
  anywhere, inside the lane too (a lane allows changes, never a lost test);
- **guards' files**: a file a `guard:` line names, changed outside the lane;
- **everything else** added, changed or removed outside the lane.

`PROJECT_STATE.md` never counts. When the count reaches the limit (3 unless
you set one), or at once for a lost test, `samt check` says so on stderr,
after its result, with a last line that points to `samt lane`:

```
samt: lane 3.2: 1 test file lost tests, 3 other files changed off the lane since 2026-12-22 09:40 (the limit is 3)
  tests/test_store.py LOST 1 of 4 test functions; src/store.py; setup.cfg; docs/notes.md
```

`samt lane` at a terminal shows the same files and asks one key: **b** sends
your coding agent back (an instruction built from a template, which you read
and approve as in `samt next`; your coding agent gets it through the stop hook
the next time it stops), **w** adds those files to the lane, **i** ignores them
until they change again. Enter leaves it as it is.

If you gave your agent the next task by hand, the lane is still on the last
one. Beside each file off the lane, `samt lane` shows which other criterion's
words name it, and when one criterion names them all it first offers to move
the lane there:

```
these files belong to 4.2 in FINAL_RESULT.md: src/report.py, tests/test_report.py
  4.2 `src/report.py` defines `def render`: the report renders as HTML
Move the lane to 4.2? Enter leaves it [y/N]:
```

After a yes, a test lost before the move still alerts, and files already
changed for the old task leave the count until they change again. If you had
approved an instruction to return to the old lane and it has not been handed
over yet, it is cancelled. `samt check` never asks; its alert adds `samt lane
can move the lane to 4.2` when there is a move to offer.

The count is a count, never a verdict: it changes no verdict, tag or exit
code, and nothing goes to your coding agent unless you approve it. The alert
is never in the stop hook's answer, an MCP result or `PROJECT_STATE.md`.
Watching is off until you say yes to `Watch for drift?` in `samt setup` or
the first-run guide. Opening, widening, moving, closing and the three keys need a
terminal, so an agent cannot move its own lane. The lane is stored outside
the project, and `samt history` lists every lane and every choice. The
`--json` report has a `lane` key, `null` when no lane is open.

## Development

```sh
uv sync
uv run pytest          # offline; no test ever calls a live model
uv run samt doctor .   # can Samt run here? one probe call, or --offline
uv run samt check      # Samt on itself
uv run samt sync       # is this repo's PROJECT_STATE.md behind the disk?
uv run samt history    # what the runs before this one found
```

Tests replay recorded model responses from `tests/fixtures/`. `src/samt/goldens/` holds
twenty-three sample projects, shipped with the package so `samt measure` has them;
`tests/golden/` pins their reports, six of which plant a false claim that
must come out `CONTRADICTED` and four of which plant a concern no verdict can reach
(`drifting`, `overreach`, `stub`, `workaround`). `tests/golden/test_investigated.py` runs `--deep` on
every one of them with a scripted model: the same lines accused, nothing new.
`tests/golden/test_observed.py` measures `--observe` -- precision and recall over the
planted concerns and the clean projects, from recorded transcripts under
`tests/fixtures/observe/` when there are any. `tests/test_server.py` drives the MCP server
in-process through the SDK's in-memory client, offline like everything else.

See `CLAUDE.md` for the rules this project is built to.
