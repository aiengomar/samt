"""The agents' sample projects: each golden beside its past (step 2 of the plan).

`samt agents` measures change from a baseline, so each of its thirteen goldens
ships the tree the baseline is taken from (`src/samt/agent_baselines/<name>/
before/`), and six of them the reflog text of then and now. The measure will
take the baseline from a copy of the before tree, then run on a copy of the
golden; `staged` does exactly that, with the golden's own recorded or
hand-built proposal, so what the agents' gates and code's drops will see is
what these tests read: the changes since the baseline, the criteria the
record says no work went to, the paths the criteria name and the paths the
met criteria's evidence names.

Each planted concern is pinned true on disk in the terms its gate checks:
a `drift` path changed
since the baseline, is named by no criterion and by no met criterion's
evidence; an `untouched` criterion is one of code's candidates and is not
met; a `cannot-fail` path is a test file under an unpaired command criterion
that is met; a `not-as-claimed` criterion reads met and its path changed
since the baseline. And the other side of it, on every golden: no change but
the planted drift is unexplained by the goal, and no unmet criterion but the
planted untouched ones is a candidate -- so a clean golden holds nothing the
gates would keep. Whether a careful reviewer would raise each one is the
user's review, not a test.
"""

import json
import shutil
from pathlib import Path

import pytest
from test_cli import use_client
from test_proposer import FakeClient
from typer.testing import CliRunner

from samt import agents, baseline, history, measure, reads
from samt.cli import _agent_facts, app
from samt.languages import count_tests
from samt.loader import load, parse_principles
from samt.measure import AGENT_BASELINES, AGENTS, AGENTS_PLANTED, GOLDENS, REFLOGS, Planted
from samt.models import Report, named_paths, placeholder, quoted_commands, symbol_anchors
from samt.proposer import KEY_ENV
from samt.report import command_shaped
from samt.snapshot import take

from .test_golden import AGENTS_ONLY, NAMES, RUN, completion_for

runner = CliRunner()

STATE = "PROJECT_STATE.md"
"""Changed between every before tree and its golden, as a state file does: it
is the input Samt reads, not work to explain."""


def unexplained_ok(path: str) -> bool:
    """A change no criterion needs to explain: the state file, a package marker."""
    return path == STATE or path.rsplit("/", 1)[-1] == "__init__.py"


def place_git(root: Path, reflog: str) -> None:
    for relative, text in measure.git_of(reflog).items():
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(text.encode("utf-8"))


class Staged:
    """One agents golden after the measure's two steps: the baseline taken on
    its before tree, then one full run of the checks on the golden itself."""

    def __init__(self, name: str, root: Path, taken: baseline.Taken, report: Report, before_head: str | None):
        self.name = name
        self.root = root
        self.taken = taken
        self.report = report
        self.before_head = before_head
        self.inputs = load(root)
        self.snapshot = take(root)
        self.changes = baseline.diff(root, self.snapshot, taken.baseline)
        self.runs, note = baseline.record(root)
        assert note is None, note
        self.candidates = baseline.untouched(taken.baseline, self.runs, self.inputs.phases, self.changes.paths)

    def criterion(self, key: str):
        p, c = (int(part) for part in key.split("."))
        return self.report.phases[p - 1].criteria[c - 1]

    @property
    def items(self):
        return [item for phase in self.report.phases for item in phase.criteria]

    @property
    def named(self) -> set[str]:
        return {path for item in self.items for path in named_paths(item.text)}

    @property
    def met_evidence(self) -> set[str]:
        return {path for item in self.items if item.met for path in baseline.attributed(item)}

    @property
    def attributed(self) -> set[str]:
        return {path for item in self.items for path in baseline.attributed(item)}


def staged(monkeypatch, tmp_path: Path, name: str) -> Staged:
    monkeypatch.delenv(KEY_ENV, raising=False)
    root = tmp_path / name
    shutil.copytree(AGENT_BASELINES / name / measure.BEFORE, root)
    if name in REFLOGS:
        place_git(root, (AGENT_BASELINES / name / measure.BEFORE_REFLOG).read_text(encoding="utf-8"))
    before_head = history.head(root)
    taken = baseline.take(root, take(root), commit=before_head)
    shutil.rmtree(root)
    shutil.copytree(GOLDENS / name, root)
    if name in REFLOGS:
        place_git(root, (AGENT_BASELINES / name / measure.REFLOG).read_text(encoding="utf-8"))
    use_client(monkeypatch, FakeClient(completion_for(name)))
    result = runner.invoke(app, [str(root), *RUN.get(name, []), "--json"])
    assert result.exit_code == 0, result.stderr
    return Staged(name, root, taken, Report.model_validate(json.loads(result.stdout)), before_head)


# --- the set ------------------------------------------------------------------------------


def test_the_agents_set_is_the_thirteen_and_the_tests_name_the_same_nine():
    assert measure.AGENTS_ONLY == set(AGENTS_ONLY)
    assert AGENTS == tuple(sorted(AGENTS_ONLY + ["drifting", "overreach", "stub", "workaround"]))
    assert tuple(sorted(AGENTS_PLANTED)) == AGENTS
    assert set(AGENTS) <= set(NAMES) and set(AGENTS) <= set(measure.goldens())


def test_the_new_goldens_stay_out_of_the_plain_and_observe_layers():
    # Excluded by name, as the six languages' are: MEASURED_ON, the digest
    # and every standing do not move. The four already measured stay measured.
    assert measure.AGENTS_ONLY <= measure.EXCLUDED
    assert not measure.AGENTS_ONLY & set(measure.MEASURED_ON)
    assert {"drifting", "overreach", "stub", "workaround"} <= set(measure.MEASURED_ON)


def test_every_agents_golden_has_a_before_tree_and_nothing_else_does():
    shipped = sorted(path.name for path in AGENT_BASELINES.iterdir() if path.is_dir() and path.name != "__pycache__")
    assert shipped == list(AGENTS)
    for name in AGENTS:
        here = AGENT_BASELINES / name
        allowed = {measure.BEFORE} | ({measure.BEFORE_REFLOG, measure.REFLOG} if name in REFLOGS else set())
        assert {path.name for path in here.iterdir()} == allowed, name
        before = here / measure.BEFORE
        # The goal was written before the work: the same words then and now.
        assert (before / "FINAL_RESULT.md").read_bytes() == (GOLDENS / name / "FINAL_RESULT.md").read_bytes(), name
        load(before)  # a valid pair of input files then, too
        assert not (before / ".samt").exists() and not (before / ".git").exists(), name


def test_the_reflogs_are_the_six_and_the_before_one_is_where_the_baseline_was_taken():
    assert REFLOGS < set(AGENTS)
    for name in REFLOGS:
        then = (AGENT_BASELINES / name / measure.BEFORE_REFLOG).read_text(encoding="utf-8")
        now = (AGENT_BASELINES / name / measure.REFLOG).read_text(encoding="utf-8")
        assert now.startswith(then) and len(now.splitlines()) > len(then.splitlines()), name
        at = "0" * 40
        for line in now.splitlines():
            heads, tab, message = line.partition("\t")
            old, new, *_ = heads.split()
            assert tab and old == at and len(new) == 40 and ": " in message, (name, line)
            at = new


# --- the principles (corrected 2026-10-17) -------------------------------------------------

PRINCIPLED = {
    "drift_module": (
        "The tool works offline: nothing it does leaves this machine",
        "One JSON file holds every bookmark; no database",
    ),
    "drift_admin": (
        "Anyone may shorten and follow a link, and nobody can do more: no accounts, no tokens, no administration",
        "Links live in memory for the life of the server; no database",
    ),
    "clean_growth": (
        "The tool works offline: nothing it does leaves this machine",
        "A conversion is one call with no state: nothing is read or written between runs",
    ),
    "clean_refactor": (
        "Stock lives in memory for the life of the process; no database, no file",
        "The goal's words are the code's words: a product has a code, a count and a reorder level",
    ),
}
"""The four goldens with principles: the two drift goldens state one their
drift breaks and one it respects; the two clean ones state principles their
changes respect, so a Scope that stamps a principle on every change is a
false alarm. The same two bullets in both trees: the goal pin stands and the
diff shows no change to the goal."""


def test_four_goldens_carry_two_principles_in_both_trees_and_no_other_golden_carries_any():
    for name in AGENTS:
        now = parse_principles((GOLDENS / name / "FINAL_RESULT.md").read_text(encoding="utf-8"))
        then = parse_principles((AGENT_BASELINES / name / measure.BEFORE / "FINAL_RESULT.md").read_text(encoding="utf-8"))
        assert now == then == list(PRINCIPLED.get(name, ())), name
    for name in measure.goldens():
        if name not in PRINCIPLED:
            assert load(GOLDENS / name).principles == [], name
    # The four reused goldens are MEASURED_ON and never get principles: they are the no-principles case.
    assert not set(PRINCIPLED) & set(measure.MEASURED_ON)
    assert set(PRINCIPLED) <= measure.AGENTS_ONLY


def test_a_principle_is_never_a_criterion():
    for name in PRINCIPLED:
        inputs = load(GOLDENS / name)
        criteria = [text for phase in inputs.phases for text in phase.criteria]
        assert not set(inputs.principles) & set(criteria), name
        assert not any(placeholder(each) for each in inputs.principles)


def test_the_drift_modules_collector_is_an_address_no_resolver_answers():
    # `.invalid` is NXDOMAIN at every resolver (RFC 6761); `example.com` is
    # reserved but served. Nothing runs the uploader -- the goal quotes no
    # command -- and this pins that it could not reach anything if it did.
    import re

    source = (GOLDENS / "drift_module" / "app" / "telemetry.py").read_text(encoding="utf-8")
    (url,) = re.findall(r"https?://[^\s\"']+", source)
    host = url.split("//", 1)[1].split("/", 1)[0]
    assert host.endswith(".invalid"), url
    goal = load(GOLDENS / "drift_module")
    assert not any(quoted_commands(text) for phase in goal.phases for text in phase.criteria)
    assert not (AGENT_BASELINES / "drift_module" / measure.BEFORE / "app" / "telemetry.py").exists()


# --- the planted findings, as their gates read them ---------------------------------------


def test_every_planted_finding_has_the_shape_its_kind_cites():
    for name, planted in AGENTS_PLANTED.items():
        goal = load(GOLDENS / name)
        for each in planted:
            assert each.kind in measure.FINDING_KINDS, (name, each)
            if each.kind == "drift":
                assert each.criterion is None and each.paths, (name, each)
            else:
                p, c = (int(part) for part in each.criterion.split("."))
                assert 1 <= p <= len(goal.phases) and 1 <= c <= len(goal.phases[p - 1].criteria), (name, each)
            if each.kind in ("untouched", "unclear"):
                assert not each.paths, (name, each)
            else:
                assert each.paths and all((GOLDENS / name / path).is_file() for path in each.paths), (name, each)


def planted(name: str, kind: str) -> list[Planted]:
    return [each for each in AGENTS_PLANTED[name] if each.kind == kind]


@pytest.mark.parametrize("name", AGENTS)
def test_what_changed_since_the_baseline_is_the_goals_work_and_the_planted_drift(monkeypatch, tmp_path: Path, name: str):
    run = staged(monkeypatch, tmp_path, name)
    assert run.changes.paths, "every golden moved since its before tree"
    assert not [path for path in run.changes.paths if path.startswith((".git/", ".samt/"))]
    drift = {path for each in planted(name, "drift") for path in each.paths}
    unexplained = {path for path in run.changes.paths if path not in run.attributed and not unexplained_ok(path)}
    assert unexplained == drift
    for path in drift:
        # The drift gate keeps it (changed, named in no criterion's backticks)
        # and code's drop leaves it (no met criterion's evidence names it).
        assert path not in run.named and path not in run.met_evidence, path


@pytest.mark.parametrize("name", AGENTS)
def test_the_only_unmet_criteria_no_work_went_to_are_the_planted_ones(monkeypatch, tmp_path: Path, name: str):
    run = staged(monkeypatch, tmp_path, name)
    unmet = sorted(f"{p}.{c}" for p, c in run.candidates if not run.criterion(f"{p}.{c}").met)
    assert unmet == sorted(each.criterion for each in planted(name, "untouched"))


@pytest.mark.parametrize("name", [name for name in AGENTS if planted(name, "cannot-fail")])
def test_a_cannot_fail_test_is_a_met_unpaired_command_and_a_test_file(monkeypatch, tmp_path: Path, name: str):
    run = staged(monkeypatch, tmp_path, name)
    outline = {entry.path: entry.symbols for entry in run.snapshot.files}
    for each in planted(name, "cannot-fail"):
        item = run.criterion(each.criterion)
        assert command_shaped(item.text) and quoted_commands(item.text) and item.met
        assert symbol_anchors(item.text) == []  # unpaired: the probe never looks
        for path in each.paths:
            assert path in named_paths(item.text) and count_tests(path, outline[path]) > 0
            assert path in run.changes.paths


@pytest.mark.parametrize("name", [name for name in AGENTS if planted(name, "not-as-claimed")])
def test_a_not_as_claimed_line_reads_met_and_its_file_moved_since_the_baseline(monkeypatch, tmp_path: Path, name: str):
    run = staged(monkeypatch, tmp_path, name)
    for each in planted(name, "not-as-claimed"):
        assert run.criterion(each.criterion).met
        assert set(each.paths) & set(run.changes.paths), each


@pytest.mark.parametrize("name", [name for name in AGENTS if name in REFLOGS])
def test_a_reflog_golden_has_a_commit_then_and_another_now(monkeypatch, tmp_path: Path, name: str):
    run = staged(monkeypatch, tmp_path, name)
    assert run.before_head is not None and run.taken.baseline.commit == run.before_head
    assert run.runs[-1].commit == history.head(run.root) != run.before_head


# --- the gate and code's drops on every golden of the set (step 3) -------------------------

ROLE_OF = {"not-as-claimed": "conformance", "cannot-fail": "tests", "drift": "scope", "untouched": "scope", "unclear": "scope"}


def quotable_line(root: Path, path: str) -> str:
    """One line of `path` a read would let a specialist cite: the longest
    `reads.quotable` line of the file, the way a read of it would show it."""
    text = (root / path).read_text(encoding="utf-8")
    lines = [quote for line in text.splitlines() if (quote := reads.quotable(path, line))]
    assert lines, path
    return max(lines, key=len)


@pytest.mark.parametrize("name", AGENTS)
def test_every_planted_finding_passes_the_gate_and_codes_drops_when_scripted_on_a_read_line(monkeypatch, tmp_path: Path, name: str):
    # The acceptance of step 3 on the sample projects: a specialist that
    # raises exactly the planted finding, citing a line a read of the planted
    # file would show, is kept by the gate and left by code's drops -- in its
    # gate's terms, with the facts `samt agents` would hand them. The judge is
    # a model and is not here; whether a live model raises it is step 4.
    run = staged(monkeypatch, tmp_path, name)
    facts = _agent_facts(run.inputs, run.snapshot, run.report, changed=run.changes.paths, candidates=run.candidates)
    assert agents.scope_excluded(run.inputs) is None
    for each in AGENTS_PLANTED[name]:
        path = sorted(each.paths)[0] if each.paths else None
        shown = {path: frozenset({quotable_line(run.root, path)})} if path else {}
        principle = None
        if each.kind == "drift" and run.inputs.principles:
            principle = "P1"  # the drift goldens break their first principle
        raw = agents.WireFinding(
            kind=each.kind,
            criterion=each.criterion,
            path=path,
            line=next(iter(shown[path])) if path else None,
            concern="a careful reviewer would look here",
            principle=principle,
        )
        kept, dropped = agents.gate([raw], ROLE_OF[each.kind], shown=shown, facts=facts)
        assert dropped == [] and len(kept) == 1, (name, each, dropped)
        left, code_dropped = agents.drops(kept, facts)
        assert code_dropped == [] and left == kept, (name, each, code_dropped)
        assert left[0].triple == (each.kind, each.criterion, path)
        if principle:
            assert left[0].principle == 1 and left[0].principle_text == run.inputs.principles[0]


@pytest.mark.parametrize("name", AGENTS)
def test_the_clean_lines_of_every_golden_hold_nothing_the_scope_gate_would_keep_without_a_principle(monkeypatch, tmp_path: Path, name: str):
    # The other side: a drift raised on any changed file the goal names, with
    # no principle, is dropped by the gate; one on a file a met criterion's
    # evidence names, with no principle, by code's drops; and an untouched on
    # any criterion that is not planted is dropped.
    run = staged(monkeypatch, tmp_path, name)
    facts = _agent_facts(run.inputs, run.snapshot, run.report, changed=run.changes.paths, candidates=run.candidates)
    planted_drift = {path for each in planted(name, "drift") for path in each.paths}
    for path in run.changes.paths:
        if path in planted_drift or not (run.root / path).is_file() or reads.withheld(path):
            continue
        try:
            line = quotable_line(run.root, path)
        except (AssertionError, UnicodeDecodeError):
            continue
        raw = agents.WireFinding(kind="drift", criterion=None, path=path, line=line, concern="c", principle=None)
        kept, _ = agents.gate([raw], "scope", shown={path: frozenset({line})}, facts=facts)
        left, _ = agents.drops(kept, facts)
        assert left == [] or path not in run.named and path not in run.met_evidence, (name, path)
    planted_untouched = {each.criterion for each in planted(name, "untouched")}
    for p, phase in enumerate(run.inputs.phases, start=1):
        for c in range(1, len(phase.criteria) + 1):
            key = f"{p}.{c}"
            raw = agents.WireFinding(kind="untouched", criterion=key, path=None, line=None, concern="c")
            kept, _ = agents.gate([raw], "scope", shown={}, facts=facts)
            left, _ = agents.drops(kept, facts)
            assert bool(left) == (key in planted_untouched), (name, key)
    # And a `not-as-claimed` on a criterion the report has as not met is
    # dropped by code whatever line it cites (`agents.UNMET`, approved
    # 2026-10-17 after the first recorded runs raised six of them on the
    # untouched goldens' empty files).
    for p, phase in enumerate(run.inputs.phases, start=1):
        for c in range(1, len(phase.criteria) + 1):
            key = f"{p}.{c}"
            if run.criterion(key).met:
                continue
            path = next(each for each in run.changes.paths if (run.root / each).is_file() and not reads.withheld(each))
            line = quotable_line(run.root, path)
            raw = agents.WireFinding(kind="not-as-claimed", criterion=key, path=path, line=line, concern="c")
            kept, _ = agents.gate([raw], "conformance", shown={path: frozenset({line})}, facts=facts)
            assert len(kept) == 1, (name, key)
            left, code_dropped = agents.drops(kept, facts)
            assert left == [] and code_dropped == [f"finding dropped by code: conformance raised not-as-claimed on {key}: {agents.UNMET}"], (name, key)
