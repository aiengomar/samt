"""The providers table: where a model call goes, chosen by name from a closed list.

One entry per provider Samt can be pointed at, the way `models.RUNNERS` is one
entry per runner and `bearing.NEUTRALIZERS` one per language: a closed table,
each row a fact from the provider's published documentation, pinned by a
test. A row says where its endpoint is, which variable holds its key,
whether a named tool call can be forced there, what becomes of `strict` on
its wire, whether its responses carry a price, and the request keys only it
accepts. No row names a default model (removed 2026-10-10,
the plan): five of eight typed here broke within
weeks, retired or restricted by their providers, and a default written in
a table is a fact about a provider on one day. The model a call goes to is
`proposer.resolution`'s -- `SAMT_MODEL`, else the destination the user
chose at `samt setup`, else the best measured standing the provider's free
list still shows (`measure.derived`), else a refusal that names `samt
setup`; `closest` here is what that refusal and the doctor's `listed` line
name beside an id the list does not hold. Nothing here reads a
key's value, opens a socket or imports the SDK — this module is a table and
a lookup, so `env.py`, `verifier.py` and `ledger.py` may know what it says
without touching anything that talks to a model.

Selection (`select`) is one rule, written once, in five steps:
`SAMT_PROVIDER` names an entry; else the provider chosen at `samt setup`
for the project (the sealed destination's row, `chosen`); else the one
whose key is the single key stored (`stored`, the names `keystore.held`
records); else the one whose key is the single key exported; else
OpenRouter, the default. The choice made at a terminal ranks above the
inference from whichever key is in the shell (decided 2026-10-10): Samt
never switches what the user chose. A key stored ranks above a key
exported (decided 2026-10-21, the plan, Part 3): a stored key
was typed into samt on purpose, while an exported one is often there for
another program -- Gemini CLI reads `GEMINI_API_KEY`, the OpenAI SDK
`OPENAI_API_KEY` -- and the stored key is this machine's, not one
folder's, so a folder never set up met the other program's provider. The
key passed over is said (`note`). `proposer.selected` fills in the two arguments for a
project; this module stays a table and a lookup. A `local` entry covers
any OpenAI-compatible server (Ollama, LM Studio, vLLM); it needs no key and
takes its endpoint from `SAMT_BASE_URL`, else from the address chosen at
setup. The names in `KEY_NAMES`,
plus `SAMT_MODEL`, `SAMT_PROVIDER` and `SAMT_BASE_URL`, are exactly what a
project's `.env` may set (`env.ALLOWED`): each is a lever a cloned repository
holds, on purpose — a `.env` can point Samt at a different *server* — which is
why `samt doctor` and the price line print the provider and its base URL
beside the model, before the first call.

What the table says about `strict` and a forced tool call is a statement
about availability, never about safety: every claim that comes back is judged
by the same gate whatever the wire enforced (`proposer.parse_proposal`), and a
provider that cannot be made to call the tool fails a run as `answered in
prose`, exit 2 — the user is told here, before paying for that run.

Price: only OpenRouter puts a cost on its responses. On every other provider
the ledger has no figure of the provider's, and a call that might not be
counted cannot be held against a daily limit — so `ledger.allowed` refuses
automatic paid work on an unpriced provider before the call is made, unless
the user typed a price for the destination at `samt setup` (`trust.Price`,
USD per million tokens; the ledger then counts the provider's token counts
times it, marked as an estimate). The destination -- one provider, one
model, one endpoint, `trust.Destination` -- is itself confirmed at a
terminal, on every row, and automatic work goes nowhere else: `SAMT_MODEL`,
`SAMT_PROVIDER` and `SAMT_BASE_URL` may come from a project's `.env`, which
an agent can write, and each one moves the text -- on OpenRouter the model
id names the vendor the request is forwarded to. A typed run at a
terminal is never blocked. A price table of Samt's own is never shipped and
never fetched: it would drift, and a wrong number under a hard limit is
worse than none.
"""

import os
from collections.abc import Collection, Mapping
from difflib import get_close_matches
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Literal

PROVIDER_ENV = "SAMT_PROVIDER"
BASE_URL_ENV = "SAMT_BASE_URL"
MODEL_ENV = "SAMT_MODEL"

Forcing = Literal["documented", "not documented", "unknown"]
"""Whether the provider documents `tool_choice` naming one function — the
one way a proposal is made a tool call rather than prose."""

Strict = Literal["enforced", "ignored", "forwarded", "unknown"]
"""What the provider's documentation says it does with `strict` on a
function: enforces the schema while the model writes, ignores the field,
forwards it to an upstream that may or may not, or says nothing."""

Wire = Literal["chat", "gemini"]
"""The shape a call takes on the row: `chat`, the OpenAI chat-completions
shape through the SDK; `gemini`, Google's native `generateContent` through
a translation of the same body (`gemini.py`, the plan,
2026-10-13). Read by `proposer.make_client` alone, which hands back the
client for the shape; every door builds the one neutral body either way."""


@dataclass(frozen=True)
class Provider:
    """One row of the table. Every field is a fact for display or for building
    the request; none is a verdict and none is read by the verifier."""

    name: str
    """The word `SAMT_PROVIDER` takes."""
    label: str
    """How a message names it: `OpenRouter`, `the local server`."""
    base_url: str | None
    """The endpoint; None when `SAMT_BASE_URL` names it (`local`)."""
    key_env: str | None
    """The variable holding the key; None when no key is read (`local`)."""
    forcing: Forcing
    strict: Strict
    priced: bool
    """Whether a response carries the call's cost in USD."""
    extra_body: Mapping[str, Any]
    """Request keys only this provider accepts; empty for most."""
    note: str
    """What the user is told about this row, in one sentence or two."""
    wire: Wire = "chat"
    not_chat: tuple[str, ...] = ()
    """Pieces of a model id that name a model samt cannot use on this row
    -- speech to text, text to speech, a safety classifier -- on a list that
    says nothing of what each model does (Groq's, found 2026-12-22: whisper,
    orpheus, prompt-guard and safeguard were offered). Matched without case;
    such a model is not offered, and stays typeable by name."""

    def hides(self, model: str) -> bool:
        """Is `model` one this row's list should not offer (`not_chat`)?"""
        folded = model.casefold()
        return any(piece in folded for piece in self.not_chat)


_NONE: Mapping[str, Any] = MappingProxyType({})

PROVIDERS: Mapping[str, Provider] = MappingProxyType(
    {
        "openrouter": Provider(
            name="openrouter",
            label="OpenRouter",
            base_url="https://openrouter.ai/api/v1",
            key_env="OPENROUTER_API_KEY",
            forcing="documented",
            strict="forwarded",
            priced=True,
            extra_body=MappingProxyType(
                {"provider": {"require_parameters": True}, "usage": {"include": True}}
            ),
            note=(
                "the request is forwarded to the vendor the model id names, under that vendor's terms; "
                "strict is forwarded to the upstream and enforced only if it enforces it; "
                "provider.require_parameters is best-effort routing to upstreams that take "
                "tools; usage.include puts the call's cost on the response"
            ),
        ),
        "openai": Provider(
            name="openai",
            label="OpenAI",
            base_url="https://api.openai.com/v1",
            key_env="OPENAI_API_KEY",
            forcing="documented",
            strict="enforced",
            priced=False,
            extra_body=_NONE,
            note="strict is OpenAI's own parameter and the schema is enforced while the model writes",
        ),
        "anthropic": Provider(
            name="anthropic",
            label="Anthropic",
            base_url="https://api.anthropic.com/v1/",
            key_env="ANTHROPIC_API_KEY",
            forcing="documented",
            strict="ignored",
            priced=False,
            extra_body=_NONE,
            note=(
                "the OpenAI-compatibility layer, documented as not production-ready; "
                "strict is ignored there (documented)"
            ),
        ),
        "gemini": Provider(
            name="gemini",
            label="Google Gemini",
            base_url="https://generativelanguage.googleapis.com/v1beta",
            key_env="GEMINI_API_KEY",
            forcing="documented",
            strict="unknown",
            priced=False,
            extra_body=_NONE,
            note=(
                "the native generateContent API, by translation of the same body (gemini.py): one "
                "named function is forced (functionCallingConfig mode ANY, allowedFunctionNames); "
                "there is no strict field; the price typed at setup counts thinking tokens as "
                "output, as Google bills them"
            ),
            wire="gemini",
        ),
        "xai": Provider(
            name="xai",
            label="xAI",
            base_url="https://api.x.ai/v1",
            key_env="XAI_API_KEY",
            forcing="documented",
            strict="unknown",
            priced=False,
            extra_body=_NONE,
            note="strict is not on its function-calling page",
        ),
        "deepseek": Provider(
            name="deepseek",
            label="DeepSeek",
            base_url="https://api.deepseek.com/beta",
            key_env="DEEPSEEK_API_KEY",
            forcing="documented",
            strict="enforced",
            priced=False,
            extra_body=_NONE,
            note="the /beta base URL, the one where strict is documented",
        ),
        "mistral": Provider(
            name="mistral",
            label="Mistral",
            base_url="https://api.mistral.ai/v1",
            key_env="MISTRAL_API_KEY",
            forcing="documented",
            strict="ignored",
            priced=False,
            extra_body=_NONE,
            note="no strict field in its API, so the flag is ignored",
        ),
        "groq": Provider(
            name="groq",
            label="Groq",
            base_url="https://api.groq.com/openai/v1",
            key_env="GROQ_API_KEY",
            forcing="documented",
            strict="ignored",
            priced=False,
            extra_body=_NONE,
            note="strict is documented as not supported, so the flag is ignored",
            not_chat=("whisper", "orpheus", "tts", "prompt-guard", "llama-guard", "safeguard"),
        ),
        "local": Provider(
            name="local",
            label="the local server",
            base_url=None,
            key_env=None,
            forcing="unknown",
            strict="unknown",
            priced=False,
            extra_body=_NONE,
            note=(
                "any OpenAI-compatible server named by SAMT_BASE_URL (Ollama: "
                "http://localhost:11434/v1, LM Studio: http://localhost:1234/v1, vLLM). "
                "Ollama lists tool_choice as unsupported and LM Studio takes only "
                "none/auto/required, so a run there may end in `answered in prose`, exit 2; "
                "vLLM honours a named tool with --enable-auto-tool-choice. No key is read, "
                "and SAMT_MODEL must name the model"
            ),
        ),
    }
)
"""The closed table. Adding a row is a deliberate act: it hands every `.env` a
new key name (`env.ALLOWED`) and the verifier one more name to strip."""

DEFAULT = "openrouter"

STORED = "the key stored for {label}"
"""`Selection.source` where the single key stored chose the row, by the
provider's label (item 16 of the plan): a
variable's name, `OPENROUTER_API_KEY`, read as something to create."""

KEY_NAMES: tuple[str, ...] = tuple(
    provider.key_env for provider in PROVIDERS.values() if provider.key_env
)
"""Every key variable in the table, in table order. What `.env` may set, what
a child process never sees."""

RECORDED: frozenset[str] = frozenset({"gemini"})
"""Providers with a recorded probe under tests/fixtures/probe/, replayed by
the doctor's tests so a real response shape is pinned. Typed by the user
(`SAMT_RECORD=1`), never by a test on its own; a test pins this equal to the
fixtures on disk. A provider not here is said `unrecorded` on the doctor's
line until one exists."""


@dataclass(frozen=True)
class Chosen:
    """The provider the user chose at `samt setup` for a project -- the row
    of the sealed destination -- with its endpoint and when (` on
    2026-10-10`), as `proposer.selected` reads it from the trust file."""

    provider: str
    base_url: str
    when: str = ""


@dataclass(frozen=True)
class Selection:
    """What `select` decided: the row, its endpoint, and how it was chosen —
    for the doctor's line and for every message that names the provider."""

    provider: Provider
    base_url: str | None
    source: str
    """How the row was chosen, in words: `SAMT_PROVIDER`, `chosen at samt
    setup on 2026-10-10`, `the one key exported, OPENAI_API_KEY`, `the key
    stored for OpenAI` (`STORED`), `default; no key exported or stored`."""
    problem: str | None = None
    """Why no call can be made with this selection, or None."""
    note: str | None = None
    """Something worth one line and no more: `SAMT_BASE_URL` ignored."""
    passed: tuple[str, ...] = ()
    """A key in the environment the rule passed over, one line each
    (`passed_over`): said by setup's provider question and `samt doctor`,
    and elsewhere under `--details` only (decided 2026-10-26: it printed on
    every run and changed nothing the user had to do)."""

    @property
    def stored(self) -> bool:
        """Was the row chosen as the one whose key is the single key stored?
        Then the callers add where it is kept (`doctor.source_words`): this
        module imports nothing of Samt's, the store included."""
        return self.source == STORED.format(label=self.provider.label)

    @property
    def label(self) -> str:
        """`OpenRouter`, or `the local server at http://localhost:11434/v1`."""
        if self.provider.key_env is None and self.base_url:
            return f"{self.provider.label} at {self.base_url}"
        return self.provider.label

    @property
    def wire(self) -> str:
        """`openrouter at https://openrouter.ai/api/v1`: the words the price
        line and the doctor print beside the model, before the first call."""
        return f"{self.provider.name} at {self.base_url or '(no base URL)'}"


def select(
    environ: Mapping[str, str] | None = None,
    *,
    chosen: Chosen | None = None,
    stored: Collection[str] = (),
) -> Selection:
    """The one rule for which provider a call goes to.

    `SAMT_PROVIDER` names a row (a name outside the table is a problem, not a
    fallback: a typo must not quietly send the call to OpenRouter). Unset,
    the row chosen at `samt setup` for the project (`chosen`); else the one
    whose key is the single key stored (`stored`); else the one whose key
    is the single key present in the environment; none or several at a
    level is the default, and the words say which keys were seen so the
    doctor can print them. Beside a choice or a stored key, a key in the
    environment for another row is said (`passed`), with the variable that
    would use it. `local` is never inferred -- it has no key to infer from --
    and needs an `http://` or `https://` address: `SAMT_BASE_URL`, else the
    one chosen at setup. `SAMT_BASE_URL` beside any other row is ignored and
    said. Presence decides, as in `env.apply`: an exported empty key is still
    the user's choice of provider, and the key line says it is empty.
    """
    env = os.environ if environ is None else environ
    named = (env.get(PROVIDER_ENV) or "").strip()
    exported = [name for name in KEY_NAMES if name in env]
    held = [name for name in KEY_NAMES if name in stored]
    picked = PROVIDERS.get(chosen.provider.lower()) if chosen is not None else None
    notes: list[str] = []
    passed: tuple[str, ...] = ()
    if named:
        provider = PROVIDERS.get(named.lower())
        if provider is None:
            return Selection(
                PROVIDERS[DEFAULT],
                PROVIDERS[DEFAULT].base_url,
                f"{PROVIDER_ENV}={named}",
                problem=(
                    f"{PROVIDER_ENV}={named} names no provider Samt knows; "
                    f"one of {', '.join(PROVIDERS)}"
                ),
            )
        source = PROVIDER_ENV
    elif picked is not None:
        provider = picked
        source = f"chosen at samt setup{chosen.when if chosen else ''}"
        passed = tuple(passed_over(provider, exported))
    elif len(held) == 1:
        (key,) = held
        provider = next(row for row in PROVIDERS.values() if row.key_env == key)
        source = STORED.format(label=provider.label)
        passed = tuple(passed_over(provider, exported))
    elif held:
        provider = PROVIDERS[DEFAULT]
        source = f"default; {len(held)} keys stored ({', '.join(held)}) and {PROVIDER_ENV} unset"
    elif len(exported) == 1:
        (key,) = exported
        provider = next(row for row in PROVIDERS.values() if row.key_env == key)
        source = f"the one key exported, {key}"
    elif exported:
        provider = PROVIDERS[DEFAULT]
        source = f"default; {len(exported)} keys exported ({', '.join(exported)}) and {PROVIDER_ENV} unset"
    else:
        provider = PROVIDERS[DEFAULT]
        source = "default; no key exported or stored"

    url = (env.get(BASE_URL_ENV) or "").strip()
    if provider.base_url is None:
        if not url and picked is provider and chosen is not None:
            url = chosen.base_url
        if not url:
            return Selection(
                provider,
                None,
                source,
                problem=(
                    f"{PROVIDER_ENV}={provider.name} needs {BASE_URL_ENV} to name the server "
                    "(Ollama: http://localhost:11434/v1, LM Studio: http://localhost:1234/v1)"
                ),
            )
        if not url.startswith(("http://", "https://")):
            return Selection(
                provider,
                None,
                source,
                problem=f"{BASE_URL_ENV} must start with http:// or https://",
            )
        return Selection(provider, url, source, note="; ".join(notes) or None, passed=passed)
    if url:
        notes.insert(
            0,
            f"{BASE_URL_ENV} is ignored: {provider.name} has its own base URL; {PROVIDER_ENV}=local uses it",
        )
    return Selection(provider, provider.base_url, source, note="; ".join(notes) or None, passed=passed)


def passed_over(provider: Provider, exported: Collection[str]) -> list[str]:
    """One line per key in the environment that the selection passed over
    -- another row's, beside a choice or a stored key -- naming the variable
    that would use it: `GEMINI_API_KEY is in the environment;
    SAMT_PROVIDER=gemini uses it`. The key is named, never read."""
    return [
        f"{key} is in the environment; {PROVIDER_ENV}={row.name} uses it"
        for key in exported
        if key != provider.key_env
        for row in (next(each for each in PROVIDERS.values() if each.key_env == key),)
    ]


def closest(model: str, ids: Collection[str], limit: int = 3) -> tuple[str, ...]:
    """The ids on a provider's list nearest to `model`, for a refusal or
    the doctor's `listed` line to name: the closest by spelling first
    (`difflib`, at most `limit`), then -- when fewer than `limit` and the
    id carries a vendor prefix, as OpenRouter's do -- ids sharing that
    prefix, in the list's sorted order. Names only; nothing is sent to
    any of them."""
    found = list(get_close_matches(model, sorted(ids), n=limit, cutoff=0.5))
    vendor = model.split("/", 1)[0] + "/" if "/" in model else None
    if vendor and len(found) < limit:
        for each in sorted(ids):
            if each.startswith(vendor) and each not in found:
                found.append(each)
            if len(found) >= limit:
                break
    return tuple(found)


def strict_words(provider: Provider) -> str:
    """What the doctor says about `strict` on this provider's wire, in the
    words setup's probe uses for the same reply: the shape samt needs, and
    whether the provider holds a reply to it. Until 2026-11-04 (step 14 of
    the plan) "strict forwarded by openrouter, enforced
    only if the upstream does" -- the jargon the screens polish took out of
    setup's probe -- so the same probe read two ways."""
    if provider.strict == "enforced":
        return "the provider holds each reply to that shape (documented)"
    if provider.strict == "ignored":
        return f"{provider.name} does not hold replies to that shape (documented)"
    if provider.strict == "forwarded":
        return f"{provider.name} passes the shape on to the model's own provider, which may not hold replies to it"
    return f"whether {provider.name} holds replies to that shape is not known"
