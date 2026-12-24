"""`samt . --deep` from the command line: the flag, the price, the ledger, the gate.

`tests/test_deep.py` pins the investigator on its own. These tests pin what
the CLI wraps around it -- everything the consent boundary asks of a paid
call, asked of a run that makes up to five: the price and what leaves the
machine said before the first call, the gate before every call, a ledger line
as each call returns and one per read, and a report whatever happens after
the first call is paid for.

Offline, with a scripted client where the provider would be. The project is
the one `tests/test_proposer.py` records against: three criteria written as
prose, so all three are open, and a Done line naming a file that is not there.
"""

import json
import re
from pathlib import Path
from typing import Any

import openai
import pytest
from test_trust import OPENROUTER
from typer.testing import CliRunner

import samt.cli
from samt import deep, ledger, measure, reads, screen, trust
from samt.cli import CHECK_TITLE, EXIT_CONTRADICTED, EXIT_NO_REPORT, EXIT_OK, app, full_run, investigator, mcp_app, recheck
from samt.models import Report, Verdict
from samt.proposer import KEY_ENV, MODEL, MODEL_ENV
from samt.trust import Consent, save
from test_chat import ScriptedClient
from test_cli import _Untouchable, anchored_project, declared_options, items_of, plain, tagged, use_client
from test_deep import claim, contains, exists, find, look, ls, propose, read
from test_proposer import PLANTED, sample_project, write

runner = CliRunner()

QUOTE = "def check(self):"
"""A whole line of `src/app/models.py` that the outline does not show: the
head there is `def check`."""

PROPOSAL = {
    "1.1": [
        claim("the model is declared", contains("src/app/models.py", "class Claim")),
        claim("it has a check", contains("src/app/models.py", QUOTE)),
    ],
    "2.1": [claim("the report module is there", exists(PLANTED))],
    "2.2": [claim("the README is there", exists("README.md"))],
}
SCRIPT = (look(read("src/app/models.py"), ls("src/app")), propose(PROPOSAL))


@pytest.fixture(autouse=True)
def _offline(monkeypatch):
    monkeypatch.delenv(KEY_ENV, raising=False)


@pytest.fixture
def planted(tmp_path: Path) -> Path:
    root, _, _ = sample_project(tmp_path)
    return root


def kinds(root: Path) -> list[str]:
    return [entry.kind for entry in ledger.read(root)[0]]


# --- the run -----------------------------------------------------------------------------


def test_a_deep_run_prints_the_same_report_and_catches_the_planted_lie(monkeypatch, planted: Path):
    use_client(monkeypatch, ScriptedClient(*SCRIPT))
    result = runner.invoke(app, [str(planted), "--deep"])
    assert result.exit_code == EXIT_CONTRADICTED, result.stderr
    assert "CONTRADICTED" in result.stdout and PLANTED in result.stdout
    assert "1.1 [met]" in result.stdout and "2.1 [NOT met]" in result.stdout and "2.2 [met]" in result.stdout
    assert f"VERIFIED      src/app/models.py contains {QUOTE}" in result.stdout
    assert "Not proposed" not in result.stdout


def test_the_json_report_is_the_same_contract(monkeypatch, planted: Path):
    use_client(monkeypatch, ScriptedClient(*SCRIPT))
    result = runner.invoke(app, [str(planted), "--deep", "--json"])
    assert result.exit_code == EXIT_CONTRADICTED, result.stderr
    report = Report.model_validate(json.loads(result.stdout))
    assert report.schema_version == 12 and report.contradicted == 1
    assert "deep" not in result.stdout and "quoted" not in result.stdout


def test_the_price_and_what_leaves_the_machine_are_said_before_the_first_call(monkeypatch, planted: Path):
    import sys

    said: list[str] = []

    class Listening(ScriptedClient):
        def create(self, **kwargs: Any) -> Any:
            # What is on the stream at the moment a request goes out.
            sys.stderr.flush()
            said.append(sys.stderr.buffer.getvalue().decode("utf-8"))
            return super().create(**kwargs)

    use_client(monkeypatch, Listening(*SCRIPT))
    result = runner.invoke(app, [str(planted), "--deep"])
    # The four items of rule 3 (docs/boundaries/screens.md): what the price
    # line and the two `deep:` lines said before 2026-10-24.
    assert result.stderr.splitlines()[0] == CHECK_TITLE
    items = items_of(result.stderr)
    assert items["Does"] == (
        "reads the project, then proposes evidence for 3 criteria: up to 5 model calls and 20 reads within 120s; "
        "code judges it"
    )
    assert items["Model"] == f"{tagged(MODEL)} on OpenRouter (https://openrouter.ai/api/v1)"
    assert items["Sent"] == (
        "the file tree, symbol names and up to 120.0 kB of file text, secrets written into source code included; "
        ".env files, files named as keys or credentials, and files git ignores are never sent"
    )
    assert items["Cost"] == "priced by the provider (no listed price to estimate with); today $0.00 so far"
    # Before the call, never only after: all of it was on the stream when
    # the first request went out.
    before_first = " ".join(said[0].split())
    for needle in ("up to 5 model calls", "up to 120.0 kB of file text", "secrets written into source code", "today $0.00"):
        assert needle in before_first, needle
    assert "deep 1/5" not in before_first


def test_when_git_cannot_say_what_it_ignores_the_screen_says_so_with_the_fix(monkeypatch, planted: Path):
    from test_reads import TRUST_IT, refusing_git

    refusing_git(monkeypatch, planted)
    use_client(monkeypatch, ScriptedClient(*SCRIPT))
    result = runner.invoke(app, [str(planted), "--deep"])
    assert result.exit_code == EXIT_CONTRADICTED, result.stderr
    shown = " ".join(result.stderr.split())
    said = f"No file is read: git could not say which files it ignores here (detected dubious ownership in repository at '/mnt/c/Users/someone/project'); to trust this folder: {TRUST_IT}"
    # Beneath the items, before the investigator's summary.
    assert shown.index("Cost:") < shown.index(said) < shown.index("investigat")
    # And it is true: the read the model asked for was withheld.
    refused = [entry.refused for entry in ledger.read(planted)[0] if entry.kind == "read"]
    assert reads.UNASKED in refused


def test_samt_check_deep_says_beneath_its_items_that_check_has_a_goal_of_its_own(monkeypatch, planted: Path):
    write(planted, "check/FINAL_RESULT.md", "# Another goal\n\n## Phase 1: one\n- it works\n")
    monkeypatch.chdir(planted)
    use_client(monkeypatch, ScriptedClient(*SCRIPT))
    result = runner.invoke(app, ["--deep"], prog_name=samt.cli.CHECK_PROG)
    assert result.exit_code == EXIT_CONTRADICTED, result.stderr
    lines = result.stderr.splitlines()
    assert lines.count(f"  {samt.cli.CHECK_FOLDER}") == 1
    # The last line beneath the four items' (`Cost:`, wrapped), and before the observations' line.
    after_cost = lines[next(i for i, line in enumerate(lines) if line.startswith("  Cost:")) + 1 :]
    assert next(line for line in after_cost if not line.startswith(" " * 4)) == f"  {samt.cli.CHECK_FOLDER}"
    # Said once, under the screen: never again as a refusal's `samt:` line.
    assert f"samt: {samt.cli.CHECK_FOLDER}" not in result.stderr


def test_the_rounds_are_behind_details_and_the_summary_is_the_investigators_line(monkeypatch, planted: Path):
    # Rule 4 (docs/boundaries/screens.md): one line per role when it
    # finishes -- the investigator's, in the result section -- and the
    # per-round lines under --details only.
    use_client(monkeypatch, ScriptedClient(*SCRIPT))
    result = runner.invoke(app, [str(planted), "--deep"])
    lines = result.stderr.splitlines()
    assert not [line for line in lines if line.startswith("samt: deep")]
    after = lines[lines.index("Result") :]
    assert any(line.startswith("  The investigator: 2 model calls of 5, 2 of 20 requests, ") for line in after)
    assert "of text from 1 file sent" in plain("\n".join(after))
    use_client(monkeypatch, ScriptedClient(*SCRIPT))
    detailed = runner.invoke(app, [str(planted), "--deep", "--details"])
    rounds = [line for line in detailed.stderr.splitlines() if line.startswith("samt: deep")]
    assert len(rounds) == 1
    assert rounds[0].startswith("samt: deep 1/5: read src/app/models.py (") and "; list src/app (" in rounds[0]
    assert rounds[0] in detailed.stderr.split("Result")[0]  # said as it happens, before the result
    # Stdout is the report and nothing else; --details adds the model's
    # sentences beneath the verdict lines and nothing more.
    from samt.report import MODEL_WROTE

    shown = [line for line in detailed.stdout.splitlines() if not line.lstrip().startswith((MODEL_WROTE, "claim: "))]
    assert "deep" not in result.stdout and shown == result.stdout.splitlines()
    assert MODEL_WROTE + "it has a check" in detailed.stdout


def test_every_call_and_every_read_is_a_ledger_line_and_the_proposal_is_not_counted_twice(monkeypatch, planted: Path):
    use_client(monkeypatch, ScriptedClient(*SCRIPT))
    runner.invoke(app, [str(planted), "--deep"])
    entries, skipped = ledger.read(planted)
    assert skipped == 0 and [entry.kind for entry in entries] == ["investigate", "read", "read", "investigate"]
    first, model_read, listing, last = entries
    assert first.model == last.model == MODEL and first.cost == last.cost == 0.001
    assert (model_read.tool, model_read.target, model_read.refused) == ("read_file", "src/app/models.py", None)
    assert (listing.tool, listing.target) == ("list_dir", "src/app") and listing.size > 0
    day = ledger.today(planted)
    assert (day.calls, day.reads, day.unknown) == (2, 2, 0) and day.spent == pytest.approx(0.002)


def test_a_refused_read_is_recorded_with_its_reason_and_no_text(monkeypatch, planted: Path):
    write(planted, ".env", "API_TOKEN=HIDDEN_ENV_VALUE\n")
    script = (look(read(".env"), read("../../etc/pass\x1bwd"), find("HIDDEN_")), propose(PROPOSAL))
    use_client(monkeypatch, ScriptedClient(*script))
    result = runner.invoke(app, [str(planted), "--deep", "--details"])
    assert result.exit_code == EXIT_CONTRADICTED, result.stderr
    looked = [entry for entry in ledger.read(planted)[0] if entry.kind == "read"]
    assert [(e.tool, e.target, e.refused) for e in looked] == [
        ("read_file", ".env", reads.CREDENTIALS),
        ("read_file", "../../etc/pass?wd", reads.OUTSIDE),
        ("search", "HIDDEN_", None),
    ]
    text = ledger.file(planted).read_text(encoding="utf-8")
    assert "HIDDEN_ENV_VALUE" not in text and "\x1b" not in text
    assert "HIDDEN_ENV_VALUE" not in result.stderr and "HIDDEN_ENV_VALUE" not in result.stdout
    assert "refused read .env (withheld: a file that holds credentials is never read)" in result.stderr


def test_the_run_is_recorded_in_history_with_the_model_and_the_summed_cost(monkeypatch, planted: Path):
    use_client(monkeypatch, ScriptedClient(*SCRIPT))
    runner.invoke(app, [str(planted), "--deep"])
    (entry,) = (planted / ".samt" / "history").glob("*.json")
    recorded = json.loads(entry.read_text(encoding="utf-8"))
    assert recorded["model"] == MODEL and recorded["source"] == "cli"
    assert recorded["tokens"] == {"in": 200, "out": 20} and recorded["cost"] == pytest.approx(0.002)
    assert "def check(self):" in json.dumps(recorded)  # a quote is shown like any contains text


# --- where it does not apply ------------------------------------------------------------------


def test_a_goal_code_checks_end_to_end_never_invokes_it(monkeypatch, tmp_path: Path):
    root = anchored_project(tmp_path)
    use_client(monkeypatch, _Untouchable())
    plain_run = runner.invoke(app, [str(root), "--run-tests"])
    deep_run = runner.invoke(app, [str(root), "--run-tests", "--deep"])
    assert deep_run.exit_code == plain_run.exit_code == EXIT_OK, deep_run.stderr
    assert deep_run.stdout == plain_run.stdout
    assert deep_run.stderr.splitlines()[0] == "samt check: checks 2 criteria of FINAL_RESULT.md by code; no model call"
    assert "deep" not in deep_run.stderr and "calling" not in deep_run.stderr
    assert set(kinds(root)) == {"command"}


def test_a_goal_with_nothing_to_ask_never_invokes_it(monkeypatch, planted: Path):
    write(planted, "FINAL_RESULT.md", "# goal\n\n## Phase 1\n- TODO write the goal\n")
    use_client(monkeypatch, _Untouchable())
    result = runner.invoke(app, [str(planted), "--deep"])
    assert result.exit_code == EXIT_OK, result.stderr
    assert "deep" not in result.stderr and "calling" not in result.stderr and kinds(planted) == []


def test_it_is_asked_about_the_open_criteria_alone(monkeypatch, planted: Path):
    write(
        planted,
        "FINAL_RESULT.md",
        "# goal\n\n## Phase 1 -- Models\n- `src/app/models.py` defines `class Claim`: a claim has a shape\n"
        "- The claim can check itself\n",
    )
    client = ScriptedClient(
        look(read("src/app/models.py")),
        propose({"1.2": [claim("it has a check", contains("src/app/models.py", QUOTE))]}),
    )
    use_client(monkeypatch, client)
    result = runner.invoke(app, [str(planted), "--deep"])
    assert result.exit_code == EXIT_OK, result.stderr
    assert "1.1 [met]" in result.stdout and "1.2 [met]" in result.stdout
    assert "Not proposed" not in result.stdout and "[not proposed]" not in result.stdout
    opening = client.calls[0]["messages"][1]["content"]
    assert "1.2 The claim can check itself" in opening and "a claim has a shape" not in opening
    [tool] = client.calls[0]["tools"]
    claims = tool["function"]["parameters"]["$defs"]["Propose"]["properties"]["claims"]
    assert list(claims["properties"]) == ["1.2"]
    # 1.1 was checked by code from its own words, and by nothing else.
    assert f"VERIFIED      src/app/models.py contains {QUOTE}" in result.stdout
    assert result.stdout.count("src/app/models.py contains class Claim") == 1


def test_without_the_flag_the_plain_proposer_is_called_as_before(monkeypatch, planted: Path):
    from test_proposer import FakeClient, proposal, tool_call
    from test_cli import PROPOSAL as PLAIN

    client = FakeClient(tool_call(PLAIN))
    use_client(monkeypatch, client)
    result = runner.invoke(app, [str(planted)])
    assert result.exit_code == EXIT_CONTRADICTED, result.stderr
    assert "deep" not in result.stderr and result.stderr.splitlines()[0] == CHECK_TITLE
    assert "reads the project" not in result.stderr and "up to" not in result.stderr
    assert kinds(planted) == ["propose"]
    [body] = client.calls
    assert body["tools"][0]["function"]["name"] == "propose_claims" and "timeout" not in body


# --- typed, and only typed --------------------------------------------------------------------


def test_the_flag_is_on_the_one_command_and_says_what_it_is():
    assert declared_options(app).get("--deep") is True
    helped = plain(runner.invoke(app, ["--help"]).output)
    assert "--deep" in helped and "xperimental" not in helped  # the live transcript passed the measure
    assert "secrets written into source code" in helped and "Every verdict is still decided by code" in helped
    assert "--deep" not in declared_options(mcp_app)


def test_nothing_but_the_typed_flag_turns_it_on(monkeypatch, planted: Path):
    # No environment variable, no setup answer and no file in the project:
    # a repo must not opt itself in.
    from test_proposer import FakeClient, tool_call
    from test_cli import PROPOSAL as PLAIN

    for name in ("SAMT_DEEP", "SAMT_INVESTIGATE", "SAMT_MODE"):
        monkeypatch.setenv(name, "1")
    write(planted, ".env", "SAMT_DEEP=1\nSAMT_INVESTIGATE=true\n")
    write(planted, ".samt/config.json", '{"deep": true}')
    save(planted, Consent(mode="automatic", daily_limit_usd=5.0, run_tests=True, destination=OPENROUTER))
    use_client(monkeypatch, FakeClient(tool_call(PLAIN)))
    result = runner.invoke(app, [str(planted)])
    assert "deep" not in result.stderr.replace("SAMT_DEEP", "") and "propose" in kinds(planted)
    assert "investigate" not in kinds(planted) and "read" not in kinds(planted)


def test_no_other_entry_point_knows_the_word():
    src = Path(samt.cli.__file__).resolve().parent
    for name in ("server.py", "hooks.py", "chat.py", "setup.py", "trust.py", "env.py", "doctor.py"):
        source = (src / name).read_text(encoding="utf-8")
        assert "investigator(" not in source and "deep_module" not in source and "--deep" not in source, name


def test_the_window_starts_it_only_from_its_row_and_asks_first():
    """Step 10 of the plan (the investigation boundary's
    "typed, and only typed", sentence 3 of the plan): in the window a person
    chooses it, on the Report tab's row, behind its screen and `Run it?
    [y/N]` -- never a key of its own, a setup answer or an automatic run.
    `watch.py` reaches it through `cli.check_body` in one place, which asks
    first, and never builds an investigator itself."""
    import inspect

    import samt.watch

    source = Path(samt.watch.__file__).read_text(encoding="utf-8")
    assert "investigator(" not in source and "deep_module" not in source
    assert source.count("deep=True") == 1
    started = inspect.getsource(samt.watch.investigate_run)
    assert "deep=True" in started and "ask_first=True" in started and "observe=None" in started
    # Its one caller is Enter on the row; Automatic mode's check is `full_run` with no investigator.
    assert source.count("investigate_run(") == 2  # the definition, and `action_investigate`
    assert "investigate=" not in source


# --- the gate, before every call ----------------------------------------------------------------


def test_off_a_terminal_it_is_refused_in_manual_and_balanced_with_nothing_spent(monkeypatch, planted: Path, no_terminal):
    use_client(monkeypatch, _Untouchable())
    for consent in (Consent(), Consent(mode="balanced")):
        save(planted, consent)
        result = runner.invoke(app, [str(planted), "--deep"])
        assert result.exit_code == EXIT_NO_REPORT
        assert f"samt: no model call: {ledger.NO_TERMINAL}, and {consent.mode} mode" in result.stderr
        assert "calling" not in result.stderr and "deep" not in result.stderr and result.stdout == ""
    assert ledger.read(planted) == ([], 0) and not (planted / ".samt").exists()


def test_off_a_terminal_in_automatic_mode_it_goes_under_the_limit(monkeypatch, planted: Path, no_terminal):
    save(planted, Consent(mode="automatic", daily_limit_usd=5.0, destination=OPENROUTER))
    use_client(monkeypatch, ScriptedClient(*SCRIPT))
    result = runner.invoke(app, [str(planted), "--deep"])
    assert result.exit_code == EXIT_CONTRADICTED, result.stderr
    items = items_of(result.stderr)
    assert "up to 5 model calls" in items["Does"] and items["Cost"].endswith("; today $0.00 so far of $5.00")
    assert kinds(planted) == ["investigate", "read", "read", "investigate"]


def test_a_limit_reached_mid_run_stops_the_looking_and_the_report_is_still_printed(monkeypatch, planted: Path, no_terminal):
    save(planted, Consent(mode="automatic", daily_limit_usd=0.015, destination=OPENROUTER))
    client = ScriptedClient(
        look(read("src/app/models.py"), cost=0.01),
        look(ls("src/app"), cost=0.01),
        propose(PROPOSAL, cost=0.01),
    )
    use_client(monkeypatch, client)
    result = runner.invoke(app, [str(planted), "--deep"])
    # Two calls were paid for; the third was never sent.
    assert len(client.calls) == 2 and kinds(planted) == ["investigate", "read", "investigate", "read"]
    assert result.exit_code == EXIT_OK, result.stderr
    assert "1.1 [not proposed]" in result.stdout and "2.1 [not proposed]" in result.stdout
    assert "Not proposed: 3 of 3 criteria got no claim from the model -- 1.1, 2.1, 2.2" in result.stdout
    assert (
        "samt: warning: the investigation stopped after 2 model calls without a proposal: "
        f"{ledger.NO_TERMINAL}, and today's $0.02 reached the $0.01 daily limit"
    ) in result.stderr
    assert "nothing was proposed for 1.1, 2.1, 2.2" in result.stderr
    assert "no model call:" not in result.stderr  # that line is for a run that spent nothing


def test_one_unpriced_call_stops_an_automatic_run_at_the_next_call(monkeypatch, planted: Path, no_terminal):
    save(planted, Consent(mode="automatic", daily_limit_usd=5.0, destination=OPENROUTER))
    client = ScriptedClient(look(read("src/app/models.py"), cost=None), propose(PROPOSAL))
    use_client(monkeypatch, client)
    result = runner.invoke(app, [str(planted), "--deep"])
    assert len(client.calls) == 1 and result.exit_code == EXIT_OK, result.stderr
    assert "the provider sent no price for 1 model call today" in result.stderr
    assert "1.1 [not proposed]" in result.stdout


def test_a_pause_typed_elsewhere_stops_the_next_call_even_at_a_terminal(monkeypatch, planted: Path):
    save(planted, Consent(mode="balanced"))

    class Pausing(ScriptedClient):
        def create(self, **kwargs: Any) -> Any:
            if not self.calls:
                trust.pause(planted)  # `samt pause`, from another terminal, mid-call
            return super().create(**kwargs)

    client = Pausing(*SCRIPT)
    use_client(monkeypatch, client)
    result = runner.invoke(app, [str(planted), "--deep"])
    assert len(client.calls) == 1 and kinds(planted) == ["investigate", "read", "read"]
    assert result.exit_code == EXIT_OK, result.stderr
    assert (
        "samt: warning: the investigation stopped after 1 model call without a proposal: "
        "paused -- `samt resume` to continue; nothing was proposed for 1.1, 2.1, 2.2"
    ) in result.stderr
    assert "1.1 [not proposed]" in result.stdout


def test_at_a_terminal_a_limit_never_blocks_a_typed_run(monkeypatch, planted: Path):
    save(planted, Consent(mode="automatic", daily_limit_usd=0.0005, destination=OPENROUTER))
    use_client(monkeypatch, ScriptedClient(*SCRIPT))
    result = runner.invoke(app, [str(planted), "--deep"])
    assert result.exit_code == EXIT_CONTRADICTED, result.stderr
    assert kinds(planted).count("investigate") == 2


# --- failures: before anything is paid, an error; after, a report -------------------------------


def test_no_key_is_an_error_before_anything_is_sent(planted: Path):
    result = runner.invoke(app, [str(planted), "--deep"])
    assert result.exit_code == EXIT_NO_REPORT and result.stdout == ""
    # The one no-key message (screen.SAID), first, with no price line before
    # it: the key is settled before the investigator says its price.
    assert result.stderr.splitlines()[0] == "samt: no key for OpenRouter: none in the environment and none stored"
    assert "calling" not in result.stderr and kinds(planted) == []


def test_a_provider_failure_on_the_first_call_is_an_error_with_nothing_recorded(monkeypatch, planted: Path):
    use_client(monkeypatch, ScriptedClient(openai.APIConnectionError(request=None)))  # type: ignore[arg-type]
    result = runner.invoke(app, [str(planted), "--deep"])
    assert result.exit_code == EXIT_NO_REPORT and result.stdout == ""
    assert "samt: Could not reach OpenRouter" in result.stderr and kinds(planted) == []


def test_a_provider_failure_after_a_paid_call_still_prints_the_report(monkeypatch, planted: Path):
    use_client(
        monkeypatch,
        ScriptedClient(look(read("src/app/models.py")), openai.APIConnectionError(request=None)),  # type: ignore[arg-type]
    )
    result = runner.invoke(app, [str(planted), "--deep"])
    assert result.exit_code == EXIT_OK, result.stderr
    assert "Not proposed: 3 of 3 criteria" in result.stdout
    assert "the investigation stopped after 1 model call without a proposal: Could not reach OpenRouter" in result.stderr
    assert kinds(planted) == ["investigate", "read"]
    # The run is still a run: recorded, with what it cost.
    (entry,) = (planted / ".samt" / "history").glob("*.json")
    assert json.loads(entry.read_text(encoding="utf-8"))["cost"] == pytest.approx(0.001)


def test_a_ledger_that_cannot_be_written_is_a_warning_and_the_run_goes_on(monkeypatch, planted: Path):
    use_client(monkeypatch, ScriptedClient(*SCRIPT))
    monkeypatch.setattr(ledger, "append", lambda *args, **kwargs: "ledger not written: disk full")
    result = runner.invoke(app, [str(planted), "--deep"])
    assert result.exit_code == EXIT_CONTRADICTED, result.stderr
    assert result.stderr.count("samt: warning: ledger not written: disk full") == 4


# --- a quote on a re-check: stale, never an accusation --------------------------------------------


def deep_run(monkeypatch, root: Path, *script: Any):
    use_client(monkeypatch, ScriptedClient(*script))
    consent = Consent()
    return full_run(
        root,
        run_tests=False,
        timeout=5,
        warn=lambda line: None,
        investigate=investigator(root, consent, run_tests=False, tell=lambda line: None, warn=lambda line: None),
    )


def result_for(run, text: str):
    [found] = [
        result
        for phase in run.report.phases
        for criterion in phase.criteria
        for result in criterion.results
        if any(getattr(check.evidence, "text", None) == text for check in result.checks)
    ]
    return found


def test_a_quoted_line_that_is_edited_away_is_unverified_on_every_later_look(monkeypatch, planted: Path):
    # The Done line names src/app/models.py. A failed `contains` there is an
    # accusation -- unless it is a quote, which is a reading taken at a moment.
    first = deep_run(monkeypatch, planted, *SCRIPT)
    assert first.investigated and first.proposed.quoted == [(1, 1, "src/app/models.py", QUOTE)]
    assert result_for(first, QUOTE).verdict is Verdict.VERIFIED
    write(planted, "src/app/models.py", "class Claim:\n    def check(self, strict=False):\n        return True\n")
    again = recheck(first, planted, run_tests=False, timeout=5)
    later = recheck(again, planted, run_tests=False, timeout=5)  # the second look still knows it was a quote
    for run in (again, later):
        stale = result_for(run, QUOTE)
        assert stale.verdict is Verdict.UNVERIFIED and stale.contradicted_item is None
        assert stale.checks[0].detail == (
            "the line quoted from src/app/models.py when it was read is no longer there; run again"
        )
        assert run.report.contradicted == first.report.contradicted == 1  # the planted lie, and nothing new
        assert run.report.phases[0].criteria[0].met is False
        assert run.investigated and run.proposed.quoted == first.proposed.quoted


def test_the_file_a_quote_came_from_being_deleted_is_the_failure_it_always_was(monkeypatch, planted: Path):
    first = deep_run(monkeypatch, planted, *SCRIPT)
    (planted / "src" / "app" / "models.py").unlink()
    again = recheck(first, planted, run_tests=False, timeout=5)
    gone = result_for(again, QUOTE)
    assert gone.verdict is Verdict.CONTRADICTED
    assert gone.contradicted_item is not None and "src/app/models.py" in gone.contradicted_item
    assert gone.checks[0].detail == "src/app/models.py does not exist"


def test_a_plain_run_s_head_still_accuses_when_it_is_gone(monkeypatch, planted: Path):
    # The other half of the rule: nothing changed for a claim that is not a
    # quote. `def check` is an outline head; removed, it contradicts.
    script = (look(read("src/app/models.py")), propose({**PROPOSAL, "1.1": [claim("x", contains("src/app/models.py", "def check"))]}))
    first = deep_run(monkeypatch, planted, *script)
    assert first.proposed.quoted == []
    write(planted, "src/app/models.py", "class Claim:\n    pass\n")
    again = recheck(first, planted, run_tests=False, timeout=5)
    assert result_for(again, "def check").verdict is Verdict.CONTRADICTED


def test_a_deep_run_s_spend_is_not_written_a_second_time(monkeypatch, planted: Path):
    run = deep_run(monkeypatch, planted, *SCRIPT)
    before = kinds(planted)
    assert samt.cli.spend(planted, run, source="cli") == ()
    assert kinds(planted) == before and "propose" not in before


# --- observations: `--observe`, on top of `--deep` ---------------------------------------------
#
# The observation boundary, as the CLI keeps it: a typed flag that needs the
# other typed flag, a price line before the first call, the kept ones on
# stderr under a header of their own, and -- the one that matters -- the same
# report, the same JSON, the same history entry and the same exit code with
# them and without them.

from test_deep import observation, observe  # noqa: E402

OPINION = "the criterion speaks of a check, and this line is the only thing the class does"
OBSERVED = observation("1.1", OPINION, path="src/app/models.py", line=QUOTE)
OBSERVING = (look(read("src/app/models.py"), ls("src/app")), observe(PROPOSAL, [OBSERVED]))
HEADER = "Observations (1, the investigator's opinions)"


def observation_lines_of(stderr: str) -> list[str]:
    """The observations' section: from its title to the end of stderr."""
    lines = stderr.splitlines()
    at = next((i for i, line in enumerate(lines) if line.startswith("Observations (")), len(lines))
    return lines[at:]


def concern_lines(concern: str, criterion: str = "1.1") -> list[str]:
    """One kept observation's concern as the section wraps it."""
    label = f"  {criterion}  "
    return screen.wrap(concern, indent=" " * len(label), first=label)


@pytest.mark.parametrize("flag", ["--observe", "--no-observe"])
def test_either_observe_flag_needs_deep_and_is_refused_before_anything_is_spent(monkeypatch, planted: Path, flag: str):
    use_client(monkeypatch, _Untouchable())
    result = runner.invoke(app, [str(planted), flag])
    assert result.exit_code == EXIT_NO_REPORT
    assert result.stderr.splitlines() == [
        "samt: --observe and --no-observe need --deep: observations come from the investigator's reads"
    ]
    assert result.stdout == "" and kinds(planted) == []
    assert not (planted / ".samt").exists()


def test_the_kept_observations_are_printed_on_stderr_under_their_own_header(monkeypatch, planted: Path):
    use_client(monkeypatch, ScriptedClient(*OBSERVING))
    result = runner.invoke(app, [str(planted), "--deep", "--observe"])
    assert result.exit_code == EXIT_CONTRADICTED, result.stderr
    lines = result.stderr.splitlines()
    at = lines.index(HEADER)
    assert lines[at + 1] == "  nothing in the report depends on them"
    concern = concern_lines(OPINION)
    assert lines[at + 2 : at + 2 + len(concern)] == concern
    assert lines[at + 2 + len(concern)] == f"       -- src/app/models.py: |{QUOTE}"
    # Last on stderr: after the result section, apart from everything else.
    assert at + 3 + len(concern) == len(lines)
    assert lines.index("Result") < at
    # Nothing on stdout, and no verdict word on any observation line.
    assert "observ" not in result.stdout
    for line in lines[at:]:
        assert not any(verdict.value in line for verdict in Verdict) and " met" not in line, line


def test_with_and_without_the_flag_the_report_the_json_and_the_exit_are_the_same_bytes(monkeypatch, planted: Path):
    use_client(monkeypatch, ScriptedClient(*SCRIPT))
    plain_text = runner.invoke(app, [str(planted), "--deep"])
    use_client(monkeypatch, ScriptedClient(*OBSERVING))
    observed_text = runner.invoke(app, [str(planted), "--deep", "--observe"])
    assert observed_text.stdout == plain_text.stdout and observed_text.exit_code == plain_text.exit_code
    assert HEADER in observed_text.stderr and HEADER not in plain_text.stderr
    assert not [line for line in plain_text.stderr.splitlines() if line.startswith("samt: observation")]
    use_client(monkeypatch, ScriptedClient(*SCRIPT))
    plain_json = runner.invoke(app, [str(planted), "--deep", "--json"])
    use_client(monkeypatch, ScriptedClient(*OBSERVING))
    observed_json = runner.invoke(app, [str(planted), "--deep", "--observe", "--json"])
    assert observed_json.stdout == plain_json.stdout and "observ" not in observed_json.stdout
    assert HEADER in observed_json.stderr  # stderr, so `--json` stays one document


def test_a_history_entry_is_the_same_with_and_without_the_flag(monkeypatch, planted: Path):
    use_client(monkeypatch, ScriptedClient(*SCRIPT))
    runner.invoke(app, [str(planted), "--deep"])
    use_client(monkeypatch, ScriptedClient(*OBSERVING))
    runner.invoke(app, [str(planted), "--deep", "--observe"])
    entries = sorted((planted / ".samt" / "history").glob("*.json"))
    assert len(entries) == 2
    first, second = (json.loads(entry.read_text(encoding="utf-8")) for entry in entries)
    first.pop("at"), second.pop("at")
    assert first == second
    assert "observ" not in json.dumps(second) and OPINION not in json.dumps(second)


def test_a_dropped_observation_is_a_warning_and_a_kept_one_is_not(monkeypatch, planted: Path):
    unread = observation("1.1", "cites a line nobody read", path="README.md", line="a line that was never shown")
    use_client(monkeypatch, ScriptedClient(OBSERVING[0], observe(PROPOSAL, [unread, OBSERVED])))
    result = runner.invoke(app, [str(planted), "--deep", "--observe"])
    lines = result.stderr.splitlines()
    assert f"samt: warning: observation on 1.1 dropped: {deep.NOT_SHOWN}" in lines
    assert lines.index(HEADER) > lines.index(f"samt: warning: observation on 1.1 dropped: {deep.NOT_SHOWN}")
    assert plain(result.stderr).count(OPINION) == 1  # printed once, as an observation, not as a warning


def test_a_run_with_nothing_observed_prints_no_section(monkeypatch, planted: Path):
    use_client(monkeypatch, ScriptedClient(OBSERVING[0], observe(PROPOSAL, [])))
    result = runner.invoke(app, [str(planted), "--deep", "--observe"])
    assert result.exit_code == EXIT_CONTRADICTED
    assert observation_lines_of(result.stderr) == []


def test_the_price_line_names_observations_before_the_first_call(monkeypatch, planted: Path):
    import sys

    said: list[str] = []

    class Listening(ScriptedClient):
        def create(self, **kwargs: Any) -> Any:
            sys.stderr.flush()
            said.append(sys.stderr.buffer.getvalue().decode("utf-8"))
            return super().create(**kwargs)

    use_client(monkeypatch, Listening(*OBSERVING))
    result = runner.invoke(app, [str(planted), "--deep", "--observe"])
    line = (
        "observations on -- up to 3, the investigator's opinions, "
        "shown after the result, apart from the report and never in it"
    )
    assert line in plain(result.stderr) and line in " ".join(said[0].split())
    # Without the flag the default destination decides: the default model
    # through OpenRouter is measured below the bar, so the line says off and
    # why, and the capability is not offered.
    monkeypatch.delenv(MODEL_ENV, raising=False)
    assert measure.shipped(OPENROUTER) == measure.BELOW and OPENROUTER.model == MODEL
    use_client(monkeypatch, ScriptedClient(*SCRIPT))
    shown = plain(runner.invoke(app, [str(planted), "--deep"]).stderr)
    assert line not in shown
    assert deep.observing(OPENROUTER, None).line in shown
    assert (
        f"observations off -- {MODEL} on openrouter did not clear the bar on the sample projects (the runs shipped with samt); "
        "--observe turns them on"
    ) in shown


def test_a_measured_model_that_cleared_observes_by_default_and_no_observe_turns_it_off(monkeypatch, planted: Path):
    import sys

    cleared = next(each.model for each, entry in measure.MEASURED.items() if entry.standing == measure.CLEARED)
    monkeypatch.setenv(MODEL_ENV, cleared)
    said: list[str] = []

    class Listening(ScriptedClient):
        def create(self, **kwargs: Any) -> Any:
            sys.stderr.flush()
            said.append(sys.stderr.buffer.getvalue().decode("utf-8"))
            return super().create(**kwargs)

    # No flag: on, said before the first call with the reason, and the section printed.
    use_client(monkeypatch, Listening(*OBSERVING))
    result = runner.invoke(app, [str(planted), "--deep"])
    assert result.exit_code == EXIT_CONTRADICTED, result.stderr
    line = f"{deep.ON}; on by default: {cleared} on openrouter cleared the bar on every recorded run"
    assert line in plain(result.stderr) and line in " ".join(said[0].split())
    assert HEADER in result.stderr.splitlines()
    assert OPINION in plain("\n".join(observation_lines_of(result.stderr)))
    # `--no-observe`: off, said, and a sent observation is withheld in silence.
    use_client(monkeypatch, ScriptedClient(*OBSERVING))
    result = runner.invoke(app, [str(planted), "--deep", "--no-observe"])
    assert result.exit_code == EXIT_CONTRADICTED, result.stderr
    assert "  observations off -- --no-observe" in result.stderr.splitlines()
    assert observation_lines_of(result.stderr) == []
    # The same report either way: the decision moves nothing but stderr.
    use_client(monkeypatch, ScriptedClient(*OBSERVING))
    on = runner.invoke(app, [str(planted), "--deep", "--json"])
    use_client(monkeypatch, ScriptedClient(*OBSERVING))
    off = runner.invoke(app, [str(planted), "--deep", "--no-observe", "--json"])
    assert on.stdout == off.stdout and on.exit_code == off.exit_code and "observ" not in on.stdout


def test_a_run_below_the_bar_here_turns_a_shipped_cleared_off_and_the_line_before_the_first_call_says_why(monkeypatch, planted: Path):
    import sys

    cleared = next(each for each, entry in measure.MEASURED.items() if entry.standing == measure.CLEARED)
    monkeypatch.setenv(MODEL_ENV, cleared.model)
    good = measure.Run(at="2026-10-09T10:00:00Z", run="run1", admitted=4, hits=4, planted=4, found=4, calls=40, cost=None)
    bad = good.model_copy(update={"run": "run2", "hits": 1})
    measure.save(measure.Entry(destination=cleared, goldens=measure.digest(), observe=(good, bad)))
    said: list[str] = []

    class Listening(ScriptedClient):
        def create(self, **kwargs: Any) -> Any:
            sys.stderr.flush()
            said.append(sys.stderr.buffer.getvalue().decode("utf-8"))
            return super().create(**kwargs)

    use_client(monkeypatch, Listening(*OBSERVING))
    result = runner.invoke(app, [str(planted), "--deep"])
    assert result.exit_code == EXIT_CONTRADICTED, result.stderr
    line = (
        f"observations off -- {cleared.model} on openrouter did not clear the bar on the sample projects (your 2 runs); "
        "the standing shipped with samt has it clearing the bar, but the stricter decides: your runs are newer and on "
        "your machine, and a provider can change a model under the same name; --observe turns them on"
    )
    assert line in plain(result.stderr) and line in " ".join(said[0].split())
    assert observation_lines_of(result.stderr) == []
    # `--observe` typed is the user's act and still turns them on.
    use_client(monkeypatch, ScriptedClient(*OBSERVING))
    result = runner.invoke(app, [str(planted), "--deep", "--observe"])
    assert result.exit_code == EXIT_CONTRADICTED, result.stderr
    assert OPINION in plain("\n".join(observation_lines_of(result.stderr)))


def test_an_unmeasured_model_is_off_by_default_and_says_so(monkeypatch, planted: Path):
    monkeypatch.setenv(MODEL_ENV, "nobody/measured-this")
    use_client(monkeypatch, ScriptedClient(*OBSERVING))
    result = runner.invoke(app, [str(planted), "--deep"])
    assert result.exit_code == EXIT_CONTRADICTED, result.stderr
    assert "observations off -- nobody/measured-this on openrouter is not measured; samt measure says how it does on the sample projects; --observe turns them on" in plain(result.stderr)
    assert observation_lines_of(result.stderr) == []
    # `--observe` still turns them on.
    use_client(monkeypatch, ScriptedClient(*OBSERVING))
    result = runner.invoke(app, [str(planted), "--deep", "--observe"])
    assert HEADER in result.stderr.splitlines()


def test_the_observe_flags_are_on_the_one_command_and_nowhere_else():
    assert declared_options(app).get("--observe") is True and declared_options(app).get("--no-observe") is True
    helped = plain(runner.invoke(app, ["--help"]).output)
    assert "--observe" in helped and "opinion" in helped and "Shown after the result" in helped and "on by default only for a model" in helped
    assert "--observe" not in declared_options(mcp_app) and "--no-observe" not in declared_options(mcp_app)
    src = Path(samt.cli.__file__).resolve().parent
    for name in (
        "server.py", "hooks.py", "chat.py", "setup.py", "trust.py", "env.py", "doctor.py",
        "history.py", "report.py", "verifier.py", "sync.py", "init.py", "draft.py", "seal.py",
    ):
        source = (src / name).read_text(encoding="utf-8")
        assert "--observe" not in source and "observation_lines" not in source, name
        assert "import Observation" not in source and "Observation(" not in source and ".observations" not in source, name
    # The window (step 10 of the plan): no flag of its own,
    # the measured default deciding until `o` is answered, and the kept ones
    # shown only through the command's own lines, in a section apart.
    window = (src / "watch.py").read_text(encoding="utf-8")
    assert "observe=True" not in window and "observe=False" not in window
    assert "import Observation" not in window and "Observation(" not in window and ".observations" not in window
    assert window.count("observation_lines(") == 1
    # The doctor boundary says neither flag is in doctor.py's source; its
    # measured line's failure words come from `measure` (2026-10-10).
    assert "--deep" not in (src / "doctor.py").read_text(encoding="utf-8")


def test_nothing_but_the_typed_flag_or_the_measured_model_turns_observing_on(monkeypatch, planted: Path):
    # The model is the one lever besides the flag (`SAMT_MODEL`, shell or
    # `.env`); no switch of its own exists anywhere.
    monkeypatch.delenv(MODEL_ENV, raising=False)
    for name in ("SAMT_OBSERVE", "SAMT_OBSERVATIONS", "SAMT_DEEP"):
        monkeypatch.setenv(name, "1")
    write(planted, ".env", "SAMT_OBSERVE=1\n")
    write(planted, ".samt/config.json", '{"observe": true}')
    save(planted, Consent(mode="automatic", daily_limit_usd=5.0, run_tests=True, destination=OPENROUTER))
    use_client(monkeypatch, ScriptedClient(*OBSERVING))
    result = runner.invoke(app, [str(planted), "--deep"])
    assert result.exit_code == EXIT_CONTRADICTED, result.stderr
    assert observation_lines_of(result.stderr) == []  # the sent one withheld in silence
    assert deep.observing(OPENROUTER, None).line in plain(result.stderr)  # off, said why
    assert not deep.observing(OPENROUTER, None).on


def test_a_plain_run_says_once_when_its_destination_was_never_measured(monkeypatch, planted: Path):
    # Beside the model in the `Model:` item (the `note:` line under the price
    # line until 2026-10-24), a fact about the model and nothing a verdict
    # rests on: the same report, the same exit code, with or without it.
    from test_proposer import FakeClient, tool_call

    monkeypatch.setenv(MODEL_ENV, "nobody/measured-this")
    use_client(monkeypatch, FakeClient(tool_call(PROPOSAL)))
    result = runner.invoke(app, [str(planted), "--json"])
    assert result.exit_code == EXIT_CONTRADICTED, result.stderr
    assert items_of(result.stderr)["Model"] == (
        "nobody/measured-this (not measured on the sample projects) on OpenRouter (https://openrouter.ai/api/v1)"
    )
    assert plain(result.stderr).count("not measured") == 1
    assert "measure" not in result.stdout
    # The default destination ships a standing, so nothing is said.
    monkeypatch.delenv(MODEL_ENV)
    use_client(monkeypatch, FakeClient(tool_call(PROPOSAL)))
    again = runner.invoke(app, [str(planted), "--json"])
    assert again.exit_code == EXIT_CONTRADICTED and "not measured" not in again.stderr
    assert again.stdout == result.stdout


def test_the_run_carries_them_and_a_recheck_keeps_them_unread(monkeypatch, planted: Path):
    use_client(monkeypatch, ScriptedClient(*OBSERVING))
    consent = Consent()
    warned: list[str] = []
    run = full_run(
        planted,
        run_tests=False,
        timeout=5,
        warn=warned.append,
        investigate=investigator(planted, consent, run_tests=False, observe=True, tell=lambda line: None, warn=warned.append),
    )
    [kept] = run.proposed.observations
    assert (kept.phase, kept.criterion, kept.concern, kept.path, kept.line) == (1, 1, OPINION, "src/app/models.py", QUOTE)
    assert not any(OPINION in line for line in (*run.warnings, *warned))
    again = recheck(run, planted, run_tests=False, timeout=5)
    assert again.proposed.observations == run.proposed.observations
    assert again.report == run.report


# --- the daily budget (item 3 of the plan) ----------------------------


def test_in_the_window_within_the_budget_the_question_is_a_line_and_it_runs(monkeypatch, planted: Path):
    from samt.trust import Price

    monkeypatch.setattr(samt.cli, "listed_price", lambda model, provider, client=None: Price(input_per_million=0.1, output_per_million=0.4))
    use_client(monkeypatch, ScriptedClient(*SCRIPT))
    budget = Consent(mode="automatic", daily_limit_usd=10.0, destination=samt.cli.destination(planted))
    said: list[str] = []

    def never(question: str) -> str:
        raise AssertionError(f"asked within the budget: {question}")

    run = full_run(
        planted,
        run_tests=False,
        timeout=5,
        warn=lambda line: None,
        investigate=investigator(
            planted, budget, run_tests=False, tell=lambda line: None, warn=lambda line: None,
            say=lambda text="", **kw: said.append(text), ask=never,
        ),
    )
    assert run.investigated
    text = " ".join(" ".join(said).split())
    assert re.search(r"Within today's budget: \$0\.00 of \$10\.00 spent, at most \$\d+\.\d\d more\. Starting\.", text)


def test_in_the_window_with_no_budget_the_question_is_asked_as_before(monkeypatch, planted: Path):
    use_client(monkeypatch, ScriptedClient())
    asked: list[str] = []

    def no(question: str) -> str:
        asked.append(question)
        return "n"

    with pytest.raises(samt.cli.NotRun):
        full_run(
            planted, run_tests=False, timeout=5, warn=lambda line: None,
            investigate=investigator(planted, Consent(), run_tests=False, tell=lambda line: None, warn=lambda line: None, say=lambda *a, **k: None, ask=no),
        )
    assert asked == [samt.cli.ASK_FIRST]
