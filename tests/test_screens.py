"""The style rules of docs/boundaries/screens.md, pinned offline.

One file for the rules (the plan, Part 5): every screen a
command prints is captured here with scripted answers and replayed
fixtures, and the rules are asserted over all of them from one list. A
command's screen joins `SCREENS` when its conversion lands (Part 4, steps
3 to 8); until then the rules hold over what step 2 converted -- the two
refusals every paid door prints, the not-set-up message and the no-key
message -- and over `screen.py`'s own rendering. Two scans ratchet the
words that may not come back: the count of each internal word in the
source's string literals, and the count of `warning:` strings outside
`screen.py`, each pinned at today's number and allowed only to fall.
"""

import ast
import re
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

import samt.cli
import samt.draft
import samt.ledger
import samt.setup
from samt import report as report_module
from samt import screen
from samt.models import Report, guard
from samt.trust import Price
from samt.cli import (
    EXIT_NO_REPORT,
    agents_app,
    app,
    doctor_app,
    history_app,
    hooks_app,
    init_app,
    measure_app,
    mcp_app,
    next_app,
    seal_app,
    setup_app,
    sync_app,
    watch_app,
)
from samt.proposer import KEY_ENV
from samt.trust import path as trust_path
from test_cli import declared_options, plain
from test_proposer import sample_project

runner = CliRunner()

SRC = Path(samt.cli.__file__).parent


@pytest.fixture(autouse=True)
def _offline(monkeypatch):
    """No key and a terminal; no fake client stands where the SDK's would,
    so a door that reached `make_client` with a key would be the real one
    refusing. Every screen here is a refusal before anything is sent."""
    monkeypatch.delenv(KEY_ENV, raising=False)
    monkeypatch.setattr(samt.setup, "interactive", lambda: True)


@pytest.fixture
def planted(tmp_path: Path) -> Path:
    root, _, _ = sample_project(tmp_path)
    return root


def draft_project(tmp_path: Path) -> Path:
    """A folder with code and neither input file, for `samt init --write --draft`."""
    root = tmp_path / "fresh"
    (root / "src").mkdir(parents=True, exist_ok=True)
    (root / "src" / "app.py").write_bytes(b"def main():\n    pass\n")
    return root


# --- the screens converted so far: the two refusals, on every paid door -------------------

NO_KEY = "samt: no key for OpenRouter: none in the environment and none stored"
NOT_SET_UP = "samt: this folder is not set up for samt: run `samt setup {root}`"
FOUND = "  a key for Google Gemini is in the environment; no model is chosen for this folder"


def run_door(monkeypatch, name: str, root: Path) -> Any:
    """One paid command on `root`, refused before its first question."""
    if name == "samt .":
        return runner.invoke(app, [str(root)])
    if name == "samt . --deep":
        return runner.invoke(app, [str(root), "--deep"])
    if name == "samt agents":
        return runner.invoke(agents_app, [str(root)], input="y\n")
    if name == "samt next":
        return runner.invoke(next_app, [str(root)], input="y\n")
    if name == "samt measure":
        return runner.invoke(measure_app, [str(root)], input="y\n")
    if name == "samt seal":
        return runner.invoke(seal_app, [str(root), "1.1"])
    if name == "samt init --write --draft":
        return runner.invoke(init_app, [str(draft_project(root.parent)), "--write", "--draft"], input="a todo app\n\ny\n")
    raise AssertionError(name)


DOORS = ("samt .", "samt . --deep", "samt agents", "samt next", "samt measure", "samt seal", "samt init --write --draft")


@pytest.mark.parametrize("name", DOORS)
def test_no_key_anywhere_is_the_same_two_lines_on_every_paid_door(monkeypatch, planted: Path, name: str):
    # Decided 2026-10-21 with step 2: the first screen most new users see.
    # No `calling` line, one plain line saying what is missing, one line
    # saying the command that fixes it -- the shape of the not-set-up message.
    result = run_door(monkeypatch, name, planted)
    assert result.exit_code == EXIT_NO_REPORT, result.stderr
    lines = result.stderr.splitlines()
    root = draft_project(planted.parent) if name.startswith("samt init") else planted
    assert lines[0] == NO_KEY
    assert lines[1] == f"  run `samt setup {root}` at a terminal to store one, or set {KEY_ENV}"
    # Line prefixes, never a bare substring: tmp_path carries the test's name.
    assert len(lines) == 2 and not any(line.startswith(("samt: calling", "samt: note:")) for line in lines)
    assert_shape(lines[:2])


@pytest.mark.parametrize("name", [door for door in DOORS if not door.startswith("samt init")])
def test_a_key_for_another_program_is_the_same_two_lines_on_every_paid_door(monkeypatch, planted: Path, name: str):
    # Rule 7's test: a folder with no trust entry and no resolvable model --
    # GEMINI_API_KEY exported for Gemini CLI, nothing stored, no setup -- and
    # the first stderr line is identical across the commands. `samt init
    # --write --draft` prints the same two lines after the files it creates
    # (test_draft pins that the scaffold is kept), so it is not in this list.
    monkeypatch.setenv("GEMINI_API_KEY", "gm-test")
    result = run_door(monkeypatch, name, planted)
    assert result.exit_code == EXIT_NO_REPORT, result.stderr
    lines = result.stderr.splitlines()
    assert lines[0] == NOT_SET_UP.format(root=planted)
    assert lines[1] == FOUND
    assert "calling" not in result.stderr and "(no model" not in result.stderr
    assert_shape(lines[:2])


def test_the_draft_prints_the_not_set_up_lines_too(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("GEMINI_API_KEY", "gm-test")
    root = draft_project(tmp_path)
    result = runner.invoke(init_app, [str(root), "--write", "--draft"], input="a todo app\n\ny\n")
    assert result.exit_code == EXIT_NO_REPORT, result.stderr
    lines = result.stderr.splitlines()
    at = lines.index(NOT_SET_UP.format(root=root))
    assert lines[at + 1] == FOUND
    assert_shape(lines[at : at + 2])


def assert_shape(lines: list[str]) -> None:
    """Rule 1 for a refusal: the prefix on the first line and on no other,
    every other line a body line indented two spaces; rule 10's width; rule
    8's words."""
    assert screen.prefixed(lines) == [lines[0]]
    assert all(line.startswith(screen.INDENT) and not line.startswith(screen.PREFIX) for line in lines[1:])
    assert [line for line in lines if screen.overwide(line)] == []
    assert [(line, screen.banned(line)) for line in lines if screen.banned(line)] == []


def assert_screen(lines: list[str], titles: tuple[str, ...]) -> None:
    """Rule 1 for a screen: every line is a title at column 0 (one of
    `titles`) or a body line indented two spaces, no line carries the
    standalone prefix; rule 10's width; rule 8's words."""
    assert lines and lines[0] in titles, lines[:1]
    assert screen.prefixed(lines) == []
    for line in lines:
        assert line in titles or line.startswith(screen.INDENT), line
    assert [line for line in lines if screen.overwide(line)] == []
    assert [(line, screen.banned(line)) for line in lines if screen.banned(line)] == []


# --- the screens converted in step 3: `samt init` and `samt sync` ---------------------------


def half_built(tmp_path: Path) -> Path:
    """A project with a pytest manifest and neither input file."""
    root = tmp_path / "half"
    (root / "src").mkdir(parents=True)
    (root / "tests").mkdir()
    (root / "src" / "app.py").write_bytes(b"def main():\n    pass\n")
    (root / "tests" / "test_app.py").write_bytes(b"def test_main():\n    pass\n")
    (root / "pyproject.toml").write_bytes(b'[project]\nname = "app"\n\n[tool.pytest.ini_options]\ntestpaths = ["tests"]\n')
    return root


def init_screens(monkeypatch, tmp_path: Path) -> dict[str, list[str]]:
    """Every screen `samt init` and `samt sync` print, captured offline: bare
    init, init --write with no one at the keyboard, bare sync on a state
    file without the block, sync after a change, and both commands with
    nothing to do."""
    monkeypatch.setattr(samt.setup, "interactive", lambda: False)
    root = half_built(tmp_path)
    shown: dict[str, list[str]] = {}
    shown["init"] = runner.invoke(init_app, [str(root)]).stderr.splitlines()
    shown["init --write"] = runner.invoke(init_app, [str(root), "--write"]).stderr.splitlines()
    shown["init again"] = runner.invoke(init_app, [str(root), "--write"]).stderr.splitlines()
    (root / "src" / "more.py").write_bytes(b"def more():\n    pass\n")
    shown["sync"] = runner.invoke(sync_app, [str(root)]).stderr.splitlines()
    shown["sync --write"] = runner.invoke(sync_app, [str(root), "--write"]).stderr.splitlines()
    shown["sync again"] = runner.invoke(sync_app, [str(root)]).stderr.splitlines()
    return shown


TITLES = ("Created", "Next")


def test_init_and_sync_screens_are_titles_bodies_and_the_users_words(monkeypatch, tmp_path: Path):
    # Rule 1 over every screen of the two commands step 3 converted, and
    # rules 8 and 10 with it. Bare init and bare sync have one title each,
    # the line that says what would happen; --write has two sections.
    shown = init_screens(monkeypatch, tmp_path)
    assert_screen(shown["init"], (shown["init"][0],))
    assert shown["init"][0].startswith("samt init would create 2 files here (nothing written; pass --write)")
    assert_screen(shown["init --write"], TITLES)
    assert shown["init --write"][0] == "Created" and "Next" in shown["init --write"]
    assert_screen(shown["sync"], (shown["sync"][0],))
    assert shown["sync"][0] == "samt sync would update PROJECT_STATE.md (nothing written; pass --write)"
    assert shown["sync --write"] == ["samt: PROJECT_STATE.md: samt's part written"]
    assert_shape(shown["sync --write"])


def test_nothing_to_do_is_the_same_message_in_init_and_sync(monkeypatch, tmp_path: Path):
    # Rule 7: `<file>: nothing to do`, through `screen.said`, the fact beneath.
    shown = init_screens(monkeypatch, tmp_path)
    assert shown["init again"][0] == f"samt: {screen.said('nothing_to_do', file='FINAL_RESULT.md and PROJECT_STATE.md')}"
    assert shown["sync again"] == [f"samt: {screen.said('nothing_to_do', file='PROJECT_STATE.md')}", "  the part samt keeps is up to date"]
    assert_shape(shown["init again"])
    assert_shape(shown["sync again"])


def test_the_moved_facts_of_init_and_sync_have_their_new_home(monkeypatch, tmp_path: Path):
    # Rule 11, the plan's moved-facts table for step 3: the diff of both
    # commands is under --details, on stdout as it was; the default screen
    # names the flag.
    monkeypatch.setattr(samt.setup, "interactive", lambda: False)
    root = half_built(tmp_path)
    bare = runner.invoke(init_app, [str(root)])
    assert bare.stdout == "" and "  --details shows the full text of both." in bare.stderr.splitlines()
    detailed = runner.invoke(init_app, [str(root), "--details"])
    assert "+# FINAL_RESULT" in detailed.stdout and "+# PROJECT_STATE" in detailed.stdout
    assert "--details shows" not in detailed.stderr
    assert runner.invoke(init_app, [str(root), "--write"]).exit_code == 0
    (root / "src" / "more.py").write_bytes(b"def more():\n    pass\n")
    bare = runner.invoke(sync_app, [str(root)])
    assert bare.stdout == "" and "  --details shows the change line by line." in bare.stderr.splitlines()
    detailed = runner.invoke(sync_app, [str(root), "--details"])
    assert detailed.stdout.startswith("--- PROJECT_STATE.md (on disk)") and "--details shows" not in detailed.stderr


def test_a_row_aligns_its_text_under_the_widest_label_of_its_body():
    # `screen.Row`: a file name or a numbered step before its words, every
    # continuation line under the text (the report's path-then-words habit).
    section = screen.Section(
        "Created",
        (
            screen.Row("FINAL_RESULT.md", "1 phase; every TODO is yours to replace"),
            screen.Row("PROJECT_STATE.md", "five sections for you, and the part samt keeps, " + "long words " * 4),
            "Done is empty on purpose: only a Done line you write can be checked.",
        ),
    )
    lines = section.lines()
    assert lines[:2] == ("Created", "  FINAL_RESULT.md   1 phase; every TODO is yours to replace")
    assert lines[2].startswith("  PROJECT_STATE.md  five sections for you, and the part samt keeps, long")
    assert lines[3].startswith(" " * 20 + "long words") and not lines[3].startswith(" " * 21)
    assert lines[-1] == "  Done is empty on purpose: only a Done line you write can be checked."
    assert all(len(line) <= screen.WIDTH for line in lines)
    assert screen.body_lines((screen.Row("1.", "edit FINAL_RESULT.md"), screen.Row("2.", "samt watch"))) == [
        "  1.  edit FINAL_RESULT.md",
        "  2.  samt watch",
    ]


# --- the screens converted in step 4: `samt setup` ------------------------------------------

REAL_ASK_PROVIDER = samt.setup.ask_provider  # before conftest stands its stub in for every test


def _echoing(prompt: str = "") -> str:
    """`input` as a terminal shows it: the prompt, then the typed answer on
    the same line, then a new line -- so each question is one line of the
    captured screen, as the user reads it."""
    import sys

    sys.stdout.write(prompt)
    line = sys.stdin.readline()
    if not line:
        sys.stdout.write("\n")
        raise EOFError
    sys.stdout.write(line if line.endswith("\n") else line + "\n")
    return line.rstrip("\n")


def setup_screens(monkeypatch, tmp_path: Path) -> dict[str, Any]:
    """Every screen `samt setup` prints at a terminal, captured offline with
    the real provider question and an echoing `input`: a first setup that
    keeps a stored key, installs the hooks and sends the probe; automatic
    with its limit; a provider and a model the environment names, with a
    typed price; manual with no model; a probe that fails; and `--show`."""
    import builtins

    from test_cli import use_client
    from test_doctor import probe_answer
    from test_hooks import git_dir, sampled
    from test_proposer import FakeClient, status_error

    from samt import keystore

    monkeypatch.setattr(builtins, "input", _echoing)
    monkeypatch.setattr(samt.setup, "ask_provider", REAL_ASK_PROVIDER)
    shown: dict[str, Any] = {}

    keystore.write(KEY_ENV, "sk-or-stored-0123456789")
    monkeypatch.setenv("GEMINI_API_KEY", "gm-test")
    use_client(monkeypatch, FakeClient(probe_answer(cost=0.000021)))
    first = git_dir(sampled(tmp_path / "first"))
    shown["first"] = runner.invoke(setup_app, [str(first)], input="\n\n\nbalanced\ny\n\ny\n\ny\n")
    shown["first root"] = first
    monkeypatch.delenv("GEMINI_API_KEY")
    keystore.forget((KEY_ENV,))

    monkeypatch.setenv(KEY_ENV, "sk-or-shell-0123456789")
    shown["automatic"] = runner.invoke(setup_app, [str(sampled(tmp_path / "auto"))], input="\n\nautomatic\nn\nn\n\n5\n\n")
    shown["manual"] = runner.invoke(setup_app, [str(sampled(tmp_path / "manual"))], input="\nnone\nmanual\nn\n\n")
    use_client(monkeypatch, FakeClient(error=status_error(401)))
    shown["probe fails"] = runner.invoke(
        setup_app, [str(sampled(tmp_path / "fails")), "--mode", "balanced", "--no-run-tests", "--no-hooks"], input="\n\ny\n"
    )
    shown["--show"] = runner.invoke(setup_app, [str(first), "--show"])
    with monkeypatch.context() as named:
        named.setenv("SAMT_PROVIDER", "openai")
        named.setenv("OPENAI_API_KEY", "sk-test")
        named.setenv("SAMT_MODEL", "gpt-4.1-mini")
        shown["priced"] = runner.invoke(setup_app, [str(sampled(tmp_path / "priced"))], input="balanced\nn\nn\n\n0.4\n1.6\n\n")
    return shown


WIZARD_TITLE = re.compile(
    r"^(\d of 5  \S|one more: \S|samt setup: |Automatic work goes to |No model chosen |Check the key and the model now$"
    r"|.+: set up \d{4}-\d\d-\d\d \d\d:\d\d$|.+: never set up$)"
)
"""A title line of setup's screens: the opening, a question's mark, one more,
where automatic work goes said back, the summary's first line, the probe."""

QUESTION = re.compile(r"^[A-Z][^:?]*\? ")
"""An `input()` prompt, with the answer echoed after it."""


def assert_wizard(lines: list[str]) -> None:
    """Rule 1 for setup's screens: every line is a title, an indented body
    line or a question; none carries the standalone prefix; rule 10's width
    and rule 8's words."""
    assert screen.prefixed(lines) == []
    for line in lines:
        assert WIZARD_TITLE.match(line) or QUESTION.match(line) or line.startswith(screen.INDENT), line
    assert [line for line in lines if screen.overwide(line)] == []
    assert [(line, screen.banned(line)) for line in lines if screen.banned(line)] == []


def test_setup_screens_are_marks_bodies_and_questions_in_the_users_words(monkeypatch, tmp_path: Path):
    shown = setup_screens(monkeypatch, tmp_path)
    for name in ("first", "automatic", "manual", "probe fails", "--show", "priced"):
        result = shown[name]
        assert result.exit_code == 0, (name, result.stderr)
        # Nothing stands alone on stderr: the hooks' install lines and the
        # `recorded in` line folded into the summary (rule 11 below).
        assert result.stderr == "", (name, result.stderr)
        assert_wizard(result.stdout.splitlines())
    marks = [line[:6] for line in shown["first"].stdout.splitlines() if re.match(r"^\d of 5  ", line)]
    # Each mark once: a follow-up (the key, the timeout) has none of its own.
    assert marks == ["1 of 5", "2 of 5", "3 of 5", "4 of 5", "5 of 5"]


def test_setups_probe_is_the_four_items_before_its_question(monkeypatch, tmp_path: Path):
    # Rule 3 for setup's probe (decided 2026-10-24): the four labels in
    # order, the base URL on the Model line, today's spend on the Cost line.
    lines = setup_screens(monkeypatch, tmp_path)["first"].stdout.splitlines()
    at = lines.index(samt.setup.PROBE_TITLE)
    question = next(index for index in range(at, len(lines)) if lines[index].startswith("Send it? "))
    items = [line for line in lines[at + 1 : question] if not line.startswith(" " * screen.COLUMN)]
    assert [line.split(":")[0].strip() for line in items] == list(screen.LABELS)
    assert "(https://openrouter.ai/api/v1)" in items[1]
    assert "today $" in " ".join(lines[at + 1 : question])


def test_the_moved_facts_of_setup_have_their_new_home(monkeypatch, tmp_path: Path):
    # Rule 11, the plan's moved-facts table for step 4.
    shown = setup_screens(monkeypatch, tmp_path)
    out = shown["first"].stdout
    # The expert line: not on a new user's first screen (decided 2026-10-26);
    # its home is `samt setup --show`'s last line.
    assert "SAMT_PROVIDER" not in out and "SAMT_MODEL" not in out
    assert "names one instead" not in out
    shown_lines = shown["--show"].stdout.splitlines()
    assert " ".join(" ".join(shown_lines[-2:]).split()) == samt.setup.EXPERT
    # The default's reason, on its row (new on screen).
    assert "     1  openrouter  OpenRouter     recommended; a key is stored for it" in out.splitlines()
    # The trust path: said once, on the summary's last line.
    trust_file = str(trust_path())
    assert out.count(trust_file) == 1 and f"  recorded in {trust_file}" in out.splitlines()
    # The hooks' install lines: the summary names the files, `samt hooks` the rest.
    assert "  hooks       yes: .git/hooks/pre-commit, .claude/settings.local.json" in out.splitlines()
    status = runner.invoke(hooks_app, [str(shown["first root"])]).stdout
    assert "git pre-commit    installed" in status and "claude stop hook  installed" in status
    # The probe's strict and upstream words: `samt doctor`'s provider line, not setup's.
    assert "  ok  " in out and "strict" not in out and "unrecorded" not in out
    # The timeout, on the run-tests row.
    assert "  run tests   yes, 120s per command (the default)" in out.splitlines()


# --- the screens converted in step 5: `samt .`, the draft and `samt seal` --------------------

LISTED = Price(input_per_million=0.1, output_per_million=0.4)
"""A price OpenRouter lists for the model, so the figures show: the list is
read once per process in a real run and never in a test."""


def blocks(lines: list[str]) -> list[list[str]]:
    """Stderr cut where a line starts at column 0: a screen or a section is
    its title and the indented lines under it; a standalone `samt:` line is
    a block of its own."""
    found: list[list[str]] = []
    for line in lines:
        if not line.startswith(" ") or not found:
            found.append([line])
        else:
            found[-1].append(line)
    return found


def block(lines: list[str], title: str) -> list[str]:
    [found] = [each for each in blocks(lines) if each[0].startswith(title)]
    return found


def check_screens(monkeypatch, tmp_path: Path) -> dict[str, Any]:
    """`samt .` as a new user sees it: plain on the planted project, with
    --deep --observe on a copy, and on a goal code checks end to end, with
    a listed price so the figures show."""
    from test_chat import ScriptedClient
    from test_cli import PROPOSAL, anchored_project, use_client
    from test_cli_deep import OBSERVING
    from test_proposer import FakeClient, tool_call

    monkeypatch.setenv(KEY_ENV, "sk-or-test-not-a-real-key")
    monkeypatch.setitem(samt.cli.call_price.__globals__, "listed_price", lambda model, provider, client=None: LISTED)
    plain_root, _, _ = sample_project(tmp_path / "plain")
    use_client(monkeypatch, FakeClient(tool_call(PROPOSAL)))
    plain_run = runner.invoke(app, [str(plain_root)])
    deep_root, _, _ = sample_project(tmp_path / "deep")
    use_client(monkeypatch, ScriptedClient(*OBSERVING))
    deep_run = runner.invoke(app, [str(deep_root), "--deep", "--observe"])
    free_run = runner.invoke(app, [str(anchored_project(tmp_path / "anchored")), "--run-tests"])
    return {"plain": plain_run, "deep": deep_run, "free": free_run}


def test_samt_dot_screens_are_titles_bodies_and_the_users_words(monkeypatch, tmp_path: Path):
    shown = check_screens(monkeypatch, tmp_path)
    for name in ("plain", "deep"):
        lines = shown[name].stderr.splitlines()
        assert lines[0] == samt.cli.CHECK_TITLE, name
        for title in (samt.cli.CHECK_TITLE, "Result"):
            each = block(lines, title)
            assert_screen(each, (each[0],))
    observed = block(shown["deep"].stderr.splitlines(), "Observations (")
    # The cited line is the file's own text behind the gutter, never wrapped:
    # the width rule holds over everything but it.
    assert_screen([line for line in observed if "-- src/app/models.py: |" not in line], (observed[0],))
    free = shown["free"].stderr.splitlines()
    assert free[:2] == ["samt check: checks 2 criteria of FINAL_RESULT.md by code; no model call", "  then probes up to 1 symbol on a copy"]
    for each in blocks(free):
        assert_screen(each, (each[0],))


def test_samt_dot_is_the_four_items_before_its_call(monkeypatch, tmp_path: Path):
    # Rule 3: the four labels in order, the base URL on the Model line, the
    # figures and today's spend on the Cost line; nothing is asked (a typed
    # `samt .` is its own yes), so the items are the whole screen but for
    # the lines beneath them.
    shown = check_screens(monkeypatch, tmp_path)
    for name in ("plain", "deep"):
        before = block(shown[name].stderr.splitlines(), samt.cli.CHECK_TITLE)
        items = [line for line in before[1:] if re.match(r"^  [A-Z][a-z]+:", line)]
        assert [line.split(":")[0].strip() for line in items] == list(screen.LABELS), name
        text = " ".join(" ".join(before).split())
        assert "(https://openrouter.ai/api/v1)" in text and "Cost: typically under a cent, at most $0." in text
        assert "priced by the provider; today $0.00 so far" in text
    deep = " ".join(" ".join(block(shown["deep"].stderr.splitlines(), samt.cli.CHECK_TITLE)).split())
    assert "up to 5 model calls and 20 reads within 120s" in deep and "up to 120.0 kB of file text" in deep
    assert "observations on -- up to 3" in deep  # the decision, beneath the items


def test_the_result_section_comes_after_the_report_and_names_the_problem_first(monkeypatch, tmp_path: Path):
    # Rule 2: the report on stdout, then the result section on stderr, its
    # first line the report in one line with every problem named; the
    # observations after it, apart, saying nothing in the report depends on
    # them.
    shown = check_screens(monkeypatch, tmp_path)
    lines = shown["deep"].stderr.splitlines()
    result = block(lines, "Result")
    assert result[1:3] == ["  The checks: 1 Done line contradicted (2.1), 1 of 3 criteria not met (2.1);", "  phase 2 of 2"]
    # Then what a met tag promised here (decided 2026-10-25): files and
    # symbols, and where whether they work is read.
    assert result[3:5] == [
        "  1.1, 2.2 met on files and symbols found; whether they work as the goal says is",
        "  what `samt agents` reads",
    ]
    assert result[-1] == "  Recorded in .samt/history, new and git-ignored; `samt history` reads it"
    assert lines.index("Result") < lines.index("Observations (1, the investigator's opinions)")
    assert lines[lines.index("Observations (1, the investigator's opinions)") + 1] == "  nothing in the report depends on them"
    assert [each[0] for each in blocks(lines)][-2:] == ["Result", "Observations (1, the investigator's opinions)"]


def test_the_moved_facts_of_samt_dot_have_their_new_home(monkeypatch, tmp_path: Path):
    # Rule 11, the plan's moved-facts table for step 5.
    from test_cli import anchored_project

    shown = check_screens(monkeypatch, tmp_path)
    plain = shown["plain"].stderr
    # The price line's words, now the items: no `calling` line, no `note:`.
    assert "samt: calling" not in plain and "note:" not in plain
    # The first run's `history: ... created` line: the result's last line.
    assert "created" not in plain and plain.splitlines()[-1].startswith("  Recorded in .samt/history, new")
    # The investigator's rounds: --details; its one line: the result section.
    deep = shown["deep"].stderr
    assert "samt: deep 1/5" not in deep and any(
        line.startswith("  The investigator: 2 model calls of 5") for line in block(deep.splitlines(), "Result")
    )
    # The probe line: --details, the count kept on the screen before the run.
    root = anchored_project(tmp_path / "probed")
    default = runner.invoke(app, [str(root), "--run-tests"]).stderr
    detailed = runner.invoke(app, [str(root), "--run-tests", "--details"]).stderr
    assert "probing 1 symbol" not in default and "  then probes up to 1 symbol on a copy" in default.splitlines()
    assert "samt: probing 1 symbol on a copy of the project: up to 3 more runs of your tests" in detailed
    # The record of work's lines: --details.
    monkeypatch.setattr(samt.cli, "_record_work", lambda root, run: ["record of work not written: read-only file system"])
    default = runner.invoke(app, [str(root), "--run-tests"]).stderr
    detailed = runner.invoke(app, [str(root), "--run-tests", "--details"]).stderr
    assert "record of work" not in default
    assert "  record of work not written: read-only file system" in block(detailed.splitlines(), "Result")


def test_an_unconfirmed_measured_default_says_why_under_details_only(monkeypatch, tmp_path: Path):
    # Decided 2026-10-25: that no list confirmed the measured default changes
    # nothing the user should do, so the `Model:` item says `(the measured
    # default)` alone and the reason is a line beneath the items under
    # --details (and `samt doctor`'s model line, unchanged).
    from test_cli import PROPOSAL, use_client
    from test_proposer import FakeClient, tool_call

    monkeypatch.setenv(KEY_ENV, "sk-or-test-not-a-real-key")
    monkeypatch.setitem(samt.cli.call_price.__globals__, "listed_price", lambda model, provider, client=None: LISTED)
    root, _, _ = sample_project(tmp_path / "plain")
    why = "openai/gpt-6-luna was not checked against OpenRouter's list of models: OpenRouter did not answer the list"
    use_client(monkeypatch, FakeClient(tool_call(PROPOSAL)))
    default = block(runner.invoke(app, [str(root)]).stderr.splitlines(), samt.cli.CHECK_TITLE)
    use_client(monkeypatch, FakeClient(tool_call(PROPOSAL)))
    detailed = block(runner.invoke(app, [str(root), "--details"]).stderr.splitlines(), samt.cli.CHECK_TITLE)
    for lines in (default, detailed):
        assert "  Model:  openai/gpt-6-luna (the measured default) on OpenRouter" in lines
        assert "not confirmed listed" not in " ".join(lines)
    assert why not in " ".join(" ".join(default).split()) and why in " ".join(" ".join(detailed).split())


def test_the_draft_and_seal_screens_are_the_four_items(monkeypatch, tmp_path: Path):
    # Converted with `samt .` (decided 2026-10-24: no step owns them, so the
    # cost line reaches them now): the draft's offer and its typed opening,
    # and `samt seal`'s opening, each the four items of rule 3.
    import samt.seal
    from test_chat import ScriptedClient
    from test_cli import use_client
    from test_draft import drafted, project as draft_project, scaffolded
    from test_proposer import FakeClient
    from test_seal import GOAL, PRICING, STATE, drafted as sealed_draft

    monkeypatch.setenv(KEY_ENV, "sk-or-test-not-a-real-key")
    monkeypatch.setitem(samt.cli.call_price.__globals__, "listed_price", lambda model, provider, client=None: LISTED)
    typed_root = scaffolded(draft_project(tmp_path / "typed"))
    use_client(monkeypatch, FakeClient(drafted()))
    typed = runner.invoke(init_app, [str(typed_root), "--write", "--draft"], input="n\na todo app\n\ny\n")
    assert typed.exit_code == 0, typed.stderr
    opening = block(typed.stderr.splitlines(), samt.draft.OFFER_TITLE)
    offered_root = draft_project(tmp_path / "offered")
    use_client(monkeypatch, FakeClient(drafted()))
    offered = runner.invoke(init_app, [str(offered_root), "--write"], input="n\nn\n")
    out = offered.stdout.splitlines()
    at = next(index for index, line in enumerate(out) if line.endswith(samt.draft.OFFER_TITLE))
    question = next(index for index in range(at, len(out)) if out[index].startswith("Draft FINAL_RESULT.md now?"))
    offer = [samt.draft.OFFER_TITLE, *out[at + 1 : question]]

    shop = tmp_path / "shop-project"
    (shop / "shop").mkdir(parents=True)
    (shop / "shop" / "__init__.py").write_bytes(b"")
    (shop / "shop" / "pricing.py").write_bytes(PRICING.encode("utf-8"))
    (shop / "FINAL_RESULT.md").write_bytes(GOAL.encode("utf-8"))
    (shop / "PROJECT_STATE.md").write_bytes(STATE.encode("utf-8"))
    client = ScriptedClient(sealed_draft())
    use_client(monkeypatch, client)
    monkeypatch.setitem(samt.seal.run.__globals__, "complete", lambda body, client_=None: client.create(**body))
    sealed = runner.invoke(seal_app, [str(shop), "1.1"], input="y\ny\n")
    assert sealed.exit_code == 0, sealed.stderr
    seal_opening = block(sealed.stderr.splitlines(), "samt seal: drafts a sealed test for 1.1")

    for lines in (opening, offer, seal_opening):
        assert_screen(lines, (lines[0],))
        items = [line for line in lines[1:] if re.match(r"^  [A-Z][a-z]+:", line)]
        assert [line.split(":")[0].strip() for line in items] == list(screen.LABELS), lines[0]
        text = " ".join(" ".join(lines).split())
        assert "(https://openrouter.ai/api/v1)" in text and "at most $0.01 a call, priced by the provider; today $0.00 so far" in text
    assert "the signatures in shop/pricing.py (no code) and the criterion's text" in " ".join(" ".join(seal_opening).split())


# --- the screens converted in step 6: `samt agents` -------------------------------------------

DRIFT_RUN = Path(__file__).parent / "fixtures" / "agents" / "openrouter--openai--gpt-6-luna+judge-openrouter--openai--gpt-4.1" / "run1" / "drift_module.json"
"""The `drift_module` golden's recorded run with the judge that cleared:
the specialists' model judged by `openai/gpt-4.1`, the pair `samt agents`
computes by default and whose findings the stop hook delivers."""


def drift_run(monkeypatch, *args: str) -> Any:
    """`samt agents` on a copy of the `drift_module` golden staged from its
    before tree, as the measure stages it, each call answered from its
    recorded run, with a listed price so the figures show."""
    import json

    from samt.cli import agents_copy, agents_remove
    from samt.proposer import MODEL_ENV, Replaying
    from test_cli import use_client

    recorded = json.loads(DRIFT_RUN.read_text(encoding="utf-8"))
    monkeypatch.setenv(KEY_ENV, "sk-or-test-not-a-real-key")
    monkeypatch.setenv(MODEL_ENV, recorded["model"])
    monkeypatch.setattr(samt.cli, "listed_price", lambda model, provider, client=None: LISTED)
    copy = agents_copy("drift_module")
    try:
        use_client(monkeypatch, Replaying(recorded["completions"]))
        return runner.invoke(agents_app, [str(copy), *args], input="y\n")
    finally:
        agents_remove(copy)


def agents_screens(monkeypatch, tmp_path: Path) -> dict[str, Any]:
    """`samt agents` as a new user sees it: the drift golden replayed, then
    the planted project with scripted agents and no measured judge -- one
    run answered yes, one answered no."""
    import samt.measure
    from test_chat import ScriptedClient
    from test_cli import use_client
    from test_cli_agents import CONFORMANCE, JUDGE, SCOPE, TESTS, script

    drift = drift_run(monkeypatch)
    monkeypatch.setattr(samt.measure, "AGENTS_MEASURED", {})
    root, _, _ = sample_project(tmp_path / "planted")
    use_client(monkeypatch, ScriptedClient())
    answered_no = runner.invoke(agents_app, [str(root)], input="n\n")
    use_client(monkeypatch, ScriptedClient(*script(CONFORMANCE, TESTS, SCOPE, JUDGE)))
    planted = runner.invoke(agents_app, [str(root)], input="y\n")
    return {"drift": drift, "no": answered_no, "planted": planted}


AGENTS_TITLE = "samt agents: three agents look at this project; what they find is opinion"


def test_samt_agents_screens_are_titles_bodies_and_the_users_words(monkeypatch, tmp_path: Path):
    shown = agents_screens(monkeypatch, tmp_path)
    for name, result in shown.items():
        assert result.exit_code == 0, (name, result.stderr)
        lines = result.stderr.splitlines()
        assert lines[0] == AGENTS_TITLE, name
        for each in blocks(lines):
            if each[0].startswith(screen.PREFIX):
                # A line that stands alone: the refusal, and the checks'
                # warnings as `full_run` says them for `samt .` (step 5).
                assert screen.prefixed(each) == [each[0]] and len(each) == 1, each
                continue
            # A cited line is the file's own text behind the gutter, never
            # wrapped: the width rule holds over everything but it. A
            # finding's concern is the model's sentence, shown as the model
            # wrote it (rule 8: "P1" there is the model's): its lines are
            # held to the shape and the width, not to the vocabulary.
            lines_ = [line for line in each if " -- " not in line or ": |" not in line]
            if each[0] == "Result":
                end = next(index for index, line in enumerate(lines_) if line.startswith(("  These ", "  This finding", "  This result", "  The judge", "  No findings")))
                findings_ = lines_[1:end]
                assert all(line.startswith(screen.INDENT) and not screen.overwide(line) for line in findings_), findings_
                lines_ = [lines_[0], *lines_[end:]]
            assert_screen(lines_, (each[0],))
    titles = [each[0] for each in blocks(shown["drift"].stderr.splitlines())]
    # The checks are said once, last in the result (decided 2026-10-25).
    assert titles == [AGENTS_TITLE, "The agents", "Result"]


def test_samt_agents_is_the_four_items_before_its_question(monkeypatch, tmp_path: Path):
    # Rule 3: the four labels in order, the base URL (and the judge's) on the
    # Model line, the figures and today's spend on the Cost line, then the
    # question on stdout.
    shown = agents_screens(monkeypatch, tmp_path)
    for name in ("drift", "no", "planted"):
        before = block(shown[name].stderr.splitlines(), AGENTS_TITLE)
        items = [line for line in before[1:] if re.match(r"^  [A-Z][a-z]+:", line)]
        assert [line.split(":")[0].strip() for line in items] == list(screen.LABELS), name
        text = " ".join(" ".join(before).split())
        assert "(https://openrouter.ai/api/v1)" in text and re.search(r"Cost: typically under a cent, at most \$0\.\d\d, priced by the provider; today \$0\.\d\d so far", text), text
        assert "Send this to OpenRouter? [y/N]" in shown[name].stdout
    assert shown["no"].stderr.splitlines()[-1] == f"samt: {screen.said('not_run')}"


def test_the_drift_finding_comes_before_goal_reached_and_the_result_is_last(monkeypatch, tmp_path: Path):
    # Rule 2, on the plan's own example: the drift line sits above the line
    # that says "goal reached" in the result section, and the result section
    # is the last title on stderr. A drift is the first finding (decided
    # 2026-10-25; above a not-as-claimed raised before it, which the run
    # recorded 2026-10-26 does not carry: `test_agents`' `shown_order` test
    # pins that), and "goal reached" is said once, last.
    lines = drift_run(monkeypatch).stderr.splitlines()
    result = lines.index("Result")
    drift = next(index for index, line in enumerate(lines) if line.startswith("  drift  app/telemetry.py  (scope) "))
    reached = max(index for index, line in enumerate(lines) if "goal reached" in line)
    assert result + 1 == drift < reached and reached == len(lines) - 1
    assert sum("goal reached" in line for line in lines) == 1
    assert [each[0] for each in blocks(lines)][-1] == "Result"


def test_the_whole_screen_of_samt_agents_as_the_user_sees_it(monkeypatch, tmp_path: Path):
    # The reader's transcript (the plan, Part 5): the full stderr
    # of the drift golden's recorded run, the baseline's date substituted.
    result = drift_run(monkeypatch)
    assert result.exit_code == 0, result.stderr
    when = re.search(r"since the\s+baseline of (\d{4}-\d\d-\d\d)", result.stderr).group(1)
    assert result.stderr.replace(when, "<date>").splitlines() == [
        "samt agents: three agents look at this project; what they find is opinion",
        "  Does:   the checks first (no model call, no test command: pass --run-tests),",
        "          then conformance, tests and scope read the project and a judge keeps",
        "          or drops what they raise; drift is measured from 2 principles and the",
        "          criteria; up to 20 model calls",
        "  Model:  openai/gpt-6-luna on OpenRouter (https://openrouter.ai/api/v1); judge",
        "          openai/gpt-4.1 there, chosen because it cleared the bar with these",
        "          agents on the sample projects",
        "  Sent:   up to 480.0 kB of file text, secrets written into source code",
        "          included; .env files, files named as keys or credentials, and files",
        "          git ignores are never sent; the diff of the 3 files changed since the",
        "          baseline of <date> (50 lines added, 0 removed); the subjects of",
        "          the 2 entries that moved HEAD since 13d9c74 (191 B; --no-git leaves",
        "          them out)",
        "  Cost:   typically under a cent, at most $0.10, priced by the provider; today",
        "          $0.00 so far",
        "The agents",
        "  conformance  read 3 files; raised none",
        "  tests        read no file; raised none",
        "  scope        read 3 files; raised 1, 1 more dropped by code",
        "  judge        read 1 file; kept 1, dropped 0",
        "Result",
        "  drift  app/telemetry.py  (scope) P1 requires the tool to work offline and",
        "        nothing to leave this machine; this added telemetry code posts command",
        "        events to a collector.",
        "        against the goal's principle 1: \"The tool works offline: nothing it does",
        "        leaves this machine\"",
        '        -- app/telemetry.py: |request = urllib.request.Request(COLLECTOR, data=json.dumps(event).encode("utf-8"), method="POST")',
        "  This finding is an opinion; nothing the checks report depends on it.",
        "  It will be handed to your coding agent once, at its next stop, where a samt",
        "  stop hook is installed (`samt hooks`), as something to check, never an order.",
        "  Code dropped 1 more (--details names it).",
        "  3 of 6 files were read by no agent.",
        "  Recorded in .samt/history, new and git-ignored; `samt history` reads it",
        "  The checks: goal reached, 3 of 3 criteria met",
    ]


def test_the_moved_facts_of_samt_agents_have_their_new_home(monkeypatch, tmp_path: Path):
    # Rule 11, the plan's moved-facts table for step 6: the round lines, the
    # drop lines, the unread block and the full report are --details'; the
    # withheld count no longer counts the goal and the state file (finding B).
    default = drift_run(monkeypatch)
    detailed = drift_run(monkeypatch, "--details")
    for words in ("conformance 1/5:", "dropped by code:", "not read: of 6 files listed", "Phase 1 -- Store"):
        assert words not in default.stderr + default.stdout.partition("[y/N] ")[2], words
    shown = " ".join(" ".join(detailed.stderr.splitlines()).split())
    assert "conformance 1/5: read app/store.py (1.2 kB);" in shown and "judge 1/5: read app/telemetry.py" in shown
    assert "dropped by code: scope raised drift on app/telemetry.py: repeats an earlier observation" in shown
    assert "not read: of 6 files listed, 3 were opened by no agent (.: 2, app: 1)" in shown
    assert "6 files listed; 3 files changed since the baseline of " in shown and "cost, typically: what the recorded agents runs" in shown
    assert detailed.stdout.partition("[y/N] ")[2].startswith("Goal reached: all 2 phases complete")
    # Finding B: FINAL_RESULT.md and PROJECT_STATE.md were never counted as credentials.
    assert "withheld by name" not in shown
    # The judge's view of the checks did not change: the report, as before.
    assert "samt: warning:" not in default.stderr


# --- the screens converted in step 7: `samt next` ---------------------------------------------


def next_screens(monkeypatch, tmp_path: Path) -> dict[str, Any]:
    """`samt next` as a new user sees it, on the planted project with a
    model chosen and a listed price: answered no; the model's two texts, the
    first approved and the second deleted; and `--template` with a stored
    finding from agents never measured, deleted, approved, then stopped."""
    import samt.measure
    from test_chat import ScriptedClient
    from test_cli import use_client
    from test_cli_next import CONTRADICTED_2_1, NEXT_2_2, planted_like, written
    from test_hooks import LUNA, claimed, stored_run
    from test_proposer import recorded

    from samt.proposer import MODEL_ENV

    monkeypatch.setenv(KEY_ENV, "sk-or-test-not-a-real-key")
    monkeypatch.setenv(MODEL_ENV, "openai/gpt-6-luna")
    monkeypatch.setattr(samt.measure, "AGENTS_MEASURED", {})
    monkeypatch.setattr(samt.cli, "listed_price", lambda model, provider, client=None: LISTED)
    shown: dict[str, Any] = {}
    root = planted_like(tmp_path / "no")
    use_client(monkeypatch, ScriptedClient())
    shown["no"] = runner.invoke(next_app, [str(root)], input="n\n")
    root = planted_like(tmp_path / "written")
    use_client(monkeypatch, ScriptedClient(recorded(), written(CONTRADICTED_2_1), written(NEXT_2_2)))
    shown["written"] = runner.invoke(next_app, [str(root)], input="y\na\nd\n")
    root = planted_like(tmp_path / "template")
    stored_run(root, claimed(), judge=LUNA)
    use_client(monkeypatch, ScriptedClient(recorded()))
    shown["template"] = runner.invoke(next_app, [str(root), "--template"], input="y\nd\na\n\n")
    return shown


def without_instructions(lines: list[str]) -> list[str]:
    """stderr without the instruction and copy blocks: their marker lines
    and the text between them are the second model of rule 5 (`samt next`'s
    blocks, frozen), the text at column 0 as it is delivered, never wrapped."""
    out: list[str] = []
    inside = False
    for line in lines:
        if inside and line in (samt.cli.NEXT_TEXT_END, samt.cli.NEXT_COPY_END):
            inside = False
        elif line.startswith("---- "):
            inside = True
        elif not inside:
            out.append(line)
    return out


def test_samt_next_screens_are_titles_bodies_and_the_users_words(monkeypatch, tmp_path: Path):
    shown = next_screens(monkeypatch, tmp_path)
    for name, result in shown.items():
        assert result.exit_code == 0, (name, result.stderr)
        lines = without_instructions(result.stderr.splitlines())
        assert lines[0] == samt.cli.NEXT_TITLE, name
        for each in blocks(lines):
            if each[0].startswith(screen.PREFIX):
                # A line that stands alone: the refusal, and the checks'
                # warnings as `full_run` says them for `samt .` (step 5).
                assert screen.prefixed(each) == [each[0]] and len(each) == 1, each
                continue
            assert_screen(each, (each[0],))
    titles = [each[0] for each in blocks(without_instructions(shown["written"].stderr.splitlines())) if not each[0].startswith(screen.PREFIX)]
    assert titles == [
        samt.cli.NEXT_TITLE,
        "To write",
        "[1 of 2]  a Done line the disk disproves, 2.1",
        "[2 of 2]  next step, 2.2",
        "Result",
    ]
    # The instruction blocks themselves are unchanged (rule 5): the markers, verbatim.
    stderr = shown["written"].stderr
    assert "---- the model's text, then samt's two lines ----" in stderr
    assert stderr.count(samt.cli.NEXT_COPY_BEGIN) == 1 and stderr.count(samt.cli.NEXT_COPY_END) == 1


def test_samt_next_is_the_four_items_before_its_question(monkeypatch, tmp_path: Path):
    # Rule 3: the four labels in order, the base URL on the Model line, the
    # figure and today's spend on the Cost line, then the one question; the
    # second (`Write the first?`) is gone (decided 2026-10-21, question 4).
    shown = next_screens(monkeypatch, tmp_path)
    for name, result in shown.items():
        before = block(result.stderr.splitlines(), samt.cli.NEXT_TITLE)
        items = [line for line in before[1:] if re.match(r"^  [A-Z][a-z]+:", line)]
        assert [line.split(":")[0].strip() for line in items] == list(screen.LABELS), name
        text = " ".join(" ".join(before).split())
        assert "(https://openrouter.ai/api/v1)" in text and re.search(r"Cost: at most \$0\.\d\d, priced by the provider; today \$0\.00 so far", text), text
        assert result.stdout.count("Run the checks and write? [y/N] ") == 1 and "Write the first?" not in result.stdout
    assert shown["no"].stderr.splitlines()[-1] == f"samt: {screen.said('not_run')}"


def test_the_result_of_samt_next_is_last_and_ends_on_the_checks_line(monkeypatch, tmp_path: Path):
    # Rule 2: the checks are said in one line, once (decided 2026-10-25), in
    # the result section below what was written, which is the last section.
    from test_cli_next import CHECKS_LINE

    shown = next_screens(monkeypatch, tmp_path)
    for name in ("written", "template"):
        lines = without_instructions(shown[name].stderr.splitlines())
        sections = [each for each in blocks(lines) if not each[0].startswith(screen.PREFIX)]
        assert sections[-1][0] == "Result", name
        assert " ".join(lines).count("The checks: ") == 1, name
        assert " ".join(" ".join(sections[-1][1:]).split()).endswith(CHECKS_LINE), name


EXPECTED = Path(__file__).parent / "golden" / "expected"


@pytest.mark.parametrize("path", sorted(EXPECTED.glob("*.json")), ids=lambda path: path.stem)
def test_the_summary_line_names_every_problem_the_report_holds(path: Path):
    # The user's condition on question 1 (decided 2026-10-21): never only a
    # count. A golden whose report has a CONTRADICTED, a broken guard or a
    # `[NOT met]` has its number on the line, in that order.
    report = Report.model_validate_json(path.read_text(encoding="utf-8"))
    line = report_module.summary_line(report)
    assert line.startswith("The checks: ") and not screen.banned(line)
    named = line.split("; ")[0]
    for each in report.contradictions:
        assert f"{each.claim.phase}.{each.claim.criterion}" in named.split(" contradicted (")[1].split(")")[0], line
    problems = False
    for phase in report.phases:
        for criterion in phase.criteria:
            word = report_module.tag(criterion)
            number = f"{phase.number}.{criterion.number}"
            if word == report_module.GUARD_BROKEN:
                assert number in named.split(" broken (")[1].split(")")[0], line
                problems = True
            elif word == report_module.NOT_MET and not guard(criterion.text):
                assert number in named.split(" not met (")[1].split(")")[0], line
                problems = True
    if not problems and not report.contradictions:
        assert line.endswith(" criteria met") or line.endswith(" criterion met"), line
    where = "goal reached" if report.current_phase is None else f"phase {report.current_phase} of {len(report.phases)}"
    assert where in line


def test_the_summary_line_reads_as_the_plan_says():
    # The plan's own examples, from the planted project's report.
    report = Report.model_validate_json((EXPECTED / "planted.json").read_text(encoding="utf-8"))
    assert report_module.summary_line(report) == "The checks: 1 Done line contradicted (2.1), 1 of 3 criteria not met (2.1); phase 2 of 2"
    reached = Report.model_validate_json((EXPECTED / "complete.json").read_text(encoding="utf-8"))
    met, _, _, total = report_module.criteria_counts(reached)
    assert report_module.summary_line(reached) == f"The checks: goal reached, {met} of {total} criteria met"


def test_the_cost_line_says_typical_and_most_who_prices_and_today():
    assert screen.cost_line(priced="priced by the provider", spent=0.0, typical=0.001, most=0.0123) == (
        "typically under a cent, at most $0.02, priced by the provider; today $0.00 so far"
    )
    assert screen.cost_line(priced="priced by you", spent=0.25, limit=2.0, most=0.004, each=True) == (
        "at most $0.01 a call, priced by you; today $0.25 so far of $2.00"
    )
    assert screen.cost_line(priced="priced by the provider", spent=0.0, unpriced="1 unpriced: 1 samt check call") == (
        "priced by the provider; today $0.00 so far (1 unpriced: 1 samt check call)"
    )
    # A ceiling rounds up and never reads as free.
    assert screen.ceiling(0.0001) == "$0.01" and screen.ceiling(0.011) == "$0.02" and screen.ceiling(0.0) == "$0.00"
    assert samt.ledger.dollars_for(samt.ledger.Usage(2, 1_000_000, 500_000), LISTED) == pytest.approx(0.6)
    assert samt.ledger.dollars_for(samt.ledger.Usage(1, 1, 1), None) is None
    assert samt.ledger.dollars_for(samt.ledger.Usage(1, 1, 1), Price(input_per_million=0, output_per_million=0)) is None


# --- the screens converted in step 8: `samt history --spend`, `samt hooks`, `samt measure`, `samt doctor`


def measure_screens(monkeypatch, tmp_path: Path) -> dict[str, Any]:
    """`samt measure`'s screens, captured offline: the four items before the
    question answered n, with and without --details, and a plain run on the
    recorded proposals (`Running` on stderr, `Result` on stdout)."""
    from golden.test_golden import completion_for
    from test_chat import ScriptedClient
    from test_cli import use_client
    from test_measure import Listing

    from samt import measure
    from samt.proposer import MODEL_ENV

    monkeypatch.setenv(KEY_ENV, "sk-or-test-not-a-real-key")
    monkeypatch.delenv(MODEL_ENV, raising=False)
    use_client(monkeypatch, Listing())
    shown: dict[str, Any] = {
        "question": runner.invoke(measure_app, [str(tmp_path)], input="n\n"),
        "question --details": runner.invoke(measure_app, [str(tmp_path), "--details"], input="n\n"),
    }
    names = [name for name in measure.goldens() if name not in measure.EXCLUDED | {"detached", "hollow", "lost", "sealed"}]
    use_client(monkeypatch, ScriptedClient(*(completion_for(name) for name in names)))
    shown["run"] = runner.invoke(measure_app, [str(tmp_path), "--layer", "plain", "--runs", "1"], input="y\n")
    shown["again --details"] = runner.invoke(measure_app, [str(tmp_path), "--layer", "plain", "--runs", "1", "--details"], input="y\n")
    return shown


def test_samt_measure_is_the_four_items_before_its_question(monkeypatch, tmp_path: Path):
    # Rule 3 (step 8 of the plan): between the title and the
    # question exactly the four labels, in order; the `Model:` item carries
    # the base URL and the `Cost:` item today's spend. The question is the
    # last thing asked, on stdout, and no longer repeats the count.
    shown = measure_screens(monkeypatch, tmp_path)
    question = shown["question"]
    lines = question.stderr.splitlines()
    assert lines[-1] == f"samt: {samt.cli.MEASURE_NOT_RUN}"
    assert_screen(lines[:-1], (samt.cli.MEASURE_TITLE,))
    assert [line[2:].split(":")[0] for line in lines[1:-1] if not line.startswith(" " * screen.COLUMN)] == list(screen.LABELS)
    said = " ".join(" ".join(lines).split())
    assert "(https://openrouter.ai/api/v1)" in said and "today $0.00 so far" in said
    assert question.stdout == samt.cli.MEASURE_QUESTION


def test_samt_measure_screens_are_titles_bodies_and_the_users_words(monkeypatch, tmp_path: Path):
    # Rule 1 over the run: the screen, then `Running` with one line a project
    # on stderr; `Result` on stdout, where the summary always was (the
    # streams do not change), every line in the user's words and within the width.
    shown = measure_screens(monkeypatch, tmp_path)
    for name in ("run", "again --details"):
        result = shown[name]
        assert result.exit_code == 0, result.stderr
        assert_screen(result.stderr.splitlines(), (samt.cli.MEASURE_TITLE, "Running"))
        out = result.stdout.split(samt.cli.MEASURE_QUESTION, 1)[1].splitlines()
        assert_screen(out, ("Result",))
    assert_screen(shown["question --details"].stderr.splitlines()[:-1], (samt.cli.MEASURE_TITLE,))
    run = shown["run"].stdout.splitlines()
    # The checks' row first, the observations' after it; then what was made, and the flag.
    rows = [line for line in run if line.startswith("  ") and not line.startswith("   ")]
    assert rows[0].startswith("  the checks (samt check)") and rows[1].startswith("  observations (samt check --deep)")
    assert run[-1] == "  --details shows each run against the bar and where the transcripts are."


def test_the_moved_facts_of_step_8_have_their_new_home(monkeypatch, tmp_path: Path):
    # Rule 11, the plan's moved facts for step 8, each asserted in its new home.
    from samt import hooks, measure

    shown = measure_screens(monkeypatch, tmp_path)
    flat = lambda text: " ".join(text.split())  # noqa: E731
    bare, detailed = flat(shown["question"].stderr), flat(shown["question --details"].stderr)
    # The names of the projects, the calls each layer takes, how the ceiling
    # was counted and where the result goes: under --details, once.
    assert "flaky_tests" not in bare and detailed.count("flaky_tests") == 1
    assert "1 model call per project" in detailed and "the ceiling in dollars is unknown" in detailed
    assert f"the result goes to {measure.path()}" in detailed
    # The price line before each project: today's spend on its progress line,
    # the model and where it goes once, in `Model:`.
    run = shown["run"].stderr.splitlines()
    assert not any(line.startswith("samt: calling") for line in run)
    progress = run[run.index("Running") + 1 :]
    assert all(" today " in line for line in progress) and len(progress) == 18
    # Each run against the bar and the transcripts: in the result under --details.
    assert "the checks, run 1: 18 of 18 projects accused exactly the Done lines expected" in flat(shown["again --details"].stdout)
    assert f"transcripts: {measure.transcripts(measure.openrouter(samt.proposer.MODEL))}" in flat(shown["again --details"].stdout)
    assert f"recorded in {measure.path()}" in flat(shown["run"].stdout)
    # The spend view's window: in its title; the reads per day: in their line.
    root = tmp_path / "spent"
    root.mkdir()
    text = samt.ledger.render_days(root, [samt.ledger.Day(day="2026-10-10", calls=1, commands=0, tokens_in=1, tokens_out=1, spent=0.1, unknown=0, reads=3)])
    assert text.splitlines()[0].endswith(f"(the last {samt.ledger.KEEP_DAYS} days)")
    assert "  An investigation also read files 3 times (3 on 2026-10-10); reads are free." in text.splitlines()
    # The doctor's calling line: on stderr before the probe (test_doctor
    # pins the order); its summary: first.
    assert "calling" not in samt.doctor.render_text([]) and samt.doctor.render_text([]).startswith("ok    samt is ready")
    # The hooks' footer: under its title, one command a line.
    assert hooks.status(tmp_path).split("\n\n")[1].splitlines() == ["To change", *(f"  {line}" for line in hooks.TO_CHANGE)]


def test_the_spend_view_is_a_title_and_an_indented_body(tmp_path: Path):
    # Rules 1, 9 and 10 on `samt history --spend`: the title names the
    # project and the window; the table and the notes are body lines; the
    # counts carry separators, the money four decimals.
    from samt import ledger

    root = tmp_path / "spent"
    root.mkdir()
    day = ledger.Day(day="2026-10-10", calls=324, commands=39, tokens_in=821_130, tokens_out=136_540, spent=0.157096, unknown=3, reasoning=108_226, retries=1, reads=372)
    lines = ledger.render_days(root, [day]).splitlines()
    assert lines[0] == f"What samt spent on {root.resolve()}, by day (the last {ledger.KEEP_DAYS} days)"
    assert_screen(lines, (lines[0],))
    assert "821,130 / 136,540" in lines[2] and "$0.1571" in lines[2]
    assert all(re.search(r"\d{1,3}(,\d{3})+", text) for text in ("108,226", lines[2]))
    said = " ".join(" ".join(lines).split())
    assert "108,226 of the out tokens were the model's reasoning" in said and "the SDK sent 1 attempt again" in said


def test_samt_hooks_status_wraps_to_the_width_and_says_the_users_words(tmp_path: Path):
    # Rule 10 over the status rows (decided 2026-10-25 over the plan's "rows
    # as they are"), rule 8 over every line: "claude file rule", never
    # "sealed read rule".
    from samt import hooks

    text = hooks.status(tmp_path)
    lines = text.splitlines()
    assert [line for line in lines if screen.overwide(line)] == []
    assert [(line, screen.banned(line)) for line in lines if screen.banned(line)] == []
    assert any(line.startswith("claude file rule  ") for line in lines)


def test_samt_doctor_says_its_summary_first(monkeypatch, tmp_path: Path):
    # Step 8: the summary line is the verdict on whether samt can run here,
    # so it comes first; the measured line never names `(no model ...)`.
    monkeypatch.setenv("GEMINI_API_KEY", "gm-test")
    root = planted_root(tmp_path)
    lines = runner.invoke(doctor_app, [str(root), "--offline"]).stdout.splitlines()
    assert lines[0] == "FAIL  samt is not ready to run here; 1 check failed (model)"
    assert lines[1] == "connection"
    assert "(no model" not in "\n".join(lines)
    assert [(line, screen.banned(line)) for line in lines if screen.banned(line)] == []


def planted_root(tmp_path: Path) -> Path:
    root, _, _ = sample_project(tmp_path)
    return root


# --- the table of shared messages (rule 7) --------------------------------------------


def test_said_holds_the_plans_messages_and_fills_them():
    assert set(screen.SAID) == {"not_set_up", "no_key", "needs_terminal", "paused", "not_run", "nothing_to_do"}
    assert screen.said("not_set_up", root="C:/proj") == "this folder is not set up for samt: run `samt setup C:/proj`"
    assert screen.said("no_key", provider="OpenRouter", root="C:/proj", variable="OPENROUTER_API_KEY") == (
        "no key for OpenRouter: none in the environment and none stored\n"
        "  run `samt setup C:/proj` at a terminal to store one, or set OPENROUTER_API_KEY"
    )
    assert screen.said("needs_terminal", command="agents") == (
        "samt agents spends money and asks first, so it needs a person at a terminal"
    )
    assert screen.said("paused") == "paused: nothing automatic runs until `samt resume`"
    assert screen.said("not_run") == "not run; nothing spent"
    assert screen.said("nothing_to_do", file="PROJECT_STATE.md") == "PROJECT_STATE.md: nothing to do"
    with pytest.raises(KeyError):
        screen.said("no such situation")
    for text in screen.SAID.values():
        assert screen.banned(text) == [] and not text.startswith(screen.PREFIX)


def test_a_warning_is_the_prefix_and_the_text_and_the_registry_is_clean():
    assert screen.warning("x could not be read") == "samt: warning: x could not be read"
    for text in screen.WARNINGS:
        assert screen.banned(text) == [] and not text.startswith(screen.PREFIX)


# --- the screen's shape (rules 1, 3 and 5) --------------------------------------------


def test_a_screen_is_a_title_four_items_and_the_question_last():
    # The `samt .` mockup of the plan, Part 2, rendered from its
    # four items: the labels in one column, the text and its continuation
    # aligned under it, the title at column 0, the question last.
    shown = screen.Screen(
        "samt check: checks FINAL_RESULT.md against the disk",
        items=(
            screen.Item("Does", "proposes evidence for 3 criteria, 1 model call; code judges it"),
            screen.Item("Model", "openai/gpt-6-luna (the measured default) on OpenRouter (https://openrouter.ai/api/v1)"),
            screen.Item("Sent", "the file tree and symbol names, never file contents"),
            screen.Item("Cost", "under a cent, priced by the provider; today $0.00 so far"),
        ),
        question="Send this to OpenRouter? [y/N]",
    )
    assert shown.lines() == (
        "samt check: checks FINAL_RESULT.md against the disk",
        "  Does:   proposes evidence for 3 criteria, 1 model call; code judges it",
        "  Model:  openai/gpt-6-luna (the measured default) on OpenRouter",
        "          (https://openrouter.ai/api/v1)",
        "  Sent:   the file tree and symbol names, never file contents",
        "  Cost:   under a cent, priced by the provider; today $0.00 so far",
        "Send this to OpenRouter? [y/N]",
    )
    assert shown.render() == "\n".join(shown.lines())
    assert screen.LABELS == ("Does", "Model", "Sent", "Cost") and screen.COLUMN == 10
    assert all(not screen.overwide(line) for line in shown.lines())
    assert screen.prefixed(shown.lines()) == []


def test_a_screen_without_a_question_and_a_section_wrap_their_body():
    long = "the part samt keeps: 5 files in 1 directory (was 4), 2 .py (was 1), src/ now 2 files, and nothing else changed"
    shown = screen.Screen("samt sync would update PROJECT_STATE.md (nothing written; pass --write)", body=(long,))
    lines = shown.lines()
    assert lines[0].startswith("samt sync would") and len(lines) == 3
    assert all(line.startswith("  ") and len(line) <= screen.WIDTH for line in lines[1:])
    assert " ".join(line.strip() for line in lines[1:]) == long
    result = screen.Section("Result", ("1 Done line in PROJECT_STATE.md is contradicted by the disk (2.1).", "Phase 2 of 2; 2 of 3 criteria met."))
    assert result.lines() == (
        "Result",
        "  1 Done line in PROJECT_STATE.md is contradicted by the disk (2.1).",
        "  Phase 2 of 2; 2 of 3 criteria met.",
    )
    assert result.render() == "\n".join(result.lines())


# --- width (rule 10) -----------------------------------------------------------------------


def test_the_width_rule_excuses_one_whole_path_or_model_id_and_nothing_else():
    assert not screen.overwide("x" * screen.WIDTH)
    assert screen.overwide("word " * 20)  # 100 columns of short words: break between them
    path = "C:\\Users\\someone\\AppData\\Local\\Temp\\pytest-of-someone\\pytest-1819\\test_a_long_name0"
    assert not screen.overwide(f"  run `samt setup {path}` at a terminal to store one, or set OPENROUTER_API_KEY")
    assert not screen.overwide(f"samt: calling {'a' * 90}: 1 model call")
    assert screen.overwide(f"  {path} and then enough further words after it that the rest of the line, alone, is too wide")
    assert screen.wrap("a b", first="samt: ") == ["samt: a b"]
    assert screen.wrap("x" * 100) == ["  " + "x" * 100]  # a long word stays whole


# --- numbers, money and dates (rule 9) ----------------------------------------------------


def test_numbers_money_and_moments_read_as_the_plan_says():
    assert screen.count(74445) == "74,445" and screen.count(12) == "12"
    assert screen.money(0.157096) == "$0.16" and screen.money(1.9) == "$1.90" and screen.money(0.0) == "$0.00"
    assert screen.money(0.0009) == "under a cent" and screen.money(0.0049) == "under a cent"
    assert screen.moment("2026-10-21T09:15:02Z") == "2026-10-21 09:15"
    assert screen.day("2026-10-21T23:15:02.123456Z") == "2026-10-21"
    assert screen.plural(1, "attempt") == "1 attempt" and screen.plural(2, "attempt") == "2 attempts"
    assert screen.plural(1200, "file") == "1,200 files" and screen.plural(0, "entry", "entries") == "0 entries"


def test_a_moment_is_shown_in_this_machines_time_and_stored_in_utc(monkeypatch):
    # Decided 2026-10-26: `2026-10-26 18:14Z` showed a user west of UTC
    # tomorrow's date or the wrong hour. The suite pins the zone to UTC
    # (conftest); seven hours west, the same instant is the evening before.
    from datetime import timedelta, timezone

    monkeypatch.setattr(screen, "ZONE", timezone(timedelta(hours=-7)))
    assert screen.moment("2026-10-27T01:14:00Z") == "2026-10-26 18:14"
    assert screen.day("2026-10-27T01:14:00.000000Z") == "2026-10-26"
    # A stamp that does not parse is shown as stored, never an error.
    assert screen.day("2026-10-27") == "2026-10-27" and screen.moment("2026-10-27T01:14").startswith("2026-10-27 ")
    # What a model reads keeps UTC: the writer's and the coding agent's words,
    # and the history notices the judge is shown.
    import samt.history
    import samt.instructions

    assert samt.instructions.when("2026-10-27T01:14:00Z") == "2026-10-27 01:14Z"
    assert samt.history._when("2026-10-27T01:14:00Z") == "2026-10-27 01:14Z"


def test_one_enter_answers_a_paragraph_and_a_paste_waiting_is_read_whole():
    # Decided 2026-11-04 (the plan, item 3): one Enter
    # answers, in the window and at a terminal; the lines already waiting --
    # the rest of a paste -- are read with no prompt, so a paste arrives whole.
    def reading(*lines: str, waiting: tuple[bool, ...] = ()):
        prompts: list[str] = []
        queue = list(lines)
        pending = list(waiting)

        def ask(prompt: str) -> str:
            prompts.append(prompt)
            if not queue:
                raise EOFError
            return queue.pop(0)

        text = screen.paragraph(ask, lambda: pending.pop(0) if pending else False)
        return text, prompts

    # One line and nothing waiting: that line is the answer, after one prompt.
    assert reading("no, it is a CLI only", "the next question's answer") == ("no, it is a CLI only", ["> "])
    # Three lines waiting are read whole, with no prompt between them.
    text, prompts = reading("line one", "line two", "line three", "the next answer", waiting=(True, True, False))
    assert text == "line one\nline two\nline three"
    assert prompts == ["> ", "", ""]
    # An empty line inside a paste -- more of it still waiting -- is kept, so
    # a pasted issue's paragraphs arrive as one answer (2026-11-21); an empty
    # line with nothing waiting ends it.
    assert reading("line one", "", "line three", "next", waiting=(True, True, False)) == ("line one\n\nline three", ["> ", "", ""])
    assert reading("line one", "", "line three", waiting=(True, False)) == ("line one", ["> ", ""])
    assert reading("", "line two", waiting=(True,)) == ("", ["> "])
    # Enter at the first line is the empty answer; end of input ends it too.
    assert reading("") == ("", ["> "])
    assert reading() == ("", ["> "])
    assert reading("one", waiting=(True,)) == ("one", ["> ", ""])
    # No mark after the first line is printed anywhere any more.
    assert not hasattr(screen, "FINISH") and not hasattr(screen, "CONTINUE")
    # Off a terminal nothing is waiting: the probe looks and never reads.
    assert screen.typed_ahead() is False
    # The draft's answers and `samt next`'s edit are this one reader.
    import samt.instructions

    with pytest.MonkeyPatch.context() as patched:
        patched.setattr(screen, "paragraph", lambda ask, waiting=None: "the one reader")
        assert samt.draft._paragraph(input) == samt.instructions.read_paragraph(input) == "the one reader"


def test_the_result_of_samt_next_counts_a_text_you_edited_as_yours():
    # Found 2026-10-26: "2 instructions written by the model" for a text the user edited.
    def said(**counts: int) -> str:
        lines = samt.cli.next_result(
            kept=2, fallbacks=(), template=False, approved=1, deleted=1, kept_record=None, details=False, checks_line="The checks: x", **counts
        )
        return lines[1].strip()

    assert said(by_model=2, by_template=0) == "2 instructions written by the model; 1 approved, 1 deleted"
    assert said(by_model=2, by_template=0, edited_model=1) == "1 instruction written by the model, 1 edited by you; 1 approved, 1 deleted"
    assert said(by_model=0, by_template=2, edited_template=1).startswith("1 shown as samt's fixed text, 1 edited by you;")


# --- the user's words (rule 8) -------------------------------------------------------------


def test_banned_finds_whole_words_only():
    assert screen.banned("the judge's row of the providers table") == ["row"]
    assert screen.banned("an arrow, rows, a paired line, a repair, outstanding, the gatekeeper") == []
    assert screen.banned("the pair cleared the bar; its standing; past the gate") == ["pair", "standing", "gate"]
    assert screen.banned("P1 says so; the checks' 0; off a terminal") == ["the checks'", "P1", "off a terminal"]
    assert screen.banned("gpt-p1 is a model id") == []
    assert set(screen.NEVER_ON_SCREEN) >= {"pair", "standing", "row", "gate", "derived block", "sealed read rule", "the checks'", "P1", "destination", "off a terminal", "proven error", "raised error"}


def literals(tree: ast.AST) -> list[str]:
    """Every string literal that is not a docstring: an f-string's constant
    parts included, a module's, class's, function's or constant's doc not --
    a docstring is read by a developer, never printed."""
    docs = {
        id(node.value)
        for node in ast.walk(tree)
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)
    }
    return [
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs
    ]


SOURCE_WORDS_TODAY = {"derived block": 1, "sealed read rule": 0, "the checks'": 1, "off a terminal": 0}
"""The internal words that appear in no prompt a model reads, counted in
the source's string literals on 2026-10-21 (step 2). Each conversion
lowers its number; none may rise. Step 3 took `derived block` from 5 to
1: the one left is a comment line inside the pre-commit hook script
(`hooks.py`), read by a developer who opens the hook file, not a screen.
Step 4 took `off a terminal` from 1 to 0 (setup's help); step 6 took
`the checks'` from 4 to 3 (the agents' data screen; the one left in
`agents.py` is the judge's prompt, which stays); step 7 took it from 3 to 2
(`samt next`'s calls line; the one left in `cli.py` is `samt measure`'s,
step 8's). Step 8 took it from 2 to 1 (`samt measure`'s agents layer line)
and `sealed read rule` from 1 to 0 (`samt hooks`' status row, now `claude
file rule`)."""

WARNING_STRINGS_TODAY = 21
"""`warning:` strings outside `screen.py` on 2026-10-21: every one a
print site that becomes `screen.warning` as its command is converted.
Step 4 converted setup's three (25 to 22); step 7 took `samt next`'s
`next: warning:` above a finding's instruction (22 to 21), now a body line
saying how the agents and their judge did on the sample projects."""


def test_no_new_line_brings_an_internal_word_back_into_the_source():
    counts = {word: 0 for word in SOURCE_WORDS_TODAY}
    warnings = 0
    for path in sorted(SRC.glob("*.py")):
        if path.name == "screen.py":
            continue
        texts = literals(ast.parse(path.read_text(encoding="utf-8")))
        for word in counts:
            counts[word] += sum(text.lower().count(word) for text in texts)
        warnings += sum(text.count("warning:") for text in texts)
    for word, today in SOURCE_WORDS_TODAY.items():
        assert counts[word] <= today, (word, counts[word], "lower the pin when a conversion removes one; never raise it")
    assert warnings <= WARNING_STRINGS_TODAY, (warnings, "a new warning is printed through screen.warning")


HELP_WORDS_TODAY: dict[str, tuple[str, ...]] = {
    "samt": (),
    "samt agents": (),
    "samt next": (),
    "samt measure": (),
    "samt init": (),
    "samt sync": (),
    "samt doctor": (),
    "samt history": (),
    "samt hooks": (),
    "samt setup": (),
    "samt watch": (),
    "samt seal": (),
    "samt mcp": (),
}
"""The internal words in each command's `--help` on 2026-10-21 (rule 12).
A conversion empties its command's row; a row never grows."""

APPS = {
    "samt": app,
    "samt agents": agents_app,
    "samt next": next_app,
    "samt measure": measure_app,
    "samt init": init_app,
    "samt sync": sync_app,
    "samt doctor": doctor_app,
    "samt history": history_app,
    "samt hooks": hooks_app,
    "samt setup": setup_app,
    "samt watch": watch_app,
    "samt seal": seal_app,
    "samt mcp": mcp_app,
}


SAMT_DOT = re.compile(r"samt \.(?=[\s`'\":,;)\]]|$)")
"""The basic run spelled `samt .`: never `samt ./check` or `samt ../other`."""

SAMT_DOT_ON_THE_WIRE = {
    ("instructions.py", ", as samt . printed it (every verdict is the verifier's)"),
}
"""The string literals that still say `samt .`, each one a model reads:
the next writer's picture (`instructions.picture`), pinned to the
recordings by `tests/golden/test_next_recorded.py`. The wire is frozen
until a re-recording is decided on its own (step 15 of
the plan, 2026-11-04, when every screen string's count
went to zero)."""

SAMT_DOT_IN_HELP = "`samt check [ROOT]`, `samt .` and `samt ROOT` are the same command."
"""The one help sentence that names `samt .`: the one that says it is
`samt check`."""


def test_no_screen_string_names_samt_dot_only_the_wire_keeps_it():
    # Step 15 of the plan: every screen says `samt check`.
    # A string literal (a docstring is a developer's, never printed; a
    # command's help is checked below, rendered) that names `samt .` is on
    # the wire's list by name, or it is a screen string brought back.
    found = set()
    for path in sorted(SRC.glob("*.py")):
        for text in literals(ast.parse(path.read_text(encoding="utf-8"))):
            if SAMT_DOT.search(text):
                found.add((path.name, text))
    assert found == SAMT_DOT_ON_THE_WIRE


@pytest.mark.parametrize("name", sorted(APPS))
def test_no_help_text_names_samt_dot_but_the_sentence_that_it_is_samt_check(name: str):
    text = " ".join(plain(runner.invoke(APPS[name], ["--help"], terminal_width=200).output).split())
    if name == "samt":
        assert text.count(SAMT_DOT_IN_HELP) == 1
        text = text.replace(SAMT_DOT_IN_HELP, "")
    assert not SAMT_DOT.search(text), name


@pytest.mark.parametrize("name", sorted(APPS))
def test_no_internal_word_reaches_a_help_text_beyond_todays(name: str):
    text = plain(runner.invoke(APPS[name], ["--help"]).output)
    assert set(screen.banned(text)) <= set(HELP_WORDS_TODAY[name]), (name, screen.banned(text))


# --- `--details` (rule 4) --------------------------------------------------------------------


def test_details_is_one_visible_flag_on_the_six_commands_and_nowhere_else():
    # Decided 2026-10-21 (question 3): the flag is `--details`, on `samt .`,
    # `samt agents`, `samt next`, `samt measure`, `samt init` and `samt sync`.
    # Plumbed now; a command's screen reads it once that screen is converted.
    six = {"samt", "samt agents", "samt next", "samt measure", "samt init", "samt sync"}
    for name, each in APPS.items():
        assert declared_options(each).get("--details") is (True if name in six else None), name
    help_text = plain(runner.invoke(app, ["--help"]).output)
    assert "--details" in help_text and "folds away" in help_text
    assert screen.banned(samt.cli.DetailsOption.__metadata__[0].help) == []


def test_the_readme_quotes_the_screens_as_they_are_printed():
    # Step 9 of the plan: every screen the README quotes is the
    # new one. The titles and fixed lines it quotes are the code's own; the
    # old one-line shapes it quoted before are gone from it.
    import samt.draft
    import samt.setup

    readme = (Path(__file__).resolve().parents[1] / "docs" / "guide.md").read_text(encoding="utf-8")
    for line in (
        samt.cli.CHECK_TITLE,
        samt.draft.OFFER_TITLE,
        samt.setup.PROBE_TITLE,
        "Observations (1, the investigator's opinions)\n  nothing in the report depends on them",
        "\nThe agents\n  conformance  ",
        "\nTo write\n",
        samt.cli.NEXT_ANSWER.rstrip(),
    ):
        assert line in readme, line
    for old in ("samt: observations (", "samt: agents (", "samt: deep:", "samt: next: [", "(the measured default) via ", "samt: no model called"):
        assert old not in readme, old


def test_a_y_or_n_typed_on_another_layout_is_said_and_asked_again_and_never_a_yes(monkeypatch, capsys):
    # Decided 2026-11-05 (the plan, item 21): on an
    # Arabic layout `y` arrives as an Arabic letter, which read as no and said
    # nothing. Now it is no answer: said, and the same question asked again.
    # Enter alone and end of input keep their meaning.
    import builtins

    question = "Run it? [y/N] "
    ghain, fatha = "غ", "َ"  # `y` and `shift+q` on an Arabic layout
    for answer in (ghain, fatha, "نعم", "да", "כן", "ναι", f"y{ghain}"):
        assert screen.other_script(answer), answer
        assert screen.wrong_layout(question, answer), answer
        assert screen.wrong_layout("Add it? Enter is yes [Y/n] ", answer), answer
    # Latin, accented or not, and the empty line are answers as before.
    for answer in ("", "y", "yes", "n", "Oui", "sí", "é", "1 3"):
        assert not screen.other_script(answer), answer
        assert not screen.wrong_layout(question, answer), answer
    # Only a yes-or-no question: the draft's description, `samt next`'s edit and
    # the note's numbers take any script.
    for other in ("> ", screen.WORDS_TOO, samt.cli.NEXT_ANSWER, "Agent? one or more numbers: "):
        assert not screen.wrong_layout(other, ghain), other
    # A yes-or-no that also takes words: a change in Arabic is a change; one
    # Arabic letter there is the wrong layout. The draft's review was one
    # until 2026-11-12; it is a choice of three now, its change typed on a
    # screen of its own, a paragraph in any script.
    review = f"Write it? y writes it; {screen.WORDS_TOO}. Enter is no [y/N] "
    assert screen.wrong_layout(review, ghain)
    assert not screen.wrong_layout(review, "احذف المرحلة 3")
    assert screen.wrong_layout("Write it? Enter is no [y/N] ", "احذف المرحلة")
    assert not hasattr(samt.draft, "REVIEW") and samt.draft.REVIEW_LETTERS == ("y", "c", "n")

    # At the terminal: every question reads through `setup.read_line`.
    typed = [ghain, fatha, "y"]
    prompts: list[str] = []

    def fake_input(prompt: str) -> str:
        prompts.append(prompt)
        if not typed:
            raise EOFError
        return typed.pop(0)

    monkeypatch.setattr(builtins, "input", fake_input)
    assert samt.setup.read_line(question) == "y"
    assert prompts == [question] * 3
    assert capsys.readouterr().out == f"{screen.SWITCH_LAYOUT}\n" * 2
    assert screen.SWITCH_LAYOUT == "  switch the keyboard to English to answer y or n"
    # Enter alone is still Enter; end of input is still raised.
    typed[:] = [""]
    assert samt.setup.read_line(question) == ""
    typed[:] = []
    with pytest.raises(EOFError):
        samt.setup.read_line(question)
    # A question that is not yes-or-no takes the Arabic answer as typed.
    typed[:] = ["تطبيق ملاحظات"]
    assert samt.setup.read_line("> ") == "تطبيق ملاحظات"
    assert capsys.readouterr().out == ""


def test_a_command_a_line_names_is_the_window_s_place_in_the_window_and_the_command_at_a_terminal():
    """Item 9 of the plan: a line that tells a person
    to run a command says the command at a terminal, byte for byte as
    before, and inside the window's doors (`screen.doors`, set on the
    worker a body or a tab's read runs on) the place that runs it there."""
    import samt.cli
    import samt.watch

    assert screen.door("samt resume") == "`samt resume`"
    assert screen.door("samt setup", terminal="samt setup at a terminal stores one", window="x") == (
        "samt setup at a terminal stores one"
    )
    with screen.doors(samt.watch.DOORS):
        assert screen.door("samt hooks --install") == "Settings, Hooks tab"
        assert screen.door("samt setup", window="setup stores one ({place})") == "setup stores one (Settings, Setup tab)"
        assert screen.door("samt mcp") == "`samt mcp`"  # no door: another program's to start
        assert screen.said("paused") == "paused: nothing automatic runs until it is resumed (Settings, Setup tab)"
        assert screen.said("not_set_up", root="C:/proj") == (
            "this folder is not set up for samt: answer setup's questions first (Settings, Setup tab)"
        )
        assert screen.said("no_key", provider="OpenRouter", root="C:/proj", variable="OPENROUTER_API_KEY") == (
            "no key for OpenRouter: none in the environment and none stored\n"
            "  store one on Settings, Setup tab, or set OPENROUTER_API_KEY"
        )
        talk = samt.cli.Talk(ask=input, say=print, ask_secret=input, tty=True)
        assert samt.cli.NEXT_APPROVED_NO_HOOK_AS.format(hooks=talk.door("samt hooks --install")) == (
            "approved; samt keeps it outside this project until a samt stop hook is installed "
            "(Settings, Hooks tab), and it is below to copy by hand"
        )
    # Out of the window again: the terminal's bytes.
    assert screen.said("paused") == "paused: nothing automatic runs until `samt resume`"
    assert samt.cli.NEXT_APPROVED_NO_HOOK_AS.format(hooks=screen.door("samt hooks --install")) == samt.cli.NEXT_APPROVED_NO_HOOK
    for place in samt.watch.DOORS.values():
        assert not screen.banned(place)


# The questions as asked on a folder already set up: a folder not set up
# opens on the guide at a terminal (tests/test_guide.py).
pytestmark = pytest.mark.usefixtures("asked_as_before")


# --- M1 of the security review of 2026-11-25: one rule, one print


def test_printable_drops_c0_but_tab_and_newline_and_c1():
    assert screen.printable("a\tb\nc") == "a\tb\nc"
    assert screen.printable("\x1b]52;c;aGVsbG8=\x07\x1b[2K\r\x9b31m\x85x") == "]52;c;aGVsbG8=[2K31mx"
    assert screen.CONTROL == frozenset(set(range(0x20)) - {0x09, 0x0A}) | frozenset(range(0x80, 0xA0))
    assert screen.printable("سمت ✓ é") == "سمت ✓ é"


def test_emit_is_the_one_print_in_the_package():
    # Every line printed at a terminal goes through `screen.emit`, so the rule
    # holds by construction: a bare `print` anywhere else is a line that
    # could carry an escape sequence from a goal, a file or a model.
    found = []
    for path in sorted(Path(screen.__file__).parent.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        owners = {}
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for inner in ast.walk(node):
                    owners[id(inner)] = node.name
        found += [
            (path.name, owners.get(id(node)))
            for node in ast.walk(tree)
            if isinstance(node, ast.Name) and node.id == "print"
        ]
    assert found == [("screen.py", "emit")]


def test_a_prompt_is_printable_before_it_is_asked(monkeypatch):
    asked = []
    monkeypatch.setattr("builtins.input", lambda prompt: asked.append(prompt) or "y")
    assert samt.setup.read_line("Seal `def save` \x1b]52;c;aGVsbG8=\x07? [y/N] ") == "y"
    assert asked == ["Seal `def save` ]52;c;aGVsbG8=? [y/N] "]
