""""My authenticator" pane of the shell (06 §5.2, §3, §7): top bar with location chip, Refresh and ⋮ menu,
requests / identity / publication cards, health line, error states. State comes from `app.session`."""
import flet as ft

from ..authenticator_services import MissingPrivateKeysError, NoKeypairError
from ..authenticator_session import LocalState, RemoteState
from ..formatting import (
    format_utc_datetime_label, format_relative_time, plural, owner_initials, shorten_uid,
)
from ..i18n import tr
from ..widgets import icon_action
from .common import (
    remote_state_chip, card, muted, location_chip_text, GATEWAY_ERROR_MSGID, FOREIGN_SECRET_MSGID, NO_SECRET_MSGID,
)
from .sheets import (
    CheckPassphraseSheet, BackupSheet, confirm_publication, share_authenticator_id, show_out_of_sync_details,
)

ERROR_MESSAGES = {
    "usb_missing": "Your USB key is not connected",
    "folder_missing": "The folder of your authenticator was not found",
}
CORRUPTED_MSGID = "The authenticator data in this location is damaged"


class DashboardPane:
    """Built by the shell; every build reads the session, so a rebuild shows the latest state."""

    def __init__(self, app):
        self.app = app

    @property
    def session(self):
        return self.app.session

    # ------------------------------------------------------------ top bar and menu

    def title_text(self):
        return self.session.metadata.get("keystore_owner") or tr._("My authenticator")

    def build_appbar(self):
        session = self.session
        location = session.location or {}
        self.location_chip = ft.TextButton(
            location_chip_text(self.app, location) if location else tr._("Switch authenticator"),
            icon=ft.Icons.ARROW_DROP_DOWN, tooltip=tr._("Switch authenticator"),
            on_click=lambda e: self.app.guarded(self.app.open_switch_sheet)())
        title = ft.Column([ft.Text(self.title_text() if session.is_usable else tr._("My authenticator"),
                                   theme_style=ft.TextThemeStyle.TITLE_LARGE, max_lines=1,
                                   overflow=ft.TextOverflow.ELLIPSIS),
                           self.location_chip], spacing=0, tight=True)
        actions = []
        if session.is_usable:
            actions.append(icon_action(ft.Icons.REFRESH, "Refresh", lambda e: self.app.guarded(self.refresh)()))
        actions.append(self.build_menu())
        return ft.AppBar(title=title, toolbar_height=72, actions=actions, automatically_imply_leading=False)

    def menu_items(self):
        """06 §7 order; Restore never for an initialized location; Destroy never for damaged data (OI-64)."""
        usable = self.session.is_usable
        item = lambda icon, msgid, handler, color=None: ft.PopupMenuItem(
            content=ft.Row([ft.Icon(icon, color=color), ft.Text(tr._(msgid), color=color)]),
            on_click=lambda e: self.app.guarded(handler)())
        items = []
        if usable:
            items += [item(ft.Icons.PASSWORD, "Check passphrase", self.open_check),
                      item(ft.Icons.SAVE_ALT, "Back up", self.open_backup),
                      item(ft.Icons.INFO_OUTLINE, "Technical details", lambda: self.app.go("technical_details")),
                      ft.PopupMenuItem()]
        items += [item(ft.Icons.SETTINGS_OUTLINED, "Settings", lambda: self.app.go("settings")),
                  item(ft.Icons.HELP_OUTLINE, "Help", lambda: self.app.go("help")),
                  item(ft.Icons.INFO_OUTLINED, "About", self.show_about)]
        if usable:
            items += [ft.PopupMenuItem(),
                      item(ft.Icons.DELETE_FOREVER_OUTLINED, "Destroy authenticator…", lambda: self.app.go("danger_zone"),
                           color=ft.Colors.ERROR)]
        return items

    def build_menu(self):
        self.menu = ft.PopupMenuButton(icon=ft.Icons.MORE_VERT, tooltip=tr._("More options"), items=self.menu_items())
        return self.menu

    # ------------------------------------------------------------ body

    def build(self):
        session = self.session
        if session.local_state in (LocalState.CORRUPTED, LocalState.UNAVAILABLE):
            return self.build_error_state()
        self.requests_card = self.build_requests_card()
        self.identity_card = self.build_identity_card()
        self.publication_card = self.build_publication_card()
        cards = [self.identity_card, self.publication_card, self.requests_card]
        if session.effective_state == RemoteState.PUBLISHED and session.pending_count > 0:
            cards = [self.requests_card, self.identity_card, self.publication_card]
        self.health_line = self.build_health_line()
        return ft.ListView(expand=True, padding=12, spacing=8, controls=[
            ft.Container(ft.Column([*cards, self.health_line], spacing=8), alignment=ft.Alignment.TOP_CENTER)])

    def build_error_state(self):
        session = self.session
        if session.local_state == LocalState.CORRUPTED:
            icon, message = ft.Icons.BROKEN_IMAGE_OUTLINED, tr._(CORRUPTED_MSGID)
        else:
            icon = ft.Icons.USB_OFF if session.status.get("reason") == "usb_missing" else ft.Icons.FOLDER_OFF_OUTLINED
            message = tr._(ERROR_MESSAGES.get(session.status.get("reason"), "The folder of your authenticator was not found"))
        self.error_message = message
        return ft.Container(expand=True, alignment=ft.Alignment.CENTER, padding=24, content=ft.Column(
            tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=16, controls=[
                ft.Icon(icon, size=72, color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Text(message, theme_style=ft.TextThemeStyle.TITLE_MEDIUM, text_align=ft.TextAlign.CENTER),
                ft.Row([ft.OutlinedButton(tr._("Retry"), icon=ft.Icons.REFRESH,
                                          on_click=lambda e: self.app.guarded(self.app.reload_current)()),
                        ft.FilledButton(tr._("Switch authenticator"), icon=ft.Icons.SWAP_HORIZ,
                                        on_click=lambda e: self.app.guarded(self.app.open_switch_sheet)())],
                       alignment=ft.MainAxisAlignment.CENTER, wrap=True)]))

    def build_requests_card(self):
        session = self.session
        state = session.effective_state
        if session.remote_state == RemoteState.NO_SECRET or not session.has_secret:
            return card(muted(tr._(NO_SECRET_MSGID)), title=tr._("Requests"))
        if state in (RemoteState.PUBLISHED, RemoteState.OUT_OF_SYNC):
            count = session.pending_count
            controls = []
            if count:
                controls.append(ft.Text(plural(count, "1 pending request", "{n} pending requests"),
                                        theme_style=ft.TextThemeStyle.HEADLINE_SMALL))
                controls.append(ft.FilledButton(tr._("Review"), icon=ft.Icons.INBOX,
                                                on_click=lambda e: self.app.guarded(self.review)()))
            else:
                controls.append(ft.Text(tr._("No pending request"), theme_style=ft.TextThemeStyle.TITLE_MEDIUM))
            if session.checked_at:
                controls.append(muted(tr.f("Checked {time}", time=format_relative_time(session.checked_at))))
            if session.remote_state == RemoteState.CHECKING:
                controls.append(ft.ProgressBar())
            return card(*controls, title=tr._("Requests"))
        if session.remote_state in (RemoteState.CHECKING, None):
            return card(ft.ProgressBar(), title=tr._("Requests"))
        return card(muted(tr._("Once published, the requests of people who need your approval will appear here.")),
                    title=tr._("Requests"))

    def build_identity_card(self):
        session = self.session
        metadata = session.metadata
        owner = metadata.get("keystore_owner") or tr._("Unknown")
        created = metadata.get("keystore_creation_datetime")
        uid = session.keystore_uid
        return card(
            ft.Row([ft.CircleAvatar(content=ft.Text(owner_initials(metadata.get("keystore_owner")))),
                    ft.Column([ft.Text(owner, theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
                               muted(tr._("Authenticator ID") + tr._(": ") + shorten_uid(uid))],
                              spacing=2, tight=True, expand=True)]),
            ft.Row(wrap=True, controls=[
                ft.OutlinedButton(tr._("Copy"), icon=ft.Icons.COPY,
                                  on_click=lambda e: self.app.guarded(self.copy_id)()),
                ft.OutlinedButton(tr._("Share"), icon=ft.Icons.SHARE,
                                  on_click=lambda e: self.app.guarded(share_authenticator_id)(self.app))]),
            muted(tr.f("Created on {date}", date=format_utc_datetime_label(created) if created else tr._("Unknown"))))

    def build_publication_card(self):
        session = self.session
        state = session.remote_state or RemoteState.CHECKING
        chips = [remote_state_chip(state)]
        if state in (RemoteState.OFFLINE, RemoteState.CHECKING) and session.last_known_state:
            chips.append(remote_state_chip(session.last_known_state, greyed=True))
        controls = [ft.Row(chips, wrap=True)]
        refusal = None
        if session.local_state == LocalState.KEYS_INCOMPLETE:  # From the probe, no disk access on the UI thread
            refusal = (MissingPrivateKeysError if session.keypairs else NoKeypairError).msgid
        if state == RemoteState.NOT_PUBLISHED:
            if refusal:  # KEYS_INCOMPLETE: explanation instead of the button (06 §5.2, OI-28/32)
                controls += [ft.Text(tr._(refusal)),
                             ft.TextButton(tr._("Check passphrase"), on_click=lambda e: self.app.guarded(self.open_check)())]
            else:
                controls += [ft.Text(tr._("Publish your authenticator so that people can choose you as Key Guardian.")),
                             ft.FilledButton(tr._("Publish"), icon=ft.Icons.PUBLISH,
                                             on_click=lambda e: self.app.guarded(confirm_publication)(self.app))]
        elif state == RemoteState.PUBLISHED:
            controls += [ft.Text(tr._("People can now choose you as Key Guardian with your Authenticator ID.")),
                         ft.OutlinedButton(tr._("Copy ID"), icon=ft.Icons.COPY,
                                           on_click=lambda e: self.app.guarded(self.copy_id)())]
        elif state == RemoteState.OUT_OF_SYNC:
            controls += [ft.Text(tr._("An inconsistency has been detected between the local and remote authenticator.")),
                         ft.TextButton(tr._("Show details"),
                                       on_click=lambda e: self.app.guarded(show_out_of_sync_details)(self.app))]
        elif state == RemoteState.FOREIGN_SECRET:
            controls.append(ft.Text(tr._(FOREIGN_SECRET_MSGID)))
        elif state == RemoteState.NO_SECRET:
            controls.append(ft.Text(tr._(NO_SECRET_MSGID)))
        elif state == RemoteState.OFFLINE:
            controls += [ft.Text(tr._(GATEWAY_ERROR_MSGID)),
                         ft.OutlinedButton(tr._("Retry"), icon=ft.Icons.REFRESH,
                                           on_click=lambda e: self.app.guarded(self.refresh)())]
        elif state == RemoteState.DISABLED:
            controls.append(ft.OutlinedButton(tr._("Check now"), icon=ft.Icons.REFRESH,
                                              on_click=lambda e: self.app.guarded(self.refresh)()))
        return card(*controls, title=tr._("Publication"))

    def build_health_line(self):
        keypairs = self.session.keypairs
        missing = sum(1 for k in keypairs if not k["private_key_present"])
        if missing or not keypairs:
            text = ft.Row([ft.Icon(ft.Icons.WARNING_AMBER, color=ft.Colors.ERROR, size=18),
                           ft.Text(tr.f("{m} of {n} private keys are missing", m=missing, n=len(keypairs)),
                                   color=ft.Colors.ERROR, size=13)], tight=True)
        else:
            text = ft.Row([ft.Icon(ft.Icons.VERIFIED_OUTLINED, size=18, color=ft.Colors.ON_SURFACE_VARIANT),
                           muted(tr.f("{n} keys, all usable", n=len(keypairs)))], tight=True)
        controls = [text]
        if not self.app.is_backed_up:
            controls.append(ft.Row([ft.Icon(ft.Icons.BACKUP_OUTLINED, size=18, color=ft.Colors.ON_SURFACE_VARIANT),
                                    muted(tr._("Not backed up yet")),
                                    ft.TextButton(tr._("Back up"), on_click=lambda e: self.app.guarded(self.open_backup)())],
                                   tight=True))
        return ft.Container(padding=ft.Padding.symmetric(horizontal=8), content=ft.Column(controls, spacing=0))

    # ------------------------------------------------------------ actions

    def refresh(self):
        """Manual refresh: re-probe the location, then a full remote check (bypasses the cache)."""
        self.app.reload_current(trigger="manual")

    def review(self):
        self.app.screens["shell"].select_tab(1)

    def copy_id(self):
        self.app.copy_to_clipboard(self.session.keystore_uid, "Authenticator ID copied")

    def open_check(self):
        return CheckPassphraseSheet(self.app).show()

    def open_backup(self):
        return BackupSheet(self.app).show()

    def show_about(self):
        version = "Authenticator v%s by Witness Angel" % self.app.program_version  # Untranslated, as 1.5
        self.app.show_dialog(tr._("About"), content=ft.Column(tight=True, controls=[
            ft.Text(version, weight=ft.FontWeight.BOLD),
            ft.Text(tr._("Licence: GNU GPL v2 or later")),
            ft.TextButton("witnessangel.com", url="https://witnessangel.com/en/authenticator-application/")]))
