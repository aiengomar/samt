"""`samt setup`: the questions, asked once per project, and what the answers do.

Four answers — the mode, whether to run the project's tests, whether to install
the hooks, and a daily spend limit — and, on a provider that sends no price
with its responses, a fifth: the price, two numbers per million tokens for
the provider and model selected when setup ran, which the limit is then
counted in. Recorded by `trust.save` and read by every other command. Four
rules (docs/boundaries/consent.md):

**A terminal asks; anything else may only lower.** `interactive()` is true
only with a tty on both stdin and stdout. Without one nothing is asked and a
flag may only lower what is recorded -- a lower mode, a lower limit,
run-tests off, hooks off -- while a flag left out keeps the current answer;
raising anything (`raises`) is refused naming every raise at once, with
nothing written, because a coding agent's shell has no terminal and must not
be able to grant itself a budget. Nothing here can hang a pipe or a CI job. A
folder never set up is Manual, so CI runs nothing and spends nothing. `terminal()` is the other question -- a tty on stdin alone: did
a person type this? -- which every paid call asks through `ledger.permit`
(protection 8); the two are kept apart because a person's report may be piped.

**The answers are constrained by the mode.** Manual has no hooks question — a
hook is an automatic check — and an Automatic entry cannot be saved without a
limit (`trust.Consent` refuses to construct one). A `--hooks` typed with
`--mode manual` is refused rather than silently dropped.

**Hooks are installed and removed through `hooks.py`, planned before anything
is written.** A "yes" calls `hooks.plan_install` and a "no" on a project whose
hooks are ours calls `hooks.plan_uninstall`; a refusal there stops the whole
setup with the trust file untouched.

**Where automatic work goes is decided at a terminal, and so is its
price.** At a terminal setup records the destination -- the model, provider
and endpoint a call would go to as it runs, the project's `.env` applied
-- says it back, and seals it beside the answers; off a terminal the
recorded one is kept, whatever the environment names now. Every row,
OpenRouter included: its model id decides which vendor is forwarded the
text. The price is asked only where the provider's row sends no price
(OpenRouter's does, and `--price-in` there is refused), for that
destination. Off a terminal any price is a raise, a price of 0 included: an
agent must not be able to price its row free from its shell. At a terminal
a price of 0 is typed with a confirmation that says the limit will count
nothing -- except for a server on this machine (`loopback`), which is
priced free by default and says so. Automatic is refused without a
destination (`NEEDS_DESTINATION`) and, on a row that sends no price,
without a price (`needs_price`): protection 4's shape, "no Automatic
without a limit", with "and a way to count toward it".

**Where calls go and what key they carry are asked first, at a terminal.**
The provider (`ask_provider`: a screen built from facts the caller
gathers, the default recommended for reasons that are true now) and the
key (`ask_key`: the environment's key is said and nothing asked; a stored
one is kept on Enter; otherwise it is typed with the input hidden,
`read_secret`, and handed to the caller to store). A terminal that cannot
hide input is refused, never echoed. No flag carries a key.

**On a folder not set up, one screen of defaults** (decided 2026-11-10,
the plan, item 1): the guide (`cli.first_run_body`)
shows what one Enter records (`ready`, `ReadyFacts`) in place of the
questions below, and `c` asks them line by line with that screen's answers
as their defaults. The probe is not offered there.

**Five questions, in the order the opening promises** (the plan,
step 4; docs/boundaries/screens.md), on a folder already set up or with a
flag given. At a terminal setup opens with one
screen naming them (`OPENING`), and each question is a progress mark and a
title (`mark`: `2 of 5  Which model on OpenRouter`), its body, and the
question last saying what Enter does: where calls go and the key (1), the
model (2), the mode (3), the tests and their timeout (4), the free checks
(5). The limit and the price are `one more:` where they apply. A question
the environment answers is said under its mark with what answered it, never
asked; a variable that would answer one is said once, in the opening.

No LLM anywhere in this module: it asks, records, and hands the hooks half to
`hooks.py`. `providers` is imported for the row's name and whether it sends a
price -- a table of strings, nothing of the wire.
"""

import os
import sys
import textwrap
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from ipaddress import ip_address
from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import urlsplit

from samt import hooks, screen, sync, trust
from samt.models import COMMAND_TIMEOUT
from samt.providers import DEFAULT, PROVIDERS, STORED, Provider
from samt.trust import LANE_LIMIT as DEFAULT_LANE_LIMIT
from samt.trust import LANE_LIMIT_MAX as MAX_LANE_LIMIT
from samt.trust import LANE_LIMIT_MIN as MIN_LANE_LIMIT
from samt.trust import MODES, NO_LIMIT, Consent, Destination, Mode, Price

if TYPE_CHECKING:
    from samt.measure import Listing  # the list's shape alone; setup imports nothing that reaches a model

FLAGS = {
    "mode": "--mode manual|balanced|automatic",
    "run_tests": "--run-tests or --no-run-tests",
    "hooks": "--hooks or --no-hooks",
    "limit": "--limit USD",
    "timeout": "--timeout SECONDS",
    "price": "--price-in USD --price-out USD (per million tokens)",
    "lanes": "--lanes or --no-lanes",
    "lane_limit": "--lane-limit FILES",
}
"""How each answer is typed when there is no terminal to ask in."""

TIMEOUT_BELOW_ONE = "a timeout is a number of seconds, 1 or above"
LANE_LIMIT_RANGE = "a lane's limit is a number of files, 1 to 999"

LANES_QUESTION = "Watch for drift?"
"""The one question that turns lanes on (decided 2026-12-21): one key, Enter
is yes. The everyday word here; every line after it says off the lane."""

DRIFT_LINE = "count the files changed off a task's own files"
"""The ready screen's `drift` line, where the guide's drift screen was
answered yes."""
LANES_WORDS = (
    "When you approve a samt next instruction, samt counts the files your coding agent changes "
    "outside that task's files and tells you, never the agent, once they pass a limit. Free: no model."
)


def timeout_for(consent: Consent, typed: float | None) -> float:
    """The limit each test command gets on one run: the typed `--timeout`,
    else the answer `samt setup` recorded for the project, else the default.
    Every door asks this -- `samt .`, `samt watch`, `samt mcp`, `samt seal`,
    the pre-commit -- so the limit a person remembered once holds on each
    (2026-10-13, piece 7 of the plan)."""
    if typed is not None:
        return typed
    if consent.timeout is not None:
        return consent.timeout
    return COMMAND_TIMEOUT

HOOKS_IN_MANUAL = "Manual mode has no hooks: a hook is an automatic check. Drop --hooks, or choose balanced or automatic"

BOTH_PRICES = "a price is two numbers: --price-in USD and --price-out USD, per million tokens"
PRICE_BELOW_ZERO = "a price is a number in USD per million tokens, 0 or above"
NO_WIRE = (
    "a price is for a provider and a model, and none is selected here: set a key or SAMT_PROVIDER "
    "(and SAMT_MODEL for a local server), then type the price again"
)
FREE_NOT_CONFIRMED = "a price of 0 was not confirmed; nothing recorded"
LOCAL_FREE = "A local server is free; --price-in and --price-out to say otherwise."
OFF_MACHINE = (
    "A server off this machine is priced like any other provider: type what it costs, "
    "or 0 to have the limit count nothing there."
)
"""Said under the price question's title on the local row: on this machine,
and anywhere else."""

WIDTH = 80
"""The widest line any screen of the first minute prints (2026-10-12): a
beginner reads one idea per line, wrapped between words, never past the
right edge of a plain terminal."""


def wrap(text: str, indent: str = "  ", first: str | None = None) -> str:
    """`text` as lines no wider than `WIDTH`, broken between words only: the
    first line starts with `first` (`indent` when None), the rest with
    `indent`. A path or a model id longer than the width stays whole."""
    return textwrap.fill(
        text,
        width=WIDTH,
        initial_indent=indent if first is None else first,
        subsequent_indent=indent,
        break_long_words=False,
        break_on_hyphens=False,
    )


QUESTIONS = 5
"""The questions the opening promises; the limit and the price are "one more"."""

HOOKS_TITLE = "Automatic checks"
"""The fifth question's title: the checks that run on their own, before a
commit and when a coding agent stops (until 2026-10-26 "The free checks",
under words a new user did not know: pre-commit hook, stop hook)."""


def tests_words(commands: Sequence[str]) -> list[str]:
    """The tests question, in what it gives and what it costs: the goals it
    lets samt check, that it runs the project's own code (so yes only for a
    project you trust), and -- when the goal quotes no test command -- that
    the answer can wait (decided 2026-10-26)."""
    quoted = ", ".join(f"`{command}`" for command in commands[:3])
    if len(commands) > 3:
        quoted += f" and {len(commands) - 3} more"
    lines = [
        "A yes lets samt check the goals that say tests pass"
        + (f": FINAL_RESULT.md quotes {quoted}." if quoted else "."),
        "It runs this project's own code on this machine each time samt checks, so say yes only for a project you trust.",
    ]
    if not commands:
        lines.append("FINAL_RESULT.md quotes no test command yet, so this can wait: no is fine, and samt setup asks again.")
    return lines


def mark(number: int, title: str) -> str:
    """A question's title with its progress mark: `3 of 5  How much samt
    does on its own`. A follow-up (the key, the timeout) has no mark of its
    own (`follow`): each mark is said once."""
    return f"{number} of {QUESTIONS}  {title}"


def follow(title: str) -> str:
    """A follow-up's title (the key after the provider, the timeout after
    the tests), under its question's title, without a number: until
    2026-12-22 it repeated the mark, and `4 of 5` said twice read as a
    count gone wrong (a trial on a real project)."""
    return f"{' ' * len(mark(1, ''))}{title}"


def one_more(title: str) -> str:
    """The title of a question beyond the five, asked only where it applies."""
    return f"one more: {title}"


OPENING = screen.Screen(
    "samt setup: five questions for this project, answered once",
    body=(
        "1  where model calls go, and the key",
        "2  which model",
        "3  how much samt does on its own",
        "4  whether to run your tests",
        "5  automatic checks",
    ),
)
"""Said once, before the first question: what setup asks, one question a
line, in the order it asks. `samt init --write` shows it as its offer, and
setup then does not say it again. The line for a user who sets things in
the environment instead is `EXPERT`, on `samt setup --show` (decided
2026-10-26: it does not belong on a new user's first screen)."""

EXPERT = (
    "SAMT_PROVIDER, SAMT_MODEL and a provider's key variable in the shell or in "
    ".env override these answers; samt doctor says what is in effect."
)
"""The last line of `samt setup --show`."""

MODE_CHOICES: dict[Mode, str] = {
    "manual": "you run every check yourself",
    "balanced": "samt looks again on its own, for free (on save, on commit); a check that runs your tests or calls the model waits for you",
    "automatic": "spends up to a daily budget without asking",
}
"""Each mode as the question offers it."""

MODE_SUMMARY: dict[Mode, str] = {
    "manual": "you run every check yourself; only the built-in protections are on",
    "balanced": "samt looks again on its own, for free; a check that runs your tests or calls the model waits for you",
    "automatic": "spends up to a daily budget without asking; past it, samt asks",
}
"""Each mode as the summary and `--show` say it, after the answer."""


def place(destination: Destination) -> str:
    """`openai/gpt-6-luna on OpenRouter`, `llama3 on the local server at
    http://localhost:11434/v1`: where automatic work goes, in the
    provider's own name, the endpoint said where it was the user's to name."""
    row = PROVIDERS.get(destination.provider.lower())
    if row is None:
        return destination.where
    if row.key_env is None:
        return f"{destination.model} on {row.label} at {destination.base_url}"
    return f"{destination.model} on {row.label}"


def said_back(destination: Destination, *, keyed: bool) -> str:
    """Where automatic work goes, said back once the model is known: the
    model and provider, that nothing automatic goes anywhere else, and that
    a typed run is the user's. `keyed`: a key is bound with it, so another
    key is refused too."""
    others = "Another model, server or key" if keyed else "Another model or server"
    return wrap(
        f"Automatic work goes to {place(destination)} and nowhere else (hooks, the window, CI). "
        f"{others} named in .env or the shell is refused there; a run you type goes, and says where.",
        first="",
    )


def loopback(base_url: str) -> bool:
    """Is the server this machine? `localhost`, any 127.x address, `::1`.
    The one condition for "free by default" (found 2026-10-08: with the
    host not on the price, and free by default for the whole local row, a
    project's `.env` could point `SAMT_BASE_URL` at a remote host and have
    automatic work sent there at no counted cost). Anything else -- a name
    that merely contains `localhost`, a LAN address -- is priced by the user
    or not at all."""
    host = urlsplit(base_url).hostname or ""
    if host.lower() == "localhost":
        return True
    try:
        return ip_address(host).is_loopback
    except ValueError:
        return False


def priced_row(provider: Provider) -> str:
    """Why `--price-in` is refused on a row that sends a price."""
    return (
        f"{provider.label} sends a price with every response, so the limit is counted in its figure; "
        "--price-in and --price-out are for a provider that sends none"
    )


def needs_price(provider: Provider) -> str:
    """Why Automatic cannot be recorded on a row that sends no price until one is typed."""
    return (
        f"Automatic mode on {provider.name} needs a price to count toward the limit: {provider.label} "
        "sends none with its responses"
    )


def needs_key(provider: Provider) -> str:
    """Why Automatic cannot be recorded on a row that reads a key when no key is in use to bind."""
    return (
        f"Automatic mode on {provider.name} needs the key it may send, recorded with where automatic work "
        f"goes, and no key is in use: type it at the key question, or set {provider.key_env}, then samt setup again"
    )


NEEDS_DESTINATION = (
    "Automatic mode needs to know where automatic work goes -- one model, on one provider, at one address -- "
    "and none is recorded; `samt setup` at a terminal, with a provider and a model chosen, records it"
)


def price_words(price: Price) -> str:
    """`$0.4 in / $1.6 out`: a price in a raise or a note."""
    return f"${_usd(price.input_per_million)} in / ${_usd(price.output_per_million)} out"


def _usd(value: float) -> str:
    """`0.4`, `1.6`, `0.00`: enough that a small price never reads as free."""
    text = f"{value:.6f}".rstrip("0")
    return text + "00" if text.endswith(".") else text

LOWER_ONLY = (
    "not a terminal, so nothing is asked and a flag may only lower an answer -- "
    "--mode to a lower mode, --limit to a lower number, --timeout to a shorter one, --no-run-tests, "
    "--no-hooks; a flag left out keeps the current answer -- and none was given, so nothing changed"
)
NEEDS_TERMINAL = "raising consent needs a terminal (a redirected stdin or stdout counts as none)"


def raises(
    current: Consent,
    *,
    mode: Mode,
    run_tests: bool,
    hooks: bool,
    limit: float | None,
    price: Price | None = None,
    timeout: float | None = None,
    lanes: bool | None = None,
    lane_limit: int | None = None,
) -> list[str]:
    """Every way the answers would raise consent over `current`, named:
    a higher mode, a limit above the recorded one (or one where there was
    none), run-tests off -> on, hooks off -> on, any price that is not
    the recorded one -- lower, higher or zero: a price is what the limit
    counts in, so every change to it is the limit's and needs a terminal --
    and a timeout above the recorded one, or above the default where none
    is: a longer limit lets a repository's code run longer unattended.
    `limit`, `price` and `timeout` are the flags as given -- None means not
    given, never a lowering. Off a terminal any entry here is a refusal: a
    coding agent's shell has no terminal and must not be able to grant
    itself a budget, or price its row free. Equal answers are not a raise.
    Lanes turn the other way: the watch is on the agent, so turning it off
    (`lanes` on -> off) or a limit above the recorded one (the default where
    none is) is the raise -- an agent must not stop its own count."""
    raised: list[str] = []
    if MODES.index(mode) > MODES.index(current.mode):
        raised.append(f"mode {current.mode} -> {mode}")
    if limit is not None and (current.daily_limit_usd is None or limit > current.daily_limit_usd):
        was = "none" if current.daily_limit_usd is None else f"{current.daily_limit_usd:.2f}"
        raised.append(f"limit {was} -> {limit:.2f}")
    if timeout is not None and timeout > timeout_for(current, None):
        was = f"{COMMAND_TIMEOUT:g} (the default)" if current.timeout is None else f"{current.timeout:g}"
        raised.append(f"timeout {was} -> {timeout:g}")
    if run_tests and not current.run_tests:
        raised.append("run-tests off -> on")
    if hooks and not current.hooks:
        raised.append("hooks off -> on")
    if price is not None and price != current.price:
        was = "none" if current.price is None else price_words(current.price)
        raised.append(f"price {was} -> {price_words(price)}")
    if lanes is False and current.lanes:
        raised.append("watching for drift on -> off")
    if lane_limit is not None:
        recorded = current.lane_limit if current.lane_limit is not None else DEFAULT_LANE_LIMIT
        if lane_limit > recorded:
            raised.append(f"lane limit {recorded} -> {lane_limit}")
    return raised


class SetupError(Exception):
    """Refused: an answer missing with no terminal to ask in, an answer that
    contradicts the mode, a hooks plan that refused, or a trust file that
    could not be written."""


def interactive() -> bool:
    """Is there a person at a terminal to ask? Both streams: a question needs
    somewhere to be printed and somewhere to be answered."""
    return sys.stdin.isatty() and sys.stdout.isatty()


def read_line(prompt: str) -> str:
    """The one reader every question at a terminal goes through -- setup's,
    init's, the draft's, the note's, seal's, measure's -- so every prompt
    reads the same stream the same way: `input`, the line ending gone. Two
    readers with their own buffers or their own idea of a line ending is
    how one Enter answers two questions, so the one reader is a rule,
    pinned by a test that counts the package's uses of `input`. The three
    Windows trials of 2026-10-12 that ended the draft in silence were first
    read as that leak; they were an empty answer -- Enter pressed at the
    description prompt without typing, because the prompt did not say what
    to write -- and the description's second chance (`draft.describe`) is
    the protection. End of input is `EOFError`, as from `input`: every
    caller decides what a non-answer means. A y or n typed on another
    keyboard layout is no answer to a yes-or-no question: it is said, and the
    question asked again (`screen.in_latin`)."""
    return screen.in_latin(lambda question: input(screen.printable(question)).rstrip("\r\n"), screen.emit, prompt)


def terminal() -> bool:
    """Did a person type this command? stdin alone, on purpose: `samt . --json
    > out.json` at a terminal is still a person's act, and a coding agent's
    shell has no tty on stdin. The test behind protection 8 (`ledger.permit`).
    Known limit: a harness that allocates a pty passes as a person."""
    return sys.stdin.isatty()


@dataclass(frozen=True)
class Answers:
    """What the flags said; None is "not given"."""

    mode: Mode | None = None
    run_tests: bool | None = None
    hooks: bool | None = None
    limit: float | None = None
    price_in: float | None = None
    price_out: float | None = None
    timeout: float | None = None
    lanes: bool | None = None
    lane_limit: int | None = None

    @property
    def any(self) -> bool:
        return any(
            value is not None
            for value in (
                self.mode, self.run_tests, self.hooks, self.limit, self.price_in, self.price_out, self.timeout,
                self.lanes, self.lane_limit,
            )
        )


def resolve(
    current: Consent,
    given: Answers,
    *,
    tty: bool,
    ask: Callable[[str], str] = read_line,
    say: Callable[[str], None] = screen.emit,
    provider: Provider | None = None,
    model: str | None = None,
    base_url: str | None = None,
    offer: "Offer | None" = None,
    key_digest: str | None = None,
    found: Sequence[hooks.Agent] | None = None,
    commands: Sequence[str] = (),
) -> Consent:
    """Turn flags plus, at a terminal, questions into the `Consent` to save.

    Every answer a flag gave is taken as is. At a terminal the rest are asked,
    with the current answers as defaults (Enter keeps them). Without a terminal
    a missing answer keeps the current one, no flag at all is a `SetupError`
    saying what may be lowered, and any raise (`raises`) is a `SetupError`
    naming every raise at once. The hooks question is skipped in Manual and
    the limit outside Automatic.

    `provider` and `model` are what a call would go to as setup runs (the
    caller resolves them; None when nothing is selected, and `model` None
    when the environment names none -- then, at a terminal, `offer` is what
    the model question offers and `ask_model` asks it). The price is asked
    only on a row that sends none, for that provider and model, and in
    Automatic it is required; Enter with no price to keep is none. Off a
    terminal the recorded price is kept as it is, whatever the row.

    `key_digest` is the digest of the key in use as setup runs at a
    terminal (`keystore.digest`, computed by the caller); it is sealed with
    a destination recorded here, and Automatic on a row that reads a key is
    refused without one (`needs_key`). Off a terminal the recorded one is
    kept with the recorded destination.

    `commands` are the test commands FINAL_RESULT.md quotes, named by the
    tests question so the yes is to something seen.
    """
    if not tty and not given.any:
        raise SetupError(LOWER_ONLY)
    if (given.price_in is None) != (given.price_out is None):
        raise SetupError(BOTH_PRICES)
    price_given = given.price_in is not None and given.price_out is not None
    if price_given and (given.price_in < 0 or given.price_out < 0):  # type: ignore[operator]
        raise SetupError(PRICE_BELOW_ZERO)
    if price_given and (provider is None or base_url is None):
        raise SetupError(NO_WIRE)
    if price_given and provider is not None and provider.priced:
        raise SetupError(priced_row(provider))
    if price_given and model is None and not (tty and offer is not None):
        raise SetupError(NO_WIRE)  # a price is for a model, and none is named or about to be asked

    # 2 of 5, the model: at a terminal, what the environment names now, said
    # under its mark -- or, where the environment names no model, the one
    # the person picks here (`ask_model`: Enter keeps the recorded one, else
    # takes the measured default; `list` opens the provider's list); off
    # one, the recorded destination, whatever the environment names -- a
    # .env is not a terminal. Asked second, as the opening promises: the
    # mode, the tests and the hooks do not depend on it.
    destination = current.destination
    chosen_here = False
    if tty and provider is not None and base_url is not None:
        if model is None and offer is not None:
            model = ask_model(ask, say, offer)
            if model is None:
                destination = None
                say(NO_MODEL_CHOSEN)
        elif model is not None:
            say(mark(2, f"Which model on {provider.label}"))
            say(wrap(f"{MODEL_ENV} names {model}, so this is not asked."))
        if model is not None:
            destination = Destination(provider=provider.name, model=model, base_url=base_url)
            chosen_here = True

    if given.mode is not None:
        mode = given.mode
    elif tty:
        say(mark(3, "How much samt does on its own"))
        for line in screen.body_lines(tuple(screen.Row(candidate, MODE_CHOICES[candidate]) for candidate in MODES)):
            say(line)
        mode = _ask_choice(ask, say, "Mode", MODES, current.mode)
    else:
        mode = current.mode

    if given.run_tests is not None:
        run_tests = given.run_tests
    elif tty:
        say(mark(4, "Your tests"))
        for line in tests_words(commands):
            say(wrap(line))
        run_tests = _ask_yes_no(ask, say, "Run them?", current.run_tests)
    else:
        run_tests = current.run_tests

    # The limit each test command gets: the tests question's follow-up,
    # asked after a yes typed there (Enter keeping one included) and never
    # after a flag -- every flag given still asks nothing. A flag answers
    # it, Enter keeps what is recorded, and where nothing is asked the
    # recorded answer stays.
    if given.timeout is not None:
        if given.timeout < 1:
            raise SetupError(TIMEOUT_BELOW_ONE)
        timeout: float | None = given.timeout
    elif tty and run_tests and given.run_tests is None:
        timeout = _ask_timeout(ask, say, current.timeout)
    else:
        timeout = current.timeout

    if given.hooks is not None:
        if mode == "manual" and given.hooks:
            raise SetupError(HOOKS_IN_MANUAL)
        installed_hooks = given.hooks and mode != "manual"
    elif mode == "manual":
        if tty:
            say(mark(5, HOOKS_TITLE))
            say("  Not asked in manual mode: these checks run on their own.")
        installed_hooks = False
    elif tty:
        say(mark(5, HOOKS_TITLE))
        # The question names the agents found here (`found`, from the caller's
        # root); without one, those found by their home directory alone.
        agents = found if found is not None else hooks.detect(Path("."), hooks.home(), os.environ)
        say(wrap(hooks.question_words(agents)))
        does = (
            "They are free: they warn or block, write only samt's part of PROJECT_STATE.md, and call no model outside automatic mode."
            if agents
            else "It is free: it warns or blocks, writes only samt's part of PROJECT_STATE.md, and calls no model outside automatic mode."
        )
        say(wrap(does))
        installed_hooks = _ask_yes_no(ask, say, "Install them?", current.hooks)
    else:
        installed_hooks = current.hooks

    # Watching for drift: one question, one key, Enter is yes (decided
    # 2026-12-21), asked at the end of the automatic checks. Never asked
    # where a flag was given -- every flag given still asks nothing.
    if given.lane_limit is not None and not MIN_LANE_LIMIT <= given.lane_limit <= MAX_LANE_LIMIT:
        raise SetupError(LANE_LIMIT_RANGE)
    if given.lanes is not None:
        lanes: bool | None = given.lanes
    elif tty and not given.any:
        say(wrap(LANES_WORDS))
        lanes = _ask_yes_no(ask, say, LANES_QUESTION, current.lanes if current.lanes is not None else True)
    else:
        lanes = current.lanes
    lane_limit = given.lane_limit if given.lane_limit is not None else current.lane_limit

    limit: float | None = None
    if mode == "automatic":
        if given.limit is not None:
            limit = given.limit
        elif tty:
            say(one_more(BUDGET_TITLE))
            say(wrap(BUDGET_PLAIN))
            limit = _ask_limit(ask, say, current.daily_limit_usd)
        else:
            limit = current.daily_limit_usd
    elif given.limit is not None:
        limit = given.limit  # kept on the entry; it only gates Automatic
    elif not tty:
        limit = current.daily_limit_usd  # a flag left out keeps the answer

    # Where automatic work goes, said back once every question is answered,
    # just before the price that is for it.
    if chosen_here and destination is not None:
        say(said_back(destination, keyed=key_digest is not None))
    bound = current.key_digest if destination is not None and destination == current.destination else None
    if tty and destination is not None:
        bound = key_digest
    same = destination is not None and destination == current.destination
    price = current.price if same else None
    typed: Price | None = None
    if price_given:
        assert provider is not None and base_url is not None  # NO_WIRE above
        if model is None:
            raise SetupError(NO_WIRE)  # typed for a model, and the question left it unset
        typed = Price(input_per_million=given.price_in, output_per_million=given.price_out)  # type: ignore[arg-type]
        price = typed
    elif tty and destination is not None and provider is not None and not provider.priced:
        price = _ask_price(ask, say, provider, destination, price, required=mode == "automatic")
    elif tty and provider is not None and provider.priced:
        price = None  # the provider's figure counts here; a price typed for another destination is not this one's

    if not tty:
        # The one rule of a process with no terminal: it may lower and never
        # raise, and it hears every raise at once, on the answers as given --
        # before `Consent` can turn "automatic without a limit" into a
        # different complaint.
        raised = raises(
            current,
            mode=mode,
            run_tests=run_tests,
            hooks=installed_hooks,
            limit=given.limit,
            price=typed,
            timeout=given.timeout,
            lanes=given.lanes,
            lane_limit=given.lane_limit,
        )
        if raised:
            raise SetupError(f"{NEEDS_TERMINAL}: {', '.join(raised)}; run `samt setup` at a terminal")
    elif (
        price is not None
        and price != current.price
        and price.free
        and destination is not None
        and not (destination.provider == "local" and loopback(destination.base_url))
    ):
        # Typed at a terminal, in words: a price of 0 is a limit that counts
        # nothing. Only a server on this machine is spared the question.
        say(wrap(f"A price of 0 means the daily limit counts nothing on {place(destination)}.", first=""))
        if not _ask_yes_no(ask, say, "Keep it?", False):
            raise SetupError(FREE_NOT_CONFIRMED)

    if mode == "automatic" and tty:
        # At a terminal, where a destination and a price can be recorded:
        # Automatic is refused without them. Off one nothing can be raised,
        # so an older entry is left as it is and the gate refuses its calls.
        if destination is None:
            raise SetupError(NEEDS_DESTINATION)
        row = PROVIDERS.get(destination.provider.lower())
        if row is not None and not row.priced and price is None:
            raise SetupError(f"{needs_price(row)}; `samt setup {FLAGS['price']}` at a terminal, or choose balanced")
        if row is not None and row.key_env is not None and bound is None:
            raise SetupError(needs_key(row))
    try:
        return Consent(
            mode=mode,
            run_tests=run_tests,
            hooks=installed_hooks,
            daily_limit_usd=limit,
            paused=current.paused,
            destination=destination,
            price=price,
            key_digest=bound,
            timeout=timeout,
            lanes=lanes,
            lane_limit=lane_limit,
        )
    except ValueError as exc:
        raise SetupError(NO_LIMIT if NO_LIMIT in str(exc) else str(exc)) from None


OFFER = "Run samt setup now? Enter is yes [Y/n] "
"""What `samt init --write` asks at a terminal once the files exist -- first,
before the draft, so a first-timer has a key when the draft is offered --
so a new user types two commands: `samt init --write`, then `samt`.
The opening screen (`OPENING`) says what setup asks before it; setup then
does not say it again."""


def offer(ask: Callable[[str], str] = read_line, say: Callable[[str], None] = screen.emit) -> bool:
    """`samt init`'s closing question, at a terminal only (the caller checks).
    Enter means yes; end of input means no, never a hang."""
    say(OPENING.render())
    try:
        answer = ask(OFFER).strip().lower()
    except EOFError:
        return False
    return answer in ("", "y", "yes")


@dataclass(frozen=True)
class Applied:
    """What the hooks answer did, for the summary's `hooks` row: samt's hook
    files in place after a yes (`written`), the ones a no took out
    (`removed`), and why there is no pre-commit where one was asked for
    (`git`: no `.git` here, a worktree, `core.hooksPath`). The rest of what
    `samt hooks --install` would say -- an agent not found, a file
    unchanged -- is `samt hooks`' to show."""

    written: tuple[str, ...] = ()
    removed: tuple[str, ...] = ()
    git: str | None = None
    state: bool = False
    """Whether the state file's block was written after the hooks, so that
    setup leaves it in step with the disk (`in_step`)."""


def apply(root: Path, consent: Consent) -> Applied:
    """Save `consent` for `root` after doing what the hooks answer says.

    The hooks half is planned first: a refusal (a foreign pre-commit, settings
    JSON that will not parse) is a `SetupError` before the trust file is
    touched. Returns what the hooks answer did, for the summary.
    """
    root = Path(root)
    planned = None
    if consent.hooks:
        planned = hooks.plan_install(root)
    elif _ours_installed(root):
        planned = hooks.plan_uninstall(root)
    if planned is not None and planned.refusals:
        raise SetupError("; ".join(planned.refusals))
    try:
        trust.save(root, consent)
    except trust.TrustError as exc:
        raise SetupError(str(exc)) from None
    if planned is None:
        return Applied()
    try:
        hooks.apply(planned)
    except hooks.HooksError as exc:
        raise SetupError(f"answers saved, but the hooks could not be written: {exc}") from None
    files = [artifact for artifact in planned.artifacts if artifact.path != root / hooks.EXCLUDE]
    state = in_step(root)
    if not consent.hooks:
        return Applied(removed=tuple(_shown(root, artifact.path) for artifact in files if artifact.after is None), state=state)
    # An install's skips are of two kinds: the pre-commit's (no git, a
    # worktree, core.hooksPath), which say why a hook asked for is not
    # there, and an agent not found here, which the question already named.
    git = [skip for skip in planned.skips if "stop hook skipped" not in skip]
    return Applied(
        written=tuple(_shown(root, artifact.path) for artifact in files if artifact.after is not None),
        git=git[0] if git else None,
        state=state,
    )


def in_step(root: Path) -> bool:
    """The state file's block written again when what setup just wrote put
    it behind the disk -- a stop hook's settings file in `.codex/` or
    `.gemini/` is a file the block counts (a trial of 2026-11-21: right
    after setup, Home said PROJECT_STATE.md was behind). Through `sync`,
    the one writer of that block; a file with no block is left as it is,
    and a file the loader refuses is the check's to say. True when it was
    written."""
    try:
        if not sync.stale(root):
            return False
        return sync.write(sync.plan(root))
    except (sync.SyncError, OSError):
        return False


def _shown(root: Path, path: Path) -> str:
    """A hook file as the summary names it: relative to the project, `/`."""
    return path.relative_to(root).as_posix()


def render(
    root: Path,
    consent: Consent,
    note: str | None,
    key: str | None = None,
    applied: Applied | None = None,
    *,
    expert: bool = False,
) -> str:
    """The summary setup ends with, and `--show`: the answers as they stand,
    one row each, the most telling first, and where they are recorded, on
    the last line. `key` is the key row's words, from the caller: where the
    key comes from, never its value. `applied` is what this run's hooks
    answer did (`apply`); `--show` has none, and says yes or no, and ends
    on `EXPERT` (`expert`)."""
    root = Path(root)
    lines = []
    if not consent.set_up:
        lines.append(f"{root.resolve()}: never set up")
        lines.append(
            "  manual until "
            + screen.door("samt setup", terminal="`samt setup` is run here", window="setup's questions are answered ({place})")
        )
    else:
        lines.append(f"{root.resolve()}: set up {screen.moment(consent.set_at)}")

    def row(label: str, words: str, *, whole: bool = False) -> None:
        # Prose wraps; a row that is a path (`key`, the file) stays one line.
        if whole:
            lines.append(f"  {label:<12}{words}")
        else:
            lines.append(wrap(words, indent=" " * 14, first=f"  {label:<12}"))

    row("mode", f"{consent.mode} -- {MODE_SUMMARY[consent.mode]}")
    if consent.destination is None and consent.mode == "manual":
        # Nothing runs on its own in Manual, so there is nowhere for it to
        # go: a typed run's price line names where it goes each time.
        row("model", "none; not needed in manual mode: every run is one you type, and its price line says where it goes")
    elif consent.destination is None:
        row(
            "model",
            "none; automatic work goes nowhere until "
            + screen.door("samt setup", terminal="`samt setup` at a terminal records one", window="setup records one ({place})"),
        )
    else:
        row("model", f"{place(consent.destination)} -- where automatic work goes")
    seconds = f"{timeout_for(consent, None):g}s per command"
    if consent.run_tests:
        row("run tests", f"yes, {seconds}" + (" (the default)" if consent.timeout is None else ""))
    elif consent.timeout is not None:
        row("run tests", f"no; a run typed with --run-tests gives each command {timeout_for(consent, None):g}s")
    else:
        row("run tests", "no")
    row("hooks", _hooks_words(consent, applied))
    if consent.lanes is not None:
        row("drift", _lanes_words(consent))
    if applied is not None and applied.state:
        row("state", STATE_WORDS)
    row("budget", budget_words(consent.daily_limit_usd))
    row("price", _price_words(consent))
    if key is not None:
        row("key", key, whole=True)
    if consent.paused:
        row("paused", "yes -- nothing automatic until " + screen.door("samt resume", window="it is resumed ({place})"))
    if note is not None:
        row("note", note)
    if consent.set_up:
        row("recorded in", str(trust.path()), whole=True)
    if expert:
        lines.append(wrap(EXPERT))
    return "\n".join(lines) + "\n"


STATE_WORDS = f"{sync.PROJECT_STATE}: {sync.KEPT} written again, in step with the files setup wrote"


def _lanes_words(consent: Consent) -> str:
    """The `drift` row, shown once the question was answered."""
    if not consent.lanes:
        return "not watched"
    limit = consent.lane_limit if consent.lane_limit is not None else DEFAULT_LANE_LIMIT
    return (
        f"watched -- you are told when {limit} file{'s' if limit != 1 else ''} change outside a task's files, "
        "or at once when an existing test is lost"
    )


def _hooks_words(consent: Consent, applied: Applied | None) -> str:
    """The `hooks` row: yes or no, and -- right after the answer -- the files
    it put in place or took out, and why a pre-commit asked for is not there."""
    if applied is None:
        return "yes" if consent.hooks else "no"
    if not consent.hooks:
        return "no" + (f"; removed {', '.join(applied.removed)}" if applied.removed else "")
    words = "yes" + (f": {', '.join(applied.written)}" if applied.written else "")
    return words + (f" ({applied.git})" if applied.git else "")


def _price_words(consent: Consent) -> str:
    """The `price` row: the typed price for the model recorded, or what
    counts where none is typed."""
    if consent.price is not None and consent.price.free:
        return "free ($0 in / $0 out), typed for that model"
    if consent.price is not None:
        return f"{price_words(consent.price)} per million tokens, typed for that model"
    row = PROVIDERS.get(consent.destination.provider.lower()) if consent.destination is not None else None
    if row is not None and row.priced:
        return "the provider's own figure, sent with each call"
    if row is not None:
        return f"none typed: {row.label} sends none, so samt cannot count what a call costs"
    return "none typed; the provider's own figure counts, where it sends one"


# --- the model question: the recorded choice, the measured default, the list ---------
#
# The default model is derived, never written (the plan):
# a row's default is the best measured standing the provider's list still
# shows, and a row with none has no default at all. So where the environment
# names no model, setup at a terminal asks: Enter keeps the model recorded
# for this project, else takes the measured default -- choosing pins it, and
# Samt never switches it on its own -- and `list` opens the provider's list
# through Samt's hard filters, cheapest first, every entry labelled not
# measured. Off a terminal nothing is chosen, never a guess.

NO_MODEL_CHOSEN = (
    "No model chosen for this project, and so no provider recorded either.\n"
    "  A run you type uses samt's measured default where the provider has one,\n"
    "  else refuses until `samt setup` picks a model or SAMT_MODEL names one.\n"
    "  Automatic work has nowhere to go."
)
PAGE = 20
"""Candidates a screen of the list shows; `more` turns the page."""
MODEL_ENV = "SAMT_MODEL"


@dataclass(frozen=True)
class Candidate:
    """One id the provider's list offers, with its price where the list
    carries one (OpenRouter's does; the others' say nothing)."""

    model: str
    price: str = ""


@dataclass(frozen=True)
class MeasuredRow:
    """One measured model on the model question: its id and what is said
    of it (`the measured default; listed -- fine for samt . on 2 runs; ...`)."""

    model: str
    words: str


@dataclass(frozen=True)
class Offer:
    """What the model question offers: the model recorded for this project
    on the selected row (and when it was chosen), the measured default and
    its words, the provider's list through the filters (`candidates`), and
    why the list could not be read when it could not."""

    provider: Provider
    recorded: str | None = None
    recorded_when: str = ""
    measured: str | None = None
    candidates: tuple[Candidate, ...] = ()
    unread: str = ""
    measured_rows: tuple[MeasuredRow, ...] = ()
    """The measured default and every model measured here on the row, best
    first (`measure.offered`), each with one plain sentence
    (`measure.short_words`, tagged by `cli.model_offer`); a number picks
    one."""
    uncounted: str = ""
    """One line counting the entries measured here that Samt cannot
    confirm: said, never offered."""


def candidates(listing: "Listing | None", provider: Provider) -> tuple[Candidate, ...]:
    """The provider's list through Samt's hard filters, cheapest first. On
    OpenRouter -- the one list that says so -- only ids served with
    `tools` and `tool_choice`, and none with a variant suffix (`:free`,
    `:nitro`, `:batch` are routing hints, and batch is not chat; a variant
    stays typeable through `SAMT_MODEL`), ordered by price at Samt's own
    mix, input weighted ten to one over output (what a plain call spends).
    Every other row's list carries no capabilities and no price: the order
    is by name, and only the ids the row names as no chat model
    (`Provider.not_chat`) are left out."""
    if listing is None:
        return ()
    found: list[Candidate] = []
    if listing.tools is None:
        return tuple(Candidate(each) for each in sorted(listing.ids) if not provider.hides(each))
    for each in sorted(listing.ids):
        if ":" in each or not listing.shows(each) or provider.hides(each):
            continue
        prices = (listing.prices or {}).get(each)
        found.append(Candidate(each, f"${_usd(prices[0])} in / ${_usd(prices[1])} out" if prices else ""))

    def cost(candidate: Candidate) -> tuple[float, str]:
        prices = (listing.prices or {}).get(candidate.model)
        return ((prices[0] * 10 + prices[1]) / 11 if prices else float("inf"), candidate.model)

    return tuple(sorted(found, key=cost))


PICK_ALL = "pick from all {label} models"
"""The screen's first row of its own: the provider's list through the filters."""
TYPE_NAME = "type a model name"
"""The screen's second row of its own: a name typed, as the provider lists it."""
NAME_PROMPT = "Model name, as {label} lists it{example}: "
NAME_EXAMPLES = {"openrouter": "openai/gpt-4.1-mini"}
"""The example a typed name is shown where the screen showed no id of the
row's own: OpenRouter's ids carry the vendor, so its shape is worth an
example. Every other row's ids are the vendor's own, so an example from
another vendor would mislead (an OpenAI id on Anthropic's list, found
2026-10-21): there, no example."""


def ask_model(ask: Callable[[str], str], say: Callable[[str], None], offer: Offer, *, titled: bool = True) -> str | None:
    """The model question, at a terminal, the second of setup's five: one
    numbered row per measured model with one plain sentence
    (`measure.short_words`; the counts are the doctor's), then two rows of
    the screen's own -- the provider's whole list through Samt's filters
    (`_pick`), and a name typed. With something to keep -- the recorded
    model, else the measured default -- Enter keeps it (end of input too: a
    non-answer keeps what Samt would use anyway). An id typed at the
    question, `list` and `none` are still read, unadvertised; a number
    beyond the rows is asked again, never taken as an id. With nothing to
    keep and nothing measured, the list opens at once. Returns the model,
    or None for unset. Until 2026-10-12 the rows carried the counts and
    choosing one's own model hid in the prompt line: dense for a beginner.
    `titled` False: the guide's model screen, whose title is its own."""
    provider = offer.provider
    default = offer.recorded or offer.measured
    rows = offer.measured_rows
    if titled:
        say(mark(2, f"Which model on {provider.label}"))
    if offer.recorded:
        say(wrap(f"chosen at samt setup{offer.recorded_when}: {offer.recorded}", indent="    "))
    if default is None and not rows:
        say(f"  Nothing is chosen for this project, and nothing measured on {provider.name}")
        say("  names a default.")
        return _pick(ask, say, offer)
    if rows:
        say("  Measured means samt was run on it on the sample projects.")
    width = max((len(row.model) for row in rows), default=0)
    for number, row in enumerate(rows, 1):
        say(f"  {number:>4}  {row.model:<{width}}  {row.words}")
    pick_all, type_name = len(rows) + 1, len(rows) + 2
    say(f"  {pick_all:>4}  {PICK_ALL.format(label=provider.label)}")
    say(f"  {type_name:>4}  {TYPE_NAME}")
    if offer.uncounted:
        say(wrap(offer.uncounted))
    keep = f"Enter keeps {default}" if default else "Enter leaves it unset"
    while True:
        answer = _read_or_end(ask, f"Model? {keep}; or a number: ").strip()
        if not answer:
            return default
        if answer.lower() == "none":
            return None
        if answer.lower() == "list" or answer == str(pick_all):
            return _pick(ask, say, offer)
        if answer == str(type_name):
            typed = _read_or_end(ask, NAME_PROMPT.format(label=provider.label, example=_example(offer))).strip()
            return None if not typed or typed.lower() == "none" else typed
        if not answer.isdigit():
            return answer
        if 1 <= int(answer) <= len(rows):
            return rows[int(answer) - 1].model
        # A number beyond the rows is a slip, not a model id (found
        # 2026-10-21: `9` was recorded as the model).
        say(f"  a number from 1 to {type_name}, or a model name")


def name_example(offer: Offer) -> str | None:
    """The example beside `NAME_PROMPT`: the row's own id shape, from what
    the screen already showed (a measured row, else the list's first id),
    else `NAME_EXAMPLES`' for the row, else none."""
    if offer.measured_rows:
        return offer.measured_rows[0].model
    if offer.candidates:
        return offer.candidates[0].model
    return NAME_EXAMPLES.get(offer.provider.name)


def _example(offer: Offer) -> str:
    """` (for example X)`, or nothing where there is no example to give."""
    example = name_example(offer)
    return f" (for example {example})" if example else ""


def _pick(ask, say, offer: Offer) -> str | None:
    """The list screen: `PAGE` candidates at a time, a number or an id picks
    one, `more` turns the page, `none` (or end of input) leaves it unset;
    a number beyond the list is asked again."""
    label = offer.provider.label
    if not offer.candidates:
        why = f"could not be read ({offer.unread})" if offer.unread else "holds nothing samt's filters admit"
        say(wrap(f"{label}'s list {why}."))
        prompt = f"Model name, as {label} lists it{_example(offer)}; `none` leaves it unset: "
        answer = _read_or_end(ask, prompt).strip()
        return None if not answer or answer.lower() == "none" else answer
    priced = offer.candidates[0].price != ""
    say(f"All {label} models samt can use, {'cheapest first' if priced else 'by name'}")
    say("  None of these is measured: samt has not been run on them.")
    if priced:
        say("  Prices are in USD per million tokens, in / out.")
    else:
        say(f"  {label} lists no price, so setup asks you for one where samt needs it.")
    start, shown = 0, -1
    while True:
        if shown != start:  # a page once; a slip asks again without it
            for number, candidate in enumerate(offer.candidates[start : start + PAGE], start + 1):
                say(f"  {number:>4}  {candidate.model:<44} {candidate.price}".rstrip())
            shown = start
        more = start + PAGE < len(offer.candidates)
        prompt = "Model? a number or a name; " + (f"`more` shows the next {PAGE}; " if more else "") + "`none` leaves it unset: "
        answer = _read_or_end(ask, prompt).strip()
        if not answer or answer.lower() == "none":
            return None
        if answer.lower() == "more" and more:
            start += PAGE
            continue
        if not answer.isdigit():
            return answer
        if 1 <= int(answer) <= len(offer.candidates):
            return offer.candidates[int(answer) - 1].model
        say(f"  a number from 1 to {len(offer.candidates)}, or a model name")


def _read_or_end(ask: Callable[[str], str], prompt: str) -> str:
    """`ask`, with end of input read as an empty answer: for the model
    question alone, where no answer keeps what Samt would use anyway."""
    try:
        return ask(prompt)
    except EOFError:
        return ""


# --- the provider and the key: where calls go, and what they carry -------------------
#
# Asked first at a terminal, because the model's list needs the key. The
# screen is built from facts the caller gathers (`RowFacts`): whether a row
# prices its responses, whether it has a measured default and which, whether
# a forced tool call is documented there. Every row is plain words for a
# beginner (2026-10-12; the counts are the doctor's): "recommended" sits on
# the default row, with only the reasons that are true now, and the line on
# what else can name a provider comes after the rows -- it is for the user
# who has read that far. The key is never on a flag and never echoed.

SERVICE = "samt"
"""The service name a stored key is under (`keystore.SERVICE`; a test pins them equal)."""

MAX_KEY = 1024
"""The longest key accepted (`keystore.MAX_LENGTH`; pinned equal)."""

BAD_KEY = f"a key is one line, up to {MAX_KEY} characters, no spaces or control characters"
HONEST = (
    "  Not out of reach: any program running as you, a coding agent included,\n"
    "  can read it there, as it can read your shell's environment.\n"
    "  samt setup --forget-key removes it."
)
"""The honest limit, said whenever a key is stored: the store and the file
keep a key out of the project and out of git, not away from a program
running as the user."""


@dataclass(frozen=True)
class RowFacts:
    """What the provider screen says about one row, gathered by the caller."""

    provider: Provider
    measured_default: str | None = None


def row_words(facts: RowFacts) -> str:
    """The words column of one provider row, from facts alone, in plain
    words and short enough for the row to stay one line: that the row is
    the recommended one, or the model measured to work there, or that the
    model is picked from its list. Why the recommended row is recommended
    is the screen's opening line (`ask_provider`), the prose warning is
    said once under the rows (`row_notes`), and the price is asked where
    it applies (`one more: What a call costs`)."""
    provider = facts.provider
    if provider.key_env is None:
        return "a server you run (Ollama, LM Studio, vLLM)"
    if provider.name == DEFAULT:
        return "recommended"
    if facts.measured_default:
        return f"measured to work there: {facts.measured_default}"
    return "you pick the model from its list"


def row_notes(rows: Sequence[RowFacts]) -> list[str]:
    """What is said once under the provider rows, from the facts of every
    row: which rows may answer in plain text samt cannot read, each by its
    number and the words its row shows, as one sentence (until 2026-10-25
    `the local server may answer in prose ...`, a fragment in the label's
    lower case). A fact true of no row is not said. That each row needs its
    own key is the opening line's and the key question's; which rows send a
    price, the opening line's and the price question's."""
    prose = [
        f"{'A server you run' if facts.provider.key_env is None else facts.provider.label} ({number})"
        for number, facts in enumerate(rows, 1)
        if facts.provider.forcing != "documented"
    ]
    if not prose:
        return []
    verb = "may" if len(prose) == 1 else "each may"
    return [wrap(f"{_and(prose)} {verb} reply in plain text, which samt cannot read.")]


def default_reason(source: str) -> str | None:
    """Why the provider question's default is the default, in the user's
    words, from `providers.Selection.source`: the row chosen at setup, the
    key stored for it, the one key exported. None where the default is just
    the recommended row."""
    if source.startswith("chosen at samt setup"):
        return source
    if source.startswith(STORED.split("{")[0]):
        return "a key is stored for it"
    if source.startswith("the one key exported"):
        return "its key is in your environment"
    return None


def _and(words: Sequence[str]) -> str:
    words = list(words)
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]


def ask_provider(
    ask: Callable[[str], str],
    say: Callable[[str], None],
    rows: Sequence[RowFacts],
    current: str,
    *,
    reason: str | None = None,
    exported: Sequence[str] = (),
) -> Provider:
    """The provider question, at a terminal, the first of setup's five:
    Enter (or end of input) keeps `current`, a number or a name picks a
    row, anything else is asked again. Why the recommended row is
    recommended first; the rows, in plain words, one each (`row_words`),
    the default's own with why it is the default (`reason`,
    `default_reason`); the facts shared by rows once under them
    (`row_notes`); and, for each row in `exported` (names) whose key is in
    the environment, which number uses it -- the one line that changes the
    question."""
    say(mark(1, "Where model calls go"))
    recommended = PROVIDERS[DEFAULT].label
    say(wrap(f"One provider and its key; {recommended} is recommended: one key, hundreds of models, and it tells samt what each call costs."))
    labels = {facts.provider.name: "" if facts.provider.key_env is None else facts.provider.label for facts in rows}
    width = max(len(label) for label in labels.values())
    numbered = []
    for number, facts in enumerate(rows, 1):
        words = row_words(facts)
        if reason and facts.provider.name == current:
            words = f"{words}; {reason}"
        numbered.append(screen.Row(f"{number:>4}  {facts.provider.name:<10}  {labels[facts.provider.name]:<{width}}", words))
    for line in screen.body_lines(tuple(numbered)):
        say(line)
    for line in row_notes(rows):
        say(line)
    names = [facts.provider.name for facts in rows]
    for name in exported:
        if name in names:
            say(wrap(f"{PROVIDERS[name].key_env} is in your environment; {names.index(name) + 1} uses it."))
    while True:
        answer = _read_or_end(ask, f"Provider? Enter keeps {current}; or a number or a name: ").strip().lower()
        if not answer:
            return PROVIDERS[current]
        if answer.isdigit() and 1 <= int(answer) <= len(rows):
            return rows[int(answer) - 1].provider
        if answer in names:
            return PROVIDERS[answer]
        say(f"  a number from 1 to {len(rows)}, or one of: {', '.join(names)}")


LOCAL_ADDRESS = "http://localhost:11434/v1"
"""The address offered for a server on this machine: Ollama's."""


def ask_address(ask: Callable[[str], str], say: Callable[[str], None], default: str) -> str:
    """The local row's question in place of a key: the server's address,
    `http://` or `https://`, sealed with where automatic work goes."""
    say(follow("Key"))
    say("  None needed for a server you run; samt needs its address instead.")
    while True:
        answer = _read_or_end(ask, f"Server address? Enter keeps {default}: ").strip()
        if not answer:
            return default
        if answer.startswith(("http://", "https://")) and urlsplit(answer).hostname:
            return answer
        say("  an address starting with http:// or https://")


class Unhidden(Exception):
    """The terminal cannot hide what is typed: no key is read here."""


def read_secret(prompt: str) -> str:
    """A line read with the input hidden (`getpass`). Where it cannot be
    hidden, `getpass` would warn and read it echoed; here the warning is
    `Unhidden`, raised before anything is read."""
    import getpass
    import warnings

    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        try:
            return getpass.getpass(screen.printable(prompt))
        except getpass.GetPassWarning:
            raise Unhidden from None


@dataclass(frozen=True)
class KeyState:
    """What the key question starts from, gathered by the caller: the
    variable, the provider's label, the environment's words when it holds a
    key (`OPENROUTER_API_KEY from the environment`), where a stored key is
    when the record names one, and the project's `.env` as a path."""

    name: str
    label: str
    environment: str | None = None
    stored: str | None = None
    env_file: str = ".env"


Keep = Callable[[str], tuple[str, str, str | None]]
"""Stores a typed key and says where it went: (place, where, why the store
was not used). Raises `SetupError` when it was asked for one place and
that place refused."""


def stored_words(name: str, place: str, where: str, fell_back: str | None) -> str:
    """Where a key just went, plainly; the fallback said, never silently."""
    if place == "keyring":
        return wrap(f"Stored in {where} ({SERVICE} / {name}), out of this folder and out of git.")
    protection = (
        "mode 600, in a folder of mode 700"
        if os.name == "posix"
        else "your user profile's permissions: your account, SYSTEM and Administrators"
    )
    if fell_back:
        head = f"No OS credential store answered here ({fell_back}), so the key is kept in {where}"
    else:
        head = f"Kept in {where}"
    return wrap(f"{head}: a file only your account can read ({protection}), out of this folder and out of git.")


def ask_key(
    ask: Callable[[str], str],
    say: Callable[[str], None],
    ask_secret: Callable[[str], str],
    state: KeyState,
    keep: Keep,
    *,
    again: bool = False,
) -> str:
    """The key question, at a terminal. The environment's key is said and
    nothing asked (it is used before anything stored); a stored key is kept
    on Enter, `new` types another; else the key is typed with the input
    hidden -- stripped, refused and asked again with whitespace or a control
    character inside or over `MAX_KEY` -- and handed to `keep` at once.
    `again` types one whatever is there (the list refused the key). Returns
    `environment`, `kept`, `stored` or `none`."""
    if state.environment and not again:
        say(follow("Key"))
        say(wrap(f"{state.environment}; it is used before anything stored, so this is not asked."))
        return "environment"
    if state.stored and not again:
        say(follow("Key"))
        say(wrap(f"One is stored for {state.label} in {state.stored}."))
        prompt = "Keep it? Enter keeps it; `new` types another: "
        while True:
            answer = _read_or_end(ask, prompt).strip().lower()
            if not answer:
                return "kept"
            if answer == "new":
                break
            say("  Enter keeps it; `new` types another")
    else:
        say(follow("Key"))
        say(wrap(f"Your {state.label} API key, kept outside this project and out of git."))
        say("  Nothing shows as you type it.")
    while True:
        try:
            value = ask_secret(f"{state.label} API key? Enter skips: ")
        except Unhidden:
            say("  This terminal cannot hide what you type, so samt will not read a key here.")
            say(wrap(f"Set {state.name} in your shell profile, or in {state.env_file} (see .env.example), and run samt setup again."))
            return "kept" if state.stored else "none"
        except EOFError:
            value = ""
        value = value.strip()
        if not value:
            if state.stored:
                return "kept"
            say(wrap(f"No key stored: samt setup asks again, or set {state.name} in the shell or in {state.env_file}."))
            return "none"
        if len(value) > MAX_KEY or any(ch.isspace() or ord(ch) < 32 or ord(ch) == 127 for ch in value):
            say(f"  {BAD_KEY}")
            continue
        place, where, fell_back = keep(value)
        say(stored_words(state.name, place, where, fell_back))
        say(HONEST)
        return "stored"


PROBE_TITLE = "Check the key and the model now"
PROBE_QUESTION = "Send it? Enter is no [y/N] "


def probe_question(
    model: str,
    label: str,
    base_url: str,
    *,
    tokens_in: int,
    tokens_out: int,
    price: Price | None,
    price_source: str,
    priced: str,
    spent: float,
    title: str = PROBE_TITLE,
    question: str = PROBE_QUESTION,
) -> str:
    """Setup's last question, the probe priced before it is sent (the agent
    layer's rule 5), in the four items of every paid question
    (docs/boundaries/screens.md, rule 3): what it does, one call with at
    most `tokens_out` back; the model, the provider (`label`) and its base
    URL; what leaves the machine, a fixed message and nothing of the
    project; what it may cost at most and at which price where one is
    known -- `under a cent` below half a cent -- else how it is priced
    (`priced`, the price line's words); and today so far. One string, so
    `ask_probe` prints it as the prompt. `title` and `question` are setup's
    unless the window's Health tab asks them for `samt doctor`'s probe, the
    same call (`cli.DOCTOR_PROBE_TITLE`, `cli.ASK_FIRST`)."""
    if price is None:
        cost = f"{priced}; today {screen.money(spent)} so far"
    else:
        most = tokens_in / 1_000_000 * price.input_per_million + tokens_out / 1_000_000 * price.output_per_million
        amount = "under a cent" if most < 0.005 else f"at most ${most:.2f}"
        cost = f"{amount} at {price_source} ({price_words(price)} per million tokens); today {screen.money(spent)} so far"
    shown = screen.Screen(
        title,
        items=(
            screen.Item("Does", f"one short call, at most {tokens_out} tokens back"),
            screen.Item("Model", f"{model} on {label} ({base_url})"),
            screen.Item("Sent", "a fixed message; nothing from this project"),
            screen.Item("Cost", cost),
        ),
        question=question,
    )
    return shown.render()


def probe_lines(
    model: str, *, ok: bool, detail: str, tokens: dict[str, int] | None, cost: float | None, hint: str | None
) -> list[str]:
    """The probe's answer, under its question: `ok` and what came back --
    the tokens and the cost -- or `failed`, what the provider said, and
    what to do. The strict words, the upstream and whether the provider's
    probe is recorded in samt's tests are `samt doctor`'s provider line."""
    if ok:
        counted = f"{tokens['in']} tokens in, {tokens['out']} out" if tokens else "no token count returned"
        spent = f", {screen.money(cost)}" if cost is not None else ""
        return screen.wrap(f"{model} answered in the shape samt needs: {counted}{spent}.", indent=" " * 6, first="  ok  ")
    lines = screen.wrap(detail, indent=" " * 10, first="  failed  ")
    if hint:
        lines.extend(screen.wrap(hint, indent=" " * 10))
    return lines


def ask_probe(ask: Callable[[str], str], question: str) -> bool:
    """Only `y` or `yes` sends the probe; Enter and end of input are no."""
    try:
        answer = ask(question).strip().lower()
    except EOFError:
        return False
    return answer in ("y", "yes")


def ask_again(ask: Callable[[str], str], say: Callable[[str], None], label: str) -> bool:
    """Asked once when the provider's list refused the key just typed or
    kept: type another? Enter is yes; end of input is no."""
    say(f"  {label} refused the key (401).")
    try:
        answer = ask("Type it again? Enter is yes [Y/n] ").strip().lower()
    except EOFError:
        return False
    return answer in ("", "y", "yes")


# --- the questions --------------------------------------------------------------


def _ask_choice(ask, say, name: str, choices: tuple[str, ...], default: str) -> str:
    while True:
        answer = _read(ask, f"{name}? Enter keeps {default}; or {_or(choices)}: ").strip().lower()
        if not answer:
            return default
        if answer in choices:
            return answer
        say(f"  one of: {', '.join(choices)}")


def _or(words: Sequence[str]) -> str:
    words = list(words)
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " or " + words[-1]


def _ask_yes_no(ask, say, question: str, default: bool) -> bool:
    """`question`, then what Enter does, then the convention: `[Y/n]` when
    Enter is yes, `[y/N]` when Enter is no."""
    hint = "Enter is yes [Y/n]" if default else "Enter is no [y/N]"
    while True:
        answer = _read(ask, f"{question} {hint} ").strip().lower()
        if not answer:
            return default
        if answer in ("y", "yes"):
            return True
        if answer in ("n", "no"):
            return False
        say("  y or n")


BUDGET_TITLE = "The daily budget"
BUDGET_PLAIN = "Within it, paid steps run without asking; past it, samt asks. Every call is still priced, recorded and shown."
"""The budget's follow-up to Automatic (screen S3 of the plan):
the limit Automatic has always had, said as a budget."""


def budget_words(limit: float | None) -> str:
    """The `budget` row of the summary, `--show` and Settings' Setup tab:
    `$0.40 a day without asking; past it, samt asks`, or `none`."""
    return f"${limit:.2f} a day without asking; past it, samt asks" if limit is not None else "none"


BUDGET_QUESTION = "Let samt spend up to how much a day without asking? "
"""S3's question, on a line of its own (screens rule 1: the question last,
one line); what Enter does is the body line above it (`budget_enter`)."""


def budget_enter(default: float | None) -> str:
    """The line above S3's question: what Enter keeps, or the shape of an answer."""
    if default is not None:
        return f"  Enter keeps ${default:.2f}; or type an amount in dollars."
    return "  An amount in dollars, like 0.40."


def _ask_limit(ask, say, default: float | None) -> float:
    say(budget_enter(default))
    while True:
        answer = _read(ask, BUDGET_QUESTION).strip().lstrip("$")
        if not answer and default is not None:
            return default
        try:
            value = float(answer)
        except ValueError:
            say("  a number, in USD, above zero")
            continue
        if value > 0:
            return value
        say("  a number, in USD, above zero")


def _ask_timeout(ask, say, current: float | None) -> float | None:
    """The limit each test command gets, asked after a yes to running them:
    Enter keeps the recorded one, or the default where none is, said as the
    default; a number of seconds, 1 or above, is asked again until it is.
    Returns None for "the default", never the default's number, so an entry
    that kept it stays as it was written."""
    say(follow("How long each test command may take"))
    say("  Seconds before samt gives up on a test command and reports it as not")
    say("  finished. A slow suite needs more; --timeout on one run overrides it.")
    if current is None:
        shown = f"Enter keeps {COMMAND_TIMEOUT:g} (the default); or a number, for example 600"
    else:
        shown = f"Enter keeps {current:g}; or a number"
    while True:
        answer = _read(ask, f"Seconds? {shown}: ").strip()
        if not answer:
            return current
        try:
            value = float(answer)
        except ValueError:
            say(f"  {TIMEOUT_BELOW_ONE}")
            continue
        if value >= 1:
            return value
        say(f"  {TIMEOUT_BELOW_ONE}")


def _ask_price(
    ask, say, provider: Provider, destination: Destination, current: Price | None, *, required: bool
) -> Price | None:
    """The fifth question, on a row that sends no price: two numbers for the
    destination. `current` is the recorded price when the destination is the
    recorded one (the caller drops it otherwise), and is the default; on a
    server on this machine the default is free, and said; with neither,
    Enter is no price -- unless `required` (Automatic), when a number must
    be typed. One number typed makes the other required too."""
    say(one_more("What a call costs"))
    if current is not None:
        defaults: tuple[float | None, float | None] = (current.input_per_million, current.output_per_million)
    elif provider.name == "local" and loopback(destination.base_url):
        say(wrap(LOCAL_FREE))
        defaults = (0.0, 0.0)
    elif provider.name == "local":
        say(wrap(OFF_MACHINE))
        defaults = (None, None)
    else:
        defaults = (None, None)
    where = f"{provider.label} at {destination.base_url}" if provider.key_env is None else provider.label
    say(wrap(f"{provider.label} does not tell samt the price of a call, so you type it here, and samt counts each call against your limit with it."))
    say(wrap(f"Find the price of {destination.model} on {where}, in USD per million tokens."))
    if required:
        say("  Automatic mode needs it.")
    elif defaults[0] is None:
        say("  Enter leaves it untyped: samt then cannot count what a call costs.")
    value_in = _ask_number(ask, say, "Input price", defaults[0], required, "0.40")
    if value_in is None:
        return current
    value_out = _ask_number(ask, say, "Output price", defaults[1], True, "1.60")
    assert value_out is not None
    return Price(input_per_million=value_in, output_per_million=value_out)


def _ask_number(ask, say, label: str, default: float | None, required: bool, example: str) -> float | None:
    shown = f"Enter keeps {default:.2f}" if default is not None else f"for example {example}"
    while True:
        answer = _read(ask, f"{label}? {shown}: ").strip().lstrip("$")
        if not answer:
            if default is not None:
                return default
            if not required:
                return None
            say(f"  {PRICE_BELOW_ZERO}")
            continue
        try:
            value = float(answer)
        except ValueError:
            say(f"  {PRICE_BELOW_ZERO}")
            continue
        if value >= 0:
            return value
        say(f"  {PRICE_BELOW_ZERO}")


def _read(ask: Callable[[str], str], prompt: str) -> str:
    try:
        return ask(prompt)
    except EOFError:
        raise SetupError("no answer (end of input); nothing recorded") from None


# --- the guide's last screen: one Enter does it (the plan) ---
#
# The first run's screen 4: everything the guide does to the folder, one line
# each, in the order it does them, built from facts the caller gathers -- a
# line appears only where it applies -- and one Enter does all of it. Pure:
# the caller runs each line and ticks it.

GUIDE_MODE: Mode = "balanced"
"""The mode one Enter records: samt looks again on its own, for free, and
nothing paid runs on its own. `trust.Consent`'s own default stays Manual, so a
folder never set up still runs and spends nothing in CI."""


@dataclass(frozen=True)
class ReadyFacts:
    """What screen 4 is built from, gathered by the caller (`cli`)."""

    git: bool = False
    """No `.git` here and `git` is on PATH: the line that runs `git init`."""

    gitignore: tuple[str, ...] = ()
    """The names a `.gitignore` created here would hold (`snapshot.SKIP_DIRS`
    names that exist or that the goal's runner will create); empty, no line --
    and a `.gitignore` already here is never edited."""

    note: str | None = None
    """The rules file the one coding agent found here reads, when it has no
    note of samt's yet: `CLAUDE.md`."""

    note_agent: str = ""
    """That agent's name as its documentation spells it: `Claude Code`."""

    note_asked: bool = False
    """No single coding agent found, and no rules file here holds the note:
    the note's own question is asked as the line runs."""

    commands: tuple[str, ...] = ()
    """The test commands the goal quotes, each once, in its order."""

    agents: tuple[str, ...] = ()
    """The coding agents found here, by name as spelled: a stop hook each."""

    pre_commit: bool = False
    """A `.git` is here or the git line creates one: a pre-commit can go in."""

    budget: float | None = None
    """The daily budget a yes at the guide's budget screen chose (S1 of
    the plan): its line, and Automatic recorded with it."""

    lanes: bool | None = None
    """The answer to the guide's `Watch for drift?` screen: its line when
    yes, and `Consent.lanes` recorded with the setup either way."""

    model: str | None = None
    """The model chosen at the guide's model screen, recorded with the setup."""

    model_asked: bool = False
    """The guide's model screen was shown (no model resolved): the `model`
    line says the choice, or that none is chosen."""




NO_MODEL_LINE = "NONE CHOSEN: samt check refuses until samt setup chooses one"
"""The ready screen's `model` line where the model screen left none."""


def ready_lines(facts: ReadyFacts) -> tuple[tuple[str, str], ...]:
    """Screen G4's lines as (name, words) and in the order they run
    (the plan, item 2): git first, so the pre-commit has
    somewhere to go; the hooks and the tests, recorded together; the state
    file last of what is written here, so the first commit passes; the
    snapshot after it, outside the folder, from the tree the coding agent
    starts on. Each appears only where it applies. No mode line: the mode
    recorded (`GUIDE_MODE`) is said once the folder is set up."""
    lines: list[tuple[str, str]] = []
    if facts.git:
        lines.append(("git", "start a repository"))
    if facts.gitignore:
        lines.append((".gitignore", f"ignore {' '.join(facts.gitignore)}"))
    if facts.note is not None:
        lines.append((facts.note, f"add a note for {facts.note_agent}"))
    elif facts.note_asked:
        lines.append(("note", "asks which coding agent, as it runs"))
    if facts.model_asked:
        lines.append(("model", f"{facts.model}, chosen here" if facts.model else NO_MODEL_LINE))
    lines.append(("hooks", _ready_hooks(facts)))
    if facts.commands:
        count = len(facts.commands)
        commands = "command" if count == 1 else f"{count} commands"
        lines.append(("tests", f"RUNS YOUR TESTS: your goal's {commands}, on each check"))
    else:
        lines.append(("tests", "RUNS YOUR TESTS once your goal names a test command"))
    if facts.budget is not None:
        lines.append(("budget", f"up to ${facts.budget:.2f} a day without asking; past it, samt asks"))
    if facts.lanes:
        lines.append(("drift", DRIFT_LINE))
    lines.append(("state", "write PROJECT_STATE.md"))
    lines.append(("snapshot", "note the files as they are, to see what changes later"))
    return tuple(lines)


def _ready_hooks(facts: ReadyFacts) -> str:
    """The hooks line: a check on each commit where git is, and one when
    each coding agent found stops -- with a budget, the closed loop there."""
    agents = list(facts.agents)
    named = agents[0] if len(agents) == 1 else ", ".join(agents[:-1]) + " or " + agents[-1] if agents else ""
    if named and facts.budget is not None:
        # With a budget the stop hook is the closed loop (item 4 of
        # the plan, screen S2's last paragraph).
        loop = f"when {named} stops, check, run the agents, send back what they find"
        return f"check on each commit; {loop}" if facts.pre_commit else loop
    if facts.pre_commit and named:
        return f"check on each commit and when {named} stops"
    if facts.pre_commit:
        return "check on each commit"
    if named:
        return f"check when {named} stops"
    return "none to install: no git and no coding agent here"


def _ours_installed(root: Path) -> bool:
    """Is either hook Samt's own, so a "no" has something to remove?"""
    try:
        planned = hooks.plan_uninstall(root)
    except hooks.HooksError:
        return False
    return any(artifact.changed for artifact in planned.artifacts)
