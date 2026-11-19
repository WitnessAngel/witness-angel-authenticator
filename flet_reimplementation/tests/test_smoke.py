"""Guardian-first screens against a stub page (no Flet session): every task of groups 2-7 of the
`guardian-first-ux` change has its verification here (see openspec/changes/guardian-first-ux/tasks.md)."""
import dataclasses
import enum
import importlib
import pkgutil
import re
import shutil
import threading
import time
from datetime import timedelta
from types import SimpleNamespace

import flet as ft
import pytest
from jsonrpc_requests import TransportError
from wacryptolib.exceptions import KeystoreDoesNotExist, AuthenticationError
from wacryptolib.keystore import load_keystore_metadata
from wacryptolib.utilities import load_from_json_bytes, dump_to_json_bytes

from conftest import FIXTURES, PASSPHRASES, FakeGateway, flush, settle, load_fixture
import waflet_authenticator
import waflet_components
from waflet_components import authenticator_services as services
from waflet_components.authenticator_session import RemoteState, LocalState
from waflet_components.formatting import shorten_uid
from waflet_components.i18n import tr

FIXTURE_UID = "104e5e09-ee47-4f4c-0cf4-df6c409f2462"
FIXTURE_OWNER = "Jane Doe éè"
FIXTURE_SUMMARY = "%s — ID %s" % (FIXTURE_OWNER, shorten_uid(FIXTURE_UID))
GOOD_PASSPHRASE = "correct horse battery staple"


# ------------------------------------------------------------------ helpers

def walk(control, seen=None):
    """Every control reachable from `control` (dataclass fields, lists included)."""
    seen = set() if seen is None else seen
    if control is None or id(control) in seen:
        return
    seen.add(id(control))
    yield control
    for field in dataclasses.fields(control):
        value = getattr(control, field.name, None)
        for item in value if isinstance(value, list) else [value]:
            if isinstance(item, ft.BaseControl):
                yield from walk(item, seen)


def texts(control):
    found = []
    for item in walk(control):
        for field in dataclasses.fields(item):
            value = getattr(item, field.name, None)
            for v in value if isinstance(value, list) else [value]:
                if isinstance(v, str) and not isinstance(v, enum.Enum) and not field.name.startswith("_") and                         field.name not in ("route", "key", "font_family", "url", "tooltip"):
                    found.append(v)
    return found


def view_texts(app):
    return texts(app.page.views[-1])


def dialog_texts(app):
    return texts(app.current_dialog) if app.current_dialog is not None else []


def snack_texts(app):
    return [t for d in app.page.dialogs if isinstance(d, ft.SnackBar) for t in texts(d)]


def find_button(root, label):
    for control in walk(root):
        if getattr(control, "on_click", None) and getattr(control, "content", None) == label:
            return control
    raise AssertionError("No button %r in %s" % (label, texts(root)))


def click(control):
    """Tap `control`, or its first tappable descendant (a Card wrapping a ListTile)."""
    target = next(c for c in walk(control) if getattr(c, "on_click", None))
    target.on_click(SimpleNamespace(control=target))


def click_label(root, label):
    click(find_button(root, label))


def change(field, value):
    field.value = value
    field.on_change(SimpleNamespace(control=field))


def gateway_calls(gateway):
    return [c[0] for c in gateway.calls]


def fixture_secret():
    return load_keystore_metadata(FIXTURES / "authenticator.keystore")["keystore_secret"]


@pytest.fixture
def gateway(stub_app, monkeypatch):
    gateway = FakeGateway(secret=fixture_secret())
    monkeypatch.setattr(type(stub_app), "get_gateway_proxy", lambda self, url=None: gateway)
    return gateway


@pytest.fixture
def clipboard(monkeypatch):
    class FakeClipboard:
        value = None

        async def set(self, text):
            FakeClipboard.value = text
    monkeypatch.setattr(ft, "Clipboard", FakeClipboard)
    return FakeClipboard


def start_with_fixture(app, gateway=None, published=False, target=None):
    """Place the fixture authenticator in the user profile (or `target`) and re-run startup detection."""
    settle(app)
    target = target or app.storage_roots.internal_authenticator_dir
    shutil.copytree(FIXTURES / "authenticator.keystore", target)
    if published:
        services.publish_authenticator(target, gateway)
    if gateway is not None:
        gateway.calls.clear()
    app.restart_detection()
    settle(app)
    return target


def usb_device(mountpoint, label="KEY"):
    mountpoint.mkdir(parents=True, exist_ok=True)
    return dict(device_type="USBSTOR", partition_label=label, partition_mountpoint=str(mountpoint),
                filesystem_size=8 * 1024 ** 3, filesystem_format="vfat",
                authenticator_dir=mountpoint / ".authenticator")


# ------------------------------------------------------------------ 7.4 imports

def test_import_every_module():
    names = []
    for package in (waflet_components, waflet_authenticator):
        for info in pkgutil.walk_packages(package.__path__, package.__name__ + "."):
            if not info.name.endswith("__main__"):  # Would start the app
                importlib.import_module(info.name)
                names.append(info.name)
    screens = sorted(n.rsplit(".", 1)[-1] for n in names if ".screens." in n)
    assert screens == ["common", "danger_zone", "dashboard", "help", "inbox", "request_detail", "settings", "sheets",
                       "shell", "splash", "switch_sheet", "technical_details", "wizard"]


# ------------------------------------------------------------------ 2.1 - 2.3 app plumbing

def test_quiet_task_and_unexpected_error_details(stub_app):
    app = stub_app
    settle(app)
    started, release, seen = threading.Event(), threading.Event(), []

    def task():
        started.set()
        release.wait(5)
        return 42
    app.run_quiet(task, seen.append)
    started.wait(5)
    assert app._spinner.visible is False and not app.busy  # No blocking overlay for quiet work
    release.set()
    settle(app)
    assert seen == [42] and app._spinner.visible is False

    def failing():
        raise ValueError("boom")
    app.run_quiet(failing)
    settle(app)
    snack = app.page.dialogs[-1]
    assert isinstance(snack, ft.SnackBar) and snack.action == "Details"
    assert "Something went wrong. Please try again." in texts(snack)
    snack.on_action(None)
    details = "\n".join(dialog_texts(app))
    assert "ValueError: boom" in details and app.log_file in details
    app.run_in_background(lambda: None)
    assert app._spinner.visible  # The blocking variant still shows it
    settle(app)
    assert not app._spinner.visible


@pytest.mark.parametrize("width, kind", [(420, ft.BottomSheet), (1200, ft.AlertDialog)])
def test_show_sheet_at_both_widths(stub_app, width, kind):
    app = stub_app
    settle(app)
    app.page.width = width
    closed = []
    sheet = app.show_sheet("Title", ft.Text("Body"), actions=[ft.TextButton("Ok")], on_close=lambda: closed.append(1))
    assert isinstance(sheet, kind) and app.current_dialog is sheet and sheet.open
    assert "Title" in texts(sheet) and "Body" in texts(sheet)
    assert app.handle_back() is True  # Escape / Back closes the sheet first
    assert app.current_dialog is None and not sheet.open and closed == [1]


def test_theme_and_persisted_language_wins(stub_app):
    from waflet_authenticator.app import WaAuthenticatorApp
    from conftest import StubPage
    assert stub_app.page.theme.use_material3 and stub_app.page.theme_mode == ft.ThemeMode.SYSTEM
    assert tr.lang == "en"  # LANG=en, nothing persisted
    stub_app.switch_language("fr")
    assert stub_app.language == "fr"
    tr.lang = "en"
    other = WaAuthenticatorApp(StubPage(), storage_roots=stub_app.storage_roots)  # Same config file, LANG still en
    other.setup()
    try:
        assert tr.lang == "fr"
    finally:
        flush(other)
        other._executor.shutdown(wait=True)


# ------------------------------------------------------------------ 2.4 - 2.6 splash, shell, triggers

def test_splash_outcomes(stub_app, gateway, tmp_path):
    app = stub_app
    assert app.stack[0] in ("splash", "wizard")
    settle(app)
    assert app.stack == ["wizard"] and app.screens["wizard"].step == "welcome"  # Nothing found

    start_with_fixture(app, gateway)
    assert app.stack == ["shell"] and app.session.is_usable  # Exactly one: used without asking
    assert app.current_location == "user_profile" and app.current_keystore_uid == FIXTURE_UID

    custom = tmp_path / "custom"
    shutil.copytree(FIXTURES / "authenticator.keystore", custom / "authenticator.keystore")
    app.custom_folder = str(custom)
    app.current_location = app.current_keystore_uid = ""
    app.restart_detection()
    settle(app)
    assert app.stack == ["splash"] and app.switch_sheet.startup  # Several: the choice is asked over the splash
    assert "Which authenticator do you use?" in dialog_texts(app)
    assert app.current_dialog.dismissible is False
    app.switch_sheet.stop()


def test_shell_badge_and_layouts(stub_app, gateway):
    app = stub_app
    start_with_fixture(app, gateway, published=True)
    shell = app.screens["shell"]
    assert app.session.remote_state == RemoteState.PUBLISHED and shell.badge_count == 2
    assert isinstance(shell.navigation, ft.NavigationBar)
    assert shell.navigation.destinations[1].icon.badge.label == "2"
    view = app.page.views[-1]
    app.page.width = 1200
    app._on_resize()
    assert isinstance(shell.navigation, ft.NavigationRail)
    assert app.page.views[-1].navigation_bar is None
    assert shell.navigation.destinations[1].icon.badge.label == "2"
    # Rebuilt in place: a new View would be a new client page, orphaning an open sheet (found in the web walk)
    assert app.page.views[-1] is view and view.controls[0].content.content.controls[0] is shell.navigation
    app.page.width = 420
    app._on_resize()
    assert isinstance(shell.navigation, ft.NavigationBar)
    assert app.page.views[-1] is view and view.navigation_bar is shell.navigation


def test_resume_throttle_and_f5(stub_app, gateway):
    app = stub_app
    start_with_fixture(app, gateway, published=True)
    assert gateway_calls(gateway) == ["get_public_authenticator", "list_authenticator_revelation_requests"]
    resume = SimpleNamespace(state=ft.AppLifecycleState.RESUME)
    gateway.calls.clear()
    app._on_lifecycle_change(resume)
    settle(app)
    assert gateway.calls == []  # Within 5 minutes of the last check
    app.session.checked_at -= timedelta(minutes=6)
    app._on_lifecycle_change(resume)
    settle(app)
    assert gateway_calls(gateway) == ["list_authenticator_revelation_requests"]  # Cached publication
    gateway.calls.clear()
    app._on_keyboard_event(SimpleNamespace(key="F5", ctrl=False, meta=False, shift=False, alt=False))
    settle(app)
    assert gateway_calls(gateway) == ["get_public_authenticator", "list_authenticator_revelation_requests"]


# ------------------------------------------------------------------ 3. wizard

def walk_to_safety(app, owner=FIXTURE_OWNER, hint="my usual sentence"):
    wizard = app.screens["wizard"]
    click(wizard.choices[0])
    assert wizard.step == "location"
    settle(app)
    internal = next(c for c in wizard.candidates if c["kind"] == "user_profile")
    assert internal["local_state"] == LocalState.NONE and wizard.next_button.disabled
    wizard.select_location(internal)
    assert not wizard.next_button.disabled
    click(wizard.next_button)
    assert wizard.step == "name" and wizard.next_button.disabled
    change(wizard.owner_field, "  ")
    assert wizard.owner_field.error == "Please enter your name" and wizard.next_button.disabled
    change(wizard.owner_field, owner)
    assert wizard.owner_field.error is None and not wizard.next_button.disabled
    click(wizard.next_button)
    assert wizard.step == "passphrase"
    assert wizard.passphrase_input.password and wizard.passphrase_input.can_reveal_password
    change(wizard.passphrase_input, "¤" + "x" * 11)  # 12 characters, the 1.5 back door is gone (OI-10)
    assert wizard.counter.value == "12 / 20 characters minimum" and wizard.next_button.disabled
    assert wizard.passphrase_input.error == "Passphrase must be at least 20 characters long."
    change(wizard.passphrase_input, GOOD_PASSPHRASE)
    change(wizard.confirmation_input, GOOD_PASSPHRASE + "x")
    assert wizard.confirmation_input.error == "The passphrases do not match" and wizard.next_button.disabled
    change(wizard.confirmation_input, GOOD_PASSPHRASE)
    change(wizard.hint_input, "It is " + GOOD_PASSPHRASE.upper())
    assert wizard.hint_input.error == "The hint must not contain the passphrase"
    change(wizard.hint_input, hint)
    assert wizard.hint_input.error is None and not wizard.next_button.disabled
    click(wizard.next_button)
    assert wizard.step == "safety" and wizard.create_button.disabled  # Checkbox is mandatory
    wizard.ack_checkbox.value = True
    wizard.ack_checkbox.on_change(SimpleNamespace(control=wizard.ack_checkbox))
    assert not wizard.create_button.disabled
    return wizard


def test_wizard_create_publish_walkthrough(stub_app, gateway):
    app = stub_app
    settle(app)
    wizard = app.screens["wizard"]
    wizard.keypair_count = 2  # Faster; the count is a parameter of create_authenticator
    assert app.page.views[-1].appbar is None and "Create a new authenticator" in view_texts(app)
    assert app.handle_back() is False  # Welcome on first launch: the OS handles Back
    walk_to_safety(app)
    app.handle_back()
    assert wizard.step == "passphrase" and wizard.passphrase == GOOD_PASSPHRASE  # Back = previous step
    click(wizard.next_button)
    wizard.ack_checkbox.value = True
    wizard.ack_checkbox.on_change(SimpleNamespace(control=wizard.ack_checkbox))
    click(wizard.create_button)
    assert wizard.passphrase == "" and wizard.confirmation == ""  # Cleared when generation starts
    settle(app)
    assert wizard.step == "ready" and not wizard.generating
    authenticator_dir = app.storage_roots.internal_authenticator_dir
    metadata = load_keystore_metadata(authenticator_dir)
    assert metadata["keystore_owner"] == FIXTURE_OWNER and metadata["keystore_passphrase_hint"] == "my usual sentence"
    assert app.current_location == "user_profile" and app.current_keystore_uid == str(metadata["keystore_uid"])
    config_text = app.config.path.read_text(encoding="utf8")
    assert GOOD_PASSPHRASE not in config_text and metadata["keystore_secret"] not in config_text

    gateway.secret = metadata["keystore_secret"]
    wizard.publish_now()
    assert "Publish authenticator" in dialog_texts(app)
    assert any(app.gateway_url in t for t in dialog_texts(app))  # The confirmation names the gateway
    click_label(app.current_dialog, "Publish")
    settle(app)
    assert app.stack == ["shell"] and app.session.remote_state == RemoteState.PUBLISHED
    assert "Published" in view_texts(app)
    assert gateway_calls(gateway).count("set_public_authenticator") == 1


def test_wizard_back_ignored_while_generating(stub_app):
    app = stub_app
    settle(app)
    wizard = app.screens["wizard"]
    wizard.goto("generating")
    wizard.generating = True
    assert wizard.can_go_back() is False
    assert app.handle_back() is True and wizard.step == "generating"


def test_wizard_failing_keygen_rolls_back(stub_app, monkeypatch):
    app = stub_app
    settle(app)
    wizard = app.screens["wizard"]
    wizard.keypair_count = 3
    real, calls = services.generate_keypair, []

    def flaky(**kwargs):
        calls.append(1)
        if len(calls) == 2:
            raise RuntimeError("entropy exhausted")
        return real(**kwargs)
    monkeypatch.setattr(services, "generate_keypair", flaky)
    walk_to_safety(app)
    click(wizard.create_button)
    settle(app)
    assert wizard.failed and not wizard.generating
    assert "Creation failed. Nothing was kept, you can try again." in view_texts(app)
    assert not app.storage_roots.internal_authenticator_dir.exists()  # Rolled back (OI-11)
    assert app.current_location == ""
    click_label(app.page.views[-1], "Try again")
    assert wizard.step == "passphrase" and wizard.passphrase == "" and wizard.confirmation == ""
    assert wizard.owner == FIXTURE_OWNER and wizard.hint == "my usual sentence" and wizard.location is not None


def test_wizard_location_read_only_parent_and_occupied(stub_app, gateway, monkeypatch, tmp_path):
    app = stub_app
    settle(app)
    custom = tmp_path / "custom"
    shutil.copytree(FIXTURES / "authenticator.keystore", custom / "authenticator.keystore")
    app.custom_folder = str(custom)
    internal = app.storage_roots.internal_authenticator_dir
    monkeypatch.setattr(services, "is_folder_writable", lambda path: path != internal.parent)
    wizard = app.screens["wizard"]
    wizard.choose_create()
    settle(app)
    by_kind = {c["kind"]: c for c in wizard.candidates}
    assert by_kind["user_profile"]["status"]["reason"] == "parent_not_writable"
    assert "Beware, parent folder is NOT writable!" in view_texts(app)
    cards = [c for c in walk(app.page.views[-1]) if isinstance(c, ft.ListTile) and c.disabled]
    assert cards  # The read-only location cannot be selected
    assert wizard.next_button.disabled
    click_label(app.page.views[-1], "Use this one")  # Occupied custom folder
    settle(app)
    assert app.stack == ["shell"] and app.current_location == "custom"


def test_wizard_restore_and_existing_paths(stub_app, gateway, tmp_path):
    app = stub_app
    settle(app)
    wizard = app.screens["wizard"]
    bad = tmp_path / "bad.zip"
    bad.write_bytes(b"not a zip")
    wizard.choose_restore()
    wizard.archive_chosen(bad)
    assert wizard.step == "restore_location"
    settle(app)
    wizard.select_location(next(c for c in wizard.candidates if c["kind"] == "user_profile"))
    click(wizard.next_button)
    settle(app)
    assert wizard.step == "restore_location"
    assert "The archive does not contain a valid authenticator" in view_texts(app)
    assert not app.storage_roots.internal_authenticator_dir.exists()

    archive = shutil.make_archive(str(tmp_path / "backup"), "zip", root_dir=FIXTURES / "authenticator.keystore")
    wizard.archive_chosen(archive)
    settle(app)
    wizard.select_location(next(c for c in wizard.candidates if c["kind"] == "user_profile"))
    wizard.restore()
    settle(app)
    assert wizard.step == "restored" and app.session.keystore_uid == FIXTURE_UID
    assert app.current_location == "user_profile"
    click_label(app.page.views[-1], "Check my passphrase")
    assert "Check passphrase" in dialog_texts(app)
    app.close_dialog()

    # Existing path: the empty custom folder offers "Create one here?"
    empty = tmp_path / "empty"
    empty.mkdir()
    app.custom_folder = str(empty)
    wizard.reset()
    wizard.choose_existing()
    settle(app)
    custom = next(c for c in wizard.candidates if c["kind"] == "custom")
    usable = next(c for c in wizard.candidates if c["kind"] == "user_profile")
    assert FIXTURE_SUMMARY in view_texts(app)
    wizard.ask_create_here(custom)
    assert "No authenticator here. Create one here?" in dialog_texts(app)
    click_label(app.current_dialog, "Create here")
    assert wizard.step == "name" and wizard.location is custom and wizard.preset_location
    wizard.on_back()
    wizard.use_existing(usable)
    settle(app)
    assert app.stack == ["shell"]


# ------------------------------------------------------------------ 4. dashboard and overflow features

def test_dashboard_copy_share_and_menu(stub_app, gateway, clipboard):
    app = stub_app
    start_with_fixture(app, gateway)
    dashboard = app.screens["shell"].dashboard
    assert FIXTURE_OWNER in view_texts(app) and "On this device" in view_texts(app)
    click(dashboard.location_chip)  # The location chip opens the switch interface
    assert "Switch authenticator" in dialog_texts(app)
    app.close_dialog()
    click_label(dashboard.identity_card, "Copy")
    assert clipboard.value == FIXTURE_UID and "Authenticator ID copied" in snack_texts(app)
    click_label(dashboard.identity_card, "Share")  # Desktop: dialog with the full ID
    assert FIXTURE_UID in dialog_texts(app)
    app.close_dialog()
    labels = [texts(i)[-1] if i.content else "---" for i in dashboard.menu.items]
    assert labels == ["Check passphrase", "Back up", "Technical details", "---", "Settings", "Help", "About", "---",
                      "Destroy authenticator…"]
    dashboard.show_about()
    about = dialog_texts(app)
    assert "Authenticator v%s by Witness Angel" % app.program_version in about
    assert "Licence: GNU GPL v2 or later" in about


def test_publication_card_states(stub_app, gateway):
    app = stub_app
    start_with_fixture(app, gateway)
    session, dashboard = app.session, app.screens["shell"].dashboard
    assert session.remote_state == RemoteState.NOT_PUBLISHED
    expected = {
        RemoteState.NOT_PUBLISHED: ["Not published", "Publish"],
        RemoteState.PUBLISHED: ["Published", "Copy ID"],
        RemoteState.OUT_OF_SYNC: ["Out of sync", "Show details"],
        RemoteState.FOREIGN_SECRET: ["Published with another secret",
                                     "This authenticator ID is already published with another secret"],
        RemoteState.NO_SECRET: ["Cannot be published"],
        RemoteState.OFFLINE: ["Offline", "Retry"],
        RemoteState.DISABLED: ["Automatic check off", "Check now"],
        RemoteState.CHECKING: ["Checking…"],
    }
    for state, wanted in expected.items():
        session.remote_state = state
        found = texts(dashboard.build_publication_card())
        for text in wanted:
            assert text in found, (state, text, found)
    session.remote_state = RemoteState.NOT_PUBLISHED
    click_label(dashboard.build_publication_card(), "Publish")
    assert any(app.gateway_url in t for t in dialog_texts(app))
    app.close_dialog()

    # KEYS_INCOMPLETE: explanation instead of the Publish button
    next(app.session.authenticator_dir.glob("*_private_key.pem")).unlink()
    app.reload_current()
    settle(app)
    assert app.session.local_state == LocalState.KEYS_INCOMPLETE
    found = texts(dashboard.build_publication_card())
    assert services.MissingPrivateKeysError.msgid in found and "Publish" not in found
    assert "1 of 3 private keys are missing" in texts(dashboard.build_health_line())

    session.remote_state = RemoteState.OUT_OF_SYNC
    session.missing_keys = [dict(key_algo="RSA_OAEP", keychain_uid=FIXTURE_UID)]
    click_label(dashboard.build_publication_card(), "Show details")
    assert "Out of sync" in dialog_texts(app)


@pytest.mark.parametrize("pending, text", [(0, "No pending request"), (1, "1 pending request"),
                                           (3, "3 pending requests")])
def test_requests_card_counts(stub_app, gateway, pending, text):
    app = stub_app
    start_with_fixture(app, gateway, published=True)
    dashboard = app.screens["shell"].dashboard
    app.session.pending_count = pending
    app.refresh_screen("shell")
    assert text in texts(dashboard.requests_card)
    assert any(t.startswith("Checked ") for t in texts(dashboard.requests_card))
    first = app.page.views[-1].controls[0]
    cards = [c for c in walk(first) if c is dashboard.requests_card or c is dashboard.identity_card]
    assert (cards[0] is dashboard.requests_card) == (pending > 0)  # Requests card first when pending > 0
    assert ("Review" in texts(dashboard.requests_card)) == (pending > 0)
    assert "Not backed up yet" in texts(dashboard.health_line)


def test_requests_card_not_published(stub_app, gateway):
    app = stub_app
    start_with_fixture(app, gateway)
    assert "Once published, the requests of people who need your approval will appear here." in \
        texts(app.screens["shell"].dashboard.requests_card)


def test_error_states(stub_app, gateway):
    app = stub_app
    target = start_with_fixture(app, gateway)
    (target / "keystore_metadata.json").write_text("{not json")
    app.restart_detection()
    settle(app)
    assert app.stack == ["shell"] and app.session.local_state == LocalState.CORRUPTED
    found = view_texts(app)
    assert "The authenticator data in this location is damaged" in found and "Retry" in found
    assert "Switch authenticator" in found and app.page.views[-1].navigation_bar is None
    menu = [t for i in app.screens["shell"].dashboard.menu.items for t in texts(i)]
    assert "Destroy authenticator…" not in menu and "Settings" in menu

    app.current_location, app.current_keystore_uid = "usb", FIXTURE_UID  # Remembered USB key, unplugged
    app.restart_detection()
    settle(app)
    assert "Your USB key is not connected" in view_texts(app)
    click_label(app.page.views[-1], "Switch authenticator")
    assert "Switch authenticator" in dialog_texts(app)
    app.close_dialog()


def test_check_passphrase_sheet(stub_app, gateway):
    app = stub_app
    start_with_fixture(app, gateway)
    sheet = app.screens["shell"].dashboard.open_check()
    hint = load_keystore_metadata(app.session.authenticator_dir)["keystore_passphrase_hint"]
    assert "Hint: %s" % hint in texts(sheet) and app.current_dialog is sheet
    checker = next(c for c in walk(sheet) if isinstance(c, ft.TextField))
    assert checker.autofocus and checker.password
    checker.value = PASSPHRASES["wrong"]
    click_label(sheet, "Check")
    settle(app)
    assert app.current_dialog is sheet  # Stays open, the result is inline
    assert any(t.startswith("Checkup result: Failure") for t in texts(sheet))
    assert find_button(sheet, "Try again").visible
    click_label(sheet, "Try again")
    checker.value = PASSPHRASES["raw"]
    click_label(sheet, "Check")
    settle(app)
    assert "Passphrase correct, all 3 keys can be unlocked." in texts(sheet)


def test_backup_sheet(stub_app, gateway, monkeypatch, tmp_path):
    app = stub_app
    start_with_fixture(app, gateway)
    saved_dir = tmp_path / "saved"
    saved_dir.mkdir()

    class FakePicker:
        async def save_file(self, **kwargs):
            return str(saved_dir / kwargs["file_name"])
    monkeypatch.setattr(ft, "FilePicker", FakePicker)
    sheet = app.screens["shell"].dashboard.open_backup()
    assert any("gateway secret" in t for t in texts(sheet))
    click_label(sheet, "Back up")
    settle(app)
    saved = list(saved_dir.iterdir())
    assert len(saved) == 1 and re.fullmatch(r"authenticator_iddf6c409f2462_date\d{14}\.zip", saved[0].name)
    assert FIXTURE_UID in app.last_backup and "Backup saved" in snack_texts(app)
    assert "Not backed up yet" not in texts(app.screens["shell"].dashboard.health_line)


def test_technical_details(stub_app, gateway):
    app = stub_app
    start_with_fixture(app, gateway)
    app.go("technical_details")
    found = view_texts(app)
    assert FIXTURE_UID in found and str(app.session.authenticator_dir) in found
    assert app.gateway_url in found and app.program_version in found and "Not published" in found
    assert sum(t.startswith("RSA-OAEP ") for t in found) == 3
    app.handle_back()
    assert app.stack == ["shell"]


def test_danger_zone(stub_app, gateway):
    app = stub_app
    target = start_with_fixture(app, gateway, published=True)
    app.go("danger_zone")
    zone = app.screens["danger_zone"]
    found = view_texts(app)
    assert any("This authenticator is published" in t for t in found) and "Back up first" in found
    assert zone.confirm_field.label == "Type %s to confirm" % FIXTURE_OWNER
    for typed in ("jane doe éè", FIXTURE_OWNER + " ", "DELETE"):
        change(zone.confirm_field, typed)
        assert zone.destroy_button.disabled, typed  # Exact, case-sensitive
    change(zone.confirm_field, FIXTURE_OWNER)
    assert not zone.destroy_button.disabled
    click(zone.destroy_button)
    settle(app)
    assert not target.exists() and app.current_location == "" and app.current_keystore_uid == ""
    assert "Authenticator destroyed" in snack_texts(app) and app.stack == ["wizard"]  # Detection ran again


def test_danger_zone_empty_owner_uses_delete_word(stub_app, gateway):
    app = stub_app
    start_with_fixture(app, gateway)
    app.session.status["metadata"] = dict(app.session.metadata, keystore_owner="")
    app.go("danger_zone")
    assert app.screens["danger_zone"].expected_confirmation == "DELETE"
    tr.lang = "fr"
    assert app.screens["danger_zone"].expected_confirmation == "SUPPRIMER"


# ------------------------------------------------------------------ 5. switch authenticator

def test_switch_sheet_mixed_rows_and_switch(stub_app, gateway, monkeypatch, tmp_path):
    app = stub_app
    start_with_fixture(app, gateway)
    damaged = tmp_path / "damaged"
    shutil.copytree(FIXTURES / "authenticator.keystore", damaged / "authenticator.keystore")
    (damaged / "authenticator.keystore" / "keystore_metadata.json").write_text("{not json")
    app.custom_folder = str(damaged)
    device = usb_device(tmp_path / "E")
    monkeypatch.setattr("waflet_components.storage.list_usb_authdevices", lambda platform: [device])
    sheet = app.open_switch_sheet()
    settle(app)
    found = texts(sheet.sheet)
    assert "Switch authenticator" in found and "Current" in found
    assert FIXTURE_SUMMARY in found and "Damaged data" in found and "Empty" in found
    assert "Choose another folder…" in found

    by_kind = {c["kind"]: c for c in sheet.candidates}
    sheet.choose(by_kind["custom"])
    assert app.current_location == "user_profile" and "Damaged data" in texts(sheet.message_area)  # No switch
    sheet.choose(by_kind["usb"])
    assert "No authenticator here." in texts(sheet.message_area)
    click_label(sheet.message_area, "Create here")
    wizard = app.screens["wizard"]
    assert app.stack == ["wizard"] and wizard.step == "name" and wizard.location is by_kind["usb"]
    assert wizard.origin == "shell" and not sheet.polling or sheet._stop_event.is_set()
    app.handle_back()
    assert app.stack == ["shell"]

    sheet = app.open_switch_sheet()
    settle(app)
    by_kind = {c["kind"]: c for c in sheet.candidates}
    sheet.choose(by_kind["usb"])
    click_label(sheet.message_area, "Restore a backup here")
    assert wizard.step == "restore_pick" and wizard.location is by_kind["usb"] and wizard.preset_location

    # Switching persists the location: the next detection returns the switched authenticator
    shutil.copytree(FIXTURES / "authenticator.keystore", device["authenticator_dir"])
    app.go("shell")
    sheet = app.open_switch_sheet()
    settle(app)
    usb = next(c for c in sheet.candidates if c["kind"] == "usb")
    gateway.calls.clear()
    sheet.choose(usb)
    settle(app)
    assert app.current_location == "usb" and app.current_keystore_uid == FIXTURE_UID
    assert app.stack == ["shell"] and gateway.calls  # Remote check triggered
    assert "USB key %s" % device["partition_mountpoint"] in view_texts(app)
    result = app.detect()
    assert result.outcome == "selected" and result.location["kind"] == "usb"


def test_switch_sheet_hot_plug_polling_stops(stub_app, gateway, monkeypatch, tmp_path):
    app = stub_app
    start_with_fixture(app, gateway)
    devices = []
    monkeypatch.setattr("waflet_components.storage.list_usb_authdevices", lambda platform: list(devices))
    from waflet_components.screens.switch_sheet import SwitchSheet
    monkeypatch.setattr(SwitchSheet, "poll_interval", 0.05)
    sheet = app.open_switch_sheet()
    settle(app)
    assert sheet.polling and not any(c["kind"] == "usb" for c in sheet.candidates)
    device = usb_device(tmp_path / "F")
    shutil.copytree(FIXTURES / "authenticator.keystore", device["authenticator_dir"])
    devices.append(device)  # Plugged in while the sheet is open
    deadline = time.time() + 5
    while time.time() < deadline and not any(c["kind"] == "usb" for c in sheet.candidates):
        time.sleep(0.05)
    assert any(c["kind"] == "usb" for c in sheet.candidates)
    app.close_dialog()  # Closing stops the timer
    sheet._poll_thread.join(2)
    assert not sheet.polling


# ------------------------------------------------------------------ 6. requests inbox

def open_inbox(app):
    app.screens["shell"].select_tab(1)
    return app.screens["shell"].inbox


def test_inbox_rows_and_history(stub_app, gateway):
    app = stub_app
    start_with_fixture(app, gateway, published=True)
    gateway.calls.clear()
    inbox = open_inbox(app)
    assert gateway.calls == []  # The list fetched by the remote check is reused
    found = view_texts(app)
    assert "Pending (2)" in found and "History" in found and len(inbox.rows) == 2
    assert any(re.match(r"\d+ containers? · ", t) for t in found)
    assert all(row.on_click for row in inbox.rows)  # The whole row opens the detail
    inbox.segmented.selected = ["history"]
    inbox._on_segment(SimpleNamespace(control=inbox.segmented))
    assert len(inbox.rows) == 1 and "Rejected" in texts(inbox.rows[0])
    inbox.segment = "pending"
    gateway.requests = []
    app.start_remote_check("manual")
    settle(app)
    assert "No pending request. You will be asked here when someone needs your approval to decrypt recordings." in \
        view_texts(app)


def test_inbox_errors(stub_app, gateway, monkeypatch):
    app = stub_app
    start_with_fixture(app, gateway, published=True)
    inbox = open_inbox(app)

    def unreachable(**kwargs):
        raise TransportError("connection refused")
    monkeypatch.setattr(gateway, "get_public_authenticator", unreachable)
    monkeypatch.setattr(gateway, "list_authenticator_revelation_requests", unreachable)
    inbox.refresh()
    settle(app)
    assert app.session.remote_state == RemoteState.OFFLINE
    found = view_texts(app)
    assert "Error querying gateway server, please check its url and your connectivity" in found and "Retry" in found
    assert len(inbox.rows) == 2  # Previous list kept, greyed
    assert app.screens["shell"].badge_count == 2
    monkeypatch.undo()
    monkeypatch.setattr(type(app), "get_gateway_proxy", lambda self, url=None: gateway)

    gateway.published = None  # Gateway reset: the cached "published" is wrong

    def gone(**kwargs):
        gateway.calls.append(("list_authenticator_revelation_requests", {}))
        raise KeystoreDoesNotExist("gone")
    gateway.list_authenticator_revelation_requests = gone
    app.start_remote_check("decision")
    settle(app)
    assert app.session.remote_state == RemoteState.NOT_PUBLISHED
    found = view_texts(app)
    assert "Once published, the requests of people who need your approval will appear here." in found
    assert "Publish" in found

    gateway.published = load_fixture("get_public_authenticator.response.json")["result"]
    gateway.secret = "another secret"
    app.start_remote_check("manual")
    settle(app)
    assert app.session.remote_state == RemoteState.FOREIGN_SECRET
    assert "The keystore secret of authenticator is not valid" in view_texts(app)


def test_request_detail_and_refusals(stub_app, gateway):
    app = stub_app
    start_with_fixture(app, gateway, published=True)
    inbox = open_inbox(app)
    request = app.session.grouped_requests["PENDING"][0]
    click(inbox.rows[0])
    assert app.stack == ["shell", "request_detail"]
    found = view_texts(app)
    assert request["revelation_request_description"] in found
    assert any(t.startswith("This request asks you to unlock") for t in found)
    assert "Requester's response key" in found and "Request ID" in found
    view = app.screens["request_detail"].view
    assert view.accept_button.visible and view.reject_button

    rsa_less = dict(request, symkey_decryption_requests=[
        dict(s, target_public_authenticator_key=dict(s["target_public_authenticator_key"], key_algo="DSA_DSS"))
        for s in request["symkey_decryption_requests"]])
    app.selected_revelation_request = rsa_less
    app.refresh_screen("request_detail")
    view = app.screens["request_detail"].view
    assert not view.accept_button.visible and "Unsupported algorithm in this request" in view_texts(app)
    app.selected_revelation_request = dict(request, symkey_decryption_requests=[])
    app.refresh_screen("request_detail")
    assert "This request contains no key to decrypt" in view_texts(app)

    app.selected_revelation_request = app.session.grouped_requests["REJECTED"][0]
    app.refresh_screen("request_detail")
    assert "Accept" not in view_texts(app) and "Rejected" in view_texts(app)  # No action bar
    app.handle_back()
    assert app.stack == ["shell"] and app.screens["shell"].tab == 1

    app.page.width = 1200  # Wide: detail as right pane, Back clears it first
    app._on_resize()
    click(inbox.rows[0])
    assert app.stack == ["shell"] and request["revelation_request_description"] in view_texts(app)
    app.handle_back()
    assert app.selected_revelation_request is None and app.screens["shell"].tab == 1
    app.handle_back()
    assert app.screens["shell"].tab == 0


def test_accept_wrong_then_right_passphrase(stub_app, gateway):
    from test_services import claimant_decrypt
    app = stub_app
    start_with_fixture(app, gateway, published=True)
    inbox = open_inbox(app)
    request = app.session.grouped_requests["PENDING"][0]
    click(inbox.rows[0])
    accept = app.screens["request_detail"].view
    sheet = accept.ask_accept()
    form = accept.accept_sheet
    assert form.field.autofocus and form.field.password and form.field.on_submit
    assert "Your passphrase unlocks your keys on this device only; it is never sent." in texts(sheet)
    gateway.calls.clear()
    form.field.value = PASSPHRASES["wrong"]
    form.field.on_submit(None)  # Enter submits
    settle(app)
    assert form.field.error == "Wrong passphrase, please try again" and app.current_dialog is sheet
    assert form.field.selection.extent_offset == len(PASSPHRASES["wrong"])
    assert gateway.calls == []  # Nothing sent

    form._set_processing(True)
    assert app.handle_back() is True and app.current_dialog is sheet  # Back ignored while processing
    form._set_processing(False)

    form.field.value = PASSPHRASES["raw"]
    click(form.accept_button)
    settle(app)
    accepts = [c for c in gateway.calls if c[0] == "accept_revelation_request"]
    assert len(accepts) == 1
    results = accepts[0][1]["results"]
    expected = load_fixture("expected_plaintexts.json")
    assert [claimant_decrypt(r["symkey_decryption_response_data"]) for r in results] == \
        [e["key_struct_bytes"] for e in expected]
    assert app.current_dialog is None and app.stack == ["shell"]
    assert snack_texts(app).count("Request approved") == 1
    assert app.session.pending_count == 1 and app.screens["shell"].badge_count == 1
    assert request["revelation_request_uid"] in [r["revelation_request_uid"]
                                                 for r in app.session.grouped_requests["ACCEPTED"]]


def test_reject_cancel_then_confirm(stub_app, gateway):
    app = stub_app
    start_with_fixture(app, gateway, published=True)
    inbox = open_inbox(app)
    click(inbox.rows[0])
    view = app.screens["request_detail"].view
    gateway.calls.clear()
    sheet = view.ask_reject()
    found = texts(sheet)
    assert "Reject this request?" in found
    assert "The requester will not be able to decrypt these recordings with your keys. This cannot be undone." in found
    reject = find_button(sheet, "Reject")
    assert reject.style.bgcolor == ft.Colors.ERROR
    click_label(sheet, "Cancel")
    settle(app)
    assert gateway.calls == [] and app.current_dialog is None
    view.ask_reject()
    click_label(app.current_dialog, "Reject")
    settle(app)
    assert gateway_calls(gateway)[0] == "reject_revelation_request"
    assert "Request rejected" in snack_texts(app) and app.session.pending_count == 1
    assert app.stack == ["shell"]


# ------------------------------------------------------------------ 7. settings, help, strings

def test_settings(stub_app, gateway):
    app = stub_app
    start_with_fixture(app, gateway, published=True)
    app.go("settings")
    settings = app.screens["settings"]
    previous = app.gateway_url
    change(settings.url_field, "http://insecure.example.com/")
    assert settings.url_field.error == "The gateway URL must start with https://" and settings.save_button.disabled
    assert settings.save_url() is False and app.gateway_url == previous
    change(settings.url_field, "https://other.example.com/jsonrpc/")
    assert settings.url_field.error is None and not settings.save_button.disabled
    gateway.calls.clear()
    click(settings.test_button)
    settle(app)
    assert settings.test_result.value == "Gateway reachable" and gateway_calls(gateway) == ["get_public_authenticator"]
    click(settings.save_button)
    settle(app)
    assert app.gateway_url == "https://other.example.com/jsonrpc/" and "Gateway URL saved" in snack_texts(app)
    assert gateway_calls(gateway)[-2:] == ["get_public_authenticator", "list_authenticator_revelation_requests"]

    settings.auto_switch.value = False
    settings._on_auto_change(None)
    assert app.auto_status_check is False
    gateway.calls.clear()
    app.session.checked_at -= timedelta(hours=1)
    app._on_lifecycle_change(SimpleNamespace(state=ft.AppLifecycleState.RESUME))
    settle(app)
    assert gateway.calls == []  # The toggle suppresses automatic checks

    language = next(c for c in walk(app.page.views[-1]) if isinstance(c, ft.SegmentedButton))
    language.selected = ["fr"]
    language.on_change(SimpleNamespace(control=language))
    assert tr.lang == "fr" and app.language == "fr" and "Paramètres" in view_texts(app)


@pytest.mark.parametrize("lang, title", [("en", "Glossary"), ("fr", "Glossaire")])
def test_help_and_about(stub_app, gateway, lang, title):
    app = stub_app
    start_with_fixture(app, gateway)
    app.switch_language(lang)
    app.go("help")
    found = view_texts(app)
    assert title in found and len(found) > 15
    app.handle_back()
    app.screens["shell"].dashboard.show_about()
    assert "Authenticator v%s by Witness Angel" % app.program_version in dialog_texts(app)


def test_french_walk_has_no_missing_translation(stub_app, gateway, clipboard, tmp_path):
    """7.3: every screen, step, sheet and state in French; `tr.misses` records msgids without translation."""
    app = stub_app
    settle(app)
    app.switch_language("fr")
    tr.misses.clear()
    wizard = app.screens["wizard"]
    wizard.keypair_count = 1
    for step in ("welcome", "existing", "location", "restore_pick"):
        wizard.reset()
        wizard.step = step
        app.refresh_screen("wizard")
        settle(app)
    wizard.reset()
    wizard.path, wizard.step = "create", "name"
    app.refresh_screen("wizard")
    change(wizard.owner_field, "")
    wizard.goto("passphrase")
    change(wizard.passphrase_input, "x")
    change(wizard.confirmation_input, "y")
    change(wizard.hint_input, "")
    for step in ("safety", "generating", "ready", "restored", "restore_location"):
        wizard.step = step
        wizard.location = {"kind": "user_profile", "location_type": "USER_PROFILE", "local_state": LocalState.NONE,
                           "authenticator_dir": tmp_path / "x"}
        app.refresh_screen("wizard")
    wizard.failed = True
    wizard.step = "generating"
    app.refresh_screen("wizard")
    wizard.failed = False

    start_with_fixture(app, gateway, published=True)
    shell = app.screens["shell"]
    dashboard = shell.dashboard
    from waflet_components.screens.common import REMOTE_CHIPS
    for state in REMOTE_CHIPS:
        app.session.remote_state = state
        dashboard.build_publication_card()
        dashboard.build_requests_card()
    app.session.remote_state = RemoteState.PUBLISHED
    app.refresh_screen("shell")
    dashboard.open_check().open = False
    app.close_dialog()
    dashboard.open_backup()
    app.close_dialog()
    dashboard.show_about()
    app.close_dialog()
    from waflet_components.screens.sheets import share_authenticator_id, confirm_publication
    share_authenticator_id(app)
    app.close_dialog()
    app.open_switch_sheet()
    settle(app)
    app.switch_sheet.show_message("x")
    app.close_dialog()
    inbox = open_inbox(app)
    inbox.segment = "history"
    app.refresh_screen("shell")
    inbox.segment = "pending"
    app.refresh_screen("shell")
    click(inbox.rows[0])
    view = app.screens["request_detail"].view
    view.ask_reject()
    app.close_dialog()
    view.ask_accept()
    app.close_dialog()
    for name in ("settings", "help", "technical_details", "danger_zone"):
        app.go(name)
    app.go("shell")
    app.session.location = dict(app.session.location, local_state=LocalState.CORRUPTED)
    app.refresh_screen("shell")
    app.session.location = dict(app.session.location, local_state=LocalState.UNAVAILABLE,
                                status=dict(reason="usb_missing"))
    app.refresh_screen("shell")
    app.report_unexpected_error(ValueError("x"))
    app.last_error_details()
    assert not {msgid for lang, msgid in tr.misses if lang == "fr"}, sorted(tr.misses)
