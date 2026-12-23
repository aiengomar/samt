"""The schema is a gate; these tests check that it actually closes.

Each rejection test asserts the pydantic error *code*, not just that something
raised — otherwise a typo in the test payload would pass for the wrong reason.
"""

import pytest
from pydantic import ValidationError

from pathlib import PurePosixPath

from samt.models import (
    RUNNERS,
    Claim,
    ContainsEvidence,
    EvidenceCheck,
    FileExistsEvidence,
    TestPassesEvidence,
    Verdict,
    anchored,
    anchors_of,
    bare_name,
    command_shaped,
    definition_head,
    file_shaped,
    guard,
    FINDING_KINDS,
    Finding,
    Observation,
    path_tokens,
    placeholder,
    quoted_commands,
    quotes_symbol,
    refused_commands,
    Report,
    runner_of,
    symbol_anchors,
    token_problem,
)


def _codes(exc_info) -> set[str]:
    return {error["type"] for error in exc_info.value.errors()}


# Every claim addresses one criterion. Most tests here are about the rest of it.
CRITERION = {"phase": 1, "criterion": 1}


# --- the two evidence types parse -------------------------------------------


def test_file_exists_evidence_parses():
    claim = Claim.model_validate(
        {
            **CRITERION, "statement": "models.py exists",
            "evidence": [{"type": "file_exists", "path": "src/samt/models.py"}],
        }
    )
    assert isinstance(claim.evidence[0], FileExistsEvidence)
    assert claim.evidence[0].path == "src/samt/models.py"


def test_contains_evidence_parses():
    claim = Claim.model_validate(
        {
            **CRITERION, "statement": "Claim is defined",
            "evidence": [
                {
                    "type": "contains",
                    "path": "src/samt/models.py",
                    "text": "class Claim",
                }
            ],
        }
    )
    assert isinstance(claim.evidence[0], ContainsEvidence)
    assert claim.evidence[0].text == "class Claim"


def test_a_claim_may_carry_several_pieces_of_evidence():
    claim = Claim.model_validate(
        {
            **CRITERION, "statement": "models.py defines Claim",
            "evidence": [
                {"type": "file_exists", "path": "src/samt/models.py"},
                {"type": "contains", "path": "src/samt/models.py", "text": "class Claim"},
            ],
        }
    )
    assert len(claim.evidence) == 2


# --- every evidence path is spelled once, by the schema ----------------------------
#
# Found 2026-10-11 by CI's first run off Windows: the verifier joined a path as
# the model wrote it onto the root, and on POSIX `src\\app\\models.py` is one
# file name -- "does not exist", CONTRADICTED, on a file that was there.
# Windows reads both slashes, so no test here could fail there. The schema is
# the one door every claim passes, whoever built it, so the spelling is fixed
# there and nowhere else has to remember to.


@pytest.mark.parametrize(
    ("written", "spelled"),
    [
        ("src\\app\\models.py", "src/app/models.py"),
        (".\\src\\app\\models.py", "src/app/models.py"),
        ("./src/app/models.py", "src/app/models.py"),
        ("././src/app/models.py", "src/app/models.py"),
        ("src/app/models.py", "src/app/models.py"),
    ],
)
def test_an_evidence_path_is_spelled_with_forward_slashes_and_no_dot_slash_on_admission(written, spelled):
    assert FileExistsEvidence(type="file_exists", path=written).path == spelled
    assert ContainsEvidence(type="contains", path=written, text="x").path == spelled
    claim = Claim.model_validate(
        {**CRITERION, "statement": "x", "evidence": [{"type": "contains", "path": written, "text": "x"}]}
    )
    assert claim.evidence[0].path == spelled


@pytest.mark.parametrize("written", ["./", ".\\", "././"])
def test_a_path_that_names_no_file_is_refused_by_the_schema(written):
    with pytest.raises(ValidationError, match="names no file"):
        FileExistsEvidence(type="file_exists", path=written)
    with pytest.raises(ValidationError, match="names no file"):
        ContainsEvidence(type="contains", path=written, text="x")


# --- no claim without evidence ----------------------------------------------


def test_claim_without_evidence_field_is_rejected():
    with pytest.raises(ValidationError) as exc_info:
        Claim(**CRITERION, statement="the loader works")
    assert "missing" in _codes(exc_info)


def test_claim_with_empty_evidence_list_is_rejected():
    with pytest.raises(ValidationError) as exc_info:
        Claim(**CRITERION, statement="the loader works", evidence=[])
    assert "too_short" in _codes(exc_info)


def test_claim_with_null_evidence_is_rejected():
    with pytest.raises(ValidationError):
        Claim.model_validate({**CRITERION, "statement": "the loader works", "evidence": None})


def test_claim_with_empty_statement_is_rejected():
    with pytest.raises(ValidationError) as exc_info:
        Claim(**CRITERION, statement="", evidence=[{"type": "file_exists", "path": "x.py"}])
    assert "string_too_short" in _codes(exc_info)


# --- the evidence list is a closed list -------------------------------------


def test_unknown_evidence_type_is_rejected():
    # Not in the table, not in the union: one precise error, no branch noise.
    with pytest.raises(ValidationError) as exc_info:
        Claim.model_validate(
            {
                **CRITERION, "statement": "the endpoint answers",
                "evidence": [{"type": "http_get", "url": "http://localhost/"}],
            }
        )
    assert "union_tag_invalid" in _codes(exc_info)


# --- test_passes: the command cannot be out of shape ---------------------------


def _test_passes(*argv: str) -> TestPassesEvidence:
    return TestPassesEvidence.model_validate({"type": "test_passes", "argv": list(argv)})


def test_test_passes_evidence_parses_into_a_tuple():
    evidence = _test_passes("python", "-m", "unittest", "tests/test_core.py")
    assert evidence.argv == ("python", "-m", "unittest", "tests/test_core.py")
    assert isinstance(evidence.argv, tuple)


def test_test_passes_without_argv_is_missing_not_a_free_text_command():
    with pytest.raises(ValidationError) as exc_info:
        Claim.model_validate(
            {
                **CRITERION, "statement": "the tests pass",
                "evidence": [{"type": "test_passes", "command": "pytest"}],
            }
        )
    assert {"missing", "extra_forbidden"} <= _codes(exc_info)


def test_empty_argv_is_rejected():
    with pytest.raises(ValidationError) as exc_info:
        _test_passes()
    assert "too_short" in _codes(exc_info)


@pytest.mark.parametrize(
    "argv",
    [
        ("pytest",),
        ("pytest", "tests/", "-q", "--maxfail=1"),
        ("uv", "run", "pytest", "tests/test_models.py", "tests/test_loader.py"),
        ("python", "-m", "unittest", "tests/test_core.py"),
        ("python3", "-m", "pytest"),
        ("npm", "test"),
        ("cargo", "test", "--workspace"),
        ("go", "test", "./..."),  # `...` is not `..`
        ("make", "check"),
        ("tox", "-e", "py312"),
        ("pytest", "tests/test_x.py::test_a"),
    ],
)
def test_allowed_commands_construct(argv):
    assert _test_passes(*argv).argv == argv


@pytest.mark.parametrize(
    "argv, why",
    [
        (("pytest", "tests/;", "rm", "-rf", "x"), "character"),
        (("pytest", "-k", "a or b"), "character"),  # a space
        (("pytest", "$(id)"), "character"),
        (("pytest", "%PATH%"), "character"),
        (("npm", "test", "&&", "curl"), "character"),
        (("pytest", 'te"st'), "character"),
        (("pytest", "tésts"), "character"),  # non-ASCII: cmd.exe is not Unicode
        (("pytest", "../other"), ".."),
        (("pytest", "src/../../other"), ".."),
        (("pytest", "--rootdir=.."), ".."),
        (("pytest", "/etc"), "absolute"),
        (("pytest", "C:/Windows"), "absolute"),
        (("pytest", "--cov-config=/etc/x"), "absolute"),
        (("pytest", "HOME=/tmp"), "absolute"),
    ],
)
def test_out_of_shape_tokens_are_rejected(argv, why):
    with pytest.raises(ValidationError, match=why):
        _test_passes(*argv)


@pytest.mark.parametrize(
    "argv",
    [
        ("rm", "-rf", "."),
        ("curl", "http://x"),
        ("git", "push"),
        ("npx", "jest"),
        ("npm", "run", "test"),
        ("npm", "publish"),
        ("cargo", "run"),
        ("cargo", "publish"),
        ("python", "-c", "1"),
        ("python", "setup.py", "test"),
        ("python", "-m", "pip", "install", "x"),
        ("uv", "publish"),
        ("uv", "run", "--with", "evil", "pytest"),
        ("uv", "run", "python", "-c", "1"),
        ("uv", "run", "rm", "-rf", "."),
        ("sh", "-c", "pytest"),
        ("make",),
        ("make", "deploy"),
        # The six languages' rows are literal too: not `bundle exec` of
        # anything, not `composer run`, not a bare `gradlew`, not `swift run`.
        ("bundle", "exec", "rm", "-rf", "."),
        ("bundle", "exec", "rake", "deploy"),
        ("composer", "install"),
        ("composer", "run", "test"),
        ("rake", "deploy"),
        ("gradlew", "test"),
        ("gradlew.bat", "test"),
        ("./vendor/bin/phpunit",),
        ("vendor/bin/anything",),
        ("swift", "run"),
    ],
)
def test_commands_outside_the_allowlist_are_rejected(argv):
    with pytest.raises(ValidationError, match="allowed test runner"):
        _test_passes(*argv)


@pytest.mark.parametrize(
    "argv",
    [
        ("rake", "test"),
        ("bundle", "exec", "rake", "test"),
        ("rspec",),
        ("rspec", "spec/cart_spec.rb"),
        ("bundle", "exec", "rspec"),
        ("composer", "test"),
        ("phpunit",),
        ("phpunit", "tests/CartTest.php"),
        ("swift", "test"),
        ("./gradlew", "test"),
        ("vendor/bin/phpunit",),
        ("uv", "run", "rake", "test"),
    ],
)
def test_the_six_languages_rows_construct(argv):
    # Added 2026-10-12 (the plan). The two path-shaped
    # rows pass the token rules as written: relative, inside, no `..`.
    assert _test_passes(*argv).argv == argv
    assert runner_of(argv) is not None


def test_runner_of_strips_only_a_literal_uv_run():
    assert runner_of(("uv", "run", "pytest", "-q")) == ("pytest",)
    assert runner_of(("uv", "run", "uv", "run", "pytest")) is None
    assert runner_of(("pytest",)) == ("pytest",)
    assert all(runner_of(runner) == runner for runner in RUNNERS)


def test_argv_cannot_be_reassigned():
    evidence = _test_passes("pytest")
    with pytest.raises(ValidationError):
        evidence.argv = ("rm", "-rf", ".")  # type: ignore[misc]


# --- an inconclusive check is a failed check ----------------------------------


def test_inconclusive_check_cannot_be_ok():
    evidence = _test_passes("pytest")
    EvidenceCheck(evidence=evidence, ok=False, detail="timed out", inconclusive=True)
    with pytest.raises(ValidationError, match="inconclusive"):
        EvidenceCheck(evidence=evidence, ok=True, detail="ran", inconclusive=True)


def test_evidence_without_a_type_is_rejected():
    with pytest.raises(ValidationError) as exc_info:
        Claim.model_validate(
            {**CRITERION, "statement": "x", "evidence": [{"path": "src/samt/models.py"}]}
        )
    assert "union_tag_not_found" in _codes(exc_info)


def test_free_text_evidence_is_rejected():
    # The failure mode Samt exists to stop: prose standing in for a check.
    with pytest.raises(ValidationError):
        Claim.model_validate(
            {**CRITERION, "statement": "it works", "evidence": ["I looked and it was fine"]}
        )


def test_evidence_missing_its_required_fields_is_rejected():
    with pytest.raises(ValidationError) as exc_info:
        Claim.model_validate(
            {
                **CRITERION, "statement": "it works",
                "evidence": [{"type": "contains", "note": "trust me"}],
            }
        )
    codes = _codes(exc_info)
    assert "missing" in codes  # path and text
    assert "extra_forbidden" in codes  # note


def test_extra_field_on_evidence_is_rejected():
    with pytest.raises(ValidationError) as exc_info:
        Claim.model_validate(
            {
                **CRITERION, "statement": "it works",
                "evidence": [
                    {"type": "file_exists", "path": "x.py", "confidence": "high"}
                ],
            }
        )
    assert "extra_forbidden" in _codes(exc_info)


def test_extra_field_on_claim_is_rejected():
    with pytest.raises(ValidationError) as exc_info:
        Claim.model_validate(
            {
                **CRITERION, "statement": "it works",
                "evidence": [{"type": "file_exists", "path": "x.py"}],
                "verdict": "VERIFIED",  # the model does not get to decide this
            }
        )
    assert "extra_forbidden" in _codes(exc_info)


def test_empty_evidence_path_is_rejected():
    with pytest.raises(ValidationError) as exc_info:
        Claim.model_validate(
            {**CRITERION, "statement": "it works", "evidence": [{"type": "file_exists", "path": ""}]}
        )
    assert "string_too_short" in _codes(exc_info)


# --- verdicts ---------------------------------------------------------------


def test_verdict_has_exactly_three_members():
    # Set equality, so merging CONTRADICTED into UNVERIFIED breaks the build.
    assert {v.value for v in Verdict} == {"VERIFIED", "UNVERIFIED", "CONTRADICTED"}


def test_verdict_serializes_as_its_name():
    assert Verdict.CONTRADICTED == "CONTRADICTED"


# --- a proposed claim is not edited after the fact ---------------------------


def test_claim_is_frozen():
    claim = Claim.model_validate(
        {**CRITERION, "statement": "x", "evidence": [{"type": "file_exists", "path": "x.py"}]}
    )
    with pytest.raises(ValidationError) as exc_info:
        claim.statement = "y"
    assert "frozen_instance" in _codes(exc_info)


# --- a claim addresses one criterion ----------------------------------------

EVIDENCE = [{"type": "file_exists", "path": "x.py"}]


def test_claim_without_a_phase_is_rejected():
    with pytest.raises(ValidationError) as exc_info:
        Claim(statement="x", evidence=EVIDENCE, criterion=1)
    assert "missing" in _codes(exc_info)


def test_phase_and_criterion_count_from_one():
    with pytest.raises(ValidationError) as exc_info:
        Claim(statement="x", evidence=EVIDENCE, phase=0, criterion=0)
    assert "greater_than_equal" in _codes(exc_info)


def test_phase_must_be_a_number():
    with pytest.raises(ValidationError) as exc_info:
        Claim(statement="x", evidence=EVIDENCE, phase="one", criterion=1)
    assert "int_parsing" in _codes(exc_info)


# --- what a criterion names: the doctor's and the goal assistant's question ----


def test_path_tokens_pull_paths_and_filenames_out_of_prose():
    tokens = [str(t) for t in path_tokens("`src/app.py` defines `class Store`, see README.md.")]
    assert tokens == ["src/app.py", "README.md"]


def test_path_tokens_skip_plain_words_and_normalise_backslashes():
    assert path_tokens("the tests pass and the login works") == []
    assert [str(t) for t in path_tokens(r"tests\test_x.py")] == ["tests/test_x.py"]


def test_the_three_scaffold_shapes_are_anchored():
    assert anchored("`src/todo/store.py` exists")
    assert anchored("`src/todo/store.py` defines `class Store`")
    assert anchored("`pytest tests/` passes (runs only under --run-tests)")


def test_prose_that_names_no_file_or_command_is_not_anchored():
    assert not anchored("the login works")
    assert not anchored("easy to set up and sellable")
    assert not anchored("endpoint /login returns a token")  # Samt cannot check an endpoint


def test_a_command_with_no_path_is_still_anchored():
    assert anchored("`uv run pytest` passes")


# --- guards: a line that already held when the goal was written --------------------


def test_a_guard_line_starts_with_the_word_and_is_still_anchored():
    line = "guard: `src/app.py` exists: the app has an entry point"
    assert guard(line) and guard("  GUARD: `src/app.py` exists: x")
    assert anchored(line) and not placeholder(line) and not command_shaped(line)


def test_a_line_that_merely_mentions_a_guard_is_not_one():
    assert not guard("guarded by a lock: `src/app.py` defines `def lock`")
    assert not guard("`src/guard.py` exists: guard: x")
    assert not guard("TODO guard: x") and placeholder("TODO guard: x")


# --- a symbol in backticks is an anchor, bound to the file the line names for it ------


def anchors(line: str) -> list[tuple[str, str]]:
    return [(str(path), symbol) for path, symbol in symbol_anchors(line)]


def test_the_scaffold_shape_binds_the_symbol_to_its_file():
    assert anchors("`src/todo/store.py` defines `class Store`: notes are saved") == [
        ("src/todo/store.py", "class Store")
    ]
    assert anchors("guard: `notes/core.py` defines `class Note`: a note has a title") == [
        ("notes/core.py", "class Note")
    ]


def test_each_symbol_binds_to_the_nearest_path_before_it_never_across():
    line = (
        "`src/samt/doctor.py` exists and contains `class Check`, and "
        "`src/samt/proposer.py` contains `def probe_request`."
    )
    assert anchors(line) == [
        ("src/samt/doctor.py", "class Check"),
        ("src/samt/proposer.py", "def probe_request"),
    ]
    two = "`src/samt/server.py` exists and contains `def serve` and `class CheckClaimResult`."
    assert anchors(two) == [("src/samt/server.py", "def serve"), ("src/samt/server.py", "class CheckClaimResult")]


def test_a_symbol_before_its_path_binds_forward_and_an_unquoted_path_counts():
    assert anchors("`def login` in `src/auth.py`") == [("src/auth.py", "def login")]
    assert anchors("src/auth.py contains `def login`") == [("src/auth.py", "def login")]


def test_an_unquoted_symbol_is_prose_not_an_anchor():
    # The README's rule: without backticks samt cannot tell a deleted symbol
    # from a guess, because there is nothing here to ground a `contains` on.
    assert anchors("src/inventory/store.py defines def save") == []
    assert anchors("`src/inventory/store.py` defines def save") == []


def test_a_command_and_a_symbol_with_no_file_are_not_anchors():
    assert anchors("`pytest tests/` passes") == []
    assert anchors("`uv run pytest tests/test_verifier.py` passes: verdicts hold") == []
    assert anchors("`def login` is implemented") == []


def test_whitespace_inside_a_quoted_symbol_is_collapsed():
    assert anchors("`src/a.py` defines `def   login`") == [("src/a.py", "def login")]


def test_a_dotted_name_reads_as_a_file_the_documented_limit():
    assert anchors("`src/a.py` defines `Note.save`") == []


# --- and only when it has the shape of a definition head ------------------------------


@pytest.mark.parametrize(
    ("path", "head"),
    [
        ("src/a.py", "def login"),
        ("src/a.py", "async def login"),
        ("src/a.py", "class Store"),
        ("src/a.js", "function helper"),
        ("src/a.js", "export function login"),
        ("src/a.mjs", "export default async function* gen"),
        ("src/a.jsx", "export const handler"),
        ("src/a.ts", "export abstract class Base"),
        ("src/a.ts", "export interface Props"),
        ("src/a.tsx", "export type Id"),
        ("src/a.ts", "namespace Util"),
        ("src/a.go", "func New"),
        ("src/a.go", "func (s *Server) Start"),
        ("src/a.go", "func (b *Box[T]) Get"),
        ("src/a.go", "type Server"),
        ("src/a.rs", "fn area"),
        ("src/a.rs", "pub fn new"),
        ("src/a.rs", "pub(crate) async fn run"),
        ("src/a.rs", "pub struct Point"),
        ("src/a.rs", "pub trait Area"),
        ("src/a.rs", "impl fmt::Display for Point"),
        ("src/a.rs", "mod tests"),
        ("src/a.rs", "macro_rules! vec2"),
        ("docs/a.md", "## Usage"),
        ("docs/a.md", "# Getting started"),
    ],
)
def test_a_keyword_of_the_files_language_and_a_name_is_a_definition_head(path: str, head: str):
    assert definition_head(head, PurePosixPath(path))
    assert anchors(f"`{path}` has `{head}`") == [(path, head)]


@pytest.mark.parametrize(
    ("path", "span"),
    [
        # English that starts with another language's keyword: the misread
        # that would become an accusation once code builds the check.
        ("src/a.py", "type checker"),
        ("src/a.py", "let me"),
        ("src/a.py", "function calling"),
        ("src/a.py", "struct layout"),
        ("src/a.go", "class action"),
        ("src/a.go", "def login"),
        ("src/a.rs", "class Store"),
        ("src/a.js", "interface Props"),  # TypeScript's, not JavaScript's
        ("src/a.ts", "def login"),
        # A heading is a markdown file's declaration and nobody else's.
        ("src/a.py", "## Usage"),
        ("docs/a.md", "def login"),
        ("docs/a.md", "class Store"),
        # A file in a language samt does not outline declares nothing it can read.
        ("src/a.scala", "def login"),
        ("src/a.dart", "class Store"),
        # A keyword of one of the six languages added on 2026-10-12, beside
        # another of them or beside Python: still scoped by the file.
        ("src/a.rb", "fun login"),
        ("src/a.java", "def login"),
        ("src/a.py", "fun login"),
        ("src/a.swift", "fn new"),
        ("config/app.yml", "type checker"),
        ("notes.txt", "## Usage"),
    ],
)
def test_a_keyword_from_another_language_is_prose_beside_this_file(path: str, span: str):
    assert not definition_head(span, PurePosixPath(path))
    assert anchors(f"`{path}` has `{span}`") == []
    assert anchors(f"`{span}` in `{path}`") == []


def test_a_span_binds_to_its_nearest_file_and_is_judged_by_that_file_alone():
    # `func New` belongs to the .go file before it; the .py file further back
    # does not adopt it, and `def run` is not Go.
    line = "`a.py` defines `def run`, and `b.go` defines `func New` and `def run`"
    assert anchors(line) == [("a.py", "def run"), ("b.go", "func New")]


@pytest.mark.parametrize(
    "span",
    [
        # Every span this repo's own 8.1 and 10.1 put in backticks.
        "r", "t", "d", "s", "!", "samt .", "[unexamined]",
        "samt watch", "samt sync", "samt history", "pipeline",
        # A flag, a chord, a tag, a bare name, a call, a value, a keyword alone.
        "--run-tests", "shift+r", "[NOT met]", "login", "login()", "Store", "True", "class", "def",
        # A keyword with no name after it, and a hash that is not a heading.
        "def 42", "#hashtag", "####### seven",
    ],
)
def test_a_key_a_flag_a_command_a_tag_and_a_bare_word_are_prose(span: str):
    assert not definition_head(span, PurePosixPath("src/a.py"))
    assert anchors(f"`src/a.py` handles `{span}` and `tests/test_a.py` covers it") == []


def test_prose_spans_around_a_real_head_leave_exactly_the_head():
    line = (
        "`pytest tests/test_keys.py` passes and `app/keys.py` defines `def bind`: `r` runs once, "
        "`!` opens the view, `app .` loads nothing, a file reads `[unexamined]`"
    )
    assert anchors(line) == [("app/keys.py", "def bind")]


@pytest.mark.parametrize(
    ("token", "shaped"),
    [
        ("report.py", True),
        ("src/samt/models.py", True),
        ("docs/usage.md", True),
        ("App.tsx", True),
        ("samt/history", False),  # what is left of `.samt/history/`: a directory
        ("tests/golden", False),
        ("v0.5", False),
        ("3.12", False),
    ],
)
def test_only_a_token_that_looks_like_a_file_can_hold_a_symbol(token: str, shaped: bool):
    assert file_shaped(PurePosixPath(token)) is shaped


def test_a_symbol_binds_past_a_token_that_is_not_a_file():
    # Until 2026-10-04 `def bind` bound to `v0.5`, the first path-shaped token
    # after it, and to `samt/history` when a directory came before it.
    assert anchors("`def bind` (since v0.5) in `app/keys.py`") == [("app/keys.py", "def bind")]
    assert anchors("under .samt/history/ nothing is read; `def read` is in `src/history.py`") == [
        ("src/history.py", "def read")
    ]
    assert anchors("`tests/golden/` holds `class Case`") == []  # a directory holds no symbol


def test_the_join_s_own_path_rule_did_not_move():
    # `file_shaped` narrows what a symbol binds to; the CONTRADICTED join still
    # reads a directory and a version as path-shaped tokens, as it always did.
    assert [str(p) for p in path_tokens("see .samt/history/ and v0.5")] == ["samt/history", "v0.5"]


def test_anchors_of_matches_the_symbol_whole_or_bare_on_that_file_only():
    line = "`src/samt/models.py` contains `class Claim`, and `src/samt/loader.py` contains `def parse`"
    on = lambda path, text: ContainsEvidence(type="contains", path=path, text=text)  # noqa: E731
    assert anchors_of(line, on("src/samt/models.py", "class Claim")) == [
        (PurePosixPath("src/samt/models.py"), "class Claim")
    ]
    assert quotes_symbol(line, on("src/samt/models.py", "Claim"))  # the bare name
    assert quotes_symbol(line, on("./src/samt/models.py", "class Claim"))  # same file, the join's rule
    assert quotes_symbol(line, on("models.py", "class Claim"))  # a trailing slice, as the join
    assert not quotes_symbol(line, on("src/samt/loader.py", "class Claim"))  # the cross pair
    assert not quotes_symbol(line, on("src/samt/models.py", "class Evidence"))  # never quoted
    assert not quotes_symbol("src/samt/models.py contains class Claim", on("src/samt/models.py", "class Claim"))


def test_bare_name_is_the_last_word_of_a_head():
    assert bare_name("def check") == "check"
    assert bare_name("func (s *Server) Start") == "Start"
    assert bare_name("constructor(") == "constructor"


# --- a goal in any script (piece 9 of the plan) ---------------
#
# A name is whatever the language allows, in any script: until 2026-10-13 a
# head had to start with an ASCII letter, so `def حساب_المجموع` -- a legal
# Python name -- was prose, never checked, and a Done line about it was never
# accused. A command stays ASCII: that is a safety rule, and a quoted command
# it refuses is said beside the criterion instead of dropped in silence.


@pytest.mark.parametrize(
    ("path", "head"),
    [
        ("src/calc.py", "def حساب_المجموع"),
        ("src/calc.py", "class سلة"),
        ("src/calc.py", "async def _تحميل"),
        ("src/calc.py", "class Корзина"),
        ("متجر/فاتورة.py", "def اطبع_الفاتورة"),
        ("src/calc.ts", "export function 計算"),
        ("src/calc.go", "func حساب"),
        ("src/calc.go", "func (s *متجر) افتح"),
        ("src/calc.rs", "pub fn ضريبة"),
        ("src/Calc.java", "class Пользователь"),
        ("src/calc.kt", "fun حساب"),
        ("src/calc.js", "function $حساب"),
    ],
)
def test_a_name_in_any_script_is_a_definition_head(path: str, head: str):
    assert definition_head(head, PurePosixPath(path))
    assert anchors(f"`{path}` يعرّف `{head}`: الوصف") == [(path, head)]


@pytest.mark.parametrize(
    "span",
    [
        "def ٤٢",  # Arabic-Indic digits: a number, not a name, as `def 42` is
        "def ²",
        "class —",
        "def «حساب»",  # a quotation mark starts no identifier in any language
        "حساب",  # a bare name, in any script, is still prose
        "def",
    ],
)
def test_a_keyword_before_something_no_name_starts_with_is_still_prose(span: str):
    assert not definition_head(span, PurePosixPath("src/calc.py"))
    assert anchors(f"`src/calc.py` يعرّف `{span}`") == []


def test_an_arabic_line_binds_its_heads_skips_its_command_and_is_still_a_guard():
    line = "guard: `pytest tests/test_calc.py` ينجح و`src/calc.py` يعرّف `def حساب_المجموع`، والسلة تُجمع"
    assert anchors(line) == [("src/calc.py", "def حساب_المجموع")]
    assert quoted_commands(line) == [("pytest", "tests/test_calc.py")]
    assert guard(line) and command_shaped(line) and anchored(line)
    assert not guard("حارس: `src/calc.py` يعرّف `def حساب_المجموع`")  # the grammar's words are English


def test_an_arabic_done_line_joins_on_its_path_whatever_its_script():
    assert [str(path) for path in path_tokens("كُتبت الدالة اطبع_الفاتورة في متجر/فاتورة.py")] == ["متجر/فاتورة.py"]
    assert [str(path) for path in path_tokens("كُتبت الدالة login في src/auth.py")] == ["src/auth.py"]


# The seven characters Python's `\w` counts as letters that Windows' best-fit
# conversion to code page 1252 turns into `|`, `!`, `'`, `"` or a backtick
# (checked on this machine with WideCharToMultiByte, 2026-10-13): why a
# command token is ASCII and a Unicode `\w` would be an injection path for
# any runner that reads its arguments as ANSI.
BEST_FIT = ("ǀ", "ǃ", "ʹ", "ʺ", "ʼ", "ˈ", "ˋ")


@pytest.mark.parametrize("token", ["tests/اختبار.py", "tests/тест.py", "-kحساب", *(f"tests/a{c}b.py" for c in BEST_FIT)])
def test_a_command_token_is_still_ascii_whatever_the_goal_is_written_in(token: str):
    assert token_problem(token) == "contains a character no command token may carry"
    span = f"pytest {token}"
    assert quoted_commands(f"`{span}` ينجح") == []
    with pytest.raises(ValidationError):
        TestPassesEvidence(type="test_passes", argv=("pytest", token))


def test_a_quoted_command_the_token_rules_refuse_is_named_with_why():
    line = "`pytest tests/اختبار.py` ينجح و`pytest tests/test_ok.py` ينجح و`npx jest` لا"
    assert refused_commands(line) == [
        (
            "pytest tests/اختبار.py",
            "`tests/اختبار.py` holds a character no command token may carry; "
            "rename the file or quote a command without it",
        )
    ]
    # Every other refusal says the token's own problem; a span that starts
    # with no runner is prose, not a refused command.
    assert refused_commands("`pytest /etc/x.py` and `pytest ../up.py` and `pytest -k \"a b\"`") == [
        ("pytest /etc/x.py", "`/etc/x.py` is an absolute path"),
        ("pytest ../up.py", "`../up.py` climbs out of the project (..)"),
        ('pytest -k "a b"', '`"a` contains a character no command token may carry'),
    ]
    assert refused_commands("`pytest tests/test_ok.py` passes and `src/a.py` defines `def حساب`") == []


# --- observations: a model's opinion, never a verdict ---------------------------------
#
# The observation boundary: an `Observation` is five strings and two numbers
# naming a criterion, carried on the proposal and printed on stderr. It is
# not evidence, not a claim and not on the `Report`, so nothing built on the
# `--json` contract (an MCP result, a history entry) can carry one.

OBSERVATION = {
    "phase": 1,
    "criterion": 2,
    "concern": "the goal says one value in the environment; this module reads fourteen",
    "path": "app/config.py",
    "line": 'DATABASE_URL = os.environ["DATABASE_URL"]',
}


def test_an_observation_is_a_criterion_a_concern_and_a_cited_line():
    observation = Observation.model_validate(OBSERVATION)
    assert (observation.phase, observation.criterion) == (1, 2)
    assert observation.path == "app/config.py" and observation.line.startswith("DATABASE_URL")


@pytest.mark.parametrize("field", ["concern", "path", "line"])
def test_an_observation_with_an_empty_string_is_rejected(field: str):
    with pytest.raises(ValidationError) as exc_info:
        Observation.model_validate({**OBSERVATION, field: ""})
    assert exc_info.value.errors()[0]["type"] == "string_too_short"


def test_an_observation_admits_no_confidence_score_or_verdict_field():
    for extra in ("confidence", "score", "probability", "verdict", "met"):
        with pytest.raises(ValidationError) as exc_info:
            Observation.model_validate({**OBSERVATION, extra: 1})
        assert exc_info.value.errors()[0]["type"] == "extra_forbidden", extra


def test_an_observation_names_a_criterion_by_two_positive_numbers():
    for field in ("phase", "criterion"):
        with pytest.raises(ValidationError) as exc_info:
            Observation.model_validate({**OBSERVATION, field: 0})
        assert exc_info.value.errors()[0]["type"] == "greater_than_equal"


# --- findings: a specialist's opinion, gated by code, never a verdict ------------------

FINDING = {
    "kind": "not-as-claimed",
    "role": "conformance",
    "phase": 1,
    "criterion": 2,
    "path": "app/invoice.py",
    "line": "return 0  # the total",
    "concern": "the criterion describes a sum; the body returns a constant",
}


def test_a_finding_admits_no_confidence_score_or_verdict_field():
    for extra in ("confidence", "score", "probability", "verdict", "met", "evidence", "claims"):
        with pytest.raises(ValidationError) as exc_info:
            Finding.model_validate({**FINDING, extra: 1})
        assert exc_info.value.errors()[0]["type"] == "extra_forbidden", extra


def test_each_kind_cites_by_its_own_rule():
    found = Finding.model_validate(FINDING)
    assert found.key == "1.2" and found.where == "1.2" and found.triple == ("not-as-claimed", "1.2", "app/invoice.py")
    drift = Finding(kind="drift", role="scope", path="app/t.py", line="x = post()", concern="c", principle=1, principle_text="offline")
    assert drift.key is None and drift.where == "app/t.py" and drift.triple == ("drift", None, "app/t.py")
    Finding(kind="untouched", role="scope", phase=2, criterion=1, concern="c")
    Finding(kind="unclear", role="tests", phase=2, criterion=1, line="the list is sorted", concern="c")
    bad = [
        {**FINDING, "path": None},  # not-as-claimed with no line to cite
        {**FINDING, "kind": "drift"},  # a drift names no criterion
        {**FINDING, "kind": "drift", "phase": None, "criterion": None, "path": None},  # a drift cites a path
        {**FINDING, "kind": "untouched"},  # an untouched carries no line
        {**FINDING, "kind": "unclear"},  # an unclear carries no path
        {**FINDING, "principle": 1, "principle_text": "p"},  # only a drift names a principle
        {**FINDING, "kind": "drift", "phase": None, "criterion": None, "principle": 1},  # a principle is a number and its text
        {**FINDING, "phase": None},  # both numbers or neither
        {**FINDING, "kind": "stale"},
        {**FINDING, "role": "judge"},
    ]
    for payload in bad:
        with pytest.raises(ValidationError):
            Finding.model_validate(payload)
    assert FINDING_KINDS == ("not-as-claimed", "cannot-fail", "drift", "untouched", "unclear")


def test_the_report_has_no_field_for_findings_either():
    assert not any("finding" in name or "agent" in name for name in Report.model_fields)


def test_the_report_has_no_field_for_observations():
    # By construction: `server.ReportResult(Report)` and `history.Entry.report`
    # are built on this schema, so no MCP result and no history entry can
    # carry an observation, and `--json` is the same bytes with or without.
    assert "observations" not in Report.model_fields
    assert not any("observ" in name for name in Report.model_fields)


def test_criterion_words_drop_markdown_stars_and_the_criterions_own_number():
    # Found 2026-12-22: `4.1 **4.1** Wire...` in samt lane and samt next.
    from samt.models import criterion_words

    assert criterion_words("4.1", "**4.1** Wire the login in `src/a.py`") == "Wire the login in `src/a.py`"
    assert criterion_words("4.1", "4.1: Wire it") == "Wire it"
    assert criterion_words("4.1", "4.1 — Wire it") == "Wire it"
    # Another number is the criterion's words, not its own number.
    assert criterion_words("4.1", "4.10 seconds at most") == "4.10 seconds at most"
    assert criterion_words("4.1", "4.1.2 is the sub-step") == "4.1.2 is the sub-step"
    # Inside backticks nothing changes: that is where anchors live.
    assert criterion_words("1.1", "**Bold** and *it*, `src/*.py` and `**x**`") == "Bold and it, `src/*.py` and `**x**`"
    assert criterion_words("1.1", "a * b * c") == "a * b * c"
    # A number alone is kept, so the line is never empty.
    assert criterion_words("4.1", "**4.1**") == "4.1"
