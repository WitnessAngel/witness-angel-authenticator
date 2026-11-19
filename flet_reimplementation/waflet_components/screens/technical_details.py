"""Technical details page (06 §7): replaces the 1.5 information text and Publish report."""
import flet as ft

from ..app_base import Screen
from ..authenticator_session import RemoteState
from ..formatting import format_keypair_label, format_utc_datetime_label
from ..i18n import tr
from ..widgets import top_bar
from .common import REMOTE_CHIPS, key_value_rows, out_of_sync_details, remote_state_chip, location_chip_text


class TechnicalDetailsScreen(Screen):
    name = "technical_details"
    parent_screen = "shell"

    def build(self):
        app, session = self.app, self.app.session
        metadata = session.metadata
        uid = session.keystore_uid or "-"
        created = metadata.get("keystore_creation_datetime")
        state = session.remote_state
        remote = [remote_state_chip(state)] if state in REMOTE_CHIPS else []
        if state in (RemoteState.OFFLINE, RemoteState.CHECKING) and session.last_known_state:
            remote.append(remote_state_chip(session.last_known_state, greyed=True))
        checked = format_utc_datetime_label(session.checked_at, show_time=True) if session.checked_at else tr._("Never")
        keypairs = ft.Column(spacing=2, controls=[
            ft.Text(format_keypair_label(k["key_algo"], k["keychain_uid"], k["private_key_present"]), selectable=True,
                    color=None if k["private_key_present"] else ft.Colors.ERROR, font_family="monospace", size=13)
            for k in session.keypairs] or [ft.Text("-")])
        controls = [
            ft.Text(tr._("Authenticator ID"), theme_style=ft.TextThemeStyle.TITLE_SMALL),
            ft.Row([ft.Text(uid, selectable=True, font_family="monospace", expand=True),
                    ft.IconButton(ft.Icons.COPY, tooltip=tr._("Copy"),
                                  on_click=lambda e: app.copy_to_clipboard(uid, "Authenticator ID copied"))]),
            key_value_rows([
                (tr._("Location"), location_chip_text(app, session.location or {})),
                (tr._("Path"), str(session.authenticator_dir or "-")),
                (tr._("Creation date"), format_utc_datetime_label(created, show_time=True) if created else tr._("Unknown")),
                (tr._("Gateway"), app.gateway_url),
                (tr._("Last check"), checked),
                (tr._("Version"), app.program_version),
            ]),
            ft.Text(tr._("Keypairs"), theme_style=ft.TextThemeStyle.TITLE_SMALL), keypairs,
            ft.Text(tr._("Remote status"), theme_style=ft.TextThemeStyle.TITLE_SMALL), ft.Row(remote, wrap=True)]
        if session.exceeding_keys or session.missing_keys:
            controls.append(ft.Text(out_of_sync_details(session.exceeding_keys, session.missing_keys), selectable=True))
        return ft.ListView(expand=True, padding=8, spacing=8, controls=controls)

    def build_appbar(self):
        return top_bar(self.app, tr._("Technical details"), back=True)
