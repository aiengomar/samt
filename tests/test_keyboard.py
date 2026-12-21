"""While a question waits, it owns the keyboard (the plan, item 1).

The user's run: at the draft's review the user typed `y`, and the window
opened History -- the transcript had focus, so `y` reached the pane letter
-- the guide went behind it, and Home said busy for the guide itself. These
tests drive the window with pilot at 80 by 24, the config directory
redirected (conftest), the draft's calls replayed from scripted completions:
no model is called.
"""

from __future__ import annotations

import asyncio
import threading
from pathlib import Path
from typing import Any

import pytest
from test_chat import ScriptedClient
from test_cli import use_client
from test_guide import Scripted, keyed, own_goal  # noqa: F401 -- a fixture
from test_watch import finished, make_app, reached, settle

import samt.cli
import samt.setup
import samt.watch
from samt import trust
from samt.loader import FINAL_RESULT
from samt.watch import CHOICE_LAYOUT, COMMANDS, PANES, AnswerField, QuitField, SideItem, Static, Tier, Transcript

pytestmark = pytest.mark.anyio

SIZE = (80, 24)


async def _settled() -> None:
    """Past `QUESTION_SETTLE`: a key typed before the question is drawn is no answer to it."""
    await asyncio.sleep(samt.watch.QUESTION_SETTLE + 0.05)


def _asking(app, words: str, screen: str = "guide"):
    def holds() -> bool:
        talked = app.session.talks.get(screen)
        return (
            talked is not None
            and app.session.waiting is talked
            and any(words in line for line in talked.shown())
            and isinstance(app.focused, AnswerField)
        )

    return holds


def _hints(app) -> str:
    return str(app.query_one("#hints", Static).content)


class Slow(ScriptedClient):
    """A scripted client whose calls wait for `release`: a model call running."""

    def __init__(self, *script: Any) -> None:
        super().__init__(*script)
        self.release = threading.Event()

    def create(self, **kwargs: Any) -> Any:
        self.release.wait(10)
        return super().create(**kwargs)


# --- the user's run ----------------------------------------------------------------


async def test_the_users_run_y_at_the_review_with_focus_on_the_transcript_writes_the_goal_and_opens_no_pane(
    tmp_path: Path, monkeypatch, keyed  # noqa: F811
):
    from test_draft import drafted

    monkeypatch.setattr(samt.cli, "git_on_path", lambda: False)
    use_client(monkeypatch, ScriptedClient(drafted()))
    app, _, _ = make_app(tmp_path, saved=False, consent=trust.DEFAULT, guide=True)
    async with app.run_test(size=SIZE) as pilot:
        await reached(app, pilot, _asking(app, samt.cli.WELCOME_TITLE))
        await _settled()
        await pilot.press("enter")
        await reached(app, pilot, _asking(app, samt.cli.DESCRIBE_QUESTION))
        app.focused.value = "a todo app"
        await _settled()
        await pilot.press("enter")
        await reached(app, pilot, _asking(app, "Not sure"))
        await _settled()
        await pilot.press("enter")
        await reached(app, pilot, _asking(app, f"Write this to {FINAL_RESULT}?"))
        # A choice of three since step 2: `y` writes, the mark is on `n`.
        assert app.session.waiting.letters == ("y", "c", "n") and app.session.waiting.chosen == 2
        # As a click or a wheel scroll on the lines does: focus on the transcript.
        app.query_one("#talk-guide .said", Transcript).focus()
        await _settled()
        await pilot.press("y")
        # The next screen since the drift question joined the guide.
        await reached(app, pilot, _asking(app, samt.cli.DRIFT_QUESTION))
        assert app.session.pane == "guide", "a pane letter opened a pane over the guide"
    assert (tmp_path / FINAL_RESULT).exists()


# --- one gate, wherever focus is --------------------------------------------------


KEYS = (
    *(key for _, _, key in PANES),
    *(key.upper() for _, _, key in PANES),
    "C",
    "L",
    "T",
    "D",
    "S",
    "exclamation_mark",
    "slash",
    "tab",
    "left",
)
"""Every key that moves or starts anything outside a question; Escape is a
question's own key (end of input), tested on its own."""


def _focusable(app) -> list:
    return [widget for widget in app.screen.query("*") if widget.focusable and samt.watch._displayed(widget)]


async def _held(app, pilot, talked, keys) -> None:
    """With focus put on every focusable widget in turn, each of `keys`
    leaves the pane, the busy tier and the question as they were, and focus
    goes back to the question's field."""
    widgets = _focusable(app)
    assert len(widgets) > 3
    for widget in widgets:
        for key in keys:
            widget.focus()
            await pilot.pause()
            await pilot.press(key)
            await pilot.pause()
            assert app.session.screen == "setup", (widget, key)
            assert app.session.busy is Tier.COMMAND and app.session.waiting is talked, (widget, key)
            assert app.session.chat_pending is None and not app.session.quitting
            assert isinstance(app.focused, AnswerField), (widget, key)


async def test_a_waiting_question_keeps_the_pane_and_the_question_whatever_has_focus(tmp_path: Path, monkeypatch):
    asked: list[str] = []

    def two(root: Path, talk: samt.cli.Talk) -> None:
        talk.say("samt two: a title")
        asked.append(talk.ask("Your name: "))
        asked.append(talk.ask("Send it? Enter is no [y/N] "))

    monkeypatch.setitem(COMMANDS, "two", ("samt two", two))
    own_goal(tmp_path)
    app, calls, _ = make_app(tmp_path)
    async with app.run_test(size=SIZE) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("o")
        await reached(app, pilot, lambda: app.session.screen == "setup")
        app._converse("two")
        await reached(app, pilot, _asking(app, "Your name:", "setup"))
        await _held(app, pilot, app.session.waiting, KEYS)
        # A click on the sidebar: refused, and focus back in the field.
        item = next(item for item in app.query(SideItem) if item.pane == "history")
        await pilot.click(item)
        await pilot.pause()
        assert app.session.screen == "setup" and isinstance(app.focused, AnswerField)
        field = app.focused
        field.value = "Omar"
        await _settled()
        await pilot.press("enter")
        await reached(app, pilot, _asking(app, "Send it?", "setup"))
        talked = app.session.waiting
        assert talked.letters == ("y", "n") and talked.chosen == 1
        # At a choice its letters are its own: `n` would open Next, `y` History.
        await _held(app, pilot, talked, [key for key in KEYS if key.lower() not in ("y", "n")])
        await _settled()
        app.query_one("#talk-settings .said", Transcript).focus()
        await pilot.press("y")
        await settle(app, pilot, lambda: app.session.talks["setup"].code is not None)
    assert asked == ["Omar", "y"]
    assert calls == []


async def test_y_and_n_answer_at_one_press_another_script_answers_nothing_and_arrows_and_enter_answer(
    tmp_path: Path, monkeypatch
):
    answers: list[str] = []

    def four(root: Path, talk: samt.cli.Talk) -> None:
        for _ in range(4):
            answers.append(talk.ask("Send it? Enter is no [y/N] "))

    monkeypatch.setitem(COMMANDS, "four", ("samt four", four))
    own_goal(tmp_path)
    app, _, _ = make_app(tmp_path)
    async with app.run_test(size=SIZE) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("o")
        await reached(app, pilot, lambda: app.session.screen == "setup")
        app._converse("four")
        await reached(app, pilot, _asking(app, "Send it?", "setup"))
        talked = app.session.talks["setup"]
        # Drawn as the question shape draws it: the question, then its rows.
        assert talked.shown()[-3:] == ["Send it?", "  y  Yes", "▸ n  No"]
        assert _hints(app).startswith("y  n  ↑↓ enter  ctrl+q quit")
        # A letter typed before the question had been on screen is no answer.
        talked_field = app.focused
        talked_field.asked_at = samt.watch.key_clock()
        await pilot.press("y")
        await pilot.pause()
        assert answers == [] and app.session.waiting is talked
        await _settled()
        # On an Arabic layout `y` arrives as another letter: nothing answered, and said.
        await pilot.press("غ")
        await pilot.pause()
        assert answers == [] and app.session.waiting is talked
        # Said first on the keys row: the status row has stepped aside with
        # the ask row for the command on the pane shown.
        assert _hints(app).startswith(CHOICE_LAYOUT)
        await pilot.press("y")
        await reached(app, pilot, lambda: answers == ["y"] and app.session.waiting is not None)
        assert talked.lines[-3:] == ("Send it?", "▸ y  Yes", "  n  No")
        assert CHOICE_LAYOUT not in _hints(app)
        await _settled()
        await pilot.press("N")
        await reached(app, pilot, lambda: answers == ["y", "n"] and app.session.waiting is not None)
        await _settled()
        await pilot.press("up")
        assert talked.chosen == 0
        await pilot.press("enter")
        await reached(app, pilot, lambda: len(answers) == 3 and app.session.waiting is not None)
        await _settled()
        await pilot.press("enter")
        await settle(app, pilot, lambda: talked.code is not None)
    assert answers == ["y", "n", "y", "n"]


async def test_a_question_arriving_on_another_pane_comes_in_front_and_the_ask_field_keeps_its_text(
    tmp_path: Path, monkeypatch
):
    go = threading.Event()

    def later(root: Path, talk: samt.cli.Talk) -> None:
        talk.say("samt later: a title")
        go.wait(10)
        talk.ask("Your name: ")

    monkeypatch.setitem(COMMANDS, "later", ("samt later", later))
    own_goal(tmp_path)
    app, _, _ = make_app(tmp_path)
    async with app.run_test(size=SIZE) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("o")
        await reached(app, pilot, lambda: app.session.screen == "setup")
        app._converse("later")
        await reached(app, pilot, lambda: app.session.busy is Tier.COMMAND)
        # Between questions nothing is gated: another pane opens.
        app.query_one("#sidebar").focus()
        await pilot.press("y")
        await reached(app, pilot, lambda: app.session.pane == "history")
        app.query_one("#ask").value = "how far are we"
        app.query_one("#ask").focus()
        await pilot.pause()
        go.set()
        await reached(app, pilot, _asking(app, "Your name:", "setup"))
        assert app.session.screen == "setup"
        assert app.query_one("#ask").value == "how far are we"
        assert not any("waiting for your answer" in line for line in samt.watch.alerts(app.session))
        app.focused.value = "x"
        await _settled()
        await pilot.press("enter")
        await settle(app, pilot, lambda: app.session.talks["setup"].code is not None)


# --- the guide cannot be hidden ------------------------------------------------------


async def test_on_the_guide_between_questions_no_pane_opens_and_escape_on_the_welcome_does_nothing(
    tmp_path: Path, monkeypatch, keyed  # noqa: F811
):
    from test_draft import drafted

    monkeypatch.setattr(samt.cli, "git_on_path", lambda: False)
    client = Slow(drafted())
    use_client(monkeypatch, client)
    app, _, _ = make_app(tmp_path, saved=False, consent=trust.DEFAULT, guide=True)
    async with app.run_test(size=SIZE) as pilot:
        await reached(app, pilot, _asking(app, samt.cli.WELCOME_TITLE))
        await _settled()
        # Escape on the welcome: nothing; the welcome stays.
        await pilot.press("escape")
        await reached(app, pilot, _asking(app, samt.cli.WELCOME_TITLE))
        assert app.session.pane == "guide" and app.session.talking == "guide"
        await _settled()
        await pilot.press("y")
        await reached(app, pilot, _asking(app, samt.cli.DESCRIBE_QUESTION))
        app.focused.value = "a todo app"
        await _settled()
        await pilot.press("enter")
        await reached(app, pilot, _asking(app, "Not sure"))
        await _settled()
        await pilot.press("enter")
        # The draft's call is running: no question waits, the guide has the window.
        await reached(app, pilot, lambda: app.session.waiting is None and app.session.talking == "guide")
        for key in (*KEYS, "escape"):
            await pilot.press(key)
            await pilot.pause()
            assert app.session.pane == "guide" and app.session.talking == "guide", key
        client.release.set()
        await reached(app, pilot, _asking(app, f"Write this to {FINAL_RESULT}?"))
        assert app.session.pane == "guide"


async def test_n_on_the_welcome_opens_home_and_homes_row_brings_a_running_guide_forward(
    tmp_path: Path, monkeypatch, keyed  # noqa: F811
):
    app, _, _ = make_app(tmp_path, saved=False, consent=trust.DEFAULT, guide=True)
    async with app.run_test(size=SIZE) as pilot:
        await reached(app, pilot, _asking(app, samt.cli.WELCOME_TITLE))
        await _settled()
        await pilot.press("n")
        await settle(app, pilot, lambda: app.session.pane == "home" and app.session.looked_at is not None)
        assert list(tmp_path.iterdir()) == []
        # Home's *Set up this folder* opens the guide again.
        assert app._open_guide()
        await reached(app, pilot, _asking(app, samt.cli.WELCOME_TITLE))
        # Forced behind it (no key reaches this): the row brings it forward, never busy.
        app.session.pane = "home"
        app._render()
        assert app._open_guide()
        await pilot.pause()
        assert app.session.pane == "guide" and app.session.note is None
        await reached(app, pilot, _asking(app, samt.cli.WELCOME_TITLE))


# --- the quit question is a choice ---------------------------------------------------


async def test_the_quit_question_is_a_choice_n_keeps_both_and_y_quits(tmp_path: Path, monkeypatch):
    ended = threading.Event()

    def waits(root: Path, talk: samt.cli.Talk) -> None:
        try:
            talk.ask("Your name: ")
        except EOFError:
            pass
        finally:
            ended.set()

    monkeypatch.setitem(COMMANDS, "waits", ("samt waits", waits))
    own_goal(tmp_path)
    app, _, _ = make_app(tmp_path)
    async with app.run_test(size=SIZE) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("o")
        await reached(app, pilot, lambda: app.session.screen == "setup")
        app._converse("waits")
        await reached(app, pilot, _asking(app, "Your name:", "setup"))
        await pilot.press("ctrl+q")
        await reached(app, pilot, lambda: app.session.quitting and isinstance(app.focused, QuitField))
        shown = str(app.query_one("#quit-ask", Static).content).splitlines()
        assert shown == ["Quit and stop it?", "", "  y  Yes, quit", "▸ n  No, keep going"]
        assert _hints(app).startswith("y  n  ctrl+q again quits")
        await pilot.press("n")
        await reached(app, pilot, lambda: not app.session.quitting and isinstance(app.focused, AnswerField))
        assert app.is_running and not ended.is_set()
        # Enter on the row marked: no, as Escape is.
        await pilot.press("ctrl+q")
        await reached(app, pilot, lambda: isinstance(app.focused, QuitField))
        await pilot.press("enter")
        await reached(app, pilot, lambda: not app.session.quitting)
        await pilot.press("ctrl+q")
        await reached(app, pilot, lambda: isinstance(app.focused, QuitField))
        await pilot.press("escape")
        await reached(app, pilot, lambda: not app.session.quitting)
        await pilot.press("ctrl+q")
        await reached(app, pilot, lambda: isinstance(app.focused, QuitField))
        await pilot.press("y")
        await pilot.pause()
    assert ended.wait(5)


# --- at a terminal, as today ---------------------------------------------------------


def test_at_a_terminal_a_yes_or_no_reads_y_n_and_enter_as_today():
    for typed, default, expected in (("y", False, True), ("n", True, False), ("", False, False), ("", True, True)):
        scripted = Scripted([typed])
        assert samt.setup._ask_yes_no(scripted.ask, scripted.say, "Start a repository here?", default) is expected
        assert scripted.asked[0].endswith("[Y/n] " if default else "[y/N] ")


# --- the action rows, and a choice without a line under it (step 3) ---------------


async def test_the_line_under_the_highlighted_row_moves_with_it_and_enter_on_the_check_row_checks(tmp_path: Path):
    """the plan, item 3: what Enter does is said under the
    highlighted row alone, and moves with the highlight; on the check's row
    it says shift+c or Enter, and Enter checks, as the line says."""
    from test_proposer import sample_project

    root, _, _ = sample_project(tmp_path)
    app, calls, _ = make_app(root)
    async with app.run_test(size=SIZE) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        await pilot.press("h")
        todo = app.query_one("#todo")
        await reached(app, pilot, lambda: app.focused is todo)
        await settle(app, pilot, lambda: True)

        def drawn(item) -> str:
            return item.query_one(Static).content.renderable.columns[-1]._cells[0].plain

        def lines() -> dict[str, str]:
            items = [item for item in todo.children if isinstance(item, samt.watch.TodoItem)]
            return {item.todo.words: drawn(item) for item in items}

        seen = []
        for _ in range(len(todo.children)):
            here = todo.highlighted_child
            assert isinstance(here, samt.watch.TodoItem)

            def lit(here=here) -> bool:
                return [words for words, text in lines().items() if "Press " in text] == [here.todo.words]

            await reached(app, pilot, lit)
            pressed = {words: text for words, text in lines().items() if "Press " in text}
            # The highlighted row alone has its line, and it ends the row.
            assert list(pressed) == [here.todo.words] and pressed[here.todo.words].endswith(here.todo.press())
            seen.append(here.todo)
            if here.todo.runs == samt.views.CHECK_RUNS:
                assert here.todo.press() == "Press shift+c or Enter to check."
                break
            await pilot.press("down")
            await pilot.pause()
        assert len(seen) > 1 and seen[-1].runs == samt.views.CHECK_RUNS
        await pilot.press("enter")
        await settle(app, pilot, lambda: finished(app, Tier.CHECK) == 1)
    assert len(calls) == 1


async def test_a_choice_has_no_line_under_its_rows_and_its_field_draws_no_cursor(tmp_path: Path):
    """The walkthrough of 2026-11-13: under a list of rows the window said
    `Enter chooses the one marked` and a cursor blinked on the field's row.
    The last row is drawn on the field's row now, and the field draws blank."""
    seen: dict[str, Any] = {}
    LONG = "Not sure, and a row long enough that a field beside it would break it"

    def body(root: Path, talk: samt.cli.Talk) -> None:
        seen["at"] = talk.choose(samt.cli.GUIDE_CHOICE, ("Python", "Go", LONG))

    app, _, _ = make_app(tmp_path)
    async with app.run_test(size=SIZE) as pilot:
        await settle(app, pilot, lambda: finished(app, Tier.LOOK) == 1)
        app._command("samt test", body)
        await reached(app, pilot, _asking(app, "Not sure", screen="home"))
        talked = app.session.waiting
        assert talked.shown()[-3:] == ["▸ Python", "  Go", f"  {LONG}"]
        # The last row, on the field's row, keeps the pane's width: nothing is typed beside it.
        from test_watch import frame

        assert sum(f"  {LONG}" in row for row in frame(app)[0].splitlines()) == 1
        assert samt.cli.PICK_ENTER not in "\n".join(talked.shown())
        field = app.focused
        assert isinstance(field, AnswerField)
        assert field.render_line(0).text.strip() == ""
        await _settled()
        await pilot.press("a")  # types nothing at a choice
        assert field.value == ""
        await pilot.press("down", "enter")
        await settle(app, pilot, lambda: app.session.talking is None)
    assert seen["at"] == 1
    assert talked.lines[-3:] == ("  Python", "▸ Go", f"  {LONG}")
