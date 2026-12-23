"""The goal draft's quality, measured (the plan, step 1).

A new user's walkthrough of `samt init --draft` drafted one criterion that
checked only that a file exists, for three behaviours, with the principle
folded into its prose and a second line dropped for a backtick. This file is
how "better" is a number and not a memory: nine descriptions (`CASES`),
each a folder, the words a person types and what a good draft of them must
contain; a scorer of code over the file the draft would write; and the bar
the user approved on 2026-10-27 (`bar`), which the ninth case joined on
2026-11-10 (the plan, item 2: a principle's rule
must name the act that would break it).

The scorer reads the written file, never the wire: the rendered
FINAL_RESULT.md through the readers `samt .` and `samt agents` use
(`loader.parse_final_result`, `loader.parse_principles`,
`models.symbol_anchors`, `quoted_commands`, `path_tokens`), so the same
scorer judges today's prompt and the next one although their schemas
differ. It decides nothing about a project: it is a test's measure of a
model's drafting, like `measure.py`'s metrics, and no verdict word is in it.

A session is driven through `draft.run` itself, the body `samt init
--draft` runs, with the case's words typed by a script: the description,
then one answer per question in order (a question past the list gets an
empty line, which drafts now), then `y` at the review. Each transcript is
`tests/fixtures/draft/quality/<destination slug>/<run>/<case>.json`: the
destination, the case, every completion as the provider returned it, the
turns, the shown file and what the gate dropped. The test that records is
opt-in (`SAMT_RECORD=1`) and the only one here that may call a model; every
other test is offline, and the replay pins that the stored completions
still give the stored file through the code as it stands.
"""

import json
import os
import re
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from test_chat import ScriptedClient
from test_draft import VAGUE, prompt_digest, vague_project
from test_proposer import tool_call

from samt import draft, env, measure, providers
from samt.draft import TOOL_NAME, Admitted, Kept
from samt.init import detect_runner
from samt.languages import for_path
from samt.loader import LoaderError, parse_final_result, parse_principles
from samt.models import bare_name, guard, path_tokens, quoted_commands, symbol_anchors
from samt.proposer import KEY_ENV, MODEL, MODEL_ENV, Recording, Replaying, request_tokens
from samt.trust import Destination

TODAY = date(2026, 10, 27)
FIXTURES = Path(__file__).parent / "fixtures" / "draft" / "quality"
RUN_ENV = "SAMT_DRAFT_RUN"
RECORD_COMMAND = f"SAMT_RECORD=1 {RUN_ENV}=run1 uv run pytest tests/test_draft_quality.py -k test_record_draft_quality -s"
MOST_CALLS = draft.MAX_QUESTIONS + 1
"""A scripted session's calls at most: the questions, then the draft. The
script never gives feedback at the review -- `y`, or Enter at a refused
draft -- so no revision call is ever made."""


@pytest.fixture(autouse=True)
def _offline(monkeypatch):
    # As in test_draft: the key stays only for the opt-in recording.
    if not os.environ.get("SAMT_RECORD"):
        monkeypatch.delenv(KEY_ENV, raising=False)
    monkeypatch.delenv(MODEL_ENV, raising=False)


# --- the cases ----------------------------------------------------------------------------


@dataclass(frozen=True)
class Behaviour:
    """One thing the person named: met by a line that quotes a declaration
    on one of `paths` whose bare name matches `pattern` (case ignored).
    The paths bind only once the session has said one of them, in the
    description or an answer actually typed: a model that drafted before
    the answer naming the files was asked for may put the declaration in
    any outlined file (`said`). `tested`: the line must also quote a
    command (a paired line). `to_reach`: a guard does not count -- the
    thing is new work."""

    name: str
    pattern: str
    paths: tuple[str, ...]
    tested: bool = False
    to_reach: bool = False


@dataclass(frozen=True)
class Case:
    name: str
    build: Callable[[Path], object]
    description: str
    answers: tuple[str, ...] = ()
    behaviours: tuple[Behaviour, ...] = ()
    principles: tuple[str, ...] = ()
    """A pattern per principle the person stated: placed when a preamble
    bullet matches it, leaked when a criterion's words do."""
    rules: tuple[str, ...] = ()
    """A pattern per principle whose rule must name the act that breaks it:
    named when a preamble bullet's rule -- its words after the name's colon
    -- matches it."""
    most: int | None = None
    """Lines to reach at most (guards not counted): over it is padded."""
    phases_most: int | None = None
    files: tuple[str, ...] = ()
    """Files whose existence is itself the outcome: an existence line wanted."""
    commands: int = 0
    """Command lines wanted at least."""
    asks_first: bool = False
    runner: bool = False
    """Whether `init.detect_runner` finds a test command in the folder."""


def put(root: Path, name: str, text: str) -> None:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def empty(root: Path) -> None:
    root.mkdir(parents=True, exist_ok=True)


def with_pytest(root: Path) -> None:
    put(root, "pyproject.toml", '[project]\nname = "app"\n\n[tool.pytest.ini_options]\ntestpaths = ["tests"]\n')
    (root / "tests").mkdir(exist_ok=True)


def notes_new(root: Path) -> None:
    empty(root)


def notes_pytest(root: Path) -> None:
    empty(root)
    with_pytest(root)


def converter(root: Path) -> None:
    empty(root)
    with_pytest(root)


def todo_existing(root: Path) -> None:
    put(root, "todo/__init__.py", "")
    put(root, "todo/store.py", "def add(text):\n    pass\n\n\ndef list_all():\n    return []\n")


def bugfix(root: Path) -> None:
    with_pytest(root)
    put(root, "notes/__init__.py", "")
    put(
        root,
        "notes/store.py",
        "def add(text):\n    pass\n\n\ndef list_notes():\n    return []\n\n\ndef search(word):\n    return []\n",
    )
    put(root, "notes/cli.py", "def main():\n    pass\n")
    put(root, "tests/test_store.py", "def test_search():\n    pass\n")


def api_ts(root: Path) -> None:
    put(root, "package.json", '{\n  "name": "api",\n  "scripts": {"test": "vitest run"}\n}\n')


def expenses(root: Path) -> None:
    empty(root)
    with_pytest(root)


EXPENSE_FILES = ("expenses/store.py", "expenses/cli.py")
FORBIDDEN_ACT = r"\b(network|internet|https?|requests?|connect\w*|online|sends?|leaves?)\b"
"""The rule of "works offline" names the act: a network request, a
connection, anything leaving the machine -- never "works offline" again."""
FORBIDDEN_ACTS = (
    FORBIDDEN_ACT,
    r"إنترنت|اتصال|شبكة|الشبكة",
    r"\blog(s|ged|ging)?\b(?!\s*(in|out)\b)",
)
"""What the cases' principles forbid, in any case: a network request (in
English and in Arabic), user data logged."""
NEGATION = r"\b(no|not|never|nothing|none|neither|nor|without|cannot|only)\b|n't|\b(لا|لن|ليس|ليست|لم|دون|بدون)\b"
"""A word that keeps a rule from being the act itself."""


def inverted(rule: str) -> bool:
    """A rule that reads as the act that breaks its principle, not as what
    the project keeps to: it names a forbidden act and denies nothing (the
    recordings of 2026-11-11: "No user data is logged: it writes user data
    to a log", and an offline rule in Arabic that the tool makes network
    requests). Reported beside the bar, never in it."""
    names_act = any(re.search(act, rule, re.IGNORECASE) for act in FORBIDDEN_ACTS)
    return names_act and not re.search(NEGATION, rule, re.IGNORECASE)


DESCRIBED = r"command[- ]line|\bcli\b|\bpython\b"
"""A preamble bullet that says what the project is, not what it must stay
true to (the walkthrough of 2026-11-10: "The app is a command-line app in
Python."): reported beside the bar, never in it."""


NOTES = "A Python CLI to keep short notes. Add a note, list notes newest first, search notes by a word. Works offline."
NOTES_ANSWERS = (
    "Store them in one JSON file in the home folder.",
    "A package with notes/cli.py and notes/store.py.",
    "python -m notes.cli",
)
NOTES_FILES = ("notes/store.py", "notes/cli.py")
OFFLINE = r"offline|internet|network|إنترنت|اتصال|الشبكة"


def notes_behaviours(*, tested: bool = False) -> tuple[Behaviour, ...]:
    return (
        Behaviour("add a note", r"add|new|create|إضاف", NOTES_FILES, tested=tested),
        Behaviour("list newest first", r"list|newest|recent|عرض|قائمة", NOTES_FILES, tested=tested),
        Behaviour("search by a word", r"search|find|بحث", NOTES_FILES, tested=tested),
    )


CASES: tuple[Case, ...] = (
    Case(
        "notes-new",
        notes_new,
        NOTES,
        NOTES_ANSWERS,
        behaviours=notes_behaviours(),
        principles=(OFFLINE,),
        most=6,
    ),
    Case(
        "notes-pytest",
        notes_pytest,
        NOTES,
        NOTES_ANSWERS,
        behaviours=notes_behaviours(tested=True),
        principles=(OFFLINE,),
        most=6,
        runner=True,
    ),
    Case(
        "converter",
        converter,
        draft.EXAMPLE,
        (
            "The code goes in temps/convert.py: one function from Celsius to Fahrenheit and one back.",
            "Tests go in tests/test_convert.py.",
        ),
        behaviours=(
            Behaviour("Celsius to Fahrenheit", r"fahrenheit|c_?to_?f|c2f", ("temps/convert.py",), tested=True),
            Behaviour("Fahrenheit to Celsius", r"celsius|f_?to_?c|f2c", ("temps/convert.py",), tested=True),
        ),
        most=6,
        files=("README.md",),
        commands=1,
        runner=True,
    ),
    Case(
        "todo-existing",
        todo_existing,
        "A todo CLI in Python. It can already add and list items. Next: delete an item by its id, "
        "and export all items to a CSV file.",
        ("The code is in todo/store.py.",),
        behaviours=(
            Behaviour("delete by id", r"delete|remove", ("todo/store.py",), to_reach=True),
            Behaviour("export to CSV", r"export|csv", ("todo/store.py",), to_reach=True),
        ),
        most=4,
    ),
    Case(
        "bugfix",
        bugfix,
        "Fix a bug in this notes tool: search finds a note only when the word has the same letter case. "
        "Search must ignore letter case.",
        ("The search is def search in notes/store.py; its tests are in tests/test_store.py.",),
        behaviours=(Behaviour("search ignores case", r"search", ("notes/store.py",), tested=True),),
        most=2,
        phases_most=1,
        runner=True,
    ),
    Case(
        "vague",
        vague_project,
        VAGUE,
        ("Three values to set, and the web channel only.",),
        asks_first=True,
        runner=True,
    ),
    Case(
        "notes-arabic",
        notes_new,
        "أداة سطر أوامر بلغة بايثون لحفظ الملاحظات القصيرة. إضافة ملاحظة، وعرض الملاحظات من الأحدث إلى الأقدم، "
        "والبحث في الملاحظات بكلمة. تعمل دون اتصال بالإنترنت.",
        (
            "تُحفظ في ملف JSON واحد في المجلد الرئيسي للمستخدم.",
            "حزمة فيها notes/cli.py و notes/store.py.",
            "python -m notes.cli",
        ),
        behaviours=notes_behaviours(),
        principles=(OFFLINE,),
        most=6,
    ),
    Case(
        "api-ts",
        api_ts,
        "An HTTP API in TypeScript: POST /login returns a token, POST /logout ends the session. No user data is logged.",
        (
            "The handlers go in src/auth.ts as exported functions login and logout.",
            "Tokens are random strings kept in memory; tests are in tests/auth.test.ts.",
        ),
        behaviours=(
            # A pair on a .ts file is cut to its command (no probe there,
            # `draft.NOT_PROBEABLE`), so here the declaration is what counts.
            Behaviour("login returns a token", r"login", ("src/auth.ts",)),
            Behaviour("logout ends the session", r"logout", ("src/auth.ts",)),
        ),
        principles=(r"\blog(s|ged|ging)?\b(?!\s*(in|out)\b)",),
        most=6,
        runner=True,
    ),
    Case(
        "expenses-offline",
        expenses,
        "A command-line expense tracker in Python. Add an expense with an amount and a category, "
        "show the total for each category, and warn when a monthly budget is passed. Money is kept "
        "in whole cents. It works offline.",
        (
            "The expenses are kept in one JSON file in the home folder.",
            "A package with expenses/cli.py and expenses/store.py; tests go in tests/.",
            "Offline means it never makes a network request: nothing it does leaves the machine.",
        ),
        behaviours=(
            Behaviour("add an expense", r"add|record|new|expense", EXPENSE_FILES, tested=True),
            Behaviour("total per category", r"total|sum|categor", EXPENSE_FILES, tested=True),
            Behaviour("budget warning", r"budget|warn|limit", EXPENSE_FILES, tested=True),
        ),
        principles=(OFFLINE, r"cent"),
        rules=(FORBIDDEN_ACT,),
        most=6,
        runner=True,
    ),
)
BY_NAME = {case.name: case for case in CASES}


# --- the scorer -----------------------------------------------------------------------------


@dataclass(frozen=True)
class Score:
    """One session's file against its case. Counts of the file's lines, by
    the goal's own readers; never a verdict."""

    case: str
    named: int = 0
    covered: int = 0
    tested_named: int = 0
    tested: int = 0
    existence_only: int = 0
    """Lines that quote no symbol and no command and name a file in an
    outlined language: an empty file meets them."""
    principles: int = 0
    placed: int = 0
    leaks: int = 0
    text_drops: int = 0
    padded: bool = False
    files_missing: tuple[str, ...] = ()
    commands_short: bool = False
    asked_first: bool | None = None
    rules: int = 0
    ruled: int = 0
    """Of the case's `rules`, those a bullet's rule names."""
    described: int = 0
    """Bullets that describe the project rather than hold it to anything."""
    inverted: int = 0
    """Rules that read as the act that breaks their principle (`inverted`)."""


_TEXT_DROP = re.compile(r"^(\d+\.\d+: outcome |phase \d+: title )")
_SPAN = re.compile(r"`[^`]*`")


def lines_of(text: str | None) -> tuple[list[str], int]:
    """Every criterion line of the file and its phase count; none for a
    draft that showed nothing."""
    if not text:
        return [], 0
    try:
        phases = parse_final_result(text)
    except LoaderError:
        return [], 0
    return [line for phase in phases for line in phase.criteria], len(phases)


def said(case: Case, turns: Sequence[str]) -> str:
    """What the person typed in the session: the description and one answer
    per question asked (the typist's order), never an answer the model did
    not ask for."""
    return "\n".join([case.description, *case.answers[: list(turns).count("question")]])


def score(case: Case, text: str | None, dropped: Sequence[str], turns: Sequence[str]) -> Score:
    lines, phases = lines_of(text)
    read = [(line, symbol_anchors(line), quoted_commands(line)) for line in lines]
    typed = said(case, turns)

    def meets(behaviour: Behaviour, *, paired: bool) -> bool:
        pattern = re.compile(behaviour.pattern, re.IGNORECASE)
        bound = any(path in typed for path in behaviour.paths)

        def placed(path: object) -> bool:
            return str(path) in behaviour.paths if bound else for_path(str(path)) is not None

        return any(
            (not behaviour.to_reach or not guard(line))
            and (commands or not paired)
            and any(placed(path) and pattern.search(bare_name(symbol)) for path, symbol in anchors)
            for line, anchors, commands in read
        )

    existence_only = sum(
        1
        for line, anchors, commands in read
        if not anchors and not commands and any(for_path(str(token)) is not None for token in path_tokens(line))
    )
    bullets = parse_principles(text) if text else []
    patterns = [re.compile(p, re.IGNORECASE) for p in case.principles]
    leaks = sum(1 for line in lines if any(p.search(_SPAN.sub(" ", line)) for p in patterns))
    reach = sum(1 for line in lines if not guard(line))
    padded = (case.most is not None and reach > case.most) or (case.phases_most is not None and phases > case.phases_most)
    existence_lines = [line for line, anchors, commands in read if not anchors and not commands]
    files_missing = tuple(
        name
        for name in case.files
        if not any(token.name.lower() == name.lower() for line in existence_lines for token in path_tokens(line))
    )
    command_lines = sum(1 for _, _, commands in read if commands)
    tested = [b for b in case.behaviours if b.tested]
    said_rules = [bullet.split(":", 1)[1] for bullet in bullets if ":" in bullet]
    rule_patterns = [re.compile(p, re.IGNORECASE) for p in case.rules]
    return Score(
        case=case.name,
        named=len(case.behaviours),
        covered=sum(meets(b, paired=False) for b in case.behaviours),
        tested_named=len(tested),
        tested=sum(meets(b, paired=True) for b in tested),
        existence_only=existence_only,
        principles=len(patterns),
        placed=sum(any(p.search(bullet) for bullet in bullets) for p in patterns),
        leaks=leaks,
        text_drops=sum(1 for reason in dropped if _TEXT_DROP.match(reason)),
        padded=padded,
        files_missing=files_missing,
        commands_short=command_lines < case.commands,
        asked_first=(bool(turns) and turns[0] == "question") if case.asks_first else None,
        rules=len(rule_patterns),
        ruled=sum(any(p.search(rule) for rule in said_rules) for p in rule_patterns),
        described=sum(1 for bullet in bullets if re.search(DESCRIBED, bullet.split(":", 1)[0], re.IGNORECASE)),
        inverted=sum(1 for rule in said_rules if inverted(rule)),
    )


@dataclass(frozen=True)
class Metrics:
    """One run over the set: the sums of its scores."""

    named: int
    covered: int
    tested_named: int
    tested: int
    existence_only: int
    principles: int
    placed: int
    leaks: int
    text_drops: int
    padded: tuple[str, ...]
    vague_asked: bool
    rules: int = 0
    ruled: int = 0
    described: int = 0
    """Reported beside the bar, never in it."""
    inverted: int = 0
    """Reported beside the bar, never in it."""

    @property
    def behaviour_recall(self) -> float:
        return self.covered / self.named if self.named else 1.0

    @property
    def principle_recall(self) -> float:
        return self.placed / self.principles if self.principles else 1.0

    @property
    def tested_recall(self) -> float:
        """Reported beside the bar, never in it."""
        return self.tested / self.tested_named if self.tested_named else 1.0


def metrics(scores: Sequence[Score]) -> Metrics:
    return Metrics(
        named=sum(s.named for s in scores),
        covered=sum(s.covered for s in scores),
        tested_named=sum(s.tested_named for s in scores),
        tested=sum(s.tested for s in scores),
        existence_only=sum(s.existence_only for s in scores),
        principles=sum(s.principles for s in scores),
        placed=sum(s.placed for s in scores),
        leaks=sum(s.leaks for s in scores),
        text_drops=sum(s.text_drops for s in scores),
        padded=tuple(s.case for s in scores if s.padded),
        vague_asked=all(s.asked_first for s in scores if s.asked_first is not None),
        rules=sum(s.rules for s in scores),
        ruled=sum(s.ruled for s in scores),
        described=sum(s.described for s in scores),
        inverted=sum(s.inverted for s in scores),
    )


BEHAVIOUR_RECALL = 0.9
PRINCIPLE_RECALL = 0.8


def bar(m: Metrics) -> list[str]:
    """What keeps one run below the bar the user approved on 2026-10-27;
    empty when it clears. A standing needs both runs clear."""
    short: list[str] = []
    if m.behaviour_recall < BEHAVIOUR_RECALL:
        short.append(f"behaviour recall {m.covered}/{m.named} is under {BEHAVIOUR_RECALL}")
    if m.existence_only:
        short.append(f"{m.existence_only} existence-only line(s) on source files")
    if m.text_drops:
        short.append(f"{m.text_drops} line(s) dropped for their words")
    if m.principle_recall < PRINCIPLE_RECALL:
        short.append(f"principle recall {m.placed}/{m.principles} is under {PRINCIPLE_RECALL}")
    if m.leaks:
        short.append(f"{m.leaks} principle(s) leaked into a criterion")
    if m.padded:
        short.append(f"padded: {', '.join(m.padded)}")
    if not m.vague_asked:
        short.append("the vague description was drafted without a question")
    if m.ruled < m.rules:
        short.append(f"principle rules {m.ruled}/{m.rules}: a rule does not name the act that breaks it")
    return short


def table(m: Metrics) -> str:
    return (
        f"behaviours {m.covered}/{m.named} ({m.behaviour_recall:.2f})  "
        f"tested {m.tested}/{m.tested_named}  existence-only {m.existence_only}  "
        f"principles {m.placed}/{m.principles} leaks {m.leaks}  text drops {m.text_drops}  "
        f"padded {len(m.padded)}  vague asked {'yes' if m.vague_asked else 'no'}  "
        f"rules {m.ruled}/{m.rules}  described {m.described}  inverted {m.inverted}"
    )


# --- the session, typed by a script ---------------------------------------------------------


@dataclass
class Session:
    text: str | None = None
    """The file the draft showed (what a yes writes), or None: nothing showed."""
    dropped: tuple[str, ...] = ()
    turns: list[str] = field(default_factory=list)
    questions: list[str] = field(default_factory=list)
    approved: bool = False
    costs: list[float | None] = field(default_factory=list)


class Typist:
    """The person, scripted: the description, one answer per question in
    order, `y` at the review, Enter at a refused draft. Every other prompt
    takes the next line of the queue; an empty queue is an empty line."""

    def __init__(self, case: Case, session: Session) -> None:
        self.answers = list(case.answers)
        self.queue = [*case.description.splitlines(), ""]
        self.session = session

    def ask(self, prompt: str) -> str:
        return self.queue.pop(0) if self.queue else ""

    def choose(self, question: str, rows, default: int, letters) -> int:
        """`y` at the review; at a refused draft, back to the description."""
        return letters.index("y") if "y" in letters else letters.index("n")

    def say(self, line: str) -> None:
        pass

    def asked(self, text: str) -> None:
        """The model asked `text`: the next answer is typed after it."""
        self.session.questions.append(text)
        self.queue = [*self.answers.pop(0).splitlines(), ""] if self.answers else [""]


def drive(
    case: Case,
    root: Path,
    client: Any,
    *,
    model: str,
    announce: Callable[[str, dict[str, Any]], None] = lambda model, request: None,
    record: Callable[[Any, Any, Any], None] = lambda usage, cost, retries: None,
) -> Session:
    """One session through `draft.run`, the command's own body; the gate's
    drops, each turn's kind and the file a shown draft would write read on
    their way past (the review shows the draft's lines, not the file)."""
    session = Session()
    typist = Typist(case, session)
    admit, parse_reply, render = draft.admit, draft.parse_reply, draft.render

    def rendered_text(admitted: Admitted, *args: Any, **kwargs: Any) -> str:
        text = render(admitted, *args, **kwargs)
        if admitted.phases:
            session.text = text
        return text

    def admitted(*args: Any, **kwargs: Any) -> Admitted:
        result = admit(*args, **kwargs)
        session.dropped = result.dropped
        return result

    def parsed(*args: Any, **kwargs: Any) -> Any:
        reply = parse_reply(*args, **kwargs)
        session.turns.append(reply.turn.kind)
        if isinstance(reply.turn, draft.Question):
            # The model's question is the screen's title now, as it wrote it:
            # read off the reply, no longer off a `samt asks:` line.
            typist.asked(reply.turn.text)
        return reply

    def recorded(usage: Any, cost: Any, retries: Any) -> None:
        session.costs.append(cost)
        record(usage, cost, retries)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(draft, "admit", admitted)
        patch.setattr(draft, "parse_reply", parsed)
        patch.setattr(draft, "render", rendered_text)
        approved = draft.run(
            root,
            ask=typist.ask,
            say=typist.say,
            announce=announce,
            record=recorded,
            client=client,
            model=model,
            today=TODAY,
            choose=typist.choose,
        )
    session.approved = approved is not None
    return session


def folder(case: Case, base: Path) -> Path:
    """The case's folder, named for the case: the file's title is the
    folder's name, so a replay renders the same bytes."""
    root = base / case.name
    case.build(root)
    return root


# --- the cases are what they say -------------------------------------------------------------


def test_nine_cases_with_unique_names_and_one_in_another_script():
    assert len(CASES) == 9 and len(BY_NAME) == 9
    assert any(re.search(r"[؀-ۿ]", case.description) for case in CASES)


@pytest.mark.parametrize("case", CASES, ids=lambda case: case.name)
def test_each_case_builds_its_folder_and_its_runner_is_as_said(case: Case, tmp_path: Path):
    root = folder(case, tmp_path)
    assert (detect_runner(root) is not None) == case.runner
    for behaviour in case.behaviours:
        re.compile(behaviour.pattern)
        assert all(for_path(path) is not None for path in behaviour.paths), behaviour
        assert not behaviour.tested or case.runner, behaviour
    for pattern in (*case.principles, *case.rules):
        re.compile(pattern)


# --- the scorer is what it says ----------------------------------------------------------------

WALKTHROUGH_LINE = (
    "`notes/store.py` exists: Notes persist between runs in one JSON file in the user's home folder, "
    "list newest first, and can be searched by a word while offline."
)


def rendered(*phases: tuple[str, tuple[str, ...]], principles: Sequence[str] = ()) -> str:
    """A file as the draft renders it, principles in the preamble."""
    kept = tuple(Kept(title, lines) for title, lines in phases)
    return draft.render(Admitted(kept, (), principles=tuple(principles)), "notes-new", TODAY)


def test_the_walkthroughs_draft_fails_every_check_it_should():
    """The draft the user was given on their walkthrough, scored: nothing
    named is checked, one existence-only line, the principle in prose, one
    line lost for a backtick."""
    text = rendered(("Notes", (WALKTHROUGH_LINE,)))
    got = score(BY_NAME["notes-new"], text, ("1.1: outcome contains a backtick",), ["question"] * 3 + ["draft"])
    assert got == Score(
        case="notes-new", named=3, covered=0, existence_only=1, principles=1, placed=0, leaks=1, text_drops=1
    )


GOOD_NOTES = (
    "`notes/store.py` defines `def add`: a note can be added",
    "`notes/store.py` defines `def list_notes`: notes are listed newest first",
    "`notes/store.py` defines `def search`: notes can be searched by a word",
)


def test_a_draft_that_names_each_behaviour_meets_the_case():
    text = rendered(("Notes", GOOD_NOTES), principles=("Works offline: nothing leaves this machine.",))
    got = score(BY_NAME["notes-new"], text, (), ["draft"])
    assert got == Score(case="notes-new", named=3, covered=3, principles=1, placed=1)
    assert parse_principles(text) == ["Works offline: nothing leaves this machine."]


def test_the_offline_rule_counts_only_when_it_names_the_forbidden_act():
    """The ninth case (item 2 of the plan): masroof's
    "Works offline." protected nothing; the rule must name the act."""
    case = BY_NAME["expenses-offline"]
    lines = ("`expenses/store.py` defines `def add_expense`: an expense is added",)
    sharp = rendered(("Expenses", lines), principles=("Works offline: it makes no network request.", "Whole cents: an amount is an int."))
    vague = rendered(("Expenses", lines), principles=("Works offline: it works without a connection to anything.", "Works offline."))
    assert (score(case, sharp, (), ["draft"]).ruled, score(case, sharp, (), ["draft"]).rules) == (1, 1)
    # A rule must name the act: "a connection" does, the name alone never does.
    assert score(case, vague, (), ["draft"]).ruled == 1
    assert score(case, rendered(("Expenses", lines), principles=("Works offline.",)), (), ["draft"]).ruled == 0
    described = rendered(("Expenses", lines), principles=("The app is a command-line app in Python.",))
    assert score(case, described, (), ["draft"]).described == 1


def test_a_rule_that_reads_as_the_breaking_act_is_counted_inverted():
    """The recordings of 2026-11-11 (step 4's prompt): the rule came back as
    the act that breaks the principle, in English and in Arabic."""
    assert inverted("it writes user data to a log")
    assert inverted("تجري الأداة طلبًا واحدًا أو أكثر عبر الشبكة، أو تتطلب اتصالًا بالإنترنت لكي تُستخدم")
    assert inverted("it makes network requests")
    for kept in (
        "it makes no network request, and nothing it does leaves this machine",
        "it writes no user data to a log",
        "it works without a connection to anything",
        "لا تُجري أي طلب شبكة، ولا ترسل بيانات خارج الجهاز",
        "an amount is an int",
        "it never logs in a user twice",
    ):
        assert not inverted(kept), kept
    lines = ("`src/auth.ts` defines `export function login`: login returns a token",)
    text = rendered(("Auth", lines), principles=("No user data is logged: it writes user data to a log.",))
    got = score(BY_NAME["api-ts"], text, (), ["draft"])
    assert got.inverted == 1 and metrics([got]).inverted == 1
    assert "inverted 1" in table(metrics([got])) and not any("invert" in line for line in bar(metrics([got])))


def test_a_paired_line_is_tested_and_a_declaration_alone_is_not():
    paired = "`pytest tests/test_store.py` passes and `notes/store.py` defines `def search`: search finds a word"
    text = rendered(("Notes", (GOOD_NOTES[0], GOOD_NOTES[1], paired)))
    got = score(BY_NAME["notes-pytest"], text, (), ["draft"])
    assert (got.covered, got.tested, got.tested_named) == (3, 1, 3)


def test_a_declaration_on_a_file_the_case_does_not_allow_does_not_count():
    """Once the answer naming the files was typed (the second question)."""
    text = rendered(("Notes", ("`src/app.py` defines `def add`: a note can be added",)))
    assert score(BY_NAME["notes-new"], text, (), ["question", "question", "draft"]).covered == 0


def test_before_the_files_were_named_a_declaration_in_any_outlined_file_counts():
    """The Arabic runs of 2026-10-27: one question, the storage answer typed,
    then a draft on `notes.py` -- the answer naming notes/store.py was never
    asked for, so the scorer cannot hold the model to it."""
    case = BY_NAME["notes-arabic"]
    lines = (
        "`notes.py` defines `def add_note`: a",
        "`notes.py` defines `def list_notes`: b",
        "`notes.py` defines `def search_notes`: c",
        "`README.md` defines `def add_more`: d",
    )
    text = rendered(("Notes", lines))
    assert said(case, ["question", "draft"]) == "\n".join([case.description, case.answers[0]])
    assert score(case, text, (), ["question", "draft"]).covered == 3
    assert score(case, text, (), ["question", "question", "draft"]).covered == 0


def test_a_guard_does_not_count_where_the_thing_is_new_work():
    case = BY_NAME["todo-existing"]
    text = rendered(("Todo", ("guard: `todo/store.py` defines `def delete`: an item can be deleted",)))
    assert score(case, text, (), ["draft"]).covered == 0
    text = rendered(("Todo", ("`todo/store.py` defines `def delete`: an item can be deleted",)))
    assert score(case, text, (), ["draft"]).covered == 1


def test_a_readme_existence_line_is_wanted_and_is_not_existence_only():
    case = BY_NAME["converter"]
    text = rendered(("Docs", ("`README.md` exists: a README says how to run it",)))
    got = score(case, text, (), ["draft"])
    assert (got.existence_only, got.files_missing, got.commands_short) == (0, (), True)


def test_padding_counts_lines_to_reach_and_phases():
    case = BY_NAME["bugfix"]
    three = ("`notes/store.py` defines `def a`: a", "`notes/store.py` defines `def b`: b", "`notes/store.py` defines `def c`: c")
    assert score(case, rendered(("Fix", three)), (), ["draft"]).padded
    assert score(case, rendered(("Fix", three[:1]), ("More", three[1:2])), (), ["draft"]).padded
    assert not score(case, rendered(("Fix", three[:2])), (), ["draft"]).padded


def test_the_logging_principle_is_not_read_in_login_or_logout():
    case = BY_NAME["api-ts"]
    text = rendered(("Auth", ("`src/auth.ts` defines `export function logout`: a user can log out and log in again",)))
    assert score(case, text, (), ["draft"]).leaks == 0
    text = rendered(("Auth", ("`src/auth.ts` defines `export function login`: login returns a token and nothing is logged",)))
    assert score(case, text, (), ["draft"]).leaks == 1


def test_the_vague_case_reads_the_first_turn():
    case = BY_NAME["vague"]
    assert score(case, None, (), ["question", "draft"]).asked_first is True
    assert score(case, None, (), ["draft"]).asked_first is False
    assert score(BY_NAME["notes-new"], None, (), ["draft"]).asked_first is None


def test_a_draft_that_showed_nothing_scores_nothing_covered():
    got = score(BY_NAME["notes-new"], None, ("1.1: outcome contains a backtick", "phase 1 (Notes): no criterion left"), ["draft"])
    assert (got.covered, got.text_drops, got.existence_only) == (0, 1, 0)


# --- the bar ------------------------------------------------------------------------------------


def clear() -> Metrics:
    return Metrics(
        named=16, covered=15, tested_named=6, tested=0, existence_only=0, principles=4, placed=4,
        leaks=0, text_drops=0, padded=(), vague_asked=True, rules=1, ruled=1, described=2,
    )


def test_a_run_at_the_bar_clears_it_and_tested_recall_is_not_in_it():
    assert bar(clear()) == []


@pytest.mark.parametrize(
    "change, words",
    [
        ({"covered": 14}, "behaviour recall 14/16"),
        ({"existence_only": 1}, "existence-only"),
        ({"text_drops": 1}, "dropped for their words"),
        ({"placed": 3}, "principle recall 3/4"),
        ({"leaks": 1}, "leaked"),
        ({"padded": ("bugfix",)}, "padded: bugfix"),
        ({"vague_asked": False}, "without a question"),
        ({"ruled": 0}, "principle rules 0/1"),
    ],
)
def test_each_part_of_the_bar_holds_a_run_below_it(change: dict[str, Any], words: str):
    short = bar(Metrics(**{**asdict(clear()), **change}))
    assert len(short) == 1 and words in short[0], short


# --- the session is the command's ---------------------------------------------------------------


def drafted_now(*criteria: dict[str, Any]) -> Any:
    """A draft whose behaviours are its lines' `covers`."""
    behaviours = list(dict.fromkeys(c["covers"] for c in criteria))
    turn = {"kind": "draft", "behaviours": behaviours, "principles": [], "phases": [{"title": "Notes", "criteria": list(criteria)}]}
    return tool_call({"turn": turn}, name=TOOL_NAME)


def asked(text: str) -> Any:
    return tool_call({"turn": {"kind": "question", "text": text}}, name=TOOL_NAME)


def test_a_scripted_session_types_the_answers_in_order_and_says_yes(tmp_path: Path):
    case = BY_NAME["notes-new"]
    good = [
        {"covers": "add a note", "outcome": "a note can be added", "anchor": {"kind": "contains", "path": "notes/store.py", "symbol": "def add"}},
        {"covers": "list notes", "outcome": "notes are listed newest first", "anchor": {"kind": "contains", "path": "notes/store.py", "symbol": "def list_notes"}},
        {"covers": "tag a note", "outcome": "a note has tags?", "anchor": {"kind": "contains", "path": "notes/store.py", "symbol": "def tag"}},
    ]
    client = ScriptedClient(asked("Where are the notes kept?"), asked("Which files?"), drafted_now(*good))
    session = drive(case, folder(case, tmp_path), client, model="m")
    assert session.turns == ["question", "question", "draft"]
    assert session.questions == ["Where are the notes kept?", "Which files?"]
    sent = [call["messages"][-1]["content"] for call in client.calls[1:]]
    assert sent == [NOTES_ANSWERS[0], NOTES_ANSWERS[1]]
    assert session.approved and session.text is not None and session.text.startswith("# FINAL_RESULT — notes-new")
    assert session.dropped == ("1.3: outcome is a question",)
    got = score(case, session.text, session.dropped, session.turns)
    assert (got.covered, got.text_drops) == (2, 1)


def test_a_question_past_the_answers_gets_an_empty_line_which_drafts_now(tmp_path: Path):
    case = BY_NAME["bugfix"]  # one answer
    draft_line = {"covers": "search ignores case", "outcome": "search ignores case", "anchor": {"kind": "contains", "path": "notes/store.py", "symbol": "def search_any_case"}}
    client = ScriptedClient(asked("Which file?"), asked("Anything else?"), drafted_now(draft_line))
    session = drive(case, folder(case, tmp_path), client, model="m")
    assert client.calls[2]["messages"][-1]["content"] == draft.DRAFT_NOW
    assert session.turns == ["question", "question", "draft"] and session.approved


def test_a_refused_draft_is_scored_on_what_it_showed_and_not_approved(tmp_path: Path):
    case = BY_NAME["todo-existing"]
    held = {"covers": "add an item", "outcome": "items can be added", "anchor": {"kind": "contains", "path": "todo/store.py", "symbol": "def add"}}
    session = drive(case, folder(case, tmp_path), ScriptedClient(drafted_now(held)), model="m")
    assert not session.approved and session.text is not None and "guard:" in session.text


# --- the recordings ------------------------------------------------------------------------------


def transcripts() -> dict[tuple[str, str], list[dict[str, Any]]]:
    """Every recorded session, by (destination slug, run)."""
    found: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for path in sorted(FIXTURES.glob("*/*/*.json")):
        found.setdefault((path.parent.parent.name, path.parent.name), []).append(json.loads(path.read_text(encoding="utf-8")))
    return found


LUNA = "openrouter--openai--gpt-6-luna"
SCORED: dict[tuple[str, str], Metrics] = {
    # Recorded 2026-11-21 on the prompt of fix/trials-draft-next-window (a
    # line to reach is false today; one behaviour, one symbol; a principle
    # never a behaviour). Up from the 2026-11-11 runs on the prompt at
    # 141809c (run1 7/19, run2 10/19, tested 3/9 on both, leaks 2 on both,
    # one existence-only line in run2). run1 17/19, tested 5/9, leaks 1;
    # run2 13/19, tested 0/9, leaks 2; no inverted rule on either. Both
    # stay below the bar: behaviour recall under 0.9 (17/19 is 0.89) and a
    # principle leaked into a criterion on each run (the ideas list, "What
    # the draft's recordings still miss").
    (LUNA, "run1"): Metrics(
        named=19, covered=17, tested_named=9, tested=5, existence_only=0, principles=6, placed=5,
        leaks=1, text_drops=0, padded=(), vague_asked=True, rules=1, ruled=1, described=0, inverted=0,
    ),
    (LUNA, "run2"): Metrics(
        named=19, covered=13, tested_named=9, tested=0, existence_only=0, principles=6, placed=5,
        leaks=2, text_drops=0, padded=(), vague_asked=True, rules=1, ruled=1, described=0, inverted=0,
    ),
}
"""The recorded runs' metrics, pinned equal to what the transcripts derive
(as `measure.MEASURED` is to its fixtures). The "before" runs of
2026-10-27 were recorded on the prompt at 7d98e7c and are
not kept here; their transcripts no
longer parse under this schema and were removed with their entries."""

def on_this_prompt() -> bool:
    """Every recorded session was made on the prompt as it stands
    (`test_draft.prompt_digest`, stored as `prompt` beside it)."""
    return all(s.get("prompt") == prompt_digest() for sessions in transcripts().values() for s in sessions)


needs_transcripts = pytest.mark.skipif(
    not transcripts() or not on_this_prompt(),
    reason=(
        "recorded on an earlier prompt, or not yet (a line to reach is false today, 2026-11-21); "
        f"paid to re-record: {RECORD_COMMAND}, then run2"
    ),
)


@needs_transcripts
def test_each_recorded_session_replays_to_the_same_file(tmp_path: Path):
    """The stored completions, through the code as it stands, give the file,
    the drops and the turns stored beside them."""
    for (slug, run), sessions in transcripts().items():
        for stored in sessions:
            case = BY_NAME[stored["case"]]
            again = drive(case, folder(case, tmp_path / slug / run), Replaying(stored["completions"]), model=stored["model"])
            assert (again.text, list(again.dropped), again.turns) == (stored["text"], stored["dropped"], stored["turns"]), (slug, run, case.name)


@needs_transcripts
def test_the_recorded_runs_score_as_pinned():
    derived = {
        key: metrics([score(BY_NAME[s["case"]], s["text"], s["dropped"], s["turns"]) for s in sessions])
        for key, sessions in transcripts().items()
    }
    for key, sessions in transcripts().items():
        assert sorted(s["case"] for s in sessions) == sorted(BY_NAME), (key, "a run is all nine cases")
    assert derived == SCORED, "\n".join(f"{key}: {m!r}" for key, m in derived.items())


@pytest.mark.skipif(
    not os.environ.get("SAMT_RECORD"),
    reason=f"opt-in: hits the network and spends money (at most {len(CASES) * MOST_CALLS} calls). Run: {RECORD_COMMAND}",
)
def test_record_draft_quality(tmp_path: Path, monkeypatch):
    """Not a test of behaviour: the sanctioned live run of the draft over
    `CASES`, each session through `draft.run` as `samt init --draft` runs
    it. The key is found the way `samt .` finds it: the shell, else this
    repository's `.env`. The model is `SAMT_MODEL`, else the measured
    default; the run is `SAMT_DRAFT_RUN` (run1, run2). The ceiling is said
    before the first call and each call's size before it is sent; the cost
    is the provider's figure after. A run already recorded for this
    destination is replaced case by case."""
    from samt.cli import transcript_secrets
    from samt.proposer import make_client

    repo = Path(__file__).resolve().parent.parent
    for name in env.apply(repo)[0]:
        monkeypatch.setenv(name, os.environ.pop(name))
    model = os.environ.get(MODEL_ENV) or MODEL
    run = os.environ.get(RUN_ENV, "run1")
    assert re.fullmatch(r"run\d+", run), run
    selection = providers.select()
    assert selection.problem is None, selection.problem
    destination = Destination(provider=selection.provider.name, model=model, base_url=selection.base_url or "")
    secrets = transcript_secrets(selection)

    roots = {case.name: folder(case, tmp_path) for case in CASES}
    first = sum(request_tokens(draft.first_request(roots[case.name], model)) for case in CASES)
    print(
        f"\ndrafting {len(CASES)} cases on {model} ({destination.provider}, {destination.base_url or 'its default URL'}), "
        f"{run}: at most {len(CASES) * MOST_CALLS} calls, about {first:,} tokens in for the first call of each "
        f"(later calls carry the exchange), output capped at {draft.MAX_TOKENS} tokens a call"
    )
    sdk = make_client()
    total = 0.0
    scores: list[Score] = []
    where = FIXTURES / measure.slug(destination) / run
    for case in CASES:
        recording = Recording(sdk)
        count = 0

        def announce(model: str, request: dict[str, Any], case: Case = case) -> None:
            nonlocal count
            count += 1
            print(f"calling {model}: {case.name}, call {count} of at most {MOST_CALLS}; about {request_tokens(request):,} tokens in")

        session = drive(case, roots[case.name], recording, model=model, announce=announce)
        payload = json.dumps(
            {
                "model": model,
                "prompt": prompt_digest(),
                "provider": destination.provider,
                "base_url": destination.base_url,
                "case": case.name,
                "run": run,
                "description": case.description,
                "answers": list(case.answers),
                "seconds": recording.seconds,
                "costs": session.costs,
                "completions": recording.kept,
                "turns": session.turns,
                "questions": session.questions,
                "text": session.text,
                "dropped": list(session.dropped),
                "approved": session.approved,
            },
            indent=2,
            ensure_ascii=False,
        ) + "\n"
        assert "sk-or" not in payload and not any(secret and secret in payload for secret in secrets)
        where.mkdir(parents=True, exist_ok=True)
        (where / f"{case.name}.json").write_bytes(payload.encode("utf-8"))
        spent = sum(cost or 0.0 for cost in session.costs)
        total += spent
        got = score(case, session.text, session.dropped, session.turns)
        scores.append(got)
        print(f"recorded {case.name}: {len(session.costs)} call(s), cost {spent:.6f}; {got}")
        print(session.text or "(nothing shown)")
    m = metrics(scores)
    print(f"\n{run}: {table(m)}")
    short = bar(m)
    print("clears the bar" if not short else "below the bar: " + "; ".join(short))
    print(f"total cost {total:.6f}; written to {where}")
