"""Orchestration of the guardian-first UI on top of the GUI-free session model (06 §2; design D1, D3, D5, D6).

`AuthenticatorControllerMixin` is mixed into the concrete app (before `WaFletApp`). It owns the
`AuthenticatorSession`, runs startup detection and remote checks on the single worker (quietly), persists the
current authenticator, and applies the local update after Accept/Reject. Screens call it through `self.app`.

App contract (duck-typed, provided by the concrete app): `storage_roots`, `custom_folder`, `gateway_url`,
`get_gateway_proxy()`, and the persisted preferences `current_location`, `current_keystore_uid`,
`auto_status_check`, `status_cache`, `last_backup`.
"""
import logging

import flet as ft

from .authenticator_services import publish_authenticator
from .authenticator_session import (
    AuthenticatorSession, RemoteState, LocalState, detect_current_authenticator, run_remote_check, should_auto_check,
    cache_key, utcnow, probe_location, update_cache_after_decision, keystore_uid_of,
)
from .i18n import tr
from . import storage

logger = logging.getLogger(__name__)


class AuthenticatorControllerMixin:
    splash_screen = "splash"
    shell_screen = "shell"
    wizard_screen = "wizard"

    def init_session(self):
        self.session = AuthenticatorSession()
        self._check_token = 0
        self.selected_revelation_request = None

    # ------------------------------------------------------------ current authenticator

    def remember_location(self, location):
        """06 §2.1: location type + keystore uid, never a secret."""
        self.current_location = location["kind"]
        self.current_keystore_uid = keystore_uid_of(location.get("status")) or ""

    def forget_current(self):
        self.current_location = ""
        self.current_keystore_uid = ""
        self.session.clear()
        self.session.location = None

    def list_authdevices(self):
        return storage.list_usb_authdevices(self.platform)  # Module lookup: patchable

    def detect(self):
        """Blocking detection (runs on the worker through `start_detection`)."""
        return detect_current_authenticator(self.storage_roots, self.current_location, self.current_keystore_uid,
                                            self.custom_folder, self.list_authdevices())

    def start_detection(self, on_result):
        self.run_quiet(self.detect, on_result)

    def apply_detection(self, result):
        """Route after detection (06 §2.2). Returns the outcome."""
        if result.outcome == "selected":
            if result.other_uid_found:
                self.toast(tr._("Another authenticator was found at this location"))
            self.set_current(result.location, trigger="launch")
            self.go(self.shell_screen)
        elif result.outcome == "none":
            self.session.clear()
            self.session.location = None
            self.screens[self.wizard_screen].reset()
            self.go(self.wizard_screen)
        elif result.outcome == "several":
            self.open_switch_sheet(startup=True, candidates=result.candidates)
        else:  # corrupted / unavailable: dashboard error state, no navigation bar
            self.session.set_location(result.location)
            self.go(self.shell_screen)
        return result.outcome

    def set_current(self, location, trigger="switch"):
        """Make `location` (probed) current, persist it, and run the remote check (06 §2.3)."""
        self.session.set_location(location)
        if location["local_state"] in LocalState.USABLE:
            self.remember_location(location)
        self.start_remote_check(trigger)

    def reload_current(self, trigger="manual"):
        """Re-probe the current location (Retry, after Check...)."""
        location = self.session.location
        if location is None:
            return
        if location.get("authenticator_dir") is None or location["local_state"] == LocalState.UNAVAILABLE:
            self.restart_detection()
            return
        probed = probe_location(location)
        self.session.set_location(probed)
        if probed["local_state"] in LocalState.USABLE:
            self.start_remote_check(trigger)
        self.notify_session_changed()

    def restart_detection(self):
        self.go(self.splash_screen)

    # ------------------------------------------------------------ remote check

    def current_cache_key(self):
        return cache_key(self.gateway_url, self.session.keystore_uid)

    def start_remote_check(self, trigger):
        session = self.session
        if not session.is_usable:
            return False
        if not session.has_secret:  # OI-17: never ask the gateway
            session.remote_state = RemoteState.NO_SECRET
            self.notify_session_changed()
            return False
        auto = self.auto_status_check
        if not should_auto_check(session.checked_at, utcnow(), trigger, auto):
            if not auto and session.remote_state in (None, RemoteState.CHECKING):
                session.remote_state = RemoteState.DISABLED
                self.notify_session_changed()
            return False
        self._check_token += 1
        token, authenticator_dir = self._check_token, session.authenticator_dir
        key = self.current_cache_key()
        entry = self.status_cache.get(key)
        session.start_check()
        previous = session.last_known_state
        proxy = self.get_gateway_proxy()
        self.notify_session_changed()

        def _task():
            return run_remote_check(authenticator_dir, proxy, cache_entry=entry, manual=trigger == "manual",
                                    previous_state=previous)

        def _done(result):
            if token != self._check_token or session.authenticator_dir != authenticator_dir:
                return  # Superseded by another check or another authenticator
            session.apply_remote_result(result)
            if not result.keep_cache:
                cache = dict(self.status_cache)
                if result.cache_entry is None:
                    cache.pop(key, None)
                else:
                    cache[key] = result.cache_entry
                self.status_cache = cache
            self.notify_session_changed()

        def _error(exc):
            if token == self._check_token:
                session.remote_state = RemoteState.OFFLINE
                session.error = exc
                self.notify_session_changed()
            return False  # Unexpected: also report it

        self.run_quiet(_task, _done, _error)
        return True

    def on_resume(self):
        self.start_remote_check("resume")

    # ------------------------------------------------------------ actions shared by several screens

    def publish_current(self, on_done=None):
        authenticator_dir = self.session.authenticator_dir
        proxy = self.get_gateway_proxy()

        def _done(_):
            self.start_remote_check("manual")  # 06 §5.2: followed by a full remote check
            if on_done:
                on_done()

        self.run_in_background(lambda: publish_authenticator(authenticator_dir, proxy), _done,
                               self.handle_gateway_error)

    def handle_gateway_error(self, exc):
        """Snackbar for an expected gateway/service failure; False for unexpected ones."""
        from .screens.common import gateway_error_msgid
        msgid = gateway_error_msgid(exc)
        if msgid is None:
            return False
        logger.warning("Gateway operation failed: %r", exc)
        self.snackbar(tr._(msgid))
        return True

    def apply_decision(self, request, new_status, toast_msgid):
        """D6: local update of the inbox, badge, dashboard and cache, one toast, then a quiet refresh."""
        pending = self.session.apply_decision(request["revelation_request_uid"], new_status)
        self.status_cache = update_cache_after_decision(self.status_cache, self.current_cache_key(), pending)
        self.toast(tr._(toast_msgid))
        self.notify_session_changed()
        self.start_remote_check("decision")

    def record_backup(self):
        backups = dict(self.last_backup)
        backups[self.session.keystore_uid] = utcnow().isoformat()
        self.last_backup = backups
        self.notify_session_changed()

    @property
    def is_backed_up(self):
        return bool(self.session.keystore_uid and self.session.keystore_uid in self.last_backup)

    def copy_to_clipboard(self, text, toast_msgid=None):
        async def _copy():
            await ft.Clipboard().set(text)
            if toast_msgid:
                self.toast(tr._(toast_msgid))
        self.page.run_task(_copy)

    def open_switch_sheet(self, startup=False, candidates=None):
        from .screens.switch_sheet import SwitchSheet
        self.switch_sheet = SwitchSheet(self, startup=startup)
        self.switch_sheet.show(candidates)
        return self.switch_sheet
