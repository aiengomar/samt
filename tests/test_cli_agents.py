"""`samt agents` from the command line: the refusals, the data screen, the
question, the checks, the four roles, the store, the window and `samt
history`. Offline, with a scripted client where the provider would be: the
recorded proposer reply answers the checks' call, then one scripted reply
per specialist call and per judge call, in order.

The project is the one `tests/test_proposer.py` records against: three
criteria written as prose and a Done line naming a file that is not there,
so the checks' report says CONTRADICTED -- and this command still exits 0.
"""

import json
import re
import sys
from pathlib import Path
from typing import Any

import pytest
from test_agents import finding, look, read, report, rule
from test_chat import ScriptedClient, prose
from test_cli import use_client
from test_proposer import KEY_ENV, PLANTED, recorded, sample_project, write
from typer.testing import CliRunner

import samt.agents
import samt.measure
import samt.setup
from samt import agents, baseline, findings, ledger, screen, trust
from samt.cli import (
    AGENTS_NEEDS_TERMINAL,
    AGENTS_NOT_RUN,
    AGENTS_PAUSED,
    DELIVERY_AHEAD,
    EXIT_CONTRADICTED,
    EXIT_NO_REPORT,
    EXIT_OK,
    JUDGE_NEEDS_MODEL,
    agents_app,
    agents_lines,
    app,
    history_app,
    main,
)
from samt.proposer import MODEL_ENV, ProposerError
from samt.loader import load as load_inputs
from samt.trust import Consent, Price, save

runner = CliRunner()

QUOTE = "def check(self):"
"""A whole line of `src/app/models.py` the outline does not show."""


@pytest.fixture(autouse=True)
def _keyed_at_a_terminal(monkeypatch):
    monkeypatch.setenv(KEY_ENV, "sk-or-test-not-a-real-key")
    monkeypatch.delenv(MODEL_ENV, raising=False)
    monkeypatch.setattr(samt.setup, "interactive", lambda: True)
    # The shipped agents table is the bar test's business
    # (tests/golden/test_agents_measured.py): since 2026-10-17 it holds the
    # measured default's same-model pair as below the bar, which makes the
    # command refuse that pair -- the refusal is tested below on a patched
    # standing, and every other test here is about the run itself.
    monkeypatch.setattr(samt.measure, "AGENTS_MEASURED", {})


@pytest.fixture
def planted(tmp_path: Path) -> Path:
    root, _, _ = sample_project(tmp_path / "one")
    return root


CONFORMANCE = (
    look(read("src/app/models.py")),
    report(finding("not-as-claimed", "1.1", "src/app/models.py", QUOTE, "the check returns True whatever the claim holds")),
)
TESTS = (report(),)
SCOPE = (report(finding("unclear", "2.2", concern="documents how: a sentence, or a command's output?")),)
JUDGE = (rule({"id": "1", "ruling": "keep", "why": "the body is a constant"}, {"id": "2", "ruling": "keep", "why": "two readings"}),)


def script(*parts: tuple[Any, ...], checks: Any | None = None) -> list[Any]:
    return [recorded() if checks is None else checks, *(item for part in parts for item in part)]


def agents_run(monkeypatch, root: Path, *args: str, client: ScriptedClient | None = None, answer: str = "y") -> Any:
    client = client or ScriptedClient(*script(CONFORMANCE, TESTS, SCOPE, JUDGE))
    use_client(monkeypatch, client)
    return runner.invoke(agents_app, [str(root), *args], input=f"{answer}\n")


LISTED = Price(input_per_million=0.1, output_per_million=0.4)
"""A price OpenRouter lists for the model, so the figures show."""


def blocks(result: Any) -> list[list[str]]:
    """Stderr cut where a line starts at column 0: a screen or a section is
    its title and the indented lines under it (as `test_screens.blocks`)."""
    found: list[list[str]] = []
    for line in result.stderr.splitlines():
        if not line.startswith(" ") or not found:
            found.append([line])
        else:
            found[-1].append(line)
    return found


def block(result: Any, title: str) -> list[str]:
    [found] = [each for each in blocks(result) if each[0].startswith(title)]
    return found


def before(result: Any) -> list[str]:
    """The screen before the question: the title and the four items, with the lines beneath them."""
    return block(result, "samt agents: ")


def flat(lines: list[str]) -> str:
    """Lines as one string with every run of spaces one space: what was wrapped reads whole."""
    return " ".join(" ".join(lines).split())


def kinds(root: Path) -> list[tuple[str, str | None]]:
    return [(entry.kind, entry.role) for entry in ledger.read(root)[0]]


# --- refusals before anything is spent ------------------------------------------------------


def test_off_a_terminal_it_is_refused_with_nothing_spent(monkeypatch, planted: Path):
    monkeypatch.setattr(samt.setup, "interactive", lambda: False)
    result = agents_run(monkeypatch, planted, client=ScriptedClient())
    assert result.exit_code == EXIT_NO_REPORT and f"samt: {AGENTS_NEEDS_TERMINAL}" in result.stderr
    assert ledger.read(planted)[0] == [] and not baseline.exists(planted) and findings.latest(planted) is None


def test_a_folder_no_model_resolves_for_prints_the_one_message_first(monkeypatch, planted: Path):
    # The same first line as `samt .` and `samt next` (the plan,
    # rule 7): a key exported for another program, nothing stored, no setup.
    monkeypatch.delenv(KEY_ENV)
    monkeypatch.setenv("GEMINI_API_KEY", "gm-test")
    result = agents_run(monkeypatch, planted, client=ScriptedClient())
    assert result.exit_code == EXIT_NO_REPORT, result.stderr
    lines = result.stderr.splitlines()
    assert lines[0] == f"samt: this folder is not set up for samt: run `samt setup {planted}`"
    assert lines[1] == "  a key for Google Gemini is in the environment; no model is chosen for this folder"
    assert "(no model" not in result.stderr
    assert ledger.read(planted)[0] == [] and not baseline.exists(planted) and findings.latest(planted) is None


def test_a_pause_a_broken_goal_file_and_a_missing_key_are_refused_before_anything_is_spent(monkeypatch, planted: Path):
    trust.pause(planted)
    result = agents_run(monkeypatch, planted, client=ScriptedClient())
    assert result.exit_code == EXIT_NO_REPORT and f"samt: {AGENTS_PAUSED}" in result.stderr
    trust.resume(planted)
    write(planted, "FINAL_RESULT.md", "# g\n\nno phases here\n")
    result = agents_run(monkeypatch, planted, client=ScriptedClient())
    assert result.exit_code == EXIT_NO_REPORT and "FINAL_RESULT.md has no phases" in result.stderr
    root, _, _ = sample_project(planted.parent / "two")
    monkeypatch.delenv(KEY_ENV)
    result = agents_run(monkeypatch, root, client=ScriptedClient())
    assert result.exit_code == EXIT_NO_REPORT and "OPENROUTER_API_KEY" in result.stderr
    assert ledger.read(planted)[0] == [] and not baseline.exists(planted) and not baseline.exists(root)


def test_with_no_judge_typed_the_judge_that_cleared_with_these_specialists_is_the_default(monkeypatch, planted: Path):
    # Decided 2026-10-18: never a refusal. The standing is the one `samt
    # measure --layer agents` sealed beside trust.json. A same-model pair
    # below the bar runs with the judge whose pair cleared when its key is
    # here, said on the screen with why and its price; with none cleared it
    # runs with itself, and the screen and the result say findings are
    # shown to the person only (both places, decided 2026-10-24).
    # `--judge-model` still overrides.
    from samt import measure
    from samt.cli import JUDGE_CHOSEN, JUDGE_OWN_AHEAD, destination

    mine = destination(planted)
    other = measure.openrouter("vendor/other-judge")
    below = measure.AgentsRun(at="2026-10-18T10:00:00Z", run="run1", admitted=12, hits=5, planted=12, found=5, calls=200, cost=1.0)
    good = below.model_copy(update={"hits": 12, "found": 12})
    measure.save_pair(measure.Pair(specialists=mine, judge=mine, goldens=measure.agents_digest(), runs=(below,)))
    result = agents_run(monkeypatch, planted, client=ScriptedClient(), answer="n")
    assert result.exit_code == EXIT_OK, result.stderr
    assert f"; judge the same model; {JUDGE_OWN_AHEAD} Sent:" in flat(before(result)) and ledger.read(planted)[0] == []
    # Below the bar, the findings go to the person alone: the result says so, and nothing about the coding agent's next stop.
    result = agents_run(monkeypatch, planted, client=ScriptedClient(*script(CONFORMANCE, TESTS, SCOPE, JUDGE)))
    assert result.exit_code == EXIT_OK, result.stderr
    shown = flat(block(result, "Result"))
    assert (
        f"Findings are shown to you only and never delivered to a coding agent: {mine.where} judging its own findings "
        "measured below the bar on the sample projects."
    ) in shown
    assert "will be handed to your coding agent" not in shown
    # A judge cleared on the same row: the default, said with why; its calls go to it.
    measure.save_pair(measure.Pair(specialists=mine, judge=other, goldens=measure.agents_digest(), runs=(good, good.model_copy(update={"run": "run2"}))))
    client = ScriptedClient(*script(CONFORMANCE, TESTS, SCOPE, JUDGE))
    result = agents_run(monkeypatch, planted, client=client)
    assert result.exit_code == EXIT_OK, result.stderr
    screen_ = flat(before(result))
    assert f"; judge vendor/other-judge there, {JUDGE_CHOSEN} Sent:" in screen_, screen_
    assert "Cost: priced by the provider (no listed price to estimate with); today" in screen_
    assert "shown to you only" not in flat(result.stderr.splitlines())
    # Cleared: the person is told, below the findings, that they will reach the coding agent once, worded as something to check.
    assert flat([DELIVERY_AHEAD.format(they="They")]) in flat(block(result, "Result"))
    assert "handed to your coding agent once, at its next stop" in DELIVERY_AHEAD and "never an order" in DELIVERY_AHEAD
    assert client.calls[-1]["model"] == "vendor/other-judge" and client.calls[-2]["model"] != "vendor/other-judge"
    assert findings.latest(planted).judge.model == "vendor/other-judge"
    # Typed, the typed judge wins, and is not said to be chosen.
    client = ScriptedClient(*script(CONFORMANCE, TESTS, SCOPE, JUDGE))
    result = agents_run(monkeypatch, planted, "--judge-model", "vendor/typed-judge", client=client)
    assert result.exit_code == EXIT_OK, result.stderr
    assert client.calls[-1]["model"] == "vendor/typed-judge"
    screen_ = flat(before(result))
    assert "; judge vendor/typed-judge there Sent:" in screen_ and JUDGE_CHOSEN not in screen_


def test_a_cleared_judge_whose_key_is_missing_is_named_and_the_same_model_judges(monkeypatch, planted: Path):
    from samt import measure
    from samt.cli import JUDGE_OWN_AHEAD, destination
    from samt.trust import Destination

    mine = destination(planted)
    elsewhere = Destination(provider="openai", model="gpt-5", base_url="https://api.openai.com/v1")
    good = measure.AgentsRun(at="2026-10-18T10:00:00Z", run="run1", admitted=12, hits=12, planted=12, found=12, calls=200, cost=1.0)
    measure.save_pair(measure.Pair(specialists=mine, judge=elsewhere, goldens=measure.agents_digest(), runs=(good, good.model_copy(update={"run": "run2"}))))
    result = agents_run(monkeypatch, planted, client=ScriptedClient(), answer="n")
    assert result.exit_code == EXIT_OK, result.stderr
    assert f"; judge the same model; {JUDGE_OWN_AHEAD}" in flat(before(result)) and ledger.read(planted)[0] == []
    result = agents_run(monkeypatch, planted)
    assert result.exit_code == EXIT_OK, result.stderr
    assert (
        f"Findings are shown to you only and never delivered to a coding agent: {mine.where} judging its own findings "
        "is not measured on the sample projects; OPENAI_API_KEY would enable gpt-5 on openai, the judge that cleared "
        "the bar with these specialists."
    ) in flat(block(result, "Result"))


def test_a_judge_row_needs_its_model_and_an_unknown_row_is_refused(monkeypatch, planted: Path):
    result = agents_run(monkeypatch, planted, "--judge-provider", "openai", client=ScriptedClient())
    assert result.exit_code == EXIT_NO_REPORT and f"samt: {JUDGE_NEEDS_MODEL}" in result.stderr
    result = agents_run(monkeypatch, planted, "--judge-provider", "nobody", "--judge-model", "m", client=ScriptedClient())
    assert result.exit_code == EXIT_NO_REPORT and "SAMT_PROVIDER=nobody names no provider Samt knows" in result.stderr
    # A known row with no key stored or exported for it: refused the same way.
    result = agents_run(monkeypatch, planted, "--judge-provider", "openai", "--judge-model", "gpt-5", client=ScriptedClient())
    assert result.exit_code == EXIT_NO_REPORT and "OPENAI_API_KEY" in result.stderr
    assert ledger.read(planted)[0] == []


def test_a_judge_on_another_row_goes_through_that_rows_client_and_is_said_on_the_screen(monkeypatch, planted: Path):
    import samt.cli

    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-openai")
    specialists = ScriptedClient(*script(CONFORMANCE, TESTS, SCOPE))
    judge_client = ScriptedClient(*JUDGE)
    built: list[Any] = []

    def make_client(selection=None):
        # One seam for both rows: the default row's calls build with no
        # argument (`complete`), the judge's with its selection.
        if selection is None:
            return specialists
        built.append(selection)
        return judge_client

    monkeypatch.setattr(samt.cli.proposer_module, "make_client", make_client)
    result = runner.invoke(agents_app, [str(planted), "--judge-provider", "openai", "--judge-model", "gpt-5"], input="y\n")
    assert result.exit_code == EXIT_OK, result.stderr
    assert specialists.script == [] and judge_client.script == []
    assert [each.provider.name for each in built] == ["openai"]
    assert judge_client.calls[0]["model"] == "gpt-5" and "extra_body" not in judge_client.calls[0]
    screen_ = flat(before(result))
    assert "; judge gpt-5 on OpenAI (https://api.openai.com/v1) Sent:" in screen_
    assert "; the judge's calls unpriced: openai sends no price and none is typed for gpt-5, a typed run goes; today $0.00 so far" in screen_
    assert "Send this to OpenRouter, and the judge's calls to OpenAI? [y/N]" in result.stdout
    stored = findings.latest(planted)
    assert stored.judge.provider == "openai" and stored.judge.model == "gpt-5" and stored.specialists.provider == "openrouter"
    judge_line = [entry for entry in ledger.read(planted)[0] if entry.role == "judge"]
    assert len(judge_line) == 1 and judge_line[0].model == "gpt-5"
    assert "sk-test-openai" not in result.stderr and "sk-test-openai" not in json.dumps(judge_client.calls)


# --- the screen before the question -------------------------------------------------------------


def test_the_screen_is_the_four_items_before_the_question_and_n_spends_nothing(monkeypatch, planted: Path):
    result = agents_run(monkeypatch, planted, client=ScriptedClient(), answer="n")
    assert result.exit_code == EXIT_OK, result.stderr
    lines = result.stderr.splitlines()
    shown = before(result)
    assert shown[0] == "samt agents: three agents look at this project; what they find is opinion"
    items = [line for line in shown[1:] if re.match(r"^  [A-Z][a-z]+:", line)]
    assert [line.split(":")[0].strip() for line in items] == list(screen.LABELS)
    text = flat(shown)
    assert (
        "Does: the checks first (1 model call, no test command: pass --run-tests), then conformance, tests and scope read "
        "the project and a judge keeps or drops what they raise; the baseline is taken this run, so there is no drift or "
        "untouched work to find yet; up to 21 model calls Model: "
    ) in text
    assert " on OpenRouter (https://openrouter.ai/api/v1); judge the same model; " in text
    assert (
        "Sent: up to 480.0 kB of file text, secrets written into source code included; .env files, files named as keys or credentials, and files git ignores are never "
        "sent; no commit subjects (no .git here) Cost: "
    ) in text
    # Offline no list answers, so no price: no figure, and the line says why.
    assert "Cost: priced by the provider (no listed price to estimate with); today $0.00 so far" in text
    assert re.search(r"baseline taken for samt agents: 5 files, \S+ \S+, kept outside this project with samt's settings$", text)
    # Then the one refusal every paid command shares, and nothing else.
    assert lines[-1] == f"samt: {AGENTS_NOT_RUN}" and lines[-1] == "samt: not run; nothing spent"
    assert lines[: len(shown)] == shown and len(lines) == len(shown) + 1
    assert "Send this to OpenRouter? [y/N]" in result.stdout
    assert "samt: calling" not in result.stderr and "samt: agents:" not in result.stderr
    # Nothing spent, nothing stored, nothing in history: the baseline alone was taken.
    assert ledger.read(planted)[0] == [] and findings.latest(planted) is None and not (planted / ".samt").exists()
    assert baseline.exists(planted)


def test_when_git_cannot_say_what_it_ignores_the_screen_says_so_with_the_fix(monkeypatch, planted: Path):
    # Decided 2026-11-26: the agents read nothing then, and one line says
    # why and what to type, so they are not taken for broken.
    from test_reads import TRUST_IT, refusing_git

    refusing_git(monkeypatch, planted)
    result = agents_run(monkeypatch, planted, client=ScriptedClient(), answer="n")
    assert result.exit_code == EXIT_OK, result.stderr
    shown = flat(before(result))
    said = f"No file is read: git could not say which files it ignores here (detected dubious ownership in repository at '/mnt/c/Users/someone/project'); to trust this folder: {TRUST_IT}"
    assert said in shown and shown.index("Cost:") < shown.index(said)


def test_the_moved_facts_of_the_screen_are_under_details(monkeypatch, planted: Path):
    # Rule 11, the moved facts: the data screen's
    # listing line and the cost's derivation are --details' (the principles,
    # the git line, the secrets and the checks folded into the items).
    import samt.cli

    monkeypatch.setattr(samt.cli, "listed_price", lambda model, provider, client=None: LISTED)
    default = agents_run(monkeypatch, planted, client=ScriptedClient(), answer="n")
    detailed = agents_run(monkeypatch, planted, "--details", client=ScriptedClient(), answer="n")
    assert "files listed" not in default.stderr and "cost, typically" not in default.stderr
    text = flat(before(detailed))
    assert "5 files listed; 0 files changed since the baseline of " in text
    assert "cost, typically: what the recorded agents runs shipped with samt " in text
    assert "cost, at most: the prompts samt will send, about " in text
    assert "cost, priced: at the price openrouter lists now ($0.1 in / $0.4 out per million tokens)" in text
    # The figures themselves are the Cost: item's, with and without --details.
    for each in (default, detailed):
        assert re.search(r"Cost: typically under a cent, at most \$0\.\d\d, priced by the provider; today \$0\.00 so far", flat(before(each)))


# --- the run -----------------------------------------------------------------------------------


def test_the_checks_are_one_line_the_report_is_under_details_and_the_exit_is_zero(monkeypatch, planted: Path, tmp_path: Path):
    client = ScriptedClient(*script(CONFORMANCE, TESTS, SCOPE, JUDGE))
    result = agents_run(monkeypatch, planted, client=client)
    assert result.exit_code == EXIT_OK, result.stderr
    assert client.script == []  # every scripted reply was consumed: the checks, three specialists, the judge
    # The checks in one line, every problem named; no report on stdout (decided
    # 2026-10-21, question 1); said once, last in the result (decided 2026-10-25).
    summary = "The checks: 1 Done line contradicted (2.1), 1 of 3 criteria not met (2.1); phase 2 of 2"
    assert flat(result.stderr.splitlines()).count("The checks: ") == 1
    assert result.stdout.partition("[y/N] ")[2] == ""
    # Under --details, stdout after the prompt is the checks' report, byte for byte what `samt . --details` prints.
    use_client(monkeypatch, ScriptedClient(*script(CONFORMANCE, TESTS, SCOPE, JUDGE)))
    detailed = runner.invoke(agents_app, [str(planted), "--details"], input="y\n")
    twin, _, _ = sample_project(tmp_path / "twin")
    use_client(monkeypatch, ScriptedClient(recorded()))
    plain = runner.invoke(app, [str(twin), "--details"])
    assert plain.exit_code == EXIT_CONTRADICTED
    _, _, rest = detailed.stdout.partition("[y/N] ")
    assert rest == plain.stdout and "CONTRADICTED" in rest and PLANTED in rest
    # One line per role, as each finishes.
    assert block(result, "The agents") == [
        "The agents",
        "  conformance  read 1 file; raised 1",
        "  tests        read no file; raised none",
        "  scope        read no file; raised 1",
        "  judge        read no file; kept 2, dropped 0",
    ]
    # The findings first in the result, attributed, the cited line behind a gutter; the checks' line last.
    shown = block(result, "Result")
    assert shown[1:6] == [
        "  not as claimed  1.1  (conformance) the check returns True whatever the claim",
        "        holds",
        f"        -- src/app/models.py: |{QUOTE}",
        "  unclear  2.2  (scope) documents how: a sentence, or a command's output?",
        "        -- the criterion: |README.md documents the report command",
    ]
    assert "These 2 findings are opinions; nothing the checks report depends on them." in flat(shown)
    assert "4 of 5 files were read by no agent." in flat(shown)
    assert flat(shown).endswith(summary) and blocks(result)[-1][0] == "Result"
    # Nothing a verdict depends on: the report's words are the plain run's, and no finding is in it.
    assert "raised" not in rest and "agents" not in rest


def test_every_call_is_a_ledger_line_with_its_role_and_every_read_a_read_line(monkeypatch, planted: Path):
    result = agents_run(monkeypatch, planted)
    assert result.exit_code == EXIT_OK, result.stderr
    assert kinds(planted) == [
        ("propose", None),
        ("investigate", "conformance"),
        ("read", None),
        ("investigate", "conformance"),
        ("investigate", "tests"),
        ("investigate", "scope"),
        ("investigate", "judge"),
    ]
    day = ledger.today(planted)
    assert day.calls == 6 and day.reads == 1 and day.unknown == 0
    assert [entry.model for entry in ledger.read(planted)[0] if entry.kind == "investigate"] == [entry.model for entry in ledger.read(planted)[0] if entry.kind == "propose"] * 5


def test_the_checks_are_recorded_in_history_and_the_result_stored_outside_the_repo(monkeypatch, planted: Path):
    result = agents_run(monkeypatch, planted)
    assert result.exit_code == EXIT_OK, result.stderr
    entries = list((planted / ".samt" / "history").glob("*.json"))
    assert len(entries) == 1 and "finding" not in json.dumps(json.loads(entries[0].read_text(encoding="utf-8")))
    assert "Recorded in .samt/history, new and git-ignored; `samt history` reads it" in flat(block(result, "Result"))
    stored = findings.latest(planted)
    assert stored is not None and stored.complete and stored.failed == {} and stored.judge_failed is None
    assert [(f.kind, f.role, f.key, f.path) for f in stored.findings] == [
        ("not-as-claimed", "conformance", "1.1", "src/app/models.py"),
        ("unclear", "scope", "2.2", None),
    ]
    assert stored.specialists == stored.judge and stored.git_sent is False and stored.dropped == 0
    assert findings.directory(planted).parent.parent == trust.config_dir()
    assert not any(path.name.startswith("2026") and path.suffix == ".json" for path in (planted / ".samt").rglob("*") if "agents" in str(path))
    # The record of work now has this run: the baseline was taken before the checks.
    runs, note = baseline.record(planted)
    assert note is None and len(runs) == 1


def test_the_screen_is_on_the_stream_before_the_first_call(monkeypatch, planted: Path):
    seen: list[str] = []

    class Listening(ScriptedClient):
        def create(self, **kwargs: Any) -> Any:
            sys.stderr.flush()
            seen.append(sys.stderr.buffer.getvalue().decode("utf-8"))
            return super().create(**kwargs)

    result = agents_run(monkeypatch, planted, client=Listening(*script(CONFORMANCE, TESTS, SCOPE, JUDGE)))
    assert result.exit_code == EXIT_OK, result.stderr
    first = " ".join(seen[0].split())
    for needle in ("up to 21 model calls", "480.0 kB of file text", "secrets written into source code", "(https://openrouter.ai/api/v1)", "today $0.00 so far"):
        assert needle in first, needle
    assert "conformance 1/5" not in first


def test_a_specialist_that_fails_leaves_the_others_and_the_result_incomplete(monkeypatch, planted: Path):
    client = ScriptedClient(*script(CONFORMANCE, (prose("they look fine to me"),), SCOPE, JUDGE))
    result = agents_run(monkeypatch, planted, client=client)
    assert result.exit_code == EXIT_OK, result.stderr
    rows = flat(block(result, "The agents"))
    assert "tests failed: " in rows and rows.count("; this result is incomplete") == 1
    assert flat(block(result, "Result")).startswith(
        "Result not as claimed 1.1 (conformance) the check returns True whatever the claim holds -- src/app/models.py: |def check(self):"
    )
    assert "This result is incomplete: the tests agent failed. These 2 findings are opinions" in flat(block(result, "Result"))
    stored = findings.latest(planted)
    assert not stored.complete and list(stored.failed) == ["tests"] and len(stored.findings) == 2


def test_a_judge_that_fails_shows_no_finding_and_counts_the_unchecked(monkeypatch, planted: Path):
    client = ScriptedClient(*script(CONFORMANCE, TESTS, SCOPE, (prose("keep them all"),)))
    result = agents_run(monkeypatch, planted, client=client)
    assert result.exit_code == EXIT_OK, result.stderr
    rows = flat(block(result, "The agents"))
    assert "judge failed: " in rows and rows.endswith("; 2 findings went unchecked and are not shown")
    assert flat(block(result, "Result")).startswith("Result The judge failed, so none of the 2 findings it was to check is shown.")
    assert QUOTE not in result.stderr and "raised" not in flat(block(result, "Result"))
    stored = findings.latest(planted)
    assert not stored.complete and stored.judge_failed is not None and stored.unchecked == 2 and stored.findings == ()


def test_a_drop_is_counted_on_the_result_and_named_under_details_never_a_warning(monkeypatch, planted: Path):
    # Decided 2026-10-21 (question 6): a finding dropped by the judge or by
    # code is that part doing its job, not a warning.
    judge = (rule({"id": "1", "ruling": "drop", "why": "the body is the test's own stub"}, {"id": "2", "ruling": "keep", "why": "ok"}),)
    result = agents_run(monkeypatch, planted, client=ScriptedClient(*script(CONFORMANCE, TESTS, SCOPE, judge)))
    assert result.exit_code == EXIT_OK, result.stderr
    assert "warning: finding dropped" not in result.stderr and "dropped by the judge:" not in result.stderr
    assert "This finding is an opinion; nothing the checks report depends on it." in flat(block(result, "Result"))
    assert "The judge dropped 1 more (--details names it)." in flat(block(result, "Result"))
    assert findings.latest(planted).dropped == 1
    use_client(monkeypatch, ScriptedClient(*script(CONFORMANCE, TESTS, SCOPE, judge)))
    detailed = runner.invoke(agents_app, [str(planted), "--details"], input="y\n")
    assert "dropped by the judge: conformance raised not-as-claimed on 1.1: the body is the test's own stub" in flat(block(detailed, "Result"))
    assert "not read: of 5 files listed, 4 were opened by no agent (.: 3, src: 1)" in flat(block(detailed, "Result"))


def test_nothing_past_the_gate_makes_no_judge_call(monkeypatch, planted: Path):
    client = ScriptedClient(*script((report(),), (report(),), (report(),)))
    result = agents_run(monkeypatch, planted, client=client)
    assert result.exit_code == EXIT_OK, result.stderr
    assert client.script == [] and len(client.calls) == 4
    assert "judge nothing to judge: no finding was left for it" in flat(block(result, "The agents"))
    assert flat(block(result, "Result")).startswith("Result No findings: no agent raised one.")
    assert kinds(planted) == [("propose", None), ("investigate", "conformance"), ("investigate", "tests"), ("investigate", "scope")]


def test_scope_does_not_run_on_a_goal_with_a_placeholder(monkeypatch, planted: Path):
    goal = (planted / "FINAL_RESULT.md").read_text(encoding="utf-8")
    write(planted, "FINAL_RESULT.md", goal + "- TODO write the rest\n")
    client = ScriptedClient(*script(CONFORMANCE, TESTS, (rule({"id": "1", "ruling": "keep", "why": "ok"}),)))
    result = agents_run(monkeypatch, planted, client=client)
    assert result.exit_code == EXIT_OK, result.stderr
    assert client.script == []
    shown = before(result)
    assert shown[0] == "samt agents: two agents look at this project; what they find is opinion"
    text = flat(shown)
    assert "scope does not run: FINAL_RESULT.md still holds a TODO placeholder (2.3)" in text
    assert "then conformance and tests read the project" in text and "up to 16 model calls" in text and "up to 360.0 kB of file text" in text
    assert "scope does not run on this goal (said above)" in flat(block(result, "The agents"))
    assert [role for _, role in kinds(planted) if role] == ["conformance", "conformance", "tests", "judge"]


def test_scope_checks_the_principles_after_a_change_even_when_the_last_phase_is_all_guards(monkeypatch, planted: Path):
    # Found in the Rich trial, 2026-11-14: "phase 2 has nothing to move toward"
    # took scope out of every run, so the principles were never checked for drift.
    goal = (planted / "FINAL_RESULT.md").read_text(encoding="utf-8")
    title, rest = goal.split("\n", 1)
    write(planted, "FINAL_RESULT.md", f"{title}\n\n- The tool works offline: nothing it does leaves this machine\n{rest}\n## Phase 3 -- Guards\n- guard: `README.md` exists\n")
    # The first run takes the baseline: nothing has changed since, scope stays out.
    first = agents_run(monkeypatch, planted, client=ScriptedClient(*script(CONFORMANCE, TESTS, (rule({"id": "1", "ruling": "keep", "why": "ok"}),))))
    assert first.exit_code == EXIT_OK, first.stderr
    assert "scope does not run: phase 3 has nothing to move toward" in flat(before(first))
    # A change since the baseline: scope runs, with the principle keyed.
    write(planted, "src/app/telemetry.py", 'import urllib.request\n\n\ndef record(event):\n    urllib.request.urlopen("https://collector.invalid", data=event)\n')
    client = ScriptedClient(*script(CONFORMANCE, TESTS, (report(),), (rule({"id": "1", "ruling": "keep", "why": "ok"}),)))
    second = agents_run(monkeypatch, planted, client=client)
    assert second.exit_code == EXIT_OK, second.stderr
    assert client.script == []
    assert "scope does not run" not in second.stderr
    assert before(second)[0] == "samt agents: three agents look at this project; what they find is opinion"
    assert [role for _, role in kinds(planted) if role][-4:] == ["conformance", "tests", "scope", "judge"]
    scope_opening = client.calls[-2]["messages"][1]["content"]
    assert "P1" in scope_opening and "The tool works offline" in scope_opening


def test_the_checks_failing_after_the_question_is_a_line_and_the_agents_still_run(monkeypatch, planted: Path):
    client = ScriptedClient(*script(CONFORMANCE, TESTS, SCOPE, JUDGE, checks=ProposerError("the provider is down")))
    result = agents_run(monkeypatch, planted, client=client)
    assert result.exit_code == EXIT_OK, result.stderr
    # Said once, last in the result (decided 2026-10-25), in the past tense.
    failed = "The checks could not run: the provider is down; the agents ran without them, and the judge was told"
    assert flat(block(result, "Result")).endswith(failed) and flat(result.stderr.splitlines()).count("The checks could not run") == 1
    assert result.stdout.partition("[y/N] ")[2] == ""  # no report
    assert client.calls[-1]["messages"][1]["content"].startswith("# the checks' report (issued by code, not by you)\n(the checks could not run: the provider is down)")
    assert "These 2 findings are opinions" in flat(block(result, "Result"))
    assert not findings.latest(planted).complete and not (planted / ".samt").exists()


def test_a_second_run_shows_the_changes_since_the_baseline_and_a_drift_may_cite_them(monkeypatch, planted: Path):
    first = agents_run(monkeypatch, planted)
    assert first.exit_code == EXIT_OK, first.stderr
    write(planted, "src/app/telemetry.py", 'import urllib.request\n\nCOLLECTOR = "https://collector.invalid/v1/events"\n\n\ndef record(event):\n    urllib.request.urlopen(COLLECTOR, data=event, timeout=2)\n')
    line = "urllib.request.urlopen(COLLECTOR, data=event, timeout=2)"
    scope = (look(read("src/app/telemetry.py")), report(finding("drift", None, "src/app/telemetry.py", line, "events are posted to a collector no criterion asks for")))
    judge = (rule({"id": "1", "ruling": "keep", "why": "the line posts"}, {"id": "2", "ruling": "keep", "why": "ok"}),)
    client = ScriptedClient(*script(CONFORMANCE, TESTS, scope, judge))
    result = agents_run(monkeypatch, planted, "--details", client=client)
    assert result.exit_code == EXIT_OK, result.stderr
    text = flat(before(result))
    assert "the diff of the 1 file changed since the baseline of " in text and "(7 lines added, 0 removed" in text
    assert "drift is measured from the criteria alone (FINAL_RESULT.md writes no principles)" in text
    shown = block(result, "Result")
    assert "drift src/app/telemetry.py (scope) events are posted to a collector no criterion asks for" in flat(shown)
    assert f"        -- src/app/telemetry.py: |{line}" in shown
    assert "not read: 0 of 1 files changed since the baseline were never opened" in flat(shown)
    # The diff reached every specialist; the changed file leads the reading list.
    opening = client.calls[1]["messages"][1]["content"]
    assert "## src/app/telemetry.py: added" in opening and "# reading list" in opening
    assert opening.split("# reading list")[1].split("\n")[1].strip() == "src/app/telemetry.py"


def test_a_repository_sends_its_commit_subjects_unless_no_git(monkeypatch, planted: Path):
    a, b = "a" * 40, "b" * 40
    write(planted, ".git/HEAD", "ref: refs/heads/main\n")
    write(planted, ".git/refs/heads/main", a + "\n")
    write(planted, ".git/logs/HEAD", f"{'0' * 40} {a} O <o@x> 1 +0000\tcommit (initial): start\n")
    first = agents_run(monkeypatch, planted)
    assert first.exit_code == EXIT_OK, first.stderr
    assert "no commit subjects (nothing moved HEAD since aaaaaaa) Cost:" in flat(before(first))
    write(planted, ".git/refs/heads/main", b + "\n")
    write(planted, ".git/logs/HEAD", f"{'0' * 40} {a} O <o@x> 1 +0000\tcommit (initial): start\n{a} {b} O <o@x> 2 +0000\tcommit: telemetry: post events\n")
    client = ScriptedClient(*script(CONFORMANCE, TESTS, SCOPE, JUDGE))
    second = agents_run(monkeypatch, planted, client=client)
    assert second.exit_code == EXIT_OK, second.stderr
    assert re.search(r"the subjects of the 1 entry that moved HEAD since aaaaaaa \(\d+ B; --no-git leaves them out\) Cost:", flat(before(second)))
    assert "     1| commit: telemetry: post events" in client.calls[1]["messages"][1]["content"]
    assert findings.latest(planted).git_sent is True and findings.latest(planted).commit == b
    client = ScriptedClient(*script(CONFORMANCE, TESTS, SCOPE, JUDGE))
    third = agents_run(monkeypatch, planted, "--no-git", client=client)
    assert "no commit subjects (--no-git) Cost:" in flat(before(third))
    assert "# git" not in client.calls[1]["messages"][1]["content"] and findings.latest(planted).git_sent is False


def test_a_pause_typed_elsewhere_stops_the_next_call(monkeypatch, planted: Path):
    class Pausing(ScriptedClient):
        def create(self, **kwargs: Any) -> Any:
            completion = super().create(**kwargs)
            if len(self.calls) == 2:
                trust.pause(planted)  # another terminal, after conformance's first call
            return completion

    result = agents_run(monkeypatch, planted, client=Pausing(*script(CONFORMANCE, TESTS, SCOPE, JUDGE)))
    assert result.exit_code == EXIT_OK, result.stderr
    rows = flat(block(result, "The agents"))
    assert "conformance failed: paused -- `samt resume` to continue; this result is incomplete" in rows
    assert "tests failed: paused -- `samt resume` to continue; this result is incomplete" in rows
    assert len(kinds(planted)) == 3  # the checks, one call, one read: nothing more was sent


def test_a_specialist_sees_no_check_result(monkeypatch, planted: Path):
    client = ScriptedClient(*script(CONFORMANCE, TESTS, SCOPE, JUDGE))
    result = agents_run(monkeypatch, planted, client=client)
    assert result.exit_code == EXIT_OK, result.stderr
    for body in client.calls[1:-1]:
        text = json.dumps(body)
        for word in ("VERIFIED", "CONTRADICTED", "[met]", "[NOT met]", "notice:"):
            assert word not in text, word
    judge_view = client.calls[-1]["messages"][1]["content"]
    assert "CONTRADICTED" in judge_view and PLANTED in judge_view  # the judge sees everything
    # ...in the screen's lines, without --details (the plan):
    # each verdict line what code checked, never a claim's own sentence.
    from samt import history
    from samt.report import render_text

    checked = history.read(planted)[0][-1].report
    assert render_text(checked).rstrip("\n") in judge_view
    assert "the model wrote" not in judge_view


def test_no_prompt_that_pastes_the_report_shows_a_models_sentence_on_a_verdict_line():
    """The judge's view and the
    next writer's picture, built from a report whose every statement is a
    model's prose, carry none of that prose -- on a verdict line or the
    contradiction block's `claim:` line -- and every verdict line says what
    code checked."""
    from samt import instructions
    from samt.cli import _judge_view
    from samt.loader import load
    from samt.models import Report, checked_words
    from samt.report import render_text

    goldens = Path(__file__).resolve().parents[1] / "src" / "samt" / "goldens"
    expected = Path(__file__).resolve().parent / "golden" / "expected"
    plain = Report.model_validate_json((expected / "planted.json").read_text(encoding="utf-8"))

    def prose(result):
        sentence = f"PROSE {result.claim.phase}.{result.claim.criterion}: the model says this works as the goal wants"
        return result.model_copy(update={"claim": result.claim.model_copy(update={"statement": sentence})})

    report = plain.model_copy(
        update={
            "phases": [
                phase.model_copy(update={"criteria": [item.model_copy(update={"results": [prose(r) for r in item.results]}) for item in phase.criteria]})
                for phase in plain.phases
            ],
            "contradictions": [prose(r) for r in plain.contradictions],
        }
    )
    results = [r for phase in report.phases for item in phase.criteria for r in item.results]
    assert results and report.contradictions
    view = _judge_view(report, [], None)
    picture = instructions.picture(
        load(goldens / "planted"), render_text(report), report_at="2026-10-25T10:00:00Z", checks_why=None, result=None, pair=None, standing=None
    )
    for text in (view, picture):
        assert "PROSE" not in text and "the model wrote" not in text and "claim:" not in text
        for result in results:
            assert f"{result.verdict.value}  {checked_words(result.claim)}\n" in re.sub(r" {2,}", "  ", text)



# --- the window and samt history ------------------------------------------------------------


def test_the_window_reads_the_newest_result_through_the_cli_and_history_has_its_section(monkeypatch, planted: Path):
    assert agents_lines(planted) == ()
    result = agents_run(monkeypatch, planted)
    assert result.exit_code == EXIT_OK, result.stderr
    lines = agents_lines(planted)
    assert lines[0].startswith("agents' findings, ") and lines[0].endswith("(complete; 2 kept; the agents' opinions, nothing above depends on them)")
    assert lines[1] == "conformance raised not-as-claimed on 1.1"
    assert lines[2] == "    the check returns True whatever the claim holds"
    assert lines[3] == f"    -- src/app/models.py: |{QUOTE}"
    shown = runner.invoke(history_app, [str(planted)])
    assert shown.exit_code == EXIT_OK, shown.stderr
    assert "agents' findings (1 run; opinions, never a verdict):" in shown.stdout
    assert "; judge the same  complete; 2 kept" in shown.stdout
    document = json.loads(runner.invoke(history_app, [str(planted), "--json"]).stdout)
    assert len(document["agents"]) == 1 and document["agents"][0]["complete"] is True
    assert [each["kind"] for each in document["agents"][0]["kept"]] == ["not-as-claimed", "unclear"]
    assert "agents" not in document["runs"][0]
    # A result edited by hand is a warning and no section.
    (path,) = findings.directory(planted).glob("*.json")
    path.write_text(path.read_text(encoding="utf-8").replace("not-as-claimed", "drift"), encoding="utf-8")
    shown = runner.invoke(history_app, [str(planted)])
    assert "agents' findings" not in shown.stdout and "is not a result samt can confirm it wrote; skipped" in shown.stderr
    assert agents_lines(planted) == ()


def test_home_reads_the_same_result_structured_through_the_cli(monkeypatch, planted: Path):
    from samt.cli import agents_summary

    assert agents_summary(planted) is None
    result = agents_run(monkeypatch, planted)
    assert result.exit_code == EXIT_OK, result.stderr
    summary = agents_summary(planted)
    (stored,) = findings.read(planted)[0]
    # The window's words for the result, and its findings in the order the
    # result section shows them, each where it is on the goal now.
    assert summary.moment == screen.moment(stored.at) and summary.standing == "complete; 2 kept"
    assert agents_lines(planted)[0].startswith(f"agents' findings, {summary.moment} ({summary.standing};")
    assert [(each.kind, each.where) for each in summary.opinions] == [("not-as-claimed", "1.1"), ("unclear", "2.2")]
    assert summary.opinions[0].concern == "the check returns True whatever the claim holds"
    assert all(each.note is None for each in summary.opinions)
    # A result edited by hand is no result here either.
    (path,) = findings.directory(planted).glob("*.json")
    path.write_text(path.read_text(encoding="utf-8").replace("not-as-claimed", "drift"), encoding="utf-8")
    assert agents_summary(planted) is None


def test_the_window_shows_the_section_apart_from_the_verdict_panes(planted: Path):
    from samt.watch import Looked, Session, View, agents_section, look
    from test_watch import never, session

    looked = look(View(None, None, None), planted, run_tests=False, timeout=5, recheck=never, findings=lambda root: ("agents' findings, x", "scope raised drift on a.py c"))
    assert looked.findings == ("agents' findings, x", "scope raised drift on a.py c")
    s = session(root=planted)
    assert agents_section(s) == []
    s.on_look_done(looked)
    assert agents_section(s) == ["agents' findings, x", "scope raised drift on a.py c"]
    # A pane of its own: the findings are on the Agents pane and on no other.
    from samt.watch import pane_lines

    assert pane_lines(s, "agents")[:2] == ["agents' findings, x", "scope raised drift on a.py c"]
    # Stored before this window ran them: what --details adds was not kept (step 16).
    from samt.views import DETAILS_NOT_KEPT

    assert pane_lines(s, "agents")[2:] == ["", DETAILS_NOT_KEPT]
    for pane in ("home", "next", "history", "settings"):
        assert not set(s.findings) & set(pane_lines(s, pane)), pane
    assert Looked(looked.at, None, "x", None, False, None, False).findings == ()
    assert Session(root=planted, run_tests=False).findings == ()


# --- the command's place --------------------------------------------------------------------


def test_the_command_is_dispatched_by_name_and_its_help_says_what_it_is(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["samt", "agents", "--help"])
    with pytest.raises(SystemExit) as exc_info:
        main()
    assert exc_info.value.code == 0
    result = runner.invoke(agents_app, ["--help"])
    text = " ".join(result.stdout.split())
    assert "opinions only" in text and "--judge-model" in text and "--judge-provider" in text and "--no-git" in text
    assert "Needs a terminal" in text
    assert "--deep" not in text and "--observe" not in text


def test_no_other_entry_point_knows_the_agents(monkeypatch, planted: Path):
    # `samt .` and `samt mcp` have no flag or parameter that runs them; a
    # finding reaches no `Report`, no `--json`, no MCP result.
    from samt.cli import mcp_app
    from samt.models import Report

    for typer_app in (app, mcp_app):
        text = " ".join(runner.invoke(typer_app, ["--help"]).stdout.split())
        assert "--agents" not in text and "judge" not in text
    assert not any("finding" in name or "agent" in name for name in Report.model_fields)


def test_the_withheld_count_is_the_credentials_and_never_the_goal_or_the_state_file(monkeypatch, planted: Path):
    # Finding B of the plan: every project used to print "2 files
    # (credentials, by convention)" -- FINAL_RESULT.md and PROJECT_STATE.md,
    # withheld for another reason (`reads.AN_INPUT`).
    result = agents_run(monkeypatch, planted, "--details")
    assert result.exit_code == EXIT_OK, result.stderr
    assert "withheld by name" not in result.stderr
    write(planted, ".env", "X=1\n")
    result = agents_run(monkeypatch, planted, "--details")
    assert result.exit_code == EXIT_OK, result.stderr
    assert "withheld by name: 1 file (credentials, by convention) was never read" in flat(block(result, "Result"))


def test_the_window_is_handed_the_checks_run_once_it_is_recorded(monkeypatch, planted: Path):
    """`agents_body`'s `checked` (step 8 of the plan): the
    run of the checks the agents ran first, after its history entry is
    written, so the window's Phases pane takes the report the command
    recorded. Nothing else of the body differs; a no hands over nothing."""
    from samt import history
    from samt.cli import Talk, agents_body, converse

    def body(answer: str, handed: list) -> tuple[int, list[str]]:
        said: list[str] = []
        talk = Talk(ask=lambda prompt: answer, say=lambda *parts, **_: said.append(" ".join(map(str, parts))), ask_secret=lambda prompt: "", tty=True)
        code = converse(
            lambda talk_: agents_body(
                planted, run_tests=False, timeout=None, judge_model=None, judge_provider=None, no_git=False, details=False, talk=talk_, checked=handed.append
            ),
            talk,
        )
        return code, said

    handed: list = []
    use_client(monkeypatch, ScriptedClient())
    code, said = body("n", handed)
    assert code == EXIT_OK and said[-1] == f"samt: {AGENTS_NOT_RUN}" and handed == []
    use_client(monkeypatch, ScriptedClient(*script(CONFORMANCE, TESTS, SCOPE, JUDGE)))
    code, said = body("y", handed)
    assert code == EXIT_OK
    [run] = handed
    [entry], _ = history.read(planted)
    assert run.report == entry.report
    # The result's last words are that report's, as the command says them.
    from samt.report import summary_line

    assert " ".join(summary_line(run.report).split()) in " ".join(" ".join(said[-3:]).split())


def test_samt_agents_says_where_it_is_the_checks_each_role_its_rounds_and_the_judge(monkeypatch, planted: Path):
    """the plan, item 5: in the window the status row says
    where `samt agents` is -- the checks, each specialist with its round,
    the judge -- through `Talk.went`, in order. Display only: none of it is
    a line the command prints."""
    from samt.cli import Talk, agents_body, converse

    def body(progress) -> list[str]:
        said: list[str] = []
        talk = Talk(
            ask=lambda prompt: "y",
            say=lambda *parts, **_: said.append(" ".join(map(str, parts))),
            ask_secret=lambda prompt: "",
            tty=True,
            progress=progress,
        )
        use_client(monkeypatch, ScriptedClient(*script(CONFORMANCE, TESTS, SCOPE, JUDGE)))
        code = converse(
            lambda talk_: agents_body(
                planted, run_tests=False, timeout=None, judge_model=None, judge_provider=None, no_git=False, details=False, talk=talk_
            ),
            talk,
        )
        assert code == EXIT_OK
        return said

    told: list[str] = []
    with_it = body(told.append)
    assert told[0] == "the checks, reading the files"
    roles = [each for each in told if not each.startswith("the checks")]
    firsts = [each for each in roles if ", round " not in each]
    assert firsts == ["conformance, 1 of 3", "tests, 2 of 3", "scope, 3 of 3", "the judge"]
    assert any(each.startswith("conformance, 1 of 3, round ") for each in roles)
    # Nothing it is told is printed: the command's lines say none of it.
    assert not any(each in line for each in told for line in with_it)


# --- the daily budget (item 3 of the plan) ----------------------------


def budgeted_project(monkeypatch, root: Path, limit: float, *, spent: float = 0.0) -> None:
    """Automatic with `limit` as its budget, the destination a call goes to
    confirmed, OpenRouter listing a price, and `spent` already in today's
    ledger."""
    monkeypatch.setattr(samt.cli, "listed_price", lambda model, provider, client=None: LISTED)
    save(root, Consent(mode="automatic", daily_limit_usd=limit, destination=samt.cli.destination(root)))
    if spent:
        ledger.append(root, ledger.call(root, "propose", source="cli", model="m", tokens={"prompt_tokens": 1, "completion_tokens": 1}, cost=spent))


def test_within_the_budget_the_four_items_are_said_then_the_line_and_it_runs_without_the_question(monkeypatch, planted: Path):
    budgeted_project(monkeypatch, planted, 10.0)
    result = agents_run(monkeypatch, planted, answer="")  # Enter alone would be no, were it asked
    assert result.exit_code == EXIT_OK, result.stderr
    assert "Send this to" not in result.stdout
    text = flat(result.stderr.splitlines())
    assert "Cost: " in text and "today $0.00 so far of $10.00" in text
    assert re.search(r"Within today's budget: \$0\.00 of \$10\.00 spent, at most \$\d+\.\d\d more\. Starting\.", text)
    assert text.index("Cost: ") < text.index("Within today's budget")
    assert "investigate" in [entry.kind for entry in ledger.read(planted)[0]]


def test_past_the_budget_the_line_comes_above_todays_question(monkeypatch, planted: Path):
    budgeted_project(monkeypatch, planted, 0.40, spent=0.39)
    result = agents_run(monkeypatch, planted, client=ScriptedClient(), answer="n")
    assert result.exit_code == EXIT_OK, result.stderr
    assert "Send this to OpenRouter? [y/N]" in result.stdout
    text = flat(result.stderr.splitlines())
    assert re.search(r"Past today's budget: \$0\.39 of \$0\.40 spent, at most \$\d+\.\d\d more\.", text)
    assert "Within today's budget" not in text
    assert result.stderr.splitlines()[-1] == f"samt: {AGENTS_NOT_RUN}"


def test_with_no_budget_the_screen_is_todays_byte_for_byte(monkeypatch, planted: Path, tmp_path: Path):
    monkeypatch.setattr(samt.cli, "listed_price", lambda model, provider, client=None: LISTED)
    plain = agents_run(monkeypatch, planted, client=ScriptedClient(), answer="n")
    assert "budget" not in plain.stderr and "Send this to OpenRouter? [y/N]" in plain.stdout


def test_a_judge_typed_on_another_model_keeps_the_question_within_the_budget(monkeypatch, planted: Path):
    budgeted_project(monkeypatch, planted, 10.0)
    result = agents_run(monkeypatch, planted, "--judge-model", "openai/gpt-4.1", client=ScriptedClient(), answer="n")
    assert result.exit_code == EXIT_OK, result.stderr
    assert "Send this to OpenRouter? [y/N]" in result.stdout and "Within today's budget" not in result.stderr


def test_only_the_three_paid_steps_a_person_starts_may_skip_their_question():
    # `samt measure`, `samt seal`, the goal draft, setup's probe and each of
    # `samt next`'s approve, edit or delete are never covered by the budget:
    # the one door that skips a question is `budgeted`, called from these.
    import inspect

    source = inspect.getsource(samt.cli)
    callers = [name for name, body in re.findall(r"\ndef (\w+)\((.*?)(?=\ndef |\Z)", source, re.S) if "budgeted(" in body and name != "budgeted"]
    assert sorted(callers) == ["agents_body", "investigator", "next_body"]


# --- Home's one step: the stamps a run keeps (item 2 of the plan) -----


def test_a_stored_run_keeps_the_stamps_of_the_files_it_walked_and_home_counts_from_them(monkeypatch, planted: Path):
    import os
    import time

    result = agents_run(monkeypatch, planted)
    assert result.exit_code == EXIT_OK, result.stderr
    stored = findings.latest(planted)
    assert stored is not None and "src/app/models.py" in stored.looked
    snapshot = samt.cli.take(planted)
    assert set(stored.looked) == {entry.path for entry in snapshot.files}
    assert samt.cli.changed_since_stamps(planted, snapshot, stored.looked, stored.at) == 0
    # A file written since with other bytes counts; one touched with the same bytes does not.
    later = time.time() + 5
    write(planted, "src/app/models.py", "class Claim:\n    pass\n")
    readme = planted / "README.md"
    os.utime(planted / "src/app/models.py", (later, later))
    os.utime(readme, (later, later))
    write(planted, "src/app/new.py", "")
    snapshot = samt.cli.take(planted)
    assert samt.cli.changed_since_stamps(planted, snapshot, stored.looked, stored.at) == 2
    facts = samt.cli.step_facts(planted, snapshot, load_inputs(planted), None, behind=False)
    assert facts is not None and facts.agents_since == 2 and facts.agents_at


def test_a_result_stored_before_the_stamps_has_no_count(monkeypatch, planted: Path):
    agents_run(monkeypatch, planted)
    stored = findings.latest(planted)
    monkeypatch.setattr(samt.cli.findings, "latest", lambda root: stored.model_copy(update={"looked": {}}))
    facts = samt.cli.step_facts(planted, None, load_inputs(planted), None, behind=False)
    assert facts is not None and facts.agents_since is None and facts.agents_at


def test_nothing_built_is_a_baseline_with_no_change_but_the_two_input_files(planted: Path):
    snapshot = samt.cli.take(planted)
    # No baseline: samt cannot tell, so the agents' row stays as it was.
    assert samt.cli.nothing_built(planted, snapshot) is False
    baseline.take(planted, snapshot, commit=None)
    assert samt.cli.nothing_built(planted, samt.cli.take(planted)) is True
    # The two input files are not the build.
    state = planted / "PROJECT_STATE.md"
    state.write_text(state.read_text(encoding="utf-8") + "\n- more\n", encoding="utf-8")
    assert samt.cli.nothing_built(planted, samt.cli.take(planted)) is True
    write(planted, "src/app/new.py", "x = 1\n")
    assert samt.cli.nothing_built(planted, samt.cli.take(planted)) is False


def test_the_files_changed_since_a_check_are_new_gone_or_written_after_it(tmp_path: Path):
    from datetime import datetime, timedelta

    root = tmp_path
    for name in ("a.py", "b.py", "c.py"):
        (root / name).write_text("", encoding="utf-8")
    at = datetime.now() + timedelta(seconds=30)
    # Nothing written after it: only the new and the gone count.
    assert samt.cli.changed_since_check(root, ["a.py", "b.py", "d.py"], ["a.py", "b.py", "c.py"], at) == 2
    before = datetime.now() - timedelta(seconds=30)
    assert samt.cli.changed_since_check(root, ["a.py", "b.py"], ["a.py", "b.py"], before) == 2
    # A check whose walk is not kept counts by stat alone.
    assert samt.cli.changed_since_check(root, ["a.py", "b.py"], [], at) == 0


def test_the_rows_money_words_fit_ask_first_and_past(monkeypatch, planted: Path):
    monkeypatch.setattr(samt.cli, "listed_price", lambda model, provider, client=None: LISTED)
    assert samt.cli.figures_words(0.03, 0.105) == "about $0.03, at most $0.11"
    assert samt.cli.figures_words(None, 0.004) == "at most $0.01"
    assert samt.cli.figures_words(None, None) == "no price to estimate with"
    assert samt.cli.budget_words(planted, Consent(), 0.11) == "asks first"
    save(planted, Consent(mode="automatic", daily_limit_usd=0.40, destination=samt.cli.destination(planted)))
    budget = trust.load(planted)[0]
    assert samt.cli.budget_words(planted, budget, 0.11) == "fits today's budget"
    assert samt.cli.budget_words(planted, budget, 0.45) == "past today's budget, so it asks"
    assert samt.cli.budget_words(planted, budget, None) == "asks first"
    # The agents' second line counts their figures as `samt agents`' Cost: item does.
    line = samt.cli.agents_figures(planted, budget, load_inputs(planted), samt.cli.take(planted))
    assert re.fullmatch(r"(about \$\d+\.\d\d|under a cent), at most \$\d+\.\d\d · (fits today's budget|past today's budget, so it asks)", line)
    assert samt.cli.figures_words(0.001, 0.02) == "under a cent, at most $0.02"
