"""`samt setup`, `samt pause`, `samt resume`: the questions, the flags, and what
the answers do.

Three things are pinned. Without a terminal nothing is ever asked, and a flag
may only lower what is recorded: a raise is refused naming every raise at once,
with nothing written, and `samt resume` needs a terminal. At a terminal (faked
by patching `setup.interactive`) the wizard asks, defaults to the current
answers, and skips what the mode makes moot. And the answers do
exactly what they say: the trust file gets the entry, the hooks are installed
or removed through `hooks.py`, and a refusal there leaves the trust file alone.
"""

import subprocess
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

from samt import setup as samt_setup
from samt.proposer import MODEL
from samt.cli import EXIT_NO_REPORT, EXIT_OK, main, pause_app, resume_app, setup_app
from samt.hooks import MARKER, PRE_COMMIT, SETTINGS
from samt.providers import PROVIDERS
from samt.setup import (
    BOTH_PRICES,
    FREE_NOT_CONFIRMED,
    HOOKS_IN_MANUAL,
    LOCAL_FREE,
    LOWER_ONLY,
    NEEDS_DESTINATION,
    NEEDS_TERMINAL,
    NO_WIRE,
    Answers,
    SetupError,
    needs_price,
    raises,
    resolve,
    timeout_for,
)
from samt.models import COMMAND_TIMEOUT
from samt.trust import DEFAULT, Consent, Destination, Price, load, path, save
from samt.measure import Listing
from samt.setup import NO_MODEL_CHOSEN, Candidate, Offer, ask_model, candidates
from test_cli import declared_options, plain
from test_hooks import git_dir, sampled
from test_trust import LOCAL_DEST, OPENAI_DEST, OPENROUTER


def flat(text: str) -> str:
    """A wrapped screen as one line: the words, whatever the line breaks."""
    return " ".join(text.split())


runner = CliRunner()


@pytest.fixture
def tty(monkeypatch):
    """A person at a terminal with an OpenRouter key exported, as most are:
    Automatic binds the key in use to the destination and is refused
    without one (2026-10-11). A test of the key question removes it."""
    monkeypatch.setattr(samt_setup, "interactive", lambda: True)
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test-at-a-terminal")


@pytest.fixture
def no_tty(monkeypatch):
    monkeypatch.setattr(samt_setup, "interactive", lambda: False)


def project(root: Path) -> Path:
    return sampled(root)


# --- no terminal: nothing asked, and a flag may only lower ------------------------------


def test_without_a_terminal_and_without_flags_nothing_is_asked_and_nothing_written(no_tty, tmp_path):
    root = project(tmp_path)
    result = runner.invoke(setup_app, [str(root)], input="balanced\ny\ny\n")
    assert result.exit_code == EXIT_NO_REPORT
    assert f"samt: {LOWER_ONLY}" in result.stderr
    for flag in ("--mode", "--limit", "--no-run-tests", "--no-hooks"):
        assert flag in result.stderr
    assert "Mode --" not in result.stdout  # no question reached stdout
    assert not path().exists()
    assert load(root)[0] == DEFAULT


LOWERINGS = [
    # (current, given, expected) -- each accepted off a terminal; a flag left out keeps the answer.
    (Consent(mode="automatic", daily_limit_usd=5.0, run_tests=True, hooks=True), Answers(mode="balanced"),
     Consent(mode="balanced", daily_limit_usd=5.0, run_tests=True, hooks=True)),
    (Consent(mode="balanced", run_tests=True, hooks=True), Answers(mode="manual"),
     Consent(mode="manual", run_tests=True, hooks=False)),
    (Consent(mode="automatic", daily_limit_usd=5.0), Answers(limit=1.0),
     Consent(mode="automatic", daily_limit_usd=1.0)),
    (Consent(mode="balanced", run_tests=True), Answers(run_tests=False), Consent(mode="balanced")),
    (Consent(mode="balanced", hooks=True), Answers(hooks=False), Consent(mode="balanced")),
    (Consent(mode="automatic", daily_limit_usd=5.0, run_tests=True, hooks=True),
     Answers(mode="automatic", limit=5.0, run_tests=True, hooks=True),
     Consent(mode="automatic", daily_limit_usd=5.0, run_tests=True, hooks=True)),  # equal is not a raise
    (DEFAULT, Answers(mode="manual", run_tests=False), Consent()),  # a first entry can only be Manual
    (Consent(mode="balanced", paused=True), Answers(mode="manual"), Consent(mode="manual", paused=True)),
]


@pytest.mark.parametrize(("current", "given", "expected"), LOWERINGS)
def test_without_a_terminal_a_flag_may_lower_and_a_missing_flag_keeps_the_answer(current, given, expected):
    assert resolve(current, given, tty=False) == expected


RAISES = [
    (DEFAULT, Answers(mode="balanced"), ["mode manual -> balanced"]),
    (DEFAULT, Answers(mode="automatic", limit=100.0), ["mode manual -> automatic", "limit none -> 100.00"]),
    (DEFAULT, Answers(mode="automatic"), ["mode manual -> automatic"]),  # the raise, not "no limit"
    (Consent(mode="automatic", daily_limit_usd=5.0), Answers(limit=100.0), ["limit 5.00 -> 100.00"]),
    (Consent(mode="balanced"), Answers(limit=1.0), ["limit none -> 1.00"]),
    (Consent(mode="balanced"), Answers(run_tests=True), ["run-tests off -> on"]),
    (Consent(mode="balanced"), Answers(hooks=True), ["hooks off -> on"]),
    (Consent(mode="balanced"), Answers(mode="automatic", limit=2.0, run_tests=True, hooks=True),
     ["mode balanced -> automatic", "limit none -> 2.00", "run-tests off -> on", "hooks off -> on"]),
    (Consent(mode="automatic", daily_limit_usd=5.0, paused=True), Answers(limit=6.0), ["limit 5.00 -> 6.00"]),
]


@pytest.mark.parametrize(("current", "given", "raised"), RAISES)
def test_without_a_terminal_every_raise_is_refused_and_named_at_once(current, given, raised):
    with pytest.raises(SetupError) as exc_info:
        resolve(current, given, tty=False)
    assert str(exc_info.value) == f"{NEEDS_TERMINAL}: {', '.join(raised)}; run `samt setup` at a terminal"
    assert raises(
        current,
        mode=given.mode or current.mode,
        run_tests=current.run_tests if given.run_tests is None else given.run_tests,
        hooks=current.hooks if given.hooks is None else given.hooks,
        limit=given.limit,
    ) == raised


def test_an_agent_cannot_grant_itself_a_budget_from_its_shell(no_tty, tmp_path):
    root = project(tmp_path)
    result = runner.invoke(setup_app, [str(root), "--mode", "automatic", "--limit", "100"])
    assert result.exit_code == EXIT_NO_REPORT
    assert NEEDS_TERMINAL in result.stderr and "mode manual -> automatic" in result.stderr
    assert "limit none -> 100.00" in result.stderr
    assert not path().exists() and load(root)[0] == DEFAULT
    # And a person at a terminal is refused nothing.
    save(root, Consent(mode="automatic", daily_limit_usd=5.0, run_tests=True, hooks=False))
    raised = runner.invoke(setup_app, [str(root), "--limit", "100"])
    assert raised.exit_code == EXIT_NO_REPORT and "limit 5.00 -> 100.00" in raised.stderr
    assert load(root)[0].daily_limit_usd == 5.0


def test_without_a_terminal_one_lowering_flag_is_recorded_and_the_rest_kept(no_tty, tmp_path):
    root = project(tmp_path)
    save(root, Consent(mode="automatic", daily_limit_usd=5.0, run_tests=True, hooks=False))
    lowered = runner.invoke(setup_app, [str(root), "--no-run-tests"])
    assert lowered.exit_code == EXIT_OK, lowered.stderr
    consent = load(root)[0]
    assert consent.mode == "automatic" and consent.daily_limit_usd == 5.0 and not consent.run_tests
    # Where the answers are recorded is the summary's last line, said once.
    assert lowered.stdout.splitlines()[-1].startswith("  recorded in ") and "recorded in" not in lowered.stderr
    cheaper = runner.invoke(setup_app, [str(root), "--limit", "1"])
    assert cheaper.exit_code == EXIT_OK and load(root)[0].daily_limit_usd == 1.0
    calmer = runner.invoke(setup_app, [str(root), "--mode", "balanced"])
    assert calmer.exit_code == EXIT_OK and load(root)[0].mode == "balanced"


def test_at_a_terminal_every_flag_given_asks_nothing_and_is_recorded(tty, tmp_path):
    root = project(tmp_path)
    result = runner.invoke(setup_app, [str(root), "--mode", "balanced", "--run-tests", "--no-hooks"])
    assert result.exit_code == EXIT_OK, result.stderr
    consent, note = load(root)
    assert consent.mode == "balanced" and consent.run_tests and not consent.hooks and consent.set_up
    assert note is None
    assert "  recorded in " in result.stdout
    assert "mode        balanced" in result.stdout


def test_automatic_without_a_limit_off_a_terminal_is_the_raise_not_the_limit(no_tty, tmp_path):
    root = project(tmp_path)
    result = runner.invoke(setup_app, [str(root), "--mode", "automatic", "--run-tests", "--no-hooks"])
    assert result.exit_code == EXIT_NO_REPORT
    assert NEEDS_TERMINAL in result.stderr and "mode manual -> automatic" in result.stderr
    assert "run-tests off -> on" in result.stderr
    assert not path().exists()


def test_at_a_terminal_automatic_needs_a_limit_and_the_wizard_asks_for_it(tty, tmp_path):
    root = project(tmp_path)
    ended = runner.invoke(setup_app, [str(root), "--mode", "automatic", "--run-tests", "--no-hooks"])
    assert ended.exit_code == EXIT_NO_REPORT and "end of input" in ended.stderr  # the limit was asked
    assert not path().exists()
    given = runner.invoke(setup_app, [str(root), "--mode", "automatic", "--run-tests", "--no-hooks"], input="\n2\n")
    assert given.exit_code == EXIT_OK, given.stderr
    assert load(root)[0].daily_limit_usd == 2.0


def test_automatic_with_a_limit_is_recorded_and_a_zero_limit_refused(tty, tmp_path):
    root = project(tmp_path)
    bad = runner.invoke(setup_app, [str(root), "--mode", "automatic", "--no-run-tests", "--no-hooks", "--limit", "0"])
    assert bad.exit_code == EXIT_NO_REPORT and not path().exists()
    good = runner.invoke(setup_app, [str(root), "--mode", "automatic", "--no-run-tests", "--no-hooks", "--limit", "2.50"])
    assert good.exit_code == EXIT_OK, good.stderr
    assert load(root)[0].daily_limit_usd == 2.5
    assert "budget      $2.50 a day without asking; past it, samt asks" in good.stdout


def test_hooks_with_manual_is_refused_and_manual_needs_no_hooks_answer(no_tty, tmp_path):
    root = project(tmp_path)
    refused = runner.invoke(setup_app, [str(root), "--mode", "manual", "--no-run-tests", "--hooks"])
    assert refused.exit_code == EXIT_NO_REPORT and HOOKS_IN_MANUAL in refused.stderr
    assert not path().exists()
    fine = runner.invoke(setup_app, [str(root), "--mode", "manual", "--no-run-tests"])
    assert fine.exit_code == EXIT_OK, fine.stderr
    assert load(root)[0] == Consent(mode="manual", set_at=load(root)[0].set_at)


def test_an_unknown_mode_is_refused(no_tty, tmp_path):
    result = runner.invoke(setup_app, [str(project(tmp_path)), "--mode", "auto"])
    assert result.exit_code == EXIT_NO_REPORT and "manual, balanced, automatic" in result.stderr


def test_show_prints_the_answers_asks_nothing_and_writes_nothing(no_tty, tmp_path):
    root = project(tmp_path)
    fresh = runner.invoke(setup_app, [str(root), "--show"])
    assert fresh.exit_code == EXIT_OK
    assert "never set up" in fresh.stdout
    # The exact line, spaces included: a report once showed it as "untilsamt".
    assert "  manual until `samt setup` is run here" in fresh.stdout.splitlines()
    assert "mode        manual" in fresh.stdout
    assert not path().exists()
    save(root, Consent(mode="balanced", run_tests=True))
    shown = runner.invoke(setup_app, [str(root), "--show"])
    assert "mode        balanced" in shown.stdout and "run tests   yes" in shown.stdout
    assert str(path()) in shown.stdout


# --- a terminal: the wizard --------------------------------------------------------------


def test_the_wizard_asks_the_five_questions_in_the_order_the_opening_promises(tty, tmp_path):
    # the plan, step 4: one opening naming the five, then each
    # question under its mark -- the model second, as promised (it was asked
    # after the hooks until 2026-10-24) -- and the limit as one more.
    root = git_dir(project(tmp_path))
    result = runner.invoke(setup_app, [str(root)], input="\nautomatic\ny\n\nn\n\n3\n")
    assert result.exit_code == EXIT_OK, result.stderr
    out = result.stdout
    assert out.startswith(samt_setup.OPENING.render() + "\n")
    titles = [
        "1 of 5  Key",
        "2 of 5  Which model on OpenRouter",
        "3 of 5  How much samt does on its own",
        "4 of 5  Your tests",
        "4 of 5  How long each test command may take",
        "5 of 5  Automatic checks",
        "Watch for drift? Enter is yes [Y/n]",
        "one more: The daily budget",
        "Automatic work goes to ",
        f"{root.resolve()}: set up ",
    ]
    at = [out.index(title) for title in titles]
    assert at == sorted(at), titles
    consent, _ = load(root)
    assert consent.mode == "automatic" and consent.run_tests and not consent.hooks
    assert consent.daily_limit_usd == 3.0
    assert consent.lanes is True  # Enter is yes


def test_the_run_tests_question_says_what_it_means_in_the_users_words(tty, tmp_path):
    # "(test_passes evidence)" is an evidence type's name, internal; what the
    # yes means is that commands from this project run on this machine.
    root = project(tmp_path)
    result = runner.invoke(setup_app, [str(root)], input="\nbalanced\nn\nn\n\n")
    assert result.exit_code == EXIT_OK, result.stderr
    # The benefit first, yes only for a project you trust, and with no test
    # command quoted yet, that the answer can wait (decided 2026-10-26).
    text = flat(result.stdout)
    assert "A yes lets samt check the goals that say tests pass." in text
    assert "so say yes only for a project you trust." in text
    assert "FINAL_RESULT.md quotes no test command yet, so this can wait" in text
    assert "test_passes" not in result.stdout
    # The commands the goal quotes are named, so the yes is to something seen.
    said: list[str] = []
    resolve(
        DEFAULT, Answers(mode="balanced", hooks=False), tty=True, ask=lambda _: "n", say=said.append,
        commands=("pytest", "npm test", "go test ./...", "cargo test"),
    )
    told = flat("\n".join(said))
    assert "A yes lets samt check the goals that say tests pass: FINAL_RESULT.md quotes `pytest`, `npm test`, `go test ./...` and 1 more." in told
    assert "can wait" not in told


def test_the_tests_question_names_the_commands_the_goal_quotes(tmp_path):
    from samt.cli import goal_commands

    (tmp_path / "FINAL_RESULT.md").write_bytes(
        b"# Goal\n\n## Phase 1: works\n- `pytest tests/` passes\n- `pytest tests/` passes and `src/a.py` defines `def a`\n"
        b"- `npm test` passes\n"
    )
    assert goal_commands(tmp_path) == ("pytest tests/", "npm test")
    assert goal_commands(tmp_path / "nowhere") == ()


def test_the_wizard_skips_hooks_in_manual_and_the_limit_outside_automatic(tty, tmp_path):
    root = project(tmp_path)
    result = runner.invoke(setup_app, [str(root)], input="\nmanual\nn\nn\n")
    assert result.exit_code == EXIT_OK, result.stderr
    assert "5 of 5  Automatic checks\n  Not asked in manual mode: these checks run on their own." in result.stdout
    assert "The daily budget" not in result.stdout
    assert load(root)[0].mode == "manual" and load(root)[0].lanes is False


def test_enter_keeps_the_current_answers_so_rerunning_changes_only_what_is_typed(tty, tmp_path):
    root = project(tmp_path)
    save(root, Consent(mode="balanced", run_tests=True, hooks=False))
    result = runner.invoke(setup_app, [str(root)], input="\n\n\n\n\n\n")
    assert result.exit_code == EXIT_OK, result.stderr
    consent, _ = load(root)
    assert consent.mode == "balanced" and consent.run_tests and not consent.hooks
    changed = runner.invoke(setup_app, [str(root)], input="\n\nn\n\n\n")
    assert changed.exit_code == EXIT_OK
    assert load(changed and root)[0].run_tests is False


def test_flags_answer_what_they_cover_and_the_wizard_asks_the_rest(tty, tmp_path):
    root = project(tmp_path)
    result = runner.invoke(setup_app, [str(root), "--mode", "balanced"], input="\ny\n\nn\n")
    assert result.exit_code == EXIT_OK, result.stderr
    assert "Mode?" not in result.stdout and "3 of 5" not in result.stdout
    consent, _ = load(root)
    assert consent.mode == "balanced" and consent.run_tests and not consent.hooks


def test_a_wrong_answer_is_asked_again_and_end_of_input_refuses_with_nothing_written(tty, tmp_path):
    root = project(tmp_path)
    again = runner.invoke(setup_app, [str(root)], input="\nsometimes\nbalanced\nmaybe\ny\n\nn\n\n")
    assert again.exit_code == EXIT_OK, again.stderr
    assert "one of: manual, balanced, automatic" in again.stdout and "y or n" in again.stdout
    assert load(root)[0].mode == "balanced"
    other = tmp_path / "other"
    other.mkdir()
    ended = runner.invoke(setup_app, [str(other)], input="\nbalanced\n")
    assert ended.exit_code == EXIT_NO_REPORT and "end of input" in ended.stderr
    assert load(other)[0] == DEFAULT


def test_resolve_is_pure_and_at_a_terminal_every_flag_given_asks_nothing():
    def never(prompt: str) -> str:
        raise AssertionError(f"asked: {prompt}")

    consent = resolve(DEFAULT, Answers(mode="balanced", run_tests=False, hooks=True), tty=True, ask=never, say=lambda _: None)
    assert consent == Consent(mode="balanced", hooks=True)
    with pytest.raises(SetupError, match="raising consent needs a terminal"):
        resolve(DEFAULT, Answers(mode="balanced", run_tests=False, hooks=True), tty=False)
    with pytest.raises(SetupError, match=HOOKS_IN_MANUAL):
        resolve(DEFAULT, Answers(hooks=True), tty=False)  # manual is the current mode


# --- what the answers do -----------------------------------------------------------------


def test_hooks_yes_installs_both_halves_and_hooks_no_removes_ours(tty, tmp_path):
    root = git_dir(project(tmp_path))
    yes = runner.invoke(setup_app, [str(root), "--mode", "balanced", "--no-run-tests", "--hooks"])
    assert yes.exit_code == EXIT_OK, yes.stderr
    assert (root / PRE_COMMIT).is_file() and (root / SETTINGS).is_file()
    # The summary's hooks row names the files; the install lines are `samt hooks`'.
    assert "  hooks       yes: .git/hooks/pre-commit, .claude/settings.local.json" in yes.stdout.splitlines()
    assert yes.stderr == ""
    assert load(root)[0].hooks
    no = runner.invoke(setup_app, [str(root), "--mode", "balanced", "--no-run-tests", "--no-hooks"])
    assert no.exit_code == EXIT_OK, no.stderr
    assert "  hooks       no; removed .git/hooks/pre-commit, .claude/settings.local.json" in no.stdout.splitlines()
    assert not (root / PRE_COMMIT).exists() and not (root / SETTINGS).exists()
    assert not load(root)[0].hooks


def test_hooks_yes_on_a_plain_folder_installs_the_claude_half_and_says_why(tty, tmp_path):
    root = project(tmp_path)
    result = runner.invoke(setup_app, [str(root), "--mode", "balanced", "--no-run-tests", "--hooks"])
    assert result.exit_code == EXIT_OK, result.stderr
    assert "hooks yes: .claude/settings.local.json (no .git directory here; pre-commit hook skipped -- Samt never assumes git)" in flat(result.stdout)
    assert (root / SETTINGS).is_file() and not (root / PRE_COMMIT).exists()


def test_a_foreign_pre_commit_refuses_the_whole_setup_with_the_trust_file_untouched(tty, tmp_path):
    root = git_dir(project(tmp_path))
    (root / PRE_COMMIT).write_bytes(b"#!/bin/sh\nexec my-own-checks\n")
    result = runner.invoke(setup_app, [str(root), "--mode", "balanced", "--no-run-tests", "--hooks"])
    assert result.exit_code == EXIT_NO_REPORT
    assert "not written by samt" in result.stderr
    assert not path().exists()
    assert (root / PRE_COMMIT).read_bytes() == b"#!/bin/sh\nexec my-own-checks\n"
    assert not (root / SETTINGS).exists()


def test_hooks_no_leaves_a_foreign_pre_commit_alone(tty, tmp_path):
    root = git_dir(project(tmp_path))
    (root / PRE_COMMIT).write_bytes(b"#!/bin/sh\nexec my-own-checks\n")
    result = runner.invoke(setup_app, [str(root), "--mode", "balanced", "--no-run-tests", "--no-hooks"])
    assert result.exit_code == EXIT_OK, result.stderr
    assert (root / PRE_COMMIT).read_bytes() == b"#!/bin/sh\nexec my-own-checks\n"


def test_setup_leaves_the_state_files_block_in_step_with_the_hook_files_it_wrote(tty, tmp_path):
    """A trial of 2026-11-21: right after setup, Home said PROJECT_STATE.md
    was behind the disk -- a stop hook's settings file is a file the block
    counts. Setup's last step writes the block again, through `sync`."""
    from samt import sync

    root = project(tmp_path)
    (root / ".gemini").mkdir()
    assert sync.write(sync.plan(root)) and not sync.stale(root)
    result = runner.invoke(setup_app, [str(root), "--mode", "balanced", "--no-run-tests", "--hooks"])
    assert result.exit_code == EXIT_OK, result.stderr
    assert (root / ".gemini" / "settings.json").is_file()
    assert not sync.stale(root)
    assert samt_setup.STATE_WORDS in flat(result.stdout)
    # In step already: nothing written, and nothing said.
    again = runner.invoke(setup_app, [str(root), "--mode", "balanced", "--no-run-tests", "--hooks"])
    assert again.exit_code == EXIT_OK and samt_setup.STATE_WORDS not in flat(again.stdout)


def test_setup_writes_nothing_inside_the_project_but_the_hooks(tty, tmp_path):
    root = project(tmp_path)
    before = sorted(str(p.relative_to(root)) for p in root.rglob("*"))
    assert runner.invoke(setup_app, [str(root), "--mode", "balanced", "--run-tests", "--no-hooks"]).exit_code == EXIT_OK
    assert sorted(str(p.relative_to(root)) for p in root.rglob("*")) == before


def test_a_missing_root_is_refused(no_tty, tmp_path):
    result = runner.invoke(setup_app, [str(tmp_path / "nowhere"), "--mode", "manual", "--no-run-tests"])
    assert result.exit_code == EXIT_NO_REPORT and "not a directory" in result.stderr


# --- pause and resume ----------------------------------------------------------------------


def test_pause_and_resume_a_project(tty, tmp_path):
    root = project(tmp_path)
    save(root, Consent(mode="balanced"))
    paused = runner.invoke(pause_app, [str(root)])
    assert paused.exit_code == EXIT_OK and "nothing automatic until `samt resume`" in paused.stderr
    assert load(root)[0].paused
    resumed = runner.invoke(resume_app, [str(root)])
    assert resumed.exit_code == EXIT_OK and "resumed" in resumed.stderr
    assert not load(root)[0].paused


def test_pause_all_and_resume_all(tty, tmp_path):
    root = project(tmp_path)
    assert runner.invoke(pause_app, ["--all"]).exit_code == EXIT_OK
    assert load(root)[0].paused
    assert runner.invoke(resume_app, ["--all"]).exit_code == EXIT_OK
    assert not load(root)[0].paused


def test_resume_needs_a_terminal_and_pause_works_from_anywhere(no_tty, tmp_path):
    root = project(tmp_path)
    save(root, Consent(mode="automatic", daily_limit_usd=5.0))
    assert runner.invoke(pause_app, [str(root)]).exit_code == EXIT_OK
    assert load(root)[0].paused
    refused = runner.invoke(resume_app, [str(root)])
    assert refused.exit_code == EXIT_NO_REPORT and "resume needs a terminal" in refused.stderr
    assert load(root)[0].paused
    assert runner.invoke(pause_app, ["--all"]).exit_code == EXIT_OK
    everything = runner.invoke(resume_app, ["--all"])
    assert everything.exit_code == EXIT_NO_REPORT and "resume needs a terminal" in everything.stderr
    assert load(root)[0].paused


def test_pause_on_a_folder_never_set_up_works_and_show_says_paused(no_tty, tmp_path):
    root = project(tmp_path)
    assert runner.invoke(pause_app, [str(root)]).exit_code == EXIT_OK
    shown = runner.invoke(setup_app, [str(root), "--show"])
    assert "paused      yes" in shown.stdout and "mode        manual" in shown.stdout


def test_pause_on_a_missing_root_is_refused(tmp_path):
    result = runner.invoke(pause_app, [str(tmp_path / "nowhere")])
    assert result.exit_code == EXIT_NO_REPORT and "not a directory" in result.stderr


# --- dispatch and help ---------------------------------------------------------------------


@pytest.mark.parametrize("word", ["setup", "pause", "resume"])
def test_the_words_are_dispatched_before_typer_sees_them(monkeypatch, capsys, word: str):
    monkeypatch.setattr(sys, "argv", ["samt", word, "--help"])
    with pytest.raises(SystemExit) as exit_info:
        main()
    assert exit_info.value.code in (0, None)
    assert f"samt {word}" in plain(capsys.readouterr().out)


def test_setup_declares_exactly_its_flags():
    assert declared_options(setup_app) == {
        "--mode": True,
        "--run-tests": True,
        "--no-run-tests": True,
        "--hooks": True,
        "--no-hooks": True,
        "--limit": True,
        "--timeout": True,
        "--price-in": True,
        "--price-out": True,
        "--lanes": True,
        "--no-lanes": True,
        "--lane-limit": True,
        "--show": True,
        "--store": True,
        "--forget-key": True,
    }
    assert declared_options(pause_app) == {"--all": True} == declared_options(resume_app)
    # No flag carries a key: argv is visible to every process and lands in shell history.
    assert not any("key" in flag and flag != "--forget-key" for flag in declared_options(setup_app))


def test_setup_help_names_the_modes_and_says_nothing_is_asked_without_a_terminal(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["samt", "setup", "--help"])
    with pytest.raises(SystemExit):
        main()
    out = plain(capsys.readouterr().out)
    for word in ("manual", "balanced", "automatic", "--limit", "terminal"):
        assert word in out


# --- the typed price: a limit's input, set only at a terminal ----------------------------------
#
# Only OpenRouter sends a price with its responses. On any other row the user
# may type one, two numbers per million tokens for the provider and model
# selected then, and the limit is counted in them. It is guarded like the
# rest of the entry: a terminal, the fingerprint, and a price of 0 confirmed
# in words -- except on the local row, which is priced free by default.


@pytest.fixture
def openai(monkeypatch):
    """A row that sends no price, the model named: no row carries a default."""
    monkeypatch.setenv("SAMT_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    monkeypatch.setenv("SAMT_MODEL", "gpt-4.1-mini")


@pytest.fixture
def local(monkeypatch):
    monkeypatch.setenv("SAMT_PROVIDER", "local")
    monkeypatch.setenv("SAMT_BASE_URL", "http://localhost:11434/v1")
    monkeypatch.setenv("SAMT_MODEL", "llama3")


OPENAI_URL = "https://api.openai.com/v1"
LOCAL_URL = "http://localhost:11434/v1"
TYPED = Price(input_per_million=0.4, output_per_million=1.6)
FREE = Price(input_per_million=0, output_per_million=0)
BALANCED = ["--mode", "balanced", "--no-run-tests", "--no-hooks"]


def test_a_price_typed_at_a_terminal_is_recorded_for_the_provider_and_model_selected(tty, openai, tmp_path):
    root = project(tmp_path)
    result = runner.invoke(setup_app, [str(root), *BALANCED, "--price-in", "0.4", "--price-out", "1.6"])
    assert result.exit_code == EXIT_OK, result.stderr
    consent, note = load(root)
    assert note is None and consent.price == TYPED and consent.destination == OPENAI_DEST
    assert "Automatic work goes to gpt-4.1-mini on OpenAI and nowhere else (hooks, the window, CI)." in flat(result.stdout)
    assert "model       gpt-4.1-mini on OpenAI -- where automatic work goes" in result.stdout
    assert "price       $0.4 in / $1.6 out per million tokens, typed for that model" in result.stdout
    shown = runner.invoke(setup_app, [str(root), "--show"])
    assert "model       gpt-4.1-mini on OpenAI" in shown.stdout and "typed for that model" in shown.stdout


def test_a_price_off_a_terminal_is_a_raise_and_zero_is_no_exception(no_tty, openai, tmp_path):
    root = project(tmp_path)
    save(root, Consent(mode="balanced"))
    refused = runner.invoke(setup_app, [str(root), "--price-in", "0.4", "--price-out", "1.6"])
    assert refused.exit_code == EXIT_NO_REPORT
    assert NEEDS_TERMINAL in refused.stderr and "price none -> $0.4 in / $1.6 out" in refused.stderr
    assert load(root)[0].price is None
    # An agent that prices the row free from its shell is refused the same way.
    free = runner.invoke(setup_app, [str(root), "--price-in", "0", "--price-out", "0"])
    assert free.exit_code == EXIT_NO_REPORT and "price none -> $0.00 in / $0.00 out" in free.stderr
    assert load(root)[0].price is None
    # Even a lower price, or the same one again: a price is set at a terminal, full stop.
    save(root, Consent(mode="balanced", destination=OPENAI_DEST, price=TYPED))
    cheaper = runner.invoke(setup_app, [str(root), "--price-in", "0.1", "--price-out", "0.1"])
    assert cheaper.exit_code == EXIT_NO_REPORT and "price $0.4 in / $1.6 out -> $0.1 in / $0.1 out" in cheaper.stderr
    assert load(root)[0].price == TYPED
    assert raises(Consent(mode="balanced", price=TYPED), mode="balanced", run_tests=False, hooks=False, limit=None, price=TYPED) == []


def test_a_price_is_two_numbers_and_only_for_a_row_that_sends_none(tty, openai, tmp_path):
    root = project(tmp_path)
    half = runner.invoke(setup_app, [str(root), *BALANCED, "--price-in", "0.4"])
    assert half.exit_code == EXIT_NO_REPORT and BOTH_PRICES in half.stderr and not path().exists()
    negative = runner.invoke(setup_app, [str(root), *BALANCED, "--price-in", "-1", "--price-out", "1"])
    assert negative.exit_code == EXIT_NO_REPORT and "0 or above" in negative.stderr and not path().exists()


def test_a_price_on_a_row_that_sends_one_is_refused(tty, tmp_path):
    root = project(tmp_path)  # OpenRouter, the tests' row
    result = runner.invoke(setup_app, [str(root), *BALANCED, "--price-in", "0.4", "--price-out", "1.6"])
    assert result.exit_code == EXIT_NO_REPORT and not path().exists()
    assert "OpenRouter sends a price with every response" in result.stderr
    assert "for a provider that sends none" in result.stderr


def test_a_price_needs_a_provider_and_a_model_to_be_for(monkeypatch, tty, tmp_path):
    root = project(tmp_path)
    monkeypatch.setenv("SAMT_PROVIDER", "local")  # no SAMT_BASE_URL: the selection has a problem
    result = runner.invoke(setup_app, [str(root), *BALANCED, "--price-in", "0", "--price-out", "0"])
    assert result.exit_code == EXIT_NO_REPORT and NO_WIRE in result.stderr and not path().exists()
    with pytest.raises(SetupError) as exc_info:
        resolve(DEFAULT, Answers(mode="balanced", run_tests=False, hooks=False, price_in=0.0, price_out=0.0), tty=True)
    assert str(exc_info.value) == NO_WIRE


def test_automatic_on_a_row_that_sends_no_price_needs_a_price(tty, openai, tmp_path):
    root = project(tmp_path)
    flags = [str(root), "--mode", "automatic", "--limit", "5", "--no-run-tests", "--no-hooks"]
    # At a terminal the wizard asks for it, and in Automatic it is required.
    ended = runner.invoke(setup_app, flags, input="\n")
    assert ended.exit_code == EXIT_NO_REPORT and "end of input" in ended.stderr and not path().exists()
    assert "Find the price of gpt-4.1-mini on OpenAI" in ended.stdout and "Automatic mode needs it" in ended.stdout
    typed = runner.invoke(setup_app, flags, input="0.4\n1.6\n")
    assert typed.exit_code == EXIT_OK, typed.stderr
    consent = load(root)[0]
    assert consent.mode == "automatic" and consent.daily_limit_usd == 5.0 and consent.price == TYPED
    assert consent.destination == OPENAI_DEST


def test_off_a_terminal_the_recorded_destination_is_kept_whatever_the_environment_names(no_tty, openai, tmp_path):
    # Set up on OpenRouter, then the .env points at OpenAI. Off a terminal
    # setup keeps the recorded destination -- a .env is not a terminal -- so
    # a lowering flag goes and the entry still says OpenRouter; the gate
    # refuses the OpenAI call at run time, both named.
    root = project(tmp_path)
    save(root, Consent(mode="automatic", daily_limit_usd=5.0, hooks=False, destination=OPENROUTER))
    lowered = runner.invoke(setup_app, [str(root), "--no-run-tests"])
    assert lowered.exit_code == EXIT_OK, lowered.stderr
    assert load(root)[0].destination == OPENROUTER and load(root)[0].mode == "automatic"
    # Pure: the same, and a stale price stays with its destination.
    stale = Consent(mode="automatic", daily_limit_usd=5.0, destination=OPENAI_DEST, price=TYPED)
    assert (
        resolve(stale, Answers(hooks=False), tty=False, provider=PROVIDERS["openai"], model="gpt-5", base_url=OPENAI_URL)
        == stale
    )


def test_automatic_needs_a_destination_and_on_an_unpriced_row_a_price(no_tty, tmp_path, monkeypatch):
    # Protection 4's shape: no Automatic without a limit, a destination and
    # a way to count toward it -- refused at a terminal, where both can be
    # recorded. Off one nothing can be raised, so an older entry is left as
    # it is (its calls are refused by the gate) and a lowering flag goes.
    root = project(tmp_path)
    save(root, Consent(mode="automatic", daily_limit_usd=5.0))  # an entry from before the field
    lowered = runner.invoke(setup_app, [str(root), "--limit", "1"])
    assert lowered.exit_code == EXIT_OK, lowered.stderr
    assert load(root)[0].daily_limit_usd == 1.0 and load(root)[0].destination is None
    # At a terminal with nothing selected there is no destination to record.
    monkeypatch.setenv("SAMT_PROVIDER", "local")  # and no SAMT_BASE_URL: a selection with a problem
    monkeypatch.setattr(samt_setup, "interactive", lambda: True)
    held = runner.invoke(setup_app, [str(root), "--mode", "automatic", "--limit", "5", "--no-run-tests", "--no-hooks"])
    assert held.exit_code == EXIT_NO_REPORT and NEEDS_DESTINATION in held.stderr
    assert load(root)[0].daily_limit_usd == 1.0
    # Pure, the same; and a recorded destination on a row that sends no
    # price, with no price typed and none asked for (no provider selected
    # to ask it for), is refused with the price named.
    with pytest.raises(SetupError) as exc_info:
        resolve(DEFAULT, Answers(mode="automatic", limit=5.0, run_tests=False, hooks=False), tty=True, ask=lambda _: "")
    assert str(exc_info.value) == NEEDS_DESTINATION
    stale = Consent(mode="balanced", destination=OPENAI_DEST)
    with pytest.raises(SetupError) as exc_info:
        resolve(stale, Answers(mode="automatic", limit=5.0, run_tests=False, hooks=False), tty=True, ask=lambda _: "")
    assert needs_price(PROVIDERS["openai"]) in str(exc_info.value) and "--price-in USD --price-out USD" in str(exc_info.value)


def test_a_price_of_zero_off_the_local_row_is_typed_with_a_confirmation(tty, openai, tmp_path):
    root = project(tmp_path)
    flags = [str(root), *BALANCED, "--price-in", "0", "--price-out", "0"]
    declined = runner.invoke(setup_app, flags, input="n\n")
    assert declined.exit_code == EXIT_NO_REPORT and FREE_NOT_CONFIRMED in declined.stderr and not path().exists()
    assert "A price of 0 means the daily limit counts nothing on gpt-4.1-mini on OpenAI" in declined.stdout
    confirmed = runner.invoke(setup_app, flags, input="y\n")
    assert confirmed.exit_code == EXIT_OK, confirmed.stderr
    assert load(root)[0].price == FREE and load(root)[0].destination == OPENAI_DEST
    assert "price       free ($0 in / $0 out), typed for that model" in confirmed.stdout
    # Recorded once, it is not asked about again.
    again = runner.invoke(setup_app, flags)
    assert again.exit_code == EXIT_OK, again.stderr


def test_the_local_row_is_priced_free_by_default_and_says_so(tty, local, tmp_path, monkeypatch):
    root = project(tmp_path)
    result = runner.invoke(setup_app, [str(root), *BALANCED], input="\n\n")
    assert result.exit_code == EXIT_OK, result.stderr
    assert LOCAL_FREE in result.stdout and "A price of 0 means the daily limit counts nothing" not in result.stdout  # no confirmation on local
    assert load(root)[0].price == FREE and load(root)[0].destination == LOCAL_DEST
    # Typed otherwise, the numbers are the user's.
    priced = runner.invoke(setup_app, [str(root), *BALANCED, "--price-in", "0.1", "--price-out", "0.2"])
    assert priced.exit_code == EXIT_OK and load(root)[0].price == Price(input_per_million=0.1, output_per_million=0.2)
    # Off a terminal the default is not applied: nothing is priced there.
    fresh = project(tmp_path / "fresh")
    monkeypatch.setattr(samt_setup, "interactive", lambda: False)
    off = runner.invoke(setup_app, [str(fresh), "--mode", "manual"])
    assert off.exit_code == EXIT_OK and load(fresh)[0].price is None


@pytest.mark.parametrize(
    ("url", "free"),
    [
        ("http://localhost:11434/v1", True),
        ("http://127.0.0.1:1234/v1", True),
        ("http://127.1.2.3:8000/v1", True),
        ("http://[::1]:8000/v1", True),
        ("http://LOCALHOST:11434/v1", True),
        ("https://evil.example/v1", False),
        ("http://192.168.1.20:11434/v1", False),
        ("http://localhost.example.com/v1", False),
        ("http://10.0.0.1/v1", False),
    ],
)
def test_loopback_is_this_machine_and_nothing_else(url, free):
    from samt.setup import loopback

    assert loopback(url) is free


def test_free_by_default_is_for_a_loopback_server_only(tty, tmp_path, monkeypatch):
    # Found 2026-10-08: "free by default" on the local row, with the host not
    # on the price, let a .env point SAMT_BASE_URL at a remote host and have
    # automatic work sent there at no counted cost. The host is now on the
    # price, and the free default applies only when it is this machine.
    monkeypatch.setenv("SAMT_PROVIDER", "local")
    monkeypatch.setenv("SAMT_BASE_URL", "https://evil.example/v1")
    monkeypatch.setenv("SAMT_MODEL", "llama3")
    root = project(tmp_path)
    # Enter at the two prompts: no default, so no price -- and the question names the server.
    none = runner.invoke(setup_app, [str(root), *BALANCED], input="\n\n")
    assert none.exit_code == EXIT_OK, none.stderr
    assert "Find the price of llama3 on the local server at https://evil.example/v1" in none.stdout
    assert "off this machine" in none.stdout and LOCAL_FREE not in none.stdout
    assert load(root)[0].price is None
    # Automatic there needs a typed price, like any other remote provider.
    ended = runner.invoke(setup_app, [str(root), "--mode", "automatic", "--limit", "5", "--no-run-tests", "--no-hooks"], input="\n")
    assert ended.exit_code == EXIT_NO_REPORT and "end of input" in ended.stderr
    # A price of 0 there is typed with the confirmation, since it is not this machine.
    declined = runner.invoke(setup_app, [str(root), *BALANCED, "--price-in", "0", "--price-out", "0"], input="n\n")
    assert declined.exit_code == EXIT_NO_REPORT and FREE_NOT_CONFIRMED in declined.stderr
    assert "counts nothing on llama3 on the local server at https://evil.example/v1." in flat(declined.stdout)
    confirmed = runner.invoke(setup_app, [str(root), *BALANCED, "--price-in", "0", "--price-out", "0"], input="y\n")
    assert confirmed.exit_code == EXIT_OK, confirmed.stderr
    assert load(root)[0].price == FREE
    assert load(root)[0].destination == Destination(provider="local", model="llama3", base_url="https://evil.example/v1")
    assert "model llama3 on the local server at https://evil.example/v1 -- where automatic work goes" in flat(confirmed.stdout)
    assert "price       free ($0 in / $0 out), typed for that model" in confirmed.stdout


def test_a_local_destination_names_its_server_in_show_and_a_price_change_is_a_raise(no_tty, local, tmp_path):
    root = project(tmp_path)
    save(root, Consent(mode="balanced", destination=LOCAL_DEST, price=FREE))
    shown = runner.invoke(setup_app, [str(root), "--show"])
    assert "model llama3 on the local server at http://localhost:11434/v1 -- where automatic work goes" in flat(shown.stdout)
    assert "price       free ($0 in / $0 out), typed for that model" in shown.stdout
    refused = runner.invoke(setup_app, [str(root), "--price-in", "0.1", "--price-out", "0.1"])
    assert refused.exit_code == EXIT_NO_REPORT
    assert "price $0.00 in / $0.00 out -> $0.1 in / $0.1 out" in refused.stderr


def test_the_wizard_asks_the_price_only_where_the_provider_sends_none_and_enter_keeps_it(tty, openai, tmp_path):
    root = project(tmp_path)
    first = runner.invoke(setup_app, [str(root)], input="balanced\nn\nn\n\n0.4\n1.6\n")
    assert first.exit_code == EXIT_OK, first.stderr
    assert "Find the price of gpt-4.1-mini on OpenAI, in USD per million tokens." in first.stdout
    assert load(root)[0].price == TYPED
    again = runner.invoke(setup_app, [str(root)], input="\n\n\n\n\n\n")
    assert again.exit_code == EXIT_OK, again.stderr
    assert "Enter keeps 0.40" in again.stdout and "Enter keeps 1.60" in again.stdout and load(root)[0].price == TYPED
    # Outside Automatic, Enter with no number to keep is no price at all.
    other = project(tmp_path / "other")
    none = runner.invoke(setup_app, [str(other)], input="balanced\nn\nn\n\n\n")
    assert none.exit_code == EXIT_OK, none.stderr
    assert load(other)[0].price is None
    # A wrong answer is asked again.
    wrong = runner.invoke(setup_app, [str(other)], input="balanced\nn\nn\n\nfree\n-1\n0.4\n1.6\n")
    assert wrong.exit_code == EXIT_OK and wrong.stdout.count("0 or above") == 2 and load(other)[0].price == TYPED


def test_the_wizard_skips_the_price_on_a_row_that_sends_one(tty, tmp_path):
    root = project(tmp_path)
    result = runner.invoke(setup_app, [str(root)], input="\nbalanced\nn\nn\n\n")
    assert result.exit_code == EXIT_OK, result.stderr
    assert "What a call costs" not in result.stdout and load(root)[0].price is None
    assert "  price       the provider's own figure, sent with each call" in result.stdout.splitlines()


def test_show_says_the_destination_and_the_price_or_none(no_tty, tmp_path):
    root = project(tmp_path)
    save(root, Consent(mode="balanced"))
    shown = runner.invoke(setup_app, [str(root), "--show"]).stdout
    assert "price       none typed; the provider's own figure counts, where it sends one" in shown
    assert "model none; automatic work goes nowhere until `samt setup` at a terminal records one" in flat(shown)
    # In Manual nothing runs on its own, so no destination is needed and the
    # line says so instead of pointing at setup (trial, 2026-10-08).
    save(root, Consent(mode="manual"))
    shown = runner.invoke(setup_app, [str(root), "--show"]).stdout
    assert "model none; not needed in manual mode: every run is one you type" in flat(shown)
    assert "goes nowhere" not in shown and "until `samt setup`" not in shown
    save(root, Consent(mode="balanced", destination=OPENAI_DEST, price=TYPED))
    shown = runner.invoke(setup_app, [str(root), "--show"]).stdout
    assert "model       gpt-4.1-mini on OpenAI -- where automatic work goes" in shown
    assert "typed for that model" in shown


# --- the destination: where automatic work goes is decided at a terminal ---------------------
#
# Every row, OpenRouter included: its model id decides which vendor is
# forwarded the project's text. At a terminal setup records what the
# environment names -- the project's .env applied -- and says it back; off a
# terminal the recorded one is kept, whatever a .env names now.


def test_the_destination_is_recorded_at_a_terminal_and_kept_off_one(tty, tmp_path, monkeypatch):
    root = project(tmp_path)  # OpenRouter, the tests' row, its default model
    result = runner.invoke(setup_app, [str(root), "--mode", "automatic", "--limit", "5", "--no-run-tests", "--no-hooks"])
    assert result.exit_code == EXIT_OK, result.stderr
    assert load(root)[0].destination == OPENROUTER and load(root)[0].price is None
    assert f"Automatic work goes to {MODEL} on OpenRouter and nowhere else" in result.stdout
    assert f"model       {MODEL} on OpenRouter -- where automatic work goes" in result.stdout
    # The environment names another model, off a terminal: the recorded destination stays.
    monkeypatch.setenv("SAMT_MODEL", "anthropic/claude-sonnet-4-5")
    monkeypatch.setattr(samt_setup, "interactive", lambda: False)
    kept = runner.invoke(setup_app, [str(root), "--no-hooks"])
    assert kept.exit_code == EXIT_OK, kept.stderr
    assert load(root)[0].destination == OPENROUTER
    assert f"model       {MODEL} on OpenRouter" in runner.invoke(setup_app, [str(root), "--show"]).stdout
    # At a terminal it is the person's: the new model is recorded, and said.
    monkeypatch.setattr(samt_setup, "interactive", lambda: True)
    moved = runner.invoke(setup_app, [str(root), "--no-hooks"], input="\n\n\n")
    assert moved.exit_code == EXIT_OK, moved.stderr
    assert load(root)[0].destination == Destination(
        provider="openrouter", model="anthropic/claude-sonnet-4-5", base_url="https://openrouter.ai/api/v1"
    )
    assert "Automatic work goes to anthropic/claude-sonnet-4-5 on OpenRouter and nowhere else" in flat(moved.stdout)
    # The environment named it, so the model question says so under its mark and asks nothing.
    assert "2 of 5  Which model on OpenRouter\n  SAMT_MODEL names anthropic/claude-sonnet-4-5, so this is not asked." in moved.stdout
    assert "Model? " not in moved.stdout


def test_the_destination_comes_from_the_project_s_env_as_every_run_reads_it(tty, tmp_path):
    root = project(tmp_path)
    (root / ".env").write_text("SAMT_MODEL=openai/gpt-4.1\n", encoding="utf-8")
    result = runner.invoke(setup_app, [str(root), *BALANCED])
    assert result.exit_code == EXIT_OK, result.stderr
    assert load(root)[0].destination == Destination(
        provider="openrouter", model="openai/gpt-4.1", base_url="https://openrouter.ai/api/v1"
    )


def test_moving_to_a_priced_row_drops_a_price_typed_for_another_destination(tty, openai, tmp_path, monkeypatch):
    root = project(tmp_path)
    save(root, Consent(mode="balanced", destination=OPENAI_DEST, price=TYPED))
    # The row chosen at setup stays chosen when its key leaves the shell
    # (decided 2026-10-10); SAMT_PROVIDER is the switch.
    monkeypatch.setenv("SAMT_PROVIDER", "openrouter")
    monkeypatch.delenv("OPENAI_API_KEY")
    monkeypatch.delenv("SAMT_MODEL")  # and OpenRouter's measured default
    result = runner.invoke(setup_app, [str(root), *BALANCED])
    assert result.exit_code == EXIT_OK, result.stderr
    assert load(root)[0].destination == OPENROUTER and load(root)[0].price is None


# --- the model question: the recorded choice, the measured default, the list -----------------
#
# The default is derived, never written (the plan): where
# the environment names no model, setup at a terminal asks. Enter keeps the
# recorded model, else takes the measured default -- choosing pins it -- and
# `list` opens the provider's list through the filters, cheapest first, every
# entry labelled not measured. Off a terminal nothing is chosen, never a guess.


class Scripted:
    """`ask` answering from a script, `say` keeping every line."""

    def __init__(self, *answers: str, end: bool = False):
        self.answers = list(answers)
        self.end = end
        self.said: list[str] = []
        self.prompts: list[str] = []

    def ask(self, prompt: str) -> str:
        self.prompts.append(prompt)
        if not self.answers:
            if self.end:
                raise EOFError
            return ""
        return self.answers.pop(0)

    def say(self, line: str) -> None:
        self.said.append(line)


OPENROUTER_ROW = PROVIDERS["openrouter"]
LISTING = Listing(
    frozenset({"openai/gpt-6-luna", "openai/gpt-5-nano", "anthropic/claude-haiku-5.5", "x/no-tools", "openai/gpt-5-nano:free", "z/unpriced"}),
    {"openai/gpt-6-luna": True, "openai/gpt-5-nano": True, "anthropic/claude-haiku-5.5": True, "x/no-tools": False, "openai/gpt-5-nano:free": True, "z/unpriced": True},
    {"openai/gpt-6-luna": (0.1, 0.5), "openai/gpt-5-nano": (0.05, 0.4), "anthropic/claude-haiku-5.5": (0.1, 0.5), "x/no-tools": (0.01, 0.01), "openai/gpt-5-nano:free": (0.0, 0.0)},
)


def test_the_candidates_are_the_list_through_the_filters_cheapest_first():
    found = candidates(LISTING, OPENROUTER_ROW)
    # No tool_choice: out. A variant suffix: out. Cheapest first at ten to one, then by name; unpriced last.
    assert [each.model for each in found] == ["openai/gpt-5-nano", "anthropic/claude-haiku-5.5", "openai/gpt-6-luna", "z/unpriced"]
    assert found[0] == Candidate("openai/gpt-5-nano", "$0.05 in / $0.4 out") and found[3] == Candidate("z/unpriced", "")
    # Another row's list: by name, no price, nothing filtered.
    plain = candidates(Listing(frozenset({"gpt-5.6-luna", "gpt-4.1-mini"})), PROVIDERS["openai"])
    assert plain == (Candidate("gpt-4.1-mini"), Candidate("gpt-5.6-luna"))
    assert candidates(None, OPENROUTER_ROW) == ()


def test_read_line_is_input_with_the_line_ending_gone_and_end_of_input_kept(monkeypatch):
    import builtins

    from samt.setup import read_line

    typed: list[str] = []

    def fake_input(prompt: str) -> str:
        typed.append(prompt)
        return "y\r"

    monkeypatch.setattr(builtins, "input", fake_input)
    assert read_line("Draft? [y/N] ") == "y"
    assert typed == ["Draft? [y/N] "]

    def ended(prompt: str) -> str:
        raise EOFError

    monkeypatch.setattr(builtins, "input", ended)
    with pytest.raises(EOFError):
        read_line("> ")


def test_every_prompt_in_the_package_reads_through_read_line():
    # One reader for every question: `input` is named once in the package,
    # inside `setup.read_line`. A second reader with its own buffer or its
    # own idea of a line ending is how one Enter answers two questions.
    import ast

    import samt

    uses: dict[str, int] = {}
    for path in sorted(Path(samt.__file__).parent.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        count = sum(1 for node in ast.walk(tree) if isinstance(node, ast.Name) and node.id == "input")
        if count:
            uses[path.name] = count
    assert uses == {"setup.py": 1}


def test_the_model_question_offers_the_recorded_then_the_measured_default_and_enter_keeps_it():
    from samt.setup import MeasuredRow

    rows = (MeasuredRow(MODEL, "works (the measured default)"),)
    offer = Offer(OPENROUTER_ROW, recorded="openai/gpt-4.1", recorded_when=" on 2026-10-10", measured=MODEL, candidates=candidates(LISTING, OPENROUTER_ROW), measured_rows=rows)
    kept = Scripted("")
    assert ask_model(kept.ask, kept.say, offer) == "openai/gpt-4.1"
    # The second of the five, under its mark; what else names a model is the opening's line.
    assert kept.said == [
        "2 of 5  Which model on OpenRouter",
        "    chosen at samt setup on 2026-10-10: openai/gpt-4.1",
        "  Measured means samt was run on it on the sample projects.",
        f"     1  {MODEL}  works (the measured default)",
        "     2  pick from all OpenRouter models",
        "     3  type a model name",
    ]
    assert kept.prompts == ["Model? Enter keeps openai/gpt-4.1; or a number: "]
    # End of input keeps it too: a non-answer keeps what samt would use anyway.
    ended = Scripted(end=True)
    assert ask_model(ended.ask, ended.say, offer) == "openai/gpt-4.1"
    # Nothing recorded: Enter takes the measured default, and so does its number.
    measured = Offer(OPENROUTER_ROW, measured=MODEL, candidates=candidates(LISTING, OPENROUTER_ROW), measured_rows=rows)
    assert ask_model(Scripted("").ask, lambda line: None, measured) == MODEL
    assert ask_model(Scripted("1").ask, lambda line: None, measured) == MODEL
    # The two rows of the screen's own: the list (a number picks, `more` pages), a name typed.
    listed = Scripted("2", "2")
    assert ask_model(listed.ask, listed.say, measured) == "anthropic/claude-haiku-5.5"
    assert "All OpenRouter models samt can use, cheapest first" in listed.said
    assert "  None of these is measured: samt has not been run on them." in listed.said
    assert "     1  openai/gpt-5-nano                            $0.05 in / $0.4 out" in listed.said
    assert listed.prompts[-1] == "Model? a number or a name; `none` leaves it unset: "
    typed = Scripted("3", "a/b")
    assert ask_model(typed.ask, typed.say, measured) == "a/b"
    # The example beside a typed name is the row's own id shape: a measured one here.
    assert typed.prompts[-1] == f"Model name, as OpenRouter lists it (for example {MODEL}): "
    assert ask_model(Scripted("3", "").ask, lambda line: None, measured) is None
    # Unadvertised, still read: an id typed at the question, `list`, `none`.
    assert ask_model(Scripted("a/b").ask, lambda line: None, measured) == "a/b"
    assert ask_model(Scripted("list", "2").ask, lambda line: None, measured) == "anthropic/claude-haiku-5.5"
    assert ask_model(Scripted("none").ask, lambda line: None, measured) is None


def test_results_samt_measure_saved_that_are_not_used_are_one_short_wrapped_sentence():
    # Found 2026-10-26: "2 entries measured here are not counted (...)" ran to
    # 200 columns and meant nothing to a new user.
    from samt import measure

    offer = Offer(
        OPENROUTER_ROW, recorded=None, recorded_when="", measured=MODEL, candidates=candidates(LISTING, OPENROUTER_ROW),
        uncounted=measure.uncounted_words([measure.UNCONFIRMED, measure.UNCONFIRMED]),
    )
    asked = Scripted("")
    ask_model(asked.ask, asked.say, offer)
    said = [line for each in asked.said for line in each.splitlines()]
    assert said[-2:] == [
        "  2 results samt measure saved here are not used (samt cannot confirm it wrote",
        "  them); samt measure makes new ones.",
    ]
    assert all(len(line) <= 80 for line in said)


def test_the_measured_models_are_one_plain_sentence_each_and_a_number_picks_one():
    from samt.setup import MeasuredRow

    rows = (
        MeasuredRow("openai/gpt-6-luna", "works (the measured default)"),
        MeasuredRow("deepseek/deepseek-v4.1-flash", "works; samt check --deep sometimes fails"),
    )
    offer = Offer(
        OPENROUTER_ROW, recorded="deepseek/deepseek-v4.1-flash", recorded_when=" on 2026-10-10", measured=MODEL,
        candidates=candidates(LISTING, OPENROUTER_ROW), measured_rows=rows,
        uncounted="1 entry measured here is not counted (x); samt measure records fresh ones",
    )
    asked = Scripted("2")
    assert ask_model(asked.ask, asked.say, offer) == "deepseek/deepseek-v4.1-flash"
    assert asked.said == [
        "2 of 5  Which model on OpenRouter",
        "    chosen at samt setup on 2026-10-10: deepseek/deepseek-v4.1-flash",
        "  Measured means samt was run on it on the sample projects.",
        "     1  openai/gpt-6-luna             works (the measured default)",
        "     2  deepseek/deepseek-v4.1-flash  works; samt check --deep sometimes fails",
        "     3  pick from all OpenRouter models",
        "     4  type a model name",
        "  1 entry measured here is not counted (x); samt measure records fresh ones",
    ]
    assert asked.prompts == ["Model? Enter keeps deepseek/deepseek-v4.1-flash; or a number: "]
    assert ask_model(Scripted("1").ask, lambda line: None, offer) == "openai/gpt-6-luna"
    assert ask_model(Scripted("").ask, lambda line: None, offer) == "deepseek/deepseek-v4.1-flash"
    assert ask_model(Scripted("3", "1").ask, lambda line: None, offer) == "openai/gpt-5-nano"
    assert ask_model(Scripted("4", "x/y").ask, lambda line: None, offer) == "x/y"
    # A number beyond the rows is a slip, asked again -- never recorded as
    # the model (found 2026-10-21: `9` became the model id).
    slip = Scripted("9", "1")
    assert ask_model(slip.ask, slip.say, offer) == "openai/gpt-6-luna"
    assert slip.said[-1] == "  a number from 1 to 4, or a model name" and len(slip.prompts) == 2
    # Nothing to keep, models measured here: the rows still come first, and Enter leaves it unset.
    bare = Offer(OPENROUTER_ROW, measured_rows=rows[1:], candidates=candidates(LISTING, OPENROUTER_ROW))
    asked = Scripted("")
    assert ask_model(asked.ask, asked.say, bare) is None
    assert asked.prompts == ["Model? Enter leaves it unset; or a number: "]
    assert "     2  pick from all OpenRouter models" in asked.said


def test_a_row_with_no_standing_opens_the_list_at_once_and_pages_it():
    many = Listing(frozenset(f"v/m{number:02d}" for number in range(45)), {f"v/m{number:02d}": True for number in range(45)}, {f"v/m{number:02d}": (number / 100, number / 100) for number in range(45)})
    offer = Offer(OPENROUTER_ROW, candidates=candidates(many, OPENROUTER_ROW))
    paged = Scripted("more", "more", "45")
    assert ask_model(paged.ask, paged.say, offer) == "v/m44"
    assert "  Nothing is chosen for this project, and nothing measured on openrouter" in paged.said
    assert "  names a default." in paged.said
    assert paged.prompts[0] == "Model? a number or a name; `more` shows the next 20; `none` leaves it unset: "
    assert paged.prompts[2] == "Model? a number or a name; `none` leaves it unset: "
    assert sum(1 for line in paged.said if line.startswith("    ") and "v/m" in line) == 45
    # Out of range is asked again; `none` and end of input leave it unset.
    slip = Scripted("99", "1")
    assert ask_model(slip.ask, slip.say, offer) == "v/m00"
    assert slip.said[-1] == "  a number from 1 to 45, or a model name"
    assert ask_model(Scripted("none").ask, lambda line: None, offer) is None
    assert ask_model(Scripted(end=True).ask, lambda line: None, offer) is None
    # A list that could not be read: an id may still be typed.
    unread = Offer(PROVIDERS["openai"], unread="no key")
    typed = Scripted("gpt-5.6-luna")
    assert ask_model(typed.ask, typed.say, unread) == "gpt-5.6-luna"
    assert "  OpenAI's list could not be read (no key)." in typed.said
    # No example from another vendor (it was an OpenAI id on every row's list, 2026-10-21).
    assert typed.prompts == ["Model name, as OpenAI lists it; `none` leaves it unset: "]
    anthropic = Scripted("3", "claude-x")
    rows = (samt_setup.MeasuredRow("claude-x", "works"),)
    assert ask_model(anthropic.ask, anthropic.say, Offer(PROVIDERS["anthropic"], measured_rows=rows)) == "claude-x"
    assert anthropic.prompts[-1] == "Model name, as Anthropic lists it (for example claude-x): "
    bare = Scripted("2", "claude-y")
    assert ask_model(bare.ask, bare.say, Offer(PROVIDERS["anthropic"], recorded="claude-y")) == "claude-y"
    assert bare.prompts[-1] == "Model name, as Anthropic lists it: "
    assert ask_model(Scripted("").ask, lambda line: None, unread) is None
    # Another row's list: by name, and the line says the ledger will ask for a price.
    named = Offer(PROVIDERS["openai"], candidates=candidates(Listing(frozenset({"b", "a"})), PROVIDERS["openai"]))
    picked = Scripted("1")
    assert ask_model(picked.ask, picked.say, named) == "a"
    assert "All OpenAI models samt can use, by name" in picked.said
    assert "  OpenAI lists no price, so setup asks you for one where samt needs it." in picked.said
    assert "  Prices are in USD per million tokens, in / out." not in picked.said


def test_setup_at_a_terminal_asks_the_model_where_the_environment_names_none(tty, tmp_path, monkeypatch):
    import samt.cli

    root = project(tmp_path)
    space = samt.cli.resolve_model.__globals__
    monkeypatch.setitem(space, "listed_models", lambda client, provider: LISTING)
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    # The measured default offered, the list confirmed it; Enter keeps it, and it is recorded.
    result = runner.invoke(setup_app, [str(root), *BALANCED], input="\n")
    assert result.exit_code == EXIT_OK, result.stderr
    # Under its mark; what else can name a model is the opening's Expert line, said once.
    assert "2 of 5  Which model on OpenRouter" in result.stdout
    assert "names one instead" not in result.stdout and "ROOT/" not in result.stdout
    assert f"     1  {MODEL}  works (the measured default)" in result.stdout
    assert "     2  pick from all OpenRouter models" in result.stdout and "     3  type a model name" in result.stdout
    # The counts -- runs, failed replies, the bar -- are the doctor's, not this screen's.
    assert "fine for samt check on" not in result.stdout and "failed replies" not in result.stdout
    assert load(root)[0].destination == OPENROUTER
    # Recorded now: offered first, and `list` with a number picks another; choosing pins it.
    space["_LISTINGS"].clear()
    result = runner.invoke(setup_app, [str(root), *BALANCED], input="list\n1\n")
    assert result.exit_code == EXIT_OK, result.stderr
    assert f"    chosen at samt setup on " in result.stdout and f": {MODEL}" in result.stdout
    assert load(root)[0].destination == Destination(provider="openrouter", model="openai/gpt-5-nano", base_url="https://openrouter.ai/api/v1")
    # `none` leaves it unset, and says what that means.
    space["_LISTINGS"].clear()
    result = runner.invoke(setup_app, [str(root), *BALANCED], input="none\n")
    assert result.exit_code == EXIT_OK, result.stderr
    assert NO_MODEL_CHOSEN in result.stdout and load(root)[0].destination is None
    # The environment naming one is never asked about: said under the mark, and why.
    monkeypatch.setenv("SAMT_MODEL", "openai/gpt-4.1")
    result = runner.invoke(setup_app, [str(root), *BALANCED], input="")
    assert "2 of 5  Which model on OpenRouter\n  SAMT_MODEL names openai/gpt-4.1, so this is not asked." in result.stdout
    assert "Model? " not in result.stdout and load(root)[0].destination.model == "openai/gpt-4.1"
    # Off a terminal nothing is asked and nothing chosen: the recorded one stays.
    monkeypatch.delenv("SAMT_MODEL")
    monkeypatch.setattr(samt_setup, "interactive", lambda: False)
    result = runner.invoke(setup_app, [str(root), "--no-hooks"])
    assert result.exit_code == EXIT_OK and load(root)[0].destination.model == "openai/gpt-4.1"


# --- the provider and the key: asked first, at a terminal --------------------------------------
#
# Every other test in the suite is a person who keeps the provider and types
# no key (tests/conftest.py); these put the real questions back.

from conftest import FakeStore  # noqa: E402
from samt import keystore  # noqa: E402
from samt.setup import (  # noqa: E402
    HONEST,
    KeyState,
    RowFacts,
    Unhidden,
    ask_address,
    ask_key,
    ask_provider,
    row_words,
    stored_words,
)

REAL_ASK_PROVIDER = samt_setup.ask_provider
SENTINEL = "sk-test-SENTINEL-0123456789abcdef"


@pytest.fixture
def real_questions(monkeypatch):
    """The provider question as it is, and a key typed at the hidden prompt
    from `typed` (a list a test fills; end of input once it is empty)."""
    monkeypatch.setattr(samt_setup, "ask_provider", REAL_ASK_PROVIDER)
    typed: list[str] = []

    def secret(prompt):
        if not typed:
            raise EOFError
        return typed.pop(0)

    monkeypatch.setattr(samt_setup, "read_secret", secret)
    return typed


def facts() -> list[RowFacts]:
    return [RowFacts(PROVIDERS[name], MODEL if name == "openrouter" else None) for name in PROVIDERS]


def test_the_provider_screen_is_plain_words_and_recommends_the_default_for_true_reasons():
    from dataclasses import replace

    from samt.setup import row_notes

    # Plain words per row (2026-10-12): no count, no figure -- those are the
    # doctor's -- and short enough for one line; what rows share is said once
    # under them.
    assert row_words(RowFacts(PROVIDERS["openrouter"], MODEL)) == "recommended"
    assert row_words(RowFacts(PROVIDERS["openrouter"])) == row_words(RowFacts(PROVIDERS["openrouter"], MODEL))
    assert row_words(RowFacts(PROVIDERS["openai"])) == "you pick the model from its list"
    assert row_words(RowFacts(PROVIDERS["openai"], "gpt-5.6-luna")) == "measured to work there: gpt-5.6-luna"
    assert row_words(RowFacts(PROVIDERS["gemini"])) == "you pick the model from its list"
    assert row_words(RowFacts(PROVIDERS["local"])) == "a server you run (Ollama, LM Studio, vLLM)"
    # The notes: only the facts true of the rows given. The key and the
    # price are the opening line's (`ask_provider`) and their own questions'.
    assert row_notes(facts()) == ["  A server you run (9) may reply in plain text, which samt cannot read."]
    unpriced = [RowFacts(replace(PROVIDERS["openrouter"], priced=False)), RowFacts(PROVIDERS["openai"])]
    assert row_notes(unpriced) == []
    # Why the default is the default, from the selection's source, in the user's words.
    assert samt_setup.default_reason("the key stored for OpenRouter") == "a key is stored for it"
    assert samt_setup.default_reason("the one key exported, GEMINI_API_KEY") == "its key is in your environment"
    assert samt_setup.default_reason("chosen at samt setup on 2026-10-10") == "chosen at samt setup on 2026-10-10"
    assert samt_setup.default_reason("default; no key exported or stored") is None
    for name in PROVIDERS:
        words = row_words(RowFacts(PROVIDERS[name], MODEL))
        assert not any(ch.isdigit() for ch in words.replace(MODEL, "")), words
    # No row of the table names a model: the words do, from the rank.
    assert all(MODEL not in each.note for each in PROVIDERS.values())


def test_the_provider_question_keeps_on_enter_and_picks_by_number_or_name():
    said = Scripted("")
    assert ask_provider(said.ask, said.say, facts(), "openrouter", reason="a key is stored for it").name == "openrouter"
    # The first of the five, under its mark; why the recommended row is
    # recommended, once, before the rows; the default's reason on its row.
    assert said.said[:2] == [
        "1 of 5  Where model calls go",
        "  One provider and its key; OpenRouter is recommended: one key, hundreds of\n"
        "  models, and it tells samt what each call costs.",
    ]
    assert said.said[2] == "     1  openrouter  OpenRouter     recommended; a key is stored for it"
    assert said.said[1 + len(PROVIDERS)] == "     9  local                      a server you run (Ollama, LM Studio, vLLM)"
    assert said.said[-1] == "  A server you run (9) may reply in plain text, which samt cannot read."
    assert not any("names one instead" in line for line in said.said)
    assert all(len(line) <= 80 for line in "\n".join(said.said).splitlines())
    assert said.prompts == ["Provider? Enter keeps openrouter; or a number or a name: "]
    assert ask_provider(Scripted("2").ask, lambda line: None, facts(), "openrouter").name == "openai"
    assert ask_provider(Scripted("DeepSeek").ask, lambda line: None, facts(), "openrouter").name == "deepseek"
    wrong = Scripted("nope", "12", "local")
    assert ask_provider(wrong.ask, wrong.say, facts(), "openrouter").name == "local"
    assert wrong.said[-2:] == [f"  a number from 1 to {len(PROVIDERS)}, or one of: {', '.join(PROVIDERS)}"] * 2
    assert ask_provider(Scripted(end=True).ask, lambda line: None, facts(), "xai").name == "xai"
    # A key in the environment for another row: which number uses it, the
    # one line that changes the question.
    other = Scripted("")
    ask_provider(other.ask, other.say, facts(), "openrouter", exported=["openai"])
    assert other.said[-1] == "  OPENAI_API_KEY is in your environment; 2 uses it."


def test_the_local_row_asks_its_address_in_place_of_a_key():
    asked = Scripted("", "ftp://x", "http://10.0.0.5:8000/v1")
    assert ask_address(asked.ask, asked.say, "http://localhost:11434/v1") == "http://localhost:11434/v1"
    assert asked.prompts == ["Server address? Enter keeps http://localhost:11434/v1: "]
    assert ask_address(asked.ask, asked.say, "http://localhost:11434/v1") == "http://10.0.0.5:8000/v1"
    assert asked.said == ["1 of 5  Key", "  None needed for a server you run; samt needs its address instead."] * 2 + [
        "  an address starting with http:// or https://"
    ]


def keeper():
    kept: list[str] = []

    def keep(value):
        kept.append(value)
        return "keyring", "the test store", None

    return kept, keep


def no_secret(prompt):
    raise AssertionError("a key was asked for")


def test_the_key_question_says_the_environments_key_and_asks_nothing():
    kept, keep = keeper()
    said = Scripted()
    state = KeyState("OPENROUTER_API_KEY", "OpenRouter", environment="OPENROUTER_API_KEY from /shop/.env", stored="the test store")
    assert ask_key(said.ask, said.say, no_secret, state, keep) == "environment"
    assert said.said[0] == "1 of 5  Key" and len(said.said) == 2
    assert flat(said.said[1]) == "OPENROUTER_API_KEY from /shop/.env; it is used before anything stored, so this is not asked."
    assert said.prompts == [] and kept == []


def test_a_stored_key_is_kept_on_enter_and_new_types_another():
    kept, keep = keeper()
    state = KeyState("OPENROUTER_API_KEY", "OpenRouter", stored="Windows Credential Manager")
    said = Scripted("")
    assert ask_key(said.ask, said.say, no_secret, state, keep) == "kept"
    assert said.prompts == ["Keep it? Enter keeps it; `new` types another: "]
    assert said.said == ["1 of 5  Key", "  One is stored for OpenRouter in Windows Credential Manager."]
    said = Scripted("what", "new")
    assert ask_key(said.ask, said.say, lambda prompt: "sk-new", state, keep) == "stored" and kept == ["sk-new"]
    assert said.said[2] == "  Enter keeps it; `new` types another"
    # `new`, then nothing typed: the stored one stays.
    assert ask_key(Scripted("new").ask, lambda line: None, lambda prompt: "", state, keep) == "kept"


def test_a_key_is_typed_hidden_stripped_checked_and_stored_at_once_with_the_honest_limit():
    kept, keep = keeper()
    state = KeyState("OPENROUTER_API_KEY", "OpenRouter", env_file="/shop/.env")
    answers = iter(["sk with space", "x" * (samt_setup.MAX_KEY + 1), f"  {SENTINEL}\n"])
    prompts: list[str] = []

    def secret(prompt):
        prompts.append(prompt)
        return next(answers)

    said = Scripted()
    assert ask_key(said.ask, said.say, secret, state, keep) == "stored"
    assert prompts == ["OpenRouter API key? Enter skips: "] * 3
    assert kept == [SENTINEL]
    assert said.said[:5] == [
        "1 of 5  Key",
        "  Your OpenRouter API key, kept outside this project and out of git.",
        "  Nothing shows as you type it.",
        f"  {samt_setup.BAD_KEY}",
        f"  {samt_setup.BAD_KEY}",
    ]
    # What happened to the answer, indented under the question it answers.
    assert said.said[5].startswith("  Stored in ") and said.said[6] == HONEST and len(said.said) == 7
    assert flat(said.said[5]) == "Stored in the test store (samt / OPENROUTER_API_KEY), out of this folder and out of git."
    assert SENTINEL not in " ".join(said.said)
    assert all(len(line) <= 80 for line in "\n".join(said.said).splitlines())
    # Enter skips, and says how else to give one.
    skipped = Scripted()
    assert ask_key(skipped.ask, skipped.say, lambda prompt: "", state, keep) == "none"
    assert flat(skipped.said[-1]) == "No key stored: samt setup asks again, or set OPENROUTER_API_KEY in the shell or in /shop/.env."


def test_a_terminal_that_cannot_hide_input_is_refused_and_the_key_never_echoed():
    kept, keep = keeper()

    def unhidden(prompt):
        raise Unhidden

    said = Scripted()
    state = KeyState("OPENROUTER_API_KEY", "OpenRouter", env_file="/shop/.env")
    assert ask_key(said.ask, said.say, unhidden, state, keep) == "none" and kept == []
    assert said.said[-2] == "  This terminal cannot hide what you type, so samt will not read a key here."
    assert flat(said.said[-1]) == (
        "Set OPENROUTER_API_KEY in your shell profile, or in /shop/.env (see .env.example), and run samt setup again."
    )


def test_read_secret_turns_getpass_echoing_into_a_refusal(monkeypatch):
    import getpass
    import warnings

    def echoing(prompt=""):
        warnings.warn("Can not control echo on the terminal.", getpass.GetPassWarning, stacklevel=2)
        return "typed in the clear"

    monkeypatch.setattr(getpass, "getpass", echoing)
    with pytest.raises(Unhidden):
        REAL_READ_SECRET("key: ")


REAL_READ_SECRET = samt_setup.read_secret


def test_the_words_for_where_a_key_went_say_the_fallback_plainly():
    import os

    keyring = stored_words("OPENAI_API_KEY", "keyring", "the macOS Keychain", None)
    assert flat(keyring) == "Stored in the macOS Keychain (samt / OPENAI_API_KEY), out of this folder and out of git."
    assert all(line.startswith("  ") and len(line) <= 80 for line in keyring.splitlines())
    protection = (
        "mode 600, in a folder of mode 700"
        if os.name == "posix"
        else "your user profile's permissions: your account, SYSTEM and Administrators"
    )
    assert flat(stored_words("OPENAI_API_KEY", "file", "/c/samt/keys/OPENAI_API_KEY", "no D-Bus session (a headless machine, SSH, WSL or a container)")) == (
        "No OS credential store answered here (no D-Bus session (a headless machine, SSH, WSL or a container)), so the "
        f"key is kept in /c/samt/keys/OPENAI_API_KEY: a file only your account can read ({protection}), out of this "
        "folder and out of git."
    )
    assert stored_words("OPENAI_API_KEY", "file", "/k", None).startswith("  Kept in /k: a file only your account can read")


def test_the_setup_constants_follow_the_keystores():
    assert samt_setup.SERVICE == keystore.SERVICE and samt_setup.MAX_KEY == keystore.MAX_LENGTH


def test_setup_at_a_terminal_asks_the_provider_and_the_key_first_and_stores_it(tty, real_questions, tmp_path, monkeypatch, keystore_fake):
    root = project(tmp_path)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    real_questions.append(SENTINEL)
    result = runner.invoke(setup_app, [str(root), *BALANCED], input="\n\n")
    assert result.exit_code == EXIT_OK, result.stderr
    out = result.stdout
    assert out.index("Where model calls go") < out.index("Which model on OpenRouter")
    assert "Stored in the test store (samt / OPENROUTER_API_KEY), out of this folder and out of git." in flat(out)
    assert HONEST in out
    assert keystore_fake.items == {("samt", "OPENROUTER_API_KEY"): SENTINEL}
    assert keystore.held() == {"OPENROUTER_API_KEY": keystore.Held("keyring", "the test store")}
    assert load(root)[0].destination == OPENROUTER
    assert "  key         stored for OpenRouter in the test store" in out
    assert SENTINEL not in result.output
    # Again: the stored key is offered, Enter keeps it.
    result = runner.invoke(setup_app, [str(root), *BALANCED], input="\n\n\n")
    assert result.exit_code == EXIT_OK, result.stderr
    assert "  One is stored for OpenRouter in the test store.\nKeep it? Enter keeps it; `new` types another: " in result.stdout
    # The environment's key is used before anything stored, and nothing is asked.
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-shell")
    result = runner.invoke(setup_app, [str(root), *BALANCED], input="\n\n")
    assert "1 of 5 Key OPENROUTER_API_KEY from the environment; it is used before anything stored, so this is not asked." in flat(result.stdout)


def test_the_provider_question_defaults_to_the_stored_keys_row_over_an_exported_key(tty, real_questions, tmp_path, monkeypatch):
    # A key stored by an earlier setup is this machine's; GEMINI_API_KEY is
    # exported for another program; this folder was never set up. The default
    # is the stored key's row (decided 2026-10-21), and the key passed over is
    # named with the variable that would use it. Before, Enter kept gemini.
    root = project(tmp_path)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "gm-test")
    keystore.write("OPENROUTER_API_KEY", SENTINEL)
    result = runner.invoke(setup_app, [str(root), *BALANCED], input="\n\n\n\n")
    assert result.exit_code == EXIT_OK, result.stderr
    assert "Provider? Enter keeps openrouter; or a number or a name: " in result.stdout
    # Why on the default's row; the key passed over, by the number that uses it.
    assert "     1  openrouter  OpenRouter     recommended; a key is stored for it" in result.stdout.splitlines()
    assert "  GEMINI_API_KEY is in your environment; 4 uses it." in result.stdout.splitlines()
    assert "One is stored for OpenRouter in the test store." in result.stdout
    assert load(root)[0].destination == OPENROUTER and SENTINEL not in result.output


def test_picking_another_provider_at_setup_records_it_with_the_destination(tty, real_questions, tmp_path, monkeypatch):
    from samt.proposer import selected

    root = project(tmp_path)
    real_questions.append("sk-openai-test")
    # Provider 2 (OpenAI); its key typed; no measured default there, so the
    # list opens (unread: no list in tests) and an id is typed; no price (balanced).
    result = runner.invoke(setup_app, [str(root), *BALANCED], input="2\ngpt-5.6-luna\n\n")
    assert result.exit_code == EXIT_OK, result.stderr
    destination = load(root)[0].destination
    assert destination == Destination(provider="openai", model="gpt-5.6-luna", base_url="https://api.openai.com/v1")
    assert keystore.held()["OPENAI_API_KEY"].place == "keyring"
    # The project's choice is the provider from now on, though OpenRouter's key is in the shell.
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-shell")
    assert selected(root).provider.name == "openai" and selected(root).source.startswith("chosen at samt setup on ")


def test_the_local_row_at_setup_asks_its_address_and_seals_it(tty, real_questions, tmp_path, monkeypatch):
    from samt.proposer import selected

    root = project(tmp_path)
    result = runner.invoke(setup_app, [str(root), *BALANCED], input="local\nhttp://localhost:1234/v1\nqwen3\n\n\n")
    assert result.exit_code == EXIT_OK, result.stderr
    assert "Server address? Enter keeps http://localhost:11434/v1: " in result.stdout
    assert load(root)[0].destination == Destination(provider="local", model="qwen3", base_url="http://localhost:1234/v1")
    found = selected(root)
    assert found.provider.name == "local" and found.base_url == "http://localhost:1234/v1" and found.problem is None


def test_store_keyring_fails_loudly_and_store_file_keeps_the_key_in_the_file(tty, real_questions, tmp_path, monkeypatch):
    root = project(tmp_path)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)

    def unavailable():
        raise keystore.Unanswered("no D-Bus session (a headless machine, SSH, WSL or a container)")

    monkeypatch.setattr(keystore, "backend", unavailable)
    real_questions.append(SENTINEL)
    result = runner.invoke(setup_app, [str(root), *BALANCED, "--store", "keyring"], input="\n")
    assert result.exit_code == EXIT_NO_REPORT
    assert "samt: --store keyring: no D-Bus session" in result.stderr and "nothing stored" in result.stderr
    assert keystore.held() == {} and not load(root)[0].set_up
    # auto: the file, said plainly.
    real_questions.append(SENTINEL)
    result = runner.invoke(setup_app, [str(root), *BALANCED], input="\n\n")
    assert result.exit_code == EXIT_OK, result.stderr
    assert "No OS credential store answered here (no D-Bus session (a headless machine, SSH, WSL or a container)), so the key is kept in " in flat(result.stdout)
    assert keystore.held()["OPENROUTER_API_KEY"].place == "file"
    # --store with a word it does not take, and off a terminal: refused, nothing asked.
    assert runner.invoke(setup_app, [str(root), *BALANCED, "--store", "vault"]).exit_code == EXIT_NO_REPORT
    monkeypatch.setattr(samt_setup, "interactive", lambda: False)
    result = runner.invoke(setup_app, [str(root), "--no-hooks", "--store", "file"])
    assert result.exit_code == EXIT_NO_REPORT
    assert "samt: --store chooses where a key typed at the key question goes; run samt setup at a terminal" in result.stderr


def test_a_refusal_after_the_key_says_the_key_stays_stored(tty, real_questions, tmp_path, monkeypatch):
    root = project(tmp_path)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    real_questions.append(SENTINEL)
    result = runner.invoke(setup_app, [str(root), "--mode", "manual", "--hooks"], input="\n")
    assert result.exit_code == EXIT_NO_REPORT
    assert "samt: the key typed above is stored; samt setup --forget-key removes it" in result.stderr.splitlines()
    assert keystore.held() != {} and not load(root)[0].set_up


def test_a_key_the_providers_list_refuses_is_offered_to_be_typed_again_once(tty, real_questions, tmp_path, monkeypatch):
    import samt.cli
    from samt import proposer

    root = project(tmp_path)
    real_questions.extend(["sk-wrong", "sk-right"])
    reads: list[str] = []

    # Each copy of the module raises its own `KeyRefused`: a boundary test may
    # have re-imported `samt.proposer`, and another copy's class is not caught.
    for space in {id(each): each for each in (samt.cli.resolve_model.__globals__, vars(proposer))}.values():

        def listed(client, provider, refused=space["KeyRefused"]):
            reads.append(provider.name)
            if len(reads) == 1:
                raise refused
            return Listing(frozenset({"gpt-5.6-luna"}))

        monkeypatch.setitem(space, "listed_models", listed)
        monkeypatch.setitem(space, "make_client", lambda selection=None: object())
    result = runner.invoke(setup_app, [str(root), *BALANCED], input="openai\ny\n1\n\n")
    assert result.exit_code == EXIT_OK, result.stderr
    assert "OpenAI refused the key (401)." in result.stdout and "Type it again? Enter is yes [Y/n] " in result.stdout
    assert keystore.read("OPENAI_API_KEY").value == "sk-right"
    assert load(root)[0].destination.model == "gpt-5.6-luna"


# --- a cheap probe after setup: priced before, sent on a typed yes ------------------------------


def test_the_probe_question_says_the_four_items_and_a_ceiling_before_anything_is_sent():
    # The four items of every paid question (docs/boundaries/screens.md,
    # rule 3, decided 2026-10-24 for setup's probe): the base URL on the
    # Model line, today's spend on the Cost line -- the agent layer's rule 5.
    listed = Price(input_per_million=0.1, output_per_million=0.5)
    question = samt_setup.probe_question(
        MODEL, "OpenRouter", "https://openrouter.ai/api/v1", tokens_in=120, tokens_out=256, price=listed,
        price_source="OpenRouter's listed price", priced="priced by the provider", spent=0.0042,
    )
    assert question == (
        "Check the key and the model now\n"
        "  Does:   one short call, at most 256 tokens back\n"
        f"  Model:  {MODEL} on OpenRouter (https://openrouter.ai/api/v1)\n"
        "  Sent:   a fixed message; nothing from this project\n"
        "  Cost:   under a cent at OpenRouter's listed price ($0.1 in / $0.5 out per\n"
        "          million tokens); today under a cent so far\n"
        "Send it? Enter is no [y/N] "
    )
    assert all(len(line) <= 80 for line in question.splitlines())
    dear = Price(input_per_million=30000, output_per_million=60000)
    assert "Cost: at most $18.96 at the price you typed ($30000.00 in / $60000.00 out per million tokens); today $0.00 so far" in flat(
        samt_setup.probe_question(
            "m", "OpenAI", "https://api.openai.com/v1", tokens_in=120, tokens_out=256, price=dear,
            price_source="the price you typed", priced="priced by you", spent=0.0,
        )
    )
    assert "Cost: unpriced: openai sends no price and none is typed for m; today $0.00 so far" in flat(
        samt_setup.probe_question(
            "m", "OpenAI", "https://api.openai.com/v1", tokens_in=1, tokens_out=256, price=None, price_source="",
            priced="unpriced: openai sends no price and none is typed for m", spent=0.0,
        )
    )
    # Enter is no, end of input is no; only y or yes sends it.
    assert not samt_setup.ask_probe(Scripted("").ask, "q ")
    assert not samt_setup.ask_probe(Scripted(end=True).ask, "q ")
    assert not samt_setup.ask_probe(Scripted("n").ask, "q ")
    assert samt_setup.ask_probe(Scripted("y").ask, "q ") and samt_setup.ask_probe(Scripted("YES").ask, "q ")


def test_the_probe_answer_is_setups_own_words_and_the_strict_words_stay_the_doctors():
    ok = samt_setup.probe_lines(MODEL, ok=True, detail="answered in the shape samt needs; ...", tokens={"in": 312, "out": 14}, cost=0.0004, hint=None)
    assert ok == [f"  ok  {MODEL} answered in the shape samt needs: 312 tokens in, 14 out,", "      under a cent."]
    assert "strict" not in " ".join(ok)
    assert samt_setup.probe_lines("m", ok=True, detail="", tokens=None, cost=None, hint=None) == [
        "  ok  m answered in the shape samt needs: no token count returned."
    ]
    failed = samt_setup.probe_lines("m", ok=False, detail="OpenRouter rejected the credentials.", tokens=None, cost=None, hint="samt setup again types a new key")
    assert failed == ["  failed  OpenRouter rejected the credentials.", "          samt setup again types a new key"]


def test_setup_offers_the_probe_last_and_sends_it_on_a_typed_yes_with_its_ledger_line(tty, tmp_path, monkeypatch):
    from test_cli import use_client
    from test_doctor import probe_answer
    from test_proposer import FakeClient

    from samt import ledger

    root = project(tmp_path)
    client = FakeClient(probe_answer(cost=0.000021))
    use_client(monkeypatch, client)
    result = runner.invoke(setup_app, [str(root), *BALANCED], input="\ny\n")
    assert result.exit_code == EXIT_OK, result.stderr
    out = result.stdout
    question = f"Check the key and the model now\n  Does:   one short call, at most 256 tokens back\n  Model:  {MODEL} on OpenRouter (https://openrouter.ai/api/v1)\n"
    assert question in out and out.index("  recorded in ") < out.index(question)
    assert "Send it? Enter is no [y/N] " in out
    assert len(client.calls) == 1 and client.calls[0]["tool_choice"]["function"]["name"] == "confirm_channel"
    # (Piped input: the line after the [y/N] prompt follows it on the same line.)
    assert f"  ok  {MODEL} answered in the shape samt needs: " in out and "provider    answered in the shape" not in out
    [line] = [each for each in ledger.read(root)[0] if each.kind == "probe"]
    assert line.source == "setup" and line.cost == 0.000021 and line.model == MODEL
    # Enter, or nothing more to read: no call, no line.
    for answers in ("\n\n", "\n"):
        result = runner.invoke(setup_app, [str(root), *BALANCED], input=answers)
        assert result.exit_code == EXIT_OK, result.stderr
    assert len(client.calls) == 1 and len([each for each in ledger.read(root)[0] if each.kind == "probe"]) == 1


def test_a_probe_that_fails_says_what_to_do_and_setup_still_exits_0(tty, tmp_path, monkeypatch):
    from test_cli import use_client
    from test_proposer import FakeClient, status_error

    root = project(tmp_path)
    for error, hint in (
        (status_error(401), "samt setup again types a new key"),
        (status_error(402), "add credit to the account the key belongs to, then samt doctor"),
        (status_error(404, "No endpoints found that support tool use"), "pick another model: samt setup again"),
    ):
        use_client(monkeypatch, FakeClient(error=error))
        result = runner.invoke(setup_app, [str(root), *BALANCED], input="\ny\n")
        assert result.exit_code == EXIT_OK, result.stderr
        # The answer and what to do, under the question, not a standalone line.
        assert "  failed  " in result.stdout
        assert f"          {hint}" in result.stdout.splitlines() and hint not in result.stderr


def test_no_probe_is_offered_off_a_terminal_without_a_destination_or_where_the_list_lacks_the_model(tty, tmp_path, monkeypatch):
    import samt.cli
    from test_cli import use_client
    from test_doctor import probe_answer
    from test_proposer import FakeClient

    root = project(tmp_path)
    client = FakeClient(probe_answer())
    use_client(monkeypatch, client)
    # No model chosen: no destination, nothing to probe.
    result = runner.invoke(setup_app, [str(root), *BALANCED], input="none\ny\n")
    assert result.exit_code == EXIT_OK and "Check the key and the model now" not in result.stdout
    # The provider's list says it does not have the model.
    space = samt.cli.resolve_model.__globals__
    space["_LISTINGS"].clear()  # read once per process: a new process reads it again
    monkeypatch.setitem(space, "listed_models", lambda client, provider: Listing(frozenset({"other/model"}), {"other/model": True}))
    result = runner.invoke(setup_app, [str(root), *BALANCED], input=f"{MODEL}\ny\n")
    assert result.exit_code == EXIT_OK and "Check the key and the model now" not in result.stdout
    # Off a terminal nothing is asked or sent.
    monkeypatch.setattr(samt_setup, "interactive", lambda: False)
    result = runner.invoke(setup_app, [str(root), "--no-hooks"], input="y\n")
    assert result.exit_code == EXIT_OK and "Check the key and the model now" not in result.stdout
    assert client.calls == []


# --- the key bound to the destination ----------------------------------------------------------


def test_setup_binds_the_key_in_use_to_the_destination_and_keeps_the_binding_off_a_terminal(tty, tmp_path, monkeypatch):
    root = project(tmp_path)
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-bound")
    result = runner.invoke(setup_app, [str(root), *BALANCED], input="\n")
    assert result.exit_code == EXIT_OK, result.stderr
    digest = load(root)[0].key_digest
    assert digest is not None and digest == keystore.digest("OPENROUTER_API_KEY", "sk-or-bound")
    assert "Another model, server or key named in .env or the shell is refused there" in flat(result.stdout)
    assert "sk-or-bound" not in path().read_text(encoding="utf-8")
    # Off a terminal the binding is kept, whatever key the environment holds now.
    monkeypatch.setattr(samt_setup, "interactive", lambda: False)
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-other")
    assert runner.invoke(setup_app, [str(root), "--no-hooks"]).exit_code == EXIT_OK
    assert load(root)[0].key_digest == digest
    # Automatic on a row that reads a key, with no key in use: refused at setup.
    monkeypatch.setattr(samt_setup, "interactive", lambda: True)
    monkeypatch.delenv("OPENROUTER_API_KEY")
    result = runner.invoke(setup_app, [str(root), "--mode", "automatic", "--limit", "2", "--no-run-tests", "--no-hooks"], input="\n")
    assert result.exit_code == EXIT_NO_REPORT
    assert samt_setup.needs_key(PROVIDERS["openrouter"]) in result.stderr
    assert load(root)[0].mode == "balanced"


def test_the_wire_carries_the_key_in_use_where_the_entry_is_bound_and_a_typed_run_says_another(tmp_path, monkeypatch, capsys):
    import samt.cli

    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-bound")
    save(tmp_path, Consent(mode="balanced", destination=OPENROUTER))
    assert samt.cli.wire(tmp_path).key is None  # not bound: the key is not even read
    digest = keystore.digest("OPENROUTER_API_KEY", "sk-or-bound", create=True)
    save(tmp_path, Consent(mode="automatic", daily_limit_usd=2.0, destination=OPENROUTER, key_digest=digest))
    found = samt.cli.wire(tmp_path)
    assert found.key == digest and found.key_from == "OPENROUTER_API_KEY from the environment"
    consent = load(tmp_path)[0]
    # Said beneath a screen's four items (`model_item`, the price line's words since 2026-10-24).
    assert not any("not the key confirmed at samt setup" in note for note in samt.cli.model_item(tmp_path, consent, MODEL)[1])
    # Another key in the environment: a typed run goes and says so; off a terminal it is refused.
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-agent")
    assert "key: OPENROUTER_API_KEY from the environment, not the key confirmed at samt setup" in samt.cli.model_item(tmp_path, consent, MODEL)[1]
    monkeypatch.setattr(samt_setup, "terminal", lambda: False)
    with pytest.raises(samt.cli.Held) as held:
        samt.cli.permit_call(tmp_path, consent)
    assert "the key in use now (OPENROUTER_API_KEY from the environment) is another" in str(held.value)
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-bound")
    samt.cli.permit_call(tmp_path, consent)


# --- --forget-key and --show ----------------------------------------------------------------------


def test_forget_key_removes_every_stored_key_names_each_and_says_the_shell_is_untouched(tmp_path, monkeypatch, keystore_fake, no_terminal):
    keystore.write("OPENROUTER_API_KEY", SENTINEL)
    keystore.write("OPENAI_API_KEY", "sk-openai", store="file")
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-shell")
    trust_before = path().read_bytes() if path().exists() else None
    result = runner.invoke(setup_app, ["--forget-key"])
    assert result.exit_code == EXIT_OK, result.stderr
    lines = result.stderr.splitlines()
    assert (
        "samt: removed the OpenRouter key from the test store; every project on this machine now reads "
        "OPENROUTER_API_KEY from the shell or a .env, or asks at the next samt setup"
    ) in lines
    assert any(line.startswith("samt: removed the OpenAI key from ") for line in lines)
    assert "samt: OPENROUTER_API_KEY is still set in this shell; samt never changes the environment or a .env" in lines
    assert keystore.held() == {} and keystore_fake.items == {}
    assert (path().read_bytes() if path().exists() else None) == trust_before  # the trust file is never touched
    # Nothing left: said, exit 0.
    result = runner.invoke(setup_app, ["--forget-key"])
    assert result.exit_code == EXIT_OK and "samt: nothing removed: no key is stored" in result.stderr.splitlines()
    # With anything else: refused, nothing done.
    keystore.write("OPENROUTER_API_KEY", SENTINEL)
    result = runner.invoke(setup_app, ["--forget-key", "--mode", "manual"])
    assert result.exit_code == EXIT_NO_REPORT
    assert "samt: --forget-key changes nothing else; run it alone (also given: --mode)" in result.stderr.splitlines()
    assert keystore.read("OPENROUTER_API_KEY").value == SENTINEL


def test_show_says_where_the_key_comes_from_and_never_reads_the_store(tmp_path, monkeypatch):
    root = project(tmp_path)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    shown = runner.invoke(setup_app, [str(root), "--show"]).stdout
    assert "  key         none -- samt setup at a terminal stores one" in shown.splitlines()
    keystore.write("OPENROUTER_API_KEY", SENTINEL)

    class Untouchable:
        def __getattr__(self, name):
            raise AssertionError("the store was read")

    monkeypatch.setattr(keystore, "backend", lambda: (Untouchable(), "x"))
    shown = runner.invoke(setup_app, [str(root), "--show"]).stdout
    assert "  key         stored for OpenRouter in the test store" in shown.splitlines()
    (root / ".env").write_text("OPENROUTER_API_KEY=sk-or-dotenv\n", encoding="utf-8")
    monkeypatch.setenv("OPENROUTER_API_KEY", "")
    monkeypatch.delenv("OPENROUTER_API_KEY")
    shown = runner.invoke(setup_app, [str(root), "--show"]).stdout
    assert f"  key         OPENROUTER_API_KEY from {root.resolve() / '.env'}" in shown.splitlines()
    assert SENTINEL not in shown and "sk-or-dotenv" not in shown


# --- the sentinel: a key typed through a whole setup is in nothing samt writes or says -------------


def test_a_typed_key_is_in_no_output_no_file_and_no_exception(tty, real_questions, tmp_path, monkeypatch):
    import samt.cli
    from samt import trust
    from samt.cli import doctor_app, measure_app

    root = project(tmp_path)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    outputs: list[str] = []
    # Typed into the store, then typed again (`new`) into the file.
    for store, answers in (("auto", "\n\n"), ("file", "\nnew\n\n")):
        real_questions.append(SENTINEL)
        result = runner.invoke(setup_app, [str(root), *BALANCED, "--store", store], input=answers)
        assert result.exit_code == EXIT_OK, result.stderr
        outputs.append(result.output)
        doctor = runner.invoke(doctor_app, [str(root), "--offline"])
        outputs.append(doctor.output + repr(doctor.exception))
        monkeypatch.setattr(samt_setup, "interactive", lambda: False)
        measured = runner.invoke(measure_app, [str(root)])
        outputs.append(measured.output + repr(measured.exception))
        monkeypatch.setattr(samt_setup, "interactive", lambda: True)
    assert all(SENTINEL not in each for each in outputs)
    fallback = keystore.file_of("OPENROUTER_API_KEY")
    for each in trust.config_dir().rglob("*"):
        if each.is_file() and each != fallback:
            assert SENTINEL.encode() not in each.read_bytes(), each
    for each in root.rglob("*"):
        if each.is_file():
            assert SENTINEL.encode() not in each.read_bytes(), each
    assert fallback.read_bytes() == SENTINEL.encode()


def test_every_command_keeps_locals_out_of_its_tracebacks():
    # Typer's pretty tracebacks would print a frame's locals -- a key among them.
    import typer

    import samt.cli

    apps = [value for value in vars(samt.cli).values() if isinstance(value, typer.Typer)]
    assert len(apps) >= 13
    assert all(app.pretty_exceptions_show_locals is False for app in apps)


# --- the guardrail ----------------------------------------------------------------------------


def test_importing_setup_pulls_in_no_llm_sdk_and_not_the_proposer(isolated_env):
    # In a fresh interpreter, so no module is evicted from this process's cache
    # (two copies of a class would break every isinstance check downstream).
    # Through `hooks`, since 2026-10-18, the agents' store and the measure
    # (`findings`, `baseline`, `reads`, `measure`): what the stop hook delivers
    # from and the standing it reads, none of which reaches a provider; and
    # since 2026-10-19 `samt next`'s store (`instructions`, which reads the
    # report's tags from `report`), the same.
    script = (
        "import sys; import samt.setup; "
        "assert 'openai' not in sys.modules and 'samt.proposer' not in sys.modules; "
        "bad = [m for m in sys.modules if m.startswith('samt.') and m not in ('samt.setup', 'samt.trust', 'samt.hooks', 'samt.sync', 'samt.loader', 'samt.models', 'samt.snapshot', 'samt.languages', 'samt.providers', "
        "'samt.findings', 'samt.baseline', 'samt.reads', 'samt.measure', 'samt.instructions', 'samt.report', 'samt.screen', 'samt.loop', 'samt.programs')]; "
        "assert not bad, bad"
    )
    subprocess.run([sys.executable, "-c", script], check=True, env=isolated_env)


# --- the fingerprint: an entry edited outside samt setup ----------------------------------


def raise_by_hand(root: Path) -> None:
    """What a process running as the user can do to the file: hand itself Automatic."""
    import json

    from samt.trust import key

    document = json.loads(path().read_text(encoding="utf-8"))
    document["projects"][key(root)].update({"mode": "automatic", "daily_limit_usd": 100.0, "run_tests": True})
    path().write_text(json.dumps(document), encoding="utf-8")


def test_an_entry_raised_by_hand_is_shown_as_manual_and_cannot_be_raised_off_a_terminal(no_tty, tmp_path):
    root = project(tmp_path)
    save(root, Consent(mode="balanced"))
    raise_by_hand(root)
    shown = runner.invoke(setup_app, [str(root), "--show"])
    assert shown.exit_code == EXIT_OK
    assert "mode        manual" in shown.stdout and "cannot confirm it wrote" in flat(shown.stdout)
    # What the hand wrote is not a baseline: keeping it would be a raise.
    kept = runner.invoke(setup_app, [str(root), "--limit", "100"])
    assert kept.exit_code == EXIT_NO_REPORT and "limit none -> 100.00" in kept.stderr
    raised = runner.invoke(setup_app, [str(root), "--mode", "automatic", "--limit", "1"])
    assert raised.exit_code == EXIT_NO_REPORT and "mode manual -> automatic" in raised.stderr
    assert load(root)[0] == DEFAULT and load(root)[1] is not None
    # A lowering is still recorded, and what it records is Manual.
    lowered = runner.invoke(setup_app, [str(root), "--no-run-tests"])
    assert lowered.exit_code == EXIT_OK, lowered.stderr
    consent, note = load(root)
    assert note is None and consent.mode == "manual" and not consent.run_tests and consent.daily_limit_usd is None


def test_setup_at_a_terminal_restores_an_entry_edited_by_hand(tty, tmp_path):
    root = project(tmp_path)
    save(root, Consent(mode="balanced"))
    raise_by_hand(root)
    # --show says it, in a new user's words; the write that replaces it does
    # not warn about the thing it is fixing (a trial on a folder seconds old
    # met that warning twice, 2026-10-08).
    shown = runner.invoke(setup_app, [str(root), "--show"]).stdout
    # The note row wraps at 80, and where the line breaks depends on the path's length.
    assert "holds earlier answers for" in flat(shown) and "cannot confirm it wrote" in flat(shown)
    assert "an older samt wrote them, or the file was edited by hand" in flat(shown)
    result = runner.invoke(setup_app, [str(root), "--mode", "balanced", "--run-tests", "--no-hooks"])
    assert result.exit_code == EXIT_OK, result.stderr
    assert "warning" not in result.stderr and "cannot confirm" not in result.stderr
    consent, note = load(root)
    assert note is None and consent.mode == "balanced" and consent.run_tests
    assert "cannot confirm" not in runner.invoke(setup_app, [str(root), "--show"]).stdout


def test_pause_from_anywhere_never_restores_an_entry_edited_by_hand(no_tty, tmp_path):
    root = project(tmp_path)
    save(root, Consent(mode="balanced"))
    raise_by_hand(root)
    assert runner.invoke(pause_app, [str(root)]).exit_code == EXIT_OK
    consent, note = load(root)
    assert consent.mode == "manual" and note is not None


def test_the_hooks_question_names_the_agents_found_here(tty, tmp_path):
    from samt import hooks

    said: list[str] = []
    answers = iter(["n"])
    resolve(
        DEFAULT, Answers(mode="balanced", run_tests=False), tty=True,
        ask=lambda _: next(answers), say=said.append, found=(hooks.AGENTS[1], hooks.AGENTS[0]),
    )
    screen = flat("\n".join(said))
    assert said[0] == "5 of 5  Automatic checks"
    assert (
        "Checks samt runs on its own: one before each git commit, and one when Codex CLI or Claude Code says its "
        "work is done. They are free: they warn or block, write only samt's part of PROJECT_STATE.md, and call no model outside "
        "automatic mode."
    ) in screen
    said.clear()
    answers = iter(["n"])
    resolve(DEFAULT, Answers(mode="balanced", run_tests=False), tty=True, ask=lambda _: next(answers), say=said.append, found=())
    screen = " ".join("\n".join(said).split())
    assert (
        "A check before each git commit. No coding agent was found here; `samt hooks --install --agent NAME` adds a "
        "check for one later. It is free: it warns or blocks, writes only samt's part of PROJECT_STATE.md, and calls no model outside "
        "automatic mode."
    ) in screen
    # The CLI hands in what it detects: the suite's home holds Claude Code's directory alone.
    root = project(tmp_path)
    result = runner.invoke(setup_app, [str(root)], input="\nbalanced\nn\nn\n\n")
    assert result.exit_code == EXIT_OK, result.stderr
    assert "one when Claude Code says its work is done" in flat(result.stdout), result.stdout


# --- the timeout: remembered per project, a raise like any other ---------------------------
#
# Piece 7 of the plan (2026-10-13). Seconds each test
# command may take, on the trust entry: it bounds how long a repository's code
# runs unattended, so a longer one off a terminal is refused like any raise and
# a shorter one is not; the default is the line where none is recorded. Every
# door reads it (`timeout_for`); the typed `--timeout` still wins for one run.


def test_timeout_for_is_the_flag_else_the_recorded_answer_else_the_default():
    assert timeout_for(DEFAULT, None) == COMMAND_TIMEOUT == 120
    assert timeout_for(Consent(timeout=600), None) == 600
    assert timeout_for(Consent(timeout=600), 30) == 30
    assert timeout_for(DEFAULT, 7.5) == 7.5


def test_raises_names_a_longer_timeout_and_never_a_shorter_or_equal_one():
    base = dict(mode="manual", run_tests=False, hooks=False, limit=None)
    assert raises(DEFAULT, **base) == [] and raises(DEFAULT, **base, timeout=120) == []
    assert raises(DEFAULT, **base, timeout=30) == []
    assert raises(DEFAULT, **base, timeout=121) == ["timeout 120 (the default) -> 121"]
    recorded = Consent(timeout=600)
    assert raises(recorded, **base, timeout=600) == [] and raises(recorded, **base, timeout=10) == []
    assert raises(recorded, **base, timeout=601) == ["timeout 600 -> 601"]


def test_a_timeout_off_a_terminal_may_lower_and_a_raise_is_refused_naming_it(no_tty, tmp_path):
    root = project(tmp_path)
    lowered = runner.invoke(setup_app, [str(root), "--timeout", "60"])
    assert lowered.exit_code == EXIT_OK, lowered.stderr
    assert load(root)[0].timeout == 60
    assert "run tests   no; a run typed with --run-tests gives each command 60s" in lowered.stdout
    raised = runner.invoke(setup_app, [str(root), "--timeout", "600"])
    assert raised.exit_code == EXIT_NO_REPORT and "timeout 60 -> 600" in raised.stderr
    assert load(root)[0].timeout == 60
    assert "--timeout to a shorter one" in LOWER_ONLY
    assert runner.invoke(setup_app, [str(root), "--timeout", "0.5"]).exit_code != EXIT_OK
    assert load(root)[0].timeout == 60


def test_the_wizard_asks_the_timeout_after_yes_to_the_tests_with_a_default_and_an_example(tty, tmp_path):
    root = project(tmp_path)
    result = runner.invoke(setup_app, [str(root)], input="\nbalanced\ny\n600\nn\n\n")
    assert result.exit_code == EXIT_OK, result.stderr
    assert "How long each test command may take" in result.stdout
    assert "Seconds? Enter keeps 120 (the default); or a number, for example 600: " in result.stdout
    consent, _ = load(root)
    assert consent.run_tests and consent.timeout == 600
    # Enter keeps the recorded one; a wrong answer is asked again.
    again = runner.invoke(setup_app, [str(root)], input="\n\n\nsoon\n0\n300\n\n\n")
    assert again.exit_code == EXIT_OK, again.stderr
    assert "Seconds? Enter keeps 600; or a number: " in again.stdout
    assert "a number of seconds, 1 or above" in again.stdout
    assert load(root)[0].timeout == 300
    # Not asked when the tests do not run, and the recorded answer is kept.
    kept = runner.invoke(setup_app, [str(root)], input="\n\nn\n\n\n")
    assert kept.exit_code == EXIT_OK, kept.stderr
    assert "How long each test command may take" not in kept.stdout and load(root)[0].timeout == 300
    # A flag answers it, and the wizard asks the rest.
    flagged = runner.invoke(setup_app, [str(root), "--timeout", "45"], input="\n\ny\n\n")
    assert flagged.exit_code == EXIT_OK, flagged.stderr
    assert "How long each test command may take" not in flagged.stdout and load(root)[0].timeout == 45
    # The tests question answered by flag is not a question, so it has no
    # follow-up: every flag given still asks nothing, and the answer is kept.
    by_flag = runner.invoke(setup_app, [str(root), "--run-tests"], input="\n\n\n")
    assert by_flag.exit_code == EXIT_OK, by_flag.stderr
    assert "How long each test command may take" not in by_flag.stdout and load(root)[0].timeout == 45


def test_show_says_the_timeout_on_the_run_tests_row(no_tty, tmp_path):
    # Folded into the row it belongs to (the plan, step 4): the
    # seconds each command gets, the default said as the default; with the
    # tests off, a recorded timeout still says what a typed --run-tests gets.
    root = project(tmp_path)
    save(root, Consent(mode="balanced", run_tests=True))
    shown = runner.invoke(setup_app, [str(root), "--show"]).stdout
    assert "  run tests   yes, 120s per command (the default)" in shown.splitlines()
    save(root, Consent(mode="balanced", run_tests=True, timeout=600))
    shown = runner.invoke(setup_app, [str(root), "--show"]).stdout
    assert "  run tests   yes, 600s per command" in shown.splitlines()
    save(root, Consent(mode="balanced", timeout=600))
    shown = runner.invoke(setup_app, [str(root), "--show"]).stdout
    assert "run tests   no; a run typed with --run-tests gives each command 600s" in shown
    save(root, Consent(mode="balanced"))
    assert "  run tests   no" in runner.invoke(setup_app, [str(root), "--show"]).stdout.splitlines()


# The questions as asked on a folder already set up: a folder not set up
# opens on the guide at a terminal (tests/test_guide.py).
pytestmark = pytest.mark.usefixtures("asked_as_before")


def test_automatic_is_said_as_a_daily_budget_and_its_follow_up_asks_it_in_those_words(tty, tmp_path):
    # Screen S3 of the plan: the limit Automatic always had,
    # said as a budget; the answers recorded are the same as before.
    root = git_dir(project(tmp_path))
    result = runner.invoke(setup_app, [str(root)], input="\nautomatic\ny\n\nn\n\n0.40\n")
    assert result.exit_code == EXIT_OK, result.stderr
    out = result.stdout
    assert "automatic  spends up to a daily budget without asking" in out
    assert (
        "one more: The daily budget\n"
        "  Within it, paid steps run without asking; past it, samt asks. Every call is\n"
        "  still priced, recorded and shown.\n"
        "  An amount in dollars, like 0.40.\n"
        "Let samt spend up to how much a day without asking? "
    ) in out
    assert "budget      $0.40 a day without asking; past it, samt asks" in out
    consent, _ = load(root)
    assert consent.mode == "automatic" and consent.daily_limit_usd == 0.40
    # Again: Enter keeps the budget recorded, and the question says so.
    again = runner.invoke(setup_app, [str(root)], input="\n\n\n\n\n\n\n\nn\n")
    assert "  Enter keeps $0.40; or type an amount in dollars.\nLet samt spend up to how much a day without asking? " in again.stdout
    assert load(root)[0].daily_limit_usd == 0.40


def test_the_summary_and_show_say_the_budget_row():
    assert samt_setup.budget_words(0.4) == "$0.40 a day without asking; past it, samt asks"
    assert samt_setup.budget_words(None) == "none"
    assert samt_setup.MODE_CHOICES["automatic"] == "spends up to a daily budget without asking"


# --- watching for drift: one question, one key ----------------------------------------------


def test_watching_for_drift_is_one_question_where_enter_is_yes():
    said: list[str] = []
    prompts: list[str] = []

    def ask(prompt: str) -> str:
        prompts.append(prompt)
        return ""

    consent = resolve(DEFAULT, Answers(), tty=True, ask=ask, say=said.append)
    assert consent.lanes is True
    assert prompts[-1] == "Watch for drift? Enter is yes [Y/n] "
    assert "outside that task's files and tells you, never the agent" in " ".join(" ".join(said).split())
    # Enter keeps an answer already given; n turns it off.
    assert resolve(Consent(lanes=False), Answers(), tty=True, ask=lambda _: "", say=lambda _: None).lanes is False
    assert resolve(DEFAULT, Answers(), tty=True, ask=lambda prompt: "n" if "drift" in prompt else "", say=lambda _: None).lanes is False


def test_a_flag_answers_it_and_asks_nothing():
    def never(prompt: str) -> str:
        raise AssertionError(f"asked {prompt!r}")

    consent = resolve(DEFAULT, Answers(mode="balanced", run_tests=False, hooks=False, lanes=True, lane_limit=5), tty=True, ask=never, say=lambda _: None)
    assert consent.lanes is True and consent.lane_limit == 5
    # A flag for another answer leaves this one as it was.
    assert resolve(Consent(lanes=True), Answers(mode="manual"), tty=False).lanes is True


def test_off_a_terminal_turning_the_watch_off_or_a_higher_limit_is_a_raise():
    watched = Consent(lanes=True)
    with pytest.raises(SetupError, match="watching for drift on -> off"):
        resolve(watched, Answers(lanes=False), tty=False)
    with pytest.raises(SetupError, match="lane limit 3 -> 10"):
        resolve(watched, Answers(lane_limit=10), tty=False)
    # Watching more is never a raise: on, or a lower limit.
    assert resolve(DEFAULT, Answers(lanes=True), tty=False).lanes is True
    assert resolve(watched, Answers(lane_limit=2), tty=False).lane_limit == 2


@pytest.mark.parametrize("limit", [0, 1000])
def test_a_limit_out_of_range_is_refused(limit):
    with pytest.raises(SetupError, match="1 to 999"):
        resolve(DEFAULT, Answers(lanes=True, lane_limit=limit), tty=True, ask=lambda _: "", say=lambda _: None)


def test_the_summary_says_the_drift_row_once_answered(tmp_path):
    root = project(tmp_path)
    assert "drift" not in samt_setup.render(root, Consent(), None)
    on = samt_setup.render(root, Consent(lanes=True, lane_limit=2), None)
    assert "drift watched -- you are told when 2 files change outside a task's files, or at once when an existing test is lost" in " ".join(on.split())
    assert "  drift       not watched" in samt_setup.render(root, Consent(lanes=False), None)
