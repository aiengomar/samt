"""The providers table and the one selection rule (`providers.py`).

The table is a closed list, like `RUNNERS`: every row is pinned here by name,
by key variable and by what the environment may set. The selection rule --
`SAMT_PROVIDER`, else the row chosen at setup, else the single stored key,
else the single exported key, else OpenRouter -- is tested on a dictionary,
never on the process environment, so no test here reads a real key. The module must stay a table: no SDK, nothing of Samt.
"""

from pathlib import Path

import pytest

from samt import env, providers
from samt.providers import (
    BASE_URL_ENV,
    DEFAULT,
    KEY_NAMES,
    MODEL_ENV,
    PROVIDER_ENV,
    PROVIDERS,
    RECORDED,
    Provider,
    Selection,
    select,
    strict_words,
)

REPO = Path(__file__).resolve().parents[1]
FIXTURES = REPO / "tests" / "fixtures" / "probe"


# --- the table ------------------------------------------------------------------------------


def test_the_table_holds_exactly_the_launch_entries_with_openrouter_first():
    assert list(PROVIDERS) == [
        "openrouter",
        "openai",
        "anthropic",
        "gemini",
        "xai",
        "deepseek",
        "mistral",
        "groq",
        "local",
    ]
    assert DEFAULT == "openrouter"


def test_every_entry_is_keyed_by_its_own_name_and_constructs_whole():
    for name, provider in PROVIDERS.items():
        assert isinstance(provider, Provider)
        assert provider.name == name
        assert provider.label and provider.note
        assert provider.forcing in ("documented", "not documented", "unknown")
        assert provider.strict in ("enforced", "ignored", "forwarded", "unknown")
        assert isinstance(provider.priced, bool)


def test_every_remote_entry_has_a_base_url_and_a_key_variable_and_no_row_names_a_default_model():
    for name, provider in PROVIDERS.items():
        if name == "local":
            continue
        assert provider.base_url and provider.base_url.startswith("https://"), name
        assert provider.key_env and provider.key_env.endswith("_API_KEY"), name
    # The default is derived, never written (the plan):
    # five of eight typed here broke within weeks. No row carries one.
    assert not any(hasattr(provider, "default_model") for provider in PROVIDERS.values())
    assert "default_model" not in Provider.__dataclass_fields__


def test_closest_names_the_nearest_ids_by_spelling_then_by_vendor_prefix():
    ids = ["openai/gpt-4.1-mini", "openai/gpt-4.1", "openai/gpt-5-mini", "anthropic/claude-haiku-5.5", "deepseek/deepseek-flash", "deepseek/deepseek-v4-pro"]
    assert providers.closest("openai/gpt-4.1-mini-2024", ids) == ("openai/gpt-4.1-mini", "openai/gpt-5-mini", "openai/gpt-4.1")
    # A retired id with no close spelling: the vendor's ids, in order.
    assert providers.closest("deepseek/deepseek-chat", ids) == ("deepseek/deepseek-flash", "deepseek/deepseek-v4-pro")
    # No prefix, nothing close: nothing named, never a guess.
    assert providers.closest("llama-3.3-70b-versatile", ["openai/gpt-oss-120b", "openai/gpt-oss-20b"]) == ()
    assert providers.closest("gpt-oss-120", ["openai/gpt-oss-120b", "gpt-oss-120b"], limit=1) == ("gpt-oss-120b",)
    assert providers.closest("x", []) == ()


def test_local_needs_no_key_and_has_no_endpoint_of_its_own():
    local = PROVIDERS["local"]
    assert local.base_url is None and local.key_env is None
    assert local.priced is False
    assert "Ollama" in local.note and "LM Studio" in local.note and "prose" in local.note


def test_only_openrouter_is_priced():
    assert [name for name, provider in PROVIDERS.items() if provider.priced] == ["openrouter"]


def test_openrouters_two_request_keys_are_openrouters_alone():
    assert dict(PROVIDERS["openrouter"].extra_body) == {
        "provider": {"require_parameters": True},
        "usage": {"include": True},
    }
    for name, provider in PROVIDERS.items():
        if name != "openrouter":
            assert dict(provider.extra_body) == {}, name


def test_the_table_cannot_be_edited_in_place():
    with pytest.raises(TypeError):
        PROVIDERS["x"] = PROVIDERS["openai"]  # type: ignore[index]
    with pytest.raises(TypeError):
        PROVIDERS["openrouter"].extra_body["usage"] = {}  # type: ignore[index]
    with pytest.raises(AttributeError):
        PROVIDERS["openai"].priced = True  # type: ignore[misc]


def test_the_strict_column_follows_each_providers_documentation():
    assert PROVIDERS["openai"].strict == "enforced"
    assert PROVIDERS["deepseek"].strict == "enforced" and PROVIDERS["deepseek"].base_url.endswith("/beta")
    assert PROVIDERS["anthropic"].strict == "ignored"
    assert PROVIDERS["mistral"].strict == "ignored"
    assert PROVIDERS["groq"].strict == "ignored"
    assert PROVIDERS["openrouter"].strict == "forwarded"
    # The Gemini row goes to the native generateContent API (2026-10-13,
    # the plan): the forced call is documented there,
    # there is no strict field, and the note says how thinking is billed.
    gemini = PROVIDERS["gemini"]
    assert gemini.forcing == "documented" and gemini.strict == "unknown" and "prose" not in gemini.note
    assert "ANY" in gemini.note and "allowedFunctionNames" in gemini.note and "thinking" in gemini.note
    assert gemini.base_url == "https://generativelanguage.googleapis.com/v1beta"


def test_the_wire_column_is_gemini_on_one_row_and_chat_on_every_other():
    assert PROVIDERS["gemini"].wire == "gemini"
    assert [name for name, provider in PROVIDERS.items() if provider.wire != "chat"] == ["gemini"]
    for provider in PROVIDERS.values():
        assert provider.wire in ("chat", "gemini")
    assert [name for name, provider in PROVIDERS.items() if provider.forcing != "documented"] == ["local"]


def test_strict_words_say_what_the_doctor_prints_per_standing():
    assert strict_words(PROVIDERS["openai"]) == "the provider holds each reply to that shape (documented)"
    assert strict_words(PROVIDERS["groq"]) == "groq does not hold replies to that shape (documented)"
    assert strict_words(PROVIDERS["openrouter"]) == (
        "openrouter passes the shape on to the model's own provider, which may not hold replies to it"
    )
    assert strict_words(PROVIDERS["xai"]) == "whether xai holds replies to that shape is not known"
    # Setup's probe's words, never the wire's: no "strict", "upstream" or "forced".
    for provider in PROVIDERS.values():
        words = strict_words(provider)
        assert not any(jargon in words for jargon in ("strict", "upstream", "forced", "honoured")), words


# --- the key names and what a .env may set --------------------------------------------------


def test_key_names_are_every_key_variable_in_table_order_and_nothing_twice():
    assert KEY_NAMES == (
        "OPENROUTER_API_KEY",
        "OPENAI_API_KEY",
        "ANTHROPIC_API_KEY",
        "GEMINI_API_KEY",
        "XAI_API_KEY",
        "DEEPSEEK_API_KEY",
        "MISTRAL_API_KEY",
        "GROQ_API_KEY",
    )
    assert len(set(KEY_NAMES)) == len(KEY_NAMES)


def test_what_a_dot_env_may_set_is_the_tables_names_and_the_three_selection_variables():
    # The lever list grows only with a table row; `env.py` spells it out to
    # keep its imports empty, so the two are pinned equal from both sides.
    assert set(env.ALLOWED) == {*KEY_NAMES, MODEL_ENV, PROVIDER_ENV, BASE_URL_ENV}
    assert (PROVIDER_ENV, BASE_URL_ENV, MODEL_ENV) == ("SAMT_PROVIDER", "SAMT_BASE_URL", "SAMT_MODEL")


# --- the selection rule ---------------------------------------------------------------------


def test_no_key_and_no_name_is_openrouter_by_default():
    chosen = select({})
    assert chosen.provider is PROVIDERS["openrouter"]
    assert chosen.base_url == "https://openrouter.ai/api/v1"
    assert chosen.source == "default; no key exported or stored"
    assert chosen.problem is None and chosen.note is None


@pytest.mark.parametrize("name", [name for name in PROVIDERS if name != "local"])
def test_one_key_exported_picks_its_provider(name: str):
    key = PROVIDERS[name].key_env
    chosen = select({key: "x"})
    assert chosen.provider is PROVIDERS[name]
    assert chosen.source == f"the one key exported, {key}"
    assert chosen.base_url == PROVIDERS[name].base_url


def test_an_exported_empty_key_still_picks_its_provider():
    # Presence decides, as in `env.apply`; the doctor's key line says it is empty.
    chosen = select({"OPENAI_API_KEY": ""})
    assert chosen.provider.name == "openai"


def test_several_keys_exported_is_openrouter_and_the_words_name_them():
    chosen = select({"OPENAI_API_KEY": "a", "GROQ_API_KEY": "b"})
    assert chosen.provider.name == "openrouter"
    assert chosen.source == (
        "default; 2 keys exported (OPENAI_API_KEY, GROQ_API_KEY) and SAMT_PROVIDER unset"
    )


def test_samt_provider_names_the_row_whatever_keys_are_exported():
    chosen = select({PROVIDER_ENV: "groq", "OPENAI_API_KEY": "a", "OPENROUTER_API_KEY": "b"})
    assert chosen.provider.name == "groq" and chosen.source == PROVIDER_ENV
    assert select({PROVIDER_ENV: " OpenAI "}).provider.name == "openai"  # case and space forgiven


def test_a_name_outside_the_table_is_a_problem_not_a_fallback():
    chosen = select({PROVIDER_ENV: "opnai", "OPENAI_API_KEY": "a"})
    assert chosen.problem == (
        "SAMT_PROVIDER=opnai names no provider Samt knows; one of "
        "openrouter, openai, anthropic, gemini, xai, deepseek, mistral, groq, local"
    )
    assert chosen.source == "SAMT_PROVIDER=opnai"


def test_an_empty_samt_provider_is_unset():
    assert select({PROVIDER_ENV: "", "OPENAI_API_KEY": "a"}).provider.name == "openai"


def test_local_is_never_inferred_and_needs_a_base_url():
    assert select({}).provider.name != "local"
    chosen = select({PROVIDER_ENV: "local"})
    assert chosen.provider.name == "local" and chosen.base_url is None
    assert chosen.problem == (
        "SAMT_PROVIDER=local needs SAMT_BASE_URL to name the server "
        "(Ollama: http://localhost:11434/v1, LM Studio: http://localhost:1234/v1)"
    )


def test_local_takes_its_endpoint_from_samt_base_url():
    chosen = select({PROVIDER_ENV: "local", BASE_URL_ENV: "http://localhost:11434/v1"})
    assert chosen.problem is None
    assert chosen.base_url == "http://localhost:11434/v1"
    assert chosen.label == "the local server at http://localhost:11434/v1"
    assert chosen.wire == "local at http://localhost:11434/v1"


@pytest.mark.parametrize("url", ["localhost:11434/v1", "ftp://x", "file:///etc/passwd", "   "])
def test_a_base_url_that_is_not_http_is_a_problem(url: str):
    chosen = select({PROVIDER_ENV: "local", BASE_URL_ENV: url})
    assert chosen.base_url is None
    assert chosen.problem in (
        "SAMT_BASE_URL must start with http:// or https://",
        "SAMT_PROVIDER=local needs SAMT_BASE_URL to name the server "
        "(Ollama: http://localhost:11434/v1, LM Studio: http://localhost:1234/v1)",
    )


def test_a_base_url_beside_a_remote_provider_is_ignored_and_said():
    chosen = select({"OPENAI_API_KEY": "a", BASE_URL_ENV: "http://localhost:1"})
    assert chosen.base_url == "https://api.openai.com/v1"
    assert chosen.note == "SAMT_BASE_URL is ignored: openai has its own base URL; SAMT_PROVIDER=local uses it"
    assert chosen.problem is None


def test_the_label_and_the_wire_name_the_provider_and_its_endpoint():
    chosen = select({})
    assert chosen.label == "OpenRouter"
    assert chosen.wire == "openrouter at https://openrouter.ai/api/v1"
    assert select({"XAI_API_KEY": "k"}).wire == "xai at https://api.x.ai/v1"


def test_the_provider_chosen_at_setup_ranks_between_samt_provider_and_an_exported_key():
    from samt.providers import Chosen

    chosen = Chosen("openrouter", "https://openrouter.ai/api/v1", " on 2026-10-10")
    # The choice made at a terminal beats an inference from whichever key is
    # in the shell (decided 2026-10-10), and the other key is said.
    found = select({"OPENAI_API_KEY": "k"}, chosen=chosen)
    assert found.provider.name == "openrouter" and found.base_url == "https://openrouter.ai/api/v1"
    assert found.source == "chosen at samt setup on 2026-10-10"
    assert found.passed == ("OPENAI_API_KEY is in the environment; SAMT_PROVIDER=openai uses it",) and found.note is None
    assert select({"OPENROUTER_API_KEY": "k"}, chosen=chosen).passed == ()
    # SAMT_PROVIDER beats the choice.
    assert select({PROVIDER_ENV: "openai"}, chosen=chosen).provider.name == "openai"
    # A row Samt does not know chooses nothing.
    assert select({"OPENAI_API_KEY": "k"}, chosen=Chosen("gone", "https://x/v1", "")).provider.name == "openai"


def test_the_one_key_stored_ranks_above_an_exported_key_and_the_passed_over_key_is_named():
    # Decided 2026-10-21 (the plan, Part 3): a key stored at
    # `samt setup` was typed into samt on purpose; a key exported is often
    # another program's (Gemini CLI reads GEMINI_API_KEY). Before this, an
    # OpenRouter key stored for every folder lost to GEMINI_API_KEY on a
    # folder never set up, and the run went to a row with no model.
    found = select({}, stored=("OPENAI_API_KEY",))
    assert found.provider.name == "openai" and found.source == "the key stored for OpenAI" and found.stored
    assert found.note is None and found.passed == ()
    passed = select({"GEMINI_API_KEY": "k"}, stored=("OPENROUTER_API_KEY",))
    assert passed.provider.name == "openrouter" and passed.source == "the key stored for OpenRouter"
    assert passed.passed == ("GEMINI_API_KEY is in the environment; SAMT_PROVIDER=gemini uses it",)
    # The same key stored and exported: one row, nothing passed over.
    assert select({"OPENAI_API_KEY": "k"}, stored=("OPENAI_API_KEY",)).passed == ()
    # Two exported, one stored: the stored one still decides, and both are named.
    both = select({"GEMINI_API_KEY": "k", "XAI_API_KEY": "k"}, stored=("OPENROUTER_API_KEY",))
    assert both.provider.name == "openrouter"
    assert both.passed == (
        "GEMINI_API_KEY is in the environment; SAMT_PROVIDER=gemini uses it",
        "XAI_API_KEY is in the environment; SAMT_PROVIDER=xai uses it",
    )
    # Nothing stored: the one key exported, as before.
    assert select({"XAI_API_KEY": "k"}).provider.name == "xai"
    assert select({}).source == "default; no key exported or stored"
    # Several stored is the default whatever is exported: ambiguity at a level
    # stops the inference, as several exported did before, and the words say so.
    several = select({"GEMINI_API_KEY": "k"}, stored=("OPENAI_API_KEY", "XAI_API_KEY"))
    assert several.provider.name == "openrouter"
    assert several.source == "default; 2 keys stored (OPENAI_API_KEY, XAI_API_KEY) and SAMT_PROVIDER unset"
    # A name outside the table is not a stored key of any row.
    assert select({}, stored=("SAMT_MODEL",)).source == "default; no key exported or stored"
    assert select({"XAI_API_KEY": "k"}, stored=("SAMT_MODEL",)).provider.name == "xai"


def test_a_local_server_chosen_at_setup_brings_its_address():
    from samt.providers import Chosen

    local = Chosen("local", "http://localhost:11434/v1", "")
    found = select({}, chosen=local)
    assert found.provider.name == "local" and found.base_url == "http://localhost:11434/v1" and found.problem is None
    # SAMT_BASE_URL still names the server when set (and automatic work is held to the destination).
    assert select({BASE_URL_ENV: "http://localhost:1234/v1"}, chosen=local).base_url == "http://localhost:1234/v1"


def test_select_reads_the_process_environment_when_given_none(monkeypatch):
    monkeypatch.setenv("MISTRAL_API_KEY", "k")
    assert select().provider.name == "mistral"


def test_a_selection_never_carries_a_value():
    chosen = select({"OPENAI_API_KEY": "sk-secret-value", PROVIDER_ENV: "openai"})
    assert "sk-secret-value" not in repr(chosen)
    assert isinstance(chosen, Selection)


# --- the module stays a table ---------------------------------------------------------------


def test_the_module_imports_no_sdk_and_nothing_of_samt():
    source = (REPO / "src" / "samt" / "providers.py").read_text(encoding="utf-8")
    assert "import openai" not in source and "from openai" not in source
    assert "from samt" not in source and "import samt" not in source
    assert "import httpx" not in source and "import socket" not in source


def test_recorded_is_exactly_the_probe_fixtures_on_disk():
    # A provider is said `unrecorded` on the doctor's line until a probe on
    # it has been recorded (`SAMT_RECORD=1`, tests/test_doctor.py) -- and the
    # tuple is never typed alone: it equals the fixture files, both ways.
    on_disk = {path.stem for path in FIXTURES.glob("*.json")} if FIXTURES.is_dir() else set()
    assert RECORDED == frozenset(on_disk)
    assert RECORDED <= set(PROVIDERS)


def test_groqs_list_hides_the_models_samt_cannot_use():
    # Found 2026-12-22: Groq's list, which says nothing of what each model
    # does, offered speech, text-to-speech and safety models at setup.
    from samt.measure import Listing
    from samt.setup import candidates

    groq = PROVIDERS["groq"]
    ids = (
        "whisper-large-v3",
        "whisper-large-v3-turbo",
        "canopylabs/orpheus-v1-english",
        "playai-tts",
        "meta-llama/llama-prompt-guard-2-86m",
        "meta-llama/llama-guard-4-12b",
        "openai/gpt-oss-safeguard-20b",
        "llama-3.3-70b-versatile",
        "openai/gpt-oss-120b",
        "qwen/qwen3-32b",
    )
    offered = [each.model for each in candidates(Listing(frozenset(ids)), groq)]
    assert offered == ["llama-3.3-70b-versatile", "openai/gpt-oss-120b", "qwen/qwen3-32b"]
    assert groq.hides("Whisper-Large-V3") and not groq.hides("openai/gpt-oss-120b")
    # Every other row hides nothing by name.
    assert all(not row.not_chat for name, row in PROVIDERS.items() if name != "groq")
