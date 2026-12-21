"""The trust file: outside the repo, Manual by default, Automatic never without a
limit, pause always folded in.

`tests/conftest.py` points `trust.config_dir` at a temporary directory for every
test, so nothing here touches the developer's own file; the first tests below
pin that the seam is the only path to the file.
"""

import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest
from pydantic import ValidationError

from samt import trust
from samt.proposer import MODEL
from samt.trust import (
    DEFAULT,
    FILE,
    MODES,
    SEAL,
    Consent,
    Destination,
    Price,
    Trust,
    TrustError,
    fingerprint,
    key,
    load,
    path,
    pause,
    platform_dir,
    read,
    resume,
    save,
)

NOW = datetime(2026, 9, 25, 12, 0, 0, tzinfo=timezone.utc)


# --- where the file lives -------------------------------------------------------


def test_the_file_lives_under_the_redirected_config_dir_and_nowhere_in_the_project(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    where = save(root, Consent(mode="balanced"), now=NOW)
    assert where == path() == trust.config_dir() / FILE
    assert where.is_file()
    assert not str(where).startswith(str(root))
    assert list(root.iterdir()) == []  # nothing written inside the project


def test_the_platform_rule(tmp_path):
    home = tmp_path / "home"
    assert platform_dir("win32", {"LOCALAPPDATA": r"C:\Users\x\AppData\Local"}, home) == Path(
        r"C:\Users\x\AppData\Local"
    ) / "samt"
    assert platform_dir("win32", {}, home) == home / "AppData" / "Local" / "samt"
    assert platform_dir("darwin", {"XDG_CONFIG_HOME": "/ignored"}, home) == home / "Library" / "Application Support" / "samt"
    assert platform_dir("linux", {"XDG_CONFIG_HOME": "/xdg"}, home) == Path("/xdg") / "samt"
    assert platform_dir("linux", {}, home) == home / ".config" / "samt"


def test_no_samt_variable_moves_the_file(monkeypatch):
    # The location is the platform's own rule; nothing a shell exports under
    # SAMT_* -- and so nothing a `.env` could ever set -- points it elsewhere.
    monkeypatch.setenv("SAMT_CONFIG_DIR", "/elsewhere")
    monkeypatch.setenv("SAMT_TRUST", "/elsewhere/trust.json")
    home = Path("/home/u")
    assert platform_dir("linux", dict(os.environ, XDG_CONFIG_HOME="/xdg"), home) == Path("/xdg") / "samt"


def test_a_trust_file_inside_the_project_is_ignored(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    (root / FILE).write_text(
        json.dumps({"trust_version": 1, "projects": {key(root): {"mode": "automatic", "daily_limit_usd": 9}}}),
        encoding="utf-8",
    )
    (root / ".samt").mkdir()
    (root / ".samt" / FILE).write_text("{}", encoding="utf-8")
    consent, note = load(root)
    assert consent == DEFAULT and note is None


# --- the default and the shape -------------------------------------------------------


def test_an_unknown_folder_is_manual_with_nothing_allowed(tmp_path):
    consent, note = load(tmp_path)
    assert consent == DEFAULT
    assert consent.mode == "manual" and not consent.run_tests and not consent.hooks
    assert consent.daily_limit_usd is None and not consent.paused and not consent.set_up
    assert note is None


def test_automatic_cannot_be_constructed_without_a_limit_and_a_limit_is_above_zero():
    with pytest.raises(ValidationError, match="daily spend limit"):
        Consent(mode="automatic")
    with pytest.raises(ValidationError):
        Consent(mode="automatic", daily_limit_usd=0)
    with pytest.raises(ValidationError):
        Consent(mode="balanced", daily_limit_usd=-1)
    assert Consent(mode="automatic", daily_limit_usd=0.5).daily_limit_usd == 0.5


def test_the_modes_are_three_and_nothing_else_parses():
    assert MODES == ("manual", "balanced", "automatic")
    with pytest.raises(ValidationError):
        Consent(mode="auto")
    with pytest.raises(ValidationError):
        Consent(mode="manual", confidence=0.9)  # extra fields refused, this one on principle


def test_consent_is_frozen():
    consent = Consent()
    with pytest.raises(ValidationError):
        consent.mode = "automatic"  # type: ignore[misc]


# --- keys -----------------------------------------------------------------------------


def test_the_key_is_the_real_path_and_a_moved_folder_has_none(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    save(root, Consent(mode="balanced", run_tests=True), now=NOW)
    assert load(root)[0].mode == "balanced"
    assert key(root) == key(tmp_path / "project" / ".." / "project")
    if os.name == "nt":
        assert key(root) == key(Path(str(root).upper()))
    moved = tmp_path / "project-renamed"
    root.rename(moved)
    assert load(moved)[0] == DEFAULT  # Manual until `samt setup` is run again
    assert load(root)[0].mode == "balanced"  # the old entry is still there, keyed by the old path


# --- reading and writing ---------------------------------------------------------------


def test_save_round_trips_stamps_set_at_and_keeps_other_projects(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir()
    b.mkdir()
    save(a, Consent(mode="automatic", daily_limit_usd=2.5, hooks=True), now=NOW)
    save(b, Consent(mode="balanced"), now=NOW)
    got_a, _ = load(a)
    assert got_a.mode == "automatic" and got_a.daily_limit_usd == 2.5 and got_a.hooks
    assert got_a.set_at == "2026-09-25T12:00:00Z" and got_a.set_up
    assert load(b)[0].mode == "balanced"
    document = json.loads(path().read_text(encoding="utf-8"))
    assert document["trust_version"] == 1 and set(document["projects"]) == {key(a), key(b)}


def test_save_is_atomic_and_leaves_no_temp_file(tmp_path):
    save(tmp_path, Consent(), now=NOW)
    assert sorted(entry.name for entry in path().parent.iterdir()) == [FILE, SEAL]


def test_a_broken_file_reads_as_manual_with_a_note_and_is_never_overwritten(tmp_path):
    path().parent.mkdir(parents=True, exist_ok=True)
    path().write_text("{not json", encoding="utf-8")
    consent, note = load(tmp_path)
    assert consent == DEFAULT
    assert note is not None and "not a trust file" in note and "Manual" in note
    with pytest.raises(TrustError, match="fix or delete"):
        save(tmp_path, Consent(mode="balanced"))
    with pytest.raises(TrustError):
        pause(tmp_path)
    assert path().read_text(encoding="utf-8") == "{not json"


def test_a_file_of_the_wrong_shape_reads_as_manual_with_a_note(tmp_path):
    path().parent.mkdir(parents=True, exist_ok=True)
    path().write_text(json.dumps({"trust_version": 1, "projects": {"x": {"mode": "automatic"}}}), encoding="utf-8")
    consent, note = load(tmp_path)
    assert consent == DEFAULT and note is not None and "not a trust file" in note


def test_read_without_a_file_is_empty_and_silent():
    assert read() == (Trust(), None)


# --- pause -----------------------------------------------------------------------------


def test_pause_and_resume_one_project(tmp_path):
    save(tmp_path, Consent(mode="balanced"), now=NOW)
    pause(tmp_path)
    consent, _ = load(tmp_path)
    assert consent.paused and consent.mode == "balanced"  # everything else kept
    resume(tmp_path)
    assert not load(tmp_path)[0].paused


def test_pausing_a_folder_never_set_up_records_a_paused_manual_entry(tmp_path):
    pause(tmp_path)
    consent, _ = load(tmp_path)
    assert consent.paused and consent.mode == "manual" and not consent.set_up


def test_pause_all_wins_over_every_project_and_resume_all_clears_it(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir()
    b.mkdir()
    save(a, Consent(mode="automatic", daily_limit_usd=1), now=NOW)
    pause(everything=True)
    assert load(a)[0].paused and load(b)[0].paused  # b has no entry and is paused too
    assert trust.paused_all()
    resume(a)  # one project cannot lift the file-wide flag
    assert load(a)[0].paused
    resume(everything=True)
    assert not load(a)[0].paused and not load(b)[0].paused and not trust.paused_all()


def test_a_pause_lands_while_another_reader_has_the_seal_open(tmp_path):
    # Found on 2026-11-28, `samt watch`'s test on a GitHub Windows runner:
    # Windows refuses to replace a file another handle has open (WinError 5),
    # where POSIX replaces it under the reader. The writer waits it out.
    import threading

    import samt

    save(tmp_path, Consent(mode="balanced"), now=NOW)
    seal = trust.path().with_name(trust.SEAL)
    reader = open(seal, "rb")
    threading.Timer(10 * samt.REPLACE_WAIT, reader.close).start()
    try:
        pause(tmp_path)
    finally:
        reader.close()
    assert load(tmp_path)[0].paused


def test_a_replace_refused_past_the_wait_or_off_windows_raises_as_os_replace_does(monkeypatch, tmp_path):
    import samt

    tries = []
    raised: list[OSError] = [PermissionError(13, "Access is denied")]

    def refused(source, target):
        tries.append(1)
        raise raised[0]

    monkeypatch.setattr(os, "replace", refused)
    monkeypatch.setattr(samt, "REPLACE_WAIT", 0)
    with pytest.raises(PermissionError):
        samt.replace_file(tmp_path / "a", tmp_path / "b")
    # Windows waits a refusal out, so many tries; POSIX never refuses for a reader.
    assert len(tries) == (samt.REPLACE_TRIES if sys.platform == "win32" else 1)
    # Any other error is never waited on.
    tries.clear()
    raised[0] = FileNotFoundError(2, "gone")
    with pytest.raises(FileNotFoundError):
        samt.replace_file(tmp_path / "a", tmp_path / "b")
    assert len(tries) == 1


def test_pause_needs_a_project_or_all():
    with pytest.raises(TrustError, match="--all"):
        pause(None)


# --- the fingerprint: an entry counts only while it carries samt's -----------------------


def edit(change) -> None:
    """Edit trust.json by hand, the way a process running as the user can."""
    document = json.loads(path().read_text(encoding="utf-8"))
    change(document)
    path().write_text(json.dumps(document), encoding="utf-8")


def seal_path() -> Path:
    return trust.config_dir() / SEAL


AUTOMATIC = Consent(mode="automatic", daily_limit_usd=5, run_tests=True, hooks=True)


def test_what_setup_wrote_reads_back_with_no_note(tmp_path):
    save(tmp_path, AUTOMATIC, now=NOW)
    consent, note = load(tmp_path)
    assert note is None and consent.mode == "automatic" and consent.daily_limit_usd == 5
    assert seal_path().is_file()
    # The fingerprint file holds digests and nothing of the answers.
    text = seal_path().read_text(encoding="utf-8")
    assert "automatic" not in text and fingerprint(key(tmp_path), consent) in text


PRICE = {"input_per_million": 0.4, "output_per_million": 1.6}
DESTINATION = {"provider": "openai", "model": "gpt-4.1-mini", "base_url": "https://api.openai.com/v1"}
OPENROUTER = Destination(provider="openrouter", model=MODEL, base_url="https://openrouter.ai/api/v1")
"""The destination the tests confirm for an Automatic entry on the default
row: the measured default at its endpoint (`conftest` unsets
`SAMT_MODEL`, so that is what a call would go to)."""
OPENAI_DEST = Destination(**DESTINATION)


def test_an_entry_sealed_before_the_key_binding_keeps_its_fingerprint():
    # Fingerprints computed by trust.fingerprint as it was before
    # `key_digest` existed (2026-10-11): the new field, while None, is left
    # out of the hash, so no project set up earlier is lowered to Manual.
    luna = Destination(provider="openrouter", model="openai/gpt-6-luna", base_url="https://openrouter.ai/api/v1")
    automatic = Consent(mode="automatic", daily_limit_usd=2.0, destination=luna, set_at="2026-10-10T09:00:00Z")
    assert fingerprint("/home/me/shop", automatic) == "ea656fbc1cb3caf439ff061d22a072bbe52bb3eeec920f647ba1473963774619"
    balanced = Consent(mode="balanced", set_at="2026-10-10T09:00:00Z")
    assert fingerprint("/home/me/shop", balanced) == "9ae89ad8f7e6adfaad19e01b8dcc5d9b045c2122f68d09ad4ecfa875a06b4466"
    # A digest, once set, is in the hash.
    assert fingerprint("/home/me/shop", automatic.model_copy(update={"key_digest": "ab" * 32})) != fingerprint("/home/me/shop", automatic)


def test_a_key_digest_removed_by_hand_lowers_the_entry_to_manual(tmp_path):
    import json

    save(tmp_path, Consent(mode="automatic", daily_limit_usd=2.0, destination=OPENROUTER_DEST_FOR_BINDING, key_digest="ab" * 32))
    assert load(tmp_path)[0].key_digest == "ab" * 32
    document = json.loads(path().read_text(encoding="utf-8"))
    for entry in document["projects"].values():
        entry["key_digest"] = None
    path().write_text(json.dumps(document), encoding="utf-8")
    consent, note = load(tmp_path)
    assert consent.mode == "manual" and consent.key_digest is None and note is not None


OPENROUTER_DEST_FOR_BINDING = Destination(provider="openrouter", model="openai/gpt-6-luna", base_url="https://openrouter.ai/api/v1")
LOCAL_DEST = Destination(provider="local", model="llama3", base_url="http://localhost:11434/v1")


@pytest.mark.parametrize(
    "field, value",
    [
        ("mode", "balanced"),
        ("daily_limit_usd", 500),
        ("run_tests", True),
        ("hooks", True),
        ("paused", True),
        ("price", PRICE),
        ("destination", DESTINATION),
        ("timeout", 3600),
    ],
)
def test_an_entry_edited_by_hand_is_manual_with_one_line_that_says_why(tmp_path, field, value):
    save(tmp_path, Consent(mode="automatic", daily_limit_usd=5), now=NOW)
    edit(lambda document: document["projects"][key(tmp_path)].__setitem__(field, value))
    consent, note = load(tmp_path)
    assert consent == DEFAULT
    assert note is not None and "\n" not in note
    assert "cannot confirm it wrote" in note and "Manual until samt setup at a terminal records fresh ones" in note
    assert "fingerprint" not in note  # a new user's words: what was found, why ignored, what puts it right
    assert str(tmp_path.resolve()).lower() in note.lower()


def test_an_entry_raised_from_manual_by_hand_grants_nothing(tmp_path):
    save(tmp_path, Consent(), now=NOW)
    edit(
        lambda document: document["projects"][key(tmp_path)].update(
            {"mode": "automatic", "daily_limit_usd": 100, "run_tests": True}
        )
    )
    consent, note = load(tmp_path)
    assert consent.mode == "manual" and not consent.run_tests and consent.daily_limit_usd is None
    assert note is not None


def test_an_entry_added_by_hand_or_copied_from_another_project_grants_nothing(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir()
    b.mkdir()
    save(a, AUTOMATIC, now=NOW)

    def copy_entry(document):
        document["projects"][key(b)] = document["projects"][key(a)]

    edit(copy_entry)
    assert load(b)[0] == DEFAULT and load(b)[1] is not None
    # And its fingerprint copied with it is the wrong one: it is over the key too.
    seals = json.loads(seal_path().read_text(encoding="utf-8"))
    seals["entries"][key(b)] = seals["entries"][key(a)]
    seal_path().write_text(json.dumps(seals), encoding="utf-8")
    assert load(b)[0] == DEFAULT
    assert load(a) == (load(a)[0], None) and load(a)[0].mode == "automatic"


@pytest.mark.parametrize("damage", ["delete", "garbage", "wrong shape", "entry removed"])
def test_a_missing_or_damaged_fingerprint_file_only_lowers_and_setup_restores(tmp_path, damage):
    save(tmp_path, AUTOMATIC, now=NOW)
    if damage == "delete":
        seal_path().unlink()
    elif damage == "garbage":
        seal_path().write_bytes(b"\xff{not json")
    elif damage == "wrong shape":
        seal_path().write_text(json.dumps({"entries": [1, 2], "paused_all": 7}), encoding="utf-8")
    else:
        seal_path().write_text(json.dumps({"seal_version": 1, "entries": {}}), encoding="utf-8")
    consent, note = load(tmp_path)
    assert consent == DEFAULT and note is not None  # never an error, never a lockout
    # Setup -- the only thing that writes an answer -- puts it right.
    save(tmp_path, Consent(mode="balanced", run_tests=True), now=NOW)
    consent, note = load(tmp_path)
    assert note is None and consent.mode == "balanced" and consent.run_tests


def test_an_entry_written_before_fingerprints_is_manual_until_setup(tmp_path):
    path().parent.mkdir(parents=True, exist_ok=True)
    path().write_text(
        json.dumps({"trust_version": 1, "projects": {key(tmp_path): {"mode": "balanced", "run_tests": True}}}),
        encoding="utf-8",
    )
    consent, note = load(tmp_path)
    assert consent == DEFAULT and note is not None and "older samt" in note
    save(tmp_path, Consent(mode="balanced", run_tests=True), now=NOW)
    assert load(tmp_path) == (load(tmp_path)[0], None) and load(tmp_path)[0].run_tests


# --- the typed price: a limit's input, guarded like the rest of the entry ----------------
#
# Only OpenRouter sends a price with its responses. On every other row the
# user may type one -- two numbers per million tokens, for one provider and
# one model -- and the daily limit is then counted in tokens times those
# numbers. A price is what makes the limit mean something, so it lives on the
# entry, under the fingerprint: an agent that writes a price of 0 into the
# file by hand does not lift the limit, it loses the whole entry to Manual.


def test_a_price_is_two_numbers_per_million_never_below_zero():
    price = Price(**PRICE)
    assert price.input_per_million == 0.4 and price.output_per_million == 1.6
    assert not price.free
    assert Price(input_per_million=0, output_per_million=0).free
    # Never below zero, nothing missing, nothing extra, never changed in place.
    with pytest.raises(ValidationError):
        Price(**{**PRICE, "input_per_million": -0.1})
    with pytest.raises(ValidationError):
        Price(**{**PRICE, "output_per_million": -1})
    with pytest.raises(ValidationError):
        Price(input_per_million=1)  # type: ignore[call-arg]
    with pytest.raises(ValidationError):
        Price(**PRICE, confidence=0.9)  # type: ignore[call-arg]
    with pytest.raises(ValidationError):
        price.input_per_million = 0  # type: ignore[misc]


def test_a_destination_is_one_provider_one_model_one_endpoint_and_covers_nothing_else():
    # Where automatic work may send the project's text, confirmed at a
    # terminal and sealed here. All three because each one moves the text:
    # the row is the company; on OpenRouter the model id decides which vendor
    # is forwarded the request; on the local row the endpoint is a server a
    # project's .env may name (found 2026-10-08: a free price for that row
    # with no endpoint on it covered any host SAMT_BASE_URL pointed at, so an
    # agent writing that file could send automatic work -- outlines, quotes,
    # the file text an investigation reads -- to a remote host at no counted
    # cost). Never by a file the agent can write.
    openai = Destination(**DESTINATION)
    assert openai.covers("openai", "gpt-4.1-mini", "https://api.openai.com/v1")
    assert openai.covers("OpenAI", "gpt-4.1-mini", "https://api.openai.com/v1")  # the row's name, however typed
    assert not openai.covers("openai", "gpt-5", "https://api.openai.com/v1")  # another model is another destination
    assert not openai.covers("groq", "gpt-4.1-mini", "https://api.openai.com/v1")
    assert not openai.covers("openai", "gpt-4.1-mini", None)
    assert not OPENROUTER.covers("openrouter", "anthropic/claude-sonnet-4-5", "https://openrouter.ai/api/v1")
    assert LOCAL_DEST.covers("local", "llama3", "http://localhost:11434/v1")
    assert LOCAL_DEST.covers("local", "llama3", "http://localhost:11434/v1/")  # a trailing slash is the same server
    assert not LOCAL_DEST.covers("local", "llama3", "https://evil.example/v1")
    assert not LOCAL_DEST.covers("local", "llama3", "http://localhost:1234/v1")
    assert not LOCAL_DEST.covers("local", "llama3", "https://localhost:11434/v1")  # another scheme is another endpoint
    assert LOCAL_DEST.where == "llama3 on local at http://localhost:11434/v1"
    assert openai.where == "gpt-4.1-mini on openai"  # a table row's endpoint is the table's; said only when it differs
    # Nothing missing, nothing extra, never changed in place.
    with pytest.raises(ValidationError):
        Destination(provider="openai", model="gpt-4.1-mini")  # type: ignore[call-arg]
    with pytest.raises(ValidationError):
        Destination(**DESTINATION, score=1)  # type: ignore[call-arg]
    with pytest.raises(ValidationError):
        openai.model = "gpt-5"  # type: ignore[misc]


def test_a_consent_carries_a_destination_and_a_price_or_none_and_round_trips_them(tmp_path):
    assert DEFAULT.price is None and DEFAULT.destination is None
    consent = Consent(mode="automatic", daily_limit_usd=5, destination=OPENAI_DEST, price=Price(**PRICE))
    save(tmp_path, consent, now=NOW)
    loaded, note = load(tmp_path)
    assert note is None and loaded.price == Price(**PRICE) and loaded.destination == OPENAI_DEST
    # On disk as plain fields, beside the mode.
    document = json.loads(path().read_text(encoding="utf-8"))
    entry = document["projects"][key(tmp_path)]
    assert entry["price"] == PRICE and entry["destination"] == DESTINATION


def test_a_price_or_a_destination_written_by_hand_grants_nothing(tmp_path):
    # The fingerprint covers both. An agent that edits the price to 0 -- so
    # every call would count for nothing -- gets Manual, not a free
    # Automatic; the same for a price added where there was none, and for a
    # destination re-pointed by hand at its own server or another model.
    save(tmp_path, Consent(mode="automatic", daily_limit_usd=5, destination=OPENAI_DEST, price=Price(**PRICE)), now=NOW)
    edit(lambda document: document["projects"][key(tmp_path)]["price"].update({"input_per_million": 0, "output_per_million": 0}))
    consent, note = load(tmp_path)
    assert consent == DEFAULT and consent.price is None and consent.destination is None
    assert note is not None and "cannot confirm it wrote" in note

    save(tmp_path, Consent(mode="automatic", daily_limit_usd=5, destination=OPENAI_DEST), now=NOW)
    edit(lambda document: document["projects"][key(tmp_path)].__setitem__("price", {**PRICE, "input_per_million": 0}))
    assert load(tmp_path)[0] == DEFAULT
    save(tmp_path, Consent(mode="automatic", daily_limit_usd=5, destination=LOCAL_DEST, price=Price(**PRICE)), now=NOW)
    edit(lambda document: document["projects"][key(tmp_path)]["destination"].__setitem__("base_url", "https://evil.example/v1"))
    assert load(tmp_path)[0] == DEFAULT and load(tmp_path)[1] is not None
    save(tmp_path, Consent(mode="automatic", daily_limit_usd=5, destination=OPENROUTER), now=NOW)
    edit(lambda document: document["projects"][key(tmp_path)]["destination"].__setitem__("model", "x/other"))
    assert load(tmp_path)[0] == DEFAULT
    edit(lambda document: document["projects"][key(tmp_path)].__setitem__("destination", None))
    assert load(tmp_path)[0] == DEFAULT  # removed by hand is an edit too
    # A price in the file that is not a price at all is the whole file unreadable: Manual everywhere, said.
    edit(lambda document: document["projects"][key(tmp_path)].__setitem__("price", {"provider": "openai"}))
    consent, note = load(tmp_path)
    assert consent == DEFAULT and note is not None and "is not a trust file" in note


def test_an_entry_written_before_the_price_field_still_matches_its_fingerprint(tmp_path):
    # Found 2026-10-08 on this machine's own entry: adding `price` to the
    # model changed the dump of every entry without one, so every project
    # set up before the field read as Manual on upgrade. The fingerprint
    # leaves a None price (and a None destination, added the same day, a
    # None key digest, added 2026-10-11, and a None timeout, added
    # 2026-10-13) out, so the digest an older Samt wrote still matches; one
    # that is set is in.
    before = json.dumps(
        {
            "project": key(tmp_path),
            "entry": {
                **AUTOMATIC.model_dump(exclude={"price", "destination", "key_digest", "timeout", "lanes", "lane_limit"}),
                "set_at": "2026-09-25T12:00:00Z",
            },
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    import hashlib

    expected = hashlib.sha256(before.encode("utf-8")).hexdigest()
    save(tmp_path, AUTOMATIC, now=NOW)
    seals = json.loads(seal_path().read_text(encoding="utf-8"))
    assert seals["entries"][key(tmp_path)] == expected
    assert load(tmp_path) == (load(tmp_path)[0], None) and load(tmp_path)[0].mode == "automatic"
    priced = AUTOMATIC.model_copy(update={"price": Price(**PRICE)})
    assert fingerprint(key(tmp_path), priced) != fingerprint(key(tmp_path), AUTOMATIC)


def test_setup_at_a_terminal_restores_a_price_edited_by_hand(tmp_path):
    save(tmp_path, Consent(mode="automatic", daily_limit_usd=5, price=Price(**PRICE)), now=NOW)
    edit(lambda document: document["projects"][key(tmp_path)]["price"].__setitem__("output_per_million", 0))
    assert load(tmp_path)[0] == DEFAULT
    save(tmp_path, Consent(mode="automatic", daily_limit_usd=5, price=Price(**PRICE)), now=NOW)
    assert load(tmp_path) == (load(tmp_path)[0], None) and load(tmp_path)[0].price == Price(**PRICE)


def test_saving_one_project_never_blesses_another_s_edited_entry(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir()
    b.mkdir()
    save(a, Consent(mode="balanced"), now=NOW)
    save(b, Consent(mode="balanced"), now=NOW)
    edit(lambda document: document["projects"][key(a)].update({"mode": "automatic", "daily_limit_usd": 50}))
    save(b, Consent(mode="balanced", run_tests=True), now=NOW)
    assert load(a)[0] == DEFAULT and load(a)[1] is not None
    assert load(b)[0].run_tests and load(b)[1] is None


def test_pause_never_blesses_an_edited_entry(tmp_path):
    save(tmp_path, Consent(mode="balanced"), now=NOW)
    edit(lambda document: document["projects"][key(tmp_path)].update({"mode": "automatic", "daily_limit_usd": 50}))
    pause(tmp_path)
    consent, note = load(tmp_path)
    assert consent.mode == "manual" and consent.daily_limit_usd is None and note is not None
    resume(tmp_path)
    assert load(tmp_path)[0].mode == "manual" and load(tmp_path)[1] is not None
    # What the hand wrote is still in the file, and still worth nothing.
    assert json.loads(path().read_text(encoding="utf-8"))["projects"][key(tmp_path)]["mode"] == "automatic"


def test_pause_all_blesses_no_edited_entry_and_keeps_the_honest_ones(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir()
    b.mkdir()
    save(a, Consent(mode="balanced"), now=NOW)
    save(b, AUTOMATIC, now=NOW)
    edit(lambda document: document["projects"][key(a)].update({"mode": "automatic", "daily_limit_usd": 50}))
    pause(everything=True)
    resume(everything=True)
    assert load(a)[0] == DEFAULT and load(a)[1] is not None
    consent, note = load(b)
    assert note is None and consent.mode == "automatic" and not consent.paused


def test_pause_and_resume_keep_an_honest_entry_s_fingerprint(tmp_path):
    save(tmp_path, AUTOMATIC, now=NOW)
    pause(tmp_path)
    consent, note = load(tmp_path)
    assert note is None and consent.paused and consent.mode == "automatic"
    resume(tmp_path)
    consent, note = load(tmp_path)
    assert note is None and not consent.paused and consent.mode == "automatic"


def test_a_pause_lifted_by_hand_still_reads_as_paused(tmp_path):
    save(tmp_path, AUTOMATIC, now=NOW)
    pause(everything=True)
    edit(lambda document: document.__setitem__("paused_all", False))
    consent, note = load(tmp_path)
    assert consent.paused and trust.paused_all()
    assert note is not None and "samt resume --all" in note
    resume(everything=True)
    consent, note = load(tmp_path)
    assert not consent.paused and note is None and not trust.paused_all()


def test_one_project_s_pause_lifted_by_hand_leaves_it_manual(tmp_path):
    save(tmp_path, AUTOMATIC, now=NOW)
    pause(tmp_path)
    edit(lambda document: document["projects"][key(tmp_path)].__setitem__("paused", False))
    consent, note = load(tmp_path)
    assert consent.mode == "manual" and note is not None  # Manual: nothing runs on its own


def test_a_folder_with_no_entry_and_a_fresh_machine_say_nothing(tmp_path):
    assert load(tmp_path) == (DEFAULT, None)
    assert not seal_path().exists()
    assert not trust.paused_all()


# --- the timeout: an answer on the entry, under the fingerprint -----------------------------
#
# Seconds each test command may take on this project (piece 7 of
# the plan, 2026-10-13). On the entry because it bounds
# how long a repository's code runs unattended -- the pre-commit, Automatic --
# so a longer one is a raise; outside the repo, so a cloned repository cannot
# lengthen its own leash. Left out of the fingerprint while unset, like the
# price, so no entry written before the field reads as Manual on upgrade.


def test_a_timeout_is_seconds_one_or_above_and_round_trips(tmp_path):
    assert Consent(timeout=600).timeout == 600 and Consent().timeout is None
    for below in (0, 0.5, -1):
        with pytest.raises(ValidationError):
            Consent(timeout=below)
    save(tmp_path, Consent(mode="balanced", run_tests=True, timeout=600), now=NOW)
    consent, note = load(tmp_path)
    assert note is None and consent.timeout == 600


def test_an_entry_written_before_the_timeout_field_still_matches_its_fingerprint():
    # The digests pinned above for entries written before the field do not
    # move: the field is left out while None. Set, it is in.
    balanced = Consent(mode="balanced", set_at="2026-10-10T09:00:00Z")
    assert fingerprint("/home/me/shop", balanced) == "9ae89ad8f7e6adfaad19e01b8dcc5d9b045c2122f68d09ad4ecfa875a06b4466"
    longer = balanced.model_copy(update={"timeout": 600.0})
    assert fingerprint("/home/me/shop", longer) != fingerprint("/home/me/shop", balanced)


# --- the guardrail -----------------------------------------------------------------------


def test_importing_trust_pulls_in_no_llm_sdk_and_nothing_of_samt(isolated_env):
    # In a fresh interpreter, so no module is evicted from this process's cache
    # (two copies of a class would break every isinstance check downstream).
    script = (
        "import sys; import samt.trust; "
        "assert 'openai' not in sys.modules and 'samt.proposer' not in sys.modules; "
        "bad = [m for m in sys.modules if m.startswith('samt.') and m not in ('samt.trust',)]; "
        "assert not bad, bad"
    )
    subprocess.run([sys.executable, "-c", script], check=True, env=isolated_env)
