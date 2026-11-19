"""Danger zone (06 §7 "Destroy authenticator…"): warnings, Back up first, typed confirmation, OI-19 guard,
then the current authenticator is forgotten and startup detection runs again."""
import logging

import flet as ft

from ..app_base import Screen
from ..authenticator_services import destroy_authenticator, ServiceError
from ..authenticator_session import RemoteState
from ..i18n import tr
from ..widgets import top_bar
from .common import banner
from .sheets import BackupSheet

logger = logging.getLogger(__name__)


class DangerZoneScreen(Screen):
    name = "danger_zone"
    parent_screen = "shell"

    @property
    def expected_confirmation(self):
        """Exact owner name (case-sensitive); the translated word DELETE when the owner is empty."""
        return self.app.session.metadata.get("keystore_owner") or tr._("DELETE")

    def build(self):
        app, session = self.app, self.app.session
        expected = self.expected_confirmation
        self.confirm_field = ft.TextField(label=tr.f("Type {owner} to confirm", owner=expected),
                                          on_change=self._on_change)
        self.destroy_button = ft.FilledButton(
            tr._("Destroy"), icon=ft.Icons.DELETE_FOREVER, disabled=True,
            style=ft.ButtonStyle(  # Keep the Material disabled look until the confirmation matches
                bgcolor={ft.ControlState.DISABLED: ft.Colors.with_opacity(0.12, ft.Colors.ON_SURFACE),
                         ft.ControlState.DEFAULT: ft.Colors.ERROR},
                color={ft.ControlState.DISABLED: ft.Colors.with_opacity(0.38, ft.Colors.ON_SURFACE),
                       ft.ControlState.DEFAULT: ft.Colors.ON_ERROR}),
            on_click=lambda e: app.guarded(self.destroy)())
        controls = [banner(tr._("Beware, this might make encrypted data using these keys impossible to decrypt."))]
        if session.effective_state == RemoteState.PUBLISHED:
            controls.append(ft.Text(tr._("This authenticator is published: people who chose you as Key Guardian will "
                                         "no longer get your approval.")))
        if not app.is_backed_up:
            controls.append(ft.OutlinedButton(tr._("Back up first"), icon=ft.Icons.SAVE_ALT,
                                              on_click=lambda e: app.guarded(self.backup_first)()))
        controls += [self.confirm_field, ft.Row([self.destroy_button], alignment=ft.MainAxisAlignment.END)]
        return ft.ListView(expand=True, padding=8, spacing=16, controls=controls)

    def build_appbar(self):
        return top_bar(self.app, tr._("Danger zone"), back=True)

    def on_enter(self):
        self.confirm_field.value = ""

    def _on_change(self, e):
        self.destroy_button.disabled = (self.confirm_field.value or "") != self.expected_confirmation
        self.app.page.update()

    def backup_first(self):
        BackupSheet(self.app, on_done=lambda path: self.app.refresh_screen(self.name)).show()

    def destroy(self):
        if (self.confirm_field.value or "") != self.expected_confirmation:
            return
        app = self.app
        authenticator_dir = app.session.authenticator_dir

        def _done(_):
            app.forget_current()  # 06 §7: current_* cleared, then detection again
            app.toast(tr._("Authenticator destroyed"))
            app.restart_detection()

        def _error(exc):
            if isinstance(exc, ServiceError):  # OI-19 guard
                app.show_dialog(tr._("Failure"), tr._(exc.msgid))
                return True
            if isinstance(exc, OSError):
                app.show_dialog(tr._("Failure"), tr.f("Deletion failed: {error}", error=exc))
                return True
            return False

        app.run_in_background(lambda: destroy_authenticator(authenticator_dir), _done, _error)
