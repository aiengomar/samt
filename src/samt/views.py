"""The derived views inside `samt watch`: the report, re-arranged, never
re-judged. `distance` is the one behind `shift+d`: how far the goal is. `state` is
the one behind `shift+s`: PROJECT_STATE.md's Done lines beside what the report
found for each. `contradictions` is the one behind `!`: each CONTRADICTED as
the Done line on one side, the disk on the other, and the gap between them.
`home` is the pane the window opens on: where the project stands, Start here,
and "Needs you" in three groups -- the checks', the agents' and the person's
own -- from the report, the goal and what the window passes in (`Facts`).

Nothing here decides anything. A view is built from the objects the session
already holds — `Session.report` and `Session.inputs` — and every number on it
is a count of words the report already printed. For the distance view:

- **A phase's label is the report's** (`report.phase_label`: complete,
  current, later), from `PhaseReport.complete` and `Report.current_phase`.
- **A criterion falls into one of three buckets by its tag**, and the tag is
  `report.tag`'s, the one word the report prints between a criterion's number
  and its text. *Met* is `[met]`. *Not met* is `[NOT met]`: a claim failed.
  *Unexamined* is every other tag — not run, not proposed, dropped, command
  not claimed, placeholder — the criteria no verdict decided, listed by tag
  beneath the counts so the bucket never hides why. Three buckets, never two:
  folding unexamined into either side would turn "we did not look" into a
  number about the project.
- **The bar is a picture of the counts and never their only home.** One bar,
  for the current phase, three segments, no percentage — a single number
  would hide how much is unknown. Every non-zero count gets at least one cell,
  and the counts are printed beside it in words, so a terminal too narrow for
  the bar loses the picture and keeps the numbers.

For the state and contradiction views, one more source and one rule about it:

- **A Done line is laid beside the claims the verifier's own join ties to
  it.** The report ties a Done line to a claim in one place — a CONTRADICTED
  result's `contradicted_item` — so to put anything else beside a line the
  view has to ask the verifier's rules (`verifier.names` for placement:
  the path-shaped tokens of the line against every path the claim's
  evidence names; `verifier.joins` for the accusation: the same tokens
  against the paths its checks failed outright on, the one join
  `_contradicted_item` applies). It must be those rules and not a look-alike: a line
  showing VERIFIED beside it under a join that would never have contradicted
  it would be a lie about what the verifier can see. The words placed are the
  tree's — a claim's verdict, its criterion, its statement, the verifier's
  detail for a failed check — and a CONTRADICTED claim lands only on the line
  the report accused. The view never says "confirmed": a claim naming the
  same file as a Done line is not a claim about the line.
- **A line the join cannot reach is said so.** `[unexamined]` (the tree's
  tag) is a line whose files no claim named; `[names no file]` is a line with
  no path-shaped token in it — the verifier can never contradict it, whatever
  the disk says. That is the count-drift limit the ideas list records, put
  where the person writing the line will see it. Neither is a verdict.
- **After a run the lines are sorted by the worst word beside each, worst
  first.** `state` lays them out in sections (`SECTIONS`): CONTRADICTED,
  UNVERIFIED, VERIFIED, UNEXAMINED, NAMES NO FILE — five and never four, since
  a line whose worst claim is UNVERIFIED belongs to neither of its neighbours
  (rule 3). A line's section is `section_of`: its worst mark's verdict, else
  its tag. Each section has a heading with its count, its rows sorted by the
  first path the line names, and a fold after `SECTION_SHOW` rows; each row
  (`Entry`) is a fixed-width status cell — the worst verdict and how many
  claims carry it, `unexamined`, or `no file` — a fold glyph, and the line as
  written; opened, it lists the paths it names and one short line per claim.
  The summary line at the top (`summary_line`) carries every section's count,
  zero or not, and the one clause the view has to say. Before a run the lines
  are laid out as rows with no claim beside them and nothing is sorted.
- **The gap is the path both sides name.** A contradiction is one Done line,
  one claim, and the token the join matched between them; the view styles
  that token on both sides and invents nothing about why.

Like `tree.py`, this module imports `models`, `report` (for its tags and its
label — the words, so they cannot drift), `tree` (for `Part`, `Mark` and
`Tally`) and, for the join only, `verifier` — never the proposer, the CLI, or
a widget library. `text` and `rows_text` render a view as plain lines for
tests and for anyone without a screen; the window styles the same parts by
kind, and lays a row's two sides side by side when it is wide enough.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Collection, Iterable, Sequence
from dataclasses import dataclass, replace
from pathlib import PurePosixPath
from typing import Protocol

from samt.models import (
    checked_words,
    Claim,
    ClaimResult,
    AnyEvidence,
    ContainsEvidence,
    FileExistsEvidence,
    Inputs,
    PhaseReport,
    Report,
    SealedTestEvidence,
    TestPassesEvidence,
    Verdict,
    guard,
)
from samt.report import (
    failed_details,
    CLAIM_INDENT,
    COMMAND_NOT_CLAIMED,
    CRITERION_INDENT,
    DETAIL_INDENT,
    DROPPED,
    GUARD_BROKEN,
    GUARD_HOLDS,
    MET,
    MODEL_WROTE,
    NOT_MET,
    NOT_PROPOSED,
    NOT_RUN,
    PLACEHOLDER_TAG,
    SYMBOL_NOT_CLAIMED,
    criteria_counts,
    phase_label,
    phase_lines,
    phase_title,
    tag,
    trim_title,
)
from samt.report import render_text as report_text
from samt.report import summary_line as checks_line
from samt.tree import UNEXAMINED, Mark, Part, Tally
from samt.verifier import failed_paths, names, path_tokens, same_tail

Line = tuple[Part, ...]
"""One line of a view as styled runs (`tree.Part`). Kinds used here, beyond
the tree's: `met`, `not_met`, `complete`, `current`, `later`, `phase`,
`done` (a Done line's own words), `gap` (the path both sides of a
contradiction name), `names_no_file`."""

Row = tuple[tuple[Line, ...], tuple[Line, ...]]
"""One entry of a two-sided view: the lines of its left side and of its right.
The window puts them side by side when it is wide enough, else left above
right; `rows_text` always stacks them."""

NAMES_NO_FILE = "[names no file]"
"""The tag on a Done line with no path-shaped token: the verifier's join
cannot reach it, so it can never be contradicted, whatever the disk says. A
fact about the join, not a verdict, and not approval."""

UNEXAMINED_TAGS: tuple[str, ...] = (
    NOT_RUN,
    NOT_PROPOSED,
    DROPPED,
    COMMAND_NOT_CLAIMED,
    SYMBOL_NOT_CLAIMED,
    PLACEHOLDER_TAG,
)
"""Every tag the report gives a criterion that is neither met nor not met: no
verdict decided it. The order is the order the breakdown lists them in."""

MAX_CELLS = 40
"""The bar's width in a wide terminal; wider says nothing more."""

MIN_CELLS = 10
"""Below this the bar is dropped and the counts stand alone."""

CELL = {"met": "#", "not_met": "x", "unexamined": "?"}
"""One character per segment, distinct under NO_COLOR."""

BLOCK_CELL = {"met": "█", "not_met": "▒", "unexamined": "░"}
"""The same three segments in block characters, for the bar above the report
(`overview`): full, medium and light shade, still distinct under NO_COLOR."""

STRIP_GLYPH = {"complete": "✓", "current": "▸", "later": "·"}
"""One glyph per phase label in the strip above the report, keyed by
`report.phase_label`'s word: the report's label picks the glyph, nothing else
does."""

MODEL_CALL = "1 model call"
NO_MODEL_CALL = "no model call"
"""What `shift+c` costs, as the window says it: a check calls the model
once, or -- on a goal code checks end to end (`cli.needs_a_model`) -- not at
all."""


def no_run(price: str = MODEL_CALL) -> str:
    """The line every screen shows before the first check, with its price."""
    return f"not checked yet -- shift+c checks ({price})"


NO_RUN = no_run()
NO_PROJECT = "the project has not been read yet"


# --- the counts -------------------------------------------------------------------


@dataclass(frozen=True)
class Counts:
    """One phase's criteria by the report's tag. Counts, not a verdict."""

    met: int = 0
    not_met: int = 0
    unexamined: int = 0
    tags: tuple[tuple[str, int], ...] = ()
    """The unexamined criteria by their report tag, non-zero entries only, in
    `UNEXAMINED_TAGS` order. Sums to `unexamined`."""

    @property
    def total(self) -> int:
        return self.met + self.not_met + self.unexamined

    def parts(self) -> Line:
        """`met 1  not met 2  unexamined 1` as styled runs; a zero is dim."""
        runs: list[Part] = []
        for kind, word, count in (
            ("met", "met", self.met),
            ("not_met", "not met", self.not_met),
            ("unexamined", "unexamined", self.unexamined),
        ):
            if runs:
                runs.append(("  ", "sep"))
            runs.append((f"{word} {count}", kind if count else "note"))
        return tuple(runs)

    def tag_parts(self) -> Line:
        """`unexamined: 1 [not run: pass --run-tests], 2 [not proposed]` —
        why no verdict decided them, in the report's own tags."""
        runs: list[Part] = [("unexamined: ", "note")]
        for index, (word, count) in enumerate(self.tags):
            if index:
                runs.append((", ", "sep"))
            runs.append((f"{count} {word}", "unexamined"))
        return tuple(runs)

    @staticmethod
    def of(phase: PhaseReport) -> "Counts":
        # A guard is in none of the three buckets: it is watched, not
        # counted (`Guards` counts it apart).
        tags = Counter(tag(criterion) for criterion in phase.criteria if not guard(criterion.text))
        by_tag = tuple((word, tags[word]) for word in UNEXAMINED_TAGS if tags[word])
        return Counts(
            met=tags[MET],
            not_met=tags[NOT_MET],
            unexamined=sum(count for _, count in by_tag),
            tags=by_tag,
        )

    def __add__(self, other: "Counts") -> "Counts":
        """Two phases' counts as one: each bucket summed, the tags merged in
        `UNEXAMINED_TAGS` order. Still counts of the report's words."""
        merged = Counter(dict(self.tags)) + Counter(dict(other.tags))
        return Counts(
            met=self.met + other.met,
            not_met=self.not_met + other.not_met,
            unexamined=self.unexamined + other.unexamined,
            tags=tuple((word, merged[word]) for word in UNEXAMINED_TAGS if merged[word]),
        )


def overall(report: Report) -> Counts:
    """Every criterion of the goal by its tag: the phases' counts summed."""
    total = Counts()
    for phase in report.phases:
        total = total + Counts.of(phase)
    return total


@dataclass(frozen=True)
class Guards:
    """One phase's `guard:` lines by the report's tag — `[guard holds]`,
    `[guard BROKEN]`, or any tag that means nobody looked. Kept apart from
    `Counts` and drawn in no bar: a guard is watched, never progress."""

    hold: int = 0
    broken: int = 0
    unexamined: int = 0

    @property
    def total(self) -> int:
        return self.hold + self.broken + self.unexamined

    def words(self) -> str:
        return f"guards: {self.hold} hold  {self.broken} BROKEN  {self.unexamined} unexamined"

    def parts(self) -> Line:
        """`guards: 1 hold  1 BROKEN  0 unexamined` as styled runs: a hold in
        the met tone, a break in the not-met tone, a zero dim."""
        runs: list[Part] = [("guards: ", "note")]
        for kind, word, count in (
            ("met", "hold", self.hold),
            ("not_met", "BROKEN", self.broken),
            ("unexamined", "unexamined", self.unexamined),
        ):
            if len(runs) > 1:
                runs.append(("  ", "sep"))
            runs.append((f"{count} {word}", kind if count else "note"))
        return tuple(runs)

    @staticmethod
    def of(phase: PhaseReport) -> "Guards":
        tags = Counter(tag(criterion) for criterion in phase.criteria if guard(criterion.text))
        hold, broken = tags[GUARD_HOLDS], tags[GUARD_BROKEN]
        return Guards(hold=hold, broken=broken, unexamined=sum(tags.values()) - hold - broken)

    def __add__(self, other: "Guards") -> "Guards":
        return Guards(
            hold=self.hold + other.hold,
            broken=self.broken + other.broken,
            unexamined=self.unexamined + other.unexamined,
        )


def guards_overall(report: Report) -> Guards:
    """Every `guard:` line of the goal by its tag: the phases' guards summed."""
    total = Guards()
    for phase in report.phases:
        total = total + Guards.of(phase)
    return total


def segments(counts: Counts, cells: int) -> tuple[int, int, int]:
    """How many cells each of the three segments gets out of `cells`.

    Every non-zero count gets one cell first, so nothing that exists can
    vanish; the rest is shared in proportion by largest remainder, so the
    cells always sum to `cells`. Needs `cells` >= the number of non-zero
    counts, which `MIN_CELLS` guarantees.
    """
    values = (counts.met, counts.not_met, counts.unexamined)
    if counts.total == 0 or cells <= 0:
        return (0, 0, 0)
    floor = [1 if value else 0 for value in values]
    spare = cells - sum(floor)
    exact = [value * spare / counts.total for value in values]
    shares = [int(x) for x in exact]
    left = spare - sum(shares)
    for index in sorted(range(3), key=lambda i: exact[i] - shares[i], reverse=True)[:left]:
        shares[index] += 1
    total = tuple(floor[i] + shares[i] for i in range(3))
    return total  # type: ignore[return-value]


def bar(counts: Counts, cells: int, glyphs: dict[str, str] = CELL) -> Line:
    """`[####xx?]`, one run per segment, in the segment's kind; `glyphs` says
    which character draws each segment (`CELL` or `BLOCK_CELL`)."""
    runs: list[Part] = [("[", "sep")]
    for kind, width in zip(("met", "not_met", "unexamined"), segments(counts, cells)):
        if width:
            runs.append((glyphs[kind] * width, kind))
    runs.append(("]", "sep"))
    return tuple(runs)


def cells_for(width: int) -> int:
    """The bar's width for a screen `width` columns wide: the indent and the
    brackets come off, `MAX_CELLS` caps it, and under `MIN_CELLS` there is
    no bar at all (0)."""
    cells = min(MAX_CELLS, width - 4)
    return cells if cells >= MIN_CELLS else 0


# --- the distance view --------------------------------------------------------------


def distance(report: Report | None, inputs: Inputs | None, width: int, price: str = MODEL_CALL) -> list[Line]:
    """The phases as a timeline — label, counts, and the bar on the current
    one — or, before any run, the goal as written with no count at all."""
    if report is None:
        return _goal_only(inputs, price)
    cells = cells_for(width)
    lines: list[Line] = [
        (
            (
                "distance: each phase's criteria counted by the report's tag -- "
                f"met is {MET}, not met is {NOT_MET}, unexamined is any other tag "
                "(no verdict decided it)",
                "note",
            ),
        ),
    ]
    reached = report.current_phase is None
    if reached:
        count = len(report.phases)
        noun = "phase" if count == 1 else "phases"
        lines.append(((f"goal reached: all {count} {noun} complete", "complete"),))
    # The whole goal first — the same bar and counts the overview strip shows,
    # so this screen is never poorer than the summary above it.
    total = overall(report)
    words = _counts_line(total, guards_overall(report))
    goal_cells = cells_for(width - len("".join(run for run, _ in words)) - 2)
    if goal_cells:
        lines.append((*bar(total, goal_cells, BLOCK_CELL), ("  ", "sep"), *words))
    else:
        lines.append(words)
    if not reached:
        legend = (
            "the bar above is the whole goal, the one under the current phase is that "
            "phase; no percentage: "
            + "  ".join(
                f"{BLOCK_CELL[kind]} {word}"
                for kind, word in (
                    ("met", "met"),
                    ("not_met", "not met"),
                    ("unexamined", "unexamined"),
                )
            )
        )
        if not cells:
            legend = "the window is too narrow for a bar; the counts are the same numbers"
        lines.append(((legend, "note"),))
        if guards_overall(report).total:
            lines.append((("a `guard:` line is watched, not counted: in no bucket and no bar", "note"),))
    for phase in report.phases:
        current = phase.number == report.current_phase
        label = phase_label(phase, current)
        counts = Counts.of(phase)
        guards = Guards.of(phase)
        lines.append(())
        heading: list[Part] = [(f"Phase {phase.number} -- {phase_title(phase)}", "phase")]
        if not reached:
            # Said once above when the goal is reached, not once per phase.
            heading += [("  ", "sep"), (f"[{label}]", label)]
        lines.append(tuple(heading))
        # A complete phase is its heading and nothing else; the current
        # phase, any phase with a not-met or unexamined count, and any phase
        # with a broken guard open.
        if not (current or counts.not_met or counts.unexamined or guards.broken):
            continue
        lines.append((("  ", "sep"), *counts.parts()))
        if current and cells:
            lines.append((("  ", "sep"), *bar(counts, cells, BLOCK_CELL)))
        if counts.tags:
            lines.append((("  ", "sep"), *counts.tag_parts()))
        if guards.total:
            lines.append((("  ", "sep"), *guards.parts()))
    return lines


def _counts_line(counts: Counts, guards: Guards) -> Line:
    """The counts beside a goal-wide bar: the three buckets, then the guards
    when there are any, apart -- never inside the bar."""
    words = counts.parts()
    if guards.total:
        words = (*words, ("   ", "sep"), *guards.parts())
    return words


def _goal_only(inputs: Inputs | None, price: str = MODEL_CALL) -> list[Line]:
    if inputs is None:
        return [((NO_PROJECT, "note"),)]
    lines: list[Line] = [((no_run(price), "note"),)]
    for number, phase in enumerate(inputs.phases, start=1):
        count = len(phase.criteria)
        noun = "criterion" if count == 1 else "criteria"
        lines.append(())
        lines.append(((f"Phase {number} -- {trim_title(number, phase.title)}", "phase"),))
        lines.append(((f"  {count} {noun} -- not checked yet", "note"),))
    return lines


# --- the overview above the report: the phase strip and the distribution bar --------


def strip(report: Report) -> Line:
    """Every phase as one glyph and its number: `✓ 1  ✓ 2  ▸ 3  · 4`. The glyph
    is `STRIP_GLYPH` of the report's own label for the phase (`phase_label`:
    complete, current, later), and the run's kind is that label."""
    runs: list[Part] = []
    for phase in report.phases:
        label = phase_label(phase, phase.number == report.current_phase)
        if runs:
            runs.append(("  ", "sep"))
        runs.append((f"{STRIP_GLYPH[label]} {phase.number}", label))
    return tuple(runs)


NOT_CHECKED = "not checked"
"""What the overview says of every phase before a run: nothing has been
judged, so no glyph and no label."""


def overview(
    report: Report | None, inputs: Inputs | None, width: int, compact: bool = False
) -> list[Line]:
    """What sits above the banner on the report screen.

    Before a run: one line per phase, its number and trimmed title, and
    `NOT_CHECKED` — no glyph, no bar. After a run: one line per phase led by
    `STRIP_GLYPH` of the report's label for it, then one line holding the
    three-segment bar over every criterion of the goal (`overall`) with the
    three counts beside it in words — no percentage. `compact` folds the
    per-phase lines into `strip` (one line) for a short window. The counts
    are reserved before the bar is measured, so a narrow window loses cells
    and never a number; under `MIN_CELLS` there is no bar at all.
    """
    if report is None:
        if inputs is None:
            return []
        if compact:
            numbers = "  ".join(str(n) for n in range(1, len(inputs.phases) + 1))
            return [((numbers, "phase"), ("   ", "sep"), (NOT_CHECKED, "note"))]
        return [
            (
                (f"  {number}  {trim_title(number, phase.title)}", "phase"),
                ("   ", "sep"),
                (NOT_CHECKED, "note"),
            )
            for number, phase in enumerate(inputs.phases, start=1)
        ]
    lines: list[Line] = []
    if compact:
        lines.append(strip(report))
    else:
        for phase in report.phases:
            label = phase_label(phase, phase.number == report.current_phase)
            lines.append(
                ((f"{STRIP_GLYPH[label]} {phase.number}  {phase_title(phase)}", label),)
            )
    counts = overall(report)
    words = _counts_line(counts, guards_overall(report))
    cells = cells_for(width - len("".join(run for run, _ in words)) - 2)
    if cells:
        lines.append((*bar(counts, cells, BLOCK_CELL), ("  ", "sep"), *words))
    else:
        lines.append(words)
    return lines


# --- the outline behind the report body: the same lines, nested, folded ------------


@dataclass(frozen=True)
class Node:
    """One line of the report body with the lines nested under it. The line is
    `report.py`'s, byte for byte; `open` is only how the screen starts."""

    line: str
    children: tuple["Node", ...] = ()
    open: bool = True
    key: tuple = ()
    """Where the node sits — `("phase", 2)`, `("criterion", 2, 1)`,
    `("claim", 2, 1, 0)`, `("detail", 2, 1, 0, 0)` — so a refresh can find
    what the reader opened or closed by hand."""


def outline(report: Report | None, inputs: Inputs | None, wrote: Collection[tuple] = ()) -> list[Node]:
    """The report body as phases with their criteria, claims and details
    nested by `report.py`'s own indentation grammar (`CRITERION_INDENT`,
    `CLAIM_INDENT`, `DETAIL_INDENT`). After a run the current phase is open
    and every other phase starts folded to its heading; before a run, the
    goal as written, every phase open. `flat` gives the lines back in order,
    exactly as `phase_lines` / `goal_lines` printed them -- with `details`'
    `the model wrote:` line beneath each claim whose key is in `wrote`, and
    only there (step 16 of the plan: Enter on a claim's
    verdict line opens what `--details` adds to it)."""
    if report is not None:
        return [
            _nest(
                phase_lines(phase, phase.number == report.current_phase, details=bool(wrote), once=True),
                phase.number,
                phase.number == report.current_phase,
                wrote,
            )
            for phase in report.phases
        ]
    if inputs is None:
        return []
    nodes: list[Node] = []
    for number, phase in enumerate(inputs.phases, start=1):
        criteria = tuple(
            Node(f"  {number}.{c} {text}", key=("criterion", number, c))
            for c, text in enumerate(phase.criteria, start=1)
        )
        nodes.append(
            Node(f"Phase {number} -- {trim_title(number, phase.title)}", criteria, True, ("phase", number))
        )
    return nodes


def wrote_keys(report: Report | None) -> frozenset[tuple]:
    """The outline's claims that `--details` gives a line of their own --
    the model's sentence, where it is not code's words (`report.MODEL_WROTE`)
    -- by the key `_nest` gives each: the claims Enter opens on."""
    if report is None:
        return frozenset()
    keys = set()
    for phase in report.phases:
        for c, criterion in enumerate(phase.criteria, start=1):
            for k, result in enumerate(criterion.results):
                if result.claim.statement != checked_words(result.claim):
                    keys.add(("claim", phase.number, c, k))
    return frozenset(keys)


def _nest(lines: list[str], number: int, open: bool, wrote: Collection[tuple] = ()) -> Node:
    criteria: list[tuple[str, list[tuple[str, list[str]]]]] = []
    for line in lines[1:]:
        indent = len(line) - len(line.lstrip(" "))
        if indent == CRITERION_INDENT:
            criteria.append((line, []))
        elif indent == CLAIM_INDENT:
            criteria[-1][1].append((line, []))
        elif indent == DETAIL_INDENT:
            if line.lstrip(" ").startswith(MODEL_WROTE):
                # `--details`' line: only beneath a claim opened for it.
                if ("claim", number, len(criteria), len(criteria[-1][1]) - 1) not in wrote:
                    continue
            criteria[-1][1][-1][1].append(line)
        else:
            raise ValueError(f"not a line of phase_lines: {line!r}")
    children = tuple(
        Node(
            criterion,
            tuple(
                Node(
                    claim,
                    tuple(
                        Node(detail, key=("detail", number, c, k, i))
                        for i, detail in enumerate(details)
                    ),
                    True,
                    ("claim", number, c, k),
                )
                for k, (claim, details) in enumerate(claims)
            ),
            True,
            ("criterion", number, c),
        )
        for c, (criterion, claims) in enumerate(criteria, start=1)
    )
    return Node(lines[0], children, open, ("phase", number))


def flat(nodes: Iterable[Node]) -> list[str]:
    """Every line of an outline in order, a blank line between phases: what
    `watch.body` prints. The fold hides lines; it never rewrites one."""
    out: list[str] = []

    def walk(node: Node) -> None:
        out.append(node.line)
        for child in node.children:
            walk(child)

    for index, node in enumerate(nodes):
        if index:
            out.append("")
        walk(node)
    return out


# --- a text rendering ---------------------------------------------------------------


def text(lines: Iterable[Line]) -> list[str]:
    """Each line's runs joined: the plain text the window styles."""
    return ["".join(run for run, _ in line) for line in lines]


# --- the state view: Done lines beside what the report found ------------------------


@dataclass(frozen=True)
class DoneLine:
    """One Done line of PROJECT_STATE.md and what the report holds about it."""

    index: int
    text: str
    names: tuple[str, ...]
    """The path-shaped tokens the verifier's join finds in the line; empty
    means the join can never reach it."""

    marks: tuple[Mark, ...] = ()
    """The claims the join ties to it, worst first — the tree's own unit."""

    @property
    def tag(self) -> str | None:
        if not self.names:
            return NAMES_NO_FILE
        if not self.marks:
            return UNEXAMINED
        return None

    def left(self) -> tuple[Line, ...]:
        lines: list[Line] = [(("> ", "sep"), (self.text, "done"))]
        if self.names:
            lines.append((("names: ", "note"), (", ".join(self.names), "note")))
        return tuple(lines)

    def right(self) -> tuple[Line, ...]:
        if not self.names:
            return (
                ((NAMES_NO_FILE, "names_no_file"),),
                (("no path in the line, so the verifier can never contradict it", "note"),),
            )
        if not self.marks:
            return (
                ((UNEXAMINED, "unexamined"),),
                (("no claim's evidence names its files (not approval)", "note"),),
            )
        # The tally, then one short line per claim — verdict, criterion,
        # subject. The claim's sentence and the failed checks' details are
        # the tree's and the `!` screen's; a row is a glance, not a reading.
        lines: list[Line] = [Tally.of(self.marks).parts("claims")]
        lines.extend(mark.short_parts() for mark in self.marks)
        return tuple(lines)

    def row(self) -> Row:
        return self.left(), self.right()


def results_of(report: Report) -> list[ClaimResult]:
    """Every claim's result, in the report's order."""
    return [
        result
        for phase in report.phases
        for criterion in phase.criteria
        for result in criterion.results
    ]


def _mark(result: ClaimResult) -> Mark:
    return Mark(
        verdict=result.verdict,
        criterion=(result.claim.phase, result.claim.criterion),
        statement=result.claim.statement,
        failed=tuple(failed_details(result)),
        subject=subject_of(result.claim),
    )


def subject_of(claim: Claim) -> str:
    """The one thing a claim's evidence points at: a `contains` text when it
    has one (the symbol), else a `file_exists` path, else the command."""
    for evidence in claim.evidence:
        if isinstance(evidence, ContainsEvidence):
            return evidence.text
    for evidence in claim.evidence:
        if isinstance(evidence, FileExistsEvidence):
            return evidence.path
    for evidence in claim.evidence:
        if isinstance(evidence, TestPassesEvidence):
            return " ".join(evidence.argv)
    for evidence in claim.evidence:
        if isinstance(evidence, SealedTestEvidence):
            return "sealed test"
    return ""


def done_lines(done: list[str], report: Report | None, *, casefold: bool = False) -> list[DoneLine]:
    """Every Done line with the claims the verifier's join ties to it.

    A CONTRADICTED claim lands on the line the report named — the first with
    that text, which is the one `_contradicted_item` returned — and nowhere
    else: the accusation is the report's, and it accused one line. Any other
    claim lands on every line that `names` one of its files — placement,
    not accusation: a claim beside a line is not a claim about the line.
    Marks are sorted worst first, the tree's order. `casefold` is the disk's
    answer the report was made under (`loader.casefolds`), so a placement
    here is one the verifier's join would make.
    """
    placed: dict[int, list[Mark]] = defaultdict(list)
    for result in results_of(report) if report is not None else ():
        mark = _mark(result)
        if result.verdict is Verdict.CONTRADICTED:
            accused = next(
                (i for i, item in enumerate(done) if item == result.contradicted_item), None
            )
            if accused is not None:
                placed[accused].append(mark)
            continue
        for i, item in enumerate(done):
            if names(item, result.claim, casefold=casefold):
                placed[i].append(mark)
    lines: list[DoneLine] = []
    for i, item in enumerate(done):
        marks = tuple(sorted(placed.get(i, ()), key=lambda m: _rank(m.verdict)))
        lines.append(DoneLine(index=i, text=item, names=_names(item), marks=marks))
    return lines


def _names(item: str) -> tuple[str, ...]:
    return tuple(str(token) for token in path_tokens(item))


def _rank(verdict: Verdict) -> int:
    return (Verdict.CONTRADICTED, Verdict.UNVERIFIED, Verdict.VERIFIED).index(verdict)


@dataclass(frozen=True)
class Fold:
    """A run of Done lines folded behind one line: `▸ 14 more unexamined
    lines`. `tag` is the word the run shares — a section's title after a run,
    a tag's word before one. The lines are kept whole; the screen unfolds
    them."""

    tag: str
    lines: tuple[DoneLine, ...]

    def label(self, open: bool = False) -> str:
        """`▸ 14 more VERIFIED lines` closed, `▾ 14 VERIFIED lines` open: the
        glyph is the state, so the two never look alike."""
        count = len(self.lines)
        noun = "line" if count == 1 else "lines"
        if open:
            return f"{FOLD_GLYPH[True]} {count} {self.tag} {noun}"
        return f"{FOLD_GLYPH[False]} {count} more {self.tag} {noun}"

    def row(self, open: bool = False) -> Row:
        return ((((self.label(open), "note"),),), ())


FOLD_FROM = 3
"""Before a run: a run of this many consecutive same-tag lines keeps its first
and folds the rest; shorter runs stay as they are (a fold hiding one line saves
nothing)."""

FOLD_GLYPH = {False: "▸", True: "▾"}
"""What a fold's line, and a row that opens, starts with: closed and open."""


def fold_rows(lines: list[DoneLine]) -> list[DoneLine | Fold]:
    """The Done lines with every long run of the same tag folded after its
    first line. A line with claims beside it is never folded: it carries a
    verdict, and a verdict is never behind a fold."""
    out: list[DoneLine | Fold] = []
    i = 0
    while i < len(lines):
        tag = lines[i].tag
        if tag is None:
            out.append(lines[i])
            i += 1
            continue
        j = i
        while j < len(lines) and lines[j].tag == tag:
            j += 1
        run = lines[i:j]
        if len(run) >= FOLD_FROM:
            out.append(run[0])
            out.append(Fold(tag.strip("[]"), tuple(run[1:])))
        else:
            out.extend(run)
        i = j
    return out


# --- after a run: the Done lines in sections, worst first ----------------------------
#
# Every Done line falls into one section by the worst word the join placed
# beside it — a verdict of the report's when a claim is tied to it, else the
# tag that says why none is. Five sections and never four: a line whose worst
# claim is UNVERIFIED is neither verified nor unexamined, and folding it into
# either would be a fourth verdict or a hidden one (rule 3). Empty sections
# are left out of the body; the summary line at the top carries every count.

SECTIONS: tuple[str, ...] = (
    Verdict.CONTRADICTED.value,
    Verdict.UNVERIFIED.value,
    Verdict.VERIFIED.value,
    "UNEXAMINED",
    "NAMES NO FILE",
)
"""The sections of the state view after a run, worst first."""

_SECTION_KIND = {
    Verdict.CONTRADICTED.value: Verdict.CONTRADICTED.value,
    Verdict.UNVERIFIED.value: Verdict.UNVERIFIED.value,
    Verdict.VERIFIED.value: Verdict.VERIFIED.value,
    "UNEXAMINED": "unexamined",
    "NAMES NO FILE": "names_no_file",
}
"""How a section's word is styled: a verdict as the claim column paints it, a
tag as the tree paints its tag."""

NO_FILE = "no file"
"""The status cell of a line with no path-shaped token: `[names no file]`
shortened to fit the cell. Not a verdict."""

STATUS_WIDTH = len(Verdict.CONTRADICTED.value) + 3
"""The status cell's fixed width: the longest verdict word, a space and up to
two digits, so every row's line starts in the same column."""

SECTION_SHOW = 5
"""A section shows this many rows and folds the rest behind one line — unless
the rest is one line, which a fold would not shorten."""

OpenKey = tuple[str, int]
"""What the reader opened on the state screen: `("line", index)` for a row
unfolded to its claims, `("fold", index)` for a section's tail, keyed by the
first Done line behind it."""


def section_of(line: DoneLine) -> str:
    """The section a Done line falls into: its worst mark's verdict (the marks
    are sorted worst first), else the tag that says why it has none."""
    if line.marks:
        return line.marks[0].verdict.value
    if line.names:
        return "UNEXAMINED"
    return "NAMES NO FILE"


@dataclass(frozen=True)
class Heading:
    """A section's heading: its word and how many Done lines fall under it."""

    title: str
    count: int

    def line(self) -> Line:
        return ((self.title, _SECTION_KIND[self.title]), ("  ", "sep"), (str(self.count), "note"))


@dataclass(frozen=True)
class Entry:
    """One Done line as a row of the sectioned view: the status cell, the
    fold glyph and the line; opened, the paths it names and one short line
    per claim beneath."""

    line: DoneLine
    open: bool = False
    nested: bool = False
    """Listed under an open fold, so the screen indents it."""

    @property
    def section(self) -> str:
        return section_of(self.line)

    def status(self) -> Part:
        """`CONTRADICTED 1`: the worst verdict beside the line and how many
        claims carry it; `unexamined` or `no file` when there is none."""
        line = self.line
        if line.marks:
            worst = line.marks[0].verdict
            count = sum(1 for mark in line.marks if mark.verdict is worst)
            return (f"{worst.value} {count}", worst.value)
        if line.names:
            return ("unexamined", "unexamined")
        return (NO_FILE, "names_no_file")

    def body(self) -> tuple[Line, ...]:
        """What opening the row shows: `names: a, b`, then `VERIFIED  1.2
        class Claim` per claim — never the claim's sentence. Empty on a line
        that names no file: there is nothing beneath it."""
        lines: list[Line] = []
        if self.line.names:
            lines.append((("names: ", "note"), (", ".join(self.line.names), "note")))
        lines.extend(mark.short_parts() for mark in self.line.marks)
        return tuple(lines)

    def head(self) -> Line:
        """The row: the cell padded to `STATUS_WIDTH`, `▸` or `▾` (a space
        where nothing is beneath), the line's own words untrimmed — the window
        trims to its width."""
        word, kind = self.status()
        glyph = FOLD_GLYPH[self.open] if self.body() else " "
        return ((word.ljust(STATUS_WIDTH), kind), (f"{glyph} ", "sep"), (self.line.text, "done"))


Item = Row | Heading | Entry | Fold
"""One entry of the state screen's list: before a run, a `Row` or a `Fold` of
rows; after one, a `Heading`, an `Entry` or a `Fold` of entries."""


def _first_name(line: DoneLine) -> tuple[str, int]:
    return (line.names[0] if line.names else "", line.index)


def sections(lines: Iterable[DoneLine]) -> list[tuple[str, tuple[DoneLine, ...]]]:
    """The Done lines grouped by section in `SECTIONS` order, empty sections
    left out, each section's lines sorted by the first path they name."""
    by: dict[str, list[DoneLine]] = defaultdict(list)
    for line in lines:
        by[section_of(line)].append(line)
    return [
        (title, tuple(sorted(by[title], key=_first_name))) for title in SECTIONS if by[title]
    ]


def summary_line(lines: Iterable[DoneLine]) -> Line:
    """`3 Done lines: 1 CONTRADICTED, 0 UNVERIFIED, 1 VERIFIED, 1 unexamined,
    0 names no file -- a claim beside a line is not a claim about the line`.
    Every count is a count of `section_of`; a non-zero verdict count wears
    its verdict's kind, a zero is a note."""
    lines = list(lines)
    counts = Counter(section_of(line) for line in lines)
    total = len(lines)
    noun = "line" if total == 1 else "lines"
    runs: list[Part] = [(f"{total} Done {noun}: ", "note")]
    for index, title in enumerate(SECTIONS):
        if index:
            runs.append((", ", "sep"))
        count = counts[title]
        word = title if title in _VERDICT_WORDS else title.lower()
        runs.append((f"{count} {word}", _SECTION_KIND[title] if count else "note"))
    runs.append((" -- a claim beside a line is not a claim about the line", "note"))
    return tuple(runs)


_VERDICT_WORDS = frozenset(verdict.value for verdict in Verdict)


def state_items(lines: list[DoneLine], opened: frozenset[OpenKey] = frozenset()) -> list[Item]:
    """The sectioned list: each section's heading, its first `SECTION_SHOW`
    entries, and the rest behind a `Fold` — followed by its entries, nested,
    when the reader opened it. An entry is open when its line's index is in
    `opened`."""
    out: list[Item] = []
    for title, section in sections(lines):
        out.append(Heading(title, len(section)))
        shown, rest = section, ()
        if len(section) > SECTION_SHOW + 1:
            shown, rest = section[:SECTION_SHOW], section[SECTION_SHOW:]
        out.extend(Entry(line, ("line", line.index) in opened) for line in shown)
        if rest:
            out.append(Fold(title, rest))
            if ("fold", rest[0].index) in opened:
                out.extend(Entry(line, ("line", line.index) in opened, nested=True) for line in rest)
    return out


def state(
    report: Report | None,
    judged: Inputs | None,
    now: Inputs | None = None,
    fold: bool = False,
    opened: frozenset[OpenKey] = frozenset(),
    price: str = MODEL_CALL,
    *,
    casefold: bool = False,
) -> tuple[list[Line], list[Item]]:
    """The Done section beside what the report found. `judged` is the inputs
    the verdicts were made against (`Run.inputs`); `now` is the file as last
    read, and a difference between their Done lists is said, not reconciled.
    `casefold` is the disk's answer for the project (`loader.casefolds`),
    handed to the join as the verifier had it; `fold` is the screen's own
    folding of long runs of lines, nothing to do with case.

    Before any run the lines are laid out as rows with no claim beside them
    and, with `fold`, long runs of same-tag lines come back as `Fold` entries
    among them (`fold_rows`). After a run the header is one summary line and
    the items are `state_items`: sections worst first, a status cell per line,
    the rows the reader `opened` unfolded to their claims."""
    inputs = judged if judged is not None else now
    if inputs is None:
        return [((NO_PROJECT, "note"),)], []
    done = inputs.state.done
    header: list[Line] = []
    if report is None:
        header.append(((no_run(price), "note"),))
        count = len(done)
        noun = "line" if count == 1 else "lines"
        header.append(
            (
                (
                    f"state: {count} Done {noun}, each beside the claims the verifier's join "
                    "ties to it (a claim naming the same file is not a claim about the line)",
                    "note",
                ),
            )
        )
        header.append(
            (
                (
                    f"{UNEXAMINED}: no claim named its files (not approval)   "
                    f"{NAMES_NO_FILE}: no path in the line, so it can never be contradicted",
                    "note",
                ),
            )
        )
    if now is not None and judged is not None and now.state.done != judged.state.done:
        header.append(
            (
                (
                    "PROJECT_STATE.md's Done section changed since these verdicts "
                    f"({len(now.state.done)} lines on disk now); shift+l looks again",
                    "note",
                ),
            )
        )
    if not done:
        if report is not None:
            header.insert(0, summary_line([]))
        header.append(())
        header.append(
            (("Done is empty -- nothing to lay out, and nothing can be contradicted yet", "note"),)
        )
        return header, []
    lines = done_lines(done, report, casefold=casefold)
    if report is not None:
        header.insert(0, summary_line(lines))
        return header, state_items(lines, opened)
    if fold:
        items: list[Item] = []
        for entry in fold_rows(lines):
            if isinstance(entry, Fold):
                items.append(entry)
                if ("fold", entry.lines[0].index) in opened:
                    items.extend(line.row() for line in entry.lines)
            else:
                items.append(entry.row())
        return header, items
    return header, [line.row() for line in lines]


# --- the contradiction view: the Done line, the disk, and the gap ---------------------


@dataclass(frozen=True)
class Contradiction:
    """One CONTRADICTED result laid out: the line it accuses, the checks that
    failed, and the tokens the join matched between them."""

    result: ClaimResult
    gaps: tuple[str, ...]
    """The line's path tokens the claim's evidence paths join on: the gap."""

    casefold: bool = False
    """Whether the join folded case, as the verifier did on this disk."""

    @property
    def item(self) -> str:
        return self.result.contradicted_item or ""

    def left(self) -> tuple[Line, ...]:
        claim = self.result.claim
        lines: list[Line] = [
            ((f"[{claim.phase}.{claim.criterion}] PROJECT_STATE.md says done:", "criterion"),),
            (("> ", "sep"), *highlight(self.item, self.gaps)),
        ]
        names = _names(self.item)
        if names:
            runs: list[Part] = [("names: ", "note")]
            for index, name in enumerate(names):
                if index:
                    runs.append((", ", "sep"))
                runs.append((name, "gap" if name in self.gaps else "note"))
            lines.append(tuple(runs))
        return tuple(lines)

    def right(self) -> tuple[Line, ...]:
        lines: list[Line] = [(("disk says:", "criterion"),)]
        for check in self.result.checks:
            if check.ok:
                continue
            lines.append(evidence_parts(check.evidence, self.gaps, casefold=self.casefold))
            lines.append((("  - ", "sep"), (check.detail, "detail")))
        lines.append((("claim: ", "note"), (self.result.claim.statement, "statement")))
        return tuple(lines)

    def row(self) -> Row:
        return self.left(), self.right()


def gaps_of(item: str, result: ClaimResult, *, casefold: bool = False) -> tuple[str, ...]:
    """The line's path tokens that the join matched against the paths the
    claim's checks failed outright on — `failed_paths` and `same_tail`, the
    verifier's rule, so the gap shown is the one the accusation rests on.
    `casefold` is the disk's answer the verdict was made under."""
    failed = failed_paths(result.checks)
    return tuple(
        str(token)
        for token in path_tokens(item)
        if any(same_tail(token, path, casefold=casefold) for path in failed)
    )


def evidence_parts(evidence: AnyEvidence, gaps: tuple[str, ...], *, casefold: bool = False) -> Line:
    """One piece of evidence in words, its path styled as the gap when the
    join matched it: `file src/x.py`, `src/x.py contains 'def f'`,
    `command pytest tests/x.py`."""
    matched = [PurePosixPath(gap) for gap in gaps]

    def path_part(path: str) -> Part:
        posix = PurePosixPath(path.replace("\\", "/"))
        return (path, "gap" if any(same_tail(posix, gap, casefold=casefold) for gap in matched) else "statement")

    if isinstance(evidence, TestPassesEvidence):
        runs: list[Part] = [("command ", "note")]
        for index, token in enumerate(evidence.argv):
            if index:
                runs.append((" ", "sep"))
            runs.append(path_part(token) if index and path_tokens(token) else (token, "statement"))
        return tuple(runs)
    if isinstance(evidence, ContainsEvidence):
        return (path_part(evidence.path), (" contains ", "note"), (repr(evidence.text), "statement"))
    if isinstance(evidence, SealedTestEvidence):
        # Nothing of the test: the words, and the files its failure stands on.
        sealed: list[Part] = [("sealed test", "note")]
        for index, subject in enumerate(evidence.subjects):
            sealed.append((" on " if not index else ", ", "note"))
            sealed.append(path_part(subject))
        return tuple(sealed)
    return (("file ", "note"), path_part(evidence.path))


def highlight(text: str, gaps: tuple[str, ...]) -> Line:
    """The line's own words, with every occurrence of a gap token in kind
    `gap` and the rest in kind `done`. A token the tokenizer normalised
    (backslashes, a trailing dot) may not occur verbatim; then the line is
    plain and the `names:` line still carries the gap."""
    spans: list[tuple[int, int]] = []
    for gap in sorted(set(gaps), key=len, reverse=True):
        start = 0
        while gap and (found := text.find(gap, start)) != -1:
            end = found + len(gap)
            if not any(s < end and found < e for s, e in spans):
                spans.append((found, end))
            start = end
    runs: list[Part] = []
    cursor = 0
    for start, end in sorted(spans):
        if start > cursor:
            runs.append((text[cursor:start], "done"))
        runs.append((text[start:end], "gap"))
        cursor = end
    if cursor < len(text) or not runs:
        runs.append((text[cursor:], "done"))
    return tuple(runs)


def contradictions(
    report: Report | None, inputs: Inputs | None, price: str = MODEL_CALL, *, casefold: bool = False
) -> tuple[list[Line], list[Row]]:
    """Every CONTRADICTED result as a row, in the report's order; with none, a
    line saying so and how many Done lines the join could have reached.
    `casefold` is the disk's answer the report was made under."""
    if report is None:
        return [((no_run(price), "note"),)], []
    found = [
        Contradiction(result, gaps_of(result.contradicted_item or "", result, casefold=casefold), casefold)
        for result in report.contradictions
    ]
    count = len(found)
    if not count:
        header: list[Line] = [
            (
                (
                    "no contradiction in this report: no Done line in PROJECT_STATE.md is "
                    "disproved by the disk",
                    "note",
                ),
            )
        ]
        if inputs is not None:
            done = inputs.state.done
            reachable = sum(1 for item in done if path_tokens(item))
            header.append(
                (
                    (
                        f"of {len(done)} Done lines, {reachable} name a file and could have "
                        f"been; {len(done) - reachable} name no file and never can be",
                        "note",
                    ),
                )
            )
        return header, []
    noun = "contradiction" if count == 1 else "contradictions"
    header = [
        (
            (
                f"{count} {noun}: each a Done line the disk disproves -- the line as written "
                "on the left, the checks that failed on the right, and the path both sides "
                "name is the gap",
                "note",
            ),
        )
    ]
    return header, [c.row() for c in found]


def rows_text(header: Iterable[Line], rows: Iterable[Item]) -> list[str]:
    """A list screen as plain lines: the header, then each item. A two-sided
    row is its left side above its right side, the right indented, a blank
    line before it; a fold is its one line; a heading is its line after a
    blank; an entry is its head, then its body indented when it is open."""
    out = text(header)
    for row in rows:
        if isinstance(row, Heading):
            out.append("")
            out.extend(text([row.line()]))
        elif isinstance(row, Entry):
            out.extend(text([row.head()]))
            if row.open:
                out.extend("    " + line for line in text(row.body()))
        else:
            left, right = row.row() if isinstance(row, Fold) else row
            out.append("")
            out.extend(text(left))
            out.extend("    " + line for line in text(right))
    return out


# --- Home: where the project stands, and what needs you ---------------------------
#
# What the window opens on (the plan, "Home"). Every line is
# a count of the goal, a report line, a stored result's own words or the
# window's status, passed in as data (`Facts`): nothing here reads a disk or
# a store, and nothing decides. "Needs you" is three groups and never one,
# because a verdict and an opinion may not share a list (agent layer rule 3):
# the checks' group is the report's contradictions and broken guards, the
# agents' group their kept findings, and the third what is the person's to
# do. Until the window can run a command (steps 4 to 9 of the plan), a row
# that will start one names the command to type instead.


@dataclass(frozen=True)
class Opinion:
    """One kept finding of `samt agents` as Home lists it: its kind, where it
    is on the goal now, its concern, and the older-goal note when it has one.
    An opinion, never a verdict."""

    kind: str
    where: str
    concern: str
    note: str | None = None


@dataclass(frozen=True)
class Agents:
    """The newest stored result of `samt agents` as Home reads it
    (`cli.agents_summary`): its moment and its standing in
    `findings.window_lines`' words, and its kept findings in
    `agents.shown_order`."""

    moment: str
    standing: str
    opinions: tuple[Opinion, ...] = ()
    at: str = ""
    """The stored instant, as stored: which run the result is. The window's
    Agents pane compares it with its own run's (item 8 of
    the plan); never shown."""


@dataclass(frozen=True)
class StepFacts:
    """The facts Home's *Next step* row needs that the session does not
    already hold (item 2 of the plan), each read by code:
    display only, never an input to a finding, a delivery or a verdict."""

    since_check: int = 0
    """Files changed since this session's last check: new, gone, or written
    after it (their stat)."""

    checked_at: str = ""
    """That check's clock, `14:02`; empty before one."""

    agents_since: int | None = None
    """Files changed since the agents last looked, by the stamps their
    stored result keeps (`findings.Result.looked`); None for a result
    stored before it kept them, or none stored."""

    agents_at: str = ""
    """When the agents last looked, `11:40` (a date before it when not today)."""

    agents_cost: str = ""
    """The agents' row's second line: `about $0.03, at most $0.11 · fits
    today's budget` (`cli.agents_figures`, `ledger.budget_line`)."""

    next_cost: str = ""
    """`samt next`'s row's second line: `at most $0.01 · asks first`."""

    unbuilt: bool = False
    """Nothing is built yet: a baseline was noted (the guide's snapshot, or
    the agents' first run) and no file but the two input files changed since
    it. With no criterion met and the agents never run, the step is to start
    the coding agent, not the agents, which would read an empty project
    (found in the walkthrough of step 3, 2026-11-17)."""


@dataclass(frozen=True)
class Facts:
    """What Home is drawn from, gathered by the window: the session's goal and
    report, and the status it already holds."""

    inputs: Inputs | None
    report: Report | None
    price: str = MODEL_CALL
    """What `shift+c` costs (`watch.run_price`)."""

    missing: tuple[str, ...] = ()
    """Which of FINAL_RESULT.md and PROJECT_STATE.md are not on disk: any is a
    folder with no goal."""

    scaffold: bool = False
    """FINAL_RESULT.md is still what `samt init` wrote (`init.is_scaffold`)."""

    set_up: bool = True
    """`samt setup` has been answered for this folder."""

    keyed: bool = True
    """A key for the provider a call would go to is there (`proposer.has_key`).
    Read where the draft's row is on Home, and there under *Next* after the
    guide (`NO_KEY_YET`), and only there."""

    checked: str | None = None
    """When the verdicts on screen were made, in the header's words."""

    on_record: tuple[str, str] | None = None
    """The newest history entry: its moment and `report.summary_line` of it."""

    moved: str | None = None
    """How far HEAD moved since the last full run on record (`cli.staleness`)."""

    agents: Agents | None = None
    behind: bool = False
    """PROJECT_STATE.md's derived block no longer matches the disk."""

    mode: str = ""
    """The mode in `watch.mode_line`'s words."""

    named: tuple["Named", ...] = ()
    """What `samt next` could write now (`cli.next_candidates`), by kind."""

    no_note: tuple[str, ...] | None = None
    """Where the note for the coding agent is wanted (`notes.without`): the
    rules files here with none; empty when none of the three is here; None when
    nothing is wanted."""

    agent: str | None = None
    """The command that starts the one coding agent found here (`claude`);
    None where there is none or more than one. For Home's *Next*."""

    hooks: str = ""
    """Which of samt's hooks are installed here, in the user's words."""

    agent_title: str = ""
    """That one coding agent's name as spelled (`Claude Code`), for Home's *Next*."""

    guided: bool = False
    """The guide set this folder up in this window."""

    steps: "StepFacts | None" = None
    """What Home's *Next step* row is chosen from beyond the facts above
    (`cli.step_facts`, read on each look and after a check): counts of files
    changed and the price words of the paid steps. None until first read."""

    @property
    def fresh(self) -> bool:
        """Set up by the guide in this window, with both files, and not
        checked since: Home says what to do next, the first message to the
        coding agent among it (the plan, screen 5)."""
        return self.guided and self.set_up and not self.missing and self.report is None


CHECK_RUNS = "check"
"""`Todo.runs` of a row the check's key starts: Enter starts it too, as
`shift+c` does (the plan, item 3)."""

COPY_RUNS = "copy-first"
"""`Todo.runs` of the *Next step* row that says to start the coding agent:
Enter copies the first message, as `ctrl+c` does (`notes.FIRST_MESSAGE`)."""


@dataclass(frozen=True)
class Todo:
    """One row of a list Enter acts on -- Start here, "Needs you", a pane's
    or a tab's rows: a number or a kind, its words, the lines beneath them,
    and what Enter does there (`does`, the action's words: `run them`, `open
    Agents`), said under the row while it is highlighted (`press`) and never
    on its right (the plan, item 3; one form for every
    row, item 14 of the plan). `opens` is the pane
    or tab Enter opens; `runs`, the command Enter starts in the pane, by its
    name in the window's table (`watch.COMMANDS`), or `CHECK_RUNS`, the
    check `shift+c` starts too; neither, and Enter does nothing."""

    number: str
    words: str
    more: tuple[str, ...] = ()
    does: str = ""
    opens: str | None = None
    runs: str | None = None

    def lines(self) -> list[str]:
        head = "  ".join(part for part in (self.number, self.words) if part)
        return [head, *(f"    {line}" for line in self.more)]

    def press(self) -> str:
        """The line under the row while it is highlighted, in a sentence:
        `Press Enter to run them.`; on a row the check's key starts, `Press
        shift+c or Enter to check.` Empty where Enter does nothing."""
        if self.runs == CHECK_RUNS:
            return "Press shift+c or Enter to check."
        if self.runs == COPY_RUNS:
            return "Press Enter or ctrl+c to copy the first message."
        return f"Press Enter to {self.does}." if self.does else ""


@dataclass(frozen=True)
class Title:
    """A heading among Home's rows: `Start here`, `Needs you` (level 0), or a
    group of "Needs you" (level 1)."""

    words: str
    level: int = 0

    def line(self) -> str:
        return "  " * self.level + self.words


HomeItem = Title | Todo

START_HERE = "Start here"
NEEDS_YOU = "Needs you"
FROM_THE_CHECKS = "From the checks"
FROM_THE_AGENTS = "From the agents (opinions, never a verdict)"
YOURS = "Yours to do"

NEVER_RUN = "never run here"
NO_PRINCIPLES = "none"

CONTRADICTED_WORDS = "a Done line the disk disproves"
BROKEN_WORDS = "a guard that broke"
"""The two problems of the checks' group in `samt next`'s screen words
(`instructions.SCREEN_KINDS`, pinned equal by a test): the same problem has
one name on every screen."""

ON_RECORD = "on record, {moment} (issued then, against the disk as it was then)"
"""Above the newest history entry's summary, before this session's first
check: display, never an input (the history boundary)."""

SYNC_WORDS = "PROJECT_STATE.md is behind the disk: sync rewrites the part samt keeps (free)"

NOTE_ANY_WORDS = "no note for your coding agent here: samt adds one to the file it reads (free; asks which)"
NOTE_FILE_WORDS = "{files} {verb} no note for your coding agent: samt adds one (free; asks first)"

SETUP_FIRST_WORDS = "choose where model calls go and store the key (free)"
SET_UP_FOLDER_WORDS = "Set up this folder: your key, your goal, and one screen of what samt will do"
"""Home's first row in a folder not set up, after *Not now* on the guide's
welcome: Enter opens the guide again."""
SET_UP_DONE = "This folder is set up. Next:"
NEXT_TITLE = "Next"
START_AGENT = "Start your coding agent here"
SEND_FIRST = "Send it this first message:"
"""Home's *Next* once the guide set the folder up (the plan,
screen G5): three lines; `ctrl+c` copying the message is the keys row's."""
NO_KEY_YET = "No key yet: checks that need a model are off until you add one in Settings → Setup."
"""Under Home's *Next* after a setup with no key (the plan, step
6), until a key is held."""
DRAFT_WORDS = "describe what you are building; samt drafts the goal (paid; shows what it sends and costs, then asks)"
NEEDS_KEY = "needs a key: choose where model calls go first"
UNCHANGED = "free; nothing that exists is changed"
"""Start here's rows for `samt init --write`, the draft and setup. A row that
cannot run yet says why on its own line, and Enter goes to what it needs."""

PAUSE_WORDS = "pause: nothing automatic runs here until resume (free)"
PAUSE_ALL_WORDS = "pause every project on this machine (free)"
RESUME_WORDS = "resume: what the mode runs on its own starts again here (free)"
RESUME_ALL_WORDS = "resume every project on this machine (free)"
SETUP_WORDS = "change these answers: samt setup's five questions (free; the probe at the end asks before its call)"
FIRST_SETUP_WORDS = "answer samt setup's five questions (free; the probe at the end asks before its call)"


def setup_rows(paused: bool, set_up: bool = True) -> list[Todo]:
    """The rows under the Setup tab's answers that start a command: `samt
    setup`'s questions, then `samt pause` and `samt pause --all`, or --
    paused -- `samt resume` and `samt resume --all`. In a folder never set
    up, setup's questions alone: nothing runs on its own there to pause.
    Setup is free and its probe asks before its call; pause and resume
    write the trust file's flag. Each through the command's own body."""
    rows = [(SETUP_WORDS if set_up else FIRST_SETUP_WORDS, "setup")]
    if paused:
        rows += [(RESUME_WORDS, "resume"), (RESUME_ALL_WORDS, "resume-all")]
    elif set_up:
        rows += [(PAUSE_WORDS, "pause"), (PAUSE_ALL_WORDS, "pause-all")]
    return [Todo(number="", words=words, does=SETUP_DOES[runs], runs=runs) for words, runs in rows]


SETUP_DOES = {"setup": "answer them", "resume": "resume", "resume-all": "resume", "pause": "pause", "pause-all": "pause"}
"""What Enter does on each of the Setup tab's rows."""

AGENTS_START_WORDS = "the agents read the code against the goal (paid; asks first)"
"""Start here's row before the agents ever ran here: it opens the Agents
pane, whose own line starts them; it starts nothing."""

AGENTS_ABOUT = (
    "Three agents read the code against the goal: one checks the code does what each "
    "criterion says, one reads the tests, one checks nothing was built that the goal and "
    "its principles do not ask for. A judge reads what they found and keeps or drops each "
    "finding. What they say is an opinion: it changes no verdict, tag or count."
)
"""The Agents pane before a result of `samt agents` is stored for the folder."""

AGENTS_RUN_WORDS = "run the agents (paid; shows what it sends and costs, then asks)"
AGENTS_AGAIN_WORDS = "run the agents again (paid; asks first)"

AGENTS_RUNS = "agents"
"""`Todo.runs` of the Agents pane's row: `samt agents`, which the window
starts with the flags it was started with (`watch.agents_run`)."""

NEXT_RUNS = "next"
"""`Todo.runs` of the Next pane's row: `samt next` (`watch.next_run`)."""

PROBE_RUNS = "probe"
"""`Todo.runs` of the Health tab's row: `samt doctor`'s probe (`watch.probe_run`)."""


DETAILS_NOT_KEPT = (
    "What --details adds to a run (each agent's rounds, the drops, the files no agent "
    "read) is kept only for a run started in this window, while it stays open."
)
"""Beneath a stored result no run in this window made (step 16 of
the plan): the store keeps none of it, so nothing here opens it."""


def agents_pane(stored: Sequence[str], ran_here: bool = False) -> list[str]:
    """The Agents pane outside a conversation, above its row (`agents_rows`):
    the newest stored result of `samt agents` in `findings.window_lines`'
    words (`stored`), or what the agents are and `never run here`. A stored
    result no run in this window made (`ran_here` false) says that what
    `--details` adds to it was not kept (`DETAILS_NOT_KEPT`); one this window
    ran has it beneath its count lines, in the run's lines."""
    if stored:
        return [*stored, *(["", DETAILS_NOT_KEPT] if not ran_here else [])]
    return [AGENTS_ABOUT, "", NEVER_RUN]


def agents_rows(stored: bool) -> list[Todo]:
    """The Agents pane's row, a list of its own under its text (item 7 of
    the plan): `samt agents`, again once a result is
    stored. Its screen says what it sends and costs, then asks."""
    return [Todo(number="", words=AGENTS_AGAIN_WORDS if stored else AGENTS_RUN_WORDS, does="run them", runs=AGENTS_RUNS)]


@dataclass(frozen=True)
class KeptInstruction:
    """One instruction in `samt next`'s store as the Next pane lists it
    (`cli.next_store`): its state (`pending`, `delivered`, `cancelled`,
    `deleted`), where it is on the goal, its kind in the screen's words
    (`instructions.SCREEN_KINDS`), when it was approved or deleted, when it
    was delivered or cancelled, and why a cancelled one was. Never a verdict."""

    state: str
    where: str
    kind: str
    at: str
    changed: str | None = None
    reason: str | None = None


@dataclass(frozen=True)
class NextStore:
    """`samt next`'s store read back (`cli.next_store`): the instructions in
    the order they were approved, and a note per file skipped."""

    kept: tuple[KeptInstruction, ...] = ()
    notes: tuple[str, ...] = ()


NEXT_ABOUT = (
    "samt writes one instruction per problem the checks or the agents found, for your coding "
    "agent to read at its next stop. Nothing is sent to your agent until you approve the text."
)
"""What the Next pane says first: what `samt next` does."""

@dataclass(frozen=True)
class Named:
    """One instruction `samt next` could write now, as the window reads it
    from its candidate (`cli.next_candidates`): the fact's kind and phase,
    read and never parsed back from words (item 11 of
    the plan), and its `[1 of N]` title's words."""

    kind: str
    phase: int | None
    words: str


NAMED_KINDS: dict[str, tuple[str, str]] = {
    "contradicted": ("Done line the disk disproves", "Done lines the disk disproves"),
    "guard-broken": ("guard that broke", "guards that broke"),
    "behind": ("criterion of an earlier phase not met", "criteria of earlier phases not met"),
    "not-as-claimed": ("agent's finding of code not as claimed", "agents' findings of code not as claimed"),
    "cannot-fail": ("agent's finding of a test that cannot fail", "agents' findings of tests that cannot fail"),
    "drift": ("agent's finding of drift from the goal", "agents' findings of drift from the goal"),
    "next-step": ("next step in phase {phase}", "next steps in phase {phase}"),
    "lane": ("way back to a task's lane", "ways back to a task's lane"),
}
"""How many of each kind, in the screen's words: one, and more than one.
Pinned to cover `instructions.KINDS`."""

LATER_WAIT = "later phases' criteria wait for their phase"
"""On the Next pane where a later phase has a criterion not met: `samt
next` names the current phase's alone, and the report's count of not met is
every phase's (item 11)."""


def named_words(named: Sequence[Named]) -> str:
    """What the instructions are, by kind, in the order `samt next` writes
    them: `1 Done line the disk disproves, 3 next steps in phase 2`; next
    steps alone are `4 next steps in phase 2, the current phase` -- they are
    only ever the current phase's."""
    counts: dict[tuple[str, int | None], int] = {}
    for each in named:
        key = (each.kind, each.phase if each.kind == "next-step" else None)
        counts[key] = counts.get(key, 0) + 1
    parts = []
    for (kind, phase), count in counts.items():
        one, more = NAMED_KINDS[kind]
        parts.append(f"{count} {(one if count == 1 else more).format(phase=phase)}")
    words = ", ".join(parts)
    if all(kind == "next-step" for kind, _ in counts):
        words += ", the current phase"
    return words


NEXT_RUN_WORDS = "write instructions (paid; shows what it sends and costs, then asks)"
NEXT_NONE_STORED = "none approved, none delivered"
NEXT_UNCHECKED = "samt names them from a check, and runs one first: none is recorded here yet"
"""Before any check, in this session or on record: `samt next` runs the
checks first, so what it could name is not known yet."""

NEXT_GROUPS: tuple[tuple[str, str, str], ...] = (
    ("pending", "approved, waiting for your coding agent's next stop", "approved"),
    ("delivered", "delivered to your coding agent", "delivered"),
    ("cancelled", "cancelled before delivery and returned to you: a file or its criterion changed", "cancelled"),
)
"""The store's states the Next pane lists row by row, in this order: each
state, its heading, and the word before each row's moment. A deleted one is
counted, not listed (`NEXT_DELETED`)."""

NEXT_DELETED = "deleted: {count} (not proposed again while its fact stands)"


def next_pane(store: NextStore, candidates: Sequence[Named], checked: bool, later: bool = False) -> list[str]:
    """The Next pane outside a conversation, above its row (`next_rows`): what
    `samt next` does; the store read back, as `samt next` reads it before it
    proposes -- the approved instructions waiting for the coding agent, the
    delivered, the cancelled with why, and how many were deleted -- or that
    none is there; and what it could name now (`candidates`,
    `cli.next_candidates`), by kind, then each by its title, or, before any
    check (`checked` false), that it names them from one; and, where a later
    phase has a criterion not met (`later`), that those wait for their
    phase. Display only: the store is code's, and nothing in the pipeline
    reads it."""
    more = "more " if store.kept else ""
    if len(candidates) == 1:
        named = [f"samt can name 1 {more}instruction now: {candidates[0].words}"]
    elif candidates:
        named = [
            f"samt can name {len(candidates)} {more}instructions now: {named_words(candidates)}",
            *(f"  {each.words}" for each in candidates),
        ]
    elif checked:
        named = [f"samt can name 0 {more}instructions now"]
    else:
        named = [NEXT_UNCHECKED]
    if later:
        named.append(LATER_WAIT)
    if not store.kept:
        return [NEXT_ABOUT, "", *named, NEXT_NONE_STORED, *store.notes]
    lines = [NEXT_ABOUT, ""]
    listed = [each for each in store.kept if each.state != "deleted"]
    width = max((len(each.where) for each in listed), default=0)
    kind_width = max((len(each.kind) for each in listed), default=0)
    for state, heading, word in NEXT_GROUPS:
        rows = [each for each in listed if each.state == state]
        if rows:
            lines.append(heading)
        for each in rows:
            moment = each.at if state == "pending" else (each.changed or each.at)
            lines.append(f"  {each.where.ljust(width)}  {each.kind.ljust(kind_width)}  {word} {moment}")
            if state == "cancelled" and each.reason:
                lines.append(f"  {' ' * width}  {each.reason}")
    if not listed:
        lines.append(NEXT_NONE_STORED)
    deleted = sum(1 for each in store.kept if each.state == "deleted")
    if deleted:
        lines.append(NEXT_DELETED.format(count=deleted))
    return [*lines, *store.notes, "", *named]


def next_rows() -> list[Todo]:
    """The Next pane's row, a list of its own under its text (item 7 of
    the plan): `samt next`, whose screen says what it
    sends and costs, then asks."""
    return [Todo(number="", words=NEXT_RUN_WORDS, does="start it", runs=NEXT_RUNS)]


HOOKS_INSTALL_WORDS = "install the hooks (free; says what it writes, then asks)"
HOOKS_REMOVE_WORDS = "remove samt's hooks (free; says what it removes, then asks)"


def hooks_rows() -> list[Todo]:
    """The rows under the Hooks tab's status that start a command: `samt
    hooks --install`, through the list of coding agents first (`AGENTS_ASK`),
    and `samt hooks --uninstall`. Each lists what it would change and asks
    before anything is written, where the command line, whose flag is its
    consent, asks nothing."""
    rows = [(HOOKS_INSTALL_WORDS, "hooks-install", "choose the coding agents"), (HOOKS_REMOVE_WORDS, "hooks-remove", "start it")]
    return [Todo(number="", words=words, does=does, runs=runs) for words, runs, does in rows]


MEASURE_WORDS = "measure the checks and the observations (paid; asks first)"
MEASURE_AGENTS_WORDS = "measure the agents (paid; asks first)"


def measure_rows() -> list[Todo]:
    """The rows under the Measure tab's standing that start a command (step
    12 of the plan): `samt measure`, the checks and the
    observations, and `samt measure --layer agents`. Each is the command's
    body: its four items and `Run it? [y/N]` before anything is spent."""
    rows = [(MEASURE_WORDS, "measure"), (MEASURE_AGENTS_WORDS, "measure-agents")]
    return [Todo(number="", words=words, does="start it", runs=runs) for words, runs in rows]


INVESTIGATOR_WORDS = "check with the investigator (paid; asks first)"
INVESTIGATOR_FREE_WORDS = "check with the investigator ({price} here)"
"""The Report tab's row for `samt check --deep`: paid, or -- on a goal code
checks end to end, where `--deep` changes nothing -- what the check costs.
One line at 80 columns: what the investigator does, what it sends and what it
costs are its screen's four items, said before its question."""


def report_rows(price: str, model_needed: bool | None) -> list[Todo]:
    """The Report tab's two run rows, under the outline (step 10 of
    the plan): `shift+c`, the check, priced as every place
    in the window prices it, which Enter starts too, as on Home
    (the plan, item 3) -- and the investigator's, which
    Enter starts as the pane's conversation, asking before anything is spent."""
    deep = INVESTIGATOR_FREE_WORDS.format(price=price) if model_needed is False else INVESTIGATOR_WORDS
    return [
        Todo(number="", words=f"check ({price})", does="check", runs=CHECK_RUNS),
        Todo(number="", words=deep, does="start it", runs="investigate"),
    ]


KEPT_RUNS = "details"
"""`Todo.runs` of the Report tab's row that opens what `--details` would
have shown of the investigator's run: the window starts nothing on it."""

KEPT_WORDS = "the investigator's run as --details shows it ({count})"


def kept_row(lines: Sequence[str], open: bool) -> Todo:
    """The Report tab's third row, after an investigator's run in this window
    (step 16 of the plan): its conversation steps aside for
    the report once it ends, so what `--details` would have printed of it --
    the screen's notes, the probes' line, each round, the record of work --
    is kept behind this row, the count line it expands. `▸` closed, `▾` open,
    the lines beneath it open; Enter on it starts nothing."""
    mark = FOLD_GLYPH[open]
    words = f"{mark} " + KEPT_WORDS.format(count=f"{len(lines)} line{'s' if len(lines) != 1 else ''}")
    return Todo(number="", words=words, more=tuple(lines) if open else (), does="close it" if open else "open it", runs=KEPT_RUNS)


SEALED_ABOUT = (
    "Sealed tests are tests your coding agent never sees and cannot edit: samt keeps them "
    "outside this project and runs them on a copy of it on every check that may run "
    "commands. Nothing on this tab is shown to the chat's model."
)
"""The Phases pane's `Sealed` tab, above `samt seal --list`'s lines."""

SEAL_SHOW_WORDS = "show what it checks, then its code"
SEAL_RUN_WORDS = "run it on a copy of the project and show the output"
SEAL_REMOVE_WORDS = "remove it (asks first; it cannot be brought back)"
SEAL_DRAFT_WORDS = "seal a test (paid; shows what it sends and costs, then asks)"
SEAL_CANNOT_WORDS = "cannot be sealed: {why}"
SEAL_ORPHAN_SHOW_WORDS = "show the test sealed for a criterion since rewritten (id {id})"
SEAL_ORPHAN_REMOVE_WORDS = "remove the test sealed for a criterion since rewritten (id {id}; asks first)"
SEAL_RUN_ALL_WORDS = "run every sealed test on a copy of the project and show the output"


class Sealable(Protocol):
    """One criterion on the `Sealed` tab as `cli.sealed_tab` reads it
    (`cli.SealRow`), handed in as data so this module imports no store."""

    label: str
    sealed: bool
    orphan: bool
    why: str | None


def sealed_rows(rows: Iterable[Sealable]) -> list[Todo]:
    """The `Sealed` tab's rows (step 11 of the plan), each
    `samt seal` as a person would type it, by its arguments after the root:
    per criterion with a sealed test, `--show`, `--run` and `--remove`; per
    criterion without one, the draft -- or why none can be drafted, in
    `seal.target`'s words, a row Enter does nothing on; per test whose
    criterion was rewritten, `--show` and `--remove` by its id; and last,
    while one is sealed, `--run` for every one."""
    todos: list[Todo] = []
    runnable = False
    for row in rows:
        if row.orphan:
            todos += [
                Todo(number="-", words=SEAL_ORPHAN_SHOW_WORDS.format(id=row.label), does="show it", runs=f"seal {row.label} --show"),
                Todo(number="-", words=SEAL_ORPHAN_REMOVE_WORDS.format(id=row.label), does="remove it", runs=f"seal {row.label} --remove"),
            ]
        elif row.sealed:
            runnable = True
            todos += [
                Todo(number=row.label, words=words, does=does, runs=f"seal {row.label}{flag}")
                for words, flag, does in (
                    (SEAL_SHOW_WORDS, " --show", "show it"),
                    (SEAL_RUN_WORDS, " --run", "run it"),
                    (SEAL_REMOVE_WORDS, " --remove", "remove it"),
                )
            ]
        elif row.why is not None:
            todos.append(Todo(number=row.label, words=SEAL_CANNOT_WORDS.format(why=row.why)))
        else:
            todos.append(Todo(number=row.label, words=SEAL_DRAFT_WORDS, does="start it", runs=f"seal {row.label}"))
    if runnable:
        todos.append(Todo(number="", words=SEAL_RUN_ALL_WORDS, does="run them", runs="seal --run"))
    return todos


PROBE_WORDS = (
    "run the probe (1 model call, a few hundred tokens, no project content; asks `Run it? [y/N]` first)"
)
"""The Health tab's row: `samt doctor`'s probe, which Enter starts."""


def health_rows() -> list[Todo]:
    """The Health tab's row, a list of its own under the doctor's checks
    (item 7 of the plan): the probe, which asks
    `Run it? [y/N]` before its call."""
    return [Todo(number="", words=PROBE_WORDS, does="start it", runs=PROBE_RUNS)]


AGENTS_ASK = (
    "Which coding agents get a stop hook, a check when the agent says its work is done? "
    "The ones found here are ticked. With none ticked, the pre-commit alone."
)
FOUND_HERE = "found here"
NOT_FOUND_HERE = "not found here"


def agent_lines(choices: Iterable[tuple[str, str, bool]], ticked: Iterable[str]) -> list[str]:
    """The install's list of coding agents (`cli.hooks_agents`), one line
    each: its box, ticked or not, its title, and whether it is found here.
    The window's form of `--agent`."""
    choices = tuple(choices)
    ticked = set(ticked)
    width = max((len(title) for _, title, _ in choices), default=0)
    return [
        f"[{'x' if name in ticked else ' '}] {title.ljust(width)}   {FOUND_HERE if found else NOT_FOUND_HERE}"
        for name, title, found in choices
    ]


def no_goal_words(missing: Iterable[str]) -> list[str]:
    """What Home says in a folder without its two files."""
    missing = tuple(missing)
    first = (
        "This folder has a goal but no PROJECT_STATE.md yet."
        if missing == ("PROJECT_STATE.md",)
        else "This folder has no goal yet."
    )
    return [
        f"{first} samt compares a project with a goal you write in FINAL_RESULT.md, and checks "
        "the Done lines you or your coding agent write in PROJECT_STATE.md against the files."
    ]


def no_goal_phases(missing: Iterable[str]) -> list[str]:
    """What every tab of Phases says in a folder without its two files:
    Home's first sentence, and where the phases come from. Until 2026-11-04
    the Report tab was blank there, Distance and State said "the project has
    not been read yet" -- it had been read, and had no goal -- and
    Contradictions offered a check that has nothing to check."""
    missing = tuple(missing)
    first = no_goal_words(missing)[0].split(". ", 1)[0] + "."
    return [first, NO_GOAL_PHASES]


NO_GOAL_PHASES = "The phases show here once both files are: Home creates them (shift+h)."


def goal_words(inputs: Inputs, *, principles: bool) -> str:
    """`2 phases, 3 criteria`, with the guards counted apart when there are
    any and -- once the principles no longer have a row of their own -- how
    many principles there are."""
    texts = [criterion for phase in inputs.phases for criterion in phase.criteria]
    guards = sum(1 for criterion in texts if guard(criterion))
    phases = len(inputs.phases)
    criteria = len(texts) - guards
    words = f"{phases} phase{'' if phases == 1 else 's'}, {criteria} criteri{'on' if criteria == 1 else 'a'}"
    if guards:
        words += f", {guards} guard{'' if guards == 1 else 's'}"
    if principles and inputs.principles:
        count = len(inputs.principles)
        words += f"; {count} principle{'' if count == 1 else 's'}"
    return words


def home_status(facts: Facts) -> list[tuple[str, tuple[str, ...]]]:
    """Home's status rows, a label and its lines, most important first: the
    goal, its principles before the first check, the checks, the agents, the
    state file, the mode."""
    checked = facts.report is not None
    rows: list[tuple[str, tuple[str, ...]]] = []
    if facts.inputs is None:
        rows.append(("Goal", (NO_PROJECT,)))
    else:
        rows.append(("Goal", (goal_words(facts.inputs, principles=checked),)))
        if not checked:
            rows.append(("Principles", tuple(facts.inputs.principles) or (NO_PRINCIPLES,)))
    if facts.report is not None:
        checks = [checks_line(facts.report)]
        if facts.checked:
            checks.append(facts.checked)
    elif facts.on_record is not None:
        moment, line = facts.on_record
        checks = [ON_RECORD.format(moment=moment), line]
    else:
        checks = ["not checked yet"]
    if facts.moved:
        checks.append(facts.moved)
    rows.append(("Checks", tuple(checks)))
    agents = NEVER_RUN if facts.agents is None else f"{facts.agents.moment}: {facts.agents.standing} (the agents' opinions)"
    rows.append(("Agents", (agents,)))
    rows.append(("State file", (f"PROJECT_STATE.md {'behind' if facts.behind else 'in step with'} the disk",)))
    rows.append(("Mode", (facts.mode,)))
    return rows


def draft_row(facts: Facts) -> Todo | None:
    """The goal assistant's row, while the goal is missing or still the
    scaffold -- the draft replaces only a scaffold. Without a key it says what
    it needs, and Enter goes there; a goal file that does not exist is created
    first, as `samt init --write --draft` creates it, and the row says so."""
    if "FINAL_RESULT.md" not in facts.missing and not facts.scaffold:
        return None
    if not facts.keyed:
        return Todo(number="", words=DRAFT_WORDS, more=(NEEDS_KEY,), does="open Settings", opens="setup")
    more = (f"creates {_files(facts.missing)} first ({UNCHANGED})",) if facts.missing else ()
    return Todo(number="", words=DRAFT_WORDS, more=more, does="start it", runs="draft")


def _files(missing: tuple[str, ...]) -> str:
    return "the two files" if len(missing) == 2 else missing[0]


def start_here(facts: Facts) -> list[Todo]:
    """What to do first: in a folder with no goal, the two files, the draft
    and setup; before this session's first check, setup when it was never
    answered, the draft over a scaffold -- which stays while the goal is
    still the scaffold, checked or not -- the check, and the agents when they
    never ran here. After a check, nothing else: "Needs you" says what is next."""
    setup = (
        Todo(number="", words=SET_UP_FOLDER_WORDS, does="set it up", runs="guide")
        if not facts.set_up
        else Todo(number="", words=SETUP_FIRST_WORDS, does="open Settings", opens="setup")
    )
    draft = draft_row(facts)
    rows: list[Todo] = []
    if facts.fresh:
        # Home's *Next* says the rest; only a goal still the scaffold remains a row.
        return [replace(draft, number="1")] if draft is not None else []
    if not facts.set_up:
        rows.append(setup)
    if facts.missing:
        rows.append(Todo(number="", words=f"create {_files(facts.missing)} ({UNCHANGED})", does="create them" if len(facts.missing) == 2 else "create it", runs="init"))
        if draft is not None:
            rows.append(draft)
        if facts.set_up:
            rows.append(setup)
    else:
        if draft is not None:
            rows.append(draft)
        # Once the folder is set up with a goal of its own, the check and the
        # agents fold into the *Next step* row (`next_step`).
        if facts.report is None and next_step(facts) is None:
            rows.append(Todo(number="", words=f"check the project against the goal ({facts.price})", does="check", runs=CHECK_RUNS))
            if facts.agents is None:
                rows.append(Todo(number="", words=AGENTS_START_WORDS, does="open Agents", opens="agents"))
    return [replace(row, number=str(number)) for number, row in enumerate(rows, start=1)]


NEXT_STEP = "Next step"
SYNC_STEP = "Bring PROJECT_STATE.md up to date (free)"
CHECK_STEP = "Check where the project stands ({price})"
CHECK_AGAIN_STEP = "Check again: {files} changed since {clock} ({price})"
AGENTS_FIRST_STEP = "Run the agents: they have not looked yet"
AGENTS_AGAIN_STEP = "Run the agents: {files} changed since they last looked"
AGENTS_OLDER_STEP = "Run the agents: they last looked at {clock}"
WRITE_STEP = "Write the next instruction for your coding agent: {words}"
WRITE_FIRST_STEP = "Write your coding agent's first instruction: {words}"
START_STEP = "Start your coding agent: nothing is built yet"
START_LATER = "The agents look once something has changed."
NOTHING_STEP = "Nothing to do now: checked {checked}, the agents looked at {agents}, nothing for samt next to write."
"""Home's first row once the folder is set up with a goal (screen H1 of
the plan): the one step that makes sense now, its price,
and what Enter does."""


def next_step(facts: Facts) -> Todo | str | None:
    """The one step that makes sense now (item 2 of the plan),
    chosen by code, the first of these that applies: None while the folder
    is not set up, the goal is missing or still the scaffold, or the guide
    just set it up (Start here and *Next* as before); the state file behind
    the disk; no check this session, or files changed since it; the agents
    never ran, or files changed since they last looked (or a result too old
    to say); an instruction `samt next` could write; else the one line that
    there is nothing to do. It suggests and requires nothing (the agent
    layer's rule 6): Start here after the guide and *Needs you* stay."""
    if facts.missing or facts.scaffold or not facts.set_up or facts.fresh or facts.inputs is None:
        return None
    steps = facts.steps or StepFacts()
    if facts.behind:
        return Todo(number="", words=SYNC_STEP, does="sync it", runs="sync")
    if facts.report is None:
        return Todo(number="", words=CHECK_STEP.format(price=facts.price), does="check", runs=CHECK_RUNS)
    if steps.since_check:
        words = CHECK_AGAIN_STEP.format(files=_count(steps.since_check, "file"), clock=steps.checked_at, price=facts.price)
        return Todo(number="", words=words, does="check", runs=CHECK_RUNS)
    if facts.agents is None and steps.unbuilt and criteria_counts(facts.report)[0] == 0:
        # Nothing built: the agents would read an empty project and spend
        # for nothing. The coding agent first; the agents once something changed.
        if facts.named:
            more = (f"  {steps.next_cost}",) if steps.next_cost else ()
            words = WRITE_FIRST_STEP.format(words=facts.named[0].words)
            return Todo(number="", words=words, more=more, does="write it", runs=NEXT_RUNS)
        return start_step(facts)
    agents = None
    if facts.agents is None:
        agents = AGENTS_FIRST_STEP
    elif steps.agents_since is None:
        agents = AGENTS_OLDER_STEP.format(clock=steps.agents_at or facts.agents.moment)
    elif steps.agents_since:
        agents = AGENTS_AGAIN_STEP.format(files=_count(steps.agents_since, "file"))
    if agents is not None:
        more = (f"  {steps.agents_cost}",) if steps.agents_cost else ()
        return Todo(number="", words=agents, more=more, does="run them", runs=AGENTS_RUNS)
    if facts.named:
        more = (f"  {steps.next_cost}",) if steps.next_cost else ()
        return Todo(number="", words=WRITE_STEP.format(words=facts.named[0].words), more=more, does="write it", runs=NEXT_RUNS)
    return NOTHING_STEP.format(checked=steps.checked_at or "--:--", agents=steps.agents_at or facts.agents.moment)


def start_step(facts: Facts) -> Todo:
    """The *Next step* row while nothing is built: start the coding agent
    and send it the first message, which Enter (or `ctrl+c`) copies -- the
    same words as Home's *Next* after the guide (screen G5)."""
    from samt.notes import FIRST_MESSAGE

    if facts.agent:
        start = f"Start {facts.agent_title} here: {facts.agent}" if facts.agent_title else f"{START_AGENT}: {facts.agent}"
    else:
        start = START_AGENT
    return Todo(number="", words=START_STEP, more=(start, SEND_FIRST, f"  {FIRST_MESSAGE}", START_LATER), does="copy the first message", runs=COPY_RUNS)


def _count(number: int, noun: str) -> str:
    return f"{number} {noun}{'' if number == 1 else 's'}"


def from_the_checks(report: Report | None) -> list[Todo]:
    """Each Done line contradicted, then each guard broken: the report's own
    contradictions and `GUARD_BROKEN` tags, in its order, never recomputed."""
    if report is None:
        return []
    rows: list[Todo] = []
    lines: dict[str, list[str]] = {}
    for result in report.contradictions:
        keys = lines.setdefault(result.contradicted_item or "", [])
        key = f"{result.claim.phase}.{result.claim.criterion}"
        if key not in keys:
            keys.append(key)
    for item, keys in lines.items():
        rows.append(
            Todo(
                number=", ".join(keys),
                words=CONTRADICTED_WORDS,
                more=(f"> {item}",),
                does="open Contradictions",
                opens="contradictions",
            )
        )
    for phase in report.phases:
        for criterion in phase.criteria:
            if tag(criterion) == GUARD_BROKEN:
                rows.append(
                    Todo(
                        number=f"{phase.number}.{criterion.number}",
                        words=BROKEN_WORDS,
                        more=(criterion.text,),
                        does="open Phases",
                        opens="report",
                    )
                )
    return rows


def from_the_agents(agents: Agents | None) -> list[Todo]:
    """The agents' kept findings, in the order the result section shows them:
    each its kind, then `on <where>: <concern>` -- the path apart from the
    sentence (item 8 of the plan) -- the older-goal
    note beneath."""
    if agents is None:
        return []
    return [
        Todo(
            number=opinion.kind,
            words=f"on {opinion.where}: {opinion.concern}",
            more=(f"({opinion.note})",) if opinion.note else (),
            does="open Agents",
            opens="agents",
        )
        for opinion in agents.opinions
    ]


def yours_to_do(facts: Facts) -> list[Todo]:
    """The person's own: the state file behind the disk, the instructions
    `samt next` could already write, and the note for the coding agent where
    it is wanted (`needs_you` leaves all of it out until both files are here)."""
    rows: list[Todo] = []
    if facts.behind:
        rows.append(Todo(number="", words=SYNC_WORDS, does="sync it", runs="sync"))
    if facts.named:
        count = len(facts.named)
        plural = "" if count == 1 else "s"
        rows.append(
            Todo(
                number="",
                words=f"samt can write {count} instruction{plural} for your coding agent: {named_words(facts.named)}",
                does="open Next",
                opens="next",
            )
        )
    if facts.no_note is not None:
        names = facts.no_note
        words = (
            NOTE_FILE_WORDS.format(files=", ".join(names), verb="has" if len(names) == 1 else "have")
            if names
            else NOTE_ANY_WORDS
        )
        rows.append(Todo(number="", words=words, does="add it", runs="note"))
    return rows


def needs_you(facts: Facts) -> list[tuple[str, list[Todo]]]:
    """The three groups, always in this order, each left out when empty."""
    if facts.missing:
        return []
    groups = (
        (FROM_THE_CHECKS, from_the_checks(facts.report)),
        (FROM_THE_AGENTS, from_the_agents(facts.agents)),
        (YOURS, yours_to_do(facts)),
    )
    return [(title, rows) for title, rows in groups if rows]


def next_words(facts: Facts) -> list[str]:
    """Home's *Next* once the guide set the folder up (screen G5): start the
    coding agent, send it the first message (`notes.FIRST_MESSAGE`, which
    `ctrl+c` copies), check. The message is one line, wrapped only on screen."""
    from samt.notes import FIRST_MESSAGE

    if facts.agent:
        start = f"Start {facts.agent_title} here: {facts.agent}" if facts.agent_title else f"{START_AGENT}: {facts.agent}"
    else:
        start = START_AGENT
    return [
        SET_UP_DONE,
        "",
        f"  1  {start}",
        f"  2  {SEND_FIRST}",
        f"       {FIRST_MESSAGE}",
        f"  3  Press shift+c to see where it stands ({facts.price})",
        *(() if facts.keyed else ("", NO_KEY_YET)),
        "",
    ]


def home(facts: Facts) -> tuple[list[str], list[tuple[str, tuple[str, ...]]], list[HomeItem]]:
    """Home: the words above (a folder with no goal, or *Next* once the guide
    set it up), the status rows, and the rows beneath -- Start here, then
    "Needs you" with its groups."""
    if facts.fresh:
        # No rows under *Next* (screen G5): the goal is the Phases pane's, the
        # mode and the hooks Settings', and the status line says them once,
        # until the first check (`watch.set_up_words`).
        status: list[tuple[str, tuple[str, ...]]] = []
        items: list[HomeItem] = []
        started = start_here(facts)
        if started:
            items.append(Title(START_HERE))
            items.extend(started)
        groups = needs_you(facts)
        if groups:
            items.append(Title(NEEDS_YOU))
            for title, rows in groups:
                items.append(Title(title, 1))
                items.extend(rows)
        return next_words(facts), status, items
    words = no_goal_words(facts.missing) if facts.missing else []
    status = [] if facts.missing else home_status(facts)
    items: list[HomeItem] = []
    step = next_step(facts)
    if step is not None:
        # The first row Enter reaches on Home (screen H1): the step, or the
        # one line that there is nothing to do, which Enter does nothing on.
        items.append(Title(NEXT_STEP))
        items.append(step if isinstance(step, Todo) else Todo(number="", words=step))
    started = start_here(facts)
    if started:
        items.append(Title(START_HERE))
        items.extend(started)
    groups = needs_you(facts)
    if groups:
        items.append(Title(NEEDS_YOU))
        for title, rows in groups:
            items.append(Title(title, 1))
            items.extend(rows)
    return words, status, items


def home_text(facts: Facts) -> list[str]:
    """Home as plain lines: what a chat turn is shown, and what tests read."""
    words, status, items = home(facts)
    out = list(words)
    width = max((len(label) for label, _ in status), default=0)
    for label, lines in status:
        for index, line in enumerate(lines):
            out.append(f"{label if index == 0 else '':<{width}}  {line}")
    for item in items:
        if isinstance(item, Title):
            if item.level == 0:
                out.append("")
            out.append(item.line())
        else:
            out.extend(item.lines())
    return out


# --- History: `samt history`'s lines, a run opened to its report ------------------------


@dataclass(frozen=True)
class Recorded:
    """One run of `samt history`'s table: its row as the command prints it,
    and the report the entry holds, issued then."""

    row: str
    moment: str
    report: Report


@dataclass(frozen=True)
class Runs:
    """The History pane's Runs tab: `samt history`'s output cut where its
    table's rows are -- the lines above them, one `Recorded` per run (newest
    last, as the command prints them), the lines below. Display, never an
    input (the history boundary)."""

    head: tuple[str, ...]
    rows: tuple[Recorded, ...]
    tail: tuple[str, ...] = ()

    def lines(self) -> list[str]:
        return [*self.head, *(row.row for row in self.rows), *self.tail]


NO_HISTORY = "no check recorded yet: shift+c makes the first"
"""The History pane before any entry: `samt history`'s exit 2, in the window."""


def recorded_lines(run: Recorded) -> list[str]:
    """A run opened from the History pane: its report as `report.py` prints
    it, under the words that say it was issued then, against the disk as it
    was then -- never a verdict about the disk now."""
    return [ON_RECORD.format(moment=run.moment), "", *report_text(run.report).splitlines()]
