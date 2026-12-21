"""`.env` reading: the shell wins, the name list is closed, values never escape.

Every test here writes a `.env` into a `tmp_path` and points the reader at it.
The autouse fixture below restores the two real variables afterwards, because
`env.apply` writes to `os.environ` directly — monkeypatch cannot undo a
mutation it did not make.
"""

import json
import os
from pathlib import Path

import pytest
from test_cli import GOOD_CLAIM, runner, use_client
from test_proposer import FakeClient, proposal, sample_project, tool_call

from samt import env
from samt.cli import app
from samt.env import ALLOWED, ENV_FILE, apply, parse

KEY = "OPENROUTER_API_KEY"
MODEL = "SAMT_MODEL"

SECRET = "sk-or-v1-FROM-THE-DOTENV"


@pytest.fixture(autouse=True)
def _restore_environment():
    """Put the developer's own environment back, whatever a test set."""
    saved = {name: os.environ.get(name) for name in ALLOWED}
    try:
        yield
    finally:
        for name, value in saved.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value


def write_env(root: Path, text: str) -> Path:
    path = root / ENV_FILE
    path.write_text(text, encoding="utf-8")
    return path


# --- the shell wins -----------------------------------------------------------


def test_a_value_is_applied_when_the_environment_lacks_the_name(tmp_path: Path):
    os.environ.pop(KEY, None)
    write_env(tmp_path, f"{KEY}={SECRET}\n")
    applied, problem = apply(tmp_path)
    assert applied == [KEY]
    assert problem is None
    assert os.environ[KEY] == SECRET


def test_an_exported_variable_is_never_overwritten(tmp_path: Path):
    os.environ[KEY] = "sk-or-v1-FROM-THE-SHELL"
    write_env(tmp_path, f"{KEY}={SECRET}\n")
    applied, _ = apply(tmp_path)
    assert applied == []
    assert os.environ[KEY] == "sk-or-v1-FROM-THE-SHELL"


def test_an_exported_empty_value_still_wins(tmp_path: Path):
    # Presence decides, not truth: an empty export is something the user did on
    # purpose, and `.env` does not get to second-guess the shell.
    os.environ[KEY] = ""
    write_env(tmp_path, f"{KEY}={SECRET}\n")
    applied, _ = apply(tmp_path)
    assert applied == []
    assert os.environ[KEY] == ""


def test_each_name_is_decided_on_its_own(tmp_path: Path):
    os.environ[KEY] = "from-the-shell"
    os.environ.pop(MODEL, None)
    write_env(tmp_path, f"{KEY}={SECRET}\n{MODEL}=anthropic/claude-3.5-haiku\n")
    applied, _ = apply(tmp_path)
    assert applied == [MODEL]
    assert os.environ[KEY] == "from-the-shell"
    assert os.environ[MODEL] == "anthropic/claude-3.5-haiku"


# --- a missing file is the normal case ----------------------------------------


def test_no_env_file_is_not_a_problem(tmp_path: Path):
    assert apply(tmp_path) == ([], None)


def test_a_missing_root_is_not_a_problem(tmp_path: Path):
    # Samt reports a bad ROOT through the loader, in its own words. Reading a
    # credential file must not pre-empt that with a worse message.
    assert apply(tmp_path / "nowhere") == ([], None)


def test_an_unreadable_env_file_warns_once_and_continues(tmp_path: Path):
    # A directory named `.env` stands in for any unreadable one: the read
    # raises OSError on both platforms without needing permissions to fiddle.
    (tmp_path / ENV_FILE).mkdir()
    applied, problem = apply(tmp_path)
    assert applied == []
    assert problem is not None
    assert ENV_FILE in problem and "continuing without it" in problem


def test_a_binary_env_file_warns_rather_than_raising(tmp_path: Path):
    (tmp_path / ENV_FILE).write_bytes(b"\xff\xfe\x00KEY")
    applied, problem = apply(tmp_path)
    assert applied == [] and problem is not None


# --- the closed list of names -------------------------------------------------


def test_the_allowed_names_are_exactly_what_samt_reads():
    # Spelled out in env.py to keep every other module off the startup path;
    # if the providers table ever gains or renames a key, this fails rather
    # than a `.env` silently ignoring it -- or silently setting it.
    from samt import providers, proposer

    assert set(ALLOWED) == {
        *providers.KEY_NAMES,
        providers.MODEL_ENV,
        providers.PROVIDER_ENV,
        providers.BASE_URL_ENV,
    }
    assert proposer.KEY_ENV in ALLOWED and proposer.MODEL_ENV in ALLOWED
    assert len(set(ALLOWED)) == len(ALLOWED)


@pytest.mark.parametrize(
    "name",
    [
        "PATH",
        "HOME",
        "PYTHONPATH",
        "SAMT_RECORD",  # a test switch: a project must not set it either
        "SAMT_GOLDEN_UPDATE",
        "SAMT_RUN_TESTS",  # does not exist, and a .env must never invent it
        "AWS_SECRET_ACCESS_KEY",  # a key, but not a provider's
        "DATABASE_URL",
    ],
)
def test_a_name_outside_the_list_is_ignored(tmp_path: Path, name: str):
    # Nothing is popped first: PATH is in this list on purpose, and the claim
    # is precisely that `.env` leaves it exactly as it was.
    before = os.environ.get(name)
    write_env(tmp_path, f"{name}=set-by-the-project\n")
    applied, problem = apply(tmp_path)
    assert applied == [] and problem is None
    assert os.environ.get(name) == before


def test_a_projects_own_env_file_passes_through_untouched(tmp_path: Path):
    # The realistic case: a web app's `.env`, with one line Samt cares about.
    os.environ.pop(KEY, None)
    others = {"DATABASE_URL": os.environ.get("DATABASE_URL"), "DEBUG": os.environ.get("DEBUG")}
    write_env(
        tmp_path,
        f"DATABASE_URL=postgres://localhost/app\nSECRET_KEY=hunter2\n{KEY}={SECRET}\nDEBUG=1\n",
    )
    applied, problem = apply(tmp_path)
    assert applied == [KEY] and problem is None
    assert {name: os.environ.get(name) for name in others} == others


# --- the grammar --------------------------------------------------------------


@pytest.mark.parametrize(
    "text, expected",
    [
        (f"{KEY}={SECRET}", SECRET),
        (f"  {KEY} = {SECRET}  ", SECRET),
        (f"export {KEY}={SECRET}", SECRET),
        (f'{KEY}="{SECRET}"', SECRET),
        (f"{KEY}='{SECRET}'", SECRET),
        (f"# a comment\n\n{KEY}={SECRET}\n\n", SECRET),
        (f"{KEY}={SECRET}\r\n", SECRET),  # a CRLF file
        (f"{KEY}=first\n{KEY}={SECRET}", SECRET),  # the last line wins
        (f'{KEY}="{SECRET}', f'"{SECRET}'),  # one unmatched quote is a value
    ],
)
def test_the_grammar_accepts_what_a_person_would_write(text: str, expected: str):
    assert parse(text) == {KEY: expected}


def test_a_bom_is_stripped_by_the_reader(tmp_path: Path):
    os.environ.pop(KEY, None)
    (tmp_path / ENV_FILE).write_text(f"{KEY}={SECRET}\n", encoding="utf-8-sig")
    apply(tmp_path)
    assert os.environ[KEY] == SECRET


def test_a_hash_inside_a_value_is_part_of_the_key():
    # Trailing-comment stripping would cut a secret in half, and a truncated
    # key fails as "bad credentials" — which sends the user looking elsewhere.
    assert parse(f"{KEY}=sk-or-v1-ab#cd") == {KEY: "sk-or-v1-ab#cd"}


@pytest.mark.parametrize(
    "text", ["", "\n\n", "# only a comment", f"{KEY} has no equals sign", "=novalue"]
)
def test_lines_that_are_not_pairs_are_skipped(text: str):
    assert parse(text) == {}


def test_an_empty_value_is_still_a_value():
    assert parse(f"{KEY}=") == {KEY: ""}


# --- values never leave -------------------------------------------------------


def test_apply_returns_names_and_never_values(tmp_path: Path):
    os.environ.pop(KEY, None)
    os.environ.pop(MODEL, None)
    write_env(tmp_path, f"{KEY}={SECRET}\n{MODEL}=some/model\n")
    applied, problem = apply(tmp_path)
    assert applied == [KEY, MODEL]
    assert SECRET not in repr(applied) and SECRET not in repr(problem)


def test_names_says_what_the_file_declares_and_never_a_value(tmp_path: Path):
    # `apply` says what the file did; `names` says what it says -- the
    # difference between "the shell won" and "the file does not name it".
    write_env(tmp_path, f"{KEY}={SECRET}\nOTHER=1\nexport {MODEL}='m'\n")
    declared = env.names(tmp_path)
    assert declared == [KEY, MODEL]
    assert SECRET not in json.dumps(declared)


def test_names_is_empty_for_a_missing_or_unreadable_file(tmp_path: Path):
    assert env.names(tmp_path) == []
    (tmp_path / ENV_FILE).mkdir()
    assert env.names(tmp_path) == []
    other = tmp_path / "other"
    other.mkdir()
    (other / ENV_FILE).write_bytes(b"\xff\xfe\x00KEY")
    assert env.names(other) == []


def test_the_warning_for_an_unreadable_file_carries_no_line_of_it(tmp_path: Path):
    (tmp_path / ENV_FILE).mkdir()
    _, problem = apply(tmp_path)
    assert SECRET not in problem


# --- through the CLI ----------------------------------------------------------


def test_the_cli_reads_the_key_from_the_projects_env_file(monkeypatch, tmp_path: Path):
    root, _, _ = sample_project(tmp_path)
    os.environ.pop(KEY, None)
    write_env(root, f"{KEY}={SECRET}\n")
    use_client(monkeypatch, FakeClient(tool_call(proposal(GOOD_CLAIM))))
    # Nothing recorded for this folder: a typed run says the key is the
    # .env's and asks first (M2 of the security review of 2026-11-25).
    result = runner.invoke(app, [str(root)], input="y\n")
    assert result.exit_code == 0, result.stderr
    assert f"{KEY} from ./.env; no key is recorded for this folder" in result.stderr
    assert "key from ./.env" in result.stderr
    assert os.environ[KEY] == SECRET  # the run had a credential to use
    assert SECRET not in result.stdout and SECRET not in result.stderr


def test_a_model_named_in_the_env_file_reaches_the_request(monkeypatch, tmp_path: Path):
    # Proof the value was applied before the pipeline read it, without a real
    # key anywhere: the fake client records the body the SDK would have sent.
    root, _, _ = sample_project(tmp_path)
    os.environ.pop(MODEL, None)
    write_env(root, f"{MODEL}=anthropic/claude-3.5-haiku\n")
    client = FakeClient(tool_call(proposal(GOOD_CLAIM)))
    use_client(monkeypatch, client)
    # Asked first: the .env names a model no record holds (M2).
    result = runner.invoke(app, [str(root), "--json"], input="y\n")
    assert result.exit_code == 0, result.stderr
    assert f"{MODEL} from ./.env: anthropic/claude-3.5-haiku on openrouter" in result.stderr
    assert client.calls[0]["model"] == "anthropic/claude-3.5-haiku"
    assert json.loads(result.stdout)["schema_version"] == 11


def test_the_cli_warns_but_still_reports_when_the_env_file_is_unreadable(
    monkeypatch, tmp_path: Path
):
    root, _, _ = sample_project(tmp_path)
    (root / ENV_FILE).mkdir()
    use_client(monkeypatch, FakeClient(tool_call(proposal(GOOD_CLAIM))))
    result = runner.invoke(app, [str(root)])
    assert result.exit_code == 0
    assert f"samt: warning: {ENV_FILE} could not be read" in result.stderr
    assert "Phase 1" in result.stdout


def test_no_env_file_leaves_the_environment_alone(monkeypatch, tmp_path: Path):
    root, _, _ = sample_project(tmp_path)
    os.environ.pop(KEY, None)
    use_client(monkeypatch, FakeClient(tool_call(proposal(GOOD_CLAIM))))
    assert runner.invoke(app, [str(root)]).exit_code == 0
    assert KEY not in os.environ


# --- the repo's own promises --------------------------------------------------

REPO = Path(__file__).resolve().parents[1]


def test_dot_env_is_gitignored():
    # The whole feature invites a credential into the working tree. If this
    # line ever leaves .gitignore, the next `git add -A` commits a key.
    ignored = (REPO / ".gitignore").read_text(encoding="utf-8").split()
    assert ENV_FILE in ignored


def test_the_example_shows_every_allowed_variable_and_sets_none():
    # Every allowed name is a line a person can uncomment, and none is live
    # (decided 2026-10-10): a placeholder left uncommented is a bad key that
    # wins over every other source, and a live SAMT_MODEL pins a model the
    # rank does not pick.
    example = (REPO / ".env.example").read_text(encoding="utf-8")
    assert parse(example) == {}
    for name in ALLOWED:
        assert any(line.startswith(f"# {name}=") for line in example.splitlines()), name
    shown = {line.lstrip("# ").partition("=")[0] for line in example.splitlines() if "=" in line}
    assert shown == set(ALLOWED)


def test_the_example_names_no_model_and_no_key_and_no_comment_after_a_value():
    # No row of the table names a default model any more, and neither does
    # the example (the plan). Every key line is empty.
    # And no line carries a `#` after a value: `parse` would keep it as part
    # of the value, so the example must not teach the habit.
    example = (REPO / ".env.example").read_text(encoding="utf-8")
    values = {}
    for line in example.splitlines():
        if "=" not in line:
            continue
        name, _, value = line.lstrip("# ").partition("=")
        values.setdefault(name, set()).add(value)
        assert "#" not in value, line
    assert values.pop("SAMT_BASE_URL") == {"http://localhost:11434/v1"}
    assert values.pop("SAMT_PROVIDER") == {"", "local"}
    assert all(each == {""} for each in values.values()), values


def test_the_example_says_what_is_true_now():
    # The three things the example said that stopped being true: that only
    # OpenRouter can be counted under a limit, that a provider has a default
    # model, and that a key line is to be pasted into as it stands.
    example = (REPO / ".env.example").read_text(encoding="utf-8")
    assert "gpt-4.1-mini" not in example
    assert "only one Automatic mode can count" not in example
    assert "paste-your" not in example
    assert "measured default" in example and "samt setup" in example


def test_the_reader_imports_no_llm_sdk_and_no_other_stage():
    # Startup reads a credential file; it has no business importing the client
    # that would send one, or any stage of the pipeline.
    assert env.__dict__.keys().isdisjoint({"openai", "proposer", "verifier"})
    source = (REPO / "src" / "samt" / "env.py").read_text(encoding="utf-8")
    assert "import openai" not in source
    assert "from samt" not in source
