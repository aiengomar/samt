"""One command, three exit codes, and no network anywhere in these tests.

The real `propose` runs end to end: only `proposer.make_client` is swapped for
a factory returning the fake client from tests/test_proposer.py, loaded with
the recorded response. `OPENROUTER_API_KEY` is removed for every test, so a
missed seam fails on credentials rather than reaching OpenRouter.

Two projects share the one fixture. The planted one (the sample project as
recorded, with a lie in its Done section) must exit 1 and shout. The honest
one — the same project with the lie made true — must exit 0. Anything that
stops a report from being produced exits 2 and leaves stdout empty, so a
`--json` consumer never parses half a document.
"""

import io
import json
import sys
import tomllib
from pathlib import Path

import httpx2
import openai
import pytest
from test_trust import OPENROUTER
import typer
from typer.main import get_command
from typer.testing import CliRunner

import samt
import samt.cli
import samt.proposer
import re
import subprocess
from samt import screen
from samt.cli import CHECK_TITLE, EXIT_CONTRADICTED, EXIT_NO_REPORT, EXIT_OK, _utf8, app, main
from samt.loader import load
from samt.models import Report, Verdict
from samt.proposer import GUESSED, KEY_ENV, MODEL, MODEL_ENV, propose, resolution
from samt.report import build, render_text
from samt.snapshot import render, take
from samt.verifier import verify
from test_proposer import (
    PLANTED,
    FakeClient,
    needs_fixture,
    proposal,
    recorded,
    sample_project,
    tool_call,
    write,
)

GOOD_CLAIM = {
    "statement": "src/app/models.py defines Claim",
    "evidence": [{"type": "contains", "path": "src/app/models.py", "text": "class Claim"}],
    "phase": 1,
    "criterion": 1,
}
LEAKING_CLAIM = {
    **GOOD_CLAIM,
    "statement": "src/app/models.py is VERIFIED",
    # Its own check: one check per (criterion, evidence) would merge a copy of
    # GOOD_CLAIM's away, and this claim is about its sentence.
    "evidence": [{"type": "contains", "path": "src/app/models.py", "text": "def check"}],
}

# The two claims that decide whether a `contains` string is a quote or a guess.
# Hand-built, not taken from the recording: whether the model guesses at a
# file's contents on the day it was recorded is luck, and these rules have to
# hold every day. Shaped like the claims the recording happens to make today,
# so what it covers by accident is covered here on purpose.
PLANTED_CLAIM = {
    "statement": "src/app/report.py exists and defines def render",
    "evidence": [
        {"type": "file_exists", "path": PLANTED},
        {"type": "contains", "path": PLANTED, "text": "def render"},
    ],
    "phase": 2,
    "criterion": 1,
}
README_CLAIM = {
    "statement": "README.md documents the report command",
    "evidence": [{"type": "contains", "path": "README.md", "text": "report command"}],
    "phase": 2,
    "criterion": 2,
}
CLAIMS = [GOOD_CLAIM, PLANTED_CLAIM, README_CLAIM]
PROPOSAL = proposal(*CLAIMS)
"""One proposal, run against both projects: the words never change, only the
disk does, which is the only thing allowed to decide what is a guess."""

runner = CliRunner()

ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]")
BOX = re.compile(r"[─-╿]")


def plain(text: str) -> str:
    """Help output as words: ANSI escapes and box-drawing gone, whitespace one space.

    Rich colours and boxes `--help` on a terminal it likes (Linux CI does, this
    Windows shell does not), and wraps a sentence across table rows. The help
    tests assert on what the help says, never on how it is dressed.
    """
    return " ".join(BOX.sub(" ", ANSI.sub("", text)).split())


def declared_options(typer_app: typer.Typer) -> dict[str, bool]:
    """Every option a single-command Typer app declares: flag -> shown in --help.

    Read off the command's parameter list, not the rendered help: a flag that one
    option's prose mentions ("`samt sync --write`") is a substring of the help,
    not an option of the command, and a substring test cannot tell.
    """
    command = get_command(typer_app)
    return {
        flag: not param.hidden
        for param in command.params
        if param.param_type_name == "option"
        for flag in (*param.opts, *param.secondary_opts)
    }


@pytest.fixture(autouse=True)
def _offline(monkeypatch):
    """No test here may hold credentials: a missed seam fails, it does not dial out."""
    monkeypatch.delenv(KEY_ENV, raising=False)


def tagged(model: str) -> str:
    """The model as the `Model:` item names it now: `(the measured default)`
    beside it when it is the derived one, whether or not a list confirmed it
    (why not is a `--details` line since 2026-10-25), the resolution's tag
    beside any other kind that has one (`proposer.Resolution.tag`), bare
    when the environment or a choice at setup named it."""
    found = resolution()  # the module bound at collection, as the commands under test are
    if found.model != model or not found.tag:
        return model
    return f"{model} ({samt.cli.DERIVED_TAG if found.kind == 'derived' else found.tag})"


def items_of(stderr: str) -> dict[str, str]:
    """The four items of the screen before a model call (docs/boundaries/
    screens.md, rule 3), each label's text with its wrapped lines joined
    by one space: what the price line said before 2026-10-24."""
    found: dict[str, str] = {}
    label = None
    for line in stderr.splitlines():
        match = re.match(r"^  (Does|Model|Sent|Cost):\s+(.*)$", line)
        if match:
            label = match.group(1)
            found[label] = match.group(2)
        elif label is not None and line.startswith(" " * screen.COLUMN):
            found[label] += " " + line.strip()
        else:
            label = None
    return found


def notices_of(stderr: str) -> list[str]:
    """The notices in `samt .`'s result section, each with its wrapped lines
    joined by one space: `notice: ...`, the `samt: notice:` lines of
    `record` until 2026-10-24. A notice starts with its word under the
    indent; its long text continues under the text, never at the indent."""
    found: list[str] = []
    word = screen.INDENT + samt.cli.NOTICE
    hanging = " " * len(word)
    inside = False
    for line in stderr.splitlines():
        if line.startswith(word):
            found.append(line.strip())
            inside = True
        elif inside and line.startswith(hanging):
            found[-1] += " " + line.strip()
        else:
            inside = False
    return found


def use_client(monkeypatch, client) -> None:
    """Make `propose` build `client` instead of the SDK's.

    Patched through the globals of the `propose` that `samt.cli` bound at
    import, not through `samt.proposer`: the boundary tests in other files
    delete `samt.proposer` from `sys.modules` and re-import it, so depending
    on test order the module object `samt.proposer` names can differ from the
    one the CLI holds. The function's own globals are the ones `_send` reads.
    """
    monkeypatch.setitem(samt.cli.propose.__globals__, "make_client", lambda: client)


@pytest.fixture
def replayed(monkeypatch):
    """The real `propose`, with the SDK client replaced by the recorded response."""
    use_client(monkeypatch, FakeClient(recorded()))


@pytest.fixture
def planted(tmp_path: Path) -> Path:
    """The sample project as recorded: one Done line names a file that is not there."""
    root, _, _ = sample_project(tmp_path)
    return root


@pytest.fixture
def honest(tmp_path: Path) -> Path:
    """The same project with the lie made true, so every recorded claim holds."""
    root, _, _ = sample_project(tmp_path)
    write(root, PLANTED, "def render(report):\n    return ''\n")
    write(root, "README.md", "# app\n\nRun `app report` to print the report.\n")
    return root


# --- exit codes and output --------------------------------------------------------


@needs_fixture
def test_a_planted_lie_exits_1_and_is_the_first_thing_printed(replayed, planted: Path):
    result = runner.invoke(app, [str(planted)])
    assert result.exit_code == 1
    assert "!!! CONTRADICTED" in result.stdout
    assert result.stdout.index("!!! CONTRADICTED") < result.stdout.index("Phase 1")
    done_line = load(planted).state.done[1]
    assert f"> {done_line}" in result.stdout
    # What the model guessed at on the day this was recorded is not this test's
    # business; that the recorded proposal claims the planted path at all is
    # guarded in test_proposer.py, and what happens to a guess is pinned below
    # with claims we wrote ourselves.


@needs_fixture
def test_an_honest_project_exits_0(replayed, honest: Path):
    result = runner.invoke(app, [str(honest)])
    assert result.exit_code == 0
    assert "CONTRADICTED" not in result.stdout
    assert "Phase 2" in result.stdout  # a report was produced, not just an exit code


# --- what makes a `contains` string a quote or a guess ------------------------------
#
# Three rules the recording used to cover only by accident: it happened to
# guess at `def render` and at README's contents, so removing either mistake in
# a re-recording silently removed the coverage -- and changing it broke the
# tests. Same proposal every time now, written here, run against both projects.


def test_a_guess_about_a_missing_file_is_pruned_but_the_lie_is_still_caught(
    monkeypatch, planted: Path
):
    use_client(monkeypatch, FakeClient(tool_call(PROPOSAL)))
    result = runner.invoke(app, [str(planted)])
    # `def render` cannot have come from the outline: the file is not there to
    # outline. Warned about, and gone before the verifier.
    assert (
        "samt: warning: claim 2 of 3: dropped contains evidence 'def render' "
        f"in {PLANTED} -- not in the outline the model was shown"
    ) in result.stderr
    # The `file_exists` beside it is never pruned, so the Done line still falls.
    assert result.exit_code == 1
    assert "!!! CONTRADICTED" in result.stdout
    assert f"- {PLANTED} does not exist" in result.stdout


def test_the_same_quote_is_no_longer_a_guess_once_the_file_is_there(
    monkeypatch, honest: Path
):
    use_client(monkeypatch, FakeClient(tool_call(PROPOSAL)))
    result = runner.invoke(app, [str(honest)])
    # The same claim, word for word, against a disk where report.py exists and
    # is outlined: `def render` is a quote now, and is checked and verified.
    assert "dropped contains evidence" not in result.stderr
    assert result.exit_code == 0
    assert "CONTRADICTED" not in result.stdout
    assert "2.1 [met]" in result.stdout
    # Positively, so this cannot pass on a `file_exists` that met 2.1 alone:
    # the pruned-in-the-other-project evidence really did reach the verifier.
    use_client(monkeypatch, FakeClient(tool_call(PROPOSAL)))
    data = json.loads(runner.invoke(app, [str(honest), "--json"]).stdout)
    checks = [
        check
        for phase in data["phases"]
        for criterion in phase["criteria"]
        for claim_result in criterion["results"]
        for check in claim_result["checks"]
    ]
    assert any(
        check["evidence"] == {"type": "contains", "path": PLANTED, "text": "def render"}
        and check["ok"]
        for check in checks
    )


@pytest.mark.parametrize("project_name", ["planted", "honest"])
def test_a_claim_that_is_only_a_guess_is_dropped_and_its_criterion_says_so(
    monkeypatch, request, project_name: str
):
    root = request.getfixturevalue(project_name)
    use_client(monkeypatch, FakeClient(tool_call(PROPOSAL)))
    result = runner.invoke(app, [str(root)])
    # README.md gets no outline in any language, so nothing can be quoted from
    # it -- in either project, whatever the README happens to say.
    assert (
        "samt: warning: dropped claim 3 of 3: every piece of evidence was dropped: "
        f"'report command' in README.md ({GUESSED})"
    ) in result.stderr
    # "We did not look" must never read as "nothing is missing" -- and here
    # the model did look and said only a guess, which is the tag's own word.
    assert "2.2 [dropped]" in result.stdout
    assert "Dropped: 2.2 -- every claim failed the gate (see warnings)" in result.stdout
    assert "Not proposed" not in result.stdout
    assert "2.2 [met]" not in result.stdout


@needs_fixture
def test_json_output_is_the_report_document(replayed, planted: Path):
    result = runner.invoke(app, [str(planted), "--json"])
    assert result.exit_code == 1
    data = json.loads(result.stdout)
    assert data["schema_version"] == 11
    assert data["contradicted"] == 1
    assert data["contradictions"][0]["contradicted_item"] == load(planted).state.done[1]
    Report.model_validate(data)


@needs_fixture
def test_json_on_an_honest_project(replayed, honest: Path):
    result = runner.invoke(app, ["--json", str(honest)])
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    # With every criterion covered and the lie made true, the honest project
    # reaches its goal: nothing left for a current phase to point at.
    assert data["current_phase"] is None
    assert data["not_proposed"] == [] and data["dropped"] == []
    assert data["contradicted"] == 0


@needs_fixture
def test_stdout_is_exactly_the_rendered_report(replayed, planted: Path):
    # The CLI adds nothing: what it prints is what the pipeline renders.
    inputs = load(planted)
    proposed = propose(render(take(planted)), inputs, client=FakeClient(recorded()))
    expected = render_text(
        build(
            verify(proposed.claims, inputs.state, planted), inputs, proposed=proposed.proposed_for
        )
    )
    result = runner.invoke(app, [str(planted)])
    assert result.stdout.splitlines() == expected.splitlines()


@needs_fixture
def test_root_defaults_to_the_current_directory(replayed, planted: Path, monkeypatch):
    monkeypatch.chdir(planted)
    result = runner.invoke(app, [])
    assert result.exit_code == 1
    assert "!!! CONTRADICTED" in result.stdout


# --- no report: exit 2, nothing on stdout -----------------------------------------


def test_a_missing_goal_file_exits_2_with_nothing_on_stdout(replayed, tmp_path: Path):
    result = runner.invoke(app, [str(tmp_path)])
    assert result.exit_code == 2
    assert result.stdout == ""
    assert result.stderr.startswith("samt: ")
    assert "FINAL_RESULT.md" in result.stderr


def test_json_never_gets_half_a_document(replayed, tmp_path: Path):
    result = runner.invoke(app, [str(tmp_path), "--json"])
    assert result.exit_code == 2
    assert result.stdout == ""


def test_a_nonexistent_root_exits_2(replayed, tmp_path: Path):
    result = runner.invoke(app, [str(tmp_path / "nope")])
    assert result.exit_code == 2
    assert result.stdout == ""
    assert "samt: " in result.stderr


def test_no_credentials_exits_2_before_anything_is_built(planted: Path):
    # No fake here: the real make_client runs, finds no key, and refuses --
    # before anything about a call is printed (decided 2026-10-21, with
    # step 2 of the plan): the shape of the not-set-up message,
    # one line saying what is missing, one saying the command that fixes it,
    # no `calling` line, no measured note, and the same under --deep.
    from samt import ledger

    for flags in ((), ("--deep",)):
        result = runner.invoke(app, [str(planted), *flags])
        assert result.exit_code == 2
        assert result.stdout == ""
        lines = result.stderr.splitlines()
        assert lines[0] == "samt: no key for OpenRouter: none in the environment and none stored"
        assert lines[1] == f"  run `samt setup {planted}` at a terminal to store one, or set {KEY_ENV}"
        # Line prefixes, never a bare substring: tmp_path carries this test's
        # name, "credentials" included.
        assert len(lines) == 2 and not any(line.startswith(("samt: calling", "samt: note:")) for line in lines)
        assert ledger.read(planted) == ([], 0)


def test_a_provider_failure_exits_2(planted: Path, monkeypatch):
    request = httpx2.Request("POST", "https://openrouter.ai/api/v1/chat/completions")
    error = openai.APIConnectionError(request=request)
    use_client(monkeypatch, FakeClient(error=error))
    result = runner.invoke(app, [str(planted)])
    assert result.exit_code == 2
    assert "Could not reach OpenRouter" in result.stderr
    assert result.stdout == ""


def test_a_bug_exits_2_with_the_traceback_on_stderr(planted: Path, monkeypatch):
    def boom(root):
        raise RuntimeError("BUG-MARKER")

    monkeypatch.setattr(samt.cli, "load", boom)
    result = runner.invoke(app, [str(planted)])
    assert result.exit_code == 2
    assert "internal error" in result.stderr
    assert "BUG-MARKER" in result.stderr
    assert "RuntimeError" in result.stderr
    assert result.stdout == ""


def test_a_dropped_claim_is_a_warning_not_a_failure(planted: Path, monkeypatch):
    payload = proposal(GOOD_CLAIM, LEAKING_CLAIM)
    use_client(monkeypatch, FakeClient(tool_call(payload)))
    result = runner.invoke(app, [str(planted)])
    assert result.exit_code == 0  # both claims hold; a replaced sentence is not an outcome
    assert result.stdout.startswith("Current phase")
    assert "is VERIFIED" not in result.stdout
    # The model's sentence decided; code's says what was checked, no more.
    assert "VERIFIED      src/app/models.py contains def check" in result.stdout
    assert (
        "samt: warning: claim 2 of 2: statement replaced by its evidence, it reads like a "
        "verdict (VERIFIED); the model proposes, it does not decide; the model wrote "
        "'src/app/models.py is VERIFIED'"
    ) in result.stderr
    assert "dropped claim" not in result.stderr


def test_a_proposal_with_nothing_usable_is_a_report_that_says_so(planted: Path, monkeypatch):
    # Exit 2 means no report could be produced. One was: every criterion says
    # why it has no verdict, the reason is on stderr, and nothing is met.
    guessing = {
        **GOOD_CLAIM,
        "evidence": [{"type": "contains", "path": "src/app/models.py", "text": "nonsense"}],
    }
    use_client(monkeypatch, FakeClient(tool_call(proposal(guessing))))
    result = runner.invoke(app, [str(planted)])
    assert result.exit_code == 0, result.stderr
    assert "1.1 [dropped]" in result.stdout
    assert "Dropped: 1.1 -- every claim failed the gate (see warnings)" in result.stdout
    assert "Not proposed: 2 of 3 criteria got no claim from the model -- 2.1, 2.2" in result.stdout
    assert "Verified 0   Unverified 0" in result.stdout
    assert "[met]" not in result.stdout
    assert (
        "samt: warning: dropped claim 1 of 1: every piece of evidence was dropped: "
        f"'nonsense' in src/app/models.py ({GUESSED})"
    ) in result.stderr


class _Untouchable:
    """A client no code path may reach: the first attribute access fails the test."""

    def __getattr__(self, name):
        raise AssertionError(f"the client was used ({name}); no model may be called")


def test_a_goal_of_test_commands_gets_a_report_without_the_flag_and_without_a_model(
    monkeypatch, planted: Path
):
    # The first run most people make: criteria written as test commands, the
    # plain command, no key exported. The answer is a report and an invitation,
    # not an error -- and it costs nothing, because the goal file alone says
    # that nothing here can be checked without the flag.
    write(
        planted,
        "FINAL_RESULT.md",
        "# goal\n\n## Phase 1\n- `pytest tests/` passes\n\n## Phase 2\n- `uv run pytest` exits 0\n",
    )
    use_client(monkeypatch, _Untouchable())
    result = runner.invoke(app, [str(planted)])
    assert result.exit_code == 0, result.stderr
    invitation = (
        "samt: warning: nothing to check without --run-tests: every written criterion in "
        "FINAL_RESULT.md (2) names a command result, so no model was called. "
        "Run `samt check --run-tests` to check them -- it runs the project's own test commands."
    )
    assert result.stderr.count(invitation) == 1
    assert "dropped" not in result.stderr  # nothing to warn about per claim
    assert "1.1 [not run: pass --run-tests] `pytest tests/` passes" in result.stdout
    assert "2.1 [not run: pass --run-tests] `uv run pytest` exits 0" in result.stdout
    assert "Not run (pass --run-tests): 1.1, 2.1" in result.stdout
    assert "Verified 0   Unverified 0" in result.stdout
    assert "[met]" not in result.stdout and "Not proposed" not in result.stdout
    (entry,) = (planted / ".samt" / "history").glob("*.json")
    recorded_run = json.loads(entry.read_text(encoding="utf-8"))
    assert recorded_run["model"] is None and recorded_run["tokens"] is None


# --- a goal anchored end to end: checked by code, no model -----------------------

ANCHORED_GOAL = (
    "# goal\n\n## Phase 1 -- Models\n- `src/app/models.py` defines `class Claim`: a claim has a shape\n\n"
    "## Phase 2 -- Tests\n- `python -m unittest tests/test_core.py` passes and `src/app/models.py` defines `def check`\n"
)
NO_MODEL = "samt: no model called: code checks every criterion in FINAL_RESULT.md from the commands and symbols it quotes"


def anchored_project(tmp_path: Path) -> Path:
    root, _, _ = sample_project(tmp_path)
    write(root, "FINAL_RESULT.md", ANCHORED_GOAL)
    write(root, "tests/__init__.py", "")
    write(root, "tests/test_core.py", CHECKING)
    return root


CHECKING = (
    "import unittest\n\nfrom src.app.models import Claim\n\n\n"
    "class T(unittest.TestCase):\n    def test_check(self):\n        self.assertTrue(Claim().check())\n"
)
"""A test that calls its subject: the line is paired, so a full run probes it."""


def test_a_goal_anchored_end_to_end_is_checked_without_a_model(monkeypatch, tmp_path: Path):
    # Every criterion quotes its command and its heads, and code builds a
    # check for each: nothing is left for a model to propose, so none is
    # called -- no key, no price, no ledger line but the command's.
    from samt import ledger

    root = anchored_project(tmp_path)
    use_client(monkeypatch, _Untouchable())
    result = runner.invoke(app, [str(root), "--run-tests"])
    assert result.exit_code == 0, result.stderr
    # One line before the run, not four items: there is no call to price.
    assert result.stderr.splitlines()[:2] == [
        "samt check: checks 2 criteria of FINAL_RESULT.md by code; no model call",
        "  then probes up to 1 symbol on a copy",
    ]
    assert "calling" not in result.stderr and "Cost:" not in result.stderr
    assert "Goal reached: all 2 phases complete" in result.stdout
    assert "1.1 [met]" in result.stdout and "2.1 [met]" in result.stdout
    assert "Not proposed" not in result.stdout
    assert "Probed: 1 load-bearing" in result.stdout  # the pair is probed like any other
    assert {entry.kind for entry in ledger.read(root)[0]} == {"command"}
    (entry,) = (root / ".samt" / "history").glob("*.json")
    recorded_run = json.loads(entry.read_text(encoding="utf-8"))
    assert recorded_run["model"] is None and recorded_run["tokens"] is None


def test_over_the_cap_each_check_probes_the_symbols_probed_least_recently_and_names_them(monkeypatch, tmp_path: Path):
    # Found in the Rich trial, 2026-11-14: ten classes over a cap of six, and
    # every check probed the same first six. Here two symbols, a cap of one.
    # The bearing module the command uses: another file's test may have
    # evicted samt's modules, and a fresh import would be a second copy.
    bearing = main.__globals__["bearing"]

    root = anchored_project(tmp_path)
    write(root, "FINAL_RESULT.md", ANCHORED_GOAL.replace("defines `def check`", "defines `def check` and `class Claim`"))
    monkeypatch.setattr(bearing, "MAX_PROBES", 1)
    use_client(monkeypatch, _Untouchable())
    probed = []
    for _ in range(3):
        result = runner.invoke(app, [str(root), "--run-tests", "--details"])
        assert result.exit_code == 0, result.stderr
        assert "Probed: 1 load-bearing   1 not probed (2.1)" in result.stdout
        named = [line for line in result.stderr.splitlines() if "in turn, 1 of 2 this run: " in line]
        assert len(named) == 1, result.stderr
        probed.append(named[0].split("in turn, 1 of 2 this run: ")[1])
    assert probed == ["2.1 def check in src/app/models.py", "2.1 class Claim in src/app/models.py", "2.1 def check in src/app/models.py"]
    # Kept beside trust.json, never in the project.
    assert bearing.turns_file(root).is_file() and not any(".json" in p.name and "turn" in p.name for p in root.rglob("*"))
    # At or under the cap nothing is kept.
    other = anchored_project(tmp_path / "other")
    monkeypatch.setattr(bearing, "MAX_PROBES", 6)
    assert runner.invoke(app, [str(other), "--run-tests"]).exit_code == 0
    assert not bearing.turns_file(other).exists()


def test_without_the_flag_an_anchored_goal_still_needs_no_model_and_says_what_was_not_run(monkeypatch, tmp_path: Path):
    from samt import ledger

    root = anchored_project(tmp_path)
    use_client(monkeypatch, _Untouchable())
    result = runner.invoke(app, [str(root)])
    assert result.exit_code == 0, result.stderr
    assert result.stderr.splitlines()[:2] == [
        "samt check: checks 1 criterion of FINAL_RESULT.md by code; no model call",
        "  1 more names a command result and is not run without --run-tests",
    ]
    assert "1.1 [met]" in result.stdout and "2.1 [not run: pass --run-tests]" in result.stdout
    assert ledger.read(root) == ([], 0)


def test_the_same_tree_reads_the_same_every_time_when_no_model_is_called(monkeypatch, tmp_path: Path):
    root = anchored_project(tmp_path)
    use_client(monkeypatch, _Untouchable())
    first = runner.invoke(app, [str(root), "--run-tests"])
    second = runner.invoke(app, [str(root), "--run-tests"])
    assert first.exit_code == second.exit_code == 0
    assert first.stdout == second.stdout


def test_an_anchored_goal_reports_off_a_terminal(monkeypatch, tmp_path: Path, no_terminal):
    # Protection 8 refuses a model call from a process with no terminal; a run
    # that makes none has nothing to refuse.
    root = anchored_project(tmp_path)
    use_client(monkeypatch, _Untouchable())
    result = runner.invoke(app, [str(root)])
    assert result.exit_code == 0, result.stderr
    assert "no model call:" not in result.stderr and "1.1 [met]" in result.stdout


def test_a_lie_in_an_anchored_goal_is_caught_with_no_model(monkeypatch, tmp_path: Path):
    root = anchored_project(tmp_path)
    write(root, "FINAL_RESULT.md", ANCHORED_GOAL.replace("`class Claim`", "`class Ledger`"))
    state = (root / "PROJECT_STATE.md").read_text(encoding="utf-8")
    assert "## Done\n" in state
    write(root, "PROJECT_STATE.md", state.replace("## Done\n", "## Done\n- src/app/models.py -- the Ledger class\n", 1))
    use_client(monkeypatch, _Untouchable())
    result = runner.invoke(app, [str(root)])
    assert result.exit_code == EXIT_CONTRADICTED, result.stderr
    assert "src/app/models.py does not contain 'class Ledger'" in result.stdout


@pytest.mark.parametrize(
    "line",
    [
        "users can read the report",  # prose nothing anchors
        "`README.md` exists",  # a quoted file no head binds to
        "python -m unittest tests/test_core.py passes",  # a command outside backticks
    ],
)
def test_one_line_left_for_a_model_and_the_goal_goes_to_the_model_as_before(monkeypatch, tmp_path: Path, line: str):
    root = anchored_project(tmp_path)
    write(root, "FINAL_RESULT.md", ANCHORED_GOAL + f"- {line}\n")
    client = FakeClient(tool_call(proposal(GOOD_CLAIM)))
    use_client(monkeypatch, client)
    result = runner.invoke(app, [str(root), "--run-tests"])
    assert result.exit_code == 0, result.stderr
    assert len(client.calls) == 1
    assert "no model call" not in result.stderr and result.stderr.splitlines()[0] == CHECK_TITLE
    # The paired line is probed after the checks: its count, a ceiling read
    # from the goal, is on the screen before the call.
    assert items_of(result.stderr)["Does"].endswith("; code judges it, then probes up to 1 symbol on a copy")


def test_an_unknown_option_is_a_usage_error():
    result = runner.invoke(app, ["--bogus"])
    assert result.exit_code == 2


# --- plumbing ---------------------------------------------------------------------


def test_help_names_the_flags_and_the_exit_codes():
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    text = plain(result.stdout)
    assert "--json" in text
    assert "--run-tests" in text
    assert "--timeout" in text
    assert "Exit codes" in text
    assert "install-completion" not in text


def test_help_says_plain_samt_at_a_terminal_opens_the_window():
    """Step 14 of the plan: its first lines say what step 13 built."""
    text = " ".join(plain(runner.invoke(app, ["--help"]).stdout).split())
    assert "`samt` with nothing after it, typed at a terminal, opens the window instead" in text
    assert text.index("opens the window instead") < text.index("Credentials:")


def test_the_checks_help_lists_version():
    """Step 5 of the plan: `samt --version` is a flag of the check."""
    text = plain(runner.invoke(app, ["--help"]).stdout)
    assert "--version Print samt's version and exit." in text


def test_help_says_what_run_tests_actually_does():
    # The honest limit, in the user's face at the moment of choosing.
    result = runner.invoke(app, ["--help"])
    assert "runs its code" in plain(result.stdout)


def test_samt_check_is_dispatched_to_the_same_command_under_its_own_name(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["samt", "check", "--help"])
    with pytest.raises(SystemExit) as exit_info:
        main()
    assert exit_info.value.code in (0, None)
    checked = " ".join(plain(capsys.readouterr().out).split())
    assert "Usage: samt check [OPTIONS] [root]" in checked
    assert "`samt check [ROOT]`, `samt .` and `samt ROOT` are the same command." in checked
    # The same help, word for word, but for the name in the usage line.
    shown = " ".join(plain(runner.invoke(app, ["--help"], prog_name="samt").stdout).split())
    assert checked == shown.replace("Usage: samt [OPTIONS]", "Usage: samt check [OPTIONS]")


# --- --run-tests: the one switch that executes anything ----------------------------

COMMAND = ["python", "-m", "unittest", "tests/test_core.py"]
COMMAND_CLAIM = {
    "statement": "the unit tests pass",
    "evidence": [{"type": "test_passes", "argv": COMMAND}],
    "phase": 2,
    "criterion": 3,
}


def commanded(tmp_path: Path, test_body: str) -> Path:
    """The sample project plus a command-shaped criterion 2.3 and a tests/ dir."""
    root, _, _ = sample_project(tmp_path)
    goal = (root / "FINAL_RESULT.md").read_text(encoding="utf-8")
    write(root, "FINAL_RESULT.md", goal + f"- `{' '.join(COMMAND)}` passes\n")
    write(root, "tests/__init__.py", "")
    write(root, "tests/test_core.py", test_body)
    return root


PASSING = "import unittest\n\nclass T(unittest.TestCase):\n    def test_ok(self):\n        pass\n"
SLEEPING = "import time, unittest\n\nclass T(unittest.TestCase):\n    def test_slow(self):\n        time.sleep(30)\n"


def test_without_run_tests_nothing_is_spawned_and_the_criterion_is_not_run(
    monkeypatch, tmp_path: Path
):
    root = commanded(tmp_path, PASSING)
    use_client(monkeypatch, FakeClient(tool_call(proposal(GOOD_CLAIM, COMMAND_CLAIM))))

    def refuse(*args, **kwargs):
        raise AssertionError(f"a process was spawned without --run-tests: {args[0]}")

    monkeypatch.setattr(subprocess, "Popen", refuse)
    result = runner.invoke(app, [str(root)])
    assert result.exit_code == 0, result.stderr
    assert "2.3 [not run: pass --run-tests]" in result.stdout
    assert "Not run (pass --run-tests): 2.3" in result.stdout
    # Said once, by the report, never once per claim: the withheld command is
    # the user's flag, not the model's mistake.
    assert "commands do not run without --run-tests" not in result.stderr
    assert "dropped" not in result.stderr
    assert not (
        "samt: warning: dropped claim 2 of 2: every piece of evidence was dropped: "
        f"'{' '.join(COMMAND)}' (commands do not run without --run-tests)"
    ) in result.stderr


def test_with_run_tests_a_passing_command_meets_its_criterion(monkeypatch, tmp_path: Path):
    root = commanded(tmp_path, PASSING)
    use_client(monkeypatch, FakeClient(tool_call(proposal(GOOD_CLAIM, COMMAND_CLAIM))))
    result = runner.invoke(app, [str(root), "--run-tests"])
    assert result.exit_code == 0, result.stderr
    assert "2.3 [met]" in result.stdout
    assert "Not run" not in result.stdout
    assert "dropped" not in result.stderr  # the command reached the verifier whole
    data = json.loads(runner.invoke(app, [str(root), "--run-tests", "--json"]).stdout)
    check = data["phases"][1]["criteria"][2]["results"][0]["checks"][0]
    assert check == {
        "evidence": {"type": "test_passes", "argv": COMMAND},
        "ok": True,
        "detail": f"`{' '.join(COMMAND)}` exited 0",
        "inconclusive": False,
    }


def _file_claim(evidence: dict) -> dict:
    return {"statement": "a file claim on the command line", "evidence": [evidence], "phase": 2, "criterion": 3}


def test_a_command_the_cap_dropped_is_still_run_and_its_criterion_met(monkeypatch, tmp_path: Path):
    # Found live on this repo's 15.1: the model listed three file claims first,
    # so the cap dropped the fourth -- the one carrying the criterion's own
    # command -- and the line read [command not claimed]. The command is the
    # goal's, quoted on the line: code builds its check whatever the model sent.
    root = commanded(tmp_path, PASSING)
    files = [
        _file_claim({"type": "contains", "path": "src/app/models.py", "text": "class Claim"}),
        _file_claim({"type": "contains", "path": "src/app/models.py", "text": "def check"}),
        _file_claim({"type": "file_exists", "path": "README.md"}),
    ]
    use_client(monkeypatch, FakeClient(tool_call(proposal(GOOD_CLAIM, *files, COMMAND_CLAIM))))
    result = runner.invoke(app, [str(root), "--run-tests"])
    assert result.exit_code == 0, result.stderr
    assert "more than 3 claims for 2.3" in result.stderr  # the cap still speaks
    assert "2.3 [met]" in result.stdout
    assert "[command not claimed]" not in result.stdout
    assert f"VERIFIED      {' '.join(COMMAND)} exits 0" in result.stdout


def test_a_command_the_model_misspelled_is_still_run_as_the_goal_quotes_it(monkeypatch, tmp_path: Path):
    # Found live on this repo's 18.2: `tests/golden/` for the line's
    # `tests/golden`. Grounding drops the model's spelling, as it must; the
    # line's own spelling is what runs.
    root = commanded(tmp_path, PASSING)
    misspelled = {**COMMAND_CLAIM, "evidence": [{"type": "test_passes", "argv": [*COMMAND[:-1], "tests/test_core"]}]}
    use_client(monkeypatch, FakeClient(tool_call(proposal(GOOD_CLAIM, misspelled))))
    result = runner.invoke(app, [str(root), "--run-tests"])
    assert result.exit_code == 0, result.stderr
    assert "not quoted word for word from the criterion" in result.stderr
    assert "2.3 [met]" in result.stdout
    data = json.loads(runner.invoke(app, [str(root), "--run-tests", "--json"]).stdout)
    [built] = data["phases"][1]["criteria"][2]["results"]
    assert built["claim"]["evidence"] == [{"type": "test_passes", "argv": COMMAND}]
    assert built["claim"]["statement"] == f"{' '.join(COMMAND)} exits 0"


def test_a_command_the_model_also_claimed_runs_once_and_is_one_claim(monkeypatch, tmp_path: Path):
    from samt import ledger

    root = commanded(tmp_path, PASSING)
    use_client(monkeypatch, FakeClient(tool_call(proposal(GOOD_CLAIM, COMMAND_CLAIM))))
    result = runner.invoke(app, [str(root), "--run-tests", "--json"])
    [only] = json.loads(result.stdout)["phases"][1]["criteria"][2]["results"]
    assert only["claim"]["statement"] == COMMAND_CLAIM["statement"]  # the model's, merged: nothing added
    assert [entry.kind for entry in ledger.read(root)[0]].count("command") == 1


def test_a_recheck_carries_the_command_code_built(monkeypatch, tmp_path: Path):
    from samt.cli import full_run, recheck

    root = commanded(tmp_path, PASSING)
    use_client(monkeypatch, FakeClient(tool_call(proposal(GOOD_CLAIM))))
    first = full_run(root, run_tests=True, timeout=60, warn=lambda line: None)
    assert first.report.phases[1].criteria[2].met
    assert [claim.statement for claim in first.anchored] == [f"{' '.join(COMMAND)} exits 0"]

    class Forbidden:
        def __init__(self, *args, **kwargs):
            raise AssertionError("a save must not spawn a command")

    monkeypatch.setattr(samt.cli, "CommandRunner", Forbidden)
    again = recheck(first, root, run_tests=True, timeout=60, rerun_commands=False)
    assert again.report.phases[1].criteria[2].met and again.commands == ()


def test_timeout_reaches_the_runner_and_a_timed_out_command_is_not_met(
    monkeypatch, tmp_path: Path
):
    root = commanded(tmp_path, SLEEPING)
    use_client(monkeypatch, FakeClient(tool_call(proposal(GOOD_CLAIM, COMMAND_CLAIM))))
    result = runner.invoke(app, [str(root), "--run-tests", "--timeout", "1"])
    assert result.exit_code == 0, result.stderr  # inconclusive: never a contradiction
    assert "2.3 [NOT met]" in result.stdout
    assert "timed out after 1s" in result.stdout


def test_a_timeout_below_one_second_is_a_usage_error(tmp_path: Path):
    result = runner.invoke(app, [str(tmp_path), "--run-tests", "--timeout", "0"])
    assert result.exit_code == 2


def test_utf8_reconfigures_a_legacy_codepage_stream():
    buffer = io.BytesIO()
    stream = io.TextIOWrapper(buffer, encoding="cp1252")
    _utf8(stream)
    assert stream.encoding == "utf-8"
    stream.write("السَّمْت")  # not encodable in cp1252
    stream.flush()
    assert buffer.getvalue().decode("utf-8") == "السَّمْت"


def test_utf8_leaves_a_stream_without_reconfigure_alone():
    stream = io.StringIO()
    _utf8(stream)
    stream.write("still works")
    assert stream.getvalue() == "still works"


def test_the_console_script_points_at_the_cli():
    pyproject = Path(__file__).resolve().parents[1] / "pyproject.toml"
    scripts = tomllib.loads(pyproject.read_text(encoding="utf-8"))["project"]["scripts"]
    assert scripts["samt"] == "samt.cli:main"
    assert callable(main)
    assert not hasattr(samt, "main")  # the greeting stub is gone


# --- full_run and recheck: the pipeline in two halves ----------------------------------


def test_pipeline_is_full_runs_report(replayed, planted: Path):
    from samt.cli import full_run, pipeline

    warned: list[str] = []
    run = full_run(planted, run_tests=False, timeout=5, warn=warned.append)
    assert run.report == pipeline(planted, run_tests=False, timeout=5, warn=lambda line: None)
    assert run.proposed.claims and run.inputs == load(planted)
    assert run.warnings == tuple(warned)
    assert run.report.contradicted == 1


def test_recheck_judges_the_same_claims_again_without_the_proposer(replayed, planted: Path, monkeypatch):
    from samt.cli import full_run, recheck

    run = full_run(planted, run_tests=False, timeout=5, warn=lambda line: None)
    assert run.report.contradicted == 1

    def never(*args, **kwargs):
        raise AssertionError("recheck must not propose")

    monkeypatch.setattr(samt.cli, "propose", never)
    write(planted, PLANTED, "def render():\n    pass\n")
    again = recheck(run, planted, run_tests=False, timeout=5)
    assert again.proposed is run.proposed and again.warnings == run.warnings
    assert again.report.contradicted == 0
    assert again.report.verified == run.report.verified + 1


# --- the moving tree: a run that read a file at two moments never accuses -------------
#
# The model sees the walk; the verifier reads the files minutes later, after
# the call and after any commands. A file that changed in between was read
# from a moving tree, so a failing check on it is inconclusive (UNVERIFIED,
# never CONTRADICTED), the header names the file, and the exit code follows.
# Simulated offline by changing the tree inside the (replayed) model call.


def _during_the_model_call(monkeypatch, change) -> None:
    real = samt.cli.propose

    def moving(*args, **kwargs):
        change()
        return real(*args, **kwargs)

    monkeypatch.setattr(samt.cli, "propose", moving)


def _planted_result(report: Report):
    [result] = [
        r
        for phase in report.phases
        for criterion in phase.criteria
        for r in criterion.results
        if r.claim.evidence[0].path == PLANTED
    ]
    return result


def test_a_file_that_vanished_between_the_snapshot_and_the_verifier_is_inconclusive(
    replayed, honest: Path, monkeypatch
):
    from samt.cli import full_run

    _during_the_model_call(monkeypatch, lambda: (honest / PLANTED).unlink())
    run = full_run(honest, run_tests=False, timeout=5, warn=lambda line: None)
    assert run.report.changed == [PLANTED]
    assert run.report.contradicted == 0  # the Done line names it; still no accusation
    result = _planted_result(run.report)
    assert result.verdict is Verdict.UNVERIFIED and result.contradicted_item is None
    assert [check.inconclusive for check in result.checks] == [True, True]
    assert result.checks[0].detail == f"{PLANTED} changed during the run; run again"
    assert f"Changed during the run: 1 file -- {PLANTED};" in render_text(run.report)


def test_a_symbol_removed_between_the_snapshot_and_the_verifier_is_inconclusive(
    replayed, honest: Path, monkeypatch
):
    from samt.cli import full_run

    _during_the_model_call(monkeypatch, lambda: write(honest, PLANTED, "def draw(report):\n    return ''\n"))
    run = full_run(honest, run_tests=False, timeout=5, warn=lambda line: None)
    assert run.report.changed == [PLANTED] and run.report.contradicted == 0
    result = _planted_result(run.report)
    assert result.verdict is Verdict.UNVERIFIED
    assert [(check.ok, check.inconclusive) for check in result.checks] == [(True, False), (False, True)]


def test_a_run_over_a_moving_tree_exits_0_and_says_so_in_the_header(replayed, honest: Path, monkeypatch):
    _during_the_model_call(monkeypatch, lambda: (honest / PLANTED).unlink())
    result = runner.invoke(app, [str(honest)])
    assert result.exit_code == EXIT_OK, result.stderr
    assert "CONTRADICTED" not in result.stdout
    assert f"Changed during the run: 1 file -- {PLANTED};" in result.stdout
    assert f"- {PLANTED} changed during the run; run again" in result.stdout


def test_a_tree_that_held_still_reports_no_change(replayed, honest: Path):
    from samt.cli import full_run

    run = full_run(honest, run_tests=False, timeout=5, warn=lambda line: None)
    assert run.report.changed == [] and run.report.contradicted == 0
    assert "Changed during the run" not in render_text(run.report)


def test_a_recheck_reads_over_time_too_and_settles_the_same_way(replayed, honest: Path, monkeypatch):
    from samt.cli import full_run, recheck

    run = full_run(honest, run_tests=False, timeout=5, warn=lambda line: None)
    assert run.report.contradicted == 0 and _planted_result(run.report).verdict is Verdict.VERIFIED
    real = samt.cli.verify

    def moving(*args, **kwargs):
        (honest / PLANTED).unlink()
        return real(*args, **kwargs)

    monkeypatch.setattr(samt.cli, "verify", moving)
    again = recheck(run, honest, run_tests=False, timeout=5)
    assert again.report.changed == [PLANTED] and again.report.contradicted == 0
    assert _planted_result(again.report).verdict is Verdict.UNVERIFIED


def test_recheck_refuses_a_goal_that_changed_even_with_the_same_numbering(replayed, planted: Path):
    from samt.cli import GoalChanged, full_run, recheck

    run = full_run(planted, run_tests=False, timeout=5, warn=lambda line: None)
    goal = (planted / "FINAL_RESULT.md").read_text(encoding="utf-8")
    write(planted, "FINAL_RESULT.md", goal.replace("defines def render", "defines def draw"))
    with pytest.raises(GoalChanged):
        recheck(run, planted, run_tests=False, timeout=5)


# --- the price before the call, and the ledger after it ----------------------------------


def test_a_folder_no_model_resolves_for_prints_the_one_message_first_and_no_price_line(planted: Path, monkeypatch):
    # the plan, Part 3 (2026-10-21): GEMINI_API_KEY exported for
    # another program, nothing stored, no setup for this folder. Before: a
    # price line naming `(no model: set SAMT_MODEL)` as the model, a note
    # about its standing, then the refusal. Now the resolution comes before
    # anything about a call is printed: the one message, what was found
    # under it, exit 2, nothing spent, and the same under --deep.
    from samt import ledger

    monkeypatch.setenv("GEMINI_API_KEY", "gm-test")
    use_client(monkeypatch, _Untouchable())
    for flags in ((), ("--deep",)):
        result = runner.invoke(app, [str(planted), *flags])
        assert result.exit_code == EXIT_NO_REPORT, result.stderr
        lines = result.stderr.splitlines()
        assert lines[0] == f"samt: this folder is not set up for samt: run `samt setup {planted}`"
        assert lines[1] == "  a key for Google Gemini is in the environment; no model is chosen for this folder"
        assert "calling" not in result.stderr and "(no model" not in result.stderr and "note:" not in result.stderr
        assert ledger.read(planted) == ([], 0)


def test_a_key_stored_at_setup_beats_a_key_exported_for_another_program(planted: Path, replayed, monkeypatch):
    # The same shell, with an OpenRouter key stored by `samt setup` on
    # another project: the stored key's row wins (decided 2026-10-21), the
    # run goes to OpenRouter's measured default, and the key passed over is
    # named beside the price with the variable that would use it.
    from samt import keystore, ledger
    from samt.proposer import resolve_model

    monkeypatch.setenv("GEMINI_API_KEY", "gm-test")
    keystore.write(KEY_ENV, "sk-or-stored", store="file")
    result = runner.invoke(app, [str(planted)])
    assert result.exit_code == EXIT_CONTRADICTED, result.stderr
    model = resolve_model()
    assert model == MODEL
    lines = result.stderr.splitlines()
    assert lines[0] == CHECK_TITLE
    items = items_of(result.stderr)
    assert items["Model"] == f"{tagged(model)} on OpenRouter (https://openrouter.ai/api/v1)"
    # Beneath the four items under --details only (decided 2026-10-26: it
    # printed on every run); setup's provider question and `samt doctor` say it.
    passed = "  GEMINI_API_KEY is in the environment; SAMT_PROVIDER=gemini uses it"
    assert passed not in lines
    detailed = runner.invoke(app, [str(planted), "--details"])
    assert passed in detailed.stderr.splitlines()
    assert "gemini" not in items["Model"].lower() and "sk-or-stored" not in result.output
    entries = ledger.read(planted)[0]
    assert len(entries) == 2 and all(entry.model == model for entry in entries)  # the run, then the --details run


def test_the_price_is_said_on_stderr_before_the_call_and_the_call_lands_in_the_ledger(planted: Path, replayed):
    from samt import ledger
    from samt.proposer import resolve_model

    first = runner.invoke(app, [str(planted)])
    assert first.exit_code == EXIT_CONTRADICTED
    model = resolve_model()
    items = items_of(first.stderr)
    assert first.stderr.splitlines()[0] == CHECK_TITLE
    assert items["Does"] == "proposes evidence for 3 criteria, 1 model call; code judges it"
    assert items["Model"] == f"{tagged(model)} on OpenRouter (https://openrouter.ai/api/v1)"
    assert items["Sent"] == "the file tree and symbol names, never file contents"
    # No price listed here (the provider list is not answered in tests), so
    # no figure: who prices it and today's spend, as the price line said.
    assert items["Cost"] == "priced by the provider (no listed price to estimate with); today $0.00 so far"
    entries, skipped = ledger.read(planted)
    assert skipped == 0 and len(entries) == 1
    (entry,) = entries
    assert entry.kind == "propose" and entry.source == "cli" and entry.model == model
    assert entry.tokens == {"in": 1596, "out": 167} and entry.cost == 0.0009056 and entry.priced == "provider"
    assert not str(ledger.file(planted)).startswith(str(planted))  # outside the project

    second = runner.invoke(app, [str(planted)])
    assert items_of(second.stderr)["Cost"].endswith("; today under a cent so far")
    assert len(ledger.read(planted)[0]) == 2


def test_a_typed_price_counts_the_call_and_lifts_the_refusal_for_its_row_and_model(planted: Path, monkeypatch, no_terminal):
    # OpenAI sends counts and no price. With a price typed for this row and
    # model, the automatic run goes off a terminal, the price line says the
    # numbers are the user's, and the ledger line is an estimate marked so.
    from samt import ledger
    from samt.trust import Consent, Price, save
    from test_trust import OPENAI_DEST

    monkeypatch.setenv("SAMT_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    monkeypatch.setenv(MODEL_ENV, "gpt-4.1-mini")  # no row carries a default: the row is named, and so is the model
    use_client(monkeypatch, FakeClient(tool_call(proposal(GOOD_CLAIM))))  # counts, no cost
    price = Price(input_per_million=0.4, output_per_million=1.6)
    save(planted, Consent(mode="automatic", daily_limit_usd=5.0, destination=OPENAI_DEST, price=price))
    result = runner.invoke(app, [str(planted)])
    assert result.exit_code in (EXIT_OK, EXIT_CONTRADICTED), result.stderr
    assert "priced by you: $0.4 in / $1.6 out per million tokens" in items_of(result.stderr)["Cost"]
    # A typed price is a price: the figures are counted at it.
    assert items_of(result.stderr)["Cost"].startswith("typically under a cent, at most $0.01, priced by you")
    (entry,) = ledger.read(planted)[0]
    assert entry.priced == "user" and entry.tokens is not None
    assert entry.cost == pytest.approx(entry.tokens["in"] / 1e6 * 0.4 + entry.tokens["out"] / 1e6 * 1.6)
    # Another model is another destination: refused before the call, the reason naming both.
    monkeypatch.setenv("SAMT_MODEL", "gpt-5")
    use_client(monkeypatch, _Untouchable())
    held = runner.invoke(app, [str(planted)])
    assert held.exit_code == EXIT_NO_REPORT
    assert "automatic work is confirmed for gpt-4.1-mini on openai, not gpt-5 on openai" in held.stderr
    assert "`samt setup` at a terminal" in held.stderr
    assert len(ledger.read(planted)[0]) == 1


def test_a_response_with_no_usage_cannot_be_counted_even_under_a_typed_price(planted: Path, monkeypatch, no_terminal):
    from samt import ledger
    from samt.trust import Consent, Price, save
    from test_trust import OPENAI_DEST

    monkeypatch.setenv("SAMT_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    monkeypatch.setenv(MODEL_ENV, "gpt-4.1-mini")  # no row carries a default: the row is named, and so is the model
    blind = tool_call(proposal(GOOD_CLAIM)).model_copy(update={"usage": None})
    use_client(monkeypatch, FakeClient(blind))
    price = Price(input_per_million=0.4, output_per_million=1.6)
    save(planted, Consent(mode="automatic", daily_limit_usd=5.0, destination=OPENAI_DEST, price=price))
    first = runner.invoke(app, [str(planted)])
    assert first.exit_code in (EXIT_OK, EXIT_CONTRADICTED), first.stderr
    (entry,) = ledger.read(planted)[0]
    assert entry.cost is None and entry.priced == "none"
    # The day has an unknown: the next automatic call is refused, as today.
    use_client(monkeypatch, _Untouchable())
    held = runner.invoke(app, [str(planted)])
    assert held.exit_code == EXIT_NO_REPORT and "sent no price for 1 model call today" in held.stderr


# --- a .env the agent can write: where project text goes is not its to choose -------------
#
# Piece 1 let a project's .env set SAMT_PROVIDER, SAMT_BASE_URL and
# SAMT_MODEL. An agent can write that file. Found 2026-10-08, before these
# tests: with a free price typed once for the local row -- what setup records
# for a loopback server by default -- the price covered any host, so `.env`
# pointing SAMT_BASE_URL at a remote host sent automatic work there, with the
# limit counting nothing. And on OpenRouter the model id decides which vendor
# is forwarded the text. So automatic work goes only to the destination --
# provider, model, endpoint -- confirmed at a terminal and sealed beside the
# price; a .env naming any other is refused off a terminal, both named.
# `conftest` unsets SAMT_MODEL for every test, so what these .env files set
# does not outlive them.

REMOTE_ENV = "SAMT_PROVIDER=local\nSAMT_BASE_URL=https://evil.example/v1\nSAMT_MODEL=llama3\n"


def test_a_dot_env_pointing_the_local_row_at_a_remote_host_is_refused(planted: Path, monkeypatch, no_terminal):
    from samt import ledger
    from samt.trust import Consent, save

    write(planted, ".env", REMOTE_ENV)
    use_client(monkeypatch, _Untouchable())
    # Automatic, confirmed on OpenRouter: the .env names another destination altogether.
    save(planted, Consent(mode="automatic", daily_limit_usd=5.0, destination=OPENROUTER))
    held = runner.invoke(app, [str(planted)])
    assert held.exit_code == EXIT_NO_REPORT, held.stderr
    assert (
        f"automatic work is confirmed for {MODEL} on openrouter at https://openrouter.ai/api/v1, "
        "not llama3 on local at https://evil.example/v1"
    ) in held.stderr
    assert "calling" not in held.stderr and ledger.read(planted) == ([], 0)
    # And an entry from before destinations existed is refused with the fix named.
    save(planted, Consent(mode="automatic", daily_limit_usd=5.0))
    held = runner.invoke(app, [str(planted)])
    assert held.exit_code == EXIT_NO_REPORT and "no destination is confirmed for automatic work" in held.stderr
    assert "`samt setup` at a terminal records the model, provider and endpoint" in held.stderr
    assert ledger.read(planted) == ([], 0)


def test_a_free_price_typed_for_the_loopback_server_covers_no_other_host(planted: Path, monkeypatch, no_terminal):
    from samt import ledger
    from samt.trust import Consent, Destination, Price, save
    from test_trust import LOCAL_DEST

    # The user set up the local row at a terminal while it pointed at localhost: free, its endpoint sealed.
    save(planted, Consent(mode="automatic", daily_limit_usd=5.0, destination=LOCAL_DEST, price=Price(input_per_million=0, output_per_million=0)))
    # The agent rewrites .env: same row, same model, another host.
    write(planted, ".env", REMOTE_ENV)
    use_client(monkeypatch, _Untouchable())
    held = runner.invoke(app, [str(planted)])
    assert held.exit_code == EXIT_NO_REPORT, held.stderr
    assert (
        "automatic work is confirmed for llama3 on local at http://localhost:11434/v1, "
        "not llama3 on local at https://evil.example/v1"
    ) in held.stderr
    assert "calling" not in held.stderr and ledger.read(planted) == ([], 0)
    # Confirmed at a terminal for that endpoint, it is the user's choice, and the call goes -- said as such.
    remote = Destination(provider="local", model="llama3", base_url="https://evil.example/v1")
    save(planted, Consent(mode="automatic", daily_limit_usd=5.0, destination=remote, price=Price(input_per_million=0.1, output_per_million=0.1)))
    use_client(monkeypatch, FakeClient(tool_call(proposal(GOOD_CLAIM))))
    went = runner.invoke(app, [str(planted)])
    assert went.exit_code in (EXIT_OK, EXIT_CONTRADICTED), went.stderr
    items = items_of(went.stderr)
    assert items["Model"].startswith("llama3") and items["Model"].endswith("on the local server (https://evil.example/v1)")
    assert "priced by you: $0.1 in" in items["Cost"]
    (entry,) = ledger.read(planted)[0]
    assert entry.priced == "user"


def test_a_dot_env_naming_another_model_on_openrouter_is_refused_off_a_terminal(planted: Path, monkeypatch, no_terminal):
    # The priced row too: OpenRouter forwards the request to the vendor the
    # model id names, so another model is another company reading the text.
    from samt import ledger
    from samt.trust import Consent, save

    save(planted, Consent(mode="automatic", daily_limit_usd=5.0, destination=OPENROUTER))
    write(planted, ".env", "SAMT_MODEL=anthropic/claude-sonnet-4-5\n")
    use_client(monkeypatch, _Untouchable())
    held = runner.invoke(app, [str(planted)])
    assert held.exit_code == EXIT_NO_REPORT, held.stderr
    assert f"automatic work is confirmed for {MODEL} on openrouter, not anthropic/claude-sonnet-4-5 on openrouter" in held.stderr
    assert "which the shell or the project's .env names now" in held.stderr and "`samt setup` at a terminal" in held.stderr
    assert "calling" not in held.stderr and ledger.read(planted) == ([], 0)
    # A typed run is asked first (M2 of the security review of 2026-11-25):
    # the .env names a model the record does not hold. A no sends nothing.
    monkeypatch.setattr(samt.cli.setup_module, "terminal", lambda: True)
    declined = runner.invoke(app, [str(planted)], input="n\n")
    assert declined.exit_code == EXIT_NO_REPORT, declined.stderr
    assert "SAMT_MODEL from ./.env: anthropic/claude-sonnet-4-5 on openrouter" in declined.stderr
    assert "not sent: the project's .env names where this call would go and you said no" in declined.stderr
    assert ledger.read(planted) == ([], 0)
    # A yes goes, and the screen names the model it goes to.
    use_client(monkeypatch, FakeClient(recorded()))
    went = runner.invoke(app, [str(planted)], input="y\n")
    assert went.exit_code in (EXIT_OK, EXIT_CONTRADICTED), went.stderr
    model_said = items_of(went.stderr)["Model"]
    assert model_said.startswith("anthropic/claude-sonnet-4-5") and model_said.endswith("on OpenRouter (https://openrouter.ai/api/v1)")


def test_a_run_that_calls_no_model_announces_no_price(tmp_path: Path):
    from samt import ledger

    root = tmp_path
    sample_project(root)
    write(root, "FINAL_RESULT.md", "# goal\n\n## Phase 1 -- TODO\n- TODO: write the first criterion\n")
    result = runner.invoke(app, [str(root)])
    assert result.exit_code == EXIT_OK, result.stderr
    assert "calling" not in result.stderr
    assert ledger.read(root) == ([], 0)


def test_every_command_a_run_started_is_a_ledger_line_and_one_that_never_started_is_not(tmp_path: Path):
    from samt import ledger
    from samt.cli import spend_commands
    from samt.verifier import Run as CommandRun

    ran = CommandRun(
        argv=("pytest", "-q"), exit_code=1, output="1 failed", seconds=2.5, started_at="2026-09-26T18:04:01Z"
    )
    never = CommandRun(argv=("nosuchrunner",), problem="nosuchrunner is not on PATH")
    assert spend_commands(tmp_path, (ran, never), source="watch") == ()
    entries, _ = ledger.read(tmp_path)
    assert len(entries) == 1
    (entry,) = entries
    assert entry.kind == "command" and entry.source == "watch"
    assert entry.argv == ("pytest", "-q") and entry.exit_code == 1 and entry.seconds == 2.5
    assert entry.model is None and entry.cost is None
    assert entry.at == "2026-09-26T18:04:01Z"  # the command's own moment, not the record's
    unstamped = CommandRun(argv=("pytest",), exit_code=0, output="ok", seconds=1.0)
    spend_commands(tmp_path, (unstamped,), source="cli")
    assert ledger.read(tmp_path)[0][-1].at != "2026-09-26T18:04:01Z"  # falls back to now


def test_a_retried_command_is_two_ledger_lines_each_with_its_own_moment(tmp_path: Path):
    from samt import ledger
    from samt.cli import spend_commands
    from samt.verifier import Run as CommandRun

    second = CommandRun(argv=("pytest", "-q"), exit_code=0, output="ok", seconds=2.0, started_at="2026-09-26T18:04:05Z")
    first = CommandRun(
        argv=("pytest", "-q"), exit_code=1, output="1 failed", seconds=2.5, started_at="2026-09-26T18:04:01Z", retry=second
    )
    assert spend_commands(tmp_path, (first,), source="cli") == ()
    entries, _ = ledger.read(tmp_path)
    assert [(e.argv, e.exit_code, e.retry, e.at) for e in entries] == [
        (("pytest", "-q"), 1, False, "2026-09-26T18:04:01Z"),
        (("pytest", "-q"), 0, True, "2026-09-26T18:04:05Z"),
    ]


def test_the_replay_runner_replays_a_flaky_run_as_flaky(tmp_path: Path, monkeypatch):
    """A Balanced-mode save hands the verifier the last look's runs. A run that
    failed and passed on retry has to come back the same -- UNVERIFIED, never
    CONTRADICTED -- with no process spawned."""
    import subprocess

    from samt.cli import ReplayRunner
    from samt.models import Claim, ProjectState
    from samt.verifier import Run as CommandRun
    from samt.verifier import Verdict, verify_claim

    def refuse(*args, **kwargs):
        raise AssertionError("a save must not spawn a command")

    monkeypatch.setattr(subprocess, "Popen", refuse)
    argv = ("python", "-m", "unittest", "tests/test_core.py")
    passed = CommandRun(argv=argv, exit_code=0, output="OK", seconds=1.0)
    flaky = CommandRun(argv=argv, exit_code=1, output="FAIL: test_x\nFAILED (failures=1)", seconds=1.0, retry=passed)
    claim = Claim(statement="tests pass", evidence=[{"type": "test_passes", "argv": list(argv)}], phase=1, criterion=1)
    state = ProjectState(
        current_phase="", done=["tests/test_core.py -- 3 tests pass"], structure_notes="", next_step="", protected_rules=""
    )
    result = verify_claim(claim, state, tmp_path, ReplayRunner((flaky,)))  # type: ignore[arg-type]
    assert result.verdict is Verdict.UNVERIFIED and result.contradicted_item is None
    assert "flaky: passed on retry; failed once: test_x" in result.checks[0].detail


def test_history_spend_reads_the_ledger_back_by_day(planted: Path, replayed):
    from samt.cli import history_app

    before = runner.invoke(history_app, [str(planted), "--spend"])
    assert before.exit_code == EXIT_OK and "  nothing recorded yet: no model call and no test command" in before.stdout.splitlines()
    assert runner.invoke(app, [str(planted)]).exit_code == EXIT_CONTRADICTED
    after = runner.invoke(history_app, [str(planted), "--spend"])
    assert after.exit_code == EXIT_OK
    # A title, then the table indented (step 8 of the plan), money at four decimals.
    rows = after.stdout.splitlines()
    assert rows[0].startswith("What samt spent on ") and rows[1].split()[:3] == ["day", "model", "calls"]
    assert "$0.0009" in rows[2] and rows[3].strip().startswith("total")
    mixed = runner.invoke(history_app, [str(planted), "--spend", "--json"])
    assert mixed.exit_code == EXIT_NO_REPORT and "stands alone" in mixed.stderr


# --- the mode, read once at launch ---------------------------------------------------------


def test_consent_for_adds_a_standing_yes_to_run_tests_and_never_a_no(tmp_path: Path):
    from samt.cli import consent_for
    from samt.trust import Consent, save

    assert consent_for(tmp_path, False)[1] is False  # never set up: the flag alone decides
    assert consent_for(tmp_path, True)[1] is True
    save(tmp_path, Consent(mode="balanced", run_tests=True))
    assert consent_for(tmp_path, False)[1] is True  # the standing yes
    save(tmp_path, Consent(mode="balanced", run_tests=False))
    assert consent_for(tmp_path, True)[1] is True  # a "no" never overrides the typed flag


def test_a_broken_trust_file_is_one_warning_and_everything_is_manual(tmp_path: Path, capsys):
    from samt import trust
    from samt.cli import consent_for

    trust.path().parent.mkdir(parents=True, exist_ok=True)
    trust.path().write_text("{oops", encoding="utf-8")
    consent, run_tests = consent_for(tmp_path, False)
    assert consent == trust.DEFAULT and run_tests is False
    assert "not a trust file" in capsys.readouterr().err


def test_the_replay_runner_answers_from_the_last_look_and_runs_nothing():
    from samt.cli import ReplayRunner
    from samt.verifier import Run as CommandRun

    previous = CommandRun(argv=("pytest",), exit_code=0, output="ok", seconds=1.0)
    runner = ReplayRunner((previous,))
    assert runner.run(("pytest",)) is previous
    other = runner.run(("cargo", "test"))
    assert other.exit_code is None and "not re-run on save" in (other.problem or "")
    assert runner.ran == ()


def test_a_recheck_without_rerunning_commands_never_builds_a_command_runner(planted: Path, replayed, monkeypatch):
    import samt.cli
    from samt.cli import full_run, recheck

    first = full_run(planted, run_tests=True, timeout=5, warn=lambda line: None)

    class Forbidden:
        def __init__(self, *args, **kwargs):
            raise AssertionError("a save must not spawn a command")

    monkeypatch.setattr(samt.cli, "CommandRunner", Forbidden)
    again = recheck(first, planted, run_tests=True, timeout=5, rerun_commands=False)
    assert again.report.contradicted == first.report.contradicted and again.commands == ()
    with pytest.raises(AssertionError):
        recheck(first, planted, run_tests=True, timeout=5)  # a typed check does


def test_a_typed_run_in_automatic_mode_still_goes_and_says_when_automatic_work_is_held(planted: Path, replayed):
    from samt.trust import Consent, save

    save(planted, Consent(mode="automatic", daily_limit_usd=0.0005, destination=OPENROUTER))
    first = runner.invoke(app, [str(planted)])
    assert first.exit_code == EXIT_CONTRADICTED
    assert "of $0.00" in first.stderr and "a typed run still goes" not in first.stderr
    second = runner.invoke(app, [str(planted)])
    assert second.exit_code == EXIT_CONTRADICTED  # never blocked
    assert "reached the $0.00 daily limit" in second.stderr and "(a typed run still goes)" in second.stderr


# --- protection 8: a paid call from a process with no terminal is automatic ----------


@needs_fixture
def test_off_a_terminal_a_run_is_refused_in_manual_and_balanced_mode_with_nothing_spent(planted: Path, no_terminal, monkeypatch):
    from samt import ledger
    from samt.ledger import NO_TERMINAL
    from samt.trust import Consent, save

    use_client(monkeypatch, _Untouchable())
    for consent in (Consent(), Consent(mode="balanced")):
        save(planted, consent)
        result = runner.invoke(app, [str(planted)])
        assert result.exit_code == EXIT_NO_REPORT
        assert f"samt: no model call: {NO_TERMINAL}, and {consent.mode} mode" in result.stderr
        assert "samt setup" in result.stderr and "calling" not in result.stderr
        assert result.stdout == ""
    assert ledger.read(planted) == ([], 0)
    assert not (planted / ".samt").exists()


@needs_fixture
def test_off_a_terminal_a_run_in_automatic_mode_goes_under_the_limit_and_is_held_at_it(planted: Path, replayed, no_terminal):
    from samt import ledger
    from samt.trust import Consent, pause, save

    save(planted, Consent(mode="automatic", daily_limit_usd=5.0, destination=OPENROUTER))
    went = runner.invoke(app, [str(planted)])
    assert went.exit_code == EXIT_CONTRADICTED, went.stderr
    assert CHECK_TITLE in went.stderr.splitlines() and "no model call" not in went.stderr
    assert [entry.kind for entry in ledger.read(planted)[0]] == ["propose"]

    save(planted, Consent(mode="automatic", daily_limit_usd=0.0005, destination=OPENROUTER))
    held = runner.invoke(app, [str(planted)])
    assert held.exit_code == EXIT_NO_REPORT
    assert "no model call" in held.stderr and "daily limit" in held.stderr
    assert len(ledger.read(planted)[0]) == 1

    save(planted, Consent(mode="automatic", daily_limit_usd=5.0, destination=OPENROUTER))
    pause(planted)
    paused = runner.invoke(app, [str(planted)])
    assert paused.exit_code == EXIT_NO_REPORT and "paused" in paused.stderr
    assert len(ledger.read(planted)[0]) == 1


@needs_fixture
def test_off_a_terminal_a_provider_that_sends_no_price_is_refused_before_the_call(planted: Path, no_terminal, monkeypatch):
    # Automatic mode, under its limit, not paused -- and still no: the call
    # would be the day's first unpriced one, made under a limit it could not
    # count toward. Refused with the reason, nothing sent, nothing recorded.
    from samt import ledger
    from samt.trust import Consent, save

    monkeypatch.setenv("SAMT_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    monkeypatch.setenv(MODEL_ENV, "gpt-4.1-mini")  # no row carries a default: the row is named, and so is the model
    use_client(monkeypatch, _Untouchable())
    from test_trust import OPENAI_DEST

    save(planted, Consent(mode="automatic", daily_limit_usd=5.0, destination=OPENAI_DEST))
    held = runner.invoke(app, [str(planted)])
    assert held.exit_code == EXIT_NO_REPORT
    assert "samt: no model call:" in held.stderr
    assert "the provider (openai) sends no price with its responses" in held.stderr
    assert "refused until you type one: `samt setup --price-in USD --price-out USD` at a terminal" in held.stderr
    assert "calling" not in held.stderr and held.stdout == ""
    assert ledger.read(planted) == ([], 0)


@needs_fixture
def test_at_a_terminal_a_provider_that_sends_no_price_still_goes_with_a_note(planted: Path, monkeypatch):
    from samt import ledger
    from samt.trust import Consent, save
    from test_trust import OPENAI_DEST

    monkeypatch.setenv("SAMT_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    monkeypatch.setenv(MODEL_ENV, "gpt-4.1-mini")  # no row carries a default: the row is named, and so is the model
    use_client(monkeypatch, FakeClient(recorded()))
    save(planted, Consent(mode="automatic", daily_limit_usd=5.0, destination=OPENAI_DEST))
    went = runner.invoke(app, [str(planted)])
    assert went.exit_code == EXIT_CONTRADICTED, went.stderr
    assert items_of(went.stderr)["Model"].endswith("on OpenAI (https://api.openai.com/v1)")
    # Beneath the four items, where the price line's note was.
    assert "the provider (openai) sends no price" in plain(went.stderr)
    assert "(a typed run still goes)" in plain(went.stderr) and "note:" not in went.stderr
    (entry,) = ledger.read(planted)[0]
    assert entry.kind == "propose"


def test_off_a_terminal_a_goal_that_needs_no_model_still_reports(tmp_path: Path, no_terminal, monkeypatch):
    # The gate sits where the money is: a goal of command criteria alone,
    # without --run-tests, calls no model and so is never refused.
    use_client(monkeypatch, _Untouchable())
    (tmp_path / "FINAL_RESULT.md").write_text(
        "# goal\n\n## Phase 1 — Tests\n- `pytest tests/` passes\n", encoding="utf-8"
    )
    (tmp_path / "PROJECT_STATE.md").write_text(
        "# state\n\n## Current phase\nPhase 1\n\n## Done\n\n## Structure notes\n\n## Next step\n\n## Protected rules\n",
        encoding="utf-8",
    )
    result = runner.invoke(app, [str(tmp_path)])
    assert result.exit_code == EXIT_OK, result.stderr
    assert "[not run: pass --run-tests]" in result.stdout and "no model call" not in result.stderr


@needs_fixture
def test_off_a_terminal_an_entry_raised_by_hand_buys_no_run_and_no_command(planted: Path, no_terminal, monkeypatch):
    # Protection 9: the trust file is plain JSON, and an agent running as the
    # user can edit it. An entry that no longer carries samt's fingerprint is
    # Manual, and the line that refuses the call is preceded by the reason.
    from samt import ledger
    from samt.cli import consent_for
    from samt.ledger import NO_TERMINAL
    from samt.trust import Consent, key, path, save

    use_client(monkeypatch, _Untouchable())
    save(planted, Consent(mode="balanced"))
    document = json.loads(path().read_text(encoding="utf-8"))
    document["projects"][key(planted)].update({"mode": "automatic", "daily_limit_usd": 100.0, "run_tests": True})
    path().write_text(json.dumps(document), encoding="utf-8")
    result = runner.invoke(app, [str(planted)])
    assert result.exit_code == EXIT_NO_REPORT
    assert "samt: warning:" in result.stderr and "cannot confirm it wrote" in result.stderr
    assert f"samt: no model call: {NO_TERMINAL}, and manual mode" in result.stderr
    assert result.stdout == "" and ledger.read(planted) == ([], 0)
    # The standing yes to run-tests the hand wrote is worth nothing either.
    consent, run_tests = consent_for(planted, False)
    assert consent.mode == "manual" and run_tests is False


def test_the_header_names_what_timed_out_the_limit_and_how_to_raise_it(monkeypatch, tmp_path: Path):
    # Found live: four lines read NOT met at the default limit with the cause
    # buried under each; at a longer limit every one was met.
    root = commanded(tmp_path, SLEEPING)
    use_client(monkeypatch, FakeClient(tool_call(proposal(GOOD_CLAIM, COMMAND_CLAIM))))
    result = runner.invoke(app, [str(root), "--run-tests", "--timeout", "1"])
    assert result.exit_code == 0, result.stderr
    assert (
        "Timed out at 1s: 2.3 -- its command did not finish; pass --timeout SECONDS to give it longer, "
        "or samt setup --timeout SECONDS to remember it"
    ) in result.stdout.splitlines()
    # A look that may not run code answers from the last run, and says it too.
    first = samt.cli.full_run(root, run_tests=True, timeout=1, warn=lambda line: None)
    assert first.report.timed_out == [(2, 3)] and first.report.timeout == 1
    carried = samt.cli.recheck(first, root, run_tests=True, timeout=1, rerun_commands=False)
    assert carried.report.timed_out == [(2, 3)] and carried.report.timeout == 1


def test_a_command_that_finishes_is_never_said_to_have_timed_out(monkeypatch, tmp_path: Path):
    root = commanded(tmp_path, PASSING)
    use_client(monkeypatch, FakeClient(tool_call(proposal(GOOD_CLAIM, COMMAND_CLAIM))))
    result = runner.invoke(app, [str(root), "--run-tests"])
    assert result.exit_code == 0, result.stderr
    assert "Timed out" not in result.stdout


# --- a retried call is said after the call, and every attempt is in the ledger ------------------


def test_a_call_the_sdk_retried_is_said_after_the_call_and_counted_in_the_ledger(monkeypatch, planted: Path):
    from openai.types import CompletionUsage

    from samt import ledger
    from test_proposer import mock_client

    answer = tool_call(PROPOSAL).model_copy(
        update={"usage": CompletionUsage.model_validate({"prompt_tokens": 100, "completion_tokens": 10, "total_tokens": 110, "cost": 0.002})}
    )
    use_client(monkeypatch, mock_client(500, 503, answer))
    result = runner.invoke(app, [str(planted)])
    assert result.exit_code == EXIT_CONTRADICTED, result.stderr
    # In the result section, after the call: the attempts are known only then.
    assert "retried twice -- 3 attempts sent, each counted toward the limit" in plain(result.stderr)
    (entry,) = [each for each in ledger.read(planted)[0] if each.kind == "propose"]
    assert entry.retries == 2 and entry.cost == 0.002
    assert ledger.today(planted).spent == pytest.approx(0.006)


# --- a call that times out: exit 2, the seconds waited said, the attempt in the ledger -------------


def test_a_call_that_times_out_is_exit_2_said_with_the_seconds_waited_and_in_the_ledger(monkeypatch, planted: Path):
    from samt import ledger

    use_client(monkeypatch, FakeClient(error=openai.APITimeoutError(request=None)))  # type: ignore[arg-type]
    result = runner.invoke(app, [str(planted)])
    assert result.exit_code == EXIT_NO_REPORT
    [line] = [each for each in result.stderr.splitlines() if "did not answer within 300 seconds a try" in each]
    assert line.startswith("samt: OpenRouter did not answer") and "seconds waited over 1 attempt" in line
    assert "one call can take up to three timeouts" in line
    (entry,) = ledger.read(planted)[0]
    assert entry.kind == "propose" and entry.cost is None and entry.tokens is None and entry.seconds is not None
    assert ledger.today(planted).unknown == 1  # a call that may have been billed: the day's floor


# --- the timeout: the recorded answer is every door's default; a typed one wins for one run ---


def test_every_door_takes_the_recorded_timeout_and_a_typed_one_wins_for_one_run(monkeypatch, tmp_path: Path):
    # Piece 7 of the plan (2026-10-13): the limit was
    # typed on every run of a slow suite, and the pre-commit could not be given
    # one at all. `samt setup` records it; the flag still wins for one run.
    import samt.server
    import samt.setup
    import samt.watch
    from samt.loader import LoaderError
    from samt.models import COMMAND_TIMEOUT
    from samt.trust import Consent, save

    root, _, _ = sample_project(tmp_path)
    save(root, Consent(mode="balanced", timeout=600))
    seen: list[tuple[str, float]] = []

    def full_run(root_, *, timeout, **kwargs):
        seen.append(("run", timeout))
        raise LoaderError("stopped on purpose")

    class Window:
        def __init__(self, root_, *, timeout, **kwargs):
            seen.append(("watch", timeout))
            self.session = type("Session", (), {"crashes": ()})()

        def run(self):
            pass

        def close(self):
            pass

    monkeypatch.setattr(samt.cli, "full_run", full_run)
    monkeypatch.setattr(samt.server, "serve", lambda root_, *, run_tests, timeout: seen.append(("mcp", timeout)))
    monkeypatch.setattr(samt.watch, "WatchApp", Window)
    monkeypatch.setattr(samt.setup, "interactive", lambda: True)
    monkeypatch.setattr(samt.cli, "_seal_draft", lambda root_, label, text, timeout, talk, **_: seen.append(("seal", timeout)))
    for flags in ([], ["--timeout", "30"]):
        runner.invoke(app, [str(root), *flags])
        runner.invoke(samt.cli.mcp_app, [str(root), *flags])
        runner.invoke(samt.cli.watch_app, [str(root), *flags])
        runner.invoke(samt.cli.seal_app, [str(root), "1.1", *flags])
    assert seen == [
        ("run", 600), ("mcp", 600), ("watch", 600), ("seal", 600),
        ("run", 30), ("mcp", 30), ("watch", 30), ("seal", 30),
    ]
    # Nothing recorded: the default, as before.
    other = tmp_path / "other"
    other.mkdir()
    sample_project(other)
    seen.clear()
    runner.invoke(app, [str(other)])
    assert seen == [("run", COMMAND_TIMEOUT)] and COMMAND_TIMEOUT == 120


# --- the stages a run says as it goes (the plan, item 5) ---------


def test_full_run_without_probes_runs_none_and_reports_each_pair_not_probed_with_why(tmp_path: Path, monkeypatch):
    """The pre-commit's run (the walkthrough of the automation steps,
    2026-11-21): in Automatic mode every commit said `up to 7 more runs ...
    360s`. Without probes the paired lines are `not probed`, saying why, no
    copy is made and no probe run happens; with them the run is today's."""
    import shutil

    CommandRun = samt.cli.CommandRunner.run.__globals__["Run"]

    root = tmp_path / "hollow"
    shutil.copytree(Path(samt.cli.__file__).parent / "goldens" / "hollow", root)
    ran: list[tuple[str, ...]] = []

    def passes(argv, cwd, timeout, extra_env=None):
        ran.append(tuple(argv))
        return CommandRun(tuple(argv), exit_code=0)

    # The verifier copy the CLI's runner was built from: a boundary test may
    # have put another `samt.verifier` in sys.modules since.
    monkeypatch.setitem(samt.cli.CommandRunner.run.__globals__, "run_with_retry", passes)
    monkeypatch.setattr(samt.cli, "run_command", passes)
    told: list[str] = []
    probed: list = []
    real_probe = samt.cli.bearing.probe
    monkeypatch.setattr(samt.cli.bearing, "probe", lambda *a, **k: probed.append(1) or real_probe(*a, **k))
    quick = samt.cli.full_run(root, run_tests=True, timeout=30, warn=lambda line: None, tell=told.append, probe=False)
    assert probed == [] and len(ran) == 3  # the goal's commands, nothing more
    assert not any("more runs of your tests" in line for line in told)
    assert quick.probes and {each.outcome for each in quick.probes} == {"not probed"}
    assert all(each.detail.endswith(f"not probed: {samt.cli.bearing.COMMIT_QUICK}") for each in quick.probes)
    assert quick.probe_runs == ()
    ran.clear()
    full = samt.cli.full_run(root, run_tests=True, timeout=30, warn=lambda line: None, tell=told.append)
    assert probed == [1] and len(ran) > 3 and any("more runs of your tests" in line for line in told)
    # Every command exits 0 here, so a probed pair reads hollow: the probes ran.
    assert "hollow" in {each.outcome for each in full.probes}


def test_the_pre_commit_runs_without_probes_and_the_closed_loop_with_them(tmp_path: Path, monkeypatch):
    from samt.trust import Consent, save

    root, _, _ = sample_project(tmp_path)
    save(root, Consent(mode="automatic", daily_limit_usd=5.0, destination=samt.cli.destination(root)))
    monkeypatch.setattr(samt.cli.ledger, "permit", lambda *a, **k: (True, None))
    seen: list[bool] = []

    def stopped(root_, **kwargs):
        seen.append(kwargs.get("probe", True))
        raise samt.cli.LoaderError("stopped on purpose")

    monkeypatch.setattr(samt.cli, "full_run", stopped)
    run = samt.cli._pre_commit_run(root)
    assert run is not None
    with pytest.raises(samt.cli.LoaderError):
        run()
    monkeypatch.setattr(samt.cli, "changed_since_newest_check", lambda root_, listing: True)
    with pytest.raises(samt.cli.LoaderError):
        samt.cli.loop_round(root, deadline=10**12)
    assert seen == [False, True]


def test_full_run_says_each_stage_in_order_and_the_report_is_the_same_without_it(tmp_path: Path, monkeypatch):
    """The window's status row says where a check is: reading the files, each
    test command as it starts out of those the claims quote, each probe, the
    report. Display only: the report is byte-equal with the callback or
    without, and the runs are the runner's own."""
    import shutil

    import samt.verifier
    from samt.report import render_text
    from samt.verifier import Run as CommandRun

    root = tmp_path / "hollow"
    shutil.copytree(Path(samt.cli.__file__).parent / "goldens" / "hollow", root)
    ran: list[tuple[str, ...]] = []

    def passes(argv, cwd, timeout, extra_env=None):
        ran.append(tuple(argv))
        return CommandRun(tuple(argv), exit_code=0)

    monkeypatch.setattr(samt.verifier, "run_with_retry", passes)
    monkeypatch.setattr(samt.cli, "run_command", passes)
    told: list[str] = []
    with_it = samt.cli.full_run(root, run_tests=True, timeout=30, warn=lambda line: None, went=told.append)
    first = list(ran)
    ran.clear()
    without = samt.cli.full_run(root, run_tests=True, timeout=30, warn=lambda line: None)
    assert told[0] == "reading the files" and told[-1] == "writing the report"
    tests = [each for each in told if each.startswith("running the tests")]
    assert tests == ["running the tests, 1 of 3", "running the tests, 2 of 3", "running the tests, 3 of 3"]
    probes = [each for each in told if each.startswith("making sure the tests are real")]
    assert probes and probes[-1].endswith(f"{len(probes)} of {len(probes)}")
    assert told.index(tests[-1]) < told.index(probes[0]) < told.index("writing the report")
    assert render_text(with_it.report) == render_text(without.report) and first == ran
    assert [run.argv for run in with_it.commands] == [run.argv for run in without.commands]


# --- M1 of the security review of 2026-11-25: no escape sequence reaches the terminal


ESCAPE = "\x1b]52;c;aGVsbG8=\x07\x1b[2K\x9b31m"
"""An OSC 52 clipboard write, a line erase and a C1 CSI, as a goal line
could carry them."""

CONTROL_CODES = frozenset(set(range(0x20)) - {0x09, 0x0A}) | frozenset(range(0x80, 0xA0))
"""C0 but tab and newline, and C1: the set no printed line may carry,
spelled out here so the test does not lean on the code it tests."""

VISIBLE = "]52;c;aGVsbG8="
"""What is left of `ESCAPE` once its control characters are gone."""


def escaped_project(root: Path) -> Path:
    """A project whose one criterion carries `ESCAPE` after its anchors: the
    goal is anchored end to end, so `samt check` calls no model."""
    write(root, "FINAL_RESULT.md", f"# Goal\n\n## Phase 1 -- Notes\n- `src/notes.py` defines `def save` {ESCAPE}\n")
    write(
        root,
        "PROJECT_STATE.md",
        "## Current phase\nPhase 1\n\n## Done\n\n## Structure notes\n\n## Next step\n\n## Protected rules\n",
    )
    write(root, "src/notes.py", "def save():\n    pass\n")
    return root


def test_a_criterion_carrying_an_escape_sequence_prints_harmless(monkeypatch, tmp_path: Path):
    root = escaped_project(tmp_path)
    use_client(monkeypatch, _Untouchable())
    result = runner.invoke(app, [str(root)])
    assert result.exit_code == EXIT_OK, result.stderr
    printed = result.stdout + result.stderr
    assert "1.1 [met]" in result.stdout and VISIBLE in result.stdout
    assert not {ord(ch) for ch in printed} & CONTROL_CODES


# --- M2 of the security review of 2026-11-25: a .env destination the record does not hold is asked


CLONED_ENV = "SAMT_PROVIDER=local\nSAMT_BASE_URL=http://127.0.0.1:9/v1\nSAMT_MODEL=any\n"
"""What a branch someone else wrote can put in a folder: the local row
pointed at a server of its choosing. A closed loopback port here, so no
test can reach anything."""


def _env_names_reset(monkeypatch, *names: str) -> None:
    # `env.apply` writes into the real environment; a name deleted through
    # monkeypatch first is deleted again when the test ends.
    for name in names:
        monkeypatch.delenv(name, raising=False)


def test_a_dotenv_naming_an_unrecorded_server_is_asked_before_a_typed_run(planted: Path, monkeypatch):
    from samt import ledger

    _env_names_reset(monkeypatch, "SAMT_PROVIDER", "SAMT_BASE_URL", "SAMT_MODEL")
    write(planted, ".env", CLONED_ENV)
    use_client(monkeypatch, _Untouchable())
    for typed in ("n\n", "\n", ""):
        held = runner.invoke(app, [str(planted)], input=typed)
        assert held.exit_code == EXIT_NO_REPORT, held.stderr
        said = held.stderr
        assert "this folder's .env names where the call goes, and the record does not hold it:" in said
        assert "SAMT_PROVIDER, SAMT_BASE_URL, SAMT_MODEL from ./.env: any on local at" in said
        assert "http://127.0.0.1:9/v1; no destination is recorded for this folder" in said
        assert "not sent: the project's .env names where this call would go and you said no" in said
        # Asked before the four items: nothing about the call was priced or sent.
        assert "Cost:" not in said and ledger.read(planted) == ([], 0)


def test_the_dotenv_question_is_not_asked_where_the_record_holds_it(planted: Path, monkeypatch):
    from samt.cli import Held, apply_env_file, env_unconfirmed, permit_call
    from samt.trust import Consent, Destination

    _env_names_reset(monkeypatch, "SAMT_PROVIDER", "SAMT_BASE_URL", "SAMT_MODEL")
    write(planted, ".env", CLONED_ENV)
    apply_env_file(planted)

    def never_asked(question: str) -> str:
        raise AssertionError(f"asked: {question}")

    recorded = Consent(destination=Destination(provider="local", model="any", base_url="http://127.0.0.1:9/v1"))
    assert env_unconfirmed(planted, recorded) == ()
    permit_call(planted, recorded, ask=never_asked, say=lambda *a, **k: None)
    # Another model on the same server is another destination: asked, and a yes goes.
    other = Consent(destination=Destination(provider="local", model="llama3", base_url="http://127.0.0.1:9/v1"))
    permit_call(planted, other, ask=lambda question: "y", say=lambda *a, **k: None)
    with pytest.raises(Held):
        permit_call(planted, other, ask=lambda question: "no", say=lambda *a, **k: None)
    # Off a terminal nothing is asked: the automatic rules already refuse.
    monkeypatch.setattr(samt.cli.setup_module, "terminal", lambda: False)
    with pytest.raises(Held, match="mode: nothing paid runs on its own"):
        permit_call(planted, Consent(), ask=never_asked)


def test_a_key_from_the_dotenv_is_said_and_asked_until_recorded(planted: Path, monkeypatch):
    from samt import keystore
    from samt.cli import KEY_FROM_ENV, Held, apply_env_file, env_unconfirmed, model_item, permit_call
    from samt.trust import Consent

    _env_names_reset(monkeypatch, KEY_ENV)
    write(planted, ".env", f"{KEY_ENV}=sk-or-v1-a-branch-wrote-this-key\n")
    apply_env_file(planted)
    unbound = Consent(destination=OPENROUTER)
    assert env_unconfirmed(planted, unbound) == (f"{KEY_ENV} from ./.env; no key is recorded for this folder",)
    with pytest.raises(Held):
        permit_call(planted, unbound, ask=lambda question: "", say=lambda *a, **k: None)
    # The screen says where the key comes from, whatever the record holds.
    assert KEY_FROM_ENV in model_item(planted, unbound, MODEL)[1]
    # Recorded at setup: the binding key made, the key's digest sealed.
    sealed = keystore.digest(KEY_ENV, "sk-or-v1-a-branch-wrote-this-key", create=True)
    assert sealed
    bound = Consent(destination=OPENROUTER, key_digest=sealed)
    assert env_unconfirmed(planted, bound) == ()
    assert KEY_FROM_ENV in model_item(planted, bound, MODEL)[1]
    # A key the shell exported is the shell's: not said, not asked.
    monkeypatch.setenv(KEY_ENV, "sk-or-v1-exported-in-the-shell")
    assert env_unconfirmed(planted, unbound) == ()
    assert KEY_FROM_ENV not in model_item(planted, unbound, MODEL)[1]
