"""Settings page (06 §7, spec app-settings): gateway URL with inline https validation and Test connection,
language (applied at once, persisted), automatic status check, version line. Replaces the 1.5 settings dialog."""
import logging

import flet as ft

from ..app_base import Screen
from ..authenticator_services import get_gateway_proxy
from ..i18n import tr
from ..widgets import top_bar, language_selector
from .common import gateway_error_msgid, muted

logger = logging.getLogger(__name__)


def test_gateway_connection(proxy, keystore_uid=None, keystore_secret=None):
    """True when the gateway answered (even "does not exist" or "wrong secret" are answers); raises otherwise."""
    from wacryptolib.exceptions import ExistenceError, AuthenticationError
    from wacryptolib.utilities import generate_uuid0

    try:
        proxy.get_public_authenticator(keystore_uid=keystore_uid or generate_uuid0(), keystore_secret=keystore_secret)
    except (ExistenceError, AuthenticationError):
        pass
    return True


class SettingsScreen(Screen):
    name = "settings"
    parent_screen = "shell"

    def build(self):
        app = self.app
        self.url_field = ft.TextField(label=tr._("Gateway URL"), value=app.gateway_url,
                                      helper=tr._("Registry where authenticators can be published"),
                                      on_change=self._on_url_change, on_submit=lambda e: app.guarded(self.save_url)())
        self.save_button = ft.FilledButton(tr._("Save"), disabled=True, on_click=lambda e: app.guarded(self.save_url)())
        self.test_button = ft.OutlinedButton(tr._("Test connection"), icon=ft.Icons.NETWORK_CHECK,
                                             on_click=lambda e: app.guarded(self.test_connection)())
        self.test_progress = ft.ProgressRing(width=18, height=18, stroke_width=2, visible=False)
        self.test_result = ft.Text(visible=False)
        self.auto_switch = ft.Switch(label=tr._("Check status automatically"), value=app.auto_status_check,
                                     on_change=self._on_auto_change)
        section = lambda msgid: ft.Text(tr._(msgid), theme_style=ft.TextThemeStyle.TITLE_MEDIUM)
        return ft.ListView(expand=True, padding=8, spacing=12, controls=[
            section("Gateway"), self.url_field,
            ft.Row([self.save_button, self.test_button, self.test_progress], wrap=True), self.test_result,
            ft.Divider(), section("Language"), ft.Row([language_selector(app)]),
            ft.Divider(), self.auto_switch,
            muted(tr._("Publication and requests are checked at launch, and when the app comes back after 5 minutes.")),
            ft.Divider(), muted("Authenticator v%s by Witness Angel" % app.program_version)])

    def build_appbar(self):
        return top_bar(self.app, tr._("Settings"), back=True)

    def _on_url_change(self, e):
        value = (self.url_field.value or "").strip()
        error = self.app.validate_gateway_url(value)
        self.url_field.error = tr._(error) if error else None
        self.save_button.disabled = bool(error) or value == self.app.gateway_url
        self.app.page.update()

    def save_url(self):
        value = (self.url_field.value or "").strip()
        error = self.app.validate_gateway_url(value)
        if error:  # OI-47: refused inline, the previous URL stays in use
            self.url_field.error = tr._(error)
            self.app.page.update()
            return False
        if value != self.app.gateway_url:
            self.app.gateway_url = value
            self.app.toast(tr._("Gateway URL saved"))
            self.app.start_remote_check("url_change")  # Cache is keyed by URL: nothing to clear
        self.save_button.disabled = True
        self.app.page.update()
        return True

    def test_connection(self):
        value = (self.url_field.value or "").strip()
        error = self.app.validate_gateway_url(value)
        if error:
            self.url_field.error = tr._(error)
            self.app.page.update()
            return
        session = self.app.session
        uid = session.metadata.get("keystore_uid") if session.is_usable else None
        secret = session.metadata.get("keystore_secret") if session.is_usable else None
        proxy = self.app.get_gateway_proxy(value)
        self.test_progress.visible, self.test_result.visible = True, False
        self.app.page.update()

        def _show(text, ok):
            self.test_progress.visible = False
            self.test_result.value, self.test_result.visible = text, True
            self.test_result.color = ft.Colors.GREEN_800 if ok else ft.Colors.ERROR
            self.app.page.update()

        def _error(exc):
            msgid = gateway_error_msgid(exc)
            if msgid is None:
                self.test_progress.visible = False
                return False
            _show(tr._(msgid), False)
            return True

        self.app.run_quiet(lambda: test_gateway_connection(proxy, uid, secret),
                           lambda _: _show(tr._("Gateway reachable"), True), _error)

    def _on_auto_change(self, e):
        self.app.auto_status_check = bool(self.auto_switch.value)
