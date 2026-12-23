# <img src="https://raw.githubusercontent.com/aiengomar/samt/main/docs/images/logo.png" alt="samt logo" height="64"> samt

**Your coding agent says it is done. samt checks whether it really is.**

<img src="https://raw.githubusercontent.com/aiengomar/samt/main/docs/images/caught.svg" alt="The samt window. The agent's notes say save() is done. The code has no save(). samt shows CONTRADICTED at the top." width="100%">

📄 [Read the six-page overview (PDF)](https://github.com/aiengomar/samt/releases/download/v0.1.0/samt-overview.pdf)

*The agent's notes say `save()` is done. The code has no `save()`. samt says so, at the top.*

## Start

```sh
pip install samt
```

Then, in your project's folder:

```sh
samt
```

samt opens a window and asks a few questions.
First, an API key, for the steps that use an AI model.
No key? Press Enter and go on. The free checks work from the first minute.
Then samt writes two small files: one for your goal, one for your agent's notes.
Keep the window open beside your editor while your agent works.
It works with any coding agent that writes to your files; Claude Code, Codex CLI, Gemini CLI and Copilot CLI also hear from samt when they stop.

You need Python 3.12 or newer, on Linux, macOS or Windows.
If you use uv, `uvx samt` does the same without an install.

## How it works

Describe your project in a sentence, and samt drafts the goal.
The goal is a short list of what must be true when the work is done.
You read the draft, change what you like, and approve it.
You never have to write its format yourself.

The goal is kept in a file called `FINAL_RESULT.md`. One of its lines looks like this:

```markdown
## Phase 1 — Login
- `pytest tests/test_auth.py` passes and `src/auth.py` defines `def login`
```

Drafting uses an AI model and costs about a cent.
Without a key, samt gives you the file to fill in yourself.

Your agent writes down what it finished, in `PROJECT_STATE.md`.

samt reads your code and checks each line itself.
It never takes the agent's word for anything.

Each line is **met** or **not met**.
When the agent's notes say a line is done and the code says it is not, samt says **CONTRADICTED**.
That is the case samt was built for.

The checks work in eleven languages; breaking a function on a copy and tests your agent never sees are Python only for now.

## What it catches

**A "done" that is not done.**
In a copy of Flask, a coding agent added `flask routes --json`.
Then we broke it on purpose: it printed an empty list.
The notes still said it was done.
samt ran the tests, saw them fail, and said CONTRADICTED.
No AI model was used for that check.

**A test that does not test.**
samt can make a function fail on a throwaway copy of your project, then run its tests again.
If the tests still pass, they never really ran that function.
In Flask, `tests/test_cli.py` still passed with `run_command` broken.
We read the file: it only builds the command's settings and never runs its body.

**Something to look at again.**
samt has three reviewer agents. They read the change, and a fourth decides which findings to keep.
In an expense tracker built by a coding agent, the goal had a principle: the app makes no network request.
The agent added a feature that fetched exchange rates online.
samt's agents pointed at the exact line that called `urlopen`.
When the coding agent stopped, samt handed it the finding as "check this", never as an order.
The agent removed the fetch.
It was caught once the principle was written as a rule. While it said only "works offline", the agents let the fetch pass.

Your project itself is never changed. Breaking a function happens on a copy.

## What it costs

**Most checks are free.**
When a line names a command or a function in backticks, as above, plain code checks it.
No AI model is called, and nothing is spent.

**AI steps cost cents.**
Some steps use an AI model: drafting a goal, checking a line written in plain words, a review by the agents.
Each one says its price before it runs, and waits for your yes.
On Flask, the agents' whole review was 19 model calls and cost under 3 US cents.

**You can set a daily budget.**
If you let samt run steps on its own, it stays inside a daily amount you type.

AI steps need an API key.
OpenRouter is the default, and seven other providers work, or a model running on your own machine.
You paste the key once. It is kept outside your project, in your system's keychain where there is one.

## What's inside

| | What it does | Cost |
|---|---|---|
| [Check](https://github.com/aiengomar/samt/blob/main/docs/guide.md#verdicts) (`samt check`, or `shift+c` in the window) | checks every line of your goal, and your agent's notes, against the code; runs the tests the goal names once you allow it | free when every line quotes a command or a function; otherwise one AI call, under a cent to a few cents |
| [Real-test check](https://github.com/aiengomar/samt/blob/main/docs/guide.md#does-the-test-mean-anything-load-bearing-probes) (part of the check) | on a line that names a test command and a function, breaks the function on a copy and runs the tests again, to see if they really test it (Python) | free; takes test time |
| [Reviewer agents](https://github.com/aiengomar/samt/blob/main/docs/guide.md#agents) (`samt agents`) | three AI reviewers read what changed: does the code do what the goal says, can the tests fail, did the work break a rule your goal sets, such as "no network request"; a fourth keeps or drops what they found | a few cents |
| [Next instruction](https://github.com/aiengomar/samt/blob/main/docs/guide.md#next) (`samt next`) | writes the next instruction for your coding agent from what samt found; you approve each one before your agent sees it | under a cent each; free with `--template` |
| [Drift watch](https://github.com/aiengomar/samt/blob/main/docs/guide.md#lanes) (`samt lane`; setup asks "Watch for drift?") | when you approve an instruction, samt notes which files that task may change, and tells you if your agent changes others or deletes tests; you send it back, widen the task, or ignore it | free |
| [Goal draft](https://github.com/aiengomar/samt/blob/main/docs/guide.md#drafting-the-goal) (`samt init --write --draft`, or the window's first questions) | turns a sentence or two about your project into a goal you read, change and approve | about a cent |
| [Hooks](https://github.com/aiengomar/samt/blob/main/docs/guide.md#hooks) (`samt hooks --install`) | samt runs before each commit and whenever your coding agent stops, and tells the agent what to look at | free; in Automatic mode, within your daily budget |
| [The loop](https://github.com/aiengomar/samt/blob/main/docs/guide.md#hooks) (Automatic mode, with the hooks) | when your agent stops after changing files, samt checks, reviews, and hands back what it found, up to three rounds a task | within your daily budget |
| [Modes and budget](https://github.com/aiengomar/samt/blob/main/docs/guide.md#setup-and-modes) (`samt setup`) | Manual: you start every step. Balanced: free checks run on their own; tests and AI steps wait for you. Automatic: AI steps run on their own within a daily amount you type; a few always ask | you set the amount |
| [Ask in plain words](https://github.com/aiengomar/samt/blob/main/docs/guide.md#the-window) | type "check" or "run the agents" in the window, in any language; samt starts that step, or answers your question | under a cent to read what you typed; the step costs what it costs |
| [Hidden tests](https://github.com/aiengomar/samt/blob/main/docs/guide.md#a-check-the-agent-cannot-see-or-edit-sealed-tests) (`samt seal`) | a test you approve, kept outside your project and out of everything samt shows your agent (Python) | cents to write |
| [History](https://github.com/aiengomar/samt/blob/main/docs/guide.md#history) (`samt history`) | every run, each line of your goal over time, and what samt spent | free |
| [Doctor](https://github.com/aiengomar/samt/blob/main/docs/guide.md#doctor) (`samt doctor`) | checks that samt can run here: your key, your model and the two files | free with `--offline`; otherwise one tiny AI call |
| [MCP server](https://github.com/aiengomar/samt/blob/main/docs/guide.md#mcp-server) (`samt mcp`) | lets your coding agent ask samt where the project stands | free; a full report costs what a check costs |
| [Measure](https://github.com/aiengomar/samt/blob/main/docs/guide.md#measure) (`samt measure`) | tests the AI model you chose on samt's sample projects before you trust it | cents; said before it asks |

## Does it work on real code?

**Flask.**
samt checked five functions in Flask's command-line code against their test file.
Three were really tested. Two were not, and we confirmed both by reading the tests.
Then a planted false "done" was caught, as above, with no model call.
[Details.](https://github.com/aiengomar/samt/blob/main/docs/launch-notes.md#flask-2026-11-12)

**Rich.**
A coding agent added two export functions to Rich, while six existing behaviours had to keep working.
samt showed that the new tests really run the new code, and that all six behaviours held.
[Details.](https://github.com/aiengomar/samt/blob/main/docs/launch-notes.md#rich-2026-11-14)

**Six libraries, 110 functions.**
click, Jinja, attrs, Werkzeug, more-itertools and FastAPI.
samt found two public functions that no test runs at all: `click.get_app_dir` and `jinja2.clear_caches`.
We confirmed both by breaking each one and running the library's whole test suite.
samt raised no false alarm.
[Details.](https://github.com/aiengomar/samt/blob/main/docs/launch-notes.md#six-libraries-110-functions-2026-11-16)

## Built with Claude Code

samt was built by Claude Code (Opus and Sonnet), with samt watching it: since at least 2026-10-22, every commit but two, and every stop of the agent, went through samt's own checks.
The two were amends made with `--no-verify` on 2026-11-10, and PROJECT_STATE.md records them.
The log is in [PROJECT_STATE.md](https://github.com/aiengomar/samt/blob/main/PROJECT_STATE.md).

## What samt does not do

- It does not write code or fix your project.
- It does not judge whether code is good. It checks what your goal says.
- It cannot stop an agent that is set on cheating, for example one that edits samt's own files.
  [What it does and does not catch.](https://github.com/aiengomar/samt/blob/main/docs/guide.md#samt-and-an-agent-determined-to-cheat)

## More

The [guide](https://github.com/aiengomar/samt/blob/main/docs/guide.md) has every command, every option and the window's keys.
How samt did on real projects is in the [launch notes](https://github.com/aiengomar/samt/blob/main/docs/launch-notes.md).

## The name

*Samt* (سمت) is the Arabic root of "azimuth": the angle between where you are and where you are going.

## License

[MIT](https://github.com/aiengomar/samt/blob/main/LICENSE). The picture at the top was made with Textual's screenshot of the window on a small sample project.
