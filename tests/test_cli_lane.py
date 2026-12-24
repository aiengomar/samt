"""The lane from the command line: it opens on its own when the owner
approves a `samt next` instruction on a project that watches for drift;
`samt check` carries it in `--json` and says the alert on stderr, the
report's bytes and the exit code unchanged; `samt lane` shows it and asks
one key -- back, widen, ignore -- and nothing reaches the coding agent
until the owner approved the exact text. No model call anywhere in it."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
from test_chat import ScriptedClient
from test_cli import use_client
from test_cli_next import next_run, planted_like, stored
from test_hooks import stdin_for
from test_proposer import KEY_ENV, recorded
from typer.testing import CliRunner

import samt.cli
import samt.measure
import samt.setup
from samt import instructions, lane, ledger, trust
from samt.cli import EXIT_NO_REPORT, EXIT_OK, LANE_OFF, LANE_NONE, app, history_app, lane_app
from samt.hooks import stop_hook_check
from samt.proposer import MODEL_ENV
from samt.trust import Consent

runner = CliRunner()


@pytest.fixture(autouse=True)
def _keyed_at_a_terminal(monkeypatch):
    monkeypatch.setenv(KEY_ENV, "sk-or-test-not-a-real-key")
    monkeypatch.delenv(MODEL_ENV, raising=False)
    monkeypatch.setattr(samt.setup, "interactive", lambda: True)
    monkeypatch.setattr(samt.measure, "AGENTS_MEASURED", {})


@pytest.fixture
def planted(tmp_path: Path) -> Path:
    return planted_like(tmp_path / "one")


def watching(root: Path, **more) -> None:
    trust.save(root, Consent(lanes=True, **more))


def touch(root: Path, path: str, text: str) -> None:
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(text.encode("utf-8"))
    later = os.stat(target).st_mtime + 5
    os.utime(target, (later, later))


def no_model(monkeypatch) -> None:
    def refuse(*args, **kwargs):
        raise AssertionError("a model was called")

    monkeypatch.setitem(samt.cli.propose.__globals__, "make_client", refuse)
    monkeypatch.setattr(samt.cli.proposer_module, "complete", refuse)


# --- opening on its own ---------------------------------------------------------------


def test_an_approval_opens_the_lane_on_its_own_when_drift_is_watched(monkeypatch, planted: Path):
    watching(planted)
    result = next_run(monkeypatch, planted, "--template", client=ScriptedClient(recorded()), answers="y\na\nd\n")
    assert result.exit_code == EXIT_OK, result.stderr
    found = lane.current(planted)
    assert found is not None
    opened = found[1]
    first = stored(planted)[0]
    assert (opened.phase, opened.criterion) == (first.phase, first.criterion)
    assert opened.files == first.bounds and opened.origin == "next" and opened.instruction == first.id
    assert opened.since == first.at
    words = " ".join(result.stderr.split())
    assert f"from now, samt counts the files changed outside {instructions.files_words(first.bounds)} (the lane of {opened.key})" in words


def test_a_second_approval_closes_the_first_lane(monkeypatch, planted: Path):
    watching(planted)
    result = next_run(monkeypatch, planted, "--template", client=ScriptedClient(recorded()), answers="y\na\na\n")
    assert result.exit_code == EXIT_OK, result.stderr
    entries, _ = lane.read(planted)
    assert [each.open for _, each in entries] == [False, True]
    assert "the lane of 2.1 is closed; samt history keeps it" in " ".join(result.stderr.split())


def test_no_lane_opens_where_drift_is_not_watched_and_the_screen_is_as_before(monkeypatch, planted: Path):
    result = next_run(monkeypatch, planted, "--template", client=ScriptedClient(recorded()), answers="y\na\nd\n")
    assert result.exit_code == EXIT_OK, result.stderr
    assert lane.current(planted) is None and not lane.directory(planted).exists()
    assert "lane" not in result.stderr


# --- samt check --------------------------------------------------------------------------


def checked(monkeypatch, root: Path, *args: str):
    use_client(monkeypatch, ScriptedClient(recorded()))
    return runner.invoke(app, [str(root), *args])


def test_check_with_a_lane_over_its_limit_prints_the_same_report_and_exit_and_alerts_on_stderr(monkeypatch, tmp_path: Path):
    plain = planted_like(tmp_path / "plain")
    lane_root = planted_like(tmp_path / "lane")
    watching(lane_root)
    result = runner.invoke(lane_app, [str(lane_root), "2.2", "README.md"], input="\n")
    assert result.exit_code == EXIT_OK, result.stderr
    for n in range(3):
        touch(lane_root, f"src/app/extra_{n}.py", "X = 1\n")
    touch(plain, "src/app/extra_0.py", "X = 1\n")
    touch(plain, "src/app/extra_1.py", "X = 1\n")
    touch(plain, "src/app/extra_2.py", "X = 1\n")
    before = checked(monkeypatch, plain)
    after = checked(monkeypatch, lane_root)
    assert after.exit_code == before.exit_code
    assert after.stdout.replace(str(lane_root), "ROOT") == before.stdout.replace(str(plain), "ROOT")
    alert = [line for line in after.stderr.splitlines() if "lane 2.2" in line]
    assert alert and alert[0].startswith("samt: lane 2.2: 3 files changed off the lane since ")
    assert "samt lane decides: send the agent back, widen the lane, or ignore" in after.stderr
    assert "lane" not in after.stdout


def test_check_json_carries_the_lane_and_null_without_one(monkeypatch, tmp_path: Path):
    plain = planted_like(tmp_path / "plain")
    payload = json.loads(checked(monkeypatch, plain, "--json").stdout)
    assert payload["schema_version"] == 12 and payload["lane"] is None
    root = planted_like(tmp_path / "lane")
    runner.invoke(lane_app, [str(root), "2.2", "README.md"], input="\n")
    (root / "src/app/models.py").unlink()
    payload = json.loads(checked(monkeypatch, root, "--json").stdout)
    shown = payload["lane"]
    assert shown["criterion"] == [2, 2] and shown["files"] == ["README.md"] and shown["origin"] == "owner"
    assert shown["outside"] == [{"path": "src/app/models.py", "kind": "removed", "then_tests": None, "now_tests": None, "criteria": []}]
    assert shown["angle"] == 1 and shown["alert"] is None and shown["limit"] == lane.DEFAULT_LIMIT
    assert not {"confidence", "score", "probability", "verdict"} & set(shown)


def test_the_history_entry_keeps_the_lane_and_samt_history_says_its_choices(monkeypatch, planted: Path):
    runner.invoke(lane_app, [str(planted), "2.2", "README.md"], input="\n")
    touch(planted, "src/app/extra.py", "X = 1\n")
    shown = runner.invoke(lane_app, [str(planted)], input="i\n")
    assert shown.exit_code == EXIT_OK, shown.stderr
    checked(monkeypatch, planted)
    result = runner.invoke(history_app, [str(planted)])
    assert result.exit_code == EXIT_OK, result.stderr
    assert "lanes" in result.stdout.splitlines() and "ignored " in result.stdout and "src/app/extra.py" in result.stdout
    assert f"samt keeps this project's lanes in {lane.directory(planted)}" in result.stderr
    payload = json.loads(runner.invoke(history_app, [str(planted), "--json"]).stdout)
    assert payload["lanes"][0]["decisions"][0]["choice"] == "ignore"
    state = (planted / "PROJECT_STATE.md").read_bytes()
    assert b"lane" not in state and b"ignore" not in state


# --- samt lane ---------------------------------------------------------------------------


def test_samt_lane_with_none_open_says_how_one_opens(planted: Path):
    result = runner.invoke(lane_app, [str(planted)])
    assert result.exit_code == EXIT_OK and result.stdout.strip() == LANE_OFF
    watching(planted)
    assert runner.invoke(lane_app, [str(planted)]).stdout.strip() == LANE_NONE
    assert runner.invoke(lane_app, [str(planted), "--json"]).stdout.strip() == "null"


@pytest.mark.parametrize("args", [["2.2", "README.md"], ["--widen", "docs"], ["--close"], ["--limit", "5"]])
def test_every_change_off_a_terminal_is_refused_and_nothing_is_written(monkeypatch, planted: Path, args: list[str]):
    runner.invoke(lane_app, [str(planted), "2.2", "README.md"], input="\n")
    before = sorted((path.name, path.read_bytes()) for path in lane.directory(planted).iterdir())
    monkeypatch.setattr(samt.setup, "interactive", lambda: False)
    result = runner.invoke(lane_app, [str(planted), *args])
    assert result.exit_code == EXIT_NO_REPORT
    assert "needs a person at a terminal" in result.stderr
    assert sorted((path.name, path.read_bytes()) for path in lane.directory(planted).iterdir()) == before


def test_samt_lane_reads_off_a_terminal(monkeypatch, planted: Path):
    runner.invoke(lane_app, [str(planted), "2.2", "README.md"], input="\n")
    monkeypatch.setattr(samt.setup, "interactive", lambda: False)
    touch(planted, "src/app/extra.py", "X = 1\n")
    shown = runner.invoke(lane_app, [str(planted), "--json"])
    assert shown.exit_code == EXIT_OK and json.loads(shown.stdout)["angle"] == 1
    plain = runner.invoke(lane_app, [str(planted)])
    assert plain.exit_code == EXIT_OK and "1 file changed off the lane" in plain.stdout


def test_the_folder_comes_first(planted: Path):
    result = runner.invoke(lane_app, ["2.1"])
    assert result.exit_code == EXIT_NO_REPORT and "the folder comes first: samt lane . 2.1" in result.stderr


def test_a_criterion_that_names_no_file_needs_paths(planted: Path):
    result = runner.invoke(lane_app, [str(planted), "2.2"])
    assert result.exit_code == EXIT_NO_REPORT and "2.2 names no file" in result.stderr
    assert runner.invoke(lane_app, [str(planted), "2.2", "README.md"], input="\n").exit_code == EXIT_OK


def test_widen_with_one_key_takes_every_file_off_the_lane_in(planted: Path):
    runner.invoke(lane_app, [str(planted), "2.2", "README.md"], input="\n")
    touch(planted, "src/app/extra.py", "X = 1\n")
    result = runner.invoke(lane_app, [str(planted)], input="w\n")
    assert result.exit_code == EXIT_OK, result.stderr
    assert "the lane now also covers src/app/extra.py" in " ".join(result.stdout.split() + result.stderr.split())
    assert lane.current(planted)[1].files == ("README.md", "src/app/extra.py")
    assert json.loads(runner.invoke(lane_app, [str(planted), "--json"]).stdout)["angle"] == 0


def test_enter_leaves_it_and_writes_nothing(planted: Path):
    runner.invoke(lane_app, [str(planted), "2.2", "README.md"], input="\n")
    touch(planted, "src/app/extra.py", "X = 1\n")
    before = lane.current(planted)[1]
    result = runner.invoke(lane_app, [str(planted)], input="\n")
    assert result.exit_code == EXIT_OK and lane.current(planted)[1] == before
    assert not instructions.read(planted)[0]


def test_the_limit_is_set_at_a_terminal_and_kept_with_setups_answers(planted: Path):
    refused = runner.invoke(lane_app, [str(planted), "--limit", "5"])
    assert refused.exit_code == EXIT_NO_REPORT and "samt setup at a terminal records them" in refused.stderr
    watching(planted)
    assert runner.invoke(lane_app, [str(planted), "--limit", "0"]).exit_code == EXIT_NO_REPORT
    assert runner.invoke(lane_app, [str(planted), "--limit", "1000"]).exit_code == EXIT_NO_REPORT
    result = runner.invoke(lane_app, [str(planted), "--limit", "5"])
    assert result.exit_code == EXIT_OK, result.stderr
    consent, note = trust.load(planted)
    assert note is None and consent.lane_limit == 5 and consent.lanes


# --- back to the lane: nothing reaches the agent without approval ---------------------


def test_back_then_delete_or_enter_stores_nothing_and_the_hook_delivers_nothing(planted: Path):
    runner.invoke(lane_app, [str(planted), "2.2", "README.md"], input="\n")
    touch(planted, "src/app/extra.py", "X = 1\n")
    for answers in ("b\nd\n", "b\n\n"):
        result = runner.invoke(lane_app, [str(planted)], input=answers)
        assert result.exit_code == EXIT_OK, result.stderr
        assert "nothing is sent" in result.stdout + result.stderr
    assert not instructions.read(planted)[0]
    code, answer = stop_hook_check(planted, stdin_for("claude", planted))
    assert code == 0 and answer is None


def test_back_then_approve_is_delivered_once_word_for_word_by_the_stop_hook(planted: Path):
    runner.invoke(lane_app, [str(planted), "2.2", "README.md"], input="\n")
    touch(planted, "src/app/extra.py", "X = 1\n")
    result = runner.invoke(lane_app, [str(planted)], input="b\na\n")
    assert result.exit_code == EXIT_OK, result.stderr
    kept = stored(planted)
    assert len(kept) == 1 and kept[0].kind == "lane" and kept[0].state == "pending" and kept[0].template
    assert kept[0].bounds == ("README.md", "src/app/extra.py")
    assert list(kept[0].stamps) == ["src/app/extra.py"]
    assert kept[0].text.startswith("Return to 2.2: README.md documents the report command. This task may change README.md.")
    code, answer = stop_hook_check(planted, stdin_for("claude", planted))
    assert code == 0 and answer is not None
    reason = json.loads(answer)["reason"]
    assert reason.startswith(f"An instruction the user approved at a terminal (samt lane, {instructions.when(kept[0].at)}):\n{kept[0].text}")
    again = stop_hook_check(planted, stdin_for("claude", planted))[1]
    assert again is None or "Return to 2.2" not in json.loads(again).get("reason", "")  # once
    assert lane.current(planted)[1].decisions[-1].choice == "back"
    after = runner.invoke(lane_app, [str(planted)], input="\n")
    assert "was handed to your coding agent at" in after.stdout


def test_the_stop_hook_says_nothing_of_a_lane_over_its_limit(planted: Path, tmp_path: Path):
    quiet = planted_like(tmp_path / "quiet")
    runner.invoke(lane_app, [str(planted), "2.2", "README.md"], input="\n")
    for n in range(5):
        touch(planted, f"src/app/extra_{n}.py", "X = 1\n")
        touch(quiet, f"src/app/extra_{n}.py", "X = 1\n")
    (planted / "src/app/models.py").unlink()
    (quiet / "src/app/models.py").unlink()
    loud = stop_hook_check(planted, stdin_for("claude", planted))
    calm = stop_hook_check(quiet, stdin_for("claude", quiet))
    assert loud[0] == calm[0]
    assert (loud[1] or "").replace(str(planted), "ROOT") == (calm[1] or "").replace(str(quiet), "ROOT")


def test_no_model_is_called_and_nothing_spent_anywhere_in_the_lane(monkeypatch, planted: Path):
    no_model(monkeypatch)
    monkeypatch.delenv(KEY_ENV, raising=False)
    runner.invoke(lane_app, [str(planted), "2.2", "README.md"], input="\n")
    touch(planted, "src/app/extra.py", "X = 1\n")
    for answers in ("i\n", ""):
        assert runner.invoke(lane_app, [str(planted)], input=answers).exit_code == EXIT_OK
    touch(planted, "src/app/extra.py", "X = 2\n")
    assert runner.invoke(lane_app, [str(planted)], input="b\na\n").exit_code == EXIT_OK
    assert runner.invoke(lane_app, [str(planted), "--json"]).exit_code == EXIT_OK
    assert ledger.read(planted)[0] == []


def test_the_mcp_report_carries_no_lane(monkeypatch, tmp_path: Path):
    """MCP is the agent's door: the count stays off it (decided 2026-12-21)."""
    import shutil

    from test_server import GOLDEN, OPENROUTER, build, call, data, recording

    # `report` is an automatic action over stdio: Automatic under a limit, as test_server reads it.
    monkeypatch.setattr(trust, "load", lambda root: (Consent(mode="automatic", daily_limit_usd=5.0, destination=OPENROUTER), None))
    monkeypatch.delenv(KEY_ENV, raising=False)
    root = tmp_path / "planted"
    shutil.copytree(GOLDEN / "planted", root)
    text = lane.criterion_text(samt.cli.load(root), 1, 1)
    assert text is not None
    runner.invoke(lane_app, [str(root), "1.1", "nothing.py"], input="\n")
    assert lane.current(root) is not None
    for n in range(5):
        touch(root, f"extra_{n}.py", "X = 1\n")
    recording(monkeypatch, "planted")
    result = data(call(build(root), "report"))
    assert result["lane"] is None


# --- moving the lane, on the owner's yes ---------------------------------------------------


@pytest.fixture
def moving(tmp_path: Path) -> Path:
    """The lane on 1.2, whose file changed, and every file off it named by
    1.3 alone: the owner gave the agent the next task by hand."""
    from test_lane import shop, shop_lane

    root = shop(tmp_path)
    shop_lane(root)
    touch(root, "src/store.py", "def save():\n    pass\n")
    touch(root, "src/report.py", "def render():\n    pass\n")
    touch(root, "tests/test_report.py", "def test_r():\n    pass\n")
    return root


def kept_bytes(root: Path) -> list[tuple[str, bytes]]:
    return sorted((path.name, path.read_bytes()) for path in lane.directory(root).iterdir())


OFFER = "Move the lane to 1.3? Enter leaves it [y/N]: "


def test_yes_moves_the_lane_and_history_says_so(monkeypatch, moving: Path, planted: Path):
    checked(monkeypatch, planted)  # samt history needs one recorded run
    entries = samt.cli.history.read(planted)
    no_model(monkeypatch)
    result = runner.invoke(lane_app, [str(moving)], input="y\n")
    assert result.exit_code == EXIT_OK, result.stderr
    out = result.stdout
    assert "these files belong to 1.3 in FINAL_RESULT.md: src/report.py, tests/test_report.py" in out
    assert "  1.3 `src/report.py` defines `def render`" in out
    assert "already changed for 1.2, left out of the count until changed again: src/store.py" in out
    assert OFFER in out + result.stderr
    assert "the lane is now 1.3: src/report.py, tests/test_report.py" in out
    assert "lane 1.3: 0 files changed off the lane" in out
    assert "[b/w/i]" not in out + result.stderr
    assert lane.current(moving)[1].key == "1.3"
    monkeypatch.setattr(samt.cli.history, "read", lambda root: entries)
    said = runner.invoke(history_app, [str(moving)]).stdout
    assert "1.2 -> 1.3 (src/report.py, tests/test_report.py)" in said
    decision = json.loads(runner.invoke(history_app, [str(moving), "--json"]).stdout)["lanes"][0]["decisions"][0]
    assert (decision["choice"], decision["from_key"], decision["to_key"]) == ("move", "1.2", "1.3")


@pytest.mark.parametrize("answers", ["\n\n", "n\n\n", "", "maybe\n\n"])
def test_enter_no_and_end_of_input_write_nothing_and_the_three_choices_follow(moving: Path, answers: str):
    before = kept_bytes(moving)
    result = runner.invoke(lane_app, [str(moving)], input=answers)
    assert result.exit_code == EXIT_OK, result.stderr
    said = result.stdout + result.stderr
    assert OFFER in said and "[b/w/i]" in said
    assert kept_bytes(moving) == before


def test_no_then_widen_is_still_the_owners_choice(moving: Path):
    runner.invoke(lane_app, [str(moving)], input="n\nw\n")
    kept = lane.current(moving)[1]
    assert kept.key == "1.2" and kept.decisions[-1].choice == "widen"


@pytest.mark.parametrize("args", [[], ["--json"]])
def test_off_a_terminal_no_move_is_offered_and_nothing_written(monkeypatch, moving: Path, args: list[str]):
    monkeypatch.setattr(samt.setup, "interactive", lambda: False)
    before = kept_bytes(moving)
    result = runner.invoke(lane_app, [str(moving), *args], input="y\ny\n")
    assert result.exit_code == EXIT_OK and "Move the lane" not in result.stdout + result.stderr
    assert kept_bytes(moving) == before


def test_a_lost_test_alerts_again_right_after_the_move(moving: Path):
    touch(moving, "tests/test_old.py", "def test_a():\n    pass\n")
    result = runner.invoke(lane_app, [str(moving)], input="y\n")
    assert "lane 1.3: 1 test file lost tests" in result.stdout.split("the lane is now 1.3")[1]


def test_the_check_alert_names_the_move_exactly_when_samt_lane_would_offer_it(moving: Path):
    inputs = samt.cli.load(moving)

    def alert(limit: int) -> list[str]:
        return samt.cli.lane_alert(moving, samt.cli.lane_view(moving, inputs, Consent(lanes=True, lane_limit=limit))[2], inputs)

    before = kept_bytes(moving)
    assert alert(2)[-1] == "  samt lane can move the lane to 1.3"
    assert alert(3) == []  # no alert, no line
    touch(moving, "src/cache.py", "X = 1\n")
    said = alert(2)
    assert said and not any("can move" in line for line in said)
    assert "Move the lane" not in runner.invoke(lane_app, [str(moving)], input="\n").stdout
    assert kept_bytes(moving) == before


def test_check_says_the_move_on_stderr_alone_and_asks_nothing(monkeypatch, tmp_path: Path):
    plain, root = planted_like(tmp_path / "plain"), planted_like(tmp_path / "lane")
    for each in (plain, root):
        goal = (each / "FINAL_RESULT.md").read_text(encoding="utf-8")
        assert "src/app/extra.py" not in goal
    watching(root, lane_limit=1)
    runner.invoke(lane_app, [str(root), "2.2", "README.md"], input="\n")
    monkeypatch.setattr(lane, "belongs", lambda view, *args, **more: lane.Move(phase=2, criterion=1, text="x", paths=("src/app/extra.py",)))
    for each in (plain, root):
        touch(each, "src/app/extra.py", "X = 1\n")
    before, after = checked(monkeypatch, plain), checked(monkeypatch, root)
    assert after.exit_code == before.exit_code
    assert after.stdout.replace(str(root), "ROOT") == before.stdout.replace(str(plain), "ROOT")
    assert "  samt lane can move the lane to 2.1" in after.stderr.splitlines()
    assert "Move the lane" not in after.stderr


def test_a_move_cancels_the_pending_instruction_to_return_and_the_hook_sends_nothing(moving: Path):
    runner.invoke(lane_app, [str(moving)], input="n\nb\na\n")
    assert [each.state for each in stored(moving)] == ["pending"]
    result = runner.invoke(lane_app, [str(moving)], input="y\n")
    assert result.exit_code == EXIT_OK, result.stderr
    assert "the instruction to return to the lane of 1.2 is cancelled" in " ".join((result.stdout + result.stderr).split())
    kept = stored(moving)
    assert [(each.state, each.reason) for each in kept] == [("cancelled", "the lane moved to 1.3")]
    answer = stop_hook_check(moving, stdin_for("claude", moving))[1]
    assert "Return to 1.2" not in (answer or "")


def test_a_no_leaves_the_pending_instruction_and_a_move_leaves_one_from_samt_next(moving: Path):
    runner.invoke(lane_app, [str(moving)], input="n\nb\na\n")
    runner.invoke(lane_app, [str(moving)], input="n\n\n")
    assert [each.state for each in stored(moving)] == ["pending"]
    path, back = instructions.pending(moving)[0]
    instructions.rewrite(moving, path, back.model_copy(update={"kind": "next-step"}))
    runner.invoke(lane_app, [str(moving)], input="y\n")
    assert lane.current(moving)[1].key == "1.3"
    assert [each.state for each in stored(moving)] == ["pending"]


def test_a_move_that_cannot_be_written_says_so_and_the_lane_stays(monkeypatch, moving: Path):
    def refuse(*args, **kwargs):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(lane, "rewrite", refuse)
    result = runner.invoke(lane_app, [str(moving)], input="y\n")
    assert result.exit_code == EXIT_OK
    assert "the lane could not be moved" in result.stdout + result.stderr and "the lane is now" not in result.stdout
    assert lane.current(moving)[1].key == "1.2"
