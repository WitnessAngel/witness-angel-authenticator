"""GUI-free session model of the guardian-first UX (tasks 1.1-1.5): preferences, local state, detection,
remote check with cache, throttle and local update after a decision."""
import json
import shutil
from datetime import datetime, timedelta, timezone

import pytest
from jsonrpc_requests import TransportError
from wacryptolib.exceptions import KeystoreDoesNotExist
from wacryptolib.keystore import load_keystore_metadata
from wacryptolib.utilities import load_from_json_bytes, dump_to_json_bytes

from conftest import FIXTURES, FakeGateway, load_fixture
from waflet_components import authenticator_session as session_module
from waflet_components.authenticator_session import (
    LocalState, RemoteState, map_local_state, detect_current_authenticator, run_remote_check, should_auto_check,
    cache_key, AuthenticatorSession, apply_request_decision, update_cache_after_decision, validate_owner,
    validate_passphrase_step, probe_location, history_requests,
)
from waflet_components.authenticator_services import compute_authenticator_status
from waflet_components.config import AppConfig
from waflet_components.storage import compute_storage_roots, bootstrap_storage

FIXTURE_UID = "104e5e09-ee47-4f4c-0cf4-df6c409f2462"
NOW = datetime(2026, 11, 19, 12, 0, tzinfo=timezone.utc)


def lookups(gateway):
    return [c[0] for c in gateway.calls]


@pytest.fixture
def roots(tmp_path):
    roots = compute_storage_roots("desktop", tmp_path / "home")
    bootstrap_storage(roots)
    return roots


def put_fixture(target):
    shutil.copytree(FIXTURES / "authenticator.keystore", target)
    return target


def usb_device(mountpoint, label="KEY"):
    authenticator_dir = mountpoint / ".authenticator"
    mountpoint.mkdir(parents=True, exist_ok=True)
    return dict(device_type="USBSTOR", partition_label=label, partition_mountpoint=str(mountpoint),
                filesystem_size=8 * 1024 ** 3, filesystem_format="vfat", authenticator_dir=authenticator_dir)


def published_gateway(authenticator_dir, requests=None):
    gateway = FakeGateway(secret=load_keystore_metadata(authenticator_dir)["keystore_secret"], requests=requests)
    from waflet_components.authenticator_services import publish_authenticator
    publish_authenticator(authenticator_dir, gateway)
    gateway.calls.clear()
    return gateway


# ------------------------------------------------------------------ 1.1 preferences

def test_preferences_round_trip_and_no_secret(stub_app, authenticator_dir):
    app = stub_app
    assert (app.current_location, app.current_keystore_uid, app.language) == ("", "", "")
    assert app.auto_status_check is True and app.status_cache == {} and app.last_backup == {}
    app.current_location, app.current_keystore_uid, app.language = "usb", FIXTURE_UID, "fr"
    app.auto_status_check = False
    app.status_cache = {cache_key("https://gw/", FIXTURE_UID): dict(published_synced=True, pending_count=2,
                                                                    checked_at=NOW.isoformat())}
    app.last_backup = {FIXTURE_UID: NOW.isoformat()}
    defaults = app.config_defaults_path
    reloaded = AppConfig(app.config.path, defaults)
    assert reloaded.get("authenticator", "current_location") == "usb"
    assert reloaded.get("authenticator", "current_keystore_uid") == FIXTURE_UID
    assert reloaded.get("app", "language") == "fr" and reloaded.get("network", "auto_status_check") == "0"
    assert json.loads(reloaded.get("network", "status_cache"))["https://gw/|" + FIXTURE_UID]["pending_count"] == 2
    assert json.loads(reloaded.get("authenticator", "last_backup")) == {FIXTURE_UID: NOW.isoformat()}

    # Making an authenticator current persists its type and uid, never its secret, hint or passphrase
    location = probe_location(dict(location_type="CUSTOM_FOLDER", authenticator_dir=authenticator_dir,
                                   custom_folder=str(authenticator_dir.parent)))
    app.remember_location(location)
    text = app.config.path.read_text(encoding="utf8")
    metadata = load_keystore_metadata(authenticator_dir)
    assert "current_location = custom" in text and FIXTURE_UID in text
    assert metadata["keystore_secret"] not in text and metadata["keystore_passphrase_hint"] not in text
    app.config.set("network", "status_cache", "{broken")
    assert app.status_cache == {}  # A cache: invalid content is dropped


# ------------------------------------------------------------------ 1.2 local state

def test_map_local_state(tmp_path, authenticator_dir, edge_cases_dir):
    assert map_local_state(compute_authenticator_status(authenticator_dir)) == LocalState.READY
    assert map_local_state(compute_authenticator_status(edge_cases_dir)) == LocalState.KEYS_INCOMPLETE
    assert map_local_state(compute_authenticator_status(tmp_path / "empty")) == LocalState.NONE
    assert map_local_state(compute_authenticator_status(tmp_path / "gone" / "x")) == LocalState.UNAVAILABLE
    assert map_local_state(compute_authenticator_status(None)) == LocalState.UNAVAILABLE
    metadata_file = authenticator_dir / "keystore_metadata.json"
    original = metadata_file.read_bytes()
    metadata = load_from_json_bytes(original)
    del metadata["keystore_secret"]
    metadata_file.write_bytes(dump_to_json_bytes(metadata))
    assert map_local_state(compute_authenticator_status(authenticator_dir)) == LocalState.READY_NO_SECRET
    metadata_file.write_text("{not json")
    assert map_local_state(compute_authenticator_status(authenticator_dir)) == LocalState.CORRUPTED
    metadata_file.write_bytes(original)
    for pem in authenticator_dir.glob("*_public_key.pem"):  # Zero keypairs
        pem.unlink()
    assert map_local_state(compute_authenticator_status(authenticator_dir)) == LocalState.KEYS_INCOMPLETE


# ------------------------------------------------------------------ 1.3 startup detection

def test_detect_single_internal_on_first_launch(roots):
    put_fixture(roots.internal_authenticator_dir)
    result = detect_current_authenticator(roots, "", "", "", authdevices=[])
    assert result.outcome == "selected" and result.location["kind"] == "user_profile"


def test_detect_several(roots, tmp_path):
    put_fixture(roots.internal_authenticator_dir)
    device = usb_device(tmp_path / "E")
    put_fixture(device["authenticator_dir"])
    result = detect_current_authenticator(roots, "", "", "", authdevices=[device])
    assert result.outcome == "several"
    assert [c["kind"] for c in result.candidates if c["local_state"] == LocalState.READY] == ["user_profile", "usb"]


def test_detect_nothing_and_only_corrupted(roots, tmp_path):
    assert detect_current_authenticator(roots, "", "", "", authdevices=[]).outcome == "none"
    put_fixture(roots.internal_authenticator_dir)
    (roots.internal_authenticator_dir / "keystore_metadata.json").write_text("{not json")
    result = detect_current_authenticator(roots, "", "", "", authdevices=[])
    assert result.outcome == "corrupted" and result.location["local_state"] == LocalState.CORRUPTED


def test_detect_remembered_custom_folder_survives_restart(roots, tmp_path):
    put_fixture(roots.internal_authenticator_dir)
    custom = tmp_path / "custom"
    put_fixture(custom / "authenticator.keystore")
    result = detect_current_authenticator(roots, "custom", FIXTURE_UID, str(custom), authdevices=[])
    assert result.outcome == "selected" and result.location["kind"] == "custom" and not result.other_uid_found


def test_detect_usb_unplugged_and_other_mountpoint(roots, tmp_path):
    put_fixture(roots.internal_authenticator_dir)
    result = detect_current_authenticator(roots, "usb", FIXTURE_UID, "", authdevices=[])
    assert result.outcome == "unavailable" and result.location["status"]["reason"] == "usb_missing"  # Not replaced
    device = usb_device(tmp_path / "F")  # Same key, other drive letter
    put_fixture(device["authenticator_dir"])
    empty_device = usb_device(tmp_path / "E")
    result = detect_current_authenticator(roots, "usb", FIXTURE_UID, "", authdevices=[empty_device, device])
    assert result.outcome == "selected" and result.location["authdevice"] is device


def test_detect_other_uid_at_remembered_location(roots):
    put_fixture(roots.internal_authenticator_dir)
    result = detect_current_authenticator(roots, "user_profile", "00000000-0000-0000-0000-000000000000", "",
                                          authdevices=[])
    assert result.outcome == "selected" and result.other_uid_found


def test_detect_remembered_corrupted_or_vanished(roots, tmp_path):
    custom = tmp_path / "custom"
    put_fixture(custom / "authenticator.keystore")
    (custom / "authenticator.keystore" / "keystore_metadata.json").write_text("{not json")
    assert detect_current_authenticator(roots, "custom", FIXTURE_UID, str(custom), []).outcome == "corrupted"
    result = detect_current_authenticator(roots, "custom", FIXTURE_UID, str(tmp_path / "gone"), [])
    assert result.outcome == "unavailable" and result.location["status"]["reason"] == "folder_missing"
    # A remembered internal location that became empty falls back to the probe
    put_fixture(roots.internal_authenticator_dir)
    shutil.rmtree(custom)
    assert detect_current_authenticator(roots, "custom", FIXTURE_UID, "", []).outcome == "unavailable"
    assert detect_current_authenticator(roots, "user_profile", FIXTURE_UID, "", []).outcome == "selected"


# ------------------------------------------------------------------ 1.4 remote check and cache

def test_remote_check_not_published_then_published(authenticator_dir, fake_gateway):
    result = run_remote_check(authenticator_dir, fake_gateway, now=NOW)
    assert result.remote_state == RemoteState.NOT_PUBLISHED and result.pending_count == 0
    assert lookups(fake_gateway) == ["get_public_authenticator"]  # No listing when not published
    assert result.cache_entry == dict(published_synced=False, pending_count=0, checked_at=NOW.isoformat())

    gateway = published_gateway(authenticator_dir)
    result = run_remote_check(authenticator_dir, gateway, now=NOW)
    assert result.remote_state == RemoteState.PUBLISHED and result.pending_count == 2
    assert lookups(gateway) == ["get_public_authenticator", "list_authenticator_revelation_requests"]
    assert result.cache_entry["published_synced"] is True and result.cache_entry["pending_count"] == 2
    assert [len(result.grouped_requests[s]) for s in ("PENDING", "ACCEPTED", "REJECTED")] == [2, 0, 1]


def test_remote_check_uses_cache_and_manual_bypasses_it(authenticator_dir):
    gateway = published_gateway(authenticator_dir)
    entry = dict(published_synced=True, pending_count=1, checked_at=NOW.isoformat())
    result = run_remote_check(authenticator_dir, gateway, cache_entry=entry, now=NOW)
    assert lookups(gateway) == ["list_authenticator_revelation_requests"]  # Publication lookup skipped
    assert result.remote_state == RemoteState.PUBLISHED and result.pending_count == 2
    gateway.calls.clear()
    run_remote_check(authenticator_dir, gateway, cache_entry=entry, manual=True, now=NOW)
    assert lookups(gateway) == ["get_public_authenticator", "list_authenticator_revelation_requests"]


def test_remote_check_stale_cache_and_url_change(authenticator_dir, fake_gateway):
    entry = dict(published_synced=True, pending_count=1, checked_at=NOW.isoformat())

    def listing_fails(**kwargs):
        fake_gateway.calls.append(("list_authenticator_revelation_requests", {}))
        raise KeystoreDoesNotExist("gateway was reset")
    fake_gateway.list_authenticator_revelation_requests = listing_fails
    result = run_remote_check(authenticator_dir, fake_gateway, cache_entry=entry, now=NOW)
    assert lookups(fake_gateway) == ["list_authenticator_revelation_requests", "get_public_authenticator"]
    assert result.remote_state == RemoteState.NOT_PUBLISHED and result.cache_entry["published_synced"] is False
    # A new gateway URL has no cache entry: full check
    assert cache_key("https://a/", FIXTURE_UID) != cache_key("https://b/", FIXTURE_UID)
    gateway = published_gateway(authenticator_dir)
    run_remote_check(authenticator_dir, gateway, cache_entry=None, now=NOW)
    assert lookups(gateway)[0] == "get_public_authenticator"


def test_remote_states_offline_foreign_out_of_sync_no_secret(authenticator_dir):
    secret = load_keystore_metadata(authenticator_dir)["keystore_secret"]

    class Unreachable(FakeGateway):
        def get_public_authenticator(self, **kwargs):
            raise TransportError("down")
        list_authenticator_revelation_requests = get_public_authenticator

    entry = dict(published_synced=True, pending_count=3, checked_at=NOW.isoformat())
    result = run_remote_check(authenticator_dir, Unreachable(secret), cache_entry=entry, now=NOW)
    assert result.remote_state == RemoteState.OFFLINE and result.last_known_state == RemoteState.PUBLISHED
    assert result.keep_cache and result.pending_count == 3
    result = run_remote_check(authenticator_dir, Unreachable(secret), now=NOW, previous_state=RemoteState.NOT_PUBLISHED)
    assert result.last_known_state == RemoteState.NOT_PUBLISHED

    published = load_fixture("get_public_authenticator.response.json")["result"]
    foreign = FakeGateway(secret="another secret", published=published)
    assert run_remote_check(authenticator_dir, foreign, now=NOW).remote_state == RemoteState.FOREIGN_SECRET

    published["public_keys"] = published["public_keys"][:2]
    result = run_remote_check(authenticator_dir, FakeGateway(secret=secret, published=published), now=NOW)
    assert result.remote_state == RemoteState.OUT_OF_SYNC and len(result.missing_keys) == 1
    assert result.cache_entry["published_synced"] is False

    metadata_file = authenticator_dir / "keystore_metadata.json"
    metadata = load_from_json_bytes(metadata_file.read_bytes())
    del metadata["keystore_secret"]
    metadata_file.write_bytes(dump_to_json_bytes(metadata))
    gateway = FakeGateway(secret=secret)
    assert run_remote_check(authenticator_dir, gateway, now=NOW).remote_state == RemoteState.NO_SECRET
    assert gateway.calls == []


# ------------------------------------------------------------------ 1.5 throttle and local update

def test_should_auto_check_with_injected_clock():
    last = NOW
    assert should_auto_check(None, NOW, "launch", True)
    assert should_auto_check(last, NOW + timedelta(minutes=2), "switch", True)
    assert should_auto_check(last, NOW, "url_change", True)
    assert not should_auto_check(last, NOW + timedelta(minutes=2), "resume", True)
    assert should_auto_check(last, NOW + timedelta(minutes=10), "resume", True)
    assert should_auto_check(None, NOW, "resume", True)
    assert not should_auto_check(None, NOW, "launch", False)
    assert not should_auto_check(last, NOW + timedelta(hours=1), "resume", False)
    assert should_auto_check(last, NOW, "manual", False)


def test_local_update_after_decision():
    requests = load_fixture("list_authenticator_revelation_requests.response.json")["result"]
    grouped = {"PENDING": [r for r in requests if r["revelation_request_status"] == "PENDING"],
               "ACCEPTED": [], "REJECTED": [r for r in requests if r["revelation_request_status"] == "REJECTED"]}
    session = AuthenticatorSession()
    session.grouped_requests, session.pending_count = grouped, 2
    uid = grouped["PENDING"][0]["revelation_request_uid"]
    assert session.apply_decision(uid, "ACCEPTED") == 1
    assert session.grouped_requests["ACCEPTED"][0]["revelation_request_uid"] == uid
    assert session.grouped_requests["ACCEPTED"][0]["revelation_request_status"] == "ACCEPTED"
    assert len(grouped["PENDING"]) == 2  # The original lists are not mutated
    assert len(history_requests(session.grouped_requests)) == 2
    key = cache_key("https://gw/", FIXTURE_UID)
    cache = {key: dict(published_synced=True, pending_count=2, checked_at=NOW.isoformat())}
    assert update_cache_after_decision(cache, key, 1)[key]["pending_count"] == 1
    assert apply_request_decision(None, "x", "REJECTED") == {"PENDING": [], "ACCEPTED": [], "REJECTED": []}


def test_session_offline_keeps_last_known_state(authenticator_dir):
    session = AuthenticatorSession()
    session.set_location(probe_location(dict(location_type="USER_PROFILE", authenticator_dir=authenticator_dir)))
    session.remote_state = RemoteState.PUBLISHED
    session.start_check()
    assert session.remote_state == RemoteState.CHECKING and session.effective_state == RemoteState.PUBLISHED
    session.apply_remote_result(session_module.RemoteCheckResult(RemoteState.OFFLINE, keep_cache=True, checked_at=NOW))
    assert session.effective_state == RemoteState.PUBLISHED and session.is_published


# ------------------------------------------------------------------ wizard validation (used by 3.3)

def test_wizard_validation_rules():
    good = "correct horse battery staple"
    assert validate_owner("  ") and validate_owner("a" * 101) and validate_owner(" Alice ") is None
    assert validate_passphrase_step(good, good, "my usual sentence") == {}
    assert validate_passphrase_step("x" * 12, "x" * 12, "h")["passphrase"] == "Passphrase must be at least 20 characters long."
    assert validate_passphrase_step("¤" + "x" * 10, "¤" + "x" * 10, "h")["passphrase"]  # OI-10: no back door
    assert validate_passphrase_step("x" * 101, "x" * 101, "h")["passphrase"] == "100 characters maximum"
    assert validate_passphrase_step(good, good + "!", "h") == {"confirmation": "The passphrases do not match"}
    assert validate_passphrase_step(good, good, "hint: " + good.upper()) == {
        "hint": "The hint must not contain the passphrase"}
    fullwidth = "ｃｏｒｒｅｃｔ horse battery staple"  # NFKC-equivalent to `good`
    assert validate_passphrase_step(good, good, fullwidth)["hint"] == "The hint must not contain the passphrase"
    assert validate_passphrase_step(good, good, "")["hint"] == "Please enter a passphrase hint"
    assert validate_passphrase_step(good, good, "h" * 101)["hint"] == "100 characters maximum"
