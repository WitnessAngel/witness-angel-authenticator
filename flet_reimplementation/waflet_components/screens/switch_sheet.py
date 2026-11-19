"""Switch authenticator (06 §5.3): every candidate location with what its probe found, "Current" marker,
"Choose another folder…", Rescan, desktop USB hot-plug polling, Create/Restore here for empty locations."""
import logging
import threading
from pathlib import Path

import flet as ft

from ..authenticator_session import LocalState, probe_locations
from ..i18n import tr
from ..storage import is_folder_accessible, LocationType
from ..widgets import pick_path
from .common import format_location_texts, probe_summary, location_icon, chip, muted

logger = logging.getLogger(__name__)


def device_signature(authdevices):
    return sorted((str(d.get("partition_mountpoint")), str(d.get("authenticator_dir"))) for d in authdevices)


class SwitchSheet:
    poll_interval = 3.0  # Seconds between USB rescans while open (desktop, D5)

    def __init__(self, app, startup=False):
        self.app, self.startup = app, startup
        self.candidates = []
        self.probing = False
        self.message = None
        self._stop_event = threading.Event()
        self._poll_thread = None
        self._device_signature = None

    # ------------------------------------------------------------ layout

    def show(self, candidates=None):
        app = self.app
        self.rows = ft.Column(spacing=0, tight=True)
        self.progress = ft.ProgressBar(visible=False)
        self.message_area = ft.Column(tight=True, visible=False)
        title = tr._("Which authenticator do you use?") if self.startup else tr._("Switch authenticator")
        content = ft.Column(tight=True, controls=[self.progress, self.rows, self.message_area])
        actions = [ft.TextButton(tr._("Rescan"), icon=ft.Icons.REFRESH, on_click=lambda e: app.guarded(self.rescan)())]
        if not self.startup:
            actions.insert(0, ft.TextButton(tr._("Close"), on_click=lambda e: app.close_dialog()))
        self.sheet = app.show_sheet(title, content, actions=actions, dismissible=not self.startup, on_close=self.stop)
        if candidates is not None:
            self.render(candidates)
        else:
            self.rescan()
        if app.platform == "desktop":
            self.start_polling()
        return self.sheet

    def render(self, candidates=None):
        if candidates is not None:
            self.candidates = candidates
            self._device_signature = device_signature([c["authdevice"] for c in candidates if c.get("authdevice")])
        self.probing = False
        self.progress.visible = False
        current_dir = self.app.session.authenticator_dir if self.app.session.location else None
        rows = []
        for candidate in self.candidates:
            primary, _secondary = format_location_texts(candidate)
            is_current = current_dir is not None and candidate.get("authenticator_dir") == current_dir
            rows.append(ft.ListTile(
                leading=ft.Icon(location_icon(candidate)), title=ft.Text(primary),
                subtitle=ft.Text(probe_summary(candidate)),
                trailing=chip(tr._("Current"), ft.Icons.CHECK, "success") if is_current else None,
                on_click=lambda e, c=candidate: self.app.guarded(self.choose)(c)))
        rows.append(ft.ListTile(leading=ft.Icon(ft.Icons.CREATE_NEW_FOLDER_OUTLINED),
                                title=ft.Text(tr._("Choose another folder…")),
                                on_click=lambda e: self.app.guarded(self.choose_folder)()))
        self.rows.controls = rows
        self.app.page.update()

    def show_message(self, text, actions=()):
        self.message = text
        self.message_area.controls = [ft.Divider(), ft.Text(text), ft.Row(list(actions), wrap=True)]
        self.message_area.visible = True
        self.app.page.update()

    # ------------------------------------------------------------ probing

    def _probe(self):
        app = self.app
        return probe_locations(app.storage_roots, app.custom_folder, app.list_authdevices())

    def rescan(self):
        self.probing = True
        self.progress.visible = True
        self.app.page.update()
        self.app.run_quiet(self._probe, self.render)

    def start_polling(self):
        """Desktop hot-plug: re-list USB drives every `poll_interval` seconds until the sheet closes."""
        self._stop_event.clear()

        def _loop():
            while not self._stop_event.wait(self.poll_interval):
                self.app.run_quiet(self.app.list_authdevices, self._on_devices)

        self._poll_thread = threading.Thread(target=_loop, name="wa-usb-poll", daemon=True)
        self._poll_thread.start()

    def _on_devices(self, authdevices):
        if self._stop_event.is_set():
            return
        if device_signature(authdevices) != self._device_signature:
            self.rescan()

    def stop(self):
        self._stop_event.set()

    @property
    def polling(self):
        return self._poll_thread is not None and self._poll_thread.is_alive()

    # ------------------------------------------------------------ actions

    def choose(self, candidate):
        state = candidate["local_state"]
        if state in LocalState.USABLE:
            self.app.close_dialog()
            self.app.selected_revelation_request = None
            self.app.set_current(candidate, trigger="launch" if self.startup else "switch")
            self.app.go(self.app.shell_screen)
            return
        if candidate["location_type"] == LocationType.CUSTOM_FOLDER and not candidate.get("custom_folder"):
            self.choose_folder()
            return
        if state == LocalState.NONE:  # Empty, valid location
            self.show_message(tr._("No authenticator here."), actions=[
                ft.FilledButton(tr._("Create here"), on_click=lambda e: self.app.guarded(self.create_here)(candidate)),
                ft.OutlinedButton(tr._("Restore a backup here"),
                                  on_click=lambda e: self.app.guarded(self.restore_here)(candidate))])
            return
        self.show_message(probe_summary(candidate))  # Damaged or invalid: no switch, the reason is shown

    def create_here(self, candidate):
        self.app.close_dialog()
        self.app.screens[self.app.wizard_screen].start_create_at(candidate)

    def restore_here(self, candidate):
        self.app.close_dialog()
        self.app.screens[self.app.wizard_screen].start_restore_at(candidate)

    def choose_folder(self):
        roots = self.app.storage_roots
        start = self.app.custom_folder
        start = Path(start) if start and is_folder_accessible(start) else (roots.external_app_root or roots.home_dir)
        if not is_folder_accessible(start):
            self.app.toast(tr._("External storage is not accessible"))
            return
        sheet_open = self.app.current_dialog is self.sheet

        def _selected(folder):
            self.app.custom_folder = str(folder)
            reopened = SwitchSheet(self.app, startup=self.startup)  # The picker replaced the sheet: reopen it
            self.app.switch_sheet = reopened
            reopened.show()

        if sheet_open and not self.app.is_mobile:
            self.app.close_dialog()  # The in-app browser is a dialog too
        def _cancelled():
            if self.startup:  # Never leave the startup choice without a sheet
                self.app.switch_sheet = SwitchSheet(self.app, startup=True)
                self.app.switch_sheet.show()

        pick_path(self.app, start, _selected, select_folders=True, on_cancel=_cancelled)
