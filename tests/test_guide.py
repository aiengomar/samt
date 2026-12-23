"""The guide: the first run on a folder not set up (the plan, item 1).

Four screens, each shown only while its fact is missing -- the welcome, the
key, the description, and one screen of what samt will do -- run by one body,
`cli.first_run_body`, which the window opens on and `samt init --write` and
`samt setup` run at a terminal. Driven here through a scripted `Talk` with
the config directory redirected (conftest), the draft's calls replayed from
scripted completions: no model is called.
"""

from __future__ import annotations

import asyncio
import math
import sys
from pathlib import Path

import pytest
from test_chat import ScriptedClient
from test_cli import use_client
from test_proposer import KEY_ENV
from typer.testing import CliRunner

import samt.cli
import samt.draft
import samt.ledger
import samt.views
import samt.measure
import samt.setup
from samt import baseline, keystore, notes, screen, sync, trust
from samt.cli import (
    EXIT_OK,
    GUIDE_CHOICE,
    NOT_NOW_HOME,
    SET_UP_ROW,
    Talk,
    first_run_body,
    gitignore_names,
    guide_facts,
    guide_steps,
    init_app,
    setup_app,
)
from samt.init import CHOSEN, chosen_runner
from samt.loader import FINAL_RESULT, PROJECT_STATE
from samt.models import TestPassesEvidence
from samt.proposer import MODEL_ENV
from samt.snapshot import SKIP_DIRS

runner = CliRunner()


class Scripted:
    """A `Talk` at a terminal whose answers are a list: every question pops
    the next one (a key's too); every line said is kept, and so is every
    question, in order, as `screens` cuts them at each new screen. In the
    window's form it keeps what the window would show beside the lines too:
    each screen's step mark and status row, and each field's example."""

    def __init__(self, answers: list[str], *, window: bool = False) -> None:
        self.answers = list(answers)
        self.lines: list[str] = []
        self.asked: list[str] = []
        self.window = window
        self.pages: list[int] = [0]
        self.hints: list[str] = []
        self.marks: list[str] = []
        self.statuses: list[str] = []
        self.examples: list[tuple[str, str]] = []
        self.flashed: list[str] = []
        self.went: list[str] = []

    def say(self, *objects: object, sep: str | None = " ", end: str | None = "\n", file=None, flush: bool = False) -> None:
        text = (" " if sep is None else sep).join(str(each) for each in objects) + ("\n" if end is None else end)
        self.lines.extend(text.rstrip("\n").split("\n") if text.strip("\n") or text == "\n" else [])

    def ask(self, prompt: str) -> str:
        *above, last = prompt.split("\n")
        self.lines.extend(above)
        self.lines.append(last)
        self.asked.append(last)
        if not self.answers:
            raise EOFError
        answer = self.answers.pop(0)
        if answer is None:
            raise screen.Cancelled
        return answer

    def pick(self, question: str, rows: tuple[str, ...], default: int, letters: tuple[str, ...] = ()) -> str:
        if letters:
            self.lines.extend(f"{'▸' if at == default else ' '} {letter}  {row}" for at, (letter, row) in enumerate(zip(letters, rows)))
        else:
            self.lines.extend(f"{'▸' if at == default else ' '} {row}" for at, row in enumerate(rows))
        return self.ask(question + " ")

    def page(self) -> None:
        self.pages.append(len(self.lines))

    def talk(self) -> Talk:
        return Talk(
            ask=self.ask,
            say=self.say,
            ask_secret=self.ask,
            tty=True,
            waiting=lambda: False,
            pick=self.pick if self.window else None,
            page=self.page if self.window else None,
            hint=self.hints.append if self.window else None,
            mark=self.marks.append if self.window else None,
            status=self.statuses.append if self.window else None,
            field=(lambda words, value: self.examples.append((words, value))) if self.window else None,
            note=self.flashed.append if self.window else None,
            progress=self.went.append if self.window else None,
        )

    def screens(self) -> list[list[str]]:
        cuts = [*self.pages, len(self.lines)]
        return [self.lines[a:b] for a, b in zip(cuts, cuts[1:]) if self.lines[a:b]]

    def screen_of(self, question: str) -> list[str]:
        """The screen whose title -- its first line -- is `question`."""
        return next(shown for shown in self.screens() if shown and shown[0] == question)


@pytest.fixture
def keyed(monkeypatch):
    monkeypatch.setenv(KEY_ENV, "sk-or-test-not-a-real-key")
    monkeypatch.delenv(MODEL_ENV, raising=False)
    monkeypatch.setattr(samt.measure, "AGENTS_MEASURED", {})


@pytest.fixture
def unkeyed(monkeypatch):
    monkeypatch.delenv(KEY_ENV, raising=False)
    monkeypatch.delenv(MODEL_ENV, raising=False)


@pytest.fixture
def no_git(monkeypatch):
    monkeypatch.setattr(samt.cli, "git_on_path", lambda: False)


def run(root: Path, answers: list[str], **kwargs) -> Scripted:
    scripted = Scripted(answers, window=kwargs.pop("window", False))
    with pytest.raises(samt.cli.typer.Exit) as ended:
        first_run_body(root, scripted.talk(), **kwargs)
    assert ended.value.exit_code == EXIT_OK
    return scripted


def flat(lines: list[str]) -> str:
    """Lines as one string, every run of whitespace one space: a phrase is
    found whatever the width broke it at."""
    return " ".join(" ".join(lines).split())


def own_goal(root: Path) -> None:
    (root / FINAL_RESULT).write_text(
        "# Goal\n\n## Phase 1 — Start\n- `app.py` exists\n\n## Phase 2 — More\n- `lib.py` exists\n",
        encoding="utf-8",
    )


# --- which screens appear ---------------------------------------------------------


def test_each_screen_appears_only_while_its_fact_is_missing(tmp_path: Path, unkeyed, keyed):
    facts = guide_facts(tmp_path)
    assert guide_steps(facts) == ("goal", "drift", "ready")
    own_goal(tmp_path)
    assert guide_steps(guide_facts(tmp_path)) == ("drift", "ready")


def test_without_a_key_the_key_screen_comes_first(tmp_path: Path, unkeyed):
    assert guide_steps(guide_facts(tmp_path)) == ("key", "goal", "drift", "ready")


def test_the_welcome_is_one_question_one_line_and_two_rows_and_its_status_counts_the_steps(tmp_path: Path, keyed):
    own_goal(tmp_path)
    scripted = run(tmp_path, ["n"], window=True, home=True)
    welcome = scripted.screens()[0]
    assert welcome[:4] == [samt.cli.WELCOME_TITLE, "", f"  {samt.cli.WELCOME}", ""]
    rows = [line for line in welcome if line[:2] in ("▸ ", "  ") and line[2:].split("  ", 1)[-1] in (SET_UP_ROW, NOT_NOW_HOME)]
    assert rows == [f"▸ y  {SET_UP_ROW}", f"  n  {NOT_NOW_HOME}"]
    assert scripted.statuses[0] == "2 steps · key found: OpenRouter's, in your environment · goal found"
    assert scripted.marks[0] == ""  # the header says `not set up`
    assert not (tmp_path / PROJECT_STATE).exists()


def test_the_welcomes_status_says_a_fact_already_here_and_never_asks_it():
    facts = samt.cli.GuideFacts(keyed=True, key_words="OpenRouter's, stored by samt setup", goal="own", phases=3, set_up=False)
    status = samt.cli.welcome_status
    assert status(facts, ("key", "goal", "ready")) == "3 steps, about three minutes"
    assert status(facts, ("goal", "ready")) == "2 steps · key found: OpenRouter's, stored by samt setup"
    assert status(facts, ("key", "ready")) == f"2 steps · your goal: {FINAL_RESULT}, 3 phases, kept as you wrote it"
    # Whose key and where, the goal beside it (found 2026-12-22: "key and
    # goal found" hid that the key was the project's own, in its .env).
    assert status(facts, ("ready",)) == "1 step · key found: OpenRouter's, stored by samt setup · goal found"


def test_not_now_writes_nothing(tmp_path: Path, keyed):
    run(tmp_path, ["n"], window=True, home=True)
    assert list(tmp_path.iterdir()) == []
    assert not trust.load(tmp_path)[0].set_up


def _one_question(shown: list[str], *, plain: bool = True, width: bool = True) -> None:
    """The question shape (the plan): the question as the
    screen's title at column 0, then -- with `plain` -- one plain line, up to
    two rows at 80 columns, before what answers it; every line within 80
    columns (but where `width` is off: a test folder's path, longer than any
    a person's) and free of the words a screen may not say."""
    assert shown[0] and not shown[0].startswith(" "), shown
    assert shown[1] == "", shown
    if plain:
        paragraph = shown[2 : shown.index("", 2)] if "" in shown[2:] else shown[2:]
        assert 1 <= len(paragraph) <= 2, shown
    for line in shown:
        assert not width or len(line) <= 80 or screen.overwide(line), line
        assert not screen.banned(line), line


def test_every_screen_is_one_question_fits_80_columns_and_says_no_internal_word(tmp_path: Path, unkeyed, no_git):
    # Welcome, the key screen (Escape), back to the welcome, not now.
    scripted = run(tmp_path, ["", None, "n"], window=True, home=True)
    for shown in scripted.screens():
        _one_question(shown)
    assert len(scripted.screens()) == 3
    key = scripted.screens()[1]
    assert key[0] == "Paste your OpenRouter key"
    assert flat(key[2:4]) == "No key yet? Make one at openrouter.ai/keys, or press Enter to go on without one."
    assert "step 1 of 4" in scripted.marks
    assert any(status.startswith("Nothing shows as you type · Enter stores it in ") for status in scripted.statuses)


def test_the_key_screens_plain_line_says_a_refusal_or_a_key_already_stored():
    from samt import providers

    openai = providers.PROVIDERS["openai"]
    router = providers.PROVIDERS[providers.DEFAULT]
    assert samt.cli.key_plain(openai, stored=None) == "No key yet? Make one in your OpenAI account, or press Enter to go on without one."
    assert samt.cli.key_plain(openai, stored=None, refused=True) == "OpenAI refused that key. Paste it again, or another."
    assert samt.cli.key_plain(router, stored="Windows Credential Manager") == "One is stored in Windows Credential Manager. Enter keeps it."


# --- the key ---------------------------------------------------------------------


def test_a_key_typed_is_stored_the_next_screen_opens_at_once_and_its_status_says_where(tmp_path: Path, unkeyed, no_git):
    own_goal(tmp_path)
    # Set up; the key; n at the last screen -- no screen waits after the key.
    scripted = run(tmp_path, ["", "sk-or-typed-in-the-guide", "", "n"], window=True, home=True)
    assert keystore.held().get(KEY_ENV) is not None
    assert scripted.screen_of(samt.cli.READY_QUESTION)
    # Said for a moment on the next screen's status row (`Talk.flash`).
    stored = next(said for said in scripted.flashed if said.startswith("Key stored in "))
    assert " · model " in stored and stored.endswith("the measured default")
    assert "Which model" not in "\n".join(scripted.lines)


# --- without a key (the plan, step 6) -------------------------------------


def a_python_project(root: Path) -> None:
    """A folder `init.detect_runner` finds `pytest` in: the scaffold
    keeps that runner line, so code can check it from the first minute."""
    (root / "pyproject.toml").write_text('[project]\nname = "notes"\nversion = "0.1.0"\n', encoding="utf-8")
    (root / "tests").mkdir()
    (root / "tests" / "test_notes.py").write_text("def test_notes():\n    pass\n", encoding="utf-8")


def test_an_empty_enter_with_no_key_goes_on_to_write_the_goal_yourself_and_stores_nothing(tmp_path: Path, unkeyed, no_git):
    # Set up; Enter on the key screen with nothing typed; the scaffold; drift; Ready.
    scripted = run(tmp_path, ["", "", "", "", ""], window=True, home=True)
    key = scripted.screen_of("Paste your OpenRouter key")
    _one_question(key)
    assert "or press Enter to go on without one." in flat(key)
    assert samt.cli.NO_KEY_KEYS in scripted.hints
    assert samt.cli.NO_KEY_KEYS == "enter store it, or go on without one  o enter another provider  esc back"
    # The goal screen's no-draft path, unchanged; the status row says it for a moment.
    _one_question(scripted.screen_of(samt.cli.YOURSELF_QUESTION), width=False)
    assert scripted.flashed[0] == "no key: the free checks work; drafting and the agents wait for one"
    assert keystore.held() == {}
    # The step marks count the key: four steps, as the welcome said.
    assert scripted.marks[1:5] == ["step 1 of 4", "step 2 of 4", "step 3 of 4", "step 4 of 4"]
    # Ready records the setup, and nothing paid: no destination, no bound key.
    consent = trust.load(tmp_path)[0]
    assert consent.set_up and consent.mode == samt.setup.GUIDE_MODE
    assert consent.destination is None and consent.key_digest is None
    assert samt.init.is_scaffold((tmp_path / FINAL_RESULT).read_text(encoding="utf-8"))


def test_with_no_key_the_budget_is_not_asked_even_where_a_price_is_listed(tmp_path: Path, unkeyed, no_git, priced):
    own_goal(tmp_path)
    assert guide_steps(guide_facts(tmp_path)) == ("key", "drift", "ready")
    scripted = run(tmp_path, ["", "", "", ""], window=True, home=True)
    titles = [shown[0] for shown in scripted.screens() if shown]
    assert not any(title.startswith("Let samt spend") for title in titles)
    assert scripted.marks[1:4] == ["step 1 of 3", "step 2 of 3", "step 3 of 3"]
    consent = trust.load(tmp_path)[0]
    assert consent.set_up and consent.mode == "balanced" and consent.destination is None


def test_a_key_typed_where_a_price_is_listed_adds_the_budget_after_the_key(tmp_path: Path, unkeyed, no_git, priced):
    own_goal(tmp_path)
    scripted = run(tmp_path, ["", "sk-or-typed-in-the-guide", "n", "", "n"], window=True, home=True)
    assert scripted.screen_of("Let samt spend up to $0.40 a day without asking?")
    assert scripted.marks[1:5] == ["step 1 of 3", "step 2 of 4", "step 3 of 4", "step 4 of 4"]


def test_with_a_key_stored_for_the_provider_an_empty_enter_keeps_it(tmp_path: Path, unkeyed, no_git, monkeypatch):
    # The shell names OpenRouter, which has no key; OpenAI's is stored.
    monkeypatch.setenv(samt.cli.providers.PROVIDER_ENV, "openrouter")
    keystore.write("OPENAI_API_KEY", "sk-stored-for-openai", store="file")
    own_goal(tmp_path)
    names = [facts.provider.name for facts in samt.cli.provider_rows()]
    # Set up; o, OpenAI; Enter keeps the key stored for it; n at Ready.
    scripted = run(tmp_path, ["", "o", str(names.index("openai") + 1), "", "", "n"], window=True, home=True)
    stored = scripted.screen_of("Paste your OpenAI key")
    assert "Enter keeps it." in flat(stored)
    assert samt.cli.KEY_KEYS in scripted.hints
    assert samt.cli.NO_KEY_SAID not in scripted.flashed
    assert scripted.screen_of(samt.cli.READY_QUESTION)


def test_the_key_screens_plain_line_fits_80_columns_for_every_provider():
    from samt import providers

    for provider in providers.PROVIDERS.values():
        for stored in (None, "Windows Credential Manager"):
            for refused in (False, True):
                lines = screen.wrap(samt.cli.key_plain(provider, stored=stored, refused=refused))
                assert 1 <= len(lines) <= 2, (provider.name, lines)
                assert all(len(line) <= 80 for line in lines), (provider.name, lines)


def test_at_a_terminal_setup_goes_on_without_a_key(tmp_path: Path, unkeyed, no_git):
    # `samt setup` on a folder not set up starts at the key screen; scripted
    # answers, never this shell's terminal.
    scripted = run(tmp_path, ["", "", "", ""], start="key")
    said = scripted.lines
    assert "Paste your OpenRouter key" in said
    assert f"  {samt.cli.NO_KEY_SAID}" in said
    assert samt.cli.YOURSELF_QUESTION in said
    assert keystore.held() == {}
    consent = trust.load(tmp_path)[0]
    assert consent.set_up and consent.destination is None


def test_after_a_keyless_setup_the_scaffold_is_checked_without_a_model_and_its_runner_line_runs(
    tmp_path: Path, unkeyed, no_git, monkeypatch
):
    from test_cli import _Untouchable

    a_python_project(tmp_path)
    run(tmp_path, ["", "", "", "", ""], window=True, home=True)
    assert "- `pytest` passes" in (tmp_path / FINAL_RESULT).read_text(encoding="utf-8")
    ran: list[tuple[str, ...]] = []

    def passes(argv, cwd, timeout, extra_env=None):
        ran.append(tuple(argv))
        return samt.cli.CommandRun(tuple(argv), exit_code=0)

    # Through the verifier module the CLI holds, not `samt.verifier`: a
    # boundary test in another file can evict and re-import that name, so in
    # some orders it is another copy (the module the runner reads its globals from).
    monkeypatch.setitem(samt.cli.verify.__globals__, "run_with_retry", passes)
    monkeypatch.setitem(samt.cli.verify.__globals__, "run_command", passes)
    monkeypatch.setattr(samt.cli, "run_with_retry", passes)
    monkeypatch.setattr(samt.cli, "run_command", passes)
    use_client(monkeypatch, _Untouchable())
    result = runner.invoke(samt.cli.app, [str(tmp_path), "--run-tests"])
    assert result.exit_code in (samt.cli.EXIT_OK, 1), result.stderr
    assert "calling" not in result.stderr and "no key" not in result.stderr
    assert ("pytest",) in ran
    assert "`pytest` passes" in result.stdout


def test_home_says_once_that_checks_needing_a_model_wait_for_a_key():
    facts = samt.views.Facts(inputs=None, report=None, guided=True, set_up=True, scaffold=True, keyed=False)
    words = samt.views.next_words(facts)
    assert samt.views.NO_KEY_YET in words
    assert samt.views.NO_KEY_YET == "No key yet: checks that need a model are off until you add one in Settings → Setup."
    assert words.index(samt.views.NO_KEY_YET) > next(at for at, line in enumerate(words) if line.startswith("  3  "))
    assert samt.views.NO_KEY_YET not in samt.views.next_words(samt.views.Facts(inputs=None, report=None, guided=True, keyed=True))


# --- the description --------------------------------------------------------------


def test_an_empty_description_writes_the_scaffold_and_the_next_status_says_so(tmp_path: Path, keyed, no_git):
    # Set up; an empty description (no test command asked); n.
    scripted = run(tmp_path, ["", "", "n"], window=True, home=True)
    assert samt.cli.TESTS_QUESTION not in "\n".join(scripted.lines)
    assert (tmp_path / FINAL_RESULT).is_file()
    assert sorted(path.name for path in tmp_path.iterdir()) == [FINAL_RESULT]
    assert samt.cli.SCAFFOLD_WRITTEN in scripted.flashed


def test_the_closed_list_is_valid_evidence_and_a_chosen_runner_makes_the_same_request_as_a_detected_one(tmp_path: Path, monkeypatch):
    from samt import draft

    for argv in CHOSEN:
        if argv is not None:
            TestPassesEvidence(type="test_passes", argv=argv)
    chosen = chosen_runner(CHOSEN[0])
    monkeypatch.setattr(draft, "detect_runner", lambda root: chosen)
    detected = draft.first_request(tmp_path, "some/model")
    assert draft.first_request(tmp_path, "some/model", chosen) == detected
    assert draft.RUNNER.split("{")[0] in detected["system"]


def test_the_description_screens_status_is_rule_5s_price_and_the_review_writes_the_goal(tmp_path: Path, monkeypatch, keyed, no_git):
    """The walkthrough of 2026-11-13: the description screen is the question
    and the field only -- no plain line, no example in the field -- and rule
    5's facts are its status row: the most a call costs, the model and the
    host, today's spend; the count of calls is said as Enter starts the draft."""
    from test_draft import drafted

    use_client(monkeypatch, ScriptedClient(drafted()))
    # Set up; the description; Python; the review's y; n at the last screen.
    scripted = run(tmp_path, ["", "a todo app", "", "y", "n"], window=True, home=True)
    assert "Drafted by" in (tmp_path / FINAL_RESULT).read_text(encoding="utf-8")
    goal = scripted.screen_of(samt.cli.DESCRIBE_QUESTION)
    _one_question(goal, plain=False)
    assert [line for line in goal if line.strip()] == [samt.cli.DESCRIBE_QUESTION, "> "]
    price = next(status for status in scripted.statuses if " at openrouter.ai · today " in status)
    assert price == "Priced by the provider · openai/gpt-6-luna at openrouter.ai · today $0.00"
    # In place of the four items, on this screen alone (screens rule 3).
    assert not any(line.lstrip().startswith(f"{label}:") for line in goal for label in screen.LABELS)
    assert scripted.examples == [] or all(words == "" for words, _ in scripted.examples)


def test_the_price_status_says_at_most_in_whole_cents_rounded_up():
    assert samt.cli.at_most_words(0.0004) == "at most 1 cent"
    assert samt.cli.at_most_words(0.01) == "at most 1 cent"
    assert samt.cli.at_most_words(0.0101) == "at most 2 cents"
    assert samt.cli.at_most_words(1.234) == "at most $1.24"


def test_a_folder_with_code_is_asked_what_it_should_do_when_it_is_finished(tmp_path: Path, keyed, no_git):
    (tmp_path / "app.py").write_text("def main():\n    pass\n", encoding="utf-8")
    scripted = run(tmp_path, ["", "", "n"], window=True, home=True)
    assert scripted.screen_of(samt.cli.FINISHED_QUESTION)
    assert all(words == "" for words, _ in scripted.examples)


def test_with_no_model_the_description_screen_offers_to_write_the_goal_yourself(tmp_path: Path, unkeyed, no_git, monkeypatch):
    monkeypatch.setattr(samt.cli, "has_key", lambda: True)
    monkeypatch.setattr(samt.cli, "resolution", lambda *a, **k: samt.cli.Resolution(samt.cli.UNNAMED, "unnamed", "none"))
    # The welcome; the model screen, where Enter chooses none; then the
    # description screen, which cannot draft without a model.
    scripted = run(tmp_path, ["", "", "", "n"], window=True, home=True)
    assert scripted.screen_of("Which model on OpenRouter?")
    shown = scripted.screen_of(samt.cli.YOURSELF_QUESTION)
    _one_question(shown, width=False)
    assert any(line.endswith(samt.cli.YOURSELF_ROWS[0]) for line in shown)
    assert (tmp_path / FINAL_RESULT).is_file()


@pytest.mark.parametrize(
    ("description", "answers", "command"),
    [
        ("a Python CLI that keeps notes", [], "uv run pytest"),
        ("a small Rust tool", [], "cargo test"),
        ("a todo app", [""], "uv run pytest"),
        ("a todo app", ["5"], None),
    ],
)
def test_the_language_is_asked_after_the_description_unless_it_names_one(
    tmp_path: Path, monkeypatch, keyed, no_git, description, answers, command
):
    """The walkthrough of 2026-11-13: a new user knows the language, not the
    test command. Asked after the description, one question -- `Which
    language?` -- whose rows are languages, and the command picked from the
    one taken; not asked at all when the description names it. The command
    is the one the draft is told, so its model has the language; `Not sure`
    tells it none."""
    from test_draft import drafted

    client = ScriptedClient(drafted())
    use_client(monkeypatch, client)
    # Set up; the description; the language, when asked; the review's no; then the end.
    scripted = run(tmp_path, ["", description, *answers, "n"], window=True, home=True)
    screens = scripted.screens()
    goal_at = next(at for at, shown in enumerate(screens) if shown[0] == samt.cli.DESCRIBE_QUESTION)
    asked = [at for at, shown in enumerate(screens) if shown[0] == samt.cli.TESTS_QUESTION]
    assert len(asked) == (1 if answers else 0)
    if answers:
        tests = screens[asked[0]]
        assert goal_at < asked[0]
        _one_question(tests)
        assert tests[2] == f"  {samt.cli.TESTS_PLAIN}"
        rows = [line[2:] for line in tests if line[:2] in ("▸ ", "  ") and line[2:] in {words for words, _ in samt.cli.LANGUAGES}]
        assert rows == ["Python", "JavaScript or TypeScript", "Rust", "Go", "Not sure"]
        assert [line for line in tests if line.startswith("▸ ")] == ["▸ Python"]
        assert samt.cli.TESTS_STATUS in scripted.statuses
    [call] = client.calls
    system = call["messages"][0]["content"]
    if command is None:
        assert "This project's test command is" not in system
    else:
        assert f"This project's test command is {command} " in system


def test_a_choice_in_the_window_says_what_enter_does_and_at_a_terminal_prints_its_letters(tmp_path: Path, keyed):
    own_goal(tmp_path)
    window = run(tmp_path, ["n"], window=True, home=True)
    assert window.asked == [f"{samt.cli.PICK_ENTER} "]
    assert GUIDE_CHOICE not in "\n".join(window.lines)
    terminal = run(tmp_path, ["n"])
    assert terminal.asked == [f"{GUIDE_CHOICE} Enter is y: "]
    assert any(line.split() == ["y", SET_UP_ROW.split()[0], *SET_UP_ROW.split()[1:]] for line in terminal.lines)
    assert samt.cli.NOT_NOW_SAID in flat(terminal.lines)
    # Numbers are still read, and anything else is asked again.
    again = run(tmp_path, ["x", "2"])
    assert again.asked == [f"{GUIDE_CHOICE} Enter is y: "] * 2
    assert "y or n, or Enter for y" in flat(again.lines)
    assert samt.cli.NOT_NOW_SAID in flat(again.lines)


def test_the_description_is_priced_on_the_largest_first_call_any_test_command_makes(tmp_path: Path, monkeypatch):
    from samt import draft

    runners = tuple(chosen_runner(argv) for argv in CHOSEN)
    requests = draft.first_requests(tmp_path, "some/model", runners)
    assert requests == [draft.first_request(tmp_path, "some/model", each) for each in runners]
    assert len({samt.cli.request_tokens(each) for each in requests}) > 1


# --- the last screen --------------------------------------------------------------


def test_one_enter_does_it_all_and_the_first_commit_would_pass(tmp_path: Path, keyed, monkeypatch):
    calls: list[Path] = []

    def git_init(root):
        calls.append(root)
        (Path(root) / ".git").mkdir()
        return None

    own_goal(tmp_path)
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_app.py").write_text("def test_app():\n    pass\n", encoding="utf-8")
    (tmp_path / FINAL_RESULT).write_text(
        "# Goal\n\n## Phase 1 — Start\n- `uv run pytest tests/test_app.py` passes\n", encoding="utf-8"
    )
    monkeypatch.setattr(samt.cli, "git_on_path", lambda: True)
    monkeypatch.setattr(samt.cli, "git_init", git_init)
    scripted = run(tmp_path, ["", "", ""], window=True, home=True)
    shown = scripted.screen_of(samt.cli.READY_QUESTION)
    _one_question(shown, plain=False)
    ready = flat(shown)
    assert "git start a repository" in ready and ".gitignore ignore .venv/" in ready
    assert "RUNS YOUR TESTS: your goal's command, on each check" in ready
    assert "snapshot note the files as they are, to see what changes later" in ready
    assert f"drift {samt.setup.DRIFT_LINE}" in ready
    assert "mode" not in ready.split()  # the mode is no line here any more
    assert [line for line in shown if line.startswith("▸ ")] == ["▸ y  Yes, do all of it"]
    assert samt.cli.READY_STATUS in scripted.statuses
    doing = flat(scripted.screens()[-1])
    assert doing.startswith(samt.cli.DOING_TITLE)
    for done in ("✓ git started", "✓ .gitignore created", "✓ CLAUDE.md note added", "✓ hooks installed", "✓ tests on", "✓ drift watched", "✓ state PROJECT_STATE.md written", "✓ snapshot"):
        assert done in doing, done
    assert calls == [tmp_path]
    assert samt.cli.GIT_INIT == ("git", "init")
    assert ".venv/" in (tmp_path / ".gitignore").read_text(encoding="utf-8")
    assert "samt:agent" in (tmp_path / "CLAUDE.md").read_text(encoding="utf-8")
    consent = trust.load(tmp_path)[0]
    assert consent.set_up and consent.mode == "balanced" and consent.run_tests and consent.hooks
    assert baseline.exists(tmp_path)
    assert not sync.plan(tmp_path).changed


def test_the_ready_lines_say_each_case_in_the_plans_words():
    lines = lambda **facts: dict(samt.setup.ready_lines(samt.setup.ReadyFacts(**facts)))  # noqa: E731
    assert lines(pre_commit=True, agents=("Claude Code",))["hooks"] == "check on each commit and when Claude Code stops"
    assert lines(pre_commit=True)["hooks"] == "check on each commit"
    assert lines(agents=("Claude Code",))["hooks"] == "check when Claude Code stops"
    # With a budget the stop hook is the closed loop (item 4 of the plan).
    looped = "check on each commit; when Claude Code stops, check, run the agents, send back what they find"
    assert lines(pre_commit=True, agents=("Claude Code",), budget=0.40)["hooks"] == looped
    assert lines(agents=("Claude Code",), budget=0.40)["hooks"] == "when Claude Code stops, check, run the agents, send back what they find"
    assert lines(pre_commit=True, budget=0.40)["hooks"] == "check on each commit"
    assert lines(note="CLAUDE.md", note_agent="Claude Code")["CLAUDE.md"] == "add a note for Claude Code"
    assert lines(note_asked=True)["note"] == "asks which coding agent, as it runs"
    assert lines()["tests"] == "RUNS YOUR TESTS once your goal names a test command"
    assert lines(commands=("a", "b", "c"))["tests"] == "RUNS YOUR TESTS: your goal's 3 commands, on each check"
    assert "mode" not in lines() and "git" not in lines() and ".gitignore" not in lines()
    assert list(lines(git=True, gitignore=(".venv/",), note="CLAUDE.md")) == ["git", ".gitignore", "CLAUDE.md", "hooks", "tests", "state", "snapshot"]


def test_without_git_on_path_the_git_line_is_absent_and_the_rest_runs(tmp_path: Path, keyed, no_git):
    own_goal(tmp_path)
    (tmp_path / ".gitignore").write_text("mine\n", encoding="utf-8")
    scripted = run(tmp_path, ["", "", ""], window=True, home=True)
    ready = "\n".join(scripted.screen_of(samt.cli.READY_QUESTION))
    assert "start a repository" not in ready and "ignore" not in ready
    assert (tmp_path / ".gitignore").read_text(encoding="utf-8") == "mine\n"
    assert trust.load(tmp_path)[0].set_up


def test_n_writes_nothing_and_c_asks_line_by_line(tmp_path: Path, keyed, no_git):
    own_goal(tmp_path)
    run(tmp_path, ["", "", "n"], window=True, home=True)
    assert sorted(path.name for path in tmp_path.iterdir()) == [FINAL_RESULT]
    # c: no to the note, then today's mode question (Enter keeps balanced), the
    # tests (Enter keeps yes), the timeout, the hooks; no state file; no
    # snapshot. The drift question is not asked again: the drift screen
    # answered it (found 2026-12-22, asked twice in one `samt init`).
    scripted = run(tmp_path, ["", "", "c", "n", "", "", "", "", "n", "n"], window=True, home=True)
    assert "Mode? Enter keeps balanced; or manual, balanced or automatic: " in scripted.asked
    assert "Watch for drift? Enter is yes [Y/n] " not in scripted.asked
    assert trust.load(tmp_path)[0].set_up and trust.load(tmp_path)[0].lanes is True
    assert not (tmp_path / PROJECT_STATE).exists()


def test_line_by_line_keeps_the_drift_screens_no(tmp_path: Path, keyed, no_git):
    # n at the drift screen, then c at Ready: the line-by-line setup takes
    # that n as given and records it, asking nothing about drift.
    own_goal(tmp_path)
    scripted = run(tmp_path, ["", "n", "c", "n", "", "", "", "", "n", "n"], window=True, home=True)
    assert not any("drift" in asked.lower() for asked in scripted.asked)
    assert trust.load(tmp_path)[0].set_up and trust.load(tmp_path)[0].lanes is False


def test_quitting_after_the_review_starts_again_at_the_last_screen(tmp_path: Path, monkeypatch, keyed, no_git):
    from test_draft import drafted

    use_client(monkeypatch, ScriptedClient(drafted()))
    # Set up, the description, the runner, the review's y; then end of input.
    run(tmp_path, ["", "a todo app", "", "y"], window=True, home=True)
    scripted = run(tmp_path, ["", "", "n"], window=True, home=True)
    assert [mark for mark in scripted.marks if mark] == ["step 1 of 2", "step 2 of 2"]
    assert scripted.screen_of(samt.cli.READY_QUESTION)


def test_gitignore_names_come_from_the_skipped_directories(tmp_path: Path):
    (tmp_path / "node_modules").mkdir()
    names = gitignore_names(tmp_path, ("uv run pytest", "cargo test"))
    assert names == ("node_modules/", ".venv/", "__pycache__/", ".pytest_cache/", "target/")
    for words in samt.cli.GITIGNORE_FOR.values():
        assert set(words) <= SKIP_DIRS


# --- at a terminal ---------------------------------------------------------------


def test_init_write_at_a_terminal_shows_the_same_screens_and_closes_with_the_first_message(tmp_path: Path, keyed, no_git, monkeypatch):
    monkeypatch.setattr(samt.setup, "interactive", lambda: True)
    own_goal(tmp_path)
    result = runner.invoke(init_app, [str(tmp_path), "--write"], input="\n\n\n")
    assert result.exit_code == EXIT_OK, result.stderr
    out = result.output
    assert out.index(samt.cli.WELCOME_TITLE) < out.index(samt.cli.READY_QUESTION) < out.index("Next")
    assert notes.FIRST_MESSAGE in out
    assert "2 steps · key found: OpenRouter's, in your environment · goal found" in out  # the status row, a line at a terminal
    assert out.index(samt.cli.DRIFT_QUESTION) < out.index(samt.cli.READY_QUESTION)
    assert "Run samt check to see where it stands" in out
    assert trust.load(tmp_path)[0].set_up


def test_the_terminal_guide_prints_the_window_s_screens_in_the_same_order(tmp_path: Path, keyed, no_git, monkeypatch):
    from test_draft import drafted

    (tmp_path / "w").mkdir()
    (tmp_path / "t").mkdir()
    use_client(monkeypatch, ScriptedClient(drafted()))
    window = run(tmp_path / "w", ["", "a todo app", "", "y", "", "n"], window=True, home=True)
    use_client(monkeypatch, ScriptedClient(drafted()))
    terminal = run(tmp_path / "t", ["", "a todo app", "", "y", "", "n"])
    titles = [shown[0] for shown in window.screens() if shown[0]]  # the review opens on its draft
    said = terminal.lines
    at = [said.index(title) for title in titles if title in said]
    assert len(at) == len(titles) and at == sorted(at), titles
    # The terminal says the step mark and the status where the window has a header and a row.
    assert samt.cli.DRIFT_QUESTION in titles
    assert "step 1 of 3" in said and any(line.startswith("  Priced by the provider · openai/gpt-6-luna") for line in said)
    # Each of the draft's calls has its line at a terminal, the first's too.
    assert any(line.startswith("samt: calling openai/gpt-6-luna: call 1 of at most") for line in said)


def test_setup_on_a_folder_not_set_up_starts_at_the_key_screen(tmp_path: Path, unkeyed, no_git, monkeypatch):
    monkeypatch.setattr(samt.setup, "interactive", lambda: True)
    own_goal(tmp_path)
    result = runner.invoke(setup_app, [str(tmp_path)], input="")
    assert result.exit_code == EXIT_OK, result.stderr
    assert samt.cli.WELCOME_TITLE not in result.output
    assert "Paste your OpenRouter key" in result.output


# --- in the window ---------------------------------------------------------------

SHOTS = __import__("os").environ.get("SAMT_GUIDE_SHOTS")
"""A folder to write every screen of the walk into, as the terminal shows it,
for a person to read; unset in the suite, where nothing is written."""


async def _shot(app, name: str, size: tuple[int, int]) -> None:
    if not SHOTS:
        return
    from test_watch import frame

    width, height = size
    rows = [row.rstrip() for row in frame(app)[0].split("\n")][:height]
    Path(SHOTS).mkdir(parents=True, exist_ok=True)
    (Path(SHOTS) / f"{width}x{height}-{name}.txt").write_text("\n".join(rows) + "\n", encoding="utf-8")


async def _enter(pilot) -> None:
    """Enter, once the question has been on screen past `QUESTION_SETTLE`:
    an Enter typed before it is drawn is no answer to it."""
    import asyncio

    import samt.watch

    await asyncio.sleep(samt.watch.QUESTION_SETTLE + 0.05)
    await pilot.press("enter")


async def _type(pilot, text: str) -> None:
    names = {"-": "minus", " ": "space", ".": "full_stop", "/": "slash"}
    for character in text:
        await pilot.press(names.get(character, character))


@pytest.mark.anyio
@pytest.mark.parametrize("size", [(80, 24), (120, 40)])
async def test_the_window_walks_a_new_folder_from_the_welcome_to_home(tmp_path: Path, monkeypatch, unkeyed, size):
    from test_draft import drafted
    from test_watch import make_app, reached, settle

    import samt.watch

    def git_init(root):
        (Path(root) / ".git").mkdir()
        return None

    monkeypatch.setattr(samt.cli, "git_on_path", lambda: True)
    monkeypatch.setattr(samt.cli, "git_init", git_init)
    use_client(monkeypatch, ScriptedClient(drafted()))
    app, _, _ = make_app(tmp_path, saved=False, consent=trust.DEFAULT, guide=True)

    def asking(words: str):
        def holds() -> bool:
            talked = app.session.talks.get("guide")
            return (
                talked is not None
                and app.session.waiting is talked
                and any(words in line for line in talked.shown())
                and isinstance(app.focused, samt.watch.AnswerField)
            )

        return holds

    import threading

    writing = threading.Event()
    real_write = samt.cli.write_sync

    def slow_write(planned):
        writing.wait(10)  # the doing screen stays on screen to be read
        return real_write(planned)

    monkeypatch.setattr(samt.cli, "write_sync", slow_write)

    def guide_status() -> str:
        return str(app.query_one("#status", samt.watch.Static).content)

    async with app.run_test(size=size) as pilot:
        await reached(app, pilot, asking(samt.cli.WELCOME_TITLE))
        assert app.session.pane == "guide" and app.screen.has_class("-guide")
        hints = str(app.query_one("#hints", samt.watch.Static).content)
        assert hints == "↑↓ enter choose  ctrl+q quit"
        assert guide_status() == "4 steps, about four minutes"
        assert samt.watch.header_right(app.session) == [samt.watch.NOT_SET_UP]
        talked = app.session.talks["guide"]
        assert talked.choice_block() == [f"▸ y  {SET_UP_ROW}", f"  n  {NOT_NOW_HOME}"]
        await _shot(app, "1-welcome", size)
        await pilot.press("down")
        assert talked.chosen == 1
        await pilot.press("up")
        await _enter(pilot)
        await reached(app, pilot, asking("openrouter.ai/keys"))
        assert isinstance(app.focused, samt.watch.HiddenField)
        assert samt.watch.header_right(app.session) == ["step 1 of 4"]
        assert guide_status().startswith("Nothing shows as you type · Enter stores it in ")
        await _shot(app, "2-key", size)
        # o: another provider, a screen of its own; Escape is the key again.
        await _type(pilot, "o")
        await _enter(pilot)
        await reached(app, pilot, asking("Which provider?"))
        assert talked.choices[0].startswith("OpenRouter")
        await _shot(app, "2b-provider", size)
        await pilot.press("escape")
        await reached(app, pilot, asking("openrouter.ai/keys"))
        await _type(pilot, "sk-or-typed")
        await _enter(pilot)
        # No screen waits after the key: the description, its status saying where it went.
        await reached(app, pilot, asking(samt.cli.DESCRIBE_QUESTION))
        assert guide_status().startswith("Key stored in ") and "model openai/gpt-6-luna" in guide_status()
        # No example in the field, only its cursor (the walkthrough of 2026-11-13).
        assert app.focused.placeholder == ""
        # Said for a moment: after `SAID_SECONDS`, or at a key, the price.
        await reached(app, pilot, lambda: guide_status() == "Priced by the provider · openai/gpt-6-luna at openrouter.ai · today $0.00", timeout=10)
        assert samt.watch.header_right(app.session) == ["step 2 of 4"]
        await _shot(app, "3-describe", size)
        app.focused.value = "a todo app"
        await _enter(pilot)
        await reached(app, pilot, asking(samt.cli.TESTS_QUESTION))
        assert talked.asking.strip() == samt.cli.PICK_ENTER
        assert guide_status() == samt.cli.TESTS_STATUS
        await _shot(app, "3-tests", size)
        await _enter(pilot)
        await reached(app, pilot, asking("Write this to FINAL_RESULT.md?"))
        assert talked.letters == ("y", "c", "n") and talked.chosen == 2
        assert guide_status().startswith("Drafted with 1 model call")
        await _shot(app, "3b-review", size)
        # c: what should change, its own screen; Escape is the review again.
        await asyncio.sleep(samt.watch.QUESTION_SETTLE + 0.05)
        await pilot.press("c")
        await reached(app, pilot, asking("What should change?"))
        assert app.focused.placeholder == samt.draft.CHANGE_EXAMPLE
        await _shot(app, "3c-change", size)
        await pilot.press("escape")
        await reached(app, pilot, asking("Write this to FINAL_RESULT.md?"))
        await asyncio.sleep(samt.watch.QUESTION_SETTLE + 0.05)
        await pilot.press("y")
        # The drift screen: one key, the mark on yes.
        await reached(app, pilot, asking(samt.cli.DRIFT_QUESTION))
        assert talked.letters == samt.cli.DRIFT_LETTERS and talked.chosen == 0
        assert samt.watch.header_right(app.session) == ["step 3 of 4"]
        assert guide_status() == samt.cli.DRIFT_STATUS
        await _shot(app, "3d-drift", size)
        await asyncio.sleep(samt.watch.QUESTION_SETTLE + 0.05)
        await pilot.press("y")
        await reached(app, pilot, asking(samt.cli.READY_QUESTION))
        assert guide_status() == samt.cli.READY_STATUS
        await _shot(app, "4-ready", size)
        await _enter(pilot)
        await reached(app, pilot, lambda: any(line.startswith(samt.cli.DOING_TITLE) for line in talked.shown()) and "Setting up" in guide_status())
        await _shot(app, "4b-doing", size)
        writing.set()
        await settle(app, pilot, lambda: app.session.pane == "home" and app.session.inputs is not None)
        await _shot(app, "5-home", size)
        lines = samt.watch.home_lines(app.session)
        assert lines[:3] == [samt.views.SET_UP_DONE, "", "  1  Start Claude Code here: claude"]
        assert notes.FIRST_MESSAGE in " ".join(lines)
        assert "Goal" not in lines and not any(line.startswith("Mode") for line in lines)
        # What setup changed is said first, for a moment; then what the guide set up.
        await reached(app, pilot, lambda: "Set up: balanced, your tests run, hooks installed" in samt.watch.status(app.session)[0], timeout=10)
        hints = str(app.query_one("#hints", samt.watch.Static).content)
        assert "ctrl+c copy the message" in hints and "ctrl+q quit" in hints
        copied: list[str] = []
        monkeypatch.setattr(app, "copy_to_clipboard", copied.append)
        await pilot.press("ctrl+c")
        assert copied == [notes.FIRST_MESSAGE]
        assert app.session.said == "copied 64 characters"
    assert (tmp_path / ".git").is_dir()
    # The scripted draft quotes no test command and nothing here is skipped:
    # no `.gitignore` line, so none written (the terminal walk writes one).
    assert not (tmp_path / ".gitignore").exists()
    assert "samt:agent" in (tmp_path / "CLAUDE.md").read_text(encoding="utf-8")
    consent = trust.load(tmp_path)[0]
    assert consent.set_up and consent.mode == "balanced" and consent.run_tests and consent.hooks
    assert consent.lanes is True
    assert baseline.exists(tmp_path)
    assert not sync.plan(tmp_path).changed


@pytest.mark.anyio
async def test_not_now_in_the_window_opens_home_with_set_up_this_folder_first(tmp_path: Path, monkeypatch, keyed):
    from test_watch import make_app, reached, settle

    import samt.watch
    from samt.views import SET_UP_FOLDER_WORDS

    app, _, _ = make_app(tmp_path, saved=False, consent=trust.DEFAULT, guide=True)
    async with app.run_test(size=(80, 24)) as pilot:
        await reached(app, pilot, lambda: app.session.waiting is not None and app.session.waiting.choices != ())
        await pilot.press("down")
        await _enter(pilot)
        await settle(app, pilot, lambda: app.session.pane == "home" and app.session.looked_at is not None)
        rows = [item.todo for item in app.query_one("#todo").children if isinstance(item, samt.watch.TodoItem)]
        assert rows[0].words == SET_UP_FOLDER_WORDS and rows[0].runs == "guide"
        if SHOTS:
            await _shot(app, "1b-not-now-home", (80, 24))
    assert list(tmp_path.iterdir()) == []


@pytest.mark.anyio
async def test_in_the_window_an_empty_enter_on_the_key_screen_goes_on_without_a_key_to_home(tmp_path: Path, monkeypatch, unkeyed, no_git):
    """the plan, step 6, at 80 by 24: the key screen says the way
    forward, an empty Enter opens *Write the goal yourself?* with the status
    row's words, nothing is stored, and Home says once what waits for a key."""
    from test_watch import make_app, reached, settle

    import samt.watch

    app, _, _ = make_app(tmp_path, saved=False, consent=trust.DEFAULT, guide=True)

    def asking(words: str):
        def holds() -> bool:
            talked = app.session.talks.get("guide")
            return talked is not None and app.session.waiting is talked and any(words in line for line in talked.shown())

        return holds

    def guide_status() -> str:
        return str(app.query_one("#status", samt.watch.Static).content)

    async with app.run_test(size=(80, 24)) as pilot:
        await reached(app, pilot, asking(samt.cli.WELCOME_TITLE))
        await _enter(pilot)
        await reached(app, pilot, asking("openrouter.ai/keys"))
        assert isinstance(app.focused, samt.watch.HiddenField)
        assert "go on without one" in flat(app.session.talks["guide"].shown())
        await _enter(pilot)
        await reached(app, pilot, asking(samt.cli.YOURSELF_QUESTION))
        await reached(app, pilot, lambda: guide_status() == samt.cli.NO_KEY_SAID, timeout=10)
        assert samt.watch.header_right(app.session) == ["step 2 of 4"]
        assert keystore.held() == {}
        await _enter(pilot)
        await reached(app, pilot, asking(samt.cli.DRIFT_QUESTION))
        await _enter(pilot)
        await reached(app, pilot, asking(samt.cli.READY_QUESTION))
        await _enter(pilot)
        await settle(app, pilot, lambda: app.session.pane == "home" and app.session.inputs is not None)
        lines = samt.watch.home_lines(app.session)
        assert lines[0] == samt.views.SET_UP_DONE
        assert lines.count(samt.views.NO_KEY_YET) == 1
    consent = trust.load(tmp_path)[0]
    assert consent.set_up and consent.destination is None
    assert keystore.held() == {}


@pytest.mark.anyio
async def test_setup_on_the_settings_tab_has_the_pane(tmp_path: Path, monkeypatch, keyed):
    """Item 5b: the Setup tab's conversation, the longest in the window, gets
    the whole pane, its rows hidden, its question on screen at 80 by 24."""
    from test_watch import make_app, reached

    import samt.watch

    own_goal(tmp_path)
    app, _, _ = make_app(tmp_path, saved=False, consent=trust.DEFAULT)
    async with app.run_test(size=(80, 24)) as pilot:
        await pilot.press("o")
        await reached(app, pilot, lambda: app.session.screen == "setup")
        app.query_one("#setup-rows").focus()
        await _enter(pilot)
        await reached(app, pilot, lambda: app.session.waiting is not None and isinstance(app.focused, samt.watch.AnswerField))
        assert app.query_one("#pane-settings").has_class("-talking")
        assert not app.query_one("#setup-rows").display or not samt.watch._displayed(app.query_one("#setup-rows"))
        assert samt.watch._displayed(app.focused)
        await _shot(app, "settings-setup", (80, 24))


@pytest.mark.anyio
async def test_the_window_asks_the_models_question_offers_a_refused_draft_and_writes_on_the_mark_moved(
    tmp_path: Path, monkeypatch, keyed, no_git
):
    """Screens G3q, G3d and G3r's mark (the plan): the
    model's question is the screen's title; a draft of guards alone is
    refused with what to do next as a choice; Enter at the review's default
    writes nothing, and the mark moved to *Write it* and Enter is a yes."""
    from test_draft import drafted, question
    from test_watch import make_app, reached

    import samt.watch

    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "app.py").write_text("class Store:\n    pass\n", encoding="utf-8")
    guards = drafted({"title": "Old", "criteria": [{"outcome": "the app has a store", "anchor": {"kind": "file_exists", "path": "src/app.py"}}]})
    fresh = drafted({"title": "New", "criteria": [{"outcome": "notes are kept", "anchor": {"kind": "file_exists", "path": "src/notes.py"}}]})
    use_client(monkeypatch, ScriptedClient(question("Which currencies must an expense support?"), guards, fresh))
    app, _, _ = make_app(tmp_path, saved=False, consent=trust.DEFAULT, guide=True)

    def asking(words: str):
        def holds() -> bool:
            talked = app.session.talks.get("guide")
            return (
                talked is not None
                and app.session.waiting is talked
                and any(words in line for line in talked.shown())
                and isinstance(app.focused, samt.watch.AnswerField)
            )

        return holds

    def guide_status() -> str:
        return str(app.query_one("#status", samt.watch.Static).content)

    size = (80, 24)
    async with app.run_test(size=size) as pilot:
        await reached(app, pilot, asking(samt.cli.WELCOME_TITLE))
        await _enter(pilot)
        # A folder with code: what it should do when it is finished.
        await reached(app, pilot, asking(samt.cli.FINISHED_QUESTION))
        assert app.focused.placeholder == ""
        await _shot(app, "3-describe-code", size)
        app.focused.value = "an expense tracker"
        await _enter(pilot)
        await reached(app, pilot, asking(samt.cli.TESTS_QUESTION))
        await _enter(pilot)
        await reached(app, pilot, asking("Which currencies must an expense support?"))
        talked = app.session.talks["guide"]
        assert talked.shown()[1] == "Which currencies must an expense support?"  # the title, as written
        assert guide_status() == "Drafting your goal · question 1 of up to 3"
        assert not any(line.startswith("samt asks:") for line in talked.shown())
        await _shot(app, "3q-question", size)
        app.focused.value = "euros only"
        await _enter(pilot)
        await reached(app, pilot, asking(samt.draft.REFUSED_TITLES[samt.draft.ALL_GUARDS]))
        assert talked.letters == ("c", "n") and talked.chosen == 0
        await _shot(app, "3d-refused", size)
        await asyncio.sleep(samt.watch.QUESTION_SETTLE + 0.05)
        await pilot.press("c")
        await reached(app, pilot, asking(samt.draft.STILL_TO_BUILD))
        app.focused.value = "a notes file"
        await _enter(pilot)
        await reached(app, pilot, asking(samt.draft.REVIEW_QUESTION))
        # Enter at the default is no: nothing written, and the description again.
        await _enter(pilot)
        await reached(app, pilot, asking(samt.cli.FINISHED_QUESTION))
        assert not (tmp_path / FINAL_RESULT).exists()
        assert guide_status() == samt.cli.NOT_WRITTEN
    assert not (tmp_path / FINAL_RESULT).exists()


@pytest.mark.anyio
async def test_at_the_review_the_mark_moved_to_write_it_and_enter_writes(tmp_path: Path, monkeypatch, keyed, no_git):
    from test_draft import drafted
    from test_watch import make_app, reached

    import samt.watch

    use_client(monkeypatch, ScriptedClient(drafted()))
    app, _, _ = make_app(tmp_path, saved=False, consent=trust.DEFAULT, guide=True)

    def waits(words: str):
        return lambda: app.session.waiting is not None and any(words in line for line in app.session.waiting.shown())

    async with app.run_test(size=(80, 24)) as pilot:
        await reached(app, pilot, waits(samt.cli.WELCOME_TITLE))
        await _enter(pilot)
        await reached(app, pilot, waits(samt.cli.DESCRIBE_QUESTION))
        app.focused.value = "a todo app"
        await _enter(pilot)
        await reached(app, pilot, waits(samt.cli.TESTS_QUESTION))
        await _enter(pilot)
        await reached(app, pilot, waits(samt.draft.REVIEW_QUESTION))
        await asyncio.sleep(samt.watch.QUESTION_SETTLE + 0.05)
        await pilot.press("up", "up")
        assert app.session.waiting.chosen == 0
        await pilot.press("enter")
        await reached(app, pilot, waits(samt.cli.DRIFT_QUESTION))
    assert (tmp_path / FINAL_RESULT).exists()


def test_after_the_description_the_drafts_progress_is_said_at_once_and_each_call_counted(tmp_path: Path, monkeypatch, keyed, no_git):
    """The walkthrough of 2026-11-13: after Enter on an answer nothing showed
    that samt was working. The draft says where it is at once -- reading
    the files, then call 1 of up to N before the first is sent -- and each
    later call with its price, on the status row (`Talk.went`)."""
    from test_draft import drafted, question

    use_client(monkeypatch, ScriptedClient(question("Which currencies?"), drafted()))
    # Set up; the description; Python; the model's question answered; the review's n; the end.
    scripted = run(tmp_path, ["", "a todo app", "", "euros", "n", "n"], window=True, home=True)
    most = samt.draft.MAX_CALLS
    assert scripted.went[:2] == [f"{samt.cli.DRAFTING} · reading the files", f"{samt.cli.DRAFTING} · call 1 of up to {most}"]
    second = scripted.went[2]
    assert second.startswith(f"{samt.cli.DRAFTING} · calling openai/gpt-6-luna: call 2 of at most {most}; ")


# --- the budget, asked once ----------------------------------------------------


@pytest.fixture
def priced(monkeypatch):
    """OpenRouter lists a price for the model, and the suggested figure is
    $0.40 (its arithmetic is pinned on its own below)."""
    monkeypatch.setattr(samt.cli, "listed_price", lambda model, provider, client=None: trust.Price(input_per_million=0.1, output_per_million=0.4))
    monkeypatch.setattr(samt.cli, "suggested_budget", lambda root: 0.40)


def test_with_a_priced_destination_the_budget_is_asked_before_ready_and_enter_grants_nothing(tmp_path: Path, keyed, no_git, priced):
    own_goal(tmp_path)
    assert guide_steps(guide_facts(tmp_path)) == ("budget", "drift", "ready")
    scripted = run(tmp_path, ["", "", "", ""], window=True, home=True)
    shown = scripted.screen_of("Let samt spend up to $0.40 a day without asking?")
    assert shown[:4] == [
        "Let samt spend up to $0.40 a day without asking?",
        "",
        "  Within it, checks and the agents run when needed; past it, samt asks.",
        "",
    ]
    assert [line for line in shown if line[1:3] in ("  ", " y", " o", " n") and line[:1] in "▸ "][-3:] == [
        "  y  Yes, up to $0.40 a day",
        "  o  Another amount",
        "▸ n  No, ask me each time",
    ]
    assert "$0.40: about 20 rounds of a check and the agents, typically · each call recorded" in scripted.statuses
    assert [mark for mark in scripted.marks if mark][:3] == ["step 1 of 3", "step 2 of 3", "step 3 of 3"]
    # Enter alone at the budget screen: no budget, Balanced as before, and the
    # ready screen is today's.
    assert samt.cli.READY_STATUS in scripted.statuses
    assert "budget" not in flat(scripted.screen_of(samt.cli.READY_QUESTION)).split()
    consent = trust.load(tmp_path)[0]
    assert consent.mode == "balanced" and consent.daily_limit_usd is None


def test_y_records_automatic_with_the_suggested_figure_and_ready_says_it(tmp_path: Path, keyed, no_git, priced):
    own_goal(tmp_path)
    scripted = run(tmp_path, ["", "y", "", ""], window=True, home=True)
    ready = flat(scripted.screen_of(samt.cli.READY_QUESTION))
    assert "budget up to $0.40 a day without asking; past it, samt asks" in ready
    assert ready.index("tests") < ready.index("budget") < ready.index("state")
    assert "Spends up to $0.40 a day on its own; past it, asks" in scripted.statuses
    assert "✓ budget up to $0.40 a day" in flat(scripted.screens()[-1])
    consent = trust.load(tmp_path)[0]
    assert consent.mode == "automatic" and consent.daily_limit_usd == 0.40 and consent.destination is not None


def test_o_reads_another_amount_and_refuses_zero_and_words(tmp_path: Path, keyed, no_git, priced):
    own_goal(tmp_path)
    scripted = run(tmp_path, ["", "o", "0", "words", "$0.25", "", ""], window=True, home=True)
    amount = scripted.screen_of(samt.cli.AMOUNT_QUESTION)
    assert amount[:3] == [samt.cli.AMOUNT_QUESTION, "", "  Every call is still priced, recorded and shown."]
    assert ("", "$0.40") in scripted.examples
    assert samt.cli.AMOUNT_STATUS in scripted.statuses
    assert flat(scripted.lines).count("an amount in dollars above zero, like 0.25") == 2
    consent = trust.load(tmp_path)[0]
    assert consent.mode == "automatic" and consent.daily_limit_usd == 0.25


def test_escape_at_another_amount_goes_back_to_the_budget(tmp_path: Path, keyed, no_git, priced):
    own_goal(tmp_path)
    scripted = run(tmp_path, ["", "o", None, "n", "n"], window=True, home=True)
    titles = [shown[0] for shown in scripted.screens() if shown]
    at = titles.index(samt.cli.AMOUNT_QUESTION)
    assert titles[at + 1] == "Let samt spend up to $0.40 a day without asking?"
    assert trust.load(tmp_path)[0].set_at is None  # `n` at Ready: nothing recorded


def test_without_a_listed_price_there_is_no_budget_screen(tmp_path: Path, keyed):
    own_goal(tmp_path)
    assert guide_steps(guide_facts(tmp_path)) == ("drift", "ready")  # offline: no list read, no price


def at_price(monkeypatch, input_per_million: float, output_per_million: float) -> None:
    monkeypatch.setattr(
        samt.cli, "listed_price", lambda model, provider, client=None: trust.Price(input_per_million=input_per_million, output_per_million=output_per_million)
    )


def test_the_suggested_figure_is_a_day_of_typical_rounds_rounded_up_to_ten_cents_between_the_floor_and_the_ceiling(
    tmp_path: Path, keyed, monkeypatch
):
    # The walkthrough: $1.70 a day, from every call at its cap. Now what a
    # round typically costs, twenty times, never under $0.10 or over $0.50.
    own_goal(tmp_path)
    at_price(monkeypatch, 0.1, 0.4)
    assert samt.cli.suggested_budget(tmp_path) == samt.cli.BUDGET_FLOOR == 0.10
    at_price(monkeypatch, 10.0, 40.0)
    assert samt.cli.suggested_budget(tmp_path) == samt.cli.BUDGET_CEILING == 0.50
    # A price between: twenty typical rounds, rounded up to the next ten cents.
    at_price(monkeypatch, 0.4, 1.6)
    middle = samt.cli.suggested_budget(tmp_path)
    assert 0.10 < middle < 0.50 and round(middle * 10, 6) == round(middle * 10)
    monkeypatch.setattr(samt.cli, "listed_price", lambda model, provider, client=None: None)
    assert samt.cli.suggested_budget(tmp_path) is None


def test_the_suggested_figure_counts_the_typical_round_never_the_most(tmp_path: Path, keyed, monkeypatch):
    own_goal(tmp_path)
    at_price(monkeypatch, 0.4, 1.6)
    model = samt.cli.resolution(None, tmp_path).model
    price = trust.Price(input_per_million=0.4, output_per_million=1.6)
    typical = samt.measure.agents_cost(
        price=price,
        specialists=samt.measure.Ceiling(1, 0, 0, (1,)),
        judge=samt.measure.Ceiling(1, 0, 0, (1,)),
        judge_price=price,
    )[0]
    goal = samt.cli.read_input(tmp_path / samt.cli.FINAL_RESULT)
    inputs = samt.cli.Inputs(
        phases=samt.cli.parse_final_result(goal),
        state=samt.cli.parse_project_state("\n".join(samt.cli.SKELETON)),
        principles=samt.cli.parse_principles(goal),
    )
    request = samt.cli.build_request(samt.cli.render(samt.cli.take(tmp_path)), inputs, model, run_tests=True)
    check = samt.ledger.dollars_for(samt.ledger.Usage(1, samt.cli.request_tokens(request), samt.measure.TYPICAL["plain"].tokens_out), price)
    expected = math.ceil(round(samt.cli.BUDGET_ROUNDS * (check + typical) * 10, 6)) / 10
    assert samt.cli.suggested_budget(tmp_path) == min(max(expected, 0.10), 0.50)


# --- the drift screen: setup's one question, asked in the guide too ---------------


def test_the_drift_screen_is_one_question_one_key_and_enter_is_yes(tmp_path: Path, keyed, no_git):
    own_goal(tmp_path)
    scripted = run(tmp_path, ["", "", ""], window=True, home=True)
    shown = scripted.screen_of(samt.cli.DRIFT_QUESTION)
    _one_question(shown)
    assert samt.cli.DRIFT_QUESTION == samt.setup.LANES_QUESTION == "Watch for drift?"
    assert [line for line in shown if line[:2] in ("▸ ", "  ") and line[2:4] in ("y ", "n ")] == [
        "▸ y  Yes, watch for drift",
        "  n  No",
    ]
    assert samt.cli.DRIFT_STATUS in scripted.statuses
    assert samt.cli.DRIFT_KEYS in scripted.hints
    # It comes right before Ready, and Ready says the line it adds.
    titles = [screen_[0] for screen_ in scripted.screens() if screen_]
    assert titles.index(samt.cli.DRIFT_QUESTION) + 1 == titles.index(samt.cli.READY_QUESTION)
    assert f"drift {samt.setup.DRIFT_LINE}" in flat(scripted.screen_of(samt.cli.READY_QUESTION))
    consent = trust.load(tmp_path)[0]
    assert consent.set_up and consent.lanes is True and consent.lane_limit is None


def test_n_at_the_drift_screen_records_lanes_off_and_ready_has_no_drift_line(tmp_path: Path, keyed, no_git):
    own_goal(tmp_path)
    scripted = run(tmp_path, ["", "n", ""], window=True, home=True)
    ready = flat(scripted.screen_of(samt.cli.READY_QUESTION))
    assert "drift" not in ready.split()
    assert "drift" not in flat(scripted.screens()[-1]).split()
    consent = trust.load(tmp_path)[0]
    assert consent.set_up and consent.lanes is False


def test_the_drift_answer_is_recorded_only_with_the_setup(tmp_path: Path, keyed, no_git):
    # Yes at the drift screen, then n at Ready: nothing at all is recorded.
    own_goal(tmp_path)
    run(tmp_path, ["", "y", "n"], window=True, home=True)
    consent = trust.load(tmp_path)[0]
    assert consent.set_at is None and consent.lanes is None


def test_escape_at_the_drift_screen_goes_back_and_keeps_the_answer_as_its_mark(tmp_path: Path, keyed, no_git, priced):
    own_goal(tmp_path)
    # Set up; Enter at the budget (no); n at drift; Escape at Ready -> drift
    # again, its mark now on n; Escape -> the budget; Enter; Enter keeps n; Ready.
    scripted = run(tmp_path, ["", "", "n", None, None, "", "", ""], window=True, home=True)
    titles = [shown[0] for shown in scripted.screens() if shown]
    drift = [at for at, title in enumerate(titles) if title == samt.cli.DRIFT_QUESTION]
    assert len(drift) == 3
    assert titles[drift[1] + 1].startswith("Let samt spend")
    again = scripted.screens()[drift[2]]
    assert "▸ n  No" in again and "  y  Yes, watch for drift" in again
    assert trust.load(tmp_path)[0].lanes is False


def test_with_a_budget_the_drift_answer_is_recorded_with_automatic(tmp_path: Path, keyed, no_git, priced):
    own_goal(tmp_path)
    run(tmp_path, ["", "y", "", ""], window=True, home=True)
    consent = trust.load(tmp_path)[0]
    assert consent.mode == "automatic" and consent.lanes is True


def test_at_a_terminal_the_drift_screen_prints_its_letters_and_one_key_answers(tmp_path: Path, keyed, no_git):
    own_goal(tmp_path)
    scripted = run(tmp_path, ["", "n", ""])
    said = scripted.lines
    at = said.index(samt.cli.DRIFT_QUESTION)
    assert any(line.strip().startswith("y") and "Yes, watch for drift" in line for line in said[at:])
    assert said.index(samt.cli.READY_QUESTION) > at
    assert trust.load(tmp_path)[0].lanes is False


def test_samt_setup_on_a_new_folder_asks_the_drift_question(tmp_path: Path, unkeyed, no_git, monkeypatch):
    # `samt setup` on a folder not set up runs the guide from the key screen
    # (`test_setup_on_a_folder_not_set_up_starts_at_the_key_screen`); scripted
    # answers, as a hidden field reads none from a runner: no key, the
    # scaffold, drift's n, Ready's Enter.
    said = run(tmp_path, ["", "", "n", ""], start="key").lines
    assert said.index("Paste your OpenRouter key") < said.index(samt.cli.DRIFT_QUESTION) < said.index(samt.cli.READY_QUESTION)
    consent = trust.load(tmp_path)[0]
    assert consent.set_up and consent.lanes is False


def test_init_write_on_a_new_folder_asks_the_drift_question_and_enter_turns_it_on(tmp_path: Path, keyed, no_git, monkeypatch):
    monkeypatch.setattr(samt.setup, "interactive", lambda: True)
    own_goal(tmp_path)
    result = runner.invoke(init_app, [str(tmp_path), "--write"], input="\n\n\n")
    assert result.exit_code == EXIT_OK, result.stderr
    assert samt.cli.DRIFT_QUESTION in result.output
    assert trust.load(tmp_path)[0].lanes is True



# --- a key in this folder's .env, and no model measured on its provider ------------
# Found 2026-12-22, a trial on a real project: the project's own GROQ_API_KEY
# in its .env picked Groq, the welcome said "key and goal found", nothing is
# measured on Groq, and the setup was recorded with no model, so `samt check`
# said the folder was not set up.

GROQ_IDS = ("llama-3.3-70b-versatile", "openai/gpt-oss-120b", "whisper-large-v3", "canopylabs/orpheus-v1-english")


@pytest.fixture
def groq_env(tmp_path: Path, monkeypatch):
    monkeypatch.delenv(KEY_ENV, raising=False)
    monkeypatch.delenv(MODEL_ENV, raising=False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    (tmp_path / ".env").write_text("GROQ_API_KEY=gsk-test-not-a-real-key\n", encoding="utf-8")
    listing = samt.measure.Listing(frozenset(GROQ_IDS))
    monkeypatch.setattr(samt.cli, "listing_once", lambda selection: (listing, ""))
    samt.cli.apply_env_file(tmp_path)
    yield tmp_path
    monkeypatch.delenv("GROQ_API_KEY", raising=False)


def test_a_dotenv_key_is_asked_about_and_the_model_is_asked_where_none_resolves(groq_env: Path, no_git):
    own_goal(groq_env)
    facts = guide_facts(groq_env)
    assert facts.env_key and not facts.modeled
    assert guide_steps(facts) == ("envkey", "model", "drift", "ready")
    assert samt.cli.welcome_status(facts, guide_steps(facts)) == "4 steps · key found: Groq's, in this folder's .env · goal found"


def test_yes_to_the_dotenv_key_then_a_model_from_the_list_is_recorded(groq_env: Path, no_git):
    own_goal(groq_env)
    # The welcome; y to the .env key; 1 on the model list; drift; Ready.
    scripted = run(groq_env, ["", "", "1", "", ""], window=True, home=True)
    question = samt.cli.env_key_question("Groq")
    assert question == "Use the Groq key in this folder's .env for samt?"
    shown = scripted.screen_of(question)
    assert "▸ y  Yes, use it for samt" in shown and "  n  No, use another key" in shown
    model_screen = flat(scripted.screen_of("Which model on Groq?"))
    assert "Nothing is measured on Groq yet" in model_screen
    # The list through samt's filters: no speech or audio model (item 5).
    assert "llama-3.3-70b-versatile" in model_screen and "whisper" not in model_screen and "orpheus" not in model_screen
    ready = flat(scripted.screen_of(samt.cli.READY_QUESTION))
    assert "model llama-3.3-70b-versatile, chosen here" in ready
    consent = trust.load(groq_env)[0]
    assert consent.set_up and consent.destination is not None
    assert (consent.destination.provider, consent.destination.model) == ("groq", "llama-3.3-70b-versatile")


def test_no_model_chosen_is_said_on_ready_and_nothing_is_recorded_for_it(groq_env: Path, no_git):
    own_goal(groq_env)
    scripted = run(groq_env, ["", "", "none", "", ""], window=True, home=True)
    assert samt.setup.NO_MODEL_LINE in flat(scripted.screen_of(samt.cli.READY_QUESTION))
    consent = trust.load(groq_env)[0]
    assert consent.set_up and consent.destination is None


def test_no_to_the_dotenv_key_asks_for_another_and_binds_the_declined_one_to_nothing(groq_env: Path, no_git):
    own_goal(groq_env)
    # The welcome; n to the .env key; the key screen (OpenRouter), Enter goes
    # on without one; drift; Ready. No model screen: no key is held.
    scripted = run(groq_env, ["", "n", "", "", ""], window=True, home=True)
    assert scripted.screen_of("Paste your OpenRouter key")
    assert not any(shown and shown[0].startswith("Which model") for shown in scripted.screens())
    consent = trust.load(groq_env)[0]
    assert consent.set_up and consent.destination is None and consent.key_digest is None


def test_escape_at_the_model_screen_goes_back_to_the_dotenv_key(groq_env: Path, no_git):
    own_goal(groq_env)
    scripted = run(groq_env, ["", "", None, "", "2", "", ""], window=True, home=True)
    titles = [shown[0] for shown in scripted.screens() if shown]
    question = samt.cli.env_key_question("Groq")
    assert [title for title in titles if title in (question, "Which model on Groq?")] == [question, "Which model on Groq?", question, "Which model on Groq?"]
    assert trust.load(groq_env)[0].destination.model == "openai/gpt-oss-120b"


def test_no_then_escape_then_yes_to_the_dotenv_key_still_asks_the_model(groq_env: Path, no_git):
    own_goal(groq_env)
    # The welcome; n; Escape at the key screen; y; 1 on the model list; drift; Ready.
    scripted = run(groq_env, ["", "n", None, "", "1", "", ""], window=True, home=True)
    titles = [shown[0] for shown in scripted.screens() if shown]
    assert "Paste your OpenRouter key" in titles and "Which model on Groq?" in titles
    consent = trust.load(groq_env)[0]
    assert (consent.destination.provider, consent.destination.model) == ("groq", "llama-3.3-70b-versatile")
