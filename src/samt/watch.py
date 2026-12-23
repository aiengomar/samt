"""`samt watch [ROOT]`: the report, kept current, on one screen.

A full-screen view of what `samt .` prints, open beside the terminal where a
coding agent works: the phases, each criterion's state, the verdict counts,
the CONTRADICTED banner where it cannot be missed, whether PROJECT_STATE.md is
behind the disk, and when the last run was. It refreshes when files change,
never on a timer, and it refreshes only what is free unless asked otherwise.

Three tiers, each with its price stated:

- **look again** — free. Runs when a relevant file changed (after a short
  quiet period) or on `shift+l`: the two input files are re-read, the disk
  re-walked, the state file's stale check redone. And, once a check exists in
  this session, the verifier is asked to *look again*: `cli.recheck`
  re-judges the last proposal's claims against the disk as it is now. No
  model is involved; it is still the verifier's word. A file the agent just
  created turns UNVERIFIED into VERIFIED; a Done line the agent just wrote
  naming a path a failing claim names turns it CONTRADICTED. It can only say
  less than a fresh proposal would — it cannot claim anything the model never
  saw — and the header says which it is showing.
- **check** — exactly `samt check`: one model call, or none on a goal code
  checks end to end (`cli.needs_a_model`, the rule `full_run` follows; every
  place the window prices `shift+c` asks it). Only on `shift+c`, or once at
  launch with `--run`. Nothing else calls the model: not a save, not a
  commit, not a timer. The header counts the checks and the model calls they
  made, so the cost is visible. `shift+r`, the check's key before it was
  named for `samt check`, starts nothing and says where it went.
- **chat** — at least one model call, at most `chat.MAX_CALLS` + 1 (the pick's
  call first, item 5 of the plan), and only on
  Enter in the field `/` focuses. A model narrates the verdicts already on
  screen over `chat.py`'s five tools (the MCP server's, served from the
  session's own data); it issues none, and it cannot start a run. The price
  is in the field's placeholder before it is paid, the status line while it
  is being paid, and the header's count after.
- The verifier's second look is skipped when nothing observable changed
  (same inputs, same snapshot), so a look whose tests wrote an artifact
  converges instead of cycling, and it is refused when the goal file changed
  (claims point at criteria by number): then the verdicts are labelled stale
  until `shift+c`.

What this module never does: it computes no verdict, no tag and no "met" —
every line of report content is `report.py`'s, turned into styled text by
pattern; it writes nothing of its own -- the `.samt/history/` entry a completed
check leaves behind is `cli.record`'s, on the worker thread (a look again, a
question and a failed check write nothing, and no verdict on screen ever comes
from there), and a command a person starts from a row writes what that
command writes, through its own body; it reads `--run-tests` from the launch command line only, captured
once like `server.py` does. The pipeline stays
synchronous: one thread worker at a time runs it, and file-system events cross
into the app only through `call_from_thread`. A watcher that cannot start
(inotify limit, a network share) is a note in the footer; `shift+l` and `shift+c` still
work. This is the only module that imports Textual or watchdog, and `cli.py`
imports it lazily, so `samt .` never pays for either.

`Session` is the whole state and is plain Python: every transition is a method
that returns which tier, if any, to start next, so the rules above are tested
without a terminal. `WatchApp` is the thin shell that runs them.

The window is a frame (the plan): a header line across the
top, with the alerts that qualify every verdict beneath it; a sidebar on the
left naming the seven panes (`PANES`) -- Home, Phases, Agents, Next, History,
Files, Settings -- each opened by Enter on its item or by its Shift + letter
from anywhere outside the ask field; the pane chosen; and under it the bottom
block: the peek, the chat, the ask field, the hints -- the chat and the ask
field stepping aside while a command's conversation runs on the pane shown
(`Session.asked_here`), so a paid question's four items have the rows at 80
by 24. Moving the sidebar's
highlight changes no pane; Enter does, and moves focus into it; Escape brings
focus back to the sidebar. Under `WIDE_COLUMNS` the sidebar is a rail of
letters, and under `RAIL_COLUMNS` it is hidden until Tab opens it over the
pane. Home is what opens (`views.home`): where the project stands, then
Start here before the session's first check, and "Needs you" in three groups
-- the report's contradictions and broken guards, the agents' findings, what
is the person's to do; Enter on a row opens the pane or tab it names, or
starts the command it names. Phases holds the report screen and its three derived views as
tabs (`TABS`); Files holds the tree. History and Settings show commands'
own lines under tab rows of their own (`HISTORY_TABS`, `SETTINGS_TABS`):
`samt history` (its runs, Enter opening one to its report as recorded; one
criterion's timeline; the spend), `samt setup --show`, `samt doctor
--offline`, what `samt measure` recorded, bare `samt hooks` -- each read by
the command's own function through `cli` when its tab opens, on a worker of
its own (`read_tab`), never a model, never a write, and each broken at the
pane's width under its own column (`reflowed`). Agents shows the newest stored
result of `samt agents` and, under it, the row Enter runs them on; Next,
`samt next`'s store read back -- the instructions approved and waiting,
delivered, cancelled, how many deleted -- what it could name now, and the
row Enter starts it on.

A command the window starts (`COMMANDS`: `samt sync --write` and `samt init
--write`, with its draft and its note, from Home; `samt setup`, `samt pause`
and `samt resume` from Settings' Setup tab; `samt hooks --install`, after a
list of the coding agents to tick, and `--uninstall` from its Hooks tab, each
listing the files it would change and asking first; `samt agents` from the
Agents pane and `samt next` from the Next pane, each one's checks' report
then the Phases pane's; `samt check --deep` from the Report tab's row, its
report the Phases pane's and its observations a section of their own under
the outline; `samt doctor`'s probe from the Health tab -- the last two asking
`Run it? [y/N]` where the command line asks nothing; `samt seal` from the
Sealed tab; `samt measure` and its agents layer from the Measure tab, the
sample project it is on said on the status line while it runs) runs as a
conversation: the command's own body in `cli`, on the worker, with a
pane's `Talk` (`Bridge`) in place of the terminal's -- every line it prints
shown in its pane in order, every question answered in the pane's own field
under it (`AnswerField`; a key in `HiddenField`, which draws nothing),
Escape as end of input, never a yes. One at a time, holding the worker as a
check does (`Tier.COMMAND`); its lines stay in the pane until the next one
starts there; a free look follows it. While it waits, another pane says so
under the header and the sidebar puts a dot beside its pane, and `ctrl+q`
(or `shift+q` outside a field) asks before it stops it (`QUIT_ASK`). Once a conversation ends the window
reads the answers again, and what `samt setup` answered holds from then on:
the model a question goes to, and -- beside what was typed at launch --
whether the test commands run and how long each may take (`answers_said`).

`shift+t` opens the file tree (`tree.py`), the Files pane: the snapshot's files with
the report's verdicts placed beside the ones the claims' evidence names,
directories folded to counts, a file no claim named tagged `[unexamined]`.
The same session data, joined on the path — the tree computes no verdict and
writes nothing, and the report it sits beside is not touched.

`shift+d` opens the distance view (`views.py`), a tab of Phases: the phases as a timeline
with the report's labels, each phase's criteria counted by the report's tag —
met, not met, unexamined — and a three-segment bar for the current phase, no
percentage. Every number is a count of a word the report printed; the width
of the bar is the window's and nothing else about the view is.

The look is three tones and nothing else (`PALETTE`): the text, a secondary
tone for hints and for every tag that means nobody looked, and a bright tone
for headings and VERIFIED. The terminal's own background stays. CONTRADICTED
is reverse video — dark text on a light block — in the banner, the claim
column, the tree and both two-sided views alike (`_ALARM`, one constant).
The header is one line -- the wordmark and the project (`header`), the
phase-of-N, the session's runs and the times on the right (`header_right`)
-- over the alerts (`alerts`) and a rule; the compass-needle mark (`MARK`)
sits at the top of the sidebar when the window has room for it. On the
Report tab the overview (`views.overview`) sits under the
tab row behind its own rule: one line per phase led by the glyph
`report.phase_label`'s word picks (or "not checked" before a run; the one-line
strip when the window is short, `SHORT_ROWS`), then a bar over every
criterion of the goal with its three counts beside it. The body is the
report's own summary lines (`summary`), the banner, and the outline
(`views.outline` in an `Outline` tree): the same report lines nested by
`report.py`'s indentation grammar, the current phase open and the others
folded to their heading — Enter folds and unfolds, and `views.flat` of the
outline is `body`, so the fold hides lines and never rewrites one. A line
that does not fit its row ends in an ellipsis (`trimmed`, `clamp` — the
widget's geometry, never the text's) and the peek above the footer rule
shows the highlighted line in full while it is trimmed. The contradiction
screen, and the state screen before a run, are two-sided rows (`RowItem`):
the Done line beside the claims in a 2:1 grid, a rule under each, and a long
run of same-tag lines folded behind `▸ 14 more unexamined lines`
(`views.fold_rows`, `FoldItem`, Enter unfolds). The state screen after a run
is `views.state_items`: a heading per section (`HeadingItem`), one row per
Done line (`EntryItem` — the status cell, the glyph, the line trimmed to the
row; Enter opens it to its names and its claims) and a section's tail behind
a fold. Every command is a capital — Shift + letter, `!` — and means the same
thing whether the ask field has focus or not (`COMMAND_KEYS`, `AskField`),
except the seven pane keys, which type their letter in the field so a
question can start with "How", and `shift+r`, retired, which types `R` in
the field and outside it only says that the check is `shift+c` now; a
lowercase letter types in the field and
does nothing outside it; `/` focuses the field and Escape leaves it. The field's cursor blinks, bright and
underlined, while it has focus, and nothing else on the screen blinks. All of
it is display over data already on screen, and a test pins that no colour
outside the palette is ever emitted.
"""

from __future__ import annotations

import io
import os
import queue
import re
import textwrap
import time
import traceback
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field, replace
from datetime import datetime
from difflib import SequenceMatcher
from enum import Enum
from functools import partial
from pathlib import Path

from rich.console import Console, Group, RenderableType
from rich.padding import Padding
from rich.rule import Rule as RichRule
from rich.color import Color as RichColor
from rich.segment import Segment, Segments
from rich.style import Style
from rich.style import Style as RichStyle
from rich.table import Table
from rich.text import Text
from textual.actions import SkipAction
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, ScrollableContainer, Vertical, VerticalScroll
from textual._time import get_time as key_clock
from textual.events import Event, Key, Paste, Resize
from textual.geometry import Region
from textual.scrollbar import ScrollBar, ScrollBarRender
from textual.strip import Strip
from textual.theme import Theme
from textual.timer import Timer
from textual.widget import Widget
from textual.widgets import ContentSwitcher, Input, ListItem, ListView, Rule, Static, Tree
from textual.widgets.tree import TreeNode
from textual.worker import Worker, WorkerState
from watchdog.events import (
    FileCreatedEvent,
    FileDeletedEvent,
    FileModifiedEvent,
    FileMovedEvent,
    FileSystemEvent,
    FileSystemEventHandler,
)
from watchdog.observers import Observer

from samt.chat import MAX_CALLS, WITHHELD, ChatView, Pick, Turn, exchanges
from samt.chat import ask as chat_ask
from samt.chat import measured as pick_measured
from samt.chat import pick as chat_pick
from samt import ledger
from samt.cli import (
    NEXT_COPY_BEGIN,
    PICK_ENTER,
    NEXT_COPY_END,
    NO_AGENT,
    GoalChanged,
    Run,
    SealedTab,
    Talk,
    agents_body,
    seal_body,
    sealed_tab,
    check_body,
    env_unconfirmed,
    converse,
    doctor_body,
    first_run_body,
    GUIDE_COMMAND,
    next_body,
    next_candidates,
    next_store,
    home_next,
    has_key,
    hooks_agents,
    hooks_body,
    init_body,
    note_body,
    note_wanted,
    pause_or_resume,
    setup_body,
    sync_body,
    full_run,
    needs_a_model,
    recheck,
    record,
    spend_commands,
    spend_sealed,
    staleness,
    step_facts,
    check_most,
    destination,
    within_budget,
    agents_lines,
    agents_summary,
    health_lines,
    history_criterion,
    history_runs,
    history_spend,
    hooks_lines,
    measure_lines,
    measure_row,
    observation_lines,
    on_record,
    retried_line, typed_price,
    setup_lines,
    wire,
)
from samt.init import is_scaffold
from samt.loader import FINAL_RESULT, PROJECT_STATE, LoaderError, casefolds, load
from samt.models import Inputs, Snapshot, Verdict
from samt.proposer import ProposerError, resolve_model, selected
from samt.screen import (
    PASTE_BREAK,
    WIDTH,
    YES_NO,
    Breaks,
    Cancelled,
    a_choice,
    choice_words,
    in_latin,
    noting,
    other_script,
    money,
    plural,
    unbroken,
)
from samt.screen import door
from samt.screen import doors as screen_doors
from samt.notes import ADD_IT, CHOOSE, FIRST_MESSAGE
from samt.report import (
    BANNER,
    COMMAND_NOT_CLAIMED,
    DROPPED,
    GUARD_BROKEN,
    GUARD_HOLDS,
    MET,
    NOT_MET,
    NOT_PROPOSED,
    NOT_RUN,
    PLACEHOLDER_TAG,
    SYMBOL_NOT_CLAIMED,
    contradiction_lines,
    criteria_counts,
    goal_lines,
    header_lines,
    phase_lines,
    render_text,
    tag,
)
from samt.snapshot import SnapshotError, skipped, take
from samt.sync import STALE, stale
from samt.tree import Built, Dir, Part
from samt.setup import Answers, timeout_for
from samt.trust import DEFAULT, Consent
from samt.trust import UNTIL_FRESH
from samt.trust import load as load_trust
from samt.tree import build as build_tree
from samt.views import (
    FROM_THE_AGENTS,
    StepFacts,
    MODEL_CALL,
    NO_HISTORY,
    NO_MODEL_CALL,
    STATUS_WIDTH,
    Agents,
    Entry,
    Facts,
    Fold,
    Named,
    NextStore,
    Heading,
    Item,
    Line,
    Node,
    OpenKey,
    Row,
    Runs,
    Title,
    Todo,
    next_step,
    AGENTS_ASK,
    agent_lines,
    agents_pane,
    agents_rows,
    next_pane,
    next_rows,
    health_rows,
    AGENTS_RUNS,
    CHECK_RUNS,
    COPY_RUNS,
    NEXT_RUNS,
    PROBE_RUNS,
    KEPT_RUNS,
    kept_row,
    report_rows,
    sealed_rows,
    SEALED_ABOUT,
    contradictions,
    hooks_rows,
    measure_rows,
    setup_rows,
    recorded_lines,
    distance,
    home,
    home_text,
    no_goal_phases,
    outline,
    wrote_keys,
    overview,
    rows_text,
    state,
)
from samt.views import text as plain_lines


def harden_widgets() -> None:
    """Make every string the window draws obey `screen.printable`'s rule.

    Every string a widget draws becomes a Textual `Content` or a Rich `Text`,
    and each strips control codes as it is built -- but only five (bell,
    backspace, the vertical tab, form feed, carriage return): ESC and C1 went
    through to the terminal, so a criterion carrying `\\x1b]52;...` could write
    to the clipboard or draw over a verdict (the security review of
    2026-11-25, M1). Each library binds its table as a default argument
    when the function is defined, so the table is extended in place, once,
    when this module is imported; every widget, a pane added later
    included, is covered. Private names, so `tests/test_watch.py` renders
    the window's terminal bytes and fails if an upgrade moves them."""
    from rich import control as rich_control
    from textual import content as textual_content

    from samt.screen import CONTROL

    for table in (rich_control._CONTROL_STRIP_TRANSLATE, textual_content._CONTROL_STRIP_TRANSLATE):
        table.update(dict.fromkeys(CONTROL))


harden_widgets()

DEBOUNCE = 0.3

AUTO_INTERVAL = 15 * 60
"""Seconds between two proposals Automatic mode makes on its own: the floor
under the daily limit's ceiling. The debounce is a fraction of a second, and a
save storm would otherwise spend a day's limit in minutes. A constant, not a
flag, until someone needs the knob (the ideas list)."""
"""Seconds of quiet after the last file event before one look runs."""

DERIVED = ("distance", "state", "contradictions")
"""The screens `views.py` draws, each behind its own key (`shift+d`, `shift+s`, `!`):
three of the Phases pane's tabs."""

PANES: tuple[tuple[str, str, str], ...] = (
    ("home", "Home", "h"),
    ("phases", "Phases", "p"),
    ("agents", "Agents", "a"),
    ("next", "Next", "n"),
    ("history", "History", "y"),
    ("files", "Files", "f"),
    ("settings", "Settings", "o"),
)
"""The sidebar, in its order: each pane's id, its name and the letter that
opens it from anywhere outside a field (`h` is Home's, so History is `y`;
`s` stays the state view's, so Settings is `o`). Lowercase since 2026-11-04
(the plan, item 2); the capital opens it too, so
nothing learned is lost, and inside a field every letter types. A letter is
an extra: on a keyboard layout without Latin letters it arrives as another
character, and ↑↓ on the sidebar open every pane."""

PANE_IDS = tuple(pane for pane, _, _ in PANES)

TABS: tuple[tuple[str, str, str], ...] = (
    ("report", "Report", ""),
    ("distance", "Distance", "shift+d"),
    ("state", "State", "shift+s"),
    ("contradictions", "Contradictions", "!"),
    ("sealed", "Sealed", ""),
)
"""The Phases pane's tabs: the report screen and the three derived views, each
with the key that opens it from anywhere, and the sealed tests (`samt seal`),
whose text no chat turn is handed (`chat.WITHHELD`)."""

TAB_IDS = tuple(tab for tab, _, _ in TABS)

HISTORY_TABS: tuple[tuple[str, str, str], ...] = (
    ("runs", "Runs", ""),
    ("criterion", "Criterion", ""),
    ("spend", "Spend", ""),
)
"""The History pane's tabs: `samt history`, `--criterion` and `--spend`."""

SETTINGS_TABS: tuple[tuple[str, str, str], ...] = (
    ("setup", "Setup", ""),
    ("health", "Health", ""),
    ("measure", "Measure", ""),
    ("hooks", "Hooks", ""),
)
"""The Settings pane's tabs: `samt setup --show`, `samt doctor --offline`,
what `samt measure` recorded, bare `samt hooks`."""

PANE_TABS: dict[str, tuple[tuple[str, str, str], ...]] = {
    "phases": TABS,
    "history": HISTORY_TABS,
    "settings": SETTINGS_TABS,
}
"""Every pane with a tab row, and its tabs in order."""

READ_TABS = ("runs", "criterion", "spend", "setup", "health", "measure", "hooks", "sealed")
"""The tabs whose lines a command's own function reads off the disk when the
tab opens (`read_tab`), on a worker of its own: never a model, never a write.
The `Sealed` tab is read again after every look and check while it is open:
a sealing, a removal or a rewritten goal changes what it lists."""


def tab_ids(pane: str) -> tuple[str, ...]:
    return tuple(tab for tab, _, _ in PANE_TABS[pane])

RAIL_COLUMNS = 60
"""Under this many columns the sidebar is hidden, and Tab opens it over the pane."""

WIDE_COLUMNS = 96
"""Under this many columns (and from `RAIL_COLUMNS` up) the sidebar is a rail
of letters; from here it is the full sidebar, names and keys."""

SIDEBAR = 15
RAIL = 4
"""The sidebar's width at full size and as a rail, its right border included."""


def sidebar_width(width: int) -> int:
    """The columns the sidebar takes at a window `width`: the pane gets the rest."""
    if width >= WIDE_COLUMNS:
        return SIDEBAR
    if width >= RAIL_COLUMNS:
        return RAIL
    return 0


def pane_width(width: int) -> int:
    """The cells a pane's lines may use at a window `width`: the window less
    the sidebar and the pane's padding. A bar's width is this, never more."""
    return width - sidebar_width(width) - 2


class Tier(Enum):
    LOOK = "look again"
    """Free: inputs, disk, stale check, and the verifier's second look."""

    CHECK = "check"
    """`samt check`'s run: one model call, or none on a goal code checks end
    to end."""

    CHAT = "chat"
    """One question answered: at least one model call, at most `chat.MAX_CALLS`."""

    COMMAND = "command"
    """A command run in a pane as a conversation (`COMMANDS`): its own body,
    its own price -- free, or asked for inside it, as the command line asks
    (setup's probe: its four items, then `[y/N]`)."""


COMMANDS: dict[str, tuple[str, Callable[[Path, Talk], None]]] = {
    "sync": ("samt sync --write", lambda root, talk: sync_body(root, write=True, details=False, talk=talk)),
    "pause": ("samt pause", lambda root, talk: pause_or_resume(root, False, paused=True, talk=talk)),
    "pause-all": ("samt pause --all", lambda root, talk: pause_or_resume(root, True, paused=True, talk=talk)),
    "resume": ("samt resume", lambda root, talk: pause_or_resume(root, False, paused=False, talk=talk)),
    "resume-all": ("samt resume --all", lambda root, talk: pause_or_resume(root, True, paused=False, talk=talk)),
    "setup": ("samt setup", lambda root, talk: setup_body(root, Answers(), store=None, talk=talk)),
    "init": ("samt init --write", lambda root, talk: init_body(root, write=True, draft=False, details=False, talk=talk, home=True)),
    "draft": ("samt init --write --draft", lambda root, talk: init_body(root, write=True, draft=True, details=False, talk=talk, home=True)),
    "note": ("samt init --write", lambda root, talk: note_body(root, talk=talk)),
    "guide": (GUIDE_COMMAND, lambda root, talk: first_run_body(root, talk, home=True)),
    "hooks-remove": (
        "samt hooks --uninstall",
        lambda root, talk: hooks_body(root, install=False, agent=None, talk=talk, confirm=True),
    ),
    "measure": ("samt measure", lambda root, talk: measure_row(root, agents=False, talk=talk)),
    "measure-agents": ("samt measure --layer agents", lambda root, talk: measure_row(root, agents=True, talk=talk)),
}
"""What a row of a pane starts (`views.Todo.runs`): the command as it would
be typed, and its body in `cli` -- the one the command line runs, with a
pane's `Talk` in place of the terminal's. Step 4 of the plan
starts the free ones: sync from Home, pause and resume from Settings. Step 5
starts `samt setup` from Settings, typed with no flag: its five questions, the
key in the hidden field, the price where the provider sends none, and the
probe's own question, each answer recorded by setup's own functions. Step 6
starts `samt init --write` from Home, with init's offers in init's order and
its closing steps left to Home itself, and the draft's own row: its offer,
the four items and `[y/N]`, reached directly (`cli.init_body`'s `home`).
Step 7 starts `samt hooks --uninstall` from Settings' Hooks tab, and the
install beside it through `install_command`, each listing what it would
change and asking before anything is written (`cli.hooks_body`'s `confirm`).
Step 8 starts `samt agents` from the Agents pane through `agents_run`: its
four items, then its question, before anything is spent. Step 9 starts
`samt next` from the Next pane through `next_run`: its four items and
question, then each instruction's `[a/e/d]`, the edit read as a paragraph in
the pane's field. Step 10 starts `samt check --deep` from the Report tab
through `investigate_run` and `samt doctor`'s probe from the Health tab
through `probe_run`: each one's four items, then `Run it? [y/N]`, which the
command line does not ask (question 11). Step 11 starts `samt seal` from the
`Sealed` tab through `seal_run`: show, run, remove, run every one, or a draft
-- its four items and `Run it? [y/N]` before its first call, then the
session's own questions. Step 12 starts `samt measure` and `samt measure
--layer agents` from Settings' Measure tab (`cli.measure_row`): the
command's four items and `Run it? [y/N]`, one line a sample project under
`Running`, the project it is on said on the status line, and the result."""


DOORS: dict[str, str] = {
    "samt hooks --install": "Settings, Hooks tab",
    "samt setup": "Settings, Setup tab",
    "samt sync --write": "Home, sync",
    "samt resume": "Settings, Setup tab",
}
"""Where the window runs a command a line tells a person to run (item 9 of
the plan): the command as typed, and the place --
a pane, a tab -- that does it here. A command's line asks its `Talk` for
the words (`Talk.door`, `screen.door`): its own bytes at a terminal, and
in a pane its words for the window with this place in them; the window
sets them on the worker a body or a tab's read runs on (`_noted`). A
pane's own words name the place too (`mode_words`, `check_notes`)."""


def trust_words(note: str | None) -> str | None:
    """The trust file's note (`trust.load`) in the window's words: it ends
    naming `samt setup` at a terminal (`trust.UNTIL_FRESH`), and the window
    names its place (item 9). `trust.py` imports nothing of Samt's, so the
    window puts its words in afterwards."""
    if note is None:
        return None
    with screen_doors(DOORS):
        fresh = door("samt setup", terminal=UNTIL_FRESH, window="setup records fresh ones ({place})")
    return note.replace(UNTIL_FRESH, fresh)


def install_command(ticked: Iterable[str]) -> tuple[str, Callable[[Path, Talk], None]]:
    """The Hooks tab's install as `COMMANDS` holds a command: `samt hooks
    --install` with an `--agent` per agent ticked, in the status's order, or
    `--agent none` -- the pre-commit alone -- with none ticked; its body
    `cli.hooks_body` with those names and the window's confirmation."""
    names = list(ticked) or [NO_AGENT]
    command = "samt hooks --install " + " ".join(f"--agent {name}" for name in names)
    return command, lambda root, talk: hooks_body(root, install=True, agent=names, talk=talk, confirm=True)


def agents_run(
    run_tests: bool, timeout: float | None, checked: Callable[[Run], None], stored: Callable[[str], None] | None = None
) -> tuple[str, Callable[[Path, Talk], None]]:
    """The Agents pane's run as `COMMANDS` holds a command: `samt agents` with
    `--run-tests` and `--timeout` as the window was started with them -- the
    answers `samt setup` recorded join them inside the body, as on the command
    line -- and its body `cli.agents_body`: the same four items and question,
    the same checks, the same three agents and judge (`cli.run_agents`), the
    same store. `checked` is handed the checks' run once it is recorded, so
    the Phases pane takes its report as after `shift+c`; `stored`, the
    result's instant once it is stored (`Talked.stored_at`)."""
    command = "samt agents" + (" --run-tests" if run_tests else "") + (f" --timeout {timeout:g}" if timeout is not None else "")
    return command, lambda root, talk: agents_body(
        root,
        run_tests=run_tests,
        timeout=timeout,
        judge_model=None,
        judge_provider=None,
        no_git=False,
        details=False,
        talk=talk,
        checked=checked,
        stored=stored,
    )


def next_run(run_tests: bool, timeout: float | None, checked: Callable[[Run], None]) -> tuple[str, Callable[[Path, Talk], None]]:
    """The Next pane's run as `COMMANDS` holds a command: `samt next` with
    `--run-tests` and `--timeout` as the window was started with them -- the
    answers `samt setup` recorded join them inside the body, as on the
    command line -- and its body `cli.next_body`: the same four items and
    `Run the checks and write? [y/N]`, the same checks, `To write`, each
    instruction under its title with `[a/e/d]`, the same edit and the same
    store, then the result. Never `--template`: a row is the command as a
    person types it. `checked` is handed the checks' run once it is
    recorded, so the Phases pane takes its report as after `shift+c`."""
    command = "samt next" + (" --run-tests" if run_tests else "") + (f" --timeout {timeout:g}" if timeout is not None else "")
    return command, lambda root, talk: next_body(
        root, run_tests=run_tests, timeout=timeout, template=False, details=False, talk=talk, checked=checked
    )


def check_run(run_tests: bool, timeout: float | None, checked: Callable[[Run], None]) -> tuple[str, Callable[[Path, Talk], None]]:
    """`shift+c` as the Report tab's conversation, when the project's `.env`
    names a destination the record does not hold (`cli.env_unconfirmed`):
    `samt check` with the window's flags and its body `cli.check_body`,
    whose gate (`cli.permit_call`) says what the `.env` set and asks `[y/N]`
    before anything is sent, as at the command line; a yes goes on to the
    same screen and run, handed to `checked` once recorded."""
    command = "samt check" + (" --run-tests" if run_tests else "") + (f" --timeout {timeout:g}" if timeout is not None else "")
    return command, lambda root, talk: check_body(
        root,
        run_tests=run_tests,
        timeout=timeout,
        deep=False,
        observe=None,
        details=False,
        json_output=False,
        talk=talk,
        checked=checked,
    )


def investigate_run(run_tests: bool, timeout: float | None, checked: Callable[[Run], None]) -> tuple[str, Callable[[Path, Talk], None]]:
    """The Report tab's row as `COMMANDS` holds a command (step 10 of
    the plan): `samt check --deep` with `--run-tests` and
    `--timeout` as the window was started with them, and its body
    `cli.check_body` -- the same screen, the same gate, the same
    investigation, the same history entry and ledger lines -- with two
    differences a row makes: it asks `Run it? [y/N]` after the screen,
    where `o` turns the observations the other way first (`ask_first`,
    question 11), and the run is handed to `checked` once recorded, so the
    Phases pane shows its report and its observations as after `shift+c`.
    Never `--observe` or `--no-observe` at the start: the measured default
    decides, as on the command line, until `o` is answered."""
    command = "samt check --deep" + (" --run-tests" if run_tests else "") + (f" --timeout {timeout:g}" if timeout is not None else "")
    return command, lambda root, talk: check_body(
        root,
        run_tests=run_tests,
        timeout=timeout,
        deep=True,
        observe=None,
        details=False,
        json_output=False,
        talk=talk,
        checked=checked,
        ask_first=True,
    )


def probe_run(
    env: tuple[tuple[str, ...], str | None], checked: Callable[[tuple[str, ...]], None]
) -> tuple[str, Callable[[Path, Talk], None]]:
    """The Health tab's line as `COMMANDS` holds a command: `samt doctor`,
    online, its body `cli.doctor_body` with what the window's launch read of
    `ROOT/.env` set (`env`, the key line's provenance) and the probe's four
    items and `Run it? [y/N]` before its call, where the command line asks
    nothing (question 11). A no spends nothing; the checks it prints after a
    yes are the command's, handed to `checked` so the tab shows them."""
    return "samt doctor", lambda root, talk: doctor_body(
        root, offline=False, json_output=False, verbose=False, talk=talk, env=env, ask_first=True, checked=checked
    )


def seal_run(runs: str, timeout: float | None) -> tuple[str, Callable[[Path, Talk], None]]:
    """A row of the `Sealed` tab as `COMMANDS` holds a command (step 11 of
    the plan): `views.sealed_rows`' `runs`, `samt seal`'s
    arguments after the root -- `P.C` alone to draft, or `--show`, `--run`,
    `--remove` -- as typed in the project's folder, with `--timeout` where a
    test runs and the window was started with one; and its body
    `cli.seal_body`, the command's own. A draft asks `Run it? [y/N]` after
    its screen and before its first call (`ask_first`, question 11); a
    removal asks the command's own typed yes."""
    words = runs.split()
    assert words[0] == "seal", runs
    flags = [word for word in words[1:] if word.startswith("--")]
    named = [word for word in words[1:] if not word.startswith("--")]
    criterion = named[0] if named else None
    runs_tests = "--run" in flags or not flags
    timed = f" --timeout {timeout:g}" if timeout is not None and runs_tests else ""
    command = "samt seal ." + "".join(f" {word}" for word in words[1:]) + timed
    return command, lambda root, talk: seal_body(
        root,
        criterion,
        list_flag=False,
        show="--show" in flags,
        run_flag="--run" in flags,
        remove="--remove" in flags,
        timeout=timeout,
        talk=talk,
        ask_first=True,
    )


@dataclass
class Talked:
    """A command run in a pane as a conversation:
    what it printed, as lines, on either stream; the
    question it waits on; and how it ended. A hidden question's answer is
    never kept, not even its length: its line is the prompt alone, as
    `getpass` leaves the terminal."""

    command: str
    lines: tuple[str, ...] = ()
    partial: str = ""
    """What was printed after the last line ending: the start of the next line."""

    asking: str | None = None
    """The question waiting for its answer, as its line shows it; None when none waits."""

    secret: bool = False
    """The question waiting is answered in the hidden field."""

    code: int | None = None
    """The command's exit code once it ended; None while it runs."""

    failed: bool = False
    """It ended in a bug, kept for stderr after q."""

    handed: bool = False
    """The command handed the window its result -- a check's run, the
    doctor's checks -- which its screen then shows (`STEPS_ASIDE`)."""

    progress: str | None = None
    """Where a command that runs for minutes says it is now (`Talk.went`:
    `samt measure`'s sample project), for the status line while it runs."""

    breaks: Breaks = field(default_factory=Breaks)
    """Where `screen.wrap` broke the command's lines as it said them, noted
    on its worker (`noting`), so `reflowed` puts back together only what
    the command broke and never two of its sentences."""

    folds: dict[int, tuple[str, ...]] = field(default_factory=dict)
    """What `--details` would have printed, for the run in this pane (step
    16 of the plan): by the index in `lines` of the line
    it opens beneath -- a count line -- or -1, the command's own line, for
    what came before any. Kept only here, for as long as the window is open."""

    opened: set[int] = field(default_factory=set)
    """The count lines opened by Enter: their folds are shown beneath them."""

    selected: int | None = None
    """The count line Enter opens, once the conversation ended: the last one
    -- the result's, nearest where the pane is scrolled to -- until ↑↓ move it."""

    answered_at: int = -1
    """The index in `lines` of the last question answered; -1 before any."""

    all_open: bool = False
    """The Report tab's row (`views.kept_row`) open: everything kept, once
    the investigator's conversation stepped aside for the report."""

    stored_at: str | None = None
    """`samt agents`' result's instant as stored by this run, once it is
    (`cli.agents_body`'s `stored`); None for every other command, and for a
    run that stored nothing -- refused, said no, or failed."""

    choices: tuple[str, ...] = ()
    """The rows of the choice waiting (`Talk.choose`, the guide's), drawn
    with a mark on the one Enter answers; empty for any other question."""

    chosen: int = 0
    """The row marked, which ↑↓ move."""

    letters: tuple[str, ...] = ()
    """Each row's letter, which answers it at one key press wherever focus is
    (the plan, item 1); empty for a choice whose rows have
    none, answered by ↑↓ and Enter or a number."""

    page_at: int = 0
    """Where the screen shown begins in `lines` (`Talk.page`): the guide's
    screens replace one another; every other command's start at 0."""

    hint: str = ""
    """What the keys do on the screen shown (`Talk.hint`), for the hints row."""

    mark: str = ""
    """Where the screen shown stands (`Talk.mark`): the guide's `step 2 of 3`."""

    status: str = ""
    """The status row of the screen shown (`Talk.status`), or what it says now."""

    placeholder: str = ""
    value: str = ""
    """The next question's field: its example and the value it holds to edit
    (`Talk.field`), used once, by the question that follows."""

    went_at: float | None = None
    """When the screen shown first said where it is (`Talk.went`), for the
    guide's clock: the guide runs from its welcome, and its clock counts
    from the stage that is running (the draft's calls, the setting up)."""

    above_rows: dict[int, int] = field(default_factory=dict)
    """Each answered choice's rows in `lines`, with the line above them --
    the choice's question, or the line said before its rows -- where
    anything kept beneath one of them goes instead (`kept`). Found in the
    user's walkthrough on 2026-11-14: lines `--details` adds right after an
    answer were kept beneath the last row, and once the command ended that
    row drew a count line's mark too -- `▸ y  Yes` and `▸ n  No`."""

    def said(self, text: str) -> None:
        *done, self.partial = (self.partial + text).split("\n")
        self.lines += tuple(done)

    def kept(self, plain: str, full: str) -> None:
        """`Talk.keep`: `plain` is the text just said, and so the last lines
        here; `full` what `--details` would have printed in its place. Each
        line `full` adds is kept beneath the line of `plain` before it; each
        run of lines it has in place of some of `plain`'s, beneath the last
        of those. With nothing said (`plain` empty) it is beneath the line
        said last. Only whole lines are matched: a line still being printed
        is not a count line yet."""
        shown = plain.split("\n")[:-1]
        added = full.split("\n")
        if added and added[-1] == "":
            added.pop()
        start = len(self.lines) - len(shown)
        if start < 0 or tuple(self.lines[start:]) != tuple(shown):
            # Not the tail: said out of order, which a body never does. Kept
            # beneath the last line, so nothing --details adds is lost.
            start, shown = len(self.lines), []
        matcher = SequenceMatcher(a=shown, b=added, autojunk=False)
        for tag, first, last, begin, end in matcher.get_opcodes():
            if tag == "insert":
                under = start + first - 1
            elif tag == "replace":
                under = start + last - 1
            else:
                continue
            under = self.above_rows.get(under, under)  # never beneath a choice's row
            self.folds[under] = (*self.folds.get(under, ()), *added[begin:end])

    def count_lines(self) -> list[int]:
        """The lines Enter opens on, in order: each one something is kept beneath."""
        return sorted(at for at, lines in self.folds.items() if lines)

    def result_counts(self) -> list[int]:
        """The count lines after the last question answered: the result's. A
        command answered no has only its screen's, and focus stays where it was."""
        return [at for at in self.count_lines() if at > self.answered_at]

    def kept_lines(self) -> list[str]:
        """Everything kept, in the order it would have been printed, each
        sentence whole -- the lines the command's `wrap` broke joined -- and
        each once: what the Report tab's row opens once the investigator's
        run stepped aside, where a screen said again (`o`) kept its lines
        again."""
        sentences: list[str] = []
        for at in self.count_lines():
            before: str | None = None
            for line in self.folds[at]:
                if before is not None and sentences and self.breaks.joins(before, line):
                    sentences[-1] += " " + line.strip()
                else:
                    sentences.append(line.strip())
                before = line
        return list(dict.fromkeys(sentence for sentence in sentences if sentence))

    def toggled(self, at: int) -> None:
        """Enter on a count line: what is kept beneath it shown, or hidden again."""
        if at in self.opened:
            self.opened.discard(at)
        elif at in self.folds:
            self.opened.add(at)

    def asked(
        self, prompt: str, secret: bool, choices: tuple[str, ...] = (), chosen: int = 0, letters: tuple[str, ...] = ()
    ) -> None:
        """A question: its last line waits for the answer; a prompt of more
        lines than one (setup's probe: its four items, then `Send it?`) puts
        the lines before it in the pane, as a terminal shows them. With
        `choices`, a choice: its rows are drawn above it, `chosen` marked,
        each after its letter where `letters` gives one."""
        *done, last = (self.partial + prompt).split("\n")
        self.lines += tuple(done)
        self.asking, self.secret, self.partial = last, secret, ""
        self.choices, self.chosen, self.letters = tuple(choices), chosen, tuple(letters)

    @property
    def yes_no(self) -> bool:
        """Is the question waiting a choice with letters whose question is
        drawn above its rows, as the question shape draws it -- a `[y/N]`
        (`Bridge.ask`), or a choice a body names (`Talk.choose`'s `shown`)
        -- rather than `PICK_ENTER`'s line? Nothing is then beside the field."""
        return (
            self.asking is not None
            and bool(self.letters)
            and bool(self.asking.strip())
            and self.asking.strip() != PICK_ENTER
        )

    @property
    def pinned(self) -> str | None:
        """The line drawn beside the answer field: the question -- or, at a
        choice, its last row: its mark (and its letters) say what answers
        it, and the field's row is not spent on nothing (at 80 by 24 a paid
        question's four items must stay on screen above it, the agent
        layer's rule 5). No line under a list says what Enter does there
        (`PICK_ENTER`, the walkthrough of 2026-11-13): the hints row does."""
        if self.asking is None:
            return None
        return self.choice_block()[-1] if self.choices else self.asking

    def choice_block(self) -> list[str]:
        """A choice as drawn, whole: at a question drawn above its rows
        (`yes_no`), that question first; then its rows, the one marked `▸`,
        the rest indented, each after its letter where it has one."""
        marks = [FOLD_MARK[False] if at == self.chosen else " " for at in range(len(self.choices))]
        if self.letters:
            rows = [f"{mark} {letter}  {row}" for mark, letter, row in zip(marks, self.letters, self.choices)]
        else:
            rows = [f"{mark} {row}" for mark, row in zip(marks, self.choices)]
        if self.yes_no:
            assert self.asking is not None
            return [choice_words(self.asking), *rows]
        return rows

    def choice_rows(self) -> list[str]:
        """What is drawn of the choice above the field's row: all of it but
        its last row, which is drawn beside the field."""
        block = self.choice_block()
        return block[:-1] if self.choices else block

    def answered(self, answer: str | None) -> None:
        """The line a terminal leaves: the prompt and what was typed after it
        -- nothing after a hidden one, nothing at end of input; a choice's
        rows stay, the one answered marked (none at end of input), and
        nothing is written after them where its rows have letters."""
        assert self.asking is not None
        shown = "" if answer is None or self.secret else answer
        typed = (answer or "").strip().lower()
        if answer is None:
            self.chosen = -1  # end of input: no row was taken
        elif typed in self.letters:
            self.chosen = self.letters.index(typed)
        elif typed.isdigit() and 1 <= int(typed) <= len(self.choices):
            self.chosen = int(typed) - 1
        if self.choices:
            block = self.choice_block()
            rows = len(self.choices)
            first_row = len(self.lines) + len(block) - rows
            for at in range(first_row, first_row + rows):
                self.above_rows[at] = first_row - 1
            self.lines += tuple(block)
        else:
            self.lines += (self.asking + shown,)
        self.asking, self.secret, self.choices, self.letters = None, False, (), ()
        self.answered_at = len(self.lines) - 1

    def paged(self) -> None:
        """A new screen begins: the pane shows only what comes after."""
        if self.partial:
            self.lines += (self.partial,)
            self.partial = ""
        self.page_at = len(self.lines)
        self.progress = None
        self.went_at = None

    def ended(self, code: int | None) -> None:
        if self.partial:
            self.lines += (self.partial,)
            self.partial = ""
        self.asking, self.secret, self.choices, self.letters = None, False, (), ()
        self.code = code
        self.failed = code is None
        counts = self.count_lines()
        self.selected = counts[-1] if counts else None

    def shown(self) -> list[str]:
        """The conversation as the pane shows it: the command, what it printed
        -- since the screen shown began -- the line being printed, a choice's
        rows, and the question last."""
        tail = [self.partial] if self.partial else []
        rows = self.choice_rows() if self.asking is not None else []
        pinned = self.pinned
        return [self.command, *self.lines[self.page_at :], *tail, *rows, *([pinned] if pinned is not None else [])]

    def seen(self) -> list[str]:
        """`shown`, with what is kept beneath each count line opened: what the
        pane shows, for the chat (`talk_lines`)."""
        head, *body = self.shown()
        lines = [head, *(self.folds.get(-1, ()) if -1 in self.opened else ())]
        for at, line in enumerate(body):
            lines.append(line)
            if at in self.opened:
                lines.extend(self.folds.get(at, ()))
        return lines


# --- the session: plain state, plain transitions --------------------------------


@dataclass(frozen=True)
class View:
    """What a look needs to know about the session, copied so the thread never
    reads the live object."""

    run: Run | None
    inputs: Inputs | None
    snapshot: Snapshot | None
    checked_walk: tuple[str, ...] = ()
    """What this session's last check walked, for Home's count of files
    changed since (`cli.step_facts`)."""
    checked_at: datetime | None = None


@dataclass(frozen=True)
class Looked:
    """What one look again found: free, no model."""

    at: datetime
    inputs: Inputs | None
    problem: str | None
    """Why the inputs or the disk could not be read; None when they could."""

    snapshot: Snapshot | None
    behind: bool
    run: Run | None
    """The verifier's second look, when there was one."""

    goal_changed: bool
    moved: str | None = None
    """How far HEAD has moved since the last full run on record
    (`cli.staleness`), as the header's line; None when there is nothing to
    say. Display: no tier and no verdict reads it."""

    model_needed: bool | None = None
    """Whether a check on the inputs and walk this look read would call
    the model (`cli.needs_a_model`); None when they could not be read."""

    findings: tuple[str, ...] = ()
    """The newest stored result of `samt agents`, as lines for the Agents
    pane (`cli.agents_lines`): the agents' opinions, shown apart from every
    verdict pane. Display: no tier and no verdict reads them."""

    agents: Agents | None = None
    """The same result structured for Home's "Needs you" (`cli.agents_summary`)."""

    stored: NextStore = NextStore()
    """`samt next`'s store read back (`cli.next_store`), for the Next pane.
    Display: no tier and no verdict reads it."""

    missing: tuple[str, ...] = ()
    """Which of the two input files are not on disk: a folder with no goal."""

    scaffold: bool = False
    """FINAL_RESULT.md is still what `samt init` wrote (`init.is_scaffold`)."""

    keyed: bool = True
    """A key is there for the draft's row (`cli.has_key`). Asked only where
    Home shows that row: elsewhere a look never touches the credential store,
    so it never meets a keychain dialog."""

    no_note: tuple[str, ...] | None = None
    """Where the note for the coding agent is wanted (`cli.note_wanted`), for
    Home's "Yours to do"; asked once both files are here."""

    on_record: tuple[str, str] | None = None
    """The newest history entry's moment and summary line (`cli.on_record`),
    for Home before the session's first check. Display, never an input."""

    upcoming: tuple[str | None, str, str] = (None, "", "")
    """For Home's *Next* once the folder is set up (`cli.home_next`): the
    command that starts the one coding agent found here, and which of samt's
    hooks are installed, in the user's words."""

    steps: StepFacts | None = None
    """What Home's *Next step* row is chosen from beyond the session's facts
    (`cli.step_facts`). Display: no tier and no verdict reads it."""


@dataclass
class Session:
    """Everything the screen shows, and the rules for what runs next."""

    root: Path
    run_tests: bool
    notes: tuple[str, ...] = ()
    """Said once at launch (a `.env` problem); shown until the first run."""

    command: str = "samt watch"
    """What was typed to open the window, for the header's wordmark: `samt`
    when plain `samt` at a terminal opened it, `samt watch` otherwise."""

    consent: Consent = DEFAULT
    """The project's `samt setup` answers as last read: the mode decides what
    a file change may start, and pause stops all of it. Refreshed by the
    window before every automatic action; `run_tests` above stays as captured
    at launch until a conversation ends with other answers (`samt setup`
    run in the window), and follows them from then on."""

    today: ledger.Day | None = None
    """What the ledger says today has cost, as last read; the header shows it."""

    auto_runs: int = 0
    """Proposals Automatic mode made on its own this session."""

    auto_pending: bool = False
    """The queued run is Automatic mode's, not a keypress's."""

    look_typed: bool = False
    """The queued look is `shift+l`, which may re-run commands where a save may not."""

    runs: int = 0
    run_calls: int = 0
    """Checks this session, and those that called the model; a check on a
    goal code checks end to end calls none."""

    model_needed: bool | None = None
    """Whether the next check would call the model, by `full_run`'s own
    rule, as of the last look or check; None until known -- and then the
    window states the call, never a lower price than it may pay."""

    run: Run | None = None
    run_at: datetime | None = None
    rechecked_at: datetime | None = None
    looked_at: datetime | None = None
    inputs: Inputs | None = None
    snapshot: Snapshot | None = None
    behind: bool = False
    moved: str | None = None
    """The staleness line as the last look found it; a check clears it."""

    findings: tuple[str, ...] = ()
    """`samt agents`' newest stored result as the last look read it, for the
    Agents pane (`agents_section`)."""

    agents: Agents | None = None
    missing: tuple[str, ...] = ()
    scaffold: bool = False
    keyed: bool = True
    no_note: tuple[str, ...] | None = None
    on_record: tuple[str, str] | None = None
    upcoming: tuple[str | None, str, str] = (None, "", "")
    """What Home reads beside the report, as the last look found it (`Looked`)."""

    guided: bool = False
    """The guide set this folder up in this window: Home's *Next* follows it."""

    note_answered: tuple[str, ...] | None = None
    """Where the note was wanted, by the first look after a person answered
    the note's question this session -- on its row, or inside init's flow --
    with a no, `none` or another agent: Home's row stays away while the
    files say the same (`note_offered`), and comes back when they say
    something else, a new rules file here. Found on 2026-11-04: the row came
    back after a no on every look. Escape is no answer and leaves the row
    offered. The window keeps it nowhere: a new window offers it again, as
    `samt init --write` does."""

    note_pending: bool = False
    """A note question was answered in the conversation running; the look
    after it ends says where the note is still wanted (`note_answered`)."""

    named: int = 0
    candidates: tuple[Named, ...] = ()
    """What `samt next` could write now (`cli.next_candidates`), by kind,
    and how many, as the window last counted them after a look or a check:
    Home's words, the Next pane's."""

    stored: NextStore = NextStore()
    """`samt next`'s store as the last look read it, for the Next pane."""

    problem: str | None = None
    goal_changed: bool = False
    note: str | None = None
    """The last thing that went wrong: a provider failure, a goal that changed."""

    busy: Tier | None = None
    dirty: bool = False
    """A change arrived while busy; one more look follows."""

    run_pending: bool = False
    """`--run`: one check, made after the first look."""

    said: str | None = None
    """A word for the status line about a key just pressed -- `shift+r`'s,
    that the check is `shift+c` now; cleared when a pane or a tab opens or
    anything starts."""

    watching: str | None = None
    """None while the watcher runs; otherwise why it does not."""

    changed_at: datetime | None = None
    changes: int = 0
    checked_walk: tuple[str, ...] = ()
    """The files this session's last check walked (`Run.walked`), kept apart
    from `run`, which a look's re-check replaces with one that walked nothing."""

    steps: StepFacts | None = None
    """Home's *Next step* facts (`cli.step_facts`), as last read: by a look,
    or right after a check."""
    crashes: list[str] = field(default_factory=list)
    """Tracebacks of bugs, printed to stderr once the screen is released."""

    transcript: tuple[tuple[str, str], ...] = ()
    """The chat as shown: ("you" | "samt" | "error" | "info" | "picked" |
    "result", text) per line. A "result" line is code's (`result_words`),
    never re-sent to a model (`chat.exchanges`)."""

    picked_result: str | None = None
    """The action the chat started whose result the transcript still waits
    for -- `check`, `look_again`, `sync`, `agents`, `next` -- and, once the
    agents' command ended, `agents-ended`: its line waits for the look that
    reads their stored result. None once said."""

    picked_code: int | None = None
    """The exit code of the picked command that ended."""

    chat_calls: int = 0
    """Model calls the chat has spent this session; the header counts them."""

    chat_pending: str | None = None
    """The question being answered, or queued until the busy tier finishes."""

    chat_call_now: int = 0
    """Which model call of the turn is in flight; 0 outside a turn."""

    asks: str = ""
    """The model a question goes to and its base URL (`asks_words`), for the
    chat's price on the status row while the ask field has focus."""

    started_at: float | None = None
    """When the work in flight began (`time.monotonic`), for the status row's
    clock (the plan, item 5); None when nothing runs."""

    telling: str | None = None
    """What the run in flight said it is about to do -- the probes' extra runs
    of the user's tests -- for the status line; cleared when the run ends."""

    pane: str = "home"
    """The pane open beside the sidebar, one of `PANE_IDS`; the window opens on
    Home. Display state only — no tier reads it, and nothing a verdict depends
    on does."""

    tab: str = "report"
    """The Phases pane's tab, one of `TAB_IDS`, kept while another pane is open
    so Phases reopens where it was left."""

    history_tab: str = "runs"
    settings_tab: str = "setup"
    """The History and Settings panes' tabs (`HISTORY_TABS`, `SETTINGS_TABS`),
    each kept while another pane is open."""

    history: Runs | None = None
    """`samt history`'s runs as the Runs tab last read them (`cli.history_runs`);
    None before the first read and where there is no entry (`history_read` says which)."""

    history_read: bool = False

    opened_run: int | None = None
    """The run the Runs tab shows opened to its report, by its place in
    `runs.rows`; None while the table shows."""

    criterion: str = ""
    """What was last typed in the Criterion tab's field."""

    read: dict[str, tuple[str, ...]] = field(default_factory=dict)
    """What each tab of History and Settings but Runs showed when last read,
    by the tab's id: each command's own lines. Display only -- no tier reads
    it, and nothing a verdict depends on does."""

    read_breaks: Breaks = field(default_factory=Breaks)
    """Where `screen.wrap` broke the lines the tabs' reads made (`read_tab`,
    noted on its worker), so `reflowed` joins only what a command broke --
    a section's lines, such as the Hooks tab's `To change`, stay apart."""

    sealed: SealedTab | None = None
    """The `Sealed` tab as last read (`cli.sealed_tab`): `samt seal --list`'s
    lines and what each criterion's rows can start; None before the first
    read and after a read that failed. Display only, and never handed to a
    chat turn (`chat.WITHHELD`)."""

    talks: dict[str, Talked] = field(default_factory=dict)
    """Each screen's last conversation, by the screen it was started on (Home,
    a tab of Settings): kept until the next one starts there, so its result
    can be read after it ended."""

    talking: str | None = None
    """The screen whose conversation holds the worker; None when none does."""

    quitting: bool = False
    """`ctrl+q` or `shift+q` was pressed while a conversation waited for an
    answer: the window asks before it stops it."""

    quit_chosen: int = 1
    """The quit question's row marked (`QUIT_ROWS`): `n` until ↑↓ move it."""

    choosing: tuple[tuple[str, str, bool], ...] | None = None
    """The Hooks tab's list of coding agents, open between Enter on the
    install's row and Enter on the list (`cli.hooks_agents`: each agent's
    name, title, and whether it is found here); None while it is closed."""

    ticked: tuple[str, ...] = ()
    """The agents ticked on that list, in its order: the `--agent` names the
    install is started with."""

    @property
    def screen(self) -> str:
        """What is in front of the reader, in the words a chat turn is told
        (`ChatView.screen`): a tab of Phases, History or Settings by its name
        (`report`, one of `DERIVED`, `runs`, `setup`...), `tree` for Files, and
        any other pane by its id."""
        if self.pane == "phases":
            return self.tab
        if self.pane == "files":
            return "tree"
        if self.pane == "history":
            return self.history_tab
        if self.pane == "settings":
            return self.settings_tab
        return self.pane

    @property
    def report(self):
        return None if self.run is None else self.run.report

    def view(self) -> View:
        return View(run=self.run, inputs=self.inputs, snapshot=self.snapshot, checked_walk=self.checked_walk, checked_at=self.run_at if self.checked_walk else None)

    def chat_view(self, timeout: float, screen_text: str = "") -> ChatView:
        """What one chat turn may read, frozen so the thread never touches the
        live session. `run_tests` is the launch flag, captured here as it was
        for the pipeline — nothing typed in the chat can change it.
        `screen_text` is what the screen the question was typed on shows, as
        the window rendered it (`WatchApp.screen_text`) -- nothing on a
        screen whose text no turn is handed (`chat.WITHHELD`: the `Sealed`
        tab), whatever the caller passed."""
        if self.screen in WITHHELD:
            screen_text = ""
        return ChatView(
            root=self.root,
            run_tests=self.run_tests,
            timeout=timeout,
            run=self.run,
            run_at=self.run_at,
            rechecked_at=self.rechecked_at,
            inputs=self.inputs,
            snapshot=self.snapshot,
            goal_changed=self.goal_changed,
            behind=self.behind,
            problem=self.problem,
            screen=self.screen,
            screen_text=screen_text,
        )

    @property
    def automatic_looks(self) -> bool:
        """May a file change start a look again? Not in Manual, not while paused."""
        return self.consent.mode != "manual" and not self.consent.paused

    @property
    def rerun_commands_on_save(self) -> bool:
        """May a file change re-run the goal's commands? Only Automatic, and
        only with commands allowed at all; Balanced carries the last results."""
        return self.run_tests and self.consent.mode == "automatic" and not self.consent.paused

    def auto_run_due(self, now: datetime | None = None) -> bool:
        """Does Automatic mode owe a proposal? Pure: the mode, the pause, a
        change since the last proposal (or no proposal yet), and at least
        `AUTO_INTERVAL` since the last one. Whether the ledger allows it is the
        window's question, answered fresh."""
        if self.consent.mode != "automatic" or self.consent.paused or self.busy is Tier.CHECK:
            return False
        now = now or datetime.now()
        if self.run_at is None:
            return True
        if (now - self.run_at).total_seconds() < AUTO_INTERVAL:
            return False
        return self.changed_at is not None and self.changed_at > self.run_at

    def on_change(self, at: datetime | None = None) -> Tier | None:
        """A relevant file changed. Counted in every mode; a look follows only
        where the mode lets one start on its own."""
        self.changes += 1
        self.changed_at = at or datetime.now()
        if not self.automatic_looks:
            return None
        return self.on_look_requested()

    def on_look_typed(self) -> Tier | None:
        """`shift+l`: a look the user asked for, which may re-run commands."""
        self.look_typed = True
        return self.on_look_requested()

    def on_look_requested(self) -> Tier | None:
        """`shift+l`, or the debounce firing: look again now, or right after what is running."""
        if self.busy is not None:
            self.dirty = True
            return None
        return Tier.LOOK

    def on_check_requested(self) -> Tier | None:
        """`shift+c`: a check, `samt check`'s run (`run_price` says what it costs) — unless
        anything is already in flight, then nothing. Never a second concurrent check, and never a
        queued one."""
        if self.busy is not None:
            self.note = f"busy ({self.busy_words()}); press shift+c again when it is done"
            return None
        if FINAL_RESULT in self.missing:
            # Nothing to check against: the hints leave the key out, and
            # pressed it starts nothing and says where a goal starts (item 13).
            self.said = NO_GOAL_CHECK
            return None
        return Tier.CHECK

    def busy_words(self) -> str:
        """What is in flight, in a note's words: the tier, or the command a
        conversation runs."""
        talked = self.talked
        if self.busy is Tier.COMMAND and talked is not None:
            return talked.command
        return "nothing" if self.busy is None else self.busy.value

    @property
    def talked(self) -> Talked | None:
        """The conversation that holds the worker, if one does."""
        return None if self.talking is None else self.talks.get(self.talking)

    @property
    def waiting(self) -> Talked | None:
        """The conversation that waits for an answer, if one does."""
        talked = self.talked
        return talked if talked is not None and talked.asking is not None else None

    @property
    def asked_here(self) -> bool:
        """Does a conversation run on the screen shown? Then the ask row and
        the chat above it step aside from its first line to its end, not only
        while a question waits (item 6 of the plan):
        coming back between two questions they moved the pane by three rows
        each time. A paid question's four items take every row there is at
        80 by 24; the question says what the status line would, and between
        questions the question's row says what the command is doing
        (`working_words`)."""
        return self.talked is not None and self.talking == self.screen

    def on_choose(self, choices: Iterable[tuple[str, str, bool]]) -> None:
        """Enter on the install's row: the list of coding agents opens, the
        ones found here ticked, as a bare `--install` would choose them."""
        self.choosing = tuple(choices)
        self.ticked = tuple(name for name, _, found in self.choosing if found)

    def on_tick(self, name: str) -> None:
        """Space on an agent: ticked, or no longer."""
        if self.choosing is None:
            return
        wanted = set(self.ticked) ^ {name}
        self.ticked = tuple(each for each, _, _ in self.choosing if each in wanted)

    def on_unchoose(self) -> None:
        """Escape on the list, or the install started: the list closes."""
        self.choosing = None
        self.ticked = ()

    def on_talk(self, screen: str, command: str) -> Tier | None:
        """Enter on a row that starts a command: its conversation on this
        screen, the last one here replaced -- unless anything is in flight;
        then nothing, and a note. One conversation at a time, as one worker
        runs everything."""
        if self.busy is not None:
            self.note = f"busy ({self.busy_words()}); press enter again when it is done"
            return None
        self.talks[screen] = Talked(command=command)
        self.talking = screen
        self.note = None
        return Tier.COMMAND

    def on_said(self, text: str) -> None:
        talked = self.talked
        if talked is not None:
            talked.said(text)

    def on_kept(self, plain: str, full: str) -> None:
        """What `--details` would have printed, kept beside what was said."""
        talked = self.talked
        if talked is not None:
            talked.kept(plain, full)

    def on_asked(
        self, prompt: str, secret: bool, choices: tuple[str, ...] = (), chosen: int = 0, letters: tuple[str, ...] = ()
    ) -> None:
        talked = self.talked
        if talked is not None:
            talked.asked(prompt, secret, choices, chosen, letters)

    def on_front(self) -> bool:
        """A question waits: its pane is the one shown (the plan,
        item 1, "a question in front") -- Phases, History or Settings on the
        tab it runs on. True when that moved the pane. What was typed in the
        ask field stays there."""
        screen = self.talking
        if screen is None or screen == self.screen:
            return False
        pane = pane_of(screen)
        if pane == "phases":
            self.tab = screen
        elif pane == "history":
            self.history_tab = screen
        elif pane == "settings":
            self.settings_tab = screen
        self.pane = pane
        self.said = None
        return True

    @property
    def gated(self) -> bool:
        """Does the keyboard belong to a question, or to the guide? While a
        question waits, or the guide's pane is shown, every key that moves or
        starts anything is refused (`WatchApp.check_action`)."""
        return self.waiting is not None or self.pane == "guide"

    def on_paged(self) -> None:
        """A new screen of the conversation running begins (the guide's)."""
        talked = self.talked
        if talked is not None:
            talked.paged()

    def on_hinted(self, keys: str) -> None:
        talked = self.talked
        if talked is not None:
            talked.hint = keys

    def on_choice_step(self, step: int) -> bool:
        """↑ or ↓ at a choice: the mark on the row before or after, kept
        inside the rows. False where no choice waits."""
        talked = self.waiting
        if talked is None or not talked.choices:
            return False
        talked.chosen = max(0, min(len(talked.choices) - 1, talked.chosen + step))
        return True

    def on_went(self, words: str) -> None:
        """Where the command running says it is now, for the status line."""
        talked = self.talked
        if talked is not None:
            if talked.progress is None:
                talked.went_at = time.monotonic()
            talked.progress = words

    def on_answered(self, answer: str | None) -> None:
        """An answer typed, or end of input (None: Escape, or the window
        stopping it). A hidden answer is handed to the body and kept nowhere.
        A typed answer to a question about the note is the person's: what
        the note row offered then is not offered again (`note_answered`)."""
        talked = self.waiting
        if talked is not None:
            if answer is not None and talked.asking in NOTE_QUESTIONS:
                self.note_pending = True
            talked.answered(answer)
            if self.said == CHOICE_LAYOUT:
                self.said = None
        self.quitting = False

    def on_talk_done(self, code: int | None) -> None:
        """The command ended, with its exit code -- None for a bug. What it
        wrote is read again: a look follows, free, as after a change. A
        command the chat started gets its result line (`said_result`); the
        agents' waits for that look, which reads what they stored."""
        talked = self.talked
        if talked is not None:
            talked.ended(code)
        self.talking = None
        self.quitting = False
        self.dirty = True
        if self.picked_result in ("sync", "next"):
            self.said_result(self.picked_result, code)
        elif self.picked_result == "agents":
            self.picked_result, self.picked_code = "agents-ended", code

    def said_result(self, action: str, code: int | None = None) -> None:
        """The plain line with the result of an action the chat started,
        beneath what it picked (`result_words`); then nothing waits."""
        self.transcript += (("result", result_words(self, action, code)),)
        self.picked_result = self.picked_code = None

    def on_retired(self) -> None:
        """`shift+r` outside the ask field: the check's key before it was named
        for `samt check`. One word on the status line; starts nothing."""
        self.said = RETIRED

    def on_ask(self, question: str) -> Tier | None:
        """Enter in the chat field: one question queued at most, answered when
        nothing else is running — against the verdicts as they are then."""
        question = question.strip()
        if not question:
            return None
        if self.chat_pending is not None:
            self.transcript += (("info", "one question at a time; wait for the answer"),)
            return None
        self.transcript += (("you", question),)
        self.chat_pending = question
        return None if self.busy is not None else Tier.CHAT

    def on_open(self, pane: str) -> None:
        """A pane's key, or Enter on its sidebar item: that pane, Phases on the
        tab last shown there. Starts nothing."""
        if pane not in PANE_IDS:
            raise ValueError(f"not a pane: {pane!r}")
        self.pane = pane
        self.said = None

    def on_tab(self, tab: str) -> None:
        """←→ on the tab row: Phases on that tab. Starts nothing."""
        if tab not in TAB_IDS:
            raise ValueError(f"not a tab: {tab!r}")
        self.pane, self.tab = "phases", tab
        self.said = None

    def on_pane_tab(self, pane: str, tab: str) -> None:
        """←→ on a tab row: that pane on that tab. Starts nothing."""
        if pane == "phases":
            self.on_tab(tab)
            return
        if tab not in tab_ids(pane):
            raise ValueError(f"not a tab of {pane}: {tab!r}")
        self.pane = pane
        if pane == "history":
            self.history_tab = tab
        else:
            self.settings_tab = tab
        self.said = None

    def tab_of(self, pane: str) -> str:
        """The tab a pane with tabs shows, or would show when opened."""
        return {"phases": self.tab, "history": self.history_tab, "settings": self.settings_tab}[pane]

    def on_read(self, tab: str, shown: object) -> None:
        """A tab of History or Settings read: the Runs tab's runs (a run
        still opened stays open while it is still there), any other's lines."""
        if tab == "runs":
            self.history = shown  # type: ignore[assignment]
            self.history_read = True
            self.read.pop("runs", None)
            if self.history is None or (self.opened_run is not None and self.opened_run >= len(self.history.rows)):
                self.opened_run = None
        elif tab == "sealed":
            self.sealed = shown  # type: ignore[assignment]
            self.read.pop("sealed", None)
        else:
            self.read[tab] = tuple(shown)  # type: ignore[arg-type]

    def on_open_run(self, index: int | None) -> None:
        """Enter on a run of the Runs tab: its report, as recorded; Enter on
        that report: the table again. Starts nothing."""
        self.opened_run = index

    def on_toggle_tree(self) -> None:
        """`shift+t`: the Files pane, or back to the report when it is open.
        Starts nothing."""
        self.said = None
        if self.pane == "files":
            self.pane, self.tab = "phases", "report"
        else:
            self.pane = "files"

    def on_show(self, screen: str) -> None:
        """A derived view's key: Phases on that tab, or back to the Report tab
        when it is already showing. Starts nothing."""
        if screen not in DERIVED:
            raise ValueError(f"not a derived view: {screen!r}")
        self.said = None
        if self.screen == screen:
            self.tab = "report"
        else:
            self.pane, self.tab = "phases", screen

    def on_started(self, tier: Tier) -> None:
        self.busy = tier
        self.said = None
        self.started_at = time.monotonic()

    def on_look_done(self, looked: Looked) -> None:
        self.looked_at = looked.at
        self.changes = 0
        self.behind = looked.behind
        self.moved = looked.moved
        self.problem = looked.problem
        if looked.inputs is not None:
            self.inputs = looked.inputs
        if looked.snapshot is not None:
            self.snapshot = looked.snapshot
        self.model_needed = looked.model_needed
        self.goal_changed = looked.goal_changed
        self.findings = looked.findings
        self.agents = looked.agents
        self.stored = looked.stored
        self.missing = looked.missing
        self.scaffold = looked.scaffold
        self.keyed = looked.keyed
        self.no_note = looked.no_note
        if self.note_pending and self.talking is None:
            self.note_answered, self.note_pending = looked.no_note, False
        self.on_record = looked.on_record
        self.upcoming = looked.upcoming
        if looked.steps is not None:
            self.steps = looked.steps
        if looked.run is not None:
            self.run = looked.run
            self.rechecked_at = looked.at
            self._report_updated(looked.at)
        if self.picked_result == "look_again":
            self.said_result("look_again")
        elif self.picked_result == "agents-ended":
            self.said_result("agents", self.picked_code)

    def on_check_done(self, run: Run, at: datetime | None = None) -> None:
        self.runs += 1
        # The run just made on these inputs is the rule's own answer for the
        # next one: it called the model exactly when `full_run` decided to.
        called = run.proposed.model is not None
        # An investigation makes up to five calls, and says how many it made.
        self.run_calls += run.calls if run.calls is not None else called
        self.model_needed = called
        if self.auto_pending:
            self.auto_runs += 1
            self.auto_pending = False
        self.run = run
        self.run_at = at or datetime.now()
        self.checked_walk = run.walked
        if self.steps is not None:
            # Nothing has changed since the check just made; the rest of the
            # step's facts are read again on a worker (`WatchApp._read_steps`).
            self.steps = replace(self.steps, since_check=0, checked_at=self.run_at.strftime("%H:%M"), agents_cost="", next_cost="")
        self.rechecked_at = None
        self.moved = None  # the last full run is this one
        self.inputs = run.inputs
        self.goal_changed = False
        self.problem = None
        self.note = None
        self.notes = ()
        # The Report tab's last conversation -- `samt check --deep`'s screen
        # and result section -- was about the report this check replaces:
        # it goes with it, unless it is the conversation this run is from.
        if self.talking != "report":
            self.talks.pop("report", None)
        self._report_updated(self.run_at)
        if self.picked_result == "check":
            self.said_result("check")

    def _report_updated(self, at: datetime | None) -> None:
        """A dim line in the transcript: the answers above it were made
        against an older report. Never two in a row, never in an empty chat."""
        if not self.transcript:
            return
        kind, text = self.transcript[-1]
        if kind == "info" and text.startswith("-- report updated"):
            return
        self.transcript += (("info", f"-- report updated {_clock(at)} --"),)

    def on_chat_done(self, turn: Turn) -> None:
        """The turn is over either way; what it spent is counted either way."""
        self.chat_pending = None
        self.chat_calls += turn.calls
        self.chat_call_now = 0
        if turn.picked is not None:
            self.transcript += (("picked", picked_words(self, turn)),)
        elif turn.error is None:
            self.transcript += (("samt", turn.answer or ""),)
        else:
            self.transcript += (("error", turn.error),)

    def on_error(self, tier: Tier, error: BaseException) -> None:
        """An outcome is a note and the last report stays; a bug is kept for
        stderr and the window keeps working — nothing ends the session but q."""
        if tier is Tier.CHAT:
            # `ask` returns its failures as a `Turn`, so this is a bug — and a
            # pending question must not re-fire it forever from `after`.
            self.chat_pending = None
            self.chat_call_now = 0
        what = self.busy_words() if tier is Tier.COMMAND else tier.value
        if tier is Tier.COMMAND:
            # A body says its own outcomes and ends in an exit code
            # (`cli.converse`): anything it raises is a bug.
            self.on_talk_done(None)
        if isinstance(error, (LoaderError, SnapshotError, ProposerError, GoalChanged)):
            self.note = f"{what}: {error}"
        else:
            self.crashes.append("".join(traceback.format_exception(error)))
            self.note = f"{what}: internal error, this is a bug in Samt (details on stderr after q)"

    def after(self, tier: Tier) -> Tier | None:
        """What follows a finished tier: the launch check, a look the busy
        period held back, a queued question, or nothing. The question comes
        last on purpose — it is answered against the freshest verdicts."""
        self.busy = None
        self.telling = None
        if self.run_pending:
            self.run_pending = False
            return Tier.CHECK
        if self.dirty:
            self.dirty = False
            return Tier.LOOK
        if self.chat_pending is not None:
            return Tier.CHAT
        return None


def look(
    view: View,
    root: Path,
    *,
    run_tests: bool,
    timeout: float,
    recheck: Callable[..., Run] = recheck,
    rerun_commands: bool = True,
    staleness: Callable[[Path], str | None] = staleness,
    findings: Callable[[Path], tuple[str, ...]] = agents_lines,
    agents: Callable[[Path], Agents | None] = agents_summary,
    instructions: Callable[[Path], NextStore] = next_store,
    on_record: Callable[[Path], tuple[str, str] | None] = on_record,
    keyed: Callable[[], bool] = has_key,
    no_note: Callable[[Path], tuple[str, ...] | None] = note_wanted,
    upcoming: Callable[[Path], tuple[str | None, str, str]] = home_next,
    steps: Callable[..., StepFacts | None] = step_facts,
) -> Looked:
    """The free tier, on a worker thread: never raises, never calls a model.
    With `rerun_commands` off the second look spawns nothing (`cli.ReplayRunner`).
    `staleness` is asked once per look for the header's line -- how far HEAD
    has moved since the last full run on record -- and through `cli.py`, so
    this module still does not open the history; `findings` and `agents` the
    same way for `samt agents`' newest stored result (the Agents pane's lines,
    Home's rows), so it opens no store either, `instructions` for `samt
    next`'s store (the Next pane's), and `on_record` for the newest history
    entry Home shows before the session's first check."""
    at = datetime.now()
    found = findings(root)
    summary = agents(root)
    kept = instructions(root)
    recorded = on_record(root)
    following = upcoming(root)
    # Before the load: a scaffold beside no state file is still a scaffold.
    try:
        scaffold = is_scaffold((root / FINAL_RESULT).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        scaffold = False
    try:
        inputs = load(root)
    except LoaderError as exc:
        missing = tuple(name for name in (FINAL_RESULT, PROJECT_STATE) if not (root / name).is_file())
        return Looked(
            at, None, str(exc), None, False, None, False,
            findings=found, agents=summary, stored=kept, missing=missing, scaffold=scaffold,
            keyed=keyed() if FINAL_RESULT in missing or scaffold else True, on_record=recorded, upcoming=following,
        )
    behind = stale(root)
    moved = staleness(root)
    wanted = no_note(root)
    try:
        snapshot = take(root)
    except SnapshotError as exc:
        return Looked(
            at, inputs, str(exc), None, behind, None, False, moved,
            findings=found, agents=summary, stored=kept, scaffold=scaffold, keyed=keyed() if scaffold else True, no_note=wanted, on_record=recorded, upcoming=following,
        )
    model_needed = needs_a_model(
        root,
        inputs,
        run_tests=run_tests,
        listed=[entry.path for entry in snapshot.files],
        truncated=snapshot.truncated,
    )

    run = None
    goal_changed = False
    if view.run is not None:
        if inputs.phases != view.run.inputs.phases:
            goal_changed = True
        elif inputs != view.inputs or snapshot != view.snapshot:
            try:
                run = recheck(
                    view.run, root, run_tests=run_tests, timeout=timeout, rerun_commands=rerun_commands
                )
            except GoalChanged:
                goal_changed = True
    shown = run if run is not None else view.run
    stepped = steps(
        root, snapshot, inputs, shown.report if shown is not None and not goal_changed else None,
        behind=behind, checked_walk=view.checked_walk, checked_at=view.checked_at,
    )
    return Looked(
        at, inputs, None, snapshot, behind, run, goal_changed, moved, model_needed,
        findings=found, agents=summary, stored=kept, scaffold=scaffold, keyed=keyed() if scaffold else True, no_note=wanted, on_record=recorded, upcoming=following,
        steps=stepped,
    )


# --- the watcher ------------------------------------------------------------------

FILE_EVENTS: list[type[FileSystemEvent]] = [
    FileCreatedEvent,
    FileModifiedEvent,
    FileDeletedEvent,
    FileMovedEvent,
]
"""The only events subscribed. Not directory events (a timestamp is not a
change), and not opened/closed events, which watchdog's inotify mask includes
and which the snapshot's own reads would raise — a look that triggers the
next look, forever."""


def relevant(root: Path, path: str) -> bool:
    """A change the snapshot would see: nothing under a directory the walk
    skips (`.git`, `.venv`, `node_modules`, ...). PROJECT_STATE.md and
    FINAL_RESULT.md are ordinary files here and always relevant."""
    try:
        parts = Path(path).relative_to(root).parts
    except ValueError:
        parts = Path(path).parts
    return not any(skipped(part) for part in parts[:-1])


class EchoGuard:
    """Drops a 'modified' event whose file has the mtime it had last time.

    On volumes that record last access, reading a file — which a look does
    to every file — raises a modified event of its own. Creates, deletes and
    moves always pass; a file that vanished before it could be stat'ed passes.
    Touched from the watcher thread only.
    """

    def __init__(self) -> None:
        self._seen: dict[str, int] = {}

    def changed(self, path: str, event_type: str) -> bool:
        if event_type != "modified":
            self._seen.pop(path, None)
            return True
        try:
            mtime = os.stat(path).st_mtime_ns
        except OSError:
            return True
        if self._seen.get(path) == mtime:
            return False
        self._seen[path] = mtime
        return True


class _Handler(FileSystemEventHandler):
    def __init__(self, root: Path, notify: Callable[[], None]) -> None:
        self._root = root
        self._notify = notify
        self._guard = EchoGuard()

    def on_any_event(self, event: FileSystemEvent) -> None:
        if event.is_directory:
            return
        paths = [os.fsdecode(event.src_path)]
        if event.dest_path:
            paths.append(os.fsdecode(event.dest_path))
        if not any(relevant(self._root, path) for path in paths):
            return
        if not self._guard.changed(paths[0], event.event_type):
            return
        self._notify()


class Watcher:
    """One recursive subscription on the project root, filtered in Python.

    Cannot start? That is a note, never an error: the window works without it
    (`shift+l` looks again by hand). On Linux one recursive watch is one inotify watch
    per directory, `.venv` included, and a huge tree can exhaust the budget —
    the note names that, and the fix is the user's (`max_user_watches`).
    """

    def __init__(
        self,
        root: Path,
        notify: Callable[[], None],
        observer_factory: Callable[[], object] = Observer,
    ) -> None:
        self._root = Path(root).resolve()
        self._notify = notify
        self._observer = observer_factory()
        self._started = False

    def start(self) -> str | None:
        """None when watching; otherwise why not."""
        try:
            self._observer.schedule(  # type: ignore[attr-defined]
                _Handler(self._root, self._notify),
                str(self._root),
                recursive=True,
                event_filter=FILE_EVENTS,
            )
            self._observer.start()  # type: ignore[attr-defined]
        except Exception as exc:  # noqa: BLE001 — a watcher that fails is a note
            return f"not watching ({exc}); shift+l looks again by hand"
        self._started = True
        return None

    def stop(self) -> None:
        if not self._started:
            return
        self._started = False
        self._observer.stop()  # type: ignore[attr-defined]
        self._observer.join(timeout=2)  # type: ignore[attr-defined]


# --- lines to text: colour added, nothing substituted ----------------------------
#
# Every pattern anchors to report.py's grammar, never to its vocabulary. A
# verdict is painted where report.py *puts* a verdict — the claim column, the
# summary count, the banner — and never where a criterion merely says the word,
# which most of this repo's own criteria do ("the planted false claim reported
# as CONTRADICTED"). Painting those would be the display shouting a verdict
# about a line of the goal that nobody has judged. The same rule covers the
# criterion tags and the phase labels: position, not words.
#
# Where a pattern has a group, only the group is painted — an anchor is context,
# not something to colour.

PRIMARY = "#E3D9C9"
"""The text."""

SECONDARY = "#8B7B63"
"""Hints, notes, and every tag that means nobody looked — `[unexamined]`,
`[not proposed]`, `[not run: ...]`, `[names no file]` — so that "no verdict"
can never read as approval."""

BRIGHT = "#FBFAF7"
"""Headings and VERIFIED."""

PALETTE = frozenset({PRIMARY, SECONDARY, BRIGHT})
"""The three tones, and the only colours the window emits. The terminal's
background is left as it is (`SAMT_THEME`); there is no red anywhere — a test
walks every style table and a screenshot of every screen to pin that."""

_ALARM = f"bold reverse {BRIGHT}"
"""CONTRADICTED, everywhere it appears: dark text on a light block — reverse
video over the brightest tone. One treatment for the banner, the claim column,
the summary count, the tree and both two-sided views; NO_COLOR strips the tone
and keeps bold and reverse."""

_VERDICT_STYLE = {
    Verdict.VERIFIED: BRIGHT,
    Verdict.UNVERIFIED: PRIMARY,
    Verdict.CONTRADICTED: _ALARM,
}
"""One style per verdict. A test paints every member of `Verdict` in the claim
column, so a fourth verdict would arrive unpainted and fail there."""

_CLAIM_COLUMN = " " * 8
"""What report.py indents a claim's verdict by: `f"        {verdict:<12}  {statement}"`."""

_STYLES: tuple[tuple[re.Pattern[str], str], ...] = (
    # The banner: whole lines, every word report.py's own.
    (re.compile(r"^!!!.*$"), _ALARM),
    # One claim's verdict, at the column report.py puts it in — not the same
    # word inside the statement printed beside it.
    *(
        (re.compile(rf"^{_CLAIM_COLUMN}({verdict.value})(?= |$)"), style)
        for verdict, style in _VERDICT_STYLE.items()
    ),
    # The count that is absent unless there was one, at the end of the summary.
    (re.compile(r"^Verified \d+ +Unverified \d+ +(CONTRADICTED \d+)$"), _ALARM),
    # A criterion's tag, between its number and its text. Met is the bright
    # tone, not met the text's; every tag that means no verdict decided it —
    # nobody looked, or the model looked and the gate refused — is secondary.
    (re.compile(rf"^  \d+\.\d+ ({re.escape(MET)})"), BRIGHT),
    (re.compile(rf"^  \d+\.\d+ ({re.escape(NOT_MET)})"), f"bold {PRIMARY}"),
    (re.compile(rf"^  \d+\.\d+ ({re.escape(NOT_PROPOSED)})"), SECONDARY),
    (re.compile(rf"^  \d+\.\d+ ({re.escape(PLACEHOLDER_TAG)})"), SECONDARY),
    (re.compile(rf"^  \d+\.\d+ ({re.escape(DROPPED)})"), SECONDARY),
    (re.compile(rf"^  \d+\.\d+ ({re.escape(COMMAND_NOT_CLAIMED)})"), SECONDARY),
    (re.compile(rf"^  \d+\.\d+ ({re.escape(SYMBOL_NOT_CLAIMED)})"), SECONDARY),
    (re.compile(rf"^  \d+\.\d+ ({re.escape(NOT_RUN)})"), SECONDARY),
    # A guard's two tags: a hold in the met tone, a break in the not-met tone.
    (re.compile(rf"^  \d+\.\d+ ({re.escape(GUARD_HOLDS)})"), BRIGHT),
    (re.compile(rf"^  \d+\.\d+ ({re.escape(GUARD_BROKEN)})"), f"bold {PRIMARY}"),
    (re.compile(r"^(Criteria:)"), f"bold {BRIGHT}"),
    (re.compile(r"^(Guards:)"), f"bold {BRIGHT}"),
    # What this run did not look at: a tool failure, said in the tool's voice.
    # And what it could not have found: a state file with no Done line.
    (re.compile(r"^(Not proposed|Dropped|Done lines):"), f"bold {SECONDARY}"),
    # A phase's label, at the end of its heading.
    (re.compile(r"^Phase \d+ -- .*(\[complete\])$"), BRIGHT),
    (re.compile(r"^Phase \d+ -- .*(\[current\])$"), f"bold {BRIGHT}"),
    (re.compile(r"^Phase \d+ -- .*(\[later\])$"), SECONDARY),
    (re.compile(r"^Phase \d+ -- "), f"bold {BRIGHT}"),
    (re.compile(r"^(Current phase|Goal reached|Next):"), f"bold {BRIGHT}"),
    # This window's own header lines, which report.py has no words in. The
    # wordmark and the phase-of-N are headings; a stale state file is a
    # reminder in the secondary tone, plain, never dressed as a contradiction.
    (re.compile(r"^(samt(?: watch)?)  "), f"bold {BRIGHT}"),
    (re.compile(rf"^{re.escape(PROJECT_STATE)} behind the disk.*$"), SECONDARY),
    # How far HEAD is from the last full run on record: the same kind of
    # reminder, and the same tone.
    (re.compile(r"^(\d+ commits? since|HEAD moved since) the last full run .*$"), SECONDARY),
    (re.compile(r"^(phase \d+ of \d+|goal reached|\d+ phases?)$"), f"bold {BRIGHT}"),
    (re.compile(r"^goal changed .*$"), f"bold {PRIMARY}"),
)


def paint(line: str) -> Text:
    """One report line as styled text. `Text(line)` parses nothing — `[met]` is
    a tag in Textual's markup and a user's criterion may contain anything — so
    `paint(line).plain == line` always; styles are laid over matched spans."""
    text = Text(line)
    for pattern, style in _STYLES:
        for match in pattern.finditer(line):
            start, end = match.span(1 if pattern.groups else 0)
            text.stylize(style, start, end)
    return text


def painted(lines: Iterable[str]) -> Text:
    return Text("\n").join(paint(line) for line in lines)


_PART_STYLE: dict[str, str] = {
    **{verdict.value: style for verdict, style in _VERDICT_STYLE.items()},
    "unexamined": SECONDARY,
    "note": SECONDARY,
    "criterion": f"bold {BRIGHT}",
    "detail": PRIMARY,
    # The distance view and the overview: a bucket's tone is its tag's tone on
    # the report screen, a phase label's is its label's there.
    "met": BRIGHT,
    "not_met": PRIMARY,
    "phase": f"bold {BRIGHT}",
    "complete": BRIGHT,
    "current": f"bold {BRIGHT}",
    "later": SECONDARY,
    # The state and contradiction views: a Done line's words are plain, the
    # tag on a line the join cannot reach is secondary like the tree's
    # `[unexamined]`, and the path both sides of a contradiction name — the
    # one thing on the `!` screen that *is* the CONTRADICTED, which prints no
    # verdict word — carries the same reverse block the word does elsewhere.
    "gap": _ALARM,
    "names_no_file": SECONDARY,
}
"""How the tree's and the views' label parts are styled, by kind
(`tree.Part`). The verdict kinds take the claim column's styles, so a verdict
is the same tone on every screen; a kind not listed is left as it is."""


def label_text(parts: Iterable[Part]) -> Text:
    """A tree label from its parts: each run appended as plain text with its
    kind's style, nothing parsed as markup, so the label's text is the parts'."""
    text = Text()
    for run, kind in parts:
        text.append(run, style=_PART_STYLE.get(kind))
    return text


MARK: tuple[str, ...] = (
    "   ▄   ",
    "  ▟█▙  ",
    " ▟███▙ ",
    " ▀▀▀▀▀ ",
    "  ▜█▛  ",
    "   ▀   ",
)
"""The compass needle in block characters, six rows and seven cells: the
upper half pointing up, one row at the waist, the lower half pointing down,
the silhouette one cell wide at both tips. At the top of the full sidebar,
on every pane, when the window is tall enough (`SHORT_ROWS`)."""

MARK_TONES: tuple[str, ...] = (PRIMARY, PRIMARY, PRIMARY, SECONDARY, BRIGHT, BRIGHT)
"""One tone per row of `MARK`, top to bottom: the north half in the text's
tone, the waist secondary, the south half bright."""

MARK_WIDTH = max(len(row) for row in MARK)


def mark_text() -> Text:
    return Text("\n").join(Text(row, style=tone) for row, tone in zip(MARK, MARK_TONES))


def phase_of(session: Session) -> str:
    """The first line of the header's right side: `phase 2 of 5` from the
    report's own `current_phase` and phase count, `goal reached` when it names
    none, the goal's phase count before a run, nothing before the project is
    read. A count of the report's fields, never a verdict word."""
    report = session.report
    if report is not None:
        if report.current_phase is None:
            return "goal reached"
        return f"phase {report.current_phase} of {len(report.phases)}"
    if session.inputs is not None:
        count = len(session.inputs.phases)
        return f"{count} phase{'' if count == 1 else 's'}"
    return ""


def _clock(at: datetime | None) -> str:
    return "--:--:--" if at is None else at.strftime("%H:%M:%S")


def header(session: Session) -> str:
    """The header line's left side, the window's own words: the wordmark and
    the project. The report's own header lines are `summary`'s, not this one's."""
    root = session.root.resolve().name or str(session.root)
    return f"{session.command}  {root}"


def runs_line(session: Session) -> str | None:
    """The session's checks and the model calls they made, for the header
    line; None before the first. A count of what was spent, never a price:
    the price of the next check is on the hints (`keys`)."""
    if session.run is None:
        return None
    plural = "" if session.runs == 1 else "s"
    calls = "" if session.run_calls == 1 else "s"
    auto = f", {session.auto_runs} automatic" if session.auto_runs else ""
    return f"{session.runs} check{plural} this session ({session.run_calls} model call{calls}{auto})"


def alerts(session: Session) -> list[str]:
    """Under the header line on every pane, one line each and only when it
    applies: what qualifies every verdict below it -- a changed goal, a pause,
    a launch note, a project that cannot be read, the last failure or a held
    automatic run. A verdict anywhere is read under them."""
    lines: list[str] = []
    if session.goal_changed:
        lines.append(
            "goal changed since the last run -- the verdicts below are against the old goal; "
            "shift+c checks against the new goal"
        )
    if session.consent.paused:
        lines.append(mode_line(session))
    for note in session.notes:
        lines.append(f"note: {note}")
    # A folder with no goal is not a failure, and Home says so; with verdicts
    # still on screen, a goal file gone from under them qualifies each one.
    if session.problem and (not session.missing or session.report is not None):
        lines.append(f"cannot read the project: {session.problem}")
    if session.note:
        lines.append(session.note)
    return lines

QUIT_ASK = "Quit and stop it?"
"""`ctrl+q` or `shift+q` while a conversation waits for an answer: asked
first, as a choice: `y` or `ctrl+q` again is yes; `n`,
Escape, or Enter on the row marked, no."""

QUIT_ROWS = ("Yes, quit", "No, keep going")
"""The quit question's rows, `y` and `n`, the mark on `n`."""

CHOICE_ROWS = ("Yes", "No")
CHOICE_LETTERS = ("y", "n")
"""A `[y/N]` or `[Y/n]` in the window, drawn as a choice (`Bridge.ask`)."""

GATE_ALLOWS = frozenset({"quit", "copy", "end_input", "read_back", "choice_step", "keep_window"})
"""What still works while a question waits or the guide is shown
(`WatchApp.check_action`): the question's own keys, PgUp and PgDn, `ctrl+c`
and `ctrl+q`, which asks first."""

CHOICE_LAYOUT = "switch the keyboard to English letters, or use ↑↓ and Enter"
"""Said on the status line when a choice's letter arrives in another script
(screens rule 9): it answers nothing, and the question stays."""


def quit_rows(chosen: int) -> list[str]:
    """`QUIT_ASK` and its rows, as a choice draws them: `chosen` marked."""
    rows = [
        f"{FOLD_MARK[False] if at == chosen else ' '} {letter}  {row}"
        for at, (letter, row) in enumerate(zip(CHOICE_LETTERS, QUIT_ROWS))
    ]
    return [QUIT_ASK, "", *rows]

QUESTION_SETTLE = 0.3
"""Seconds a question's field takes no Enter after the question is put on
screen (the plan, item 1): an Enter typed before it
was drawn -- the second of two pressed at the question before -- is not an
answer to it. Measured from when the Enter was typed (its key event's time),
never from when the window got round to it: on a busy machine an Enter typed
early is handled late, and handled late it read as an answer (found
2026-11-05 in the WSL run, where the suite ran twice at once)."""


def screen_words(screen: str) -> str:
    """A screen by the names on the sidebar and the tab rows: `Home`,
    `Settings, Setup`."""
    for pane, name, _ in PANES:
        if pane == screen:
            return name
        for tab, tab_name, _ in PANE_TABS.get(pane, ()):
            if tab == screen:
                return f"{name}, {tab_name}"
    return screen


def pane_of(screen: str) -> str:
    """The pane a screen is in: itself, or the pane whose tab it is."""
    if screen == "tree":
        return "files"
    for pane, tabs in PANE_TABS.items():
        if screen in (tab for tab, _, _ in tabs):
            return pane
    return screen


STEPS_ASIDE = ("report", "health")
"""The screens whose conversation, once it ended and handed the window its
result, steps aside for that result: the Report tab shows the investigator's
report and observations, as after `shift+c`, and the Health tab the doctor's
checks with the probe. One that ended with nothing handed -- not run, a
refusal -- stays beneath, as every other screen's does."""


def talk_shown(session: Session, screen: str) -> Talked | None:
    """The conversation a screen shows: its last one (`Session.talks`), unless
    it is one of `STEPS_ASIDE`'s that ended and handed over its result."""
    talked = session.talks.get(screen)
    if talked is None or (screen in STEPS_ASIDE and talked.handed and session.talking != screen):
        return None
    return talked


def talk_lines(session: Session, screen: str) -> list[str]:
    """The conversation a screen shows, as its pane shows it (`Talked.shown`);
    none when it shows none."""
    talked = talk_shown(session, screen)
    return [] if talked is None else talked.seen()


def home_facts(session: Session) -> Facts:
    """What Home is drawn from (`views.home`): the session's goal and report,
    the price of `shift+c`, when the verdicts on screen were made, and what
    the last look read beside them -- the newest history entry, how far HEAD
    moved since it (history's word, relayed: not a verdict and not on a
    verdict's line), the agents' newest result, the state file, the mode."""
    checked = None
    if session.run is not None:
        checked = f"checked {_clock(session.run_at)}"
        if session.rechecked_at is not None:
            checked += f"; verifier looked again {_clock(session.rechecked_at)}"
    return Facts(
        inputs=session.inputs,
        report=session.report,
        price=run_price(session),
        missing=session.missing,
        scaffold=session.scaffold,
        set_up=session.consent.set_up,
        keyed=session.keyed,
        checked=checked,
        on_record=session.on_record,
        moved=session.moved,
        agents=session.agents,
        behind=session.behind,
        mode=mode_words(session),
        named=session.candidates,
        no_note=note_offered(session),
        agent=session.upcoming[0],
        hooks=session.upcoming[1],
        agent_title=session.upcoming[2],
        guided=session.guided,
        steps=session.steps,
    )


NOTE_QUESTIONS = (ADD_IT, CHOOSE)
"""The note's two questions (`notes.offer_line`'s last line, `notes.choose`'s)."""


def note_offered(session: Session) -> tuple[str, ...] | None:
    """Where Home's row offers the note: the last look's answer, unless a
    person answered the note's question this session over the same files."""
    if session.no_note is not None and session.no_note == session.note_answered:
        return None
    return session.no_note


def home_lines(session: Session) -> list[str]:
    """Home as plain lines: what a chat turn asked on Home is shown."""
    return home_text(home_facts(session))


READING = "reading..."
"""A tab of History or Settings before its first read has come back."""

READ_FAILED = "could not read this: internal error, this is a bug in Samt (details on stderr after q)"

CRITERION_ASK = (
    "Type a criterion's number as the report prints it, like 2.1, then Enter: "
    "each run that said something new about it."
)

MCP = (
    "",
    "MCP",
    "  Another program (Claude Code, Cursor) can ask samt over MCP: it starts `samt mcp` with "
    "this folder itself, from its own configuration, which samt does not write. See "
    'docs/guide.md, "MCP server".',
)
"""What a tab of Settings adds under its command's lines: under the Hooks
tab's status, how another program starts samt's MCP server, which neither
the window nor any command does for it. The Setup, Health, Measure and Hooks
tabs' rows that start a command are a list of their own beneath
(`views.setup_rows`, `health_rows`, `measure_rows`, `hooks_rows`)."""

_AFTER = {"hooks": MCP}


def hooks_below(session: Session) -> list[str]:
    """What the Hooks tab shows under its lines (`tab_lines`): the rows that
    install and remove the hooks (`views.hooks_rows`) -- or, while the
    install's first step is open, its question and the list of coding agents
    (`views.agent_lines`). Under the lines, not among them, so a short
    window scrolls the status and never the rows."""
    if session.choosing is not None:
        return ["", AGENTS_ASK, *agent_lines(session.choosing, session.ticked)]
    return [line for row in hooks_rows() for line in row.lines()]


def tab_lines(session: Session, tab: str) -> list[str]:
    """What a tab of History or Settings shows: Runs, the command's table or
    a run opened to its report, as recorded; Criterion, the question and the
    timeline last asked for; every other, its command's lines as last read,
    and what a Settings tab adds under them (`_AFTER`)."""
    if tab == "runs":
        if "runs" in session.read:
            return list(session.read["runs"])  # the read failed: said, never "no run"
        if not session.history_read:
            return [READING]
        if session.history is None:
            return [NO_HISTORY]
        if session.opened_run is not None:
            return recorded_lines(session.history.rows[session.opened_run])
        return session.history.lines()
    if tab == "criterion":
        if not session.criterion:
            return [CRITERION_ASK]
        timeline = session.read.get("criterion")
        return [CRITERION_ASK, "", *(timeline if timeline is not None else [READING])]
    shown = session.read.get(tab)
    if shown is None:
        return [READING]
    return [*shown, *_AFTER.get(tab, ())]


def sealed_lines(session: Session) -> list[str]:
    """The `Sealed` tab above its rows: what a sealed test is, then `samt seal
    --list`'s lines as a person at a terminal sees them (`cli.sealed_tab`),
    or that they are being read, or that the read failed."""
    if "sealed" in session.read:
        return [SEALED_ABOUT, "", *session.read["sealed"]]
    if session.sealed is None:
        return [SEALED_ABOUT, "", READING]
    return [SEALED_ABOUT, "", *session.sealed.lines]


def sealed_todos(session: Session) -> list[Todo]:
    """The `Sealed` tab's rows (`views.sealed_rows`), none before its read."""
    return [] if session.sealed is None or "sealed" in session.read else sealed_rows(session.sealed.rows)


def next_lines(session: Session) -> list[str]:
    """The Next pane outside a conversation (`views.next_pane`): `samt next`'s
    store as the last look read it, and what it could name now, above the
    row Enter starts it on (`views.next_rows`). "Checked" is a report in
    this session or one on record, which is what `samt next` estimates from
    before it runs the checks."""
    checked = session.report is not None or session.on_record is not None
    report = session.report
    later = report is not None and report.current_phase is not None and any(
        not phase.complete for phase in report.phases if phase.number > report.current_phase
    )
    return next_pane(session.stored, session.candidates, checked, later)


def pane_lines(session: Session, pane: str) -> list[str]:
    """What a pane other than Phases and Files shows: Home (`home_lines`), the
    agents' newest stored result -- or what the agents are, when none is
    stored (`views.agents_pane`), `samt next`'s store (`next_lines`), each
    above its row, and History's and Settings' open tab (`tab_lines`); a tab
    of either by its own name too."""
    if pane == "home":
        return home_lines(session)
    if pane == "agents":
        return agents_pane(agents_section(session), ran_here=ran_shown(session))
    if pane == "next":
        return next_lines(session)
    if pane in ("history", "settings"):
        return tab_lines(session, session.tab_of(pane))
    if pane in READ_TABS:
        return tab_lines(session, pane)
    raise ValueError(f"not a pane of sentences: {pane!r}")


_GAP = re.compile(r"\S( {2,})(?=\S)")
"""Two spaces or more between words: where a command's line starts a column."""


def _hanging(line: str, following: str, indent: int, width: int) -> int:
    """The column `line`'s words continue under when no run of two spaces
    marks one: the command's own next line, when it is this line's rest and
    starts where a word of this line starts. Noted while step 8 of
    the plan was built: `copilot stop hook` is 17
    characters, so `hooks.status` leaves one space before the row's words
    (`STATUS_COLUMN` is 18), and the row wrapped under column 0 with `here;`
    on a line of its own. Else `indent`, the line's own."""
    column = len(following) - len(following.lstrip(" "))
    if not indent < column <= width // 2 or line[column - 1 : column] != " " or not line[column:column + 1].strip():
        return indent
    return column if _broken_off(line, following, column) else indent


def _joins(line: str, following: str, indent: int, breaks: Breaks | None) -> bool:
    """Whether `following` is the rest of `line`: as the command's `wrap`
    noted it, else by the text's shape (`_broken_off`)."""
    noted = None if breaks is None else breaks.joins(line, following)
    return _broken_off(line, following, indent) if noted is None else noted


def _broken_off(line: str, following: str, indent: int) -> bool:
    """Whether `following` is the rest of `line`, as `screen.wrap` left it: under
    the same column, and starting with a word that would not have fit on `line`
    at `screen.WIDTH`, which is the only reason wrapping ends a line. A row of its
    own has a label to the left of that column, or a word that would have fit."""
    words = following.split()
    if not words or len(following) - len(following.lstrip(" ")) != indent:
        return False
    quoted = _QUOTED.match(following.lstrip(" "))
    if quoted:
        words[0] = quoted.group(0)
    if len(line) > WIDTH:
        # Wider than wrapping leaves a line: the command printed it whole
        # (the hooks' notes), so the next line is a line of its own.
        return False
    return len(line) + 1 + len(words[0]) > WIDTH


def _noted[T](breaks: Breaks, work: Callable[[], T]) -> T:
    """`work` -- a command's body, a tab's read -- with `screen.wrap` noting
    where it breaks, and every command a line tells a person to run named by
    the window's place for it (`screen.doors`, `DOORS`)."""
    with noting(breaks), screen_doors(DOORS):
        return work()


def reflowed(lines: Iterable[str], width: int, breaks: Breaks | None = None) -> list[str]:
    """`_units` flattened: the lines as the pane draws them."""
    return [row for _, _, rows in _units(lines, width, breaks) for row in rows]


def _units(lines: Iterable[str], width: int, breaks: Breaks | None = None) -> list[tuple[int, int, list[str]]]:
    """A command's lines broken at the pane's `width` between words, each
    continuation under its own line's column -- after the last run of two
    spaces in the first half of the line (`  ok    key         ...`), else
    under its indent. A path or a model id longer than the width stays
    whole. The words are the command's and none is rewritten; only where a
    line breaks is the pane's (screens rule 10, at the pane's width). A line
    the command itself broke at `screen.WIDTH` is put back together first
    (`_broken_off`), so a narrower pane breaks a sentence once, not twice.
    A conversation hands `breaks`, where the command's `screen.wrap` broke
    its lines: what it noted is the answer, and the text's shape only for
    lines `wrap` never made. A broken-off line it noted keeps the command's
    own hanging column. Each unit is the rows one line, or one line and the
    lines broken off it, make: the index of its first line and its last
    among `lines`, then its rows."""
    out: list[tuple[int, int, list[str]]] = []
    waiting = list(lines)
    at = 0
    while at < len(waiting):
        first = at
        line = waiting[at]
        at += 1
        if width <= 0 or len(line) <= width:
            out.append((first, first, [line]))
            continue
        indent = len(line) - len(line.lstrip(" "))
        columns = [gap.end(1) for gap in _GAP.finditer(line) if gap.end(1) <= width // 2]
        if columns:
            indent = columns[-1]
        elif at < len(waiting):
            indent = _hanging(line, waiting[at], indent, width)
        if breaks is not None and at < len(waiting) and breaks.joins(line, waiting[at]):
            following = waiting[at]
            indent = len(following) - len(following.lstrip(" "))
        physical = line
        while at < len(waiting) and _joins(physical, waiting[at], indent, breaks):
            physical = waiting[at]
            line += " " + physical.strip()
            at += 1
        # A backtick-quoted command is one word, as the command keeps it
        # (`hooks.status`): it is typed whole, so it is read whole.
        whole = _QUOTED.sub(lambda quoted: quoted.group(0).replace(" ", "\x00"), line)
        rows = [
            each.replace("\x00", " ")
            for each in textwrap.wrap(
                whole,
                width=width,
                subsequent_indent=" " * indent,
                break_long_words=False,
                break_on_hyphens=False,
            )
            or [line]
        ]
        out.append((first, at - 1, rows))
    return out


FOLD_MARK = {False: "▸", True: "▾"}
"""Beside a count line of a conversation that ended: what `--details` would
have printed is kept beneath it, closed or open (`views.FOLD_GLYPH`'s two)."""


@dataclass(frozen=True)
class TalkRow:
    """One row of a conversation as its pane draws it: the text; the count
    line it marks (`Talked.folds`' index), when it carries the mark; whether
    it is kept text, opened beneath its count line; and the count line it
    belongs to -- its own sentence's rows and what opened beneath it -- so
    the view can be brought to all of them at once."""

    text: str
    count: int | None = None
    kept: bool = False
    of: int | None = None


def _sentence_start(lines: list[str], at: int, breaks: Breaks) -> int:
    """The first line of the sentence the line `at` ends: back over each line
    the command's `wrap` broke off the one before it, so the mark goes where
    the count begins (`The checks: ...`, not `phase 2 of 2`)."""
    while at > 0:
        before, line = lines[at - 1], lines[at]
        noted = breaks.joins(before, line)
        indent = len(line) - len(line.lstrip(" "))
        if not (noted if noted is not None else _broken_off(before, line, indent)):
            break
        at -= 1
    return at


def _marked(text: str, open: bool) -> str:
    """A count line with its mark in its first column, its words where they were."""
    mark = FOLD_MARK[open]
    return f"{mark}{text[1:]}" if text.startswith(" ") else f"{mark} {text}"


def conversation_rows(talked: "Talked", width: int) -> list[TalkRow]:
    """A conversation as its pane draws it at `width` (`reflowed`): the
    command's line, then what it printed and its question; once it has
    ended, each count line marked and what is kept beneath an open one
    drawn under it -- the window's `--details` (step 16 of
    the plan). While it runs nothing is marked: the
    question is where a person is."""
    shown = talked.shown()
    head, body = shown[0], shown[1:]
    counts = talked.count_lines() if talked.code is not None else []
    rows: list[TalkRow] = []
    if -1 in counts:
        rows.append(TalkRow(_marked(head, -1 in talked.opened), count=-1, of=-1))
        if -1 in talked.opened:
            rows.extend(TalkRow(line, kept=True, of=-1) for line in reflowed(talked.folds[-1], width, talked.breaks))
    else:
        rows.append(TalkRow(head))
    starts = {_sentence_start(body, at, talked.breaks): at for at in counts if 0 <= at < len(body)}
    inside: int | None = None  # the count line whose sentence the rows are in
    for first, last, unit in _units(body, width, talked.breaks):
        marked = next((starts[at] for at in range(first, last + 1) if at in starts), None)
        if marked is not None:
            inside = marked
        for number, text in enumerate(unit):
            if number == 0 and marked is not None:
                rows.append(TalkRow(_marked(text, marked in talked.opened), count=marked, of=marked))
            else:
                rows.append(TalkRow(text, of=inside))
        for at in range(first, last + 1):
            if at in counts and at in talked.opened:
                rows.extend(TalkRow(line, kept=True, of=at) for line in reflowed(talked.folds[at], width, talked.breaks))
            if at == inside:
                inside = None
    return rows


_QUOTED = re.compile(r"`[^`\n]*`")
"""A backtick-quoted command: one word to the reflow and to `_broken_off`."""


_CITED = re.compile(r"^ +-- .*?: \|")
"""An observation's cited line (`cli.observation_lines`): the file's own
text behind `|`, never wrapped."""


def observations_text(lines: Iterable[str], width: int) -> Group:
    """The observations as the Report tab draws them: each concern broken at
    the pane's `width` under its own column (`reflowed`), and each cited line
    whole on one row -- the file's own text, which the command never wraps
    either -- cut with an ellipsis where the row ends. Plain `Text`, so
    nothing the model wrote is read as markup."""
    parts: list[Text] = []
    pending: list[str] = []

    def flush() -> None:
        parts.extend(Text(line) for line in reflowed(pending, width))
        pending.clear()

    for line in lines:
        if _CITED.match(line):
            flush()
            parts.append(Text(line, no_wrap=True, overflow="ellipsis"))
        else:
            pending.append(line)
    flush()
    return Group(*parts)


def read_tab(
    root: Path,
    tab: str,
    criterion: str = "",
    *,
    health: Callable[[Path], tuple[str, ...]] = health_lines,
) -> object:
    """One tab's read, on a worker thread: each command's own function,
    through `cli`, so this module opens no store. Never a model call, never
    a write, never the provider's list."""
    if tab == "runs":
        return history_runs(root)
    if tab == "criterion":
        return history_criterion(root, criterion)
    if tab == "sealed":
        return sealed_tab(root)
    readers: dict[str, Callable[[Path], tuple[str, ...]]] = {
        "spend": history_spend,
        "setup": setup_lines,
        "health": health,
        "measure": measure_lines,
        "hooks": hooks_lines,
    }
    return readers[tab](root)


def run_price(session: Session) -> str:
    """What `shift+c` costs, as every place in the window says it: no model
    call when the goal is checked by code end to end, by the rule `full_run`
    follows (`cli.needs_a_model`); one otherwise, and one while that is not
    known yet. The ask field's price is its own: a question always calls the
    model."""
    return NO_MODEL_CALL if session.model_needed is False else MODEL_CALL


def mode_line(session: Session) -> str:
    """The `samt setup` answer in one line: what runs on its own here, and --
    in Automatic mode -- what today has cost against the limit. The price
    stands on screen before any call the mode makes."""
    words = mode_words(session)
    return words if session.consent.paused else f"mode {words}"


def mode_words(session: Session) -> str:
    """`mode_line` without its first word, as Home's `Mode` row says it."""
    consent = session.consent
    if consent.paused:
        return "paused: nothing runs on its own; Settings, Setup resumes it"
    if consent.mode == "manual":
        setup = "" if consent.set_up else " (not set up yet: Settings, Setup)"
        return f"manual{setup}: nothing on save; shift+c checks, shift+l looks again"
    if consent.mode == "balanced":
        commands = ", without the test commands" if session.run_tests else ""
        return f"balanced: looks again on save, for free{commands}; a check waits for shift+c"
    # Said as a budget since 2026-11-16;
    # today's spend against it is the idle status row's (`budget_words`).
    limit = consent.daily_limit_usd or 0.0
    unpriced = f"; {session.today.unknown} unpriced today" if session.today is not None and session.today.unknown else ""
    return f"automatic, up to ${limit:.2f} a day{unpriced}"


def guide_status(session: "Session") -> str:
    """The guide's status row: what was just said of a key (a letter in
    another script), else what the screen's command says it is doing now (a
    call's price before the call), else the screen's own status."""
    talked = session.talks.get("guide")
    if session.said and session.pane == "guide":
        return session.said
    if talked is None:
        return ""
    if talked.progress and talked.asking is None:
        return clocked(talked.progress, talked.went_at)
    return talked.progress or talked.status


NOT_SET_UP = "not set up"
"""The header's right side while the guide runs."""


def header_right(session: Session) -> list[str]:
    """The header line's right side, in parts: where the project stands
    (`phase_of`), the session's checks (`runs_line`), when the files were read
    or the verdicts on screen made, what the chat has spent. On the guide,
    that the folder is not set up."""
    if session.pane == "guide":
        talked = session.talks.get("guide")
        return [talked.mark if talked is not None and talked.mark else NOT_SET_UP]
    lines = [phase_of(session)]
    runs = runs_line(session)
    if runs is not None:
        lines.append(runs)
    if session.run is None:
        lines.append(f"files read {_clock(session.looked_at)}")
    else:
        lines.append(f"checked {_clock(session.run_at)}")
        if session.rechecked_at is not None:
            lines.append(f"verifier looked again {_clock(session.rechecked_at)}")
    if session.chat_calls:
        plural = "" if session.chat_calls == 1 else "s"
        lines.append(f"{session.chat_calls} chat model call{plural}")
    return lines


def summary(session: Session) -> list[str]:
    """The report's own header lines — current phase, next step, the verdict
    counts, what was not looked at — at the top of the report body, where
    `report.py` prints them. Empty before a run; in a folder with no goal,
    what every tab of Phases says there (`no_goal`)."""
    if session.report is None:
        return no_goal(session) or []
    return header_lines(session.report)


def no_goal(session: Session) -> list[str] | None:
    """What every tab of Phases shows in place of its view when the last
    look found the folder without its two files (`views.no_goal_phases`);
    None while there is a goal to show, or nothing looked at yet."""
    if session.report is not None or session.inputs is not None or not session.missing:
        return None
    return no_goal_phases(session.missing)


def banner(session: Session) -> list[str]:
    """Every contradiction, `report.py`'s lines; empty when there is none.
    The two rows of `!` that frame the headline on paper are left out: the
    headline is a reverse block here, and on a short screen those two rows
    are the accused Done line's. A line hidden, never one rewritten."""
    report = session.report
    if report is None or not report.contradictions:
        return []
    return [line for line in contradiction_lines(report.contradictions, once=True) if line != BANNER]


def body(session: Session) -> list[str]:
    """The phases with their verdicts; before any run, the goal as written.
    The outline behind `#lines` (`views.outline`) shows these same lines
    nested and folded; `views.flat` of it is this list."""
    report = session.report
    if report is not None:
        lines: list[str] = []
        for phase in report.phases:
            if lines:
                lines.append("")
            lines.extend(phase_lines(phase, current=phase.number == report.current_phase, once=True))
        return lines
    if session.inputs is not None:
        return goal_lines(session.inputs.phases)
    return []


def observed(session: Session) -> list[str]:
    """The investigator's observations the run on screen kept, as `samt
    check --deep` prints them on stderr (`cli.observation_lines`): their own
    title, the line that says nothing in the report depends on them, each
    concern and the line it cites. On the Report tab they are a section of
    their own under the outline, never on a verdict's line (the observation
    boundary, in the window). Empty without them; display only -- no tier,
    tag, count or verdict reads them."""
    return [] if session.run is None else list(observation_lines(session.run))


def run_rows(session: Session) -> list[Todo]:
    """The Report tab's two run rows under the outline (`views.report_rows`):
    `shift+c` priced as everywhere, and the investigator's, which Enter
    starts -- then, after the investigator's run in this window, the row
    that opens what `--details` would have shown of it (`views.kept_row`).
    None where there is no goal to check."""
    if session.inputs is None:
        return []
    rows = report_rows(run_price(session), session.model_needed)
    kept = investigated(session)
    if kept is not None:
        rows.append(kept_row(kept.kept_lines(), kept.all_open))
    return rows


def investigated(session: Session) -> "Talked | None":
    """The investigator's run on the Report tab, ended and stepped aside for
    the report, when it kept what `--details` would have printed; else None.
    A check since drops it (`Session.on_check_done`): its lines are then of
    a run no longer on screen."""
    talked = session.talks.get("report")
    if talked is None or talked.code is None or not talked.handed or session.talking == "report":
        return None
    return talked if talked.kept_lines() else None


def ran_shown(session: Session) -> bool:
    """Does the Agents pane show the run this window made, ended, with the
    newest stored result that run's? Then the transcript already prints the
    result, and the stored section is not drawn above it (item 8 of
    the plan). Not while it runs, and not when the
    run stored nothing -- it was refused, said no, or failed -- or another
    result was stored since: then both are shown."""
    talked = session.talks.get("agents")
    if talked is None or session.talking == "agents" or talked.stored_at is None:
        return False
    return session.agents is not None and session.agents.at == talked.stored_at


def agents_section(session: Session) -> list[str]:
    """`samt agents`' newest stored result, as the last look read it through
    `cli.agents_lines`: the agents' opinions in a pane of their own, apart
    from every verdict. Empty when there is none. Display only: nothing a
    verdict depends on reads these lines."""
    return list(session.findings)


def working_words(session: Session) -> str:
    """What the command running is doing, in the status line's words: where
    it says it is (`Talked.progress`), else the command. Said on the status
    line, and on the conversation's question row while no question waits
    there and the ask row has stepped aside (`Session.asked_here`)."""
    talked = session.talked
    if talked is None:
        return f"Running {session.busy_words()}"
    verb = verb_of(talked.command)
    return verb if talked.progress is None else f"{verb} · {talked.progress}"


VERBS: tuple[tuple[str, str], ...] = (
    ("samt measure --layer agents", "Measuring the agents"),
    ("samt measure", "Measuring"),
    ("samt agents", "Agents"),
    ("samt next", "Next"),
    ("samt seal", "Sealing"),
    ("samt doctor", "Checking the model"),
    ("samt check --deep", "Checking with the investigator"),
    ("samt sync --write", "Syncing PROJECT_STATE.md"),
    ("samt init --write --draft", "Drafting your goal"),
    ("samt init --write", "Writing the files"),
    ("samt hooks --install", "Installing the hooks"),
    ("samt hooks --uninstall", "Removing the hooks"),
    ("samt setup", "Setting up"),
    ("samt pause", "Pausing"),
    ("samt resume", "Resuming"),
)
"""The status row's first words for a command running in a pane, by the
command as typed (the plan, item 5): its stage follows
(`Talk.went`), then the clock."""


def verb_of(command: str) -> str:
    """The verb `VERBS` gives the command, the longest that starts it; the
    command itself for one not listed."""
    return next((verb for typed, verb in VERBS if command == typed or command.startswith(f"{typed} ")), command)


NO_GOAL_CHECK = "no goal yet: Home starts one"
"""`shift+c` in a folder with no goal file (item 13 of
the plan), on the status line; nothing starts."""

STALE_HERE = f"{PROJECT_STATE} behind the disk -- Home: sync"
"""`sync.STALE` in the window's words (item 9 of
the plan): the place that syncs, not the command."""

NOTES_TITLE = "Notes from the check"
"""Over the Report tab's block of the check's notes (item 12)."""


def check_notes(session: Session) -> list[str]:
    """What the check said beside its report (`Run.warnings`), each line as
    the terminal prints it without `samt: warning: ` -- `sync.STALE` in the
    window's words (`STALE_HERE`) -- for the Report tab's block of its own
    and the status line's count (item 12 of the plan:
    the status line counted them as `proposer warnings` and no pane showed
    them). Display only, never beside a verdict."""
    if session.run is None:
        return []
    return [STALE_HERE if line == STALE else line for line in session.run.warnings]


SAID_SECONDS = 4.0
"""How long something just said (`Session.said`: `copied 64 characters`, a
refused key) stays on the status row when no key comes first: it clears at
the next key, or after this (the walkthrough of 2026-11-13: `copied 134
characters` stayed on the bar across several screens)."""

NOT_CHECKED = "Not checked yet"


def clock_words(seconds: float) -> str:
    """The time something has run, as a clock: `0:42`, `12:05`, `1:02:03`."""
    whole = int(seconds)
    hours, rest = divmod(whole, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}:{minutes:02}:{secs:02}" if hours else f"{minutes}:{secs:02}"


def clocked(words: str, since: float | None, now: float | None = None) -> str:
    """`words` and the time since `since`, once a second has passed: a clock
    that moves once a second, never a blink (the plan,
    item 5; the ask field's cursor stays the one thing that blinks)."""
    if since is None:
        return words
    seconds = (time.monotonic() if now is None else now) - since
    return words if seconds < 1 else f"{words} · {clock_words(seconds)}"


def running_words(session: Session, now: float | None = None) -> str | None:
    """What is running, by its stage and its clock: `Checking · running the
    tests, 3 of 10 · 0:42` (the plan, item 5) -- the
    check, the look, the chat's call, a command's stage; None when nothing
    runs. A question waiting has no clock: nothing runs while it waits."""
    if session.busy is Tier.COMMAND and session.waiting is not None:
        return "Waiting for your answer"
    words = _running(session)
    return None if words is None else clocked(words, session.started_at, now)


def _running(session: Session) -> str | None:
    if session.busy is Tier.CHECK:
        return f"Checking · {session.telling}" if session.telling else f"Checking ({run_price(session)})"
    if session.busy is Tier.LOOK:
        return "Reading the files" if session.run is None else "Looking again · reading the files"
    if session.busy is Tier.CHAT:
        return f"Answering · model call {session.chat_call_now or 1} of up to {MAX_CALLS + 1}"
    if session.busy is Tier.COMMAND:
        return working_words(session)
    return None


def ask_price(session: Session) -> str:
    """The chat's price, rule 5's facts in one line, while the ask field has
    focus: the model and the base URL a question goes to, how many calls a
    turn makes, what today has cost (the plan, item 4:
    the frame's title said the model and the calls, never the base URL or
    today's spend). On a tab no chat turn is handed, that too."""
    today = "unknown" if session.today is None else money(session.today.spent)
    words = f"Asks {session.asks}: 1 to {MAX_CALLS + 1} calls; today {today}"
    if session.chat_pending is not None and session.busy is not Tier.CHAT:
        words += " · question queued"
    return f"{words} · {WITHHELD_WORDS}" if session.screen in WITHHELD else words


def idle_words(session: Session) -> str:
    """When the project was last checked, and what since: a change, the
    check's notes. On Home after the guide, until the first check, what the
    guide recorded (`set_up_words`)."""
    if session.screen == "home" and home_facts(session).fresh:
        return set_up_words(session)
    if session.run is None:
        parts = [NOT_CHECKED]
    else:
        parts = [f"Checked {_minute(session.run_at)}"]
        if session.changed_at is not None and (session.run_at is None or session.changed_at > session.run_at):
            parts.append(f"last change {_minute(session.changed_at)}")
    noted = check_notes(session)
    if noted:
        parts.append(f"{len(noted)} note{'' if len(noted) == 1 else 's'} from the check: Phases, Report")
    spent = budget_words(session)
    if spent:
        parts.append(spent)
    return " · ".join(parts)


def budget_words(session: Session) -> str:
    """`today $0.07 of $0.40`: today's spend against the daily budget, on
    the idle status row wherever a budget is set (item 3 of
    the plan); nothing without one, or while today's spend
    is unread."""
    limit = session.consent.daily_limit_usd if session.consent.mode == "automatic" else None
    if limit is None or session.today is None:
        return ""
    return f"today ${session.today.spent:.2f} of ${limit:.2f}"


def _minute(at: datetime | None) -> str:
    return "--:--" if at is None else at.strftime("%H:%M")


def status(session: Session, *, asking: bool = False) -> list[str]:
    """The status row: one plain sentence, the first of these that applies
    (the plan, item 4) -- on the guide, the guide's own
    (`guide_status`); a key just said at a question (a letter in another
    script); the ask field focused, the chat's price (`ask_price`), before
    anything running, so the price is on screen before Enter even while a
    check runs and the question would wait for it; what is running
    (`running_words`), and a question queued; something just said, until
    the next key or `SAID_SECONDS`; a problem (the watcher that could not
    start); else when the project was last checked (`idle_words`). Watching
    is the normal state, and only its failure is said."""
    if session.pane == "guide":
        return [guide_status(session)]
    if session.said and (session.gated or session.quitting):
        return [session.said]
    if asking:
        return [ask_price(session)]
    running = running_words(session)
    if running is not None:
        queued = " · question queued" if session.chat_pending is not None and session.busy is not Tier.CHAT else ""
        return [running + queued]
    if session.said:
        return [session.said]
    if session.watching is not None:
        return [f"not watching: {session.watching}"]
    return [idle_words(session)]


def set_up_words(session: Session) -> str:
    """What the guide recorded, said once on the status line, until the
    first check: the mode, the
    tests, the hooks -- Home's rows under *Next* until 2026-11-12."""
    tests = "your tests run" if session.consent.run_tests else "your tests do not run"
    hooks = "hooks installed" if session.upcoming[1].startswith("installed") else "no hooks"
    return f"Set up: {session.consent.mode}, {tests}, {hooks}"


FREE_PICKS = ("look_again", "sync")
"""Picked actions that cost nothing and start at once; a check is free only
where the goal is anchored end to end (`Session.model_needed`)."""

PICK_WORDS: dict[str, str] = {
    "check": "Check where the project stands",
    "look_again": "Look again",
    "agents": "Run the agents",
    "next": "Write the next instruction for your coding agent",
    "sync": "Bring PROJECT_STATE.md up to date",
    "next_step": "Do the next step",
}
"""The transcript's words for each action the chat may pick."""

PICKED = "→ {words} (picked from what you typed; {call})"
UNMEASURED = " (asks: picks by this model are not measured yet)"
PRESS_CHECK = " (asks: press shift+c to check, {price})"
PICK_BUSY = "the picked action did not start: samt is busy; start it from its row when it is done"


def picked_words(session: Session, turn: Turn) -> str:
    """`→ Run the agents (picked from what you typed; 1 call, under a cent)`,
    and, for a paid action that will ask, why it asks."""
    action = turn.picked or ""
    words = PICK_WORDS.get(action, action)
    if action == "next_step":
        step = next_step(home_facts(session))
        if isinstance(step, Todo):
            words = f"{words}: {step.words}"
    call = "1 call" if turn.calls == 1 else f"{turn.calls} calls"
    if turn.cost is not None:
        call += f", {money(turn.cost)}"
    line = PICKED.format(words=words, call=call)
    if action in ("agents", "next") and not turn.measured:
        line += UNMEASURED
    elif action in ("check", "next_step") and not turn.go and _picks_check(session, action):
        line += PRESS_CHECK.format(price=run_price(session))
    return line


NO_REPORT_RESULT = "No report yet: shift+c checks."
NOTHING_BUILT = "nothing is built yet"
"""Said after the report's counts while no criterion is met and nothing is
built (`StepFacts.unbuilt`, the rule Home's step reads)."""


def report_result(session: Session) -> str:
    """The report in one plain sentence, attributed to it, for the chat's
    transcript after a check or a look it started: its Done lines the disk
    disproves, its broken guards, then its criteria -- `The report has 3 of
    3 criteria not met: nothing is built yet. p shows the details.` Counts
    of the report's own words (`criteria_counts`, `tag`), as the header's;
    display only, and code's words, never a model's."""
    run = session.run
    if run is None:
        return NO_REPORT_RESULT
    report = run.report
    met, not_met, unexamined, total = criteria_counts(report)
    said: list[str] = []
    contradicted = list(dict.fromkeys(f"{each.claim.phase}.{each.claim.criterion}" for each in report.contradictions))
    if contradicted:
        lines = len({each.contradicted_item for each in report.contradictions})
        said.append(f"{plural(lines, 'Done line')} the disk disproves ({', '.join(contradicted)})")
    broken = [
        f"{phase.number}.{criterion.number}" for phase in report.phases for criterion in phase.criteria if tag(criterion) == GUARD_BROKEN
    ]
    if broken:
        said.append(f"{plural(len(broken), 'broken guard')} ({', '.join(broken)})")
    criteria = "criteria" if total != 1 else "criterion"
    if total == 0:
        said.append("no criteria")
    elif not_met == total:
        said.append(f"{total} of {total} {criteria} not met")
    elif met == total:
        said.append(f"all {total} {criteria} met" if total != 1 else "its 1 criterion met")
    else:
        counted = f"{met} of {total} {criteria} met"
        counted += f", {not_met} not met" if not_met else ""
        counted += f", {unexamined} unexamined" if unexamined else ""
        said.append(counted)
    sentence = "The report has " + "; ".join(said)
    if met == 0 and session.steps is not None and session.steps.unbuilt:
        sentence += f": {NOTHING_BUILT}"
    return f"{sentence}. {pane_key('phases')} shows the details."


def pane_key(pane: str) -> str:
    """The letter that opens `pane` (`PANES`)."""
    return next(key for each, _, key in PANES if each == pane)


def result_words(session: Session, action: str, code: int | None = None) -> str:
    """The plain line beneath an action the chat started, once its result is
    in (the walkthrough of the automation steps, 2026-11-21: the transcript
    said only `-- report updated --`): the report's for a check or a look
    (`report_result`); for a command, how it ended and, for the agents,
    what their stored result holds -- each with the key of the pane that
    shows the rest. Code's words, never a model's."""
    if action in ("check", "look_again"):
        return report_result(session)
    pane = {"sync": "home", "agents": "agents", "next": "next"}[action]
    key = pane_key(pane)
    command = {"sync": "samt sync", "agents": "samt agents", "next": "samt next"}[action]
    if code != 0:
        ended = "with an internal error" if code is None else f"with exit code {code}"
        return f"{command} ended {ended}. {key} shows what it said."
    if action == "sync":
        return f"samt's part of PROJECT_STATE.md is up to date. {key} shows Home."
    if action == "next":
        return f"samt next finished. {key} shows what it wrote."
    agents = session.agents
    if agents is None:
        return f"samt agents finished. {key} shows its result."
    found = len(agents.opinions)
    if not found:
        return f"The agents' result has no findings. {key} shows it."
    return f"The agents' result has {plural(found, 'finding')}, opinions and not verdicts. {key} shows them."


def _picks_check(session: Session, action: str) -> bool:
    if action == "check":
        return True
    step = next_step(home_facts(session))
    return isinstance(step, Todo) and step.runs == CHECK_RUNS


def merged(picked: Pick, turn: Turn) -> Turn:
    """Today's turn with the pick's call counted before it: calls, tokens,
    cost and retries summed (a cost is a sum only when both are known)."""
    tokens = None
    if picked.tokens is not None and turn.tokens is not None:
        tokens = {key: picked.tokens.get(key, 0) + turn.tokens.get(key, 0) for key in {*picked.tokens, *turn.tokens}}
    elif picked.calls == 0:
        tokens = turn.tokens
    cost = picked.cost + turn.cost if picked.cost is not None and turn.cost is not None else (turn.cost if picked.calls == 0 else None)
    return replace(turn, calls=turn.calls + picked.calls, tokens=tokens, cost=cost, retries=turn.retries + picked.retries)


def transcript_text(session: Session) -> Text:
    """The chat as styled lines. Assembled from `Text(str)` parts only, so
    nothing a person or a model typed is ever parsed as markup."""
    lines: list[Text] = []
    for kind, text in session.transcript:
        if kind == "you":
            line = Text("you> ", style=f"bold {BRIGHT}")
            line.append(Text(text))
        elif kind == "error":
            line = Text("error: " + text, style=f"bold {PRIMARY}")
        elif kind == "info":
            line = Text(text, style=SECONDARY)
        elif kind == "picked":
            line = Text(text, style=f"bold {BRIGHT}")
        elif kind == "result":
            line = Text(text, style=BRIGHT)
        else:
            line = Text(text)
        lines.append(line)
    return Text("\n").join(lines)


def transcript_rows(rows: list[TalkRow], selected: int | None) -> Text:
    """A finished conversation as styled rows (`conversation_rows`): the
    command's line dim, the count line Enter opens bright, what is kept
    beneath an open one dim -- `Text(str)` parts only, never markup."""
    lines: list[Text] = []
    for number, row in enumerate(rows):
        if row.count is not None:
            style = f"bold {BRIGHT}" if row.count == selected else ""
        elif row.kept or number == 0:
            style = SECONDARY
        else:
            style = ""
        lines.append(Text(row.text, style=style))
    return Text("\n").join(lines)


WITHHELD_WORDS = "this tab is not shown to the chat"
"""Beside the chat's price on the status row while the ask field has focus
on a screen the chat is handed nothing of (`chat.WITHHELD`): a question
typed there is about the project, never about what the tab shows."""

RETIRED = "shift+r is now shift+c: check"
"""What `shift+r` says outside the ask field: the check's key before it was
named for `samt check`, retired so `check` means one thing in the window."""


def check_key(price: str = MODEL_CALL) -> str:
    """`shift+c` with what it costs -- a capital, so a stray `c` never
    spends. Arrows, Enter, Escape and the `ctrl+` chords carry the window; a
    letter is an extra (decided 2026-11-04: on an Arabic layout `shift+q`
    arrived as `arabic_fatha`, `ctrl+q` as `ctrl+q`)."""
    return f"shift+c check ({price})"


MENU_KEY = "esc menu"
"""How back to the sidebar from a pane: Escape, or ←."""

MENU_HINTS = "↑↓ open a pane  enter go into it"
"""What the keys do while the sidebar has focus."""

_SCREEN_ENTER = {
    "home": "enter open",
    "report": "enter fold",
    "tree": "enter open",
    "state": "enter unfold",
    "runs": "enter open the run",
    "criterion": "enter shows it",
}
"""What Enter does on each screen where focus is not on a row of its own
(a row says its own, `Todo.does`)."""

_SCREEN_KEY = {
    "tree": "shift+t report",
    "distance": "shift+d report",
    "state": "shift+s report",
    "contradictions": "shift+! report",
}
"""Each derived view's one command key: the same key again, back to the
Report tab."""

CHECKED_SCREENS = ("home", "report")
"""Where `shift+c` is the screen's command key: the screens with a check row."""

FRESH_HOME_HINTS = "ctrl+c copy the message  shift+c check  ctrl+q quit"
"""Home's keys once the guide set the folder up and before the first check."""

GUIDE_QUIT = "ctrl+q quit"
"""The one key the guide's hints row always keeps."""

CHOOSING_HINTS = "space tick  enter go on  esc back, nothing written"
"""While the Hooks tab's list of coding agents is open."""

OPENED_RUN_ENTER = "enter back to the runs"

ANSWER_HINTS = "enter answers  esc no answer (never a yes)  pgup pgdn read back"
"""While a command's answer field has focus: every key types in it but
Enter, Escape -- end of input, which the command reads as it reads one at a
terminal, never a yes -- and PageUp and PageDown, which move what it
printed: a draft is read before it is approved, and it is longer than the
pane. And `ctrl+q`, the one way out from inside a field, where `shift+q`
types a Q (found 2026-11-04). Tab does not leave the field: while a question
waits it owns the keyboard (the plan, item 1)."""

CHOICE_HINTS = "{letters}  ↑↓ enter"
"""While a choice whose rows have letters waits: each letter
answers at one press, ↑↓ and Enter on every keyboard layout."""

PICK_HINTS = "↑↓ move  enter take it  esc no answer"
"""While a choice whose rows have no letters waits."""

WORKING_HINTS = "pgup pgdn read back"
"""While a conversation runs on the pane shown and no question waits -- a
model call, a test command: focus is on its lines (`Transcript`), which are
on screen, so ↑↓ and PgUp PgDn scroll them and a key typed meanwhile reaches
nothing hidden (the plan, item 1). The status row
says what it is doing."""

ASKING_HINTS = "enter asks  esc leaves the field"
"""While the ask field has focus; the status row says the price."""

QUIT_HINTS = "y  n  ctrl+q again quits"
"""At `QUIT_ASK`: `ctrl+q` pressed twice quits on any keyboard layout, where
a `y` may arrive as another letter."""

COPY_HINT = "ctrl+c copy the instruction"
"""The Next pane's command key once a `samt next` conversation there showed
an instruction to copy by hand (`copy_block`)."""

COUNT_ENTER = "enter open or close"
"""In a conversation's lines once it ended with count lines (`Transcript`)."""

QUIT_KEY = "ctrl+q quit"
"""The one part of a hints row `fitted` never drops (item 5c of
the plan: at 80 columns `ctrl+q` fell off seven
panes, the one way out from anywhere)."""

MOVED_KEYS = (
    ("ctrl+l", "look again: the verifier reads the disk once more (free)"),
    ("pgup pgdn", "read back what a command printed, while it asks or runs"),
    ("/", "ask about this project (the status row says the price first)"),
    ("tab", "the next widget; under 60 columns, the menu"),
    ("ctrl+c", "copy: the selection, else the highlighted line and what is folded under it"),
    ("ctrl+a", "copy the whole report as text, as samt check prints it"),
)
"""The keys the hints row no longer lists (the plan, item
4: at most four keys a screen), in `samt watch --help` and docs/guide.md's
window section."""


def fitted(parts: Sequence[str], width: int | None, keep: str = QUIT_KEY) -> str:
    """`parts` joined two spaces apart, the last ones dropped while they do
    not fit `width` -- one row, always (item 15 of
    the plan: at 120 columns the hints wrapped to two
    rows, and at 80 the later keys were cut). The first part stays whatever
    the width, and so does `keep`, in its place, so the parts before it drop
    in their turn; None keeps them all."""
    kept = list(parts)
    while width is not None and len("  ".join(kept)) > width:
        droppable = [at for at in range(1, len(kept)) if kept[at] != keep]
        if not droppable:
            break
        kept.pop(droppable[-1])
    return "  ".join(kept)


def hints(
    session: Session,
    menu: bool = False,
    answering: bool = False,
    counting: bool = False,
    *,
    working: bool = False,
    quitting: bool = False,
    asking: bool = False,
    enter: str | None = None,
    width: int | None = None,
) -> str:
    """The keys row: at most four keys, in one row of `width` (`fitted`)
    -- what Enter does here (`enter`, the highlighted row's own words, else
    the screen's), this screen's one command key (`shift+c` with its price
    where a check applies, the derived view's own key back), how back (`esc
    menu`), and `ctrl+q quit`, which is never dropped
    (the plan, item 4). At the quit question, in a
    command's answer field, in the lines of a conversation still running,
    in the ask field, in the sidebar and in a finished conversation's count
    lines, the keys of that place. The keys that left the row are
    `MOVED_KEYS`, in `samt watch --help`. On the Report tab with a report,
    the copy keys after Enter's, said at every width (`COPY_ROWS`): a fifth
    part, so where the row is narrow `esc menu` gives way to them (Escape
    and ← still go back)."""
    # A key just said at a question (a letter in another script) is the
    # status row's -- but where that row has stepped aside for a command on
    # the pane shown, it comes first here.
    said = [session.said] if session.said and session.asked_here and session.screen != "guide" else []
    if quitting:
        return fitted([*said, *QUIT_HINTS.split("  ")], width)
    if session.screen == "guide":
        # The guide's screen says its own keys (`Talk.hint`); `ctrl+q quit`
        # stays on the row whatever its width, the screen's keys dropping first.
        talked = session.talks.get("guide")
        parts = [part for part in (talked.hint if talked is not None else "").split("  ") if part]
        while width is not None and parts and len("  ".join([*parts, GUIDE_QUIT])) > width:
            parts.pop()
        return "  ".join([*parts, GUIDE_QUIT])
    if answering:
        waiting = session.waiting
        if waiting is not None and waiting.letters:
            here = CHOICE_HINTS.format(letters="  ".join(waiting.letters))
        elif waiting is not None and waiting.choices:
            here = PICK_HINTS
        else:
            here = ANSWER_HINTS
        return fitted([*said, *here.split("  "), QUIT_KEY], width)
    if working:
        return fitted([WORKING_HINTS, QUIT_KEY], width)
    if asking:
        return fitted([*ASKING_HINTS.split("  "), QUIT_KEY], width)
    if menu:
        return fitted([*MENU_HINTS.split("  "), QUIT_KEY], width)
    if session.screen == "home" and not counting and home_facts(session).fresh:
        # Home after the guide: the copy key in place of `esc menu`, and the
        # check, which Home's third step prices.
        return fitted(FRESH_HOME_HINTS.split("  "), width)
    goal = FINAL_RESULT not in session.missing
    screen = session.screen
    if counting:
        first: str | None = COUNT_ENTER
    elif screen == "hooks" and session.choosing is not None:
        return fitted([*CHOOSING_HINTS.split("  "), QUIT_KEY], width)
    elif screen == "runs" and session.opened_run is not None:
        first = OPENED_RUN_ENTER
    else:
        first = enter or _SCREEN_ENTER.get(screen)
    command: str | None = None
    if screen in CHECKED_SCREENS and goal:
        command = check_key(run_price(session))
    elif screen in _SCREEN_KEY:
        command = _SCREEN_KEY[screen]
    elif screen == "next":
        talked = talk_shown(session, "next")
        if talked is not None and talked.code is not None and copy_block(talked) is not None:
            command = COPY_HINT
    if screen == "report" and session.run is not None:
        # The copy keys, said at every width: whole with `esc menu`, whole
        # without it, then short without it (`COPY_ROWS`).
        for copying, back in COPY_ROWS:
            parts = [part for part in (first, copying, command, back, QUIT_KEY) if part]
            if width is None or len("  ".join(parts)) <= width:
                return "  ".join(parts)
        return fitted(parts, width)
    parts = [part for part in (first, command, MENU_KEY, QUIT_KEY) if part]
    return fitted(parts, width)


def copy_block(talked: "Talked") -> str | None:
    """The latest instruction a `samt next` conversation showed to copy by
    hand (`cli.NEXT_COPY_BEGIN` to `cli.NEXT_COPY_END`), without its markers;
    None when it showed none, or one not yet whole."""
    lines = list(talked.lines)
    starts = [at for at, line in enumerate(lines) if line == NEXT_COPY_BEGIN]
    if not starts:
        return None
    begin = starts[-1] + 1
    try:
        end = lines.index(NEXT_COPY_END, begin)
    except ValueError:
        return None
    return "\n".join(lines[begin:end])


NOTHING_TO_COPY = "nothing selected: drag over text, or highlight a line"
"""`ctrl+c` with nothing to copy: the status line says so, and nothing else
happens -- it never offers to quit, as Textual's own `ctrl+c` did."""

NO_REPORT_TO_COPY = "no report yet: shift+c checks"
"""`ctrl+a` before the session has a report."""

COPY_KEYS = "ctrl+c copy, ctrl+a all"
"""The Report tab's copy keys, one part of its hints row: `ctrl+c` the
highlighted line and everything folded under it, `ctrl+a` the whole report
as `samt check` prints it. A tree's lines cannot be selected with the mouse
(found 2026-11-21, the walkthrough of the automation steps); these are how
they are copied. One part, so the row drops them whole or not at all."""

COPY_SHORT = "ctrl+c/ctrl+a copy"
"""The copy keys where `COPY_KEYS` does not fit: at 80 columns the pane is
74 wide, and the check key with its price must stay."""

COPY_ROWS = ((COPY_KEYS, MENU_KEY), (COPY_KEYS, None), (COPY_SHORT, None))
"""The Report tab's rows, widest first: the first that fits is drawn -- at
120 columns the five parts, at 100 `esc menu` gives way (Escape and ← still
go back), at 80 the short copy keys."""


def subtree_text(node: TreeNode) -> str:
    """A tree's line and every line under it, folded or not, each indented
    two spaces a level beneath it: what `ctrl+c` copies from a tree."""
    lines = [node.label.plain]

    def walk(parent: TreeNode, depth: int) -> None:
        for child in parent.children:
            lines.append("  " * depth + child.label.plain)
            walk(child, depth + 1)

    walk(node, 1)
    return "\n".join(lines)


def copied_words(text: str) -> str:
    """The status line's word after `ctrl+c` copied `text`. Through the
    terminal (OSC 52), which samt cannot ask whether it took it: a terminal
    that ignores OSC 52 leaves the clipboard as it was."""
    return f"copied {plural(len(text), 'character')}"


def tab_row(tab: str, width: int, focused: bool = False, narrow: bool = False, *, pane: str = "phases") -> Text:
    """A pane's title line when it has tabs (`PANE_TABS`): its name, then
    each tab with its key, the open one marked -- the mark bright while the
    row has focus -- and, while the sidebar is hidden, the key that opens
    it. When the row does not fit `width`, every tab without the pane's
    name, which the sidebar shows beside it (Phases' five tabs at 80
    columns, since the `Sealed` tab); when that does not fit either, the
    open tab alone and `←→ more`."""
    tabs = PANE_TABS[pane]
    pane_name = next(name for pane_id, name, _ in PANES if pane_id == pane)
    menu = Text("   tab: menu" if narrow else "", style=SECONDARY)

    def cell(name: str, key: str, open_: bool) -> Text:
        mark = Text()
        mark.append("▌" if open_ else " ", style=BRIGHT if focused else SECONDARY)
        mark.append(name, style=f"bold {BRIGHT}" if open_ else PRIMARY)
        if key:
            mark.append(f"  {key}", style=SECONDARY)
        return mark

    title = Text(f"{pane_name}   ", style=f"bold {BRIGHT}")
    every = Text()
    for at, (tab_id, name, key) in enumerate(tabs):
        if at:
            every.append("  ")
        every.append_text(cell(name, key, tab_id == tab))
    every.append_text(menu)
    for row in (title + every, every):
        if row.cell_len <= width:
            return row
    (name, key) = next((name, key) for tab_id, name, key in tabs if tab_id == tab)
    short = title.copy()
    short.append_text(cell(name, key, True))
    short.append("   ←→ more", style=SECONDARY)
    short.append_text(menu)
    return short


def pane_title(pane: str, narrow: bool) -> Text:
    """A pane's title line: its name, and -- while the sidebar is hidden --
    the key that opens it."""
    name = next(name for pane_id, name, _ in PANES if pane_id == pane)
    title = Text(name, style=f"bold {BRIGHT}")
    if narrow:
        title.append("   tab: menu", style=SECONDARY)
    return title


ASK_PLACEHOLDER = "/ to ask about this project"
"""Inside the ask row's field, which has no frame (the plan,
item 4): it says the key that reaches it; the price is on the status row
while it has focus (`ask_price`)."""


TALK_ROWS = 20
"""The most lines of a conversation's transcript shown at once."""

TALK_SHARE = 0.6
"""The most of its pane a conversation takes (`Conversation`'s `max-height`)."""


def talk_rows(pane: int, asking: bool, whole: bool = False, bare: bool = False, below: int = 0) -> int:
    """How many lines of a conversation's transcript a pane `pane` rows high
    shows: `TALK_ROWS`, or fewer where the conversation's share of the pane,
    less its rule and the question's row, is smaller -- so the transcript is
    never taller than what is drawn of it, and its last line is never cut
    off beneath the frame. One line rounds the share down. With `whole` the
    conversation has the pane, less its title and rule and the question's
    row; `bare`, less the question's row alone (the Agents pane's), and less
    the `below` rows of the list under it once it ended there."""
    question = 1 if asking else 0
    if whole:
        return max(1, pane - (0 if bare else 2) - question - below)
    return max(1, min(TALK_ROWS, int(pane * TALK_SHARE) - 1 - question - 1))


ANSWER_ROOM = 20
"""The cells a question leaves beside itself for what is typed."""


def prompt_lines(prompt: str, width: int) -> list[str]:
    """A question as its pane draws it: all of it on the row with the answer
    field, or -- where that would leave the field no room (the note's question
    is 77 columns, and a pane at 80 is 72) -- its first lines above and the end
    of it on the row. Where it breaks is the pane's; the words are the
    command's."""
    room = width - ANSWER_ROOM
    if room <= 0 or len(prompt) <= room:
        return [prompt]
    lines = textwrap.wrap(prompt, width=room, break_long_words=False, break_on_hyphens=False) or [prompt]
    lines[-1] += " "
    return lines


ANSWERS_SAID = "samt setup's answers hold now: {what}"


def answers_said(before: tuple[bool, float], now: tuple[bool, float]) -> str | None:
    """What the status line says when a conversation leaves the window with
    other answers than it had (`WatchApp._follow_answers`): whether the
    goal's test commands run, and how long each may take. None when
    neither changed."""
    (tests_then, limit_then), (tests, limit) = before, now
    parts = []
    if tests != tests_then:
        parts.append("tests run" if tests else "tests do not run")
    if limit != limit_then:
        parts.append(f"{limit:g}s per test command")
    return ANSWERS_SAID.format(what="; ".join(parts)) if parts else None


def asks_words(model: str, base_url: str | None) -> str:
    """The model a question goes to and the base URL it is sent to, for the
    status row's price while the ask field has focus (`ask_price`)."""
    base = (base_url or "").removeprefix("https://").removeprefix("http://").rstrip("/")
    return f"{model} ({base})" if base else model


# --- trimming: the widget's geometry, never the text's ---------------------------------
#
# A line that does not fit its row ends in an ellipsis; the full text is the
# peek's, shown under the body whenever the highlighted line was trimmed. The
# helpers here take a painted `Text` and give one back: `paint` and every pure
# line function are untouched, so `paint(line).plain == line` still holds.

ELLIPSIS = "…"


def trimmed(text: Text, width: int) -> Text:
    """`text` cut to `width` cells with an ellipsis; the same object when it
    fits, so an untrimmed line is never copied."""
    if width <= 0:
        return Text("")
    if text.cell_len <= width:
        return text
    out = text.copy()
    out.truncate(width, overflow="ellipsis")
    return out


def clamp(text: Text, width: int, lines: int = 2) -> Text:
    """`text` wrapped to `width` and kept to `lines` visual lines, the last one
    ending in an ellipsis when something was cut; the same object when it fits."""
    if width <= 0 or lines <= 0:
        return Text("")
    console = Console(width=width, file=io.StringIO(), force_terminal=False, legacy_windows=False)
    wrapped = text.wrap(console, width)
    if len(wrapped) <= lines:
        return text
    kept = list(wrapped[:lines])
    last = kept[-1].copy()
    last.rstrip()
    last.truncate(width - 1)
    last.append(ELLIPSIS)
    kept[-1] = last
    return Text("\n").join(kept)


# --- the app ------------------------------------------------------------------------

SAMT_THEME = Theme(
    name="samt",
    primary=PRIMARY,
    secondary=SECONDARY,
    accent=BRIGHT,
    foreground=PRIMARY,
    background="ansi_default",
    surface="ansi_default",
    panel="ansi_default",
    boost="ansi_default",
    warning=PRIMARY,
    error=PRIMARY,
    success=BRIGHT,
    dark=True,
    ansi=True,
    variables={
        # Every variable Textual's ANSI colour system would otherwise fill
        # with a terminal colour of its own (magenta cursors, blue scrollbars)
        # is pinned to a tone or to the terminal's default.
        "ansi-background": "ansi_default",
        "ansi-foreground": PRIMARY,
        "text": PRIMARY,
        "text-muted": SECONDARY,
        "text-disabled": SECONDARY,
        "border": SECONDARY,
        "border-blurred": SECONDARY,
        "block-cursor-foreground": BRIGHT,
        "block-cursor-background": SECONDARY,
        "block-cursor-text-style": "bold",
        "block-cursor-blurred-foreground": PRIMARY,
        "block-cursor-blurred-background": "ansi_default",
        "block-cursor-blurred-text-style": "none",
        "block-hover-background": "ansi_default",
        # The field's cursor: the cell's character in the bright tone, bold
        # and underlined, over the terminal's own background, blinking while
        # the field has focus — never a bright block; that block is
        # CONTRADICTED's.
        "input-cursor-background": "ansi_default",
        "input-cursor-foreground": BRIGHT,
        "input-cursor-text-style": "bold underline",
        "input-selection-background": SECONDARY,
        "input-selection-foreground": BRIGHT,
        "screen-selection-background": SECONDARY,
        "screen-selection-foreground": BRIGHT,
        # The thumb in the secondary tone in every state (item 17 of
        # the plan): a mouse resting over a bar
        # turned it to the primary tone, a bright block mid-screen.
        "scrollbar": SECONDARY,
        "scrollbar-hover": SECONDARY,
        "scrollbar-active": SECONDARY,
        "scrollbar-background": "ansi_default",
        "scrollbar-background-hover": "ansi_default",
        "scrollbar-background-active": "ansi_default",
        "scrollbar-corner-color": "ansi_default",
        "link-color": PRIMARY,
        "link-color-hover": BRIGHT,
        "link-background-hover": SECONDARY,
        "footer-key-foreground": BRIGHT,
    },
)
"""The window's theme: the three tones over the terminal's own background.
`ansi=True` keeps `ansi_default` as the terminal's default instead of a
theme's guess at it, and every derived variable a widget could paint with is
named here so that no colour but the palette's can reach the screen."""

SHORT_ROWS = 30
"""Under this many rows the overview is its compact form: one glyph strip
instead of a line per phase, so the body keeps at least half the screen."""


COMMAND_KEYS: tuple[str, ...] = ("C", "L", "T", "D", "S", "exclamation_mark", "Q")
"""The keys that are commands everywhere: Shift + a letter, and `!`. Textual
drops from the binding chain every key a focused `Input` would consume — any
printable character, priority or not — so the ask field has to decline these
itself (`AskField.check_consume_key`) for them to mean the same thing with the
field focused. A test pins that these, and Tab, are exactly the priority
bindings. The pane keys (`PANES`) are not among them: in the field they type
their letter, so a question can start with "How" or "Phase". Nor is `R`,
the check's key before `shift+c`: in the field it types, and outside it
only says where the check went."""


class SideItem(ListItem):
    """One item of the sidebar: the pane's name and its key at full width, the
    key alone on the rail -- both drawn, the width's class shows one. The
    pane that is open carries `-open`; the highlight is the list's own."""

    def __init__(self, pane: str, name: str, key: str) -> None:
        self.pane = pane
        self.full = None
        self._words = (name, key)
        self._waiting = False
        super().__init__(
            Static(f" {name:<10}{key}", classes="name", markup=False),
            Static(key, classes="letter", markup=False),
            id=f"side-{pane}",
        )

    def waiting(self, waiting: bool) -> None:
        """A dot beside the item while a command in its pane waits for an
        answer, on the full sidebar and on the rail alike."""
        if waiting == self._waiting:
            return
        self._waiting = waiting
        name, key = self._words
        dot = "•" if waiting else ""
        self.query_one(".name", Static).update(f" {name:<10}{key}{dot}")
        self.query_one(".letter", Static).update(f"{key}{dot}")


class Sidebar(ListView):
    """The sidebar: ↑↓ move its highlight and open the highlighted pane, focus
    staying here so nothing in the pane moves (decided 2026-11-04, replacing
    2026-10-29's "the highlight moving does not change the pane"); → or
    Enter moves focus into the pane."""

    BINDINGS = [Binding("right", "app.into_pane", "Into the pane", show=False)]


class TabRow(Static, can_focus=True):
    """A pane's title line and its tabs (`tab_row`): with focus, ←→ move
    between the tabs of its pane."""

    BINDINGS = [
        Binding("left", "step(-1)", "Previous tab", show=False),
        Binding("right", "step(1)", "Next tab", show=False),
    ]

    def __init__(self, pane: str = "phases", **kwargs) -> None:
        self.pane = pane
        super().__init__(**kwargs)

    def action_step(self, step: int) -> None:
        """←→ between the tabs; ← on the first tab hands focus to the sidebar,
        as ← does wherever it does nothing else (item 2)."""
        if step < 0 and self.app.session.tab_of(self.pane) == tab_ids(self.pane)[0]:  # type: ignore[attr-defined]
            self.app.action_to_menu()  # type: ignore[attr-defined]
            return
        self.app.action_step_tab(step, self.pane)

    def on_focus(self) -> None:
        self.app.call_later(self.app._render_titles)

    def on_blur(self) -> None:
        self.app.call_later(self.app._render_titles)


class RunItem(ListItem):
    """One run of the Runs tab: its row of `samt history`'s table, cut to the
    pane with the whole row in the peek. Enter opens it to its report, as
    recorded."""

    def __init__(self, index: int, row: str, full: Text | None) -> None:
        self.index = index
        self.full = full
        super().__init__(Static(paint(row), classes="run"))


class ThinBar(ScrollBarRender):
    """A vertical scrollbar drawn as a thin line (item 17 of
    the plan): the thumb `│` in the bar's colour --
    the secondary tone in every state -- the track blank, where Textual's
    draws a solid one-column block, which read as a bright bar mid-screen
    where a scroll region ends there. Clicking above or below the thumb
    scrolls and dragging it grabs, as on Textual's own. A horizontal bar is
    Textual's: the window draws none."""

    @classmethod
    def render_bar(
        cls,
        size: int = 25,
        virtual_size: float = 50,
        window_size: float = 20,
        position: float = 0,
        thickness: int = 1,
        vertical: bool = True,
        back_color: RichColor = RichColor.parse("#555555"),
        bar_color: RichColor = RichColor.parse("bright_magenta"),
    ) -> Segments:
        if not vertical:
            return super().render_bar(size, virtual_size, window_size, position, thickness, vertical, back_color, bar_color)
        blank = " " * thickness
        if not (window_size and size and virtual_size and size != virtual_size):
            return Segments([Segment(blank, RichStyle(bgcolor=back_color))] * int(size), new_lines=True)
        thumb = max(1, min(int(size), round(window_size * size / virtual_size)))
        travel = virtual_size - window_size
        start = round((size - thumb) * position / travel) if travel > 0 else 0
        start = max(0, min(int(size) - thumb, start))
        above = Segment(blank, RichStyle(bgcolor=back_color, meta={"@mouse.down": "scroll_up"}))
        below = Segment(blank, RichStyle(bgcolor=back_color, meta={"@mouse.down": "scroll_down"}))
        line = Segment("│" * thickness, RichStyle(color=bar_color, bgcolor=back_color, meta={"@mouse.down": "grab"}))
        segments = [above] * start + [line] * thumb + [below] * (int(size) - start - thumb)
        return Segments(segments, new_lines=True)


class Scroller(VerticalScroll):
    """A tab's lines that scroll. On the Runs tab, with a run opened to its
    report, Enter brings the table back."""

    BINDINGS = [Binding("enter", "app.close_run", "Back to the runs", show=False)]


class TextAbove(VerticalScroll):
    """A pane's lines above its rows, which scroll (item 7 of
    the plan): ↓ at their end goes down to the rows,
    as ↑ on the rows' first comes back up (`PaneRows`)."""

    rows = ""
    """The rows beneath, by id."""

    def action_scroll_down(self) -> None:
        below = self.app.query_one(self.rows) if self.rows else None
        if self.scroll_y >= self.max_scroll_y and below is not None and _displayed(below):
            below.focus()
            return
        super().action_scroll_down()


class AgentsScroll(TextAbove):
    """The Agents pane's lines that scroll -- the newest stored result, or what
    the agents are -- above the row Enter runs them on (`#agents-rows`)."""

    rows = "#agents-rows"


class NextScroll(TextAbove):
    """The Next pane's lines that scroll -- `samt next`'s store read back and
    what it could name now -- above the row Enter starts it on (`#next-rows`)."""

    rows = "#next-rows"


class SettingsScroll(TextAbove):
    """The lines of Settings' open tab, which scroll; on the Health tab, above
    the row Enter starts `samt doctor`'s probe on (`#health-rows`)."""

    rows = "#health-rows"


class PaneRows(ListView):
    """A pane's rows under its lines (item 7 of
    the plan) -- the Agents pane's, the Next pane's,
    the Health tab's -- with the highlight, as Settings' other tabs draw
    theirs: Enter starts the highlighted row's command. ↑ on the first row
    goes up into the lines above, which then scroll, as `_below_outline`
    goes up from the Report tab's rows."""

    def __init__(self, above: str, **kwargs) -> None:
        super().__init__(**kwargs)
        self.above = above

    def action_cursor_up(self) -> None:
        text = self.app.query_one(self.above)
        if not self.index and _displayed(text):
            text.focus()
            return
        super().action_cursor_up()


def _below_outline(app: App, *, up: bool, after: str) -> bool:
    """Focus the next shown part of the Report tab's column -- the outline,
    the observations, the run rows -- going `up` or down from `after`.
    False where there is none to go to."""
    order = [
        part
        for part in ("#lines", "#observations", "#check-notes", "#report-rows")
        if part == "#lines" or app.query_one(part).has_class("-shown")
    ]
    at = order.index(after) + (-1 if up else 1)
    if not 0 <= at < len(order):
        return False
    app.query_one(order[at]).focus()
    return True


class ObservationsScroll(VerticalScroll):
    """The investigator's observations under the outline, which scroll: ↑ at
    their top goes up into the outline, ↓ at their end down to what is under
    them -- the check's notes, the run rows."""

    part = "#observations"

    def action_scroll_up(self) -> None:
        if self.scroll_y > 0 or not _below_outline(self.app, up=True, after=self.part):
            super().action_scroll_up()

    def action_scroll_down(self) -> None:
        if self.scroll_y < self.max_scroll_y or not _below_outline(self.app, up=False, after=self.part):
            super().action_scroll_down()


class NotesScroll(ObservationsScroll):
    """The check's notes under the observations (item 12 of
    the plan), which scroll the same way."""

    part = "#check-notes"


class ReportRows(ListView):
    """The Report tab's run rows under the outline (`run_rows`): ↑ on the
    first goes back up -- to the observations when there are any, else into
    the outline -- as ↓ at their end comes down to them."""

    def action_cursor_up(self) -> None:
        if not self.index and _below_outline(self.app, up=True, after="#report-rows"):
            return
        super().action_cursor_up()


class AskField(Input):
    """The ask field: an `Input` that types every printable key but the
    command keys, which stay the app's whether it has focus or not, and whose
    cursor blinks from the first frame, focused or not, so the field reads as
    live without being discovered. Focus itself stays on the body at launch:
    an Input with focus takes Enter for itself and lets ↑↓ reach no outline,
    and those keys belong to the body. Textual draws an Input's cursor only
    with focus and pauses the blink on blur; both are undone here, and only
    here — nothing else on the screen blinks."""

    def check_consume_key(self, key: str, character: str | None) -> bool:
        if key in COMMAND_KEYS:
            return False
        return super().check_consume_key(key, character)

    async def _on_key(self, event: Key) -> None:
        """`/` opens this field; pressed in it while it is empty it types
        nothing (a trial of 2026-11-21: the cursor blinks focused or not, so a
        person pressed `/` to open a field already open and found "/" in the
        message). In a question already begun it types, as any key does."""
        if event.key == "slash" and not self.value:
            event.prevent_default()
            event.stop()
            return
        await super()._on_key(event)

    # `Input._on_mount` starts the blink timer paused without focus, and
    # `_pause_blink` — its blur hook — pauses it again. Textual dispatches a
    # subclass's handlers before the base class's, so the timer does not yet
    # exist in an `on_mount` here; the resume waits for the refresh instead,
    # and the pause hook is the one thing overridden for blur.

    def on_mount(self) -> None:
        self.call_after_refresh(self._keep_blinking)

    def _keep_blinking(self) -> None:
        if self.cursor_blink and self._blink_timer is not None:
            self._blink_timer.resume()

    def _pause_blink(self, visible: bool = False) -> None:
        """Blur pauses nothing: the cursor stays and the timer runs. Switching
        `cursor_blink` off still stops it, with the cursor shown."""
        if not self.cursor_blink:
            super()._pause_blink(True)
            return
        self._cursor_visible = True

    def render_line(self, y: int) -> Strip:
        """Textual's own line with focus; without it, the same line with the
        cursor drawn where it would be: on the placeholder's first cell, or
        on the draft's cursor position."""
        if y != 0 or self.has_focus:
            return super().render_line(y)
        console = self.app.console
        options = self.app.console_options
        width = self.scrollable_content_region.width
        cursor_style = self.get_component_rich_style("input--cursor")
        if not self.value:
            placeholder = Text(self.placeholder or " ", justify="left", end="")
            placeholder.stylize(self.get_component_rich_style("input--placeholder"))
            if self._cursor_visible:
                placeholder.stylize(cursor_style, 0, 1)
            strip = Strip(console.render(placeholder, options.update_width(width + 1)))
            return strip.apply_style(self.rich_style)
        result = self._value
        if self._cursor_visible:
            cursor = self.cursor_position
            if self.cursor_at_end:
                result.pad_right(1)
            result.stylize(cursor_style, cursor, cursor + 1)
        strip = Strip(list(console.render(result, options.update_width(self.content_width))))
        scroll_x, _ = self.scroll_offset
        strip = strip.crop(scroll_x, scroll_x + width + 1).extend_cell_length(width + 1)
        return strip.apply_style(self.rich_style)


# --- the conversation: a command's questions inside a pane ----------------------------


class Bridge:
    """A conversation's two sides. The worker thread runs a command's body with `talk()`;
    every line it prints and every question it asks cross to the app's loop
    through `call_from_thread`, in order, and the thread waits on its queue
    for the line typed in the pane's field -- or for end of input, which it
    raises as `screen.Cancelled`, an `EOFError`, as `input` raises one. When
    the window is gone there is nobody to answer: a question then is end of
    input too."""

    def __init__(self, app: "WatchApp", *, budget: bool = True) -> None:
        self._app = app
        self.budget = budget
        """False: a paid step asks even within the budget (`Talk.budget`)."""
        self._answers: queue.SimpleQueue[str | None] = queue.SimpleQueue()

    def talk(self) -> Talk:
        """The body's `Talk`: this bridge's three callables, a person at a
        terminal -- the window only exists at one -- and no line ever waiting
        unread: a field hands over one line at a time, and what the console
        holds is keys for the window."""
        return Talk(
            budget=self.budget,
            ask=self.ask,
            say=self.say,
            ask_secret=self.ask_secret,
            tty=True,
            waiting=lambda: False,
            progress=self.went,
            keep=self.keep,
            pick=self.pick,
            page=self.page,
            hint=self.hint,
            mark=self.mark,
            status=self.status,
            field=self.field,
            note=self.flash,
        )

    def pick(self, prompt: str, rows: tuple[str, ...], default: int, letters: tuple[str, ...] = ()) -> str:
        """A choice (`Talk.choose`): its rows drawn with the mark on
        `default`, ↑↓ moving it; Enter answers the row marked -- by its
        letter where the rows have letters, else by its number -- and a
        letter pressed, or a number typed, answers itself."""
        try:
            self._app.call_from_thread(self._app._asked, prompt, False, rows, default, letters)
        except RuntimeError:
            raise Cancelled from None
        answer = self._answers.get()
        if answer is None:
            raise Cancelled
        return answer

    def page(self) -> None:
        """A new screen begins (`Talk.page`)."""
        self._app.call_from_thread(self._app._paged)

    def hint(self, keys: str) -> None:
        """The keys of the screen just begun (`Talk.hint`)."""
        self._app.call_from_thread(self._app._hinted, keys)

    def mark(self, words: str) -> None:
        """Where the screen just begun stands (`Talk.mark`), for the header."""
        self._app.call_from_thread(self._app._marked, words)

    def status(self, words: str) -> None:
        """The screen's status row (`Talk.status`)."""
        self._app.call_from_thread(self._app._statused, words)

    def field(self, placeholder: str, value: str) -> None:
        """The next question's field (`Talk.field`)."""
        self._app.call_from_thread(self._app._fielded, placeholder, value)

    def flash(self, words: str) -> None:
        """Something just said, for the status row (`Talk.note`)."""
        self._app.call_from_thread(self._app._flashed, words)

    def say(self, *objects: object, sep: str | None = " ", end: str | None = "\n", file: object = None, flush: bool = False) -> None:
        """`print`'s signature: both streams reach the pane, in order."""
        text = (" " if sep is None else sep).join(str(each) for each in objects) + ("\n" if end is None else end)
        self._app.call_from_thread(self._app._said, text)

    def went(self, words: str) -> None:
        """Where the command is now (`Talk.went`), for the status line."""
        self._app.call_from_thread(self._app._went, words)

    def keep(self, plain: str, full: str) -> None:
        """What `--details` would have printed in place of what was just said
        (`Talk.keep`), after it, in order."""
        self._app.call_from_thread(self._app._kept, plain, full)

    def ask(self, prompt: str) -> str:
        """The line typed in the pane's field -- asked again, after
        `screen.SWITCH_LAYOUT`, while it is a y or n typed on another keyboard
        layout (`screen.in_latin`, the terminal's rule too). A `[y/N]` or
        `[Y/n]` that takes no words is a choice (`screen.a_choice`): rows
        `Yes` and `No`, the mark on the one Enter is, a letter answering at
        one press; its answer is that letter, as if typed. A letter in
        another script answers nothing there and is said on the status line
        (`WatchApp.on_event`), so the body never meets one."""
        # The whole prompt: the draft's review says it takes words on its
        # first line and ends in `[y/N]` on its second.
        if a_choice(prompt):
            default = 0 if prompt.rstrip().endswith(YES_NO[1]) else 1
            return self.pick(prompt, CHOICE_ROWS, default, CHOICE_LETTERS)
        return in_latin(lambda question: self._wait(question, secret=False), self.say, prompt)

    def ask_secret(self, prompt: str) -> str:
        return self._wait(prompt, secret=True)

    def _wait(self, prompt: str, *, secret: bool) -> str:
        try:
            self._app.call_from_thread(self._app._asked, prompt, secret)
        except RuntimeError:
            raise Cancelled from None
        answer = self._answers.get()
        if answer is None:
            raise Cancelled
        return answer

    def answer(self, line: str | None) -> None:
        """From the app's loop: the line typed, or None for end of input."""
        self._answers.put(line)


class AnswerField(Input):
    """A command's answer field, under its question: every key types in it but
    Enter, which hands the line to the command, and Escape, which is end of
    input -- never a yes, even where Enter alone is. Its cursor stays still:
    the ask field's is the one thing on screen that blinks."""

    BINDINGS = [
        Binding("escape", "app.end_input", "No answer", show=False),
        Binding("pageup", "app.read_back(-1)", "Read back", show=False),
        Binding("pagedown", "app.read_back(1)", "Read on", show=False),
        # At a choice (the guide's rows): the mark moves; elsewhere nothing.
        Binding("up", "app.choice_step(-1)", "Up", show=False),
        Binding("down", "app.choice_step(1)", "Down", show=False),
    ]

    asked_at: float = 0.0
    """When the question this field answers was put on screen, on the clock
    Textual stamps a key event with (`key_clock`), set by `WatchApp._asked`."""

    def on_mount(self) -> None:
        self.cursor_blink = False

    async def _on_key(self, event: Key) -> None:
        """Enter answers -- but not one typed before the question's first
        `QUESTION_SETTLE` seconds on screen were over: an Enter typed before
        the question was drawn is not an answer to it (screens rule 9's
        principle: an answer belongs to a question on screen). Found
        2026-11-04: the second Enter of the draft's review answered the
        note's question that followed it. Judged by when the key was typed
        (`event.time`), so a busy machine handling it late changes nothing;
        stopped here, it never reaches the field's binding."""
        if event.key == "enter" and event.time - self.asked_at < QUESTION_SETTLE:
            event.prevent_default()
            event.stop()
            return
        if self._choosing() and event.is_printable:
            # At a choice nothing is typed: its letters answer it
            # (`WatchApp.on_event`), ↑↓ and Enter take a row, and any other
            # key types nothing.
            event.prevent_default()
            event.stop()
            return
        await super()._on_key(event)

    def _lettered(self) -> bool:
        waiting = getattr(self.app, "session", None) and self.app.session.waiting  # type: ignore[attr-defined]
        return bool(waiting and waiting.letters)

    def _choosing(self) -> bool:
        waiting = getattr(self.app, "session", None) and self.app.session.waiting  # type: ignore[attr-defined]
        return bool(waiting and waiting.choices)

    def render_line(self, y: int) -> Strip:
        """At a choice the field holds focus and nothing else: it draws no
        cursor under the list (the walkthrough of 2026-11-13), only blank."""
        if self._choosing():
            return Strip.blank(self.size.width, self.rich_style)
        return super().render_line(y)

    def check_consume_key(self, key: str, character: str | None) -> bool:
        """At a choice with letters the field types nothing, so the command
        keys reach the window -- which refuses them while the question
        waits, but for `shift+q`, which asks first, as `ctrl+q` does."""
        if key in COMMAND_KEYS and self._choosing():
            return False
        return super().check_consume_key(key, character)

    def _on_paste(self, event: Paste) -> None:
        """A paragraph pasted arrives whole (screens rule 9): the field holds
        one line and `Input` would keep the first, so its lines are joined
        with `screen.PASTE_BREAK`, which the answer gives back as line breaks
        (`WatchApp.on_input_submitted`): a pasted issue keeps its paragraphs
        and its code's lines and indents (a trial of 2026-11-21; until then
        the lines were joined with a space). Never split into answers, as a
        terminal's buffer would split them: a line of a paste must not answer
        a question not yet on screen. A key is not a paragraph, and keeps
        `Input`'s rule."""
        if not self.password:
            lines = [line.rstrip() for line in event.text.replace(PASTE_BREAK, " ").splitlines()]
            while lines and not lines[0].strip():
                lines.pop(0)
            while lines and not lines[-1].strip():
                lines.pop()
            event.text = PASTE_BREAK.join(lines)


class HiddenField(AnswerField):
    """The answer field for a key (`Talk.ask_secret`): it draws no character of
    what is typed, not even how many -- as `getpass` shows nothing -- only the
    cursor where the first would be. The value is handed to the command and
    cleared at Enter; nothing keeps it."""

    def __init__(self, **kwargs) -> None:
        # `password` keeps Textual's word-wise moves from reading the value.
        super().__init__(password=True, **kwargs)

    def render_line(self, y: int) -> Strip:
        width = self.scrollable_content_region.width
        if y != 0:
            return Strip.blank(self.size.width, self.rich_style)
        cell = Text(" ", end="")
        if self.has_focus and self._cursor_visible:
            cell.stylize(self.get_component_rich_style("input--cursor"), 0, 1)
        strip = Strip(self.app.console.render(cell, self.app.console_options.update_width(width + 1)))
        return strip.extend_cell_length(width + 1).apply_style(self.rich_style)


class QuitField(Input):
    """The answer to `QUIT_ASK`: a typed y quits and stops the conversation;
    anything else, Enter alone or Escape keeps both."""

    BINDINGS = [Binding("escape", "app.keep_window", "Keep", show=False)]

    def on_mount(self) -> None:
        self.cursor_blink = False


class Transcript(VerticalScroll):
    """What a conversation printed, which scrolls. Once it has ended with
    lines kept beneath its count lines (`Talked.folds`, the window's
    `--details`), ↑↓ go from one count line to the next -- and scroll on
    past the first and the last -- and Enter opens what is kept beneath the
    one marked, or closes it (step 16 of the plan)."""

    BINDINGS = [Binding("enter", "app.open_count", "Open what --details adds", show=False)]

    pending: tuple[Region, bool] | None = None
    """The count line to bring into view, with what opened beneath it, and
    whether to put it at the top: kept until the lines are laid out at
    their new length, which a fold opened at the end needs first."""

    def scroll_pending(self) -> None:
        if self.pending is None:
            return
        region, top = self.pending
        if region.bottom > self.virtual_size.height:
            return  # not laid out yet: the resize that follows brings it here
        self.pending = None
        self.scroll_to_region(region, animate=False, top=top, immediate=True)

    def on_resize(self, event: Resize) -> None:
        self.scroll_pending()

    def action_scroll_up(self) -> None:
        # Never animated: a scroll still moving would carry the view away
        # from a count line opened while it moves.
        if not self.app._step_count(self, -1):  # type: ignore[attr-defined]
            self.scroll_up(animate=False)

    def action_scroll_down(self) -> None:
        if not self.app._step_count(self, 1):  # type: ignore[attr-defined]
            self.scroll_down(animate=False)


class Conversation(Vertical):
    """A command's conversation in its pane: what it printed, scrolling, then
    its question's line pinned beneath -- the prompt, and the answer field
    beside it, or the hidden field for a key -- so the question is always on
    screen. Shown while the pane holds a conversation (`Session.talks`)."""

    drawn: tuple[object, ...] | None = None
    """What the transcript last drew: the window redraws on any change, and
    only new lines may move a person reading back."""

    folded: tuple[object, ...] | None = None
    """Its count lines as last drawn, open or not, and the one marked: a
    change there moves the view to that line, never to the end."""

    def compose(self) -> ComposeResult:
        with Transcript(classes="said"):
            yield Static(classes="transcript", markup=False)
        with Horizontal(classes="question"):
            yield Static(classes="prompt", markup=False)
            yield AnswerField(classes="answer")
            yield HiddenField(classes="hidden")

    def field(self, secret: bool) -> AnswerField:
        """The field the question waiting is answered in."""
        return self.query_one(".hidden" if secret else ".answer", AnswerField)


class Outline(Tree):
    """A `Tree` whose labels are trimmed to their row with an ellipsis: the
    report body behind `#lines` and the file tree behind `shift+t`. The full text
    of a trimmed label is the peek's (`WatchApp.on_tree_node_highlighted`)."""

    def room(self, node: TreeNode) -> int:
        """The cells a node's label may use: the row minus the guides."""
        depth = 0
        current = node
        while current.parent is not None:
            depth += 1
            current = current.parent
        levels = depth if self.show_root else depth - 1
        return self.scrollable_content_region.width - max(0, levels) * self.guide_depth - 1

    def render_label(self, node: TreeNode, base_style: Style, style: Style) -> Text:
        text = super().render_label(node, base_style, style)
        room = self.room(node)
        return trimmed(text, room) if room > 0 else text

    def is_trimmed(self, node: TreeNode) -> bool:
        return node.label.cell_len > self.room(node)


class ReportOutline(Outline):
    """The report body behind `#lines`: ↓ on its last line moves down to what
    is under it -- the observations, then the run rows -- when shown. Enter
    on a claim's verdict line whose sentence is the model's, not code's
    words, opens that sentence beneath it, or closes it: what `--details`
    adds to the report (step 16 of the plan); on every
    other line Enter folds and unfolds, as before."""

    def action_cursor_down(self) -> None:
        if self.cursor_line >= self.last_line and _below_outline(self.app, up=False, after="#lines"):
            return
        super().action_cursor_down()

    def action_select_cursor(self) -> None:
        node = self.cursor_node
        if node is not None and self.app._toggle_wrote(node.data):  # type: ignore[attr-defined]
            return
        super().action_select_cursor()


class RowItem(ListItem):
    """One row of a two-sided view: the left side beside the right in a 2:1
    grid — the right never wider than a third — and a thin rule under it. The
    Done line on the left is trimmed to one visual line; when it was, `full`
    holds it whole for the peek. A row an open fold lists is `nested`, and
    sits indented under the fold's line."""

    def __init__(self, row: Row, width: int, nested: bool = False) -> None:
        renderable, self.full = row_renderable(row, width - (2 if nested else 0))
        super().__init__(Static(renderable), classes="-nested" if nested else None)


class FoldItem(ListItem):
    """`▸ 14 more unexamined lines`: a run of Done lines behind one line
    (`views.Fold`); Enter unfolds it into the items after it. A rule under it
    among two-sided rows, which carry rules; none among entries, which do not."""

    def __init__(self, fold: Fold, open: bool, rule: bool = True) -> None:
        self.fold = fold
        self.open = open
        self.full = None
        label = Text(fold.label(open), style=SECONDARY)
        super().__init__(Static(Group(label, RichRule(style=SECONDARY)) if rule else label))


class HeadingItem(ListItem):
    """A section of the state screen after a run: its word and its count
    (`views.Heading`). Enter does nothing on it."""

    def __init__(self, heading: Heading) -> None:
        self.heading = heading
        self.full = None
        super().__init__(Static(label_text(heading.line())))


class EntryItem(ListItem):
    """One Done line of the state screen after a run (`views.Entry`): the
    status cell, the glyph and the line trimmed to the row — `full` holds it
    whole for the peek when it was — and, open, the paths it names and one
    short line per claim beneath, indented past the cell. One row, no rule."""

    def __init__(self, entry: Entry, width: int) -> None:
        self.entry = entry
        head = label_text(entry.head())
        short = trimmed(head, width - (2 if entry.nested else 0))
        self.full = head if short is not head else None
        lines = [short]
        if entry.open:
            for line in entry.body():
                beneath = Text(" " * (STATUS_WIDTH + 2))
                beneath.append_text(label_text(line))
                lines.append(beneath)
        super().__init__(
            Static(Text("\n").join(lines)), classes="-nested" if entry.nested else None
        )


def row_renderable(row: Row, width: int) -> tuple[RenderableType, Text | None]:
    """A row as Rich: the grid and its rule, and the left side's first line in
    full when the clamp cut it."""
    left, right = row
    left_width = max(12, (width * 2) // 3 - 2)
    left_texts = [label_text(line) for line in left]
    full: Text | None = None
    if left_texts:
        first = left_texts[0]
        short = trimmed(first, left_width)
        if short is not first:
            full = first
            left_texts[0] = short
    table = Table.grid(expand=True, padding=(0, 2, 0, 0))
    table.add_column(ratio=2)
    table.add_column(ratio=1)
    table.add_row(
        Text("\n").join(left_texts),
        Text("\n").join(label_text(line) for line in right),
    )
    return Group(table, RichRule(style=SECONDARY)), full


# --- Home: `views.home`'s rows as widgets ------------------------------------------


def status_renderable(words: list[str], status: list[tuple[str, tuple[str, ...]]]) -> RenderableType:
    """Home's top: the words a folder with no goal gets, or the status rows
    as a grid -- each label, then its lines, a long one wrapped under itself."""
    parts: list[RenderableType] = [Text(line) for line in words]
    if status:
        table = Table.grid(expand=True, padding=(0, 2, 0, 0))
        table.add_column(style=SECONDARY, no_wrap=True)
        table.add_column(ratio=1)
        for label, lines in status:
            table.add_row(Text(label), Text("\n").join(Text(line) for line in lines))
        parts.append(table)
    return Padding(Group(*parts), (0, 0, 0, 2))


class TitleItem(ListItem):
    """A heading among Home's rows (`views.Title`): disabled, so ↑↓ pass over
    it and Enter never lands on it."""

    def __init__(self, title: Title) -> None:
        self.heading = title
        self.full = None
        style = f"bold {BRIGHT}" if title.level == 0 else BRIGHT
        super().__init__(Static(Text(title.line(), style=style)), disabled=True, classes=f"-level{title.level}")


class TodoItem(ListItem):
    """One row a list's Enter acts on (`views.Todo`): Home's, and every pane's
    and tab's rows, in one form -- its number in a column as wide as its
    group's widest, so the words line up, and, under the highlighted row
    alone, one line in the bright tone saying what Enter does there
    (`Todo.press`: `Press Enter to run them.`), where the eye is; nothing on
    the right (the plan, item 3: at 80 columns the key on
    the far right was not seen). Enter opens the pane or tab the row names,
    or starts the command it names, when it names one. An agent's finding is
    in the secondary tone, as on the Agents pane: an opinion, never a verdict."""

    def __init__(self, todo: Todo, indent: int, number_width: int, opinion: bool) -> None:
        self.todo = todo
        self.full = None
        self._shape = (indent, number_width, opinion)
        self._words = Static(self._drawn(False))
        super().__init__(self._words)

    def _drawn(self, bright: bool) -> Padding:
        todo = self.todo
        indent, number_width, opinion = self._shape
        table = Table.grid(expand=True, padding=(0, 2, 0, 0))
        cells: list[Text] = []
        if number_width:
            table.add_column(width=number_width, no_wrap=True)
            cells.append(Text(todo.number, style=f"bold {BRIGHT}" if not opinion else PRIMARY))
        table.add_column(ratio=1)
        tone = SECONDARY if opinion else PRIMARY
        lines = [Text(todo.words, style=tone), *(Text(line, style=tone) for line in todo.more)]
        press = todo.press()
        if bright and press:
            lines.append(Text(press, style=BRIGHT))
        cells.append(Text("\n").join(lines))
        table.add_row(*cells)
        return Padding(table, (0, 0, 0, indent))

    def show(self, highlighted: bool) -> None:
        """Drawn again with its line under it, or without: on the list's
        `Highlighted` message (`WatchApp.on_list_view_highlighted`), which a
        list built with its index set posts too -- the item's own reactive
        does not reach a row highlighted before it was mounted."""
        if self.todo.press() and highlighted != self._lit:
            self._lit = highlighted
            self._words.update(self._drawn(highlighted))

    _lit = False


class AgentItem(ListItem):
    """One coding agent on the Hooks tab's install list (`views.agent_lines`):
    its box, its title, and whether it is found here. Space ticks it."""

    def __init__(self, agent: str, line: str) -> None:
        self.agent = agent
        super().__init__(Static(Padding(Text(line, style=PRIMARY), (0, 0, 0, 2))))

    def show(self, line: str) -> None:
        self.query_one(Static).update(Padding(Text(line, style=PRIMARY), (0, 0, 0, 2)))


class AgentList(ListView):
    """The install's first step: which coding agents get a stop hook. Space
    ticks one, Enter goes on to the files it would write, Escape closes the
    list with nothing written."""

    BINDINGS = [
        Binding("space", "app.tick", "Tick", show=False),
        Binding("escape", "app.unchoose", "Back", show=False),
    ]


def home_items(items: Iterable[Title | Todo]) -> list[ListItem]:
    """Home's rows as list items: a title, then its rows indented under it,
    each group's columns sized to the group."""
    built: list[ListItem] = []
    group: list[Todo] = []
    level = 0
    under = ""

    def flush() -> None:
        number = max((len(todo.number) for todo in group), default=0)
        for todo in group:
            built.append(TodoItem(todo, 2 * (level + 1), number, opinion=under == FROM_THE_AGENTS))
        group.clear()

    for item in items:
        if isinstance(item, Title):
            flush()
            level, under = item.level, item.words
            built.append(TitleItem(item))
        else:
            group.append(item)
    flush()
    return built


# --- ctrl keys on any keyboard layout ---------------------------------------------

def layout_letter(char: str) -> str | None:
    """The Latin letter on the key that types `char` in a keyboard layout
    installed here (`c` for `ؤ`, the C key on the Arabic layout): the
    layout in use first, then every other one. Windows alone (`VkKeyScanExW`
    gives the key's virtual code, which is the English layout's letter on
    every layout); None elsewhere, for a character no layout types without
    ctrl or alt, and for one on a key that is not a letter."""
    if os.name != "nt" or len(char) != 1:
        return None
    try:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.WinDLL("user32")
        user32.VkKeyScanExW.argtypes = [wintypes.WCHAR, wintypes.HKL]
        user32.VkKeyScanExW.restype = ctypes.c_short
        user32.GetKeyboardLayout.restype = wintypes.HKL
        user32.GetKeyboardLayoutList.argtypes = [ctypes.c_int, ctypes.POINTER(wintypes.HKL)]
        user32.GetForegroundWindow.restype = wintypes.HWND
        user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.c_void_p]
        thread = user32.GetWindowThreadProcessId(user32.GetForegroundWindow(), None)
        count = user32.GetKeyboardLayoutList(0, None)
        installed = (wintypes.HKL * count)()
        user32.GetKeyboardLayoutList(count, installed)
        for layout in (user32.GetKeyboardLayout(thread), *installed):
            found = user32.VkKeyScanExW(char, layout)
            if found == -1:
                continue
            virtual_key, shift_state = found & 0xFF, (found >> 8) & 0xFF
            # 2 is ctrl and 4 alt: a character typed with AltGr is not a letter key's.
            if 0x41 <= virtual_key <= 0x5A and not shift_state & 0x06:
                return chr(virtual_key + 0x20)
    except (OSError, AttributeError, ValueError):
        return None
    return None


def latin_ctrl(key: str, letter_of: Callable[[str], str | None] | None = None) -> str:
    """A key event's name with a ctrl+letter of another script named by the
    Latin letter on the same key (`ctrl+ؤ` is `ctrl+c` on the Arabic
    layout); every other name as it came -- a letter typed without ctrl
    included, so a field still types Arabic.

    Found by the user on 2026-11-15, logged in the window itself: Textual asks
    the terminal for the kitty keyboard protocol, and Windows Terminal 1.25
    answers ctrl+C on the Arabic layout with `ESC[1572;5u`, the Arabic letter
    on that key, which Textual names `ctrl+ؤ`; the same key on English is
    `ESC[99;5u`, `ctrl+c`. So no `ctrl+c` binding matched -- samt's, or
    Textual's own copy of a mouse selection."""
    *modifiers, name = key.split("+")
    if "ctrl" not in modifiers or len(name) != 1 or name.isascii():
        return key
    letter = (letter_of or layout_letter)(name)
    return key if letter is None else "+".join([*modifiers, letter])


class WatchApp(App[None]):
    """The shell: widgets, keys, one worker at a time, and the debounce."""

    CSS = """
    Screen { color: #E3D9C9; background: ansi_default; }
    * { scrollbar-size-vertical: 1; }
    Rule { color: #8B7B63; margin: 0; height: 1; }
    #rule-overview { display: none; }
    #rule-overview.-shown { display: block; }

    #head { dock: top; height: auto; }
    #top { height: 1; }
    #header { width: 1fr; height: 1; padding: 0 1; text-wrap: nowrap; text-overflow: ellipsis; }
    #right { width: auto; max-width: 75%; height: 1; padding: 0 1; text-align: right;
             text-wrap: nowrap; text-overflow: ellipsis; }
    #alerts { height: auto; padding: 0 1; display: none;
              text-wrap: nowrap; text-overflow: ellipsis; }
    #alerts.-shown { display: block; }

    /* The sidebar: names and keys from WIDE_COLUMNS, a rail of letters
       from RAIL_COLUMNS, hidden under it until Tab opens it over the pane. */
    #frame { height: 1fr; }
    #side { width: 15; height: 1fr; border-right: solid #8B7B63; }
    Screen.-rail #side { width: 4; }
    Screen.-narrow #side { display: none; }
    Screen.-narrow #side.-open { display: block; overlay: screen; }
    #mark { width: 100%; height: auto; padding: 0 0 1 3; display: none; }
    Screen.-wide.-tall #mark { display: block; }
    #sidebar { height: 1fr; }
    SideItem .letter { display: none; }
    Screen.-rail SideItem .name { display: none; }
    Screen.-rail SideItem .letter { display: block; }
    SideItem.-open { color: #FBFAF7; text-style: bold; }

    #main { width: 1fr; height: 1fr; }
    #panes { height: 1fr; }
    .pane { height: 1fr; }
    .title { height: 1; padding: 0 1; text-wrap: nowrap; text-overflow: ellipsis; }
    .words { height: auto; padding: 0 1; }
    #agents { color: #8B7B63; }
    #overview { height: auto; padding: 0 1; display: none;
                text-wrap: nowrap; text-overflow: ellipsis; }
    #overview.-shown { display: block; }

    #body { height: 1fr; min-height: 1; }
    #body.-hidden { display: none; }
    #summary { height: auto; padding: 0 1; display: none;
               text-wrap: nowrap; text-overflow: ellipsis; }
    #summary.-shown { display: block; }
    #banner { height: auto; max-height: 40%; overflow-y: auto; padding: 0 1; display: none;
              text-wrap: nowrap; text-overflow: ellipsis; }
    #banner.-shown { display: block; }
    #lines { height: 1fr; padding: 0 1; overflow-x: hidden; scrollbar-size-horizontal: 0; }
    /* Under the outline: the investigator's observations, a section of
       their own in the tone of every opinion, then the two run rows. */
    #observations { height: auto; max-height: 40%; padding: 0 1; display: none; color: #8B7B63; }
    #observations.-shown { display: block; }
    #observations-text { height: auto; }
    /* The check's notes (item 12): what it said beside its report, apart
       from every verdict, above the run rows. */
    #check-notes { height: auto; max-height: 30%; padding: 0 1; display: none; color: #8B7B63; }
    #check-notes.-shown { display: block; }
    #check-notes-text { height: auto; }
    #report-rows { height: auto; display: none; }
    #report-rows.-shown { display: block; }

    #treeview { height: 1fr; min-height: 1; padding: 0 1; }
    #legend { height: auto; color: #8B7B63; }
    #tree { height: 1fr; padding: 0; overflow-x: hidden; scrollbar-size-horizontal: 0; }
    Tree > .tree--guides, Tree > .tree--guides-hover, Tree > .tree--guides-selected,
    Tree:focus > .tree--guides, Tree:focus > .tree--guides-hover,
    Tree:focus > .tree--guides-selected { color: #8B7B63; }
    Tree:focus { background-tint: transparent; }

    #derived { display: none; height: 1fr; min-height: 1; padding: 0 1; }
    #derived.-shown { display: block; }
    #viewscroll { height: 1fr; }
    #derived.-rows #viewscroll { height: auto; max-height: 40%; }
    #view { height: auto; }
    #derived.-rows #view { }
    #rows { display: none; height: 1fr; }
    #derived.-rows #rows { display: block; }
    #sealed { display: none; height: 1fr; min-height: 1; }
    #sealed.-shown { display: block; }
    #sealed-scroll { height: auto; max-height: 50%; padding: 0 1; }
    #sealed-text { height: auto; }
    #sealed-rows { height: 1fr; }
    ListView { background: ansi_default; overflow-x: hidden; scrollbar-size-horizontal: 0; }
    ListView:focus { background-tint: transparent; }
    ListItem { background: ansi_default; padding: 0; border-left: blank #8B7B63; }
    ListItem.-nested { margin-left: 2; }
    HeadingItem { margin-top: 1; }
    HeadingItem:first-child { margin-top: 0; }
    #todo { height: 1fr; }
    TitleItem.-level0 { margin-top: 1; }
    #runs-table { height: 1fr; padding: 0 1; }
    #runs-head { height: auto; text-wrap: nowrap; text-overflow: ellipsis; }
    #runs { height: auto; max-height: 60%; }
    RunItem .run { text-wrap: nowrap; text-overflow: ellipsis; }
    #runs-tail { height: auto; max-height: 40%; }
    #criterion-ask { height: auto; padding: 0 1; }
    #criterion { margin: 0 1; border: round #8B7B63; height: 3; }
    #criterion:focus { border: round #FBFAF7; }
    #history-scroll, #settings-scroll { height: 1fr; }
    /* Textual 8 marks the highlighted item `-highlight`; the `--highlight`
       written here before matched nothing, so the thick border never drew. */
    ListView > ListItem.-highlight { background: ansi_default; border-left: thick #8B7B63; }
    ListView:focus > ListItem.-highlight { background: ansi_default; border-left: thick #FBFAF7; }

    /* A command run in a pane: its lines above, its question pinned under them. */
    Conversation { height: auto; max-height: 60%; display: none; padding: 0 1;
                   border-top: solid #8B7B63; }
    Conversation.-shown { display: block; }
    Conversation.-whole { max-height: 100%; }
    #pane-home.-talking #home, #pane-home.-talking #todo { display: none; }
    Conversation .said { height: auto; max-height: 20; }  /* and `talk_rows` */
    Conversation .question { height: 1; display: none; dock: bottom; }
    Conversation .question.-shown { display: block; }
    Conversation .prompt { width: auto; height: 1; color: #FBFAF7; }
    AnswerField, QuitField { width: 1fr; border: none; height: 1; padding: 0; }
    AnswerField.-off { display: none; }
    #setup-rows { height: auto; display: none; }
    #setup-rows.-shown { display: block; }
    #agents-ask, #hooks-agents, #hooks-rows, #measure-rows { height: auto; display: none; }
    #agents-ask.-shown, #hooks-agents.-shown, #hooks-rows.-shown, #measure-rows.-shown { display: block; }
    /* A conversation on the Hooks tab has the pane: the list of files above
       its question is all on screen at 80 by 24; so has the probe's on the
       Health tab and the measure's on the Measure tab, its four items. */
    #pane-settings.-talking #settings-scroll, #pane-settings.-talking #hooks-rows,
    #pane-settings.-talking #measure-rows, #pane-settings.-talking #health-rows { display: none; }
    /* The rows Enter starts the Agents pane's, the Next pane's and the Health
       tab's command on: a list under the lines (item 7 of
       the plan), out of the way while it runs. */
    #agents-rows, #next-rows { height: auto; }
    #health-rows { height: auto; display: none; }
    #health-rows.-shown { display: block; }
    #pane-agents.-talking #agents-rows, #pane-next.-talking #next-rows { display: none; }
    /* And one on the Agents pane, always, with its title and its rule too:
       its four items are all on screen above its question at 80 by 24, and
       the command's own line heads the transcript in the title's place. */
    #agents-scroll { height: 1fr; }
    #pane-agents.-talking #agents-scroll, #pane-agents.-talking #title-agents { display: none; }
    #pane-agents.-talking #talk-agents { border-top: none; }
    /* Once it ended with the newest stored result its own, the run keeps the
       pane and the stored section is not drawn (it is the run's result,
       printed already), the row beneath it; when the stored result is
       another run's, both, the stored section only as tall as it is
       (item 8 of the plan). */
    #pane-agents.-ran #agents-scroll, #pane-agents.-ran #title-agents { display: none; }
    #pane-agents.-ran #talk-agents { border-top: none; }
    #pane-agents.-both #agents-scroll { height: auto; max-height: 40%; }
    /* The Next pane's the same way: its four items, and each instruction's
       text above its [a/e/d], are on screen above the question at 80 by 24. */
    #next-scroll { height: 1fr; }
    #pane-next.-talking #next-scroll, #pane-next.-talking #title-next { display: none; }
    #pane-next.-talking #talk-next { border-top: none; }
    /* And `samt check --deep` on the Report tab, with the tab row too: its
       four items, the observations' line and its question at 80 by 24; and
       `samt seal` on the Sealed tab the same way: a draft's four items, a
       test's sentences and code above its question. */
    #pane-phases.-talking #tabs, #pane-phases.-talking #overview,
    #pane-phases.-talking #rule-overview, #pane-phases.-talking #body,
    #pane-phases.-talking #sealed { display: none; }
    #pane-phases.-talking #talk-report { border-top: none; }
    /* The guide has the window: no sidebar, no chat, no ask row, no peek. */
    Screen.-guide #side, Screen.-guide #askrow, Screen.-guide #chat, Screen.-guide #peek { display: none; }
    #talk-guide { border-top: none; }
    /* And setup's conversation on the Setup tab has the pane (item 5b). */
    #pane-settings.-talking #setup-rows { display: none; }
    #quitrow { height: auto; padding: 0 1; display: none; }
    /* The quit question is a choice: its rows answer; the field
       only holds focus, so Enter and Escape reach it. */
    #quit { width: 1; border: none; padding: 0; height: 1; }
    #quitrow.-shown { display: block; }
    #quit-ask { width: auto; color: #FBFAF7; }

    #peek { height: auto; max-height: 3; padding: 0 1; display: none; }
    #peek.-shown { display: block; }

    #bottom { height: auto; }
    #chat { display: none; height: auto; max-height: 40vh; padding: 0 1; }
    #chat.-shown { display: block; }
    /* The bar (the plan, item 4): a rule, the status row,
       the ask row with no frame, the keys -- three rows under the rule. */
    #status { height: 1; padding: 0 1; text-wrap: nowrap; text-overflow: ellipsis; }
    #status.-off { display: none; }
    #askrow { height: 1; padding: 0 1; }
    #askrow.-off { display: none; }
    #prompt { width: 2; height: 1; color: #FBFAF7; }
    #ask { width: 1fr; border: none; height: 1; padding: 0; }
    Input:focus { background-tint: transparent; }
    Input > .input--placeholder, Input:ansi > .input--placeholder {
        color: #8B7B63; text-style: none; }
    Input:ansi > .input--cursor { background: ansi_default; color: #FBFAF7;
                                  text-style: bold underline; }
    /* One row, always (item 15 of the plan):
       `hints` keeps its parts in order of need and drops from the end what
       does not fit the width. */
    #hints { height: 1; padding: 0 1; color: #8B7B63; text-wrap: nowrap; text-overflow: ellipsis; }
    Screen.-narrow #hints { display: none; }
    /* A short window: the body is the product, so what repeats yields —
       the banner to its headline (the outline carries the claim, `!` the
       rest). */
    Screen.-short #banner { max-height: 1; }
    """
    VERTICAL_BREAKPOINTS = [(0, "-short"), (SHORT_ROWS, "-tall")]
    # One key scheme: every command is Shift + letter, and `priority=True`
    # checks it before the focused widget sees the key, so it means the same
    # thing whether the ask field has focus or not. The pane keys are not
    # priority: inside a field they type, so a question can start with any
    # letter; so is `R`, retired from the check when `shift+c` took it, which
    # outside the field only says so. `/` is not priority — inside the field it has to
    # type — and Escape leaves the field first (`action_back`). Tab is
    # priority so that, under `RAIL_COLUMNS`, it can open the hidden sidebar
    # before the screen moves focus (`action_menu`); otherwise it moves focus.
    # The `ctrl+` chords are priority and arrive on any keyboard layout
    # (decided 2026-11-04): `ctrl+q` quits from anywhere, a field included,
    # asked first as `shift+q` is; `ctrl+l` looks again; `ctrl+c` copies and
    # never offers to quit. ← is priority so it can hand focus to the sidebar
    # from any widget it does nothing on (`action_left`), and skips itself
    # where it does something: a field's cursor, a tab row, a line that
    # scrolls sideways.
    BINDINGS = [
        Binding("ctrl+q", "quit", "Quit", show=False, priority=True),
        Binding("ctrl+l", "look", "Look again", show=False, priority=True),
        Binding("ctrl+c", "copy", "Copy", show=False, priority=True),
        # Not priority: in a field `ctrl+a` is the field's own (home).
        Binding("ctrl+a", "copy_report", "Copy the report", show=False),
        Binding("left", "left", "Menu", show=False, priority=True),
        Binding("C", "check", "Check", priority=True),
        Binding("L", "look", "Look again", priority=True),
        Binding("R", "retired", "Retired", show=False),
        Binding("T", "tree", "Tree", priority=True),
        Binding("D", "distance", "Distance", priority=True),
        Binding("S", "state", "State", priority=True),
        Binding("exclamation_mark", "contradictions", "Contradictions", priority=True),
        Binding("slash", "ask", "Ask"),
        Binding("escape", "back", "Back", show=False),
        Binding("Q", "quit", "Quit", priority=True),
        Binding("tab", "menu", "Menu", show=False, priority=True),
        *(Binding(key, f"open('{pane}')", name, show=False) for pane, name, key in PANES),
        *(Binding(key.upper(), f"open('{pane}')", name, show=False) for pane, name, key in PANES),
    ]
    HORIZONTAL_BREAKPOINTS = [(0, "-narrow"), (RAIL_COLUMNS, "-rail"), (WIDE_COLUMNS, "-wide")]
    # Textual's own command palette is off: on `ctrl+p` it offered Theme,
    # which repaints outside `PALETTE`, and Screenshot, which writes a file
    # the window never writes. Off, `ctrl+p` binds to nothing.
    ENABLE_COMMAND_PALETTE = False

    def __init__(
        self,
        root: Path,
        *,
        run_tests: bool,
        timeout: float,
        run_at_launch: bool = False,
        notes: Iterable[str] = (),
        debounce: float = DEBOUNCE,
        full_run: Callable[..., Run] = full_run,
        recheck: Callable[..., Run] = recheck,
        ask: Callable[..., Turn] = chat_ask,
        pick: Callable[..., Pick] = chat_pick,
        record: Callable[..., tuple[str, ...]] = record,
        watcher_factory: Callable[[Path, Callable[[], None]], Watcher] = Watcher,
        consent: Consent = DEFAULT,
        candidates: Callable[..., tuple[Named, ...]] = next_candidates,
        read: Callable[..., object] = read_tab,
        health: Callable[[Path], tuple[str, ...]] = health_lines,
        typed_run_tests: bool = False,
        typed_timeout: float | None = None,
        env: tuple[tuple[str, ...], str | None] = ((), None),
        command: str = "samt watch",
        guide: bool = False,
    ) -> None:
        super().__init__()
        self._guide = guide
        """Open on the guide: the folder is not set up (`cli.watch` reads the
        trust file). Off by default, so a window built for a test opens on Home."""
        # Every scrollbar a thin line in the secondary tone (item 17): Textual's
        # hook for it is the class's, and this window is the one app samt runs.
        ScrollBar.renderer = ThinBar
        self._env = env
        """What the launch read of `ROOT/.env` set and what went wrong with
        it: the key line's provenance for `samt doctor`'s probe (`probe_run`),
        as `health` has it for the Health tab's offline read."""
        self.session = Session(
            root=Path(root),
            run_tests=run_tests,
            notes=tuple(notes),
            run_pending=run_at_launch,
            consent=consent,
            command=command,
        )
        self._timeout = timeout
        self._typed_run_tests = typed_run_tests
        self._typed_timeout = typed_timeout
        """`--run-tests` and `--timeout` as typed at launch: `run_tests` and
        `timeout` above are what they made with the answers then, and what a
        conversation's answers make with them later (`_follow_answers`)."""
        self._debounce_delay = debounce
        self._full_run = full_run
        self._recheck = recheck
        self._ask = ask
        self._pick = pick
        self._record = record
        self._candidates = candidates
        self._read = partial(read, health=health)
        """A tab of History or Settings read (`read_tab`); `health` is
        `cli.health_lines` bound to what the launch read of `.env` returned."""
        self._runs: Runs | None = None
        """The Runs tab's runs as last built into rows, so a render that changes none rebuilds none."""
        self._home: list[Title | Todo] | None = None
        """Home's rows as last built, so a render that changes none rebuilds none."""
        self._home_top = False  # a command on Home ended: its rows back on the Next step
        self._setup_rows: list[Todo] | None = None
        self._hooks_rows = False
        self._measure_rows = False
        """The Setup tab's rows as last built, likewise."""
        self._report_rows: list[Todo] | None = None
        """The Report tab's run rows as last built, likewise."""
        self._sealed_rows: list[Todo] | None = None
        """The Sealed tab's rows as last built, likewise."""
        self._pane_rows: dict[str, list[Todo]] = {}
        """The Agents, Next and Health rows as last built, by the list's id, likewise."""
        self._bridge: Bridge | None = None
        """The running conversation's bridge (`Bridge`); None when none runs."""
        self._talk_work: Callable[[], int] | None = None
        """The body the next `Tier.COMMAND` worker runs, set by `_converse`."""
        self._watcher = watcher_factory(Path(root), self._changed_from_thread)
        self._debounce: Timer | None = None
        self._built: Built | None = None
        """The file tree as last built, so a render that changes nothing rebuilds nothing."""
        self._outline: list[Node] | None = None
        """The report outline as last built, likewise."""
        self._wrote: set[tuple] = set()
        """The claims of the Report tab opened by Enter on their verdict line,
        showing the model's sentence beneath it as `--details` does; for the
        report they were opened on (`_wrote_for`), and no other."""
        self._wrote_for: object | None = None
        self._opened: set[OpenKey] = set()
        """What the reader opened on the state screen: a fold, by the index of
        the first Done line behind it, or a row, by its line's index."""
        self.model = resolve_model(root=root)
        """The model a question goes to — resolved once, after `cli.watch_app`
        applied the project's `.env`, so the frame names what the turn pays."""

    # -- layout --

    def compose(self) -> ComposeResult:
        # The top: the header line -- the wordmark and the project, the
        # phase-of-N, the runs and the times on the right -- the alerts under
        # it, and a rule. One docked container: widgets docked to the same
        # edge on their own would paint over each other instead of stacking.
        with Vertical(id="head"):
            with Horizontal(id="top"):
                yield Static(id="header")
                yield Static(id="right")
            yield Static(id="alerts")
            yield Rule(id="rule-top")
        with Horizontal(id="frame"):
            # The sidebar: the mark when there is room, then the seven panes.
            with Vertical(id="side"):
                yield Static(mark_text(), id="mark")
                yield Sidebar(*(SideItem(*pane) for pane in PANES), id="sidebar")
            with Vertical(id="main"):
                with ContentSwitcher(id="panes", initial="pane-home"):
                    # The guide (the plan, item 1): the
                    # first run on a folder not set up, before the seven panes,
                    # the whole window but the header and the hints.
                    with Vertical(id="pane-guide", classes="pane"):
                        yield Conversation(id="talk-guide")
                    with Vertical(id="pane-home", classes="pane"):
                        yield Static(classes="title", id="title-home")
                        # Where the project stands, then Start here and
                        # "Needs you": rows Enter opens.
                        yield Static(id="home", classes="words")
                        yield ListView(id="todo")
                        # A command started from a row: its lines, its question.
                        yield Conversation(id="talk-home")
                    with Vertical(id="pane-phases", classes="pane"):
                        yield TabRow(classes="title", id="tabs")
                        # The Report tab: the overview and its rule, then the
                        # report's own summary lines, the banner, the outline.
                        yield Static(id="overview")
                        yield Rule(id="rule-overview")
                        with Vertical(id="body"):
                            yield Static(id="summary")
                            yield Static(id="banner")
                            yield ReportOutline("", id="lines")
                            # Opinions apart from every verdict, then the rows
                            # that check: `shift+c`, and the investigator's.
                            with ObservationsScroll(id="observations"):
                                yield Static(id="observations-text")
                            # What the check said beside its report (item 12).
                            with NotesScroll(id="check-notes"):
                                yield Static(id="check-notes-text", markup=False)
                            yield ReportRows(id="report-rows")
                        # The derived tabs: the distance lines, or a header above rows.
                        with Vertical(id="derived"):
                            with VerticalScroll(id="viewscroll"):
                                yield Static(id="view")
                            yield ListView(id="rows")
                        # The Sealed tab: what a sealed test is and `samt seal
                        # --list`'s lines, then the rows that start `samt seal`.
                        with Vertical(id="sealed"):
                            with VerticalScroll(id="sealed-scroll"):
                                yield Static(id="sealed-text", markup=False)
                            yield ListView(id="sealed-rows")
                        # `samt check --deep` started from its row, or `samt seal`
                        # from the Sealed tab's: its lines, its question.
                        yield Conversation(id="talk-report")
                    with Vertical(id="pane-agents", classes="pane"):
                        yield Static(classes="title", id="title-agents")
                        # The agents' findings: a pane of their own, never beside
                        # a verdict; then the run, and the row Enter runs them on.
                        with AgentsScroll(id="agents-scroll"):
                            yield Static(id="agents", classes="words", markup=False)
                        yield Conversation(id="talk-agents")
                        # Under the run once it ended, as under the lines before.
                        yield PaneRows("#agents-scroll", id="agents-rows")
                    with Vertical(id="pane-next", classes="pane"):
                        yield Static(classes="title", id="title-next")
                        # The store read back and what samt next could name,
                        # then its run, and the row Enter starts it on.
                        with NextScroll(id="next-scroll"):
                            yield Static(id="next", classes="words", markup=False)
                        yield Conversation(id="talk-next")
                        yield PaneRows("#next-scroll", id="next-rows")
                    with Vertical(id="pane-history", classes="pane"):
                        yield TabRow("history", classes="title", id="tabs-history")
                        # Runs: `samt history`'s table, its rows a list Enter
                        # opens, the lines above and below it apart.
                        with Vertical(id="runs-table"):
                            yield Static(id="runs-head", markup=False)
                            yield ListView(id="runs")
                            with VerticalScroll(id="runs-tail"):
                                yield Static(id="runs-below", markup=False)
                        # Criterion: what to type, then the field, every key typing.
                        yield Static(CRITERION_ASK, id="criterion-ask", markup=False)
                        yield Input(id="criterion", placeholder="a criterion's number, like 2.1")
                        # Every other view of the pane: lines that scroll.
                        with Scroller(id="history-scroll"):
                            yield Static(id="history", classes="words")
                    with Vertical(id="pane-files", classes="pane"):
                        yield Static(classes="title", id="title-files")
                        with Vertical(id="treeview"):
                            yield Static(id="legend", markup=False)
                            yield Outline("", id="tree")
                    with Vertical(id="pane-settings", classes="pane"):
                        yield TabRow("settings", classes="title", id="tabs-settings")
                        with SettingsScroll(id="settings-scroll"):
                            yield Static(id="settings", classes="words", markup=False)
                        # The Health tab's row: the probe.
                        yield PaneRows("#settings-scroll", id="health-rows")
                        # The Setup tab's rows that start a command, then its conversation.
                        yield ListView(id="setup-rows")
                        # The Measure tab's rows: `samt measure`, and its agents layer.
                        yield ListView(id="measure-rows")
                        # The Hooks tab's rows, and the install's list of agents
                        # in their place while it is open.
                        yield Static(id="agents-ask", classes="words", markup=False)
                        yield AgentList(id="hooks-agents")
                        yield ListView(id="hooks-rows")
                        yield Conversation(id="talk-settings")
                # The peek: the highlighted line in full, when its row trimmed it.
                yield Static(id="peek")
                # The bottom block: a rule, the chat above the ask row, the hints beneath.
                with Vertical(id="bottom"):
                    yield Rule(id="rule-bottom")
                    with VerticalScroll(id="chat"):
                        yield Static(id="transcript")
                    # The status row: one sentence (`status`) -- the guide's too.
                    yield Static(id="status", markup=False)
                    # The field, one row and no frame: a prompt glyph, always
                    # visible, and the Input's own cursor blinking beside it --
                    # the one thing on the screen that blinks, so the chat being
                    # live can be seen. Its price is the status row's while it
                    # has focus.
                    with Horizontal(id="askrow"):
                        yield Static("❯ ", id="prompt", markup=False)
                        yield AskField(id="ask", placeholder=ASK_PLACEHOLDER)
                    # `ctrl+q` or `shift+q` while a command waits for an answer: asked first.
                    with Horizontal(id="quitrow"):
                        yield Static("\n".join(quit_rows(1)), id="quit-ask", markup=False)
                        yield QuitField(id="quit")
                    yield Static(id="hints", markup=False)

    def on_mount(self) -> None:
        self.register_theme(SAMT_THEME)
        self.theme = SAMT_THEME.name
        for tree in self.query(Outline):
            tree.show_root = False
        self.session.asks = asks_words(self.model, selected(self.session.root).base_url)
        self.session.today = ledger.today(self.session.root)
        # Said out loud, though it is Textual's default: the field's cursor
        # blinks — from the first frame, focused or not (`AskField`) — and
        # nothing else on screen does.
        self.query_one("#ask", Input).cursor_blink = True
        self.session.watching = self._watcher.start()
        self._said_seen: tuple[str | None, float] = (None, time.monotonic())
        self.set_interval(1.0, self._tick)
        self._render()
        # The window opens on Home with the sidebar focused: ↑↓ and Enter
        # reach a pane, its key from anywhere.
        sidebar = self.query_one("#sidebar", ListView)
        sidebar.index = PANE_IDS.index(self.session.pane)
        sidebar.focus()
        if self._guide:
            # A folder not set up opens on the guide; the look follows its end.
            self._open_guide()
            return
        self._start(Tier.LOOK)

    def _open_guide(self) -> bool:
        """The guide's conversation, on its own pane, the whole window. Should
        it be running already, it is brought forward, never refused as busy
        (the plan, item 1, rule 5)."""
        if self.session.talking == "guide":
            self.session.pane = "guide"
            self._render()
            self.call_after_refresh(self._focus_screen)
            return True
        if self.session.busy is not None:
            self.session.note = f"busy ({self.session.busy_words()}); press enter again when it is done"
            self._render()
            return False
        self.session.pane = "guide"
        return self._command(*COMMANDS["guide"])

    def close(self) -> None:
        """Stop the watcher, and end a conversation's waiting -- end of input,
        so its thread finishes and the process can exit; safe to call twice,
        and before mount."""
        self._watcher.stop()
        if self._bridge is not None:
            self._bridge.answer(None)

    def on_unmount(self) -> None:
        """However the window ends, a body waiting at a question reads end of
        input, so its thread finishes and the process can exit."""
        if self._bridge is not None:
            self._bridge.answer(None)

    # -- while a question waits, it owns the keyboard --

    def check_action(self, action: str, parameters: tuple[object, ...]) -> bool | None:
        """The one gate (the plan, item 1): while a question
        waits, or the guide's pane is shown, every action of the window's that
        moves or starts anything is refused -- the pane letters, the command
        keys, `/`, Tab, ←, Escape to the sidebar -- whatever has focus. A key
        refused here goes on to the focused widget, as if unbound: a field
        types its letter, moves its cursor. What still works is `GATE_ALLOWS`."""
        if self.session.gated and action not in GATE_ALLOWS:
            return False
        return True

    async def on_event(self, event: Event) -> None:
        """A choice's letter answers it at one press, wherever focus is --
        read here, before any binding and before the focused widget. Any key
        first clears what was just said (`Session.said`): it answered the key
        before (the walkthrough of 2026-11-13). A ctrl+letter of another
        script is renamed by its Latin key first (`latin_ctrl`), so every
        binding sees `ctrl+c` -- the window's and Textual's own."""
        if isinstance(event, Key) and not event.is_forwarded:
            renamed = latin_ctrl(event.key)
            if renamed != event.key:
                event = Key(renamed, None)
            if self.session.said is not None:
                self.session.said = None
                self._draw_status()
            if self._choice_key(event):
                event.prevent_default()
                event.stop()
                return
        await super().on_event(event)

    def _tick(self) -> None:
        """Once a second: what was just said goes after `SAID_SECONDS` with no
        key; the status row is drawn again while something runs (its clock)."""
        said = self.session.said
        now = time.monotonic()
        if said != self._said_seen[0]:
            self._said_seen = (said, now)
        elif said is not None and now - self._said_seen[1] >= SAID_SECONDS:
            self.session.said = None
            self._said_seen = (None, now)
            self._render()
            return
        if self.session.busy is not None:
            self._draw_status()
            if self.session.asked_here:
                self._render_talks()

    def _choice_key(self, event: Key) -> bool:
        """Was `event` a choice's key -- the quit question's or a waiting
        choice's letter, ↑↓ at the quit question -- and handled? A letter in
        another script answers nothing and is said on the status line
        (screens rule 9). A letter typed before the question had been on
        screen `QUESTION_SETTLE` seconds answers nothing either."""
        session = self.session
        character = event.character or ""
        if session.quitting:
            if event.key in ("up", "down"):
                session.quit_chosen = 0 if event.key == "up" else 1
            elif character.lower() == CHOICE_LETTERS[0]:
                self.close()
                self.exit()
                return True
            elif character.lower() == CHOICE_LETTERS[1]:
                self.action_keep_window()
                return True
            elif character and other_script(character):
                session.said = CHOICE_LAYOUT
            else:
                return False
            self._render()
            return True
        waiting = session.waiting
        if waiting is None or not waiting.letters or not character.isprintable() or not character.strip():
            return False
        talk = None if session.talking is None else self._conversation(session.talking)
        if talk is not None and event.time - talk.field(False).asked_at < QUESTION_SETTLE:
            return True
        letter = character.lower()
        if letter in waiting.letters:
            waiting.chosen = waiting.letters.index(letter)
            self._answer(letter)
            return True
        if other_script(character):
            session.said = CHOICE_LAYOUT
            self._render()
            return True
        return False

    def _focus_belongs(self) -> bool:
        """While the keyboard belongs to a question or the guide: is focus
        where `_focus_screen` puts it -- the quit question's field, the
        waiting question's, or the guide's lines between its questions?"""
        session, focused = self.session, self.focused
        if session.quitting:
            return isinstance(focused, QuitField)
        talk = None if session.talking is None else self._conversation(session.talking)
        if session.waiting is not None:
            return talk is not None and focused is talk.field(session.waiting.secret)
        if talk is not None and session.talking == session.screen:
            return focused is talk.query_one(".said", Transcript)
        return True

    # -- events in --

    def _changed_from_thread(self) -> None:
        """The watcher's thread → the app's loop. Before the loop exists or
        after it ended there is nobody to tell; that is fine."""
        try:
            self.call_from_thread(self._changed)
        except RuntimeError:
            pass

    def _turn(self, question: str, history: tuple[tuple[str, str], ...], view: ChatView, *, progress: Callable[[int], None]) -> Turn:
        """One line typed in the ask field (item 5 of the plan),
        on the worker: first the pick (`chat.pick`), one call that sees the
        typed words alone; `answer` goes on to today's turn, byte for byte,
        its calls counted after the pick's; any other action ends the turn,
        and the window starts it once the turn is done (`_start_picked`).
        A pick that could not tell is the turn's error, and nothing starts."""
        progress(1)
        picked = self._pick(question, model=self.model)
        if picked.action == "answer":
            turn = self._ask(question, history, view, progress=lambda n: progress(n + picked.calls))
            return merged(picked, turn)
        if picked.action is None:
            return Turn(
                question=question, answer=None, error=picked.error or "could not tell", calls=picked.calls,
                tools_used=(), tokens=picked.tokens, cost=picked.cost, retries=picked.retries,
            )
        known = pick_measured(destination(self.session.root))
        go = picked.action in FREE_PICKS or self._check_fits(picked.action, known)
        return Turn(
            question=question, answer=None, error=None, calls=picked.calls, tools_used=(), tokens=picked.tokens,
            cost=picked.cost, retries=picked.retries, picked=picked.action, measured=known, go=go,
        )

    def _check_fits(self, action: str, known: bool) -> bool:
        """Does a check, picked by the chat, start without a keypress? At
        once when free (the goal anchored end to end); when it calls a
        model, only for a destination whose picks are measured (`known`)
        and within the budget, its most counted as `samt check` counts it
        (`cli.check_most`). Off the loop, on the worker. Only for the check
        and the next step's row."""
        if action not in ("check", "next_step"):
            return False
        if self.session.model_needed is False:
            return True
        if not known:
            return False
        try:
            return within_budget(self.session.root, check_most(self.session.root))
        except Exception:
            return False

    def _start_picked(self, turn: Turn) -> None:
        """The action the chat picked, started as Enter on its row starts it:
        its pane, its four items, its question -- or within the budget its
        starting line, for a destination whose picks are measured; for any
        other a paid action asks even within the budget (`Talk.budget`)."""
        action = turn.picked
        if action == "next_step":
            step = next_step(home_facts(self.session))
            runs = step.runs if isinstance(step, Todo) else None
            action = {"sync": "sync", CHECK_RUNS: "check", AGENTS_RUNS: "agents", NEXT_RUNS: "next", COPY_RUNS: "copy"}.get(runs or "", None)
            if action is None:
                return
        if action == "check":
            if turn.go:
                self.session.picked_result = "check"
                self.action_check()
            return
        # Its result line follows once it is in (`Session.said_result`).
        self.session.picked_result = action if action != "copy" else None
        if action == "look_again":
            self.action_look()
        elif action == "sync":
            self.session.on_open("home")
            self._opened_pane()
            self._converse("sync")
        elif action == "agents":
            self.session.on_open("agents")
            self._opened_pane()
            self._command(
                *agents_run(self._typed_run_tests, self._typed_timeout, self._checked_from_thread, self._stored_from_thread),
                budget=turn.measured,
            )
        elif action == "next":
            self.session.on_open("next")
            self._opened_pane()
            self._command(*next_run(self._typed_run_tests, self._typed_timeout, self._checked_from_thread), budget=turn.measured)
        elif action == "copy":
            self.session.on_open("home")
            self._opened_pane()
            self.copy_to_clipboard(FIRST_MESSAGE)
            self.session.said = copied_words(FIRST_MESSAGE)
            self._render()

    def _chat_progress_from_thread(self, n: int) -> None:
        """The turn's thread → the app's loop: model call `n` is being made,
        so the status line can price the turn while it happens."""
        try:
            self.call_from_thread(self._chat_progress, n)
        except RuntimeError:
            pass

    def _chat_progress(self, n: int) -> None:
        self.session.chat_call_now = n
        self._render()

    def _told_from_thread(self, line: str) -> None:
        """The run's thread -> the app's loop: what the run is about to do and
        what it will cost in time (the load-bearing probes' extra runs), so
        the status line says it before the wait and not after."""
        try:
            self.call_from_thread(self._told, line)
        except RuntimeError:
            pass

    def _told(self, line: str) -> None:
        self.session.telling = line
        self._render()

    def _changed(self) -> None:
        if self._debounce is not None:
            self._debounce.stop()
        self._debounce = self.set_timer(self._debounce_delay, self._fire)

    def _fire(self) -> None:
        self._debounce = None
        # Before anything automatic: the answers as they are now, so a
        # `samt pause` or a re-run `samt setup` in another terminal lands here.
        self._refresh_consent()
        self._start(self.session.on_change())
        self._render()

    def _refresh_consent(self) -> None:
        consent, note = load_trust(self.session.root)
        note = trust_words(note)
        self.session.consent = consent
        # Why the answers read lower than the file says (a trust file that
        # cannot be read, an entry without samt's fingerprint): stderr is
        # invisible here, so it is a note on screen, said once.
        if note and note not in self.session.notes:
            self.session.notes = (*self.session.notes, note)

    def _maybe_auto_run(self) -> None:
        """Automatic mode's proposal: owed by the session's rule, allowed by the
        ledger's -- both asked fresh -- and then queued like `--run`, so it
        starts after the look that is finishing. Refusals are said once."""
        if not self.session.auto_run_due():
            return
        self._refresh_consent()
        if not self.session.auto_run_due():
            return
        self.session.today = ledger.today(self.session.root)
        ok, why = ledger.allowed(self.session.consent, self.session.today, wire=wire(self.session.root))
        if ok:
            self.session.run_pending = True
            self.session.auto_pending = True
            self.session.note = None
        elif self.session.note != f"automatic run held: {why}":
            self.session.note = f"automatic run held: {why}"

    def action_check(self) -> None:
        if self._env_asks():
            # The project's `.env` names a destination the record does not
            # hold (M2 of the security review of 2026-11-25): the check runs
            # as `samt check`'s body on the Report tab, whose gate says what
            # the `.env` set and asks `[y/N]` before anything is sent.
            self.session.on_open("phases")
            self.session.on_pane_tab("phases", "report")
            self._command(*check_run(self._typed_run_tests, self._typed_timeout, self._checked_from_thread))
            return
        self._start(self.session.on_check_requested())
        self._render()

    def _env_asks(self) -> bool:
        """Would `shift+c` call a model whose destination the project's
        `.env` names and the record does not hold? Unknown before the first
        look counts as a call. Nothing in flight, and a goal to check."""
        session = self.session
        if session.busy is not None or FINAL_RESULT in session.missing or session.model_needed is False:
            return False
        consent, _ = load_trust(session.root)
        return bool(env_unconfirmed(session.root, consent))

    def action_look(self) -> None:
        self._start(self.session.on_look_typed())
        self._render()

    def action_retired(self) -> None:
        """`shift+r`, outside the ask field: one word on the status line,
        nothing started, nothing spent."""
        self.session.on_retired()
        self._render()

    def action_ask(self) -> None:
        self._peek(None)
        self._close_menu()
        self.query_one("#ask", Input).focus()

    def action_open(self, pane: str) -> None:
        """A pane's key: that pane, and focus into it."""
        self.session.on_open(pane)
        self._opened_pane()

    def action_step_tab(self, step: int, pane: str = "phases") -> None:
        """←→ on a tab row: the next or previous tab of its pane, focus kept
        on the row; a tab of History or Settings is read as it opens."""
        tabs = tab_ids(pane)
        at = tabs.index(self.session.tab_of(pane)) + step
        self.session.on_pane_tab(pane, tabs[max(0, min(at, len(tabs) - 1))])
        self._render()
        self._read_shown()

    def action_close_run(self) -> None:
        """Enter on a run opened to its report: the Runs table again, the run
        still highlighted."""
        if self.session.screen != "runs" or self.session.opened_run is None:
            return
        self.session.on_open_run(None)
        self._render()
        self.call_after_refresh(self._focus_screen)

    def _read_shown(self) -> None:
        """The open tab of History or Settings, read again by its command's
        own function on a worker of its own (`read_tab`): the keystore, the
        outline's walk and five hundred history entries can each take a
        while, and the window keeps taking keys meanwhile. Free: no model,
        no write, no list over the network; one read at a time, a newer one
        replacing the one in flight."""
        screen = self.session.screen
        if screen not in READ_TABS or (screen == "criterion" and not self.session.criterion):
            return
        if screen == "setup":
            # The rows under the answers follow the trust file the lines are
            # read from, which another terminal's `samt setup` may have changed.
            self._refresh_consent()
        work = partial(_noted, self.session.read_breaks, partial(self._read, self.session.root, screen, self.session.criterion))
        self.run_worker(work, name=screen, group="display", thread=True, exclusive=True, exit_on_error=False)

    def action_menu(self) -> None:
        """Tab: with the sidebar hidden, open it over the pane (or close it,
        when open); otherwise the next widget, as Tab always moves focus."""
        if self._menu_open():
            self._focus_screen()
        elif self.size.width < RAIL_COLUMNS:
            self.query_one("#side").add_class("-open")
            self.query_one("#sidebar").focus()
        else:
            self.screen.focus_next()

    def _menu_open(self) -> bool:
        return self.size.width < RAIL_COLUMNS and self.query_one("#side").has_class("-open")

    def _close_menu(self) -> None:
        self.query_one("#side").remove_class("-open")

    def _opened_pane(self) -> None:
        """After the pane changed: the sidebar's highlight on it, the screen
        drawn, focus in it."""
        self.query_one("#sidebar", ListView).index = PANE_IDS.index(self.session.pane)
        self._render()
        self._focus_screen()
        self._read_shown()

    def action_tree(self) -> None:
        self.session.on_toggle_tree()
        self._opened_pane()

    def action_distance(self) -> None:
        self._show("distance")

    def action_state(self) -> None:
        self._show("state")

    def action_contradictions(self) -> None:
        self._show("contradictions")

    def _show(self, screen: str) -> None:
        self.session.on_show(screen)
        self._opened_pane()

    def action_back(self) -> None:
        """Escape: out of the field into the pane; out of the hidden sidebar
        opened over the pane; from the pane back to the sidebar. It changes
        no pane."""
        if self.query_one("#ask", Input).has_focus or self._menu_open():
            self._focus_screen()
        elif self.size.width >= RAIL_COLUMNS:
            self._peek(None)
            self.query_one("#sidebar", ListView).focus()

    def action_left(self) -> None:
        """←: back to the sidebar from wherever ← does nothing else (item 2 of
        the plan). Skipped, so the focused widget
        takes it, in a field (its cursor), on a tab row (its tabs; the first
        hands it here itself), on the sidebar, and on lines that do scroll
        sideways. Lists and trees bind no ←; the pane's scroll containers
        bind it to a sideways scroll with nothing to scroll."""
        focused = self.focused
        if focused is None or isinstance(focused, (Input, TabRow, Sidebar)):
            raise SkipAction()
        if isinstance(focused, ScrollableContainer) and focused.max_scroll_x > 0:
            raise SkipAction()
        self.action_to_menu()

    def action_to_menu(self) -> None:
        """Focus on the sidebar -- opened over the pane where it is hidden, as
        Tab opens it there."""
        self._peek(None)
        if self.size.width < RAIL_COLUMNS:
            self.query_one("#side").add_class("-open")
        self.query_one("#sidebar", ListView).focus()

    def action_into_pane(self) -> None:
        """→ on the sidebar: focus into the pane open, as Enter moves it."""
        self._focus_screen()

    def action_copy(self) -> None:
        """`ctrl+c`: copy, and never an offer to quit (item 4). Through the
        terminal alone (OSC 52, `App.copy_to_clipboard`): the window spawns
        no clipboard process, and a terminal that ignores OSC 52 leaves the
        clipboard as it was, which samt cannot tell. What it copied, or that
        there was nothing, is said on the status line."""
        text = self._to_copy()
        if text:
            self.copy_to_clipboard(text)
            self.session.said = copied_words(text)
        else:
            self.session.said = NOTHING_TO_COPY
        self._render()

    def action_copy_report(self) -> None:
        """`ctrl+a`: the whole report as text, as `samt check` prints it
        (`report.render_text`), whatever is folded on screen; through the
        terminal as `ctrl+c` copies, and said on the status line."""
        run = self.session.run
        if run is None:
            self.session.said = NO_REPORT_TO_COPY
        else:
            text = render_text(run.report)
            self.copy_to_clipboard(text)
            self.session.said = f"copied the report, {plural(len(text), 'character')}"
        self._render()

    def _to_copy(self) -> str | None:
        """What `ctrl+c` copies, in order: the mouse selection; the focused
        field's selection; on the Next pane, the latest instruction its
        `samt next` conversation showed to copy by hand, without its
        markers; the highlighted line's full text -- a row, a tree's line, a
        finished conversation's marked count line, the peek's. None when
        there is nothing."""
        selected = self.screen.get_selected_text()
        if selected:
            return selected
        focused = self.focused
        if isinstance(focused, Input) and not focused.password and focused.selected_text:
            return focused.selected_text
        if self.session.screen == "next":
            talked = talk_shown(self.session, "next")
            block = None if talked is None else copy_block(talked)
            if block:
                return block
        if self.session.screen == "home" and home_facts(self.session).fresh and self.session.talking != "home":
            # Home after the guide: the first message to the coding agent, one line.
            return FIRST_MESSAGE
        if isinstance(focused, ListView) and isinstance(focused.highlighted_child, TodoItem):
            if focused.highlighted_child.todo.runs == COPY_RUNS:
                # The *Next step* row that says to start the coding agent: its message.
                return FIRST_MESSAGE
        return self._highlighted_text(focused)

    def _highlighted_text(self, focused: object) -> str | None:
        if isinstance(focused, Tree):
            # The line and what is folded under it (until 2026-11-21 the line alone).
            node = focused.cursor_node
            return None if node is None else subtree_text(node)
        if isinstance(focused, Transcript):
            talked = self._talked_in(focused)
            if talked is not None and talked.code is not None and talked.selected is not None:
                return talked.lines[talked.selected]
            return None
        if isinstance(focused, ListView) and not isinstance(focused, Sidebar):
            item = focused.highlighted_child
            if item is None:
                return None
            if isinstance(item, TodoItem):
                return "\n".join([item.todo.words, *item.todo.more])
            full = getattr(item, "full", None)
            if isinstance(full, Text):
                return full.plain
            return "\n".join(text for text in (_plain(static.content) for static in item.query(Static)) if text) or None
        peek = self.query_one("#peek", Static)
        if peek.has_class("-shown"):
            return _plain(peek.content) or None
        return None

    def on_resize(self, event: Resize) -> None:
        """A bar's width is the window's less the sidebar's; nothing else on
        any screen is. The event's size is the new one; `self.size` still
        holds the old."""
        if self.session.screen in DERIVED:
            self._render_view(event.size.width)
        elif self.session.screen == "report":
            self._render_overview(event.size.width, event.size.height)
        if event.size.width >= RAIL_COLUMNS:
            # The sidebar opened over the pane belongs to the narrow window
            # it was opened in; narrowed again, it waits for Tab.
            self._close_menu()
        self._render_titles(event.size.width)
        self._render_history(event.size.width)
        self._render_settings(event.size.width)
        self._render_next(event.size.width)
        self._render_sealed(event.size.width)
        self._render_hooks(event.size.width)
        self._render_observations(event.size.width)
        self.call_after_refresh(self._refresh_peek)

    def _focus_screen(self) -> None:
        """Focus into the open pane, on what its keys move -- or, where a
        command waits for an answer, on its field."""
        if not self.is_running:
            return
        self._peek(None)
        self._close_menu()
        screen = self.session.screen
        waiting = self.session.waiting
        talk = self._conversation(screen)
        if self.session.quitting:
            self.query_one("#quit", QuitField).focus()
            return
        if self.session.talking == screen and talk is not None:
            # A conversation running on the pane shown holds focus from its
            # first line to its end (item 1 of the plan):
            # its question's field while one waits, else its lines, which are
            # on screen while what it hides is not -- a key typed during a
            # model call reaches nothing nobody can see.
            if waiting is not None:
                talk.field(waiting.secret).focus()
            else:
                talk.query_one(".said", Transcript).focus()
            return
        self._focus_pane(screen)
        # Never a widget that is not on screen: checked once the layout has
        # the classes just set, and the sidebar instead (`focus` is deferred,
        # and so are the styles a class change makes).
        self.call_after_refresh(self._never_hidden)

    def _never_hidden(self) -> None:
        if not self.is_running:
            return
        focused = self.focused
        if focused is not None and not _displayed(focused):
            self.query_one("#sidebar", ListView).focus()

    def _focus_pane(self, screen: str) -> None:
        """Focus on what the open pane's keys move, with no conversation running there."""
        if screen == "setup":
            self.query_one("#setup-rows", ListView).focus()
            return
        if screen == "hooks":
            self.query_one("#hooks-agents" if self.session.choosing is not None else "#hooks-rows", ListView).focus()
            return
        if screen == "measure":
            self.query_one("#measure-rows", ListView).focus()
            return
        if screen == "agents":
            self.query_one("#agents-rows", ListView).focus()
            return
        if screen == "next":
            self.query_one("#next-rows", ListView).focus()
            return
        if screen == "health":
            self.query_one("#health-rows", ListView).focus()
            return
        if screen == "sealed":
            self.query_one("#sealed-rows", ListView).focus()
            return
        if screen == "tree":
            self.query_one("#tree", Outline).focus()
        elif screen == "distance":
            self.query_one("#viewscroll").focus()
        elif screen in DERIVED:
            self.query_one("#rows", ListView).focus()
        elif screen == "report":
            self.query_one("#lines", Outline).focus()
        elif screen == "home":
            self.query_one("#todo", ListView).focus()
        elif screen == "runs" and self._runs_table():
            self.query_one("#runs", ListView).focus()
        elif screen == "criterion":
            self.query_one("#criterion", Input).focus()
        elif screen in ("runs", "spend"):
            self.query_one("#history-scroll").focus()
        elif self.session.pane == "settings":
            self.query_one("#settings-scroll").focus()
        else:
            self.query_one(f"#pane-{screen}").focus()

    def _runs_table(self) -> bool:
        """Does the Runs tab show the table: runs read, and none opened?"""
        session = self.session
        return session.history_tab == "runs" and session.history is not None and session.opened_run is None

    def on_descendant_focus(self) -> None:
        """The hints say what the keys do where focus is: the sidebar's, a
        command's answer field's, or the pane's."""
        if not self.is_running:
            return
        if self.session.gated and not self._focus_belongs():
            # A click, a wheel scroll on the lines: focus goes back to the
            # question's field (or the guide's lines between its questions).
            self._focus_screen()
            return
        self._draw_hints()

    def _asking(self) -> bool:
        return isinstance(self.focused, AskField)

    def _enter_words(self) -> str | None:
        """What Enter does on the highlighted row of the list with focus, in
        the keys row's words (`enter run them`); None off a row."""
        focused = self.focused
        if not isinstance(focused, ListView) or isinstance(focused, Sidebar):
            return None
        item = focused.highlighted_child
        if isinstance(item, TodoItem) and item.todo.does:
            return f"enter {item.todo.does}"
        return None

    def _draw_status(self) -> None:
        """The status row: one sentence (`status`), the chat's price while
        the ask field has focus."""
        if not self.is_running:
            return
        drawn = status(self.session, asking=self._asking())[0]
        widget = self.query_one("#status", Static)
        if str(widget.content) != drawn:
            widget.update(drawn)

    def _draw_hints(self) -> None:
        self._draw_status()
        drawn = hints(
            self.session,
            self._menu_focused(),
            self._answering(),
            self._counting(),
            working=self._working(),
            quitting=isinstance(self.focused, QuitField),
            asking=self._asking(),
            enter=self._enter_words(),
            width=pane_width(self.size.width),
        )
        widget = self.query_one("#hints", Static)
        if str(widget.content) != drawn:
            widget.update(drawn)
            # Other hints may take another row, and the pane above them moves
            # by it: a conversation's rows are counted again once the layout
            # has, so its last line is never cut off under its question --
            # the ask row no longer comes and goes between two questions to
            # make that recount (item 6 of the plan).
            self.call_after_refresh(self._render_talks)

    def _answering(self) -> bool:
        return isinstance(self.focused, AnswerField)

    def _working(self) -> bool:
        """Is focus in the lines of a conversation still running?"""
        focused = self.focused
        if not isinstance(focused, Transcript):
            return False
        talked = self._talked_in(focused)
        return talked is not None and talked.code is None

    def _counting(self) -> bool:
        """Is focus in a finished conversation's lines that have count lines?"""
        focused = self.focused
        if not isinstance(focused, Transcript):
            return False
        talked = self._talked_in(focused)
        return talked is not None and talked.code is not None and bool(talked.count_lines())

    def _talked_in(self, transcript: Transcript) -> "Talked | None":
        """The conversation a transcript widget draws (`_render_talks`' table)."""
        conversation = transcript.parent
        screen = {
            "talk-home": "home",
            "talk-guide": "guide",
            "talk-report": self.session.tab,
            "talk-settings": self.session.settings_tab,
            "talk-agents": "agents",
            "talk-next": "next",
        }.get(conversation.id if conversation is not None else "")
        return None if screen is None else talk_shown(self.session, screen)

    def _step_count(self, transcript: Transcript, step: int) -> bool:
        """↑ or ↓ in a finished conversation: the count line before or after
        the one marked. False where there is none, so the lines scroll."""
        talked = self._talked_in(transcript)
        if talked is None or talked.code is None:
            return False
        counts = talked.count_lines()
        if talked.selected not in counts:
            return False
        at = counts.index(talked.selected) + step
        if not 0 <= at < len(counts):
            return False
        talked.selected = counts[at]
        self._render_talks()
        return True

    def action_open_count(self) -> None:
        """Enter on a count line: what `--details` would have printed beneath
        it, opened or closed. Nothing anywhere else in the lines."""
        focused = self.focused
        if not isinstance(focused, Transcript):
            return
        talked = self._talked_in(focused)
        if talked is None or talked.code is None or talked.selected is None:
            return
        talked.toggled(talked.selected)
        self._render_talks()

    def _menu_focused(self) -> bool:
        return self.focused is self.query_one("#sidebar")

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if isinstance(event.input, AnswerField):
            # Cleared before anything else: a hidden answer is handed to the
            # command and kept by no widget. A paste's line breaks come back.
            line = event.value if event.input.password else unbroken(event.value)
            event.input.value = ""
            waiting = self.session.waiting
            if waiting is not None and waiting.choices and not line.strip():
                # Enter at a choice answers the row marked: by its letter
                # where the rows have letters, else by its number.
                line = waiting.letters[waiting.chosen] if waiting.letters else str(waiting.chosen + 1)
            self._answer(line)
            return
        if isinstance(event.input, QuitField):
            # A choice: its letters answer at one press
            # (`on_event`); Enter takes the row marked.
            event.input.value = ""
            if self.session.quit_chosen == 0:
                self.close()
                self.exit()
            else:
                self.action_keep_window()
            return
        if event.input.id == "criterion":
            # The number stays in the field; its timeline is read beneath it.
            self.session.criterion = event.value.strip()
            self.session.read.pop("criterion", None)
            self._render()
            self._read_shown()
            return
        if event.input.id != "ask":
            return
        event.input.clear()
        self._start(self.session.on_ask(event.value))
        self._render()

    def action_quit(self) -> None:
        """`ctrl+q`, from anywhere, or `shift+q` outside a field: quit --
        asked first while a command waits for an answer (`QUIT_ASK`), since
        quitting ends it at that question; `ctrl+q` again at that question
        quits, on any keyboard layout."""
        if self.session.waiting is not None and not self.session.quitting:
            self.session.quitting = True
            self.session.quit_chosen = 1
            self._render()
            self.query_one("#quit", QuitField).focus()
            return
        self.close()
        self.exit()

    def action_keep_window(self) -> None:
        """No to `QUIT_ASK`: the window and the conversation stay."""
        self.session.quitting = False
        self._render()
        self._focus_screen()

    # -- a conversation: a command's body, a pane's lines and questions --

    def _converse(self, name: str) -> None:
        """Enter on a row that starts a command (`COMMANDS`): its body on the
        worker with this screen's `Talk`, one conversation at a time."""
        self._command(*COMMANDS[name])

    def _command(self, command: str, body: Callable[[Path, Talk], None], *, budget: bool = True) -> bool:
        """`command`'s body as this screen's conversation; False, and a note,
        while anything is in flight. `budget` False: a paid step asks even
        within the budget (`Talk.budget`) -- a paid action the chat picked
        by a model whose picks are not measured."""
        tier = self.session.on_talk(self.session.screen, command)
        if tier is None:
            self._render()
            return False
        bridge = Bridge(self, budget=budget)
        self._bridge = bridge
        breaks = self.session.talks[self.session.talking].breaks
        self._talk_work = partial(_noted, breaks, partial(converse, partial(body, self.session.root), bridge.talk()))
        self._start(tier)
        # It holds focus from its first line (`_focus_screen`): the row that
        # started it is hidden under it on most panes.
        self._render()
        self.call_after_refresh(self._focus_screen)
        return True

    def action_run_agents(self) -> None:
        """Enter on the Agents pane's row: `samt agents`' body as its
        conversation, with the flags the window was started with
        (`agents_run`). Its screen says what it sends and costs, then asks;
        nothing is spent before a yes."""
        self._command(
            *agents_run(self._typed_run_tests, self._typed_timeout, self._checked_from_thread, self._stored_from_thread)
        )

    def _stored_from_thread(self, at: str) -> None:
        """From the agents' worker: the result it stored, by its instant."""
        self.call_from_thread(self._agents_stored, at)

    def _agents_stored(self, at: str) -> None:
        """On the loop: the run on the Agents pane stored its result at `at`
        (`ran_shown` compares the newest stored result's with it). Drawn at
        once: the instant can arrive after the look that follows has drawn
        the pane, and then nothing else draws it again until a key does (item
        5a of the plan: the result vanished until
        `ctrl+c`'s full render brought it back)."""
        talked = self.session.talks.get("agents")
        if talked is not None:
            talked.stored_at = at
            self._render()

    def action_write_next(self) -> None:
        """Enter on the Next pane's row: `samt next`'s body as its conversation, with
        the flags the window was started with (`next_run`). Its screen says
        what it sends and costs, then asks; nothing is spent before a yes."""
        self._command(*next_run(self._typed_run_tests, self._typed_timeout, self._checked_from_thread))

    def action_investigate(self) -> None:
        """Enter on the Report tab's investigator row: `samt check --deep`'s
        body as the tab's conversation, with the flags the window was started
        with (`investigate_run`). Its screen says what it sends and costs,
        then asks; nothing is spent before a yes."""
        self._command(*investigate_run(self._typed_run_tests, self._typed_timeout, self._checked_from_thread))

    def action_probe(self) -> None:
        """Enter on the Health tab's row: `samt doctor`'s body, online, as the tab's
        conversation (`probe_run`): the probe's four items and `Run it?
        [y/N]` before its call. Nothing on Settings' other tabs."""
        if self.session.screen == "health":
            self._command(*probe_run(self._env, self._probed_from_thread))

    def _probed_from_thread(self, lines: tuple[str, ...]) -> None:
        """From the probe's worker: the doctor's checks, as it printed them."""
        self.call_from_thread(self._probed, lines)

    def _probed(self, lines: tuple[str, ...]) -> None:
        """On the loop: the Health tab shows this run's checks, the probe's
        among them, in place of its offline read -- until it is read again
        as it opens -- and the conversation steps aside for them once it
        ends (`STEPS_ASIDE`)."""
        self.session.on_read("health", lines)
        talked = self.session.talked
        if talked is not None:
            talked.handed = True
        self._render()

    def _checked_from_thread(self, run: Run) -> None:
        """From the worker of a command that checks: the investigator's run,
        or the checks the agents or `samt next` ran first, recorded."""
        self.call_from_thread(self._checked, run)

    def _checked(self, run: Run) -> None:
        """On the loop: the investigator's run, or the checks the agents or
        `samt next` ran first, is a check, as `shift+c`'s is -- the Phases
        pane takes its report, Home its summary, the header its count --
        while the command goes on."""
        talked = self.session.talked
        if talked is not None:
            talked.handed = True
        self.session.on_check_done(run)
        self.session.today = ledger.today(self.session.root)
        self._count_instructions()
        self._render()

    def action_tick(self) -> None:
        """Space on the install's list: the agent highlighted, ticked or not."""
        item = self.query_one("#hooks-agents", AgentList).highlighted_child
        if isinstance(item, AgentItem):
            self.session.on_tick(item.agent)
            self._render()

    def action_unchoose(self) -> None:
        """Escape on the install's list: it closes, nothing written."""
        self.session.on_unchoose()
        self._render()
        self.call_after_refresh(self._focus_screen)

    def _said(self, text: str) -> None:
        """On the loop: what the command printed."""
        self.session.on_said(text)
        self._render_talks()

    def _kept(self, plain: str, full: str) -> None:
        """On the loop: what `--details` would have printed, kept beneath its
        count line; the pane marks the line once the conversation ends."""
        self.session.on_kept(plain, full)
        self._render_talks()

    def _went(self, words: str) -> None:
        """On the loop: where the command running is now, on the status line
        and on its question's row where it runs on the pane shown, which is
        all it changes."""
        self.session.on_went(words)
        if self.is_running:
            self._draw_status()
            self._render_talks()

    def _paged(self) -> None:
        """On the loop: a new screen of the conversation running begins, from
        its top: a shorter screen after a longer one (the doing screen after
        the ready screen) kept the longer one's scroll, its first lines above
        the pane."""
        self.session.on_paged()
        talk = None if self.session.talking is None else self._conversation(self.session.talking)
        if talk is not None:
            talk.query_one(".said", Transcript).scroll_home(animate=False, immediate=True)
        self._render_talks()

    def _hinted(self, keys: str) -> None:
        """On the loop: the keys of the screen just begun, on the hints row."""
        self.session.on_hinted(keys)
        self._draw_hints()

    def _marked(self, words: str) -> None:
        """On the loop: where the guide's screen stands, on the header."""
        talked = self.session.talked
        if talked is not None:
            talked.mark = words
        self._render()

    def _statused(self, words: str) -> None:
        """On the loop: the screen's status row."""
        talked = self.session.talked
        if talked is not None:
            talked.status = words
        self._render()

    def _flashed(self, words: str) -> None:
        """On the loop: something just said, on the status row until the
        next key or `SAID_SECONDS`."""
        self.session.said = words
        self._render()

    def _fielded(self, placeholder: str, value: str) -> None:
        """On the loop: the next question's field, its example and value."""
        talked = self.session.talked
        if talked is not None:
            talked.placeholder, talked.value = placeholder, value

    def action_choice_step(self, step: int) -> None:
        """↑ or ↓ in the answer field at a choice: the mark moves."""
        if not self.session.on_choice_step(step):
            raise SkipAction()
        self._render_talks()

    def _asked(
        self, prompt: str, secret: bool, choices: tuple[str, ...] = (), chosen: int = 0, letters: tuple[str, ...] = ()
    ) -> None:
        """On the loop: the command's question, last in its pane, the field
        under it focused -- its pane brought in front first, wherever the
        person was (the plan, item 1)."""
        self.session.on_asked(prompt, secret, choices, chosen, letters)
        talk = None if self.session.talking is None else self._conversation(self.session.talking)
        talked = self.session.talked
        if talk is not None:
            field = talk.field(secret)
            field.asked_at = key_clock()
            if talked is not None and not secret:
                # The example, gone at the first key; the value, to edit.
                field.placeholder, field.value = talked.placeholder, talked.value
                field.cursor_position = len(field.value)
                talked.placeholder = talked.value = ""
        if self.session.on_front():
            self._peek(None)
            self._close_menu()
            if self.session.pane in PANE_IDS:
                self.query_one("#sidebar", ListView).index = PANE_IDS.index(self.session.pane)
            self._read_shown()
        self._render()
        self.call_after_refresh(self._focus_screen)

    def _answer(self, line: str | None) -> None:
        """The line typed at the question, or None -- end of input -- handed
        to the waiting body."""
        if self.session.waiting is None or self._bridge is None:
            return
        self.session.on_answered(line)
        self._bridge.answer(line)
        self._render()
        self.call_after_refresh(self._focus_screen)

    def action_end_input(self) -> None:
        """Escape at a command's question: end of input, never a yes."""
        self._answer(None)

    def action_read_back(self, direction: int) -> None:
        """PageUp and PageDown in the answer field: what the command printed
        moves, focus and the question stay. Back at the bottom, the last line
        holds again as new lines come (`Widget.anchor`)."""
        talk = self._conversation(self.session.screen)
        if talk is None:
            return
        said = talk.query_one(".said", VerticalScroll)
        if direction < 0:
            said.scroll_page_up(animate=False)
        else:
            said.scroll_page_down(animate=False)

    def _conversation(self, screen: str) -> "Conversation | None":
        """The widget a screen's conversation is drawn in."""
        if screen == "guide":
            return self.query_one("#talk-guide", Conversation)
        if screen == "home":
            return self.query_one("#talk-home", Conversation)
        if screen in ("report", "sealed"):
            return self.query_one("#talk-report", Conversation)
        if screen == "agents":
            return self.query_one("#talk-agents", Conversation)
        if screen == "next":
            return self.query_one("#talk-next", Conversation)
        if screen in tab_ids("settings"):
            return self.query_one("#talk-settings", Conversation)
        return None

    # -- the peek: the highlighted line in full, when its row trimmed it --

    def _peek(self, text: Text | None) -> None:
        widget = self.query_one("#peek", Static)
        widget.set_class(text is not None, "-shown")
        widget.update(text if text is not None else "")

    def _refresh_peek(self) -> None:
        """The peek from the highlighted line of the screen that is showing,
        after layout — a label measured before the widget has a width would
        always look trimmed."""
        if not self.is_running:
            return
        screen = self.session.screen
        if screen in ("report", "tree"):
            tree = self.query_one("#lines" if screen == "report" else "#tree", Outline)
            node = tree.cursor_node
            if node is None or tree.scrollable_content_region.width <= 0:
                self._peek(None)
            else:
                self._peek(node.label if tree.is_trimmed(node) else None)
        elif screen in DERIVED:
            item = self.query_one("#rows", ListView).highlighted_child
            self._peek(getattr(item, "full", None))
        elif screen == "runs" and self._runs_table():
            item = self.query_one("#runs", ListView).highlighted_child
            self._peek(getattr(item, "full", None))
        else:
            self._peek(None)

    def on_tree_node_highlighted(self, event: Tree.NodeHighlighted) -> None:
        self.call_after_refresh(self._refresh_peek)

    def on_list_view_highlighted(self, event: ListView.Highlighted) -> None:
        item = event.item
        for child in event.list_view.children:
            if isinstance(child, TodoItem):
                child.show(child is item)
        if event.list_view.has_focus:
            self._draw_hints()
        if (
            isinstance(item, SideItem)
            and event.list_view.has_focus
            and item.pane != self.session.pane
            and not self.session.gated  # a question waits, or the guide has the window
        ):
            # ↑↓ on the sidebar open the highlighted pane; focus stays here,
            # so nothing in the pane moves (decided 2026-11-04).
            self.session.on_open(item.pane)
            self._render()
            self._read_shown()
            self._draw_hints()
        self.call_after_refresh(self._refresh_peek)

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        """Enter on a sidebar item opens its pane and moves focus into it; on a
        row of Home, the pane or tab it names. In a list of rows, Enter on a
        fold opens or closes it; on an entry with something beneath, likewise;
        on a heading or a two-sided row, nothing."""
        item = event.item
        if self.session.gated:
            # A click on the sidebar or a row while a question waits: the
            # question keeps the keyboard and the pane (item 1).
            self._focus_screen()
            return
        if isinstance(item, SideItem):
            self.session.on_open(item.pane)
            self._opened_pane()
            return
        if isinstance(item, TodoItem) and item.todo.runs == "hooks-install":
            # The install's first step: which coding agents, the found ones ticked.
            self.session.on_choose(hooks_agents(self.session.root))
            self._render()
            self.query_one("#hooks-agents", AgentList).index = 0
            self.call_after_refresh(self._focus_screen)
            return
        if isinstance(item, TodoItem) and item.todo.runs == CHECK_RUNS:
            # A row the check's key starts: Enter starts it too, as its line says.
            self.action_check()
            return
        if isinstance(item, TodoItem) and item.todo.runs == COPY_RUNS:
            # Home's *Next step* while nothing is built: the first message, copied.
            self.action_copy()
            return
        if isinstance(item, TodoItem) and item.todo.runs == "investigate":
            # The Report tab's row: `samt check --deep`, which asks first.
            self.action_investigate()
            return
        if isinstance(item, TodoItem) and item.todo.runs == AGENTS_RUNS:
            # The Agents pane's row: `samt agents`, which asks first.
            self.action_run_agents()
            return
        if isinstance(item, TodoItem) and item.todo.runs == NEXT_RUNS:
            # The Next pane's row: `samt next`, which asks first.
            self.action_write_next()
            return
        if isinstance(item, TodoItem) and item.todo.runs == PROBE_RUNS:
            # The Health tab's row: `samt doctor`'s probe, which asks first.
            self.action_probe()
            return
        if isinstance(item, TodoItem) and item.todo.runs == KEPT_RUNS:
            # The investigator's run as --details shows it: opened or closed.
            kept = investigated(self.session)
            if kept is not None:
                kept.all_open = not kept.all_open
                self._render()
            return
        if isinstance(item, TodoItem) and item.todo.runs == "guide":
            # Home's *Set up this folder*: the guide again, on its own pane.
            self._open_guide()
            return
        if isinstance(item, TodoItem) and item.todo.runs is not None and item.todo.runs.split()[0] == "seal":
            # A row of the Sealed tab: `samt seal` with the row's arguments.
            self._command(*seal_run(item.todo.runs, self._typed_timeout))
            return
        if isinstance(item, TodoItem) and item.todo.runs is not None:
            # A row that starts a command: its conversation in this pane.
            self._converse(item.todo.runs)
            return
        if isinstance(item, AgentItem):
            # Enter on the list: the install with the agents ticked, which
            # lists what it would write and asks before writing any of it.
            if self._command(*install_command(self.session.ticked)):
                self.session.on_unchoose()
                self._render()
            return
        if isinstance(item, TodoItem):
            # A row of Home opens where it says.
            opens = item.todo.opens
            if opens is not None:
                if pane_of(opens) == opens:
                    self.session.on_open(opens)
                else:
                    self.session.on_pane_tab(pane_of(opens), opens)
                self._opened_pane()
            return
        if isinstance(item, RunItem):
            # A run opens to its report as recorded: display, never an input.
            self.session.on_open_run(item.index)
            self._render()
            self.call_after_refresh(self._focus_screen)
            return
        key: OpenKey
        if isinstance(item, FoldItem):
            key = ("fold", item.fold.lines[0].index)
        elif isinstance(item, EntryItem) and item.entry.body():
            key = ("line", item.entry.line.index)
        else:
            return
        if key in self._opened:
            self._opened.discard(key)
        else:
            self._opened.add(key)
        self._render_view()

    # -- one worker at a time --

    def _start(self, tier: Tier | None) -> None:
        if tier is None or not self.is_running:
            return
        self.session.on_started(tier)
        root = self.session.root
        if tier is Tier.LOOK:
            work = partial(
                look,
                self.session.view(),
                root,
                run_tests=self.session.run_tests,
                timeout=self._timeout,
                recheck=self._recheck,
                rerun_commands=self.session.look_typed or self.session.rerun_commands_on_save,
            )
            self.session.look_typed = False
        elif tier is Tier.COMMAND:
            assert self._talk_work is not None
            work, self._talk_work = self._talk_work, None
        elif tier is Tier.CHAT:
            work = partial(
                self._turn,
                self.session.chat_pending or "",
                exchanges(self.session.transcript),
                self.session.chat_view(self._timeout, self.screen_text()),
                progress=self._chat_progress_from_thread,
            )
        else:
            # `Run.warnings` keeps what `warn` is told; the screen reads it there.
            work = partial(
                self._run_and_record,
                root,
                run_tests=self.session.run_tests,
                timeout=self._timeout,
                warn=lambda line: None,
                tell=self._told_from_thread,
                went=self._told_from_thread,
            )
        # No `exclusive`: cancelling a thread worker is cooperative, so it would
        # orphan a model call or a running test command, not stop it. `busy`
        # is the gate. `exit_on_error=False`: a failed run is a note, not the
        # end of the window.
        self.run_worker(work, name=tier.value, group="pipeline", thread=True, exit_on_error=False)
        self._render()

    def _run_and_record(self, root: Path, **kwargs) -> Run:
        """A check, then its entry in `.samt/history/`.

        On the worker thread, where the rest of the pipeline's disk work already
        is, and only after the run succeeded: a run that raised has no report to
        record. Anything the write has to say joins `Run.warnings`, which the
        footer already shows, so a history that could not be written is visible
        without becoming an outcome. `Session` never learns the entry exists —
        it holds state, not files.
        """
        run = self._full_run(root, **kwargs)
        lines = self._record(
            root, run, source="watch", run_tests=self.session.run_tests
        )
        return replace(run, warnings=(*run.warnings, *lines)) if lines else run

    def _count_instructions(self) -> None:
        """What `samt next` could write -- Home's count, the Next pane's words
        -- after the goal or the report changed: through `cli.next_candidates`,
        which reads the stores so this module does not, and calls no model."""
        session = self.session
        session.candidates = self._candidates(session.root, session.inputs, session.report)
        session.named = len(session.candidates)

    def _spend_look(self, looked: Looked) -> None:
        """A second look that re-ran commands ran code: each command is a ledger
        line (protection 6), though no history entry -- nothing was proposed."""
        if looked.run is None or not (looked.run.commands or looked.run.sealed_ran):
            return
        notes = (
            *spend_commands(self.session.root, looked.run.commands, source="watch"),
            *spend_sealed(self.session.root, looked.run.sealed_ran, source="watch"),
        )
        if notes:
            self.session.notes = (*self.session.notes, *notes)

    def _spend_chat(self, turn: Turn) -> None:
        """A chat turn is model calls; its price goes in the ledger whether the
        turn answered or failed -- the calls happened either way. A command a
        `check_claim` in the turn ran is a ledger line of its own (protection
        6), like a second look's: code ran, whoever asked for it."""
        notes: list[str] = []
        if turn.calls:
            note = ledger.append(
                self.session.root,
                ledger.call(
                    self.session.root,
                    "chat",
                    source="watch",
                    model=self.model,
                    tokens=turn.tokens,
                    cost=turn.cost,
                    retries=turn.retries,
                    price=typed_price(self.session.consent, self.model),
                ),
            )
            if turn.retries:
                notes.append(retried_line(self.model, turn.retries))
            if note:
                notes.append(note)
        notes.extend(spend_commands(self.session.root, turn.commands, source="watch"))
        if notes:
            self.session.notes = (*self.session.notes, *notes)

    def on_worker_state_changed(self, event: Worker.StateChanged) -> None:
        if event.worker.group == "display":
            self._read_done(event)
            return
        if event.worker.group == "steps":
            if event.state is WorkerState.SUCCESS and event.worker.result is not None:
                self.session.steps = event.worker.result
                # Home alone: the step's facts feed nothing else, and a full
                # render here, at whatever moment the worker ends, rebuilt the
                # Phases pane's rows under a person (or a test) reading them.
                self._render_home()
            return
        if event.worker.group != "pipeline":
            return
        tier = Tier(event.worker.name)
        said: str | None = None
        picked: Turn | None = None
        if event.state is WorkerState.SUCCESS:
            if tier is Tier.LOOK:
                self.session.on_look_done(event.worker.result)
                self._spend_look(event.worker.result)
                self._count_instructions()
                self._maybe_auto_run()
                # A sealing, a removal or a rewritten goal: the open Sealed
                # tab lists what is sealed now.
                if self.session.screen == "sealed":
                    self._read_shown()
            elif tier is Tier.CHAT:
                self.session.on_chat_done(event.worker.result)
                self._spend_chat(event.worker.result)
                self.session.today = ledger.today(self.session.root)
                if event.worker.result.picked is not None:
                    picked = event.worker.result
            elif tier is Tier.COMMAND:
                said = self._talk_done(event.worker.result)
            else:
                self.session.on_check_done(event.worker.result)
                self.session.today = ledger.today(self.session.root)
                self._count_instructions()
                self._read_steps()
                # The check left a history entry and ledger lines: an open
                # History tab reads them again; an open Sealed tab, the goal
                # the check read.
                if self.session.pane == "history" or self.session.screen == "sealed":
                    self._read_shown()
        elif event.state is WorkerState.ERROR:
            self.session.on_error(tier, event.worker.error)
            if tier is Tier.COMMAND:
                said = self._talk_done(None)
        elif event.state is not WorkerState.CANCELLED:
            return  # pending, running
        following = self.session.after(tier)
        self._render()
        self._start(following)
        if picked is not None:
            # The action the chat picked, once its turn is over and the
            # window idle; never over a run already started.
            if following is None:
                self._start_picked(picked)
            else:
                self.session.transcript += (("info", PICK_BUSY),)
                self._render()
        if said is not None:
            # After the look that follows has started: a start clears the
            # status line's word, and this one answers the conversation.
            self.session.said = said
            self._render()

    def _read_steps(self) -> None:
        """Home's *Next step* facts read again after a check (`cli.step_facts`),
        on a worker of their own: a look reads them otherwise, and none
        follows a check. Free: a walk and a stat, the agents' figures only
        where theirs is the row. Never a verdict."""
        session = self.session
        if not self.is_running:
            return
        work = partial(
            step_facts,
            session.root,
            None,
            session.inputs,
            session.report,
            behind=session.behind,
            checked_walk=session.checked_walk,
            checked_at=session.run_at,
        )
        self.run_worker(work, name="steps", group="steps", thread=True, exclusive=True, exit_on_error=False)

    def _talk_done(self, code: int | None) -> str | None:
        """A conversation ended -- its exit code, or None for a bug, which
        `on_error` kept. What it may have written is read again: the trust
        file's answers now, which hold from here on (`_follow_answers`), and
        the open tab of History or Settings; the look that follows
        (`Session.on_talk_done`) reads the rest. Returns what the status
        line says of the answers that changed, if any did. A Health tab the
        probe's run handed its checks keeps them: read again, it would show
        the offline ones instead."""
        talked, where = self.session.talked, self.session.talking
        if self.session.talking is not None:
            self.session.on_talk_done(code)
        self._bridge = None
        self._refresh_consent()
        said = self._follow_answers()
        kept = where == "health" and talked is not None and talked.handed
        if where == "guide":
            # The guide ended -- set up, not now, or n -- and Home follows it.
            self.session.guided = self.session.consent.set_up
            self.session.talks.pop("guide", None)
            self.session.pane = "home"
            self._render()
            self.query_one("#sidebar", ListView).index = PANE_IDS.index("home")
            self.call_after_refresh(self._focus_screen)
            return said
        if self.session.pane in ("history", "settings") and not (kept and self.session.screen == "health"):
            self._read_shown()
        if where == "home":
            # Home's rows come back with the highlight on the Next step.
            self._home_top = True
        counted = (
            where == self.session.screen
            and talked is not None
            and talk_shown(self.session, where) is talked
            and bool(talked.result_counts())
        )
        if counted and not isinstance(self.focused, (AskField, QuitField)) and not self._menu_focused():
            # Its result has count lines on screen: focus on them, the last
            # marked, so Enter opens what `--details` would have shown.
            self.call_after_refresh(self._focus_counts, where)
        elif isinstance(self.focused, AnswerField) or self.focused is None or self._in_lines_of(where):
            self.call_after_refresh(self._focus_screen)
        return said

    def _in_lines_of(self, screen: str | None) -> bool:
        """Is focus in the lines of `screen`'s conversation, where it was held
        while it ran?"""
        focused = self.focused
        talk = None if screen is None else self._conversation(screen)
        return isinstance(focused, Transcript) and talk is not None and focused.parent is talk

    def _toggle_wrote(self, key: object) -> bool:
        """Enter on the Report tab's line `key`: when it is a claim the model's
        sentence belongs to (`views.wrote_keys`), that sentence beneath it,
        opened or closed, and True; else False, and Enter folds as before."""
        if not isinstance(key, tuple) or key not in wrote_keys(self.session.report):
            return False
        if key in self._wrote:
            self._wrote.discard(key)
        else:
            self._wrote.add(key)
        # Rebuilt; the cursor back on the claim once the tree has its lines,
        # and the sentence opened beneath it scrolled into view.
        self._render_body()
        self.call_after_refresh(self._show_wrote, key)
        return True

    def _show_wrote(self, key: tuple) -> None:
        if not self.is_running:
            return
        widget = self.query_one("#lines", Outline)
        node = next((each for each in _walk_tree(widget.root) if each.data == key), None)
        if node is None:
            return
        widget.move_cursor(node)
        if key in self._wrote and node.children:
            widget.scroll_to_node(node.children[-1], animate=False)

    def _focus_counts(self, screen: str) -> None:
        if not self.is_running or self.session.screen != screen:
            return
        talk = self._conversation(screen)
        if talk is None:
            self._focus_screen()
            return
        talk.query_one(".said", Transcript).focus()

    def _follow_answers(self) -> str | None:
        """`samt setup`'s answers as just read, from now on: whether the test
        commands run and how long each may take -- beside `--run-tests` and
        `--timeout` as typed at launch, which a later answer never lowers,
        as `cli.consent_for` and `setup.timeout_for` decide at launch -- and
        the model a question goes to, on the ask field's frame before it is
        paid. Returns the status line's word for what changed."""
        consent = self.session.consent
        now = (self._typed_run_tests or consent.run_tests, timeout_for(consent, self._typed_timeout))
        said = answers_said((self.session.run_tests, self._timeout), now)
        self.session.run_tests, self._timeout = now
        model = resolve_model(root=self.session.root)
        if model != self.model:
            self.model = model
        self.session.asks = asks_words(model, selected(self.session.root).base_url)
        return said

    def _read_done(self, event: Worker.StateChanged) -> None:
        """A tab's read came back: its lines replace what the tab showed. A
        read that raised is a bug in Samt: said on the tab, kept for stderr,
        and the window keeps working."""
        tab = event.worker.name
        if event.state is WorkerState.SUCCESS:
            self.session.on_read(tab, event.worker.result)
        elif event.state is WorkerState.ERROR:
            self.session.crashes.append("".join(traceback.format_exception(event.worker.error)))
            self.session.read[tab] = (READ_FAILED,)
            if tab == "runs":
                self.session.history, self.session.history_read, self.session.opened_run = None, True, None
            if tab == "sealed":
                self.session.sealed = None
        else:
            return  # pending, running, or replaced by a newer read
        # A read can come back while the window closes, its screens already
        # gone: what it brought is in the session, and there is no focus to
        # read and nothing to draw it on (`_render`'s rule). Found under load:
        # `ScreenStackError` at a test's exit.
        if not self.is_running:
            return
        focused = self.focused
        self._render()
        # Focus was in the tab's lines while they said "reading...": it
        # follows to what the tab shows now (the table, once there are runs).
        if focused is None or focused.id in ("history-scroll", "runs"):
            if self.session.screen == tab:
                self.call_after_refresh(self._focus_screen)

    # -- the screen --

    def _render(self) -> None:
        # A worker or a focus change can land while the window closes, its
        # widgets already gone: what it brought is in the session, and there is
        # nothing left to draw it on. Found under load: a traceback at quit.
        if not self.is_running:
            return
        session = self.session
        screen = session.screen
        main = screen == "report"
        self.query_one("#header", Static).update(paint(header(session)))
        self.query_one("#right", Static).update(
            Text("   ").join(paint(part) for part in header_right(session) if part)
        )
        warned = alerts(session)
        alerts_widget = self.query_one("#alerts", Static)
        alerts_widget.set_class(bool(warned), "-shown")
        alerts_widget.update(painted(warned))
        for item in self.query(SideItem):
            item.set_class(item.pane == session.pane, "-open")
        self.query_one("#panes", ContentSwitcher).current = f"pane-{session.pane}"
        self.screen.set_class(session.pane == "guide", "-guide")
        self._render_titles()
        self._render_home()
        self._render_next()
        self._render_history()
        self._render_settings()
        self._render_pane_rows()
        self.query_one("#agents", Static).update("\n".join(pane_lines(session, "agents")))
        self._render_overview()
        lines = summary(session)
        summary_widget = self.query_one("#summary", Static)
        summary_widget.set_class(bool(lines), "-shown")
        summary_widget.update(painted(lines))
        shout = banner(session)
        banner_widget = self.query_one("#banner", Static)
        banner_widget.set_class(bool(shout), "-shown")
        banner_widget.update(painted(shout))
        self._render_body()
        self._render_observations()
        self._render_report_rows()
        self._render_sealed()
        asked_here = session.asked_here
        chat = self.query_one("#chat", VerticalScroll)
        chat.set_class(bool(session.transcript) and not asked_here, "-shown")
        self.query_one("#transcript", Static).update(transcript_text(session))
        chat.scroll_end(animate=False)
        askrow = self.query_one("#askrow")
        # While a command runs on the pane shown, the status row steps aside
        # with the ask row (the question's row says what it is doing), so a
        # paid question's four items stay on screen at 80 by 24; never on
        # the guide, whose status row is its own.
        status_off = asked_here and session.pane != "guide"
        if askrow.has_class("-off") != asked_here or self.query_one("#status").has_class("-off") != status_off:
            askrow.set_class(asked_here, "-off")
            self.query_one("#status").set_class(status_off, "-off")
            # The pane grows or shrinks by the ask row once the layout has
            # moved: the conversation's rows are counted again then.
            self.call_after_refresh(self._render_talks)
        self._draw_status()
        self._draw_hints()
        self._render_talks()
        self._render_setup_rows()
        self._render_measure_rows()
        self._render_hooks()
        self.query_one("#quitrow").set_class(session.quitting, "-shown")
        if session.quitting:
            self.query_one("#quit-ask", Static).update("\n".join(quit_rows(session.quit_chosen)))
        waiting_in =pane_of(session.talking) if session.waiting is not None and session.talking else None
        for item in self.query(SideItem):
            item.waiting(item.pane == waiting_in)
        self.query_one("#body").set_class(not main, "-hidden")
        self.query_one("#derived").set_class(screen in DERIVED, "-shown")
        if screen == "tree":
            self._render_tree()
        elif screen in DERIVED:
            self._render_view()
        self.call_after_refresh(self._refresh_peek)

    def _text_width(self, width: int | None = None) -> int:
        """The cells a tab's lines may use: the pane less its padding and a
        scrollbar's column."""
        return pane_width(self.size.width if width is None else width) - 1

    def _render_observations(self, width: int | None = None) -> None:
        """The Report tab's section of the investigator's observations
        (`observed`), under the outline in its own widget: broken at the
        pane's width, the line each cites kept whole (`observations_text`)."""
        lines = observed(self.session) if self.session.screen == "report" else []
        self.query_one("#observations").set_class(bool(lines), "-shown")
        self.query_one("#observations-text", Static).update(observations_text(lines, self._text_width(width)))
        noted = check_notes(self.session) if self.session.screen == "report" else []
        self.query_one("#check-notes").set_class(bool(noted), "-shown")
        shown = [NOTES_TITLE, *reflowed([f"  {line}" for line in noted], self._text_width(width))] if noted else []
        self.query_one("#check-notes-text", Static).update(Text("\n".join(shown)))

    def _render_report_rows(self) -> None:
        """The Report tab's run rows (`run_rows`), rebuilt only when they
        changed -- the price of `shift+c` moves with the goal -- the highlight
        kept where it was."""
        rows = run_rows(self.session)
        widget = self.query_one("#report-rows", ReportRows)
        widget.set_class(bool(rows) and self.session.screen == "report", "-shown")
        if rows == self._report_rows:
            return
        self._report_rows = rows
        index = widget.index
        widget.clear()
        if not rows:
            return
        widget.extend(TodoItem(row, 2, 0, opinion=False) for row in rows)
        widget.index = min(index or 0, len(rows) - 1)
        self._relit(widget)

    def _render_sealed(self, width: int | None = None) -> None:
        """The Sealed tab: its lines (`sealed_lines`) broken at the pane's
        width, then its rows (`sealed_todos`), rebuilt only when they changed,
        the highlight kept where it was; shown on that tab alone."""
        session = self.session
        self.query_one("#sealed").set_class(session.screen == "sealed", "-shown")
        lines = reflowed(sealed_lines(session), self._text_width(width), session.read_breaks)
        self.query_one("#sealed-text", Static).update(Text("\n".join(lines)))
        rows = sealed_todos(session)
        if rows == self._sealed_rows:
            return
        self._sealed_rows = rows
        widget = self.query_one("#sealed-rows", ListView)
        index = widget.index
        widget.clear()
        if not rows:
            return
        number = max(len(row.number) for row in rows)
        widget.extend(TodoItem(row, 2, number, opinion=False) for row in rows)
        widget.index = min(index or 0, len(rows) - 1)
        self._relit(widget)

    def _render_pane_rows(self) -> None:
        """The Agents pane's, the Next pane's and the Health tab's rows (item 7
        of the plan), each rebuilt only when it
        changed -- the Agents row says `again` once a result is stored -- the
        highlight on its first row; the Health tab's shown on that tab alone."""
        session = self.session
        self.query_one("#health-rows").set_class(session.screen == "health", "-shown")
        for widget_id, rows in (
            ("#agents-rows", agents_rows(bool(session.findings))),
            ("#next-rows", next_rows()),
            ("#health-rows", health_rows()),
        ):
            if self._pane_rows.get(widget_id) == rows:
                continue
            self._pane_rows[widget_id] = rows
            widget = self.query_one(widget_id, ListView)
            widget.clear()
            widget.extend(TodoItem(row, 0, 0, opinion=False) for row in rows)
            widget.index = 0
            self._relit(widget)

    def _render_next(self, width: int | None = None) -> None:
        """Next: `samt next`'s store and what it could name (`next_lines`),
        broken at the pane's width."""
        lines = pane_lines(self.session, "next")
        self.query_one("#next", Static).update(Text("\n".join(reflowed(lines, self._text_width(width), self.session.read_breaks))))

    def _render_settings(self, width: int | None = None) -> None:
        """Settings: the open tab's lines (`tab_lines`), broken at the pane's width."""
        lines = tab_lines(self.session, self.session.settings_tab)
        self.query_one("#settings", Static).update(Text("\n".join(reflowed(lines, self._text_width(width), self.session.read_breaks))))

    def _render_history(self, width: int | None = None) -> None:
        """History: on Runs with runs read and none opened, the command's
        table with its rows as a list -- rebuilt only when the read changed,
        the highlight kept, the newest run highlighted the first time; else
        the open tab's lines (`tab_lines`), broken at the pane's width. The
        criterion's field shows on its tab alone."""
        session = self.session
        fits = self._text_width(width)
        table = self._runs_table()
        self.query_one("#runs-table").display = table
        criterion = session.history_tab == "criterion"
        self.query_one("#criterion").display = criterion
        self.query_one("#criterion-ask").display = criterion
        self.query_one("#history-scroll").display = not table
        if not table:
            lines = tab_lines(session, session.history_tab)
            # On Criterion the question stands above the field; the timeline beneath it.
            self.query_one("#history", Static).update(painted(reflowed(lines[2:] if criterion else lines, fits, session.read_breaks)))
            return
        runs = session.history
        assert runs is not None
        self.query_one("#runs-head", Static).update(painted(runs.head))
        self.query_one("#runs-below", Static).update(painted(reflowed(runs.tail, fits, session.read_breaks)))
        self.query_one("#runs-tail").display = bool(runs.tail)
        if runs is self._runs:
            return
        widget = self.query_one("#runs", ListView)
        index = widget.index if self._runs is not None else None
        self._runs = runs
        widget.clear()
        widget.extend(
            RunItem(at, row.row, paint(row.row) if len(row.row) > fits else None) for at, row in enumerate(runs.rows)
        )
        last = len(runs.rows) - 1
        widget.index = last if index is None else min(index, last)

    def _render_talks(self) -> None:
        """Each conversation widget: the conversation its screen holds -- Home,
        or the Settings tab open -- its lines, and the question pinned under
        them with its field when one waits. While one runs on Home it has the
        pane: init's and the draft's screens are the longest, and a paid
        question's four items are all on screen above it, where Home's rows,
        which do nothing meanwhile, would push them off at 80 by 24. So does
        one on the Hooks tab, while that tab is open: the files an install
        would write are listed above its question. And so does one on the
        Agents pane: its four items are the longest of a paid question; one
        on the Next pane, whose instructions are shown whole above their
        question; one on the Report tab, `samt check --deep`'s, with the tab
        row too; and the probe's on the Health tab."""
        if not self.is_running:
            return
        session = self.session
        whole = session.talking == "home"
        self.query_one("#pane-home").set_class(whole, "-talking")
        self.query_one("#talk-home", Conversation).set_class(whole, "-whole")
        hooks = session.talking in ("hooks", "health", "measure", "setup") and session.settings_tab == session.talking
        self.query_one("#pane-settings").set_class(hooks, "-talking")
        self.query_one("#talk-settings", Conversation).set_class(hooks, "-whole")
        agents = session.talking == "agents"
        ran = ran_shown(session)
        self.query_one("#pane-agents").set_class(agents, "-talking")
        agents_pane = self.query_one("#pane-agents")
        if agents_pane.has_class("-ran") != ran:
            agents_pane.set_class(ran, "-ran")
            # The row beneath the run is displayed only from here: its height
            # is counted again once the layout has moved, as the ask row's is.
            self.call_after_refresh(self._render_talks)
        self.query_one("#pane-agents").set_class(
            not agents and not ran and talk_shown(session, "agents") is not None, "-both"
        )
        self.query_one("#talk-agents", Conversation).set_class(agents or ran, "-whole")
        writing = session.talking == "next"
        self.query_one("#pane-next").set_class(writing, "-talking")
        self.query_one("#talk-next", Conversation).set_class(writing, "-whole")
        investigating = session.talking in ("report", "sealed") and session.tab == session.talking
        self.query_one("#pane-phases").set_class(investigating, "-talking")
        self.query_one("#talk-report", Conversation).set_class(investigating, "-whole")
        guiding = session.pane == "guide"
        self.query_one("#talk-guide", Conversation).set_class(True, "-whole")
        bare = ("agents", "next", "report", "sealed", "guide")
        for widget_id, screen in (
            ("#talk-guide", "guide"),
            ("#talk-home", "home"),
            ("#talk-report", session.tab),
            ("#talk-settings", session.settings_tab),
            ("#talk-agents", "agents"),
            ("#talk-next", "next"),
        ):
            widget = self.query_one(widget_id, Conversation)
            talked = talk_shown(session, screen)
            widget.set_class(talked is not None, "-shown")
            if talked is None:
                continue
            asking = talked.pinned if session.talking == screen else None
            # Running here with no question waiting: the question's row stays,
            # saying what the command does, in the ask row's place.
            working = asking is None and session.talking == screen
            shown = talked.shown()
            # Broken at the pane's width under each line's own column (`reflowed`).
            fits = self._text_width() - 2
            if asking is not None:
                # A question leaves room beside it for what is typed; a
                # choice's last row types nothing there, and keeps the width.
                *above, asking = prompt_lines(asking, fits) if not talked.choices else [asking]
                shown = [*shown[:-1], *above]
            said = widget.query_one(".said", VerticalScroll)
            whole_here = (
                (guiding and screen == "guide")
                or (whole and screen == "home")
                or (hooks and screen == session.talking)
                or ((agents or ran) and screen == "agents")
                or (writing and screen == "next")
                or (investigating and screen == session.talking)
            )
            # Once it ended, its count lines are marked and what is kept
            # beneath an open one is drawn under it (`conversation_rows`).
            rows = conversation_rows(talked, fits) if asking is None else None
            drawn = (tuple(shown), fits, asking, whole_here)
            folded = (tuple(rows or ()), talked.selected)
            changed = drawn != widget.drawn
            moved = folded != widget.folded
            if changed or moved:
                widget.drawn, widget.folded = drawn, folded
                if screen == "guide":
                    # The guide's screens stand alone: no command line above them.
                    body = [row.text for row in rows[1:]] if rows is not None else reflowed(shown[1:], fits, talked.breaks)
                    widget.query_one(".transcript", Static).update(Text("\n".join(body)))
                else:
                    widget.query_one(".transcript", Static).update(transcript_rows(rows, talked.selected) if rows is not None else self._plain_talk(shown, fits, talked))
            # No taller than the pane lets the conversation be, so the lines it
            # scrolls to are the lines on screen: the four items above a
            # question, the result section's last line once it ends.
            # Once the agents' run ended with the pane, its row is under it.
            below = self.query_one("#agents-rows").outer_size.height or 1 if ran and screen == "agents" else 0
            said.styles.max_height = talk_rows(
                widget.parent.size.height if widget.parent else 0,
                asking is not None or working,
                whole_here,
                bare=whole_here and screen in bare,
                below=below,
            )
            # Anchored, not scrolled once: the last line stays in view through
            # what moves after -- the question's row going, the rows above
            # rebuilt. Only for new lines: a redraw with none leaves a person
            # reading back where they are.
            if changed:
                said.anchor()
            elif moved and rows is not None:
                # A count line opened, closed or moved to: it stays in view,
                # where the last line held before.
                said.anchor(False)
                at = next((y for y, row in enumerate(rows) if row.count is not None and row.count == talked.selected), None)
                if at is not None:
                    beneath = 0
                    while at + 1 + beneath < len(rows) and rows[at + 1 + beneath].of == talked.selected:
                        beneath += 1
                    opened = any(row.kept for row in rows[at + 1 : at + 1 + beneath])
                    # The line and what opened beneath it, the line first
                    # where both do not fit.
                    region = Region(0, at, 1, 1 + beneath)
                    # After the lines' own layout, so a fold opened at the
                    # end has the room to be scrolled to.
                    assert isinstance(said, Transcript)
                    said.pending = (region, opened)
                    said.call_after_refresh(said.scroll_pending)
            widget.query_one(".question").set_class(asking is not None or working, "-shown")
            if working:
                said_first = f"{session.said}  " if session.said else ""
                # On the guide its status row says what it is doing (`guide_status`).
                words = "" if screen == "guide" else said_first + (running_words(session) or working_words(session))
                widget.query_one(".prompt", Static).update(Text(words, style=SECONDARY))
            else:
                widget.query_one(".prompt", Static).update(Text(asking or ""))
            widget.query_one(".answer").set_class(working or talked.secret, "-off")
            widget.query_one(".hidden").set_class(working or not talked.secret, "-off")

    @staticmethod
    def _plain_talk(shown: list[str], fits: int, talked: "Talked") -> Text:
        """A conversation's lines with nothing marked: while it runs, or asks."""
        text = Text(shown[0], style=SECONDARY)
        for line in reflowed(shown[1:], fits, talked.breaks):
            text.append("\n")
            text.append(Text(line))
        return text

    def _render_setup_rows(self) -> None:
        """The Setup tab's rows that start a command (`views.setup_rows`),
        rebuilt only when they changed; shown on that tab alone."""
        widget = self.query_one("#setup-rows", ListView)
        widget.set_class(self.session.screen == "setup", "-shown")
        rows = setup_rows(self.session.consent.paused, self.session.consent.set_up)
        if rows == self._setup_rows:
            return
        self._setup_rows = rows
        index = widget.index
        widget.clear()
        widget.extend(TodoItem(row, 2, 0, opinion=False) for row in rows)
        widget.index = min(index or 0, len(rows) - 1)
        self._relit(widget)

    def _render_measure_rows(self) -> None:
        """The Measure tab's rows that start `samt measure` (`views.measure_rows`),
        built once; shown on that tab alone."""
        widget = self.query_one("#measure-rows", ListView)
        widget.set_class(self.session.screen == "measure", "-shown")
        if not self._measure_rows:
            built = measure_rows()
            self._measure_rows = True
            widget.extend(TodoItem(row, 2, 0, opinion=False) for row in built)
            widget.index = 0

    def _render_hooks(self, width: int | None = None) -> None:
        """The Hooks tab under bare `samt hooks`' lines (`hooks_below`): the
        rows that install and remove the hooks, or the install's list of
        coding agents in their place while it is open; on that tab alone."""
        session = self.session
        here = session.screen == "hooks"
        choosing = session.choosing is not None
        fits = self._text_width(width)
        self.query_one("#hooks-rows").set_class(here and not choosing, "-shown")
        self.query_one("#agents-ask").set_class(here and choosing, "-shown")
        self.query_one("#hooks-agents").set_class(here and choosing, "-shown")
        rows = self.query_one("#hooks-rows", ListView)
        if not self._hooks_rows:
            built = hooks_rows()
            self._hooks_rows = True
            rows.extend(TodoItem(row, 2, 0, opinion=False) for row in built)
            rows.index = 0
        if session.choosing is None:
            return
        self.query_one("#agents-ask", Static).update(Text("\n".join(reflowed(["", AGENTS_ASK], fits))))
        agents = self.query_one("#hooks-agents", AgentList)
        names = [name for name, _, _ in session.choosing]
        lines = agent_lines(session.choosing, session.ticked)
        items = [item for item in agents.children if isinstance(item, AgentItem)]
        if [item.agent for item in items] != names:
            agents.clear()
            agents.extend(AgentItem(name, line) for name, line in zip(names, lines))
            agents.index = 0
            return
        for item, line in zip(items, lines):
            item.show(line)

    def _render_home(self) -> None:
        """Home: the status over its rows (`views.home`). The rows are rebuilt
        only when they changed, the highlight kept where it was and never on
        a title."""
        # The steps worker can end while the window closes, its screens
        # already emptied (`_render`'s rule): the facts are in the session.
        if not self.is_running:
            return
        words, status, items = home(home_facts(self.session))
        self.query_one("#home", Static).update(status_renderable(words, status))
        top, self._home_top = self._home_top, False
        if items == self._home:
            widget = self.query_one("#todo", ListView)
            if top:
                self._to_top(widget)
                return
            # A highlight that landed before its row was laid out leaves the
            # row unlit (a race, seen in test_keyboard since before 2026-11-16):
            # light it on the next render rather than never.
            current = widget.highlighted_child
            if isinstance(current, TodoItem) and current.todo.press() and not current._lit:
                self._relit(widget)
            return
        self._home = items
        widget = self.query_one("#todo", ListView)
        index = widget.index
        current = widget.highlighted_child
        # The row Enter ran is gone (the sync it did is done): the highlight
        # goes to the first row, the Next step, never to the row that slid
        # into its place, which scrolled the Next step off a short pane (a
        # trial of 2026-11-21).
        gone = isinstance(current, TodoItem) and current.todo not in items
        built = home_items(items)
        widget.clear()
        widget.extend(built)
        enabled = [at for at, item in enumerate(built) if not item.disabled]
        if top or gone:
            widget.index = enabled[0] if enabled else None
            self._to_top(widget)
            return
        widget.index = (index if index in enabled else enabled[0]) if enabled else None
        self._relit(widget)

    def _to_top(self, widget: ListView) -> None:
        """Home's list on its first row, scrolled to its top, so the *Next
        step* row and its title are on screen above whatever a command's
        transcript under them takes."""
        enabled = [at for at, item in enumerate(widget.children) if isinstance(item, ListItem) and not item.disabled]
        if enabled:
            widget.index = enabled[0]
        self._relit(widget)
        self.call_after_refresh(lambda: widget.scroll_home(animate=False) if self.is_running else None)

    def _relit(self, widget: ListView) -> None:
        """Once a list rebuilt with `clear` and `extend` is laid out: its
        highlight on the row its index names, and that row's line under it
        (`TodoItem.show`). The index was set while the rows `clear` removes
        were still among the list's nodes, so it highlighted one of them and
        the new row at that index stayed unlit, its line undrawn."""

        def again() -> None:
            if not self.is_running:
                return
            current = widget.highlighted_child
            for child in widget.children:
                if isinstance(child, ListItem):
                    child.highlighted = child is current
                if isinstance(child, TodoItem):
                    child.show(child is current)

        self.call_after_refresh(again)

    # -- the overview and the derived views --
    #
    # `views.py` lines from `Session.report` and `Session.inputs`, styled by
    # part kind like the tree's labels. The width is the only thing the window
    # adds, and it decides how many cells a bar gets, never a number on it.

    def _render_titles(self, width: int | None = None) -> None:
        """Each pane's title line; the Phases pane's is its tab row, cut to
        the pane's width."""
        width = self.size.width if width is None else width
        narrow = width < RAIL_COLUMNS
        for row in self.query(TabRow):
            row.update(tab_row(self.session.tab_of(row.pane), pane_width(width), row.has_focus, narrow, pane=row.pane))
        for pane in PANE_IDS:
            if pane not in PANE_TABS:
                self.query_one(f"#title-{pane}", Static).update(pane_title(pane, narrow))

    def _render_overview(self, width: int | None = None, height: int | None = None) -> None:
        """The phase lines and the goal-wide bar above the banner: on the
        Report tab; compact when the window is short; hidden elsewhere."""
        width = pane_width(self.size.width if width is None else width)
        height = self.size.height if height is None else height
        session = self.session
        lines: list[Line] = []
        if session.screen == "report":
            lines = overview(session.report, session.inputs, width, compact=height < SHORT_ROWS)
        widget = self.query_one("#overview", Static)
        widget.set_class(bool(lines), "-shown")
        widget.update(_lines_text(lines))
        self.query_one("#rule-overview").set_class(bool(lines), "-shown")

    def _render_view(self, width: int | None = None) -> None:
        width = pane_width(self.size.width if width is None else width)
        session = self.session
        screen = session.screen
        derived = self.query_one("#derived")
        if screen == "distance":
            derived.set_class(False, "-rows")
            lines = self._distance(width)
            self.query_one("#view", Static).update(_lines_text(lines))
            return
        derived.set_class(True, "-rows")
        head, rows = self._list_screen()
        self.query_one("#view", Static).update(_lines_text(head))
        self._render_rows(rows, width - 2)

    def _distance(self, width: int) -> list[Line]:
        """The distance view, or what Phases says with no goal (`no_goal`)."""
        session = self.session
        missing = no_goal(session)
        if missing is not None:
            return [((line, "note"),) for line in missing]
        return distance(session.report, session.inputs, width, run_price(session))

    def _list_screen(self) -> tuple[list[Line], list[Item]]:
        """The state or contradiction screen's header and items from the
        session's data, with what the reader opened applied (`views.state`
        lists an open fold's lines after it); with no goal, what Phases
        says then (`no_goal`)."""
        session = self.session
        missing = no_goal(session)
        if missing is not None:
            return [((line, "note"),) for line in missing], []
        judged = None if session.run is None else session.run.inputs
        # The join's case rule is the disk's (`loader.casefolds`), read as
        # the verifier reads it, so a placement on screen is the verifier's.
        casefold = casefolds(session.root)
        if session.screen == "state":
            return state(
                session.report,
                judged,
                session.inputs,
                fold=True,
                opened=frozenset(self._opened),
                price=run_price(session),
                casefold=casefold,
            )
        return contradictions(session.report, judged or session.inputs, run_price(session), casefold=casefold)

    def _render_rows(self, rows: list[Item], width: int) -> None:
        """The items as list items — a two-sided row, a fold, a heading, an
        entry — the rows an open fold lists after it indented under it, the
        cursor kept where it was."""
        widget = self.query_one("#rows", ListView)
        index = widget.index
        items: list[ListItem] = []
        under_fold = False
        for row in rows:
            if isinstance(row, Fold):
                under_fold = ("fold", row.lines[0].index) in self._opened
                items.append(FoldItem(row, under_fold, rule=self.session.report is None))
            elif isinstance(row, Heading):
                under_fold = False
                items.append(HeadingItem(row))
            elif isinstance(row, Entry):
                items.append(EntryItem(row, width))
            else:
                items.append(RowItem(row, width, nested=under_fold))
        widget.clear()
        widget.extend(items)
        if items:
            widget.index = min(index or 0, len(items) - 1)

    # -- what the screen shows, for the chat --

    def screen_text(self) -> str:
        """The current screen as the user sees it, in plain lines: the folded
        stays folded, the trimmed is given whole. Handed to a chat turn so a
        question about "this file" or "this phase" is about what is in front
        of them. Read from the widgets the screen already holds; nothing is
        recomputed and nothing is judged. Nothing at all on a screen no chat
        turn is handed (`chat.WITHHELD`): the Sealed tab's sentences, a
        sealed test's code and its run's output never reach a model."""
        session = self.session
        screen = session.screen
        if screen in WITHHELD:
            return ""
        if screen == "report":
            lines = summary(session) + banner(session)
            lines += _visible(self.query_one("#lines", Outline))
            # The observations apart, under their own title, then the rows.
            seen = observed(session)
            lines += ["", *seen] if seen else []
            noted = check_notes(session)
            lines += ["", NOTES_TITLE, *(f"  {line}" for line in noted)] if noted else []
            rows = run_rows(session)
            lines += ["", *(line for row in rows for line in row.lines())] if rows else []
        elif screen == "tree":
            lines = list(self._built.legend) if self._built is not None else []
            lines += _visible(self.query_one("#tree", Outline))
        elif screen == "distance":
            lines = plain_lines(self._distance(pane_width(self.size.width)))
        elif screen in DERIVED:
            head, rows = self._list_screen()
            lines = rows_text(head, rows)
        else:
            # The stored section is not drawn while the run that stored it
            # has the Agents pane (`ran_shown`): its lines are the run's.
            lines = [] if screen == "agents" and ran_shown(session) else pane_lines(session, screen)
            if screen == "setup":
                rows = setup_rows(session.consent.paused, session.consent.set_up)
                lines += [line for row in rows for line in row.lines()]
            elif screen == "measure":
                lines += [line for row in measure_rows() for line in row.lines()]
            elif screen == "hooks":
                lines += hooks_below(session)
        # The command run here, as the pane shows it: a hidden answer is in
        # no line of it.
        talk = talk_lines(session, screen)
        if talk:
            lines = [*lines, "", *talk]
        # The Agents, Next and Health rows, under the lines and the run, as
        # drawn; none while their command runs, which hides them.
        below = {"agents": agents_rows(bool(session.findings)), "next": next_rows(), "health": health_rows()}.get(screen)
        if below and session.talking != screen:
            lines += ["", *(line for row in below for line in row.lines())]
        return "\n".join(lines)

    # -- the report body: the outline --
    #
    # `views.outline` from `Session.report` and `Session.inputs`, one tree
    # node per report line, painted by the same anchors as the flat body and
    # indented by the tree instead of by its leading spaces. Rebuilt only when
    # the outline differs from the last, with what the reader opened or closed
    # by hand carried over.

    def _render_body(self) -> None:
        report = self.session.report
        if report is not self._wrote_for:
            # A claim's place in another report is another claim.
            self._wrote, self._wrote_for = set(), report
        nodes = outline(report, self.session.inputs, frozenset(self._wrote))
        if nodes == self._outline:
            return
        widget = self.query_one("#lines", Outline)
        defaults = {}
        if self._outline is not None:
            defaults = {node.key: node.open for node in _walk(self._outline) if node.children}
        opened, closed, cursor = self._tree_state(widget, defaults)
        self._outline = nodes
        widget.clear()
        placed: dict[tuple, TreeNode] = {}
        for node in nodes:
            _grow_outline(widget.root, node, opened, closed, placed)
        widget.root.expand()
        if cursor in placed:
            widget.move_cursor(placed[cursor])
        elif placed and widget.cursor_line < 0:
            # A cursor from the first render, so Enter and the peek have a line.
            widget.cursor_line = 0

    # -- the tree screen --
    #
    # Built from `Session.snapshot` and `Session.report` by `tree.build`, and
    # nothing else: the same two objects the header and the body read. Rebuilt
    # only when that build differs from the last, with what the reader opened
    # or closed by hand carried over, so a refresh keeps their place.

    def _render_tree(self) -> None:
        built = build_tree(
            self.session.snapshot,
            self.session.report,
            run_price(self.session),
            casefold=casefolds(self.session.root),
        )
        if built == self._built:
            return
        widget = self.query_one("#tree", Outline)
        defaults = {}
        if self._built is not None:
            defaults = {("dir", d.path): d.expanded_by_default for d in self._built.root.walk()}
        opened, closed, cursor = self._tree_state(widget, defaults)
        self._built = built
        self.query_one("#legend", Static).update("\n".join(built.legend))
        widget.reset(label_text(built.root.parts()), ("dir", ""))
        nodes: dict[tuple[str, str], TreeNode] = {("dir", ""): widget.root}
        _grow(widget.root, built.root, opened, closed, nodes)
        widget.root.expand()
        if cursor in nodes:
            widget.move_cursor(nodes[cursor])

    def _tree_state(
        self, widget: Tree, defaults: dict
    ) -> tuple[set, set, tuple | None]:
        """What the reader changed by hand, relative to the last build's
        defaults: nodes opened that default closed, closed that default open —
        and where the cursor is. Empty defaults mean there was no last build."""
        opened: set = set()
        closed: set = set()
        if not defaults:
            return opened, closed, None

        def walk(node: TreeNode) -> None:
            key = node.data
            if node.parent is not None and key is not None and node.allow_expand:
                default = defaults.get(key, False)
                if node.is_expanded and not default:
                    opened.add(key)
                if not node.is_expanded and default:
                    closed.add(key)
            for child in node.children:
                walk(child)

        walk(widget.root)
        cursor = widget.cursor_node.data if widget.cursor_node is not None else None
        return opened, closed, cursor


def _displayed(widget: Widget) -> bool:
    """Is `widget` on screen: it and every container above it displayed?"""
    node: object = widget
    while isinstance(node, Widget):
        if not node.display:
            return False
        node = node.parent
    return True


def _plain(content: object) -> str:
    """A widget's content as the plain text it draws: a string or a `Text`
    as it is, anything else (a table, a padding) rendered without colour."""
    if isinstance(content, str):
        return content
    if isinstance(content, Text):
        return content.plain
    console = Console(file=io.StringIO(), width=WIDTH * 2, color_system=None, legacy_windows=False)
    console.print(content)
    return "\n".join(line.rstrip() for line in console.file.getvalue().splitlines()).strip()


def _walk(nodes: Iterable[Node]) -> Iterable[Node]:
    for node in nodes:
        yield node
        yield from _walk(node.children)


def _walk_tree(node: TreeNode) -> Iterable[TreeNode]:
    """Every node of a widget's tree under `node`, in order."""
    for child in node.children:
        yield child
        yield from _walk_tree(child)


def _visible(tree: Outline) -> list[str]:
    """The lines a reader can see in a tree, indented by depth: a folded
    node is its one line and nothing under it."""
    out: list[str] = []

    def walk(node: TreeNode, depth: int) -> None:
        for child in node.children:
            out.append("  " * depth + child.label.plain)
            if child.is_expanded:
                walk(child, depth + 1)

    walk(tree.root, 0)
    return out


def _grow_outline(
    parent: TreeNode,
    node: Node,
    opened: set,
    closed: set,
    placed: dict[tuple, TreeNode],
) -> None:
    """One outline node and everything under it as tree nodes. The label is
    the report line painted at its full width — the pattern anchors need the
    indentation — then sliced past that indentation, so the tree's guides
    carry it instead of the text carrying it twice."""
    indent = len(node.line) - len(node.line.lstrip(" "))
    label = paint(node.line)[indent:]
    if node.children:
        expand = (node.open and node.key not in closed) or node.key in opened
        child = parent.add(label, data=node.key, expand=expand)
        for sub in node.children:
            _grow_outline(child, sub, opened, closed, placed)
    else:
        child = parent.add_leaf(label, data=node.key)
    placed[node.key] = child


def _grow(
    parent: TreeNode,
    node: Dir,
    opened: set,
    closed: set,
    nodes: dict[tuple[str, str], TreeNode],
) -> None:
    """One directory's children as tree nodes, in `tree.py`'s order. A file with
    marks opens to one line per claim (the verdict, the criterion, the
    statement) and, under a claim, the verifier's detail for every check on
    that file that did not pass."""
    for sub in node.dirs:
        key = ("dir", sub.path)
        expand = (sub.expanded_by_default and key not in closed) or key in opened
        child = parent.add(label_text(sub.parts()), data=key, expand=expand)
        nodes[key] = child
        _grow(child, sub, opened, closed, nodes)
    for file in node.files:
        key = ("file", file.path)
        if not file.marks:
            nodes[key] = parent.add_leaf(label_text(file.parts()), data=key)
            continue
        child = parent.add(label_text(file.parts()), data=key, expand=key in opened)
        nodes[key] = child
        for mark in file.marks:
            if not mark.failed:
                child.add_leaf(label_text(mark.parts()))
                continue
            claim = child.add(label_text(mark.parts()), expand=True)
            for detail in mark.failed:
                claim.add_leaf(label_text(((f"- {detail}", "detail"),)))


def _lines_text(lines: Iterable[Line]) -> Text:
    return Text("\n").join(label_text(line) for line in lines)
