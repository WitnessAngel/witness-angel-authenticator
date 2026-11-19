"""Welcome wizard (06 §5.1, design D4): a standalone view whose steps are internal state.

Paths: create (location -> name -> passphrase -> safety -> generating -> ready), restore (ZIP -> target ->
restored) and existing (candidate list). Back moves to the previous step and is ignored while keys are
generated (OI-12). The passphrase lives in memory only until generation starts.
"""
import logging
from pathlib import Path

import flet as ft

from ..app_base import Screen
from ..authenticator_services import (
    validate_creation_form, create_authenticator, import_authenticator, GENERATED_KEYS_COUNT, ServiceError,
    MAX_WA_CHARFIELD_LENGTH, PASSPHRASE_MIN_LENGTH,
)
from ..authenticator_session import (
    LocalState, probe_locations, probe_location, validate_owner, validate_passphrase_step,
)
from ..i18n import tr
from ..storage import LocationType, is_folder_accessible
from ..widgets import passphrase_field, language_selector, pick_path
from .common import format_location_texts, probe_summary, location_icon, muted, card, banner, location_chip_text
from .sheets import confirm_publication, BackupSheet, CheckPassphraseSheet

logger = logging.getLogger(__name__)

STRETCH = ft.CrossAxisAlignment.STRETCH  # Full-width fields, so that errors and helpers are not cut
CREATE_STEPS = ("location", "name", "passphrase", "safety", "generating", "ready")
RESTORE_STEPS = ("restore_pick", "restore_location", "restored")
STEP_TITLES = {
    "location": "Where to keep it", "name": "Your name", "passphrase": "Passphrase", "safety": "Before you continue",
    "generating": "Generating", "ready": "Your authenticator is ready", "restore_pick": "Restore from a backup",
    "restore_location": "Where to restore it", "restored": "Backup restored", "existing": "I already have one",
}


class WizardScreen(Screen):
    name = "wizard"
    keypair_count = GENERATED_KEYS_COUNT

    def __init__(self, app):
        super().__init__(app)
        self.reset()

    def reset(self):
        self.step = "welcome"
        self.history = []
        self.path = None
        self.location = None  # Probed target location
        self.preset_location = False
        self.origin = None  # "shell" when opened over a usable authenticator
        self.owner = self.hint = self.passphrase = self.confirmation = ""
        self.touched = set()
        self.acknowledged = False
        self.generating = False
        self.failed = False
        self.progress_label = ""
        self.progress_value = 0
        self.candidates = None
        self.probing = False
        self.archive = None
        self.error = None
        self.preselect_custom = False

    # ------------------------------------------------------------ entry points

    def _origin(self):
        return self.app.shell_screen if self.app.session.is_usable else None

    def start_create_at(self, location):
        """Switch sheet "Create here" / existing path "Create one here?": name step, location preset."""
        origin = self._origin()
        self.reset()
        self.origin, self.path, self.location, self.preset_location = origin, "create", location, True
        self.step = "name"
        self.app.go(self.name)

    def start_restore_at(self, location):
        origin = self._origin()
        self.reset()
        self.origin, self.path, self.location, self.preset_location = origin, "restore", location, True
        self.step = "restore_pick"
        self.app.go(self.name)

    # ------------------------------------------------------------ step machine

    def goto(self, step, remember=True):
        if remember:
            self.history.append(self.step)
        self.step = step
        self.error = None
        if step in ("location", "restore_location", "existing"):
            self.candidates = None
        self.app.refresh_screen(self.name)

    def can_go_back(self):
        return not self.generating  # OI-12

    def on_back(self):
        if self.generating:
            return True  # Ignored during generation
        if self.step in ("ready", "restored"):
            self.app.go(self.app.shell_screen)
            return True
        if self.history:
            self.step = self.history.pop()
            self.error = None
            self.app.refresh_screen(self.name)
            return True
        if self.origin:
            self.app.go(self.origin)
            return True
        if self.step != "welcome":
            self.reset()
            self.app.refresh_screen(self.name)
            return True
        return False  # Welcome step on first launch: let the OS handle it

    def on_language_change(self):
        pass  # Rebuilt by the app with the stored field values

    # ------------------------------------------------------------ layout

    def build_appbar(self):
        if self.step == "welcome":
            return None
        back = ft.IconButton(ft.Icons.ARROW_BACK, tooltip=tr._("Back"), disabled=self.generating,
                             on_click=lambda e: self.app.guarded(self.on_back)())
        return ft.AppBar(title=ft.Text(tr._(STEP_TITLES.get(self.step, ""))), leading=back,
                         automatically_imply_leading=False)

    def build(self):
        builder = getattr(self, "build_" + self.step)
        body = builder()
        steps = CREATE_STEPS if self.path == "create" else RESTORE_STEPS if self.path == "restore" else ()
        header = []
        if self.step in steps:
            header.append(ft.ProgressBar(value=(steps.index(self.step) + 1) / len(steps)))
        centred = ft.ResponsiveRow(alignment=ft.MainAxisAlignment.CENTER, controls=[  # Readable width on desktops
            ft.Container(body, col={"xs": 12, "md": 10, "lg": 7, "xl": 6})])
        return ft.Column(expand=True, controls=[*header, ft.ListView(expand=True, padding=12, controls=[centred])])

    def nav_row(self, next_label=None, on_next=None, enabled=True):
        self.next_button = ft.FilledButton(next_label or tr._("Next"), disabled=not enabled,
                                           on_click=lambda e: self.app.guarded(on_next)())
        return ft.Row([ft.TextButton(tr._("Back"), on_click=lambda e: self.app.guarded(self.on_back)()),
                       self.next_button], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)

    # ------------------------------------------------------------ step 0: welcome

    def build_welcome(self):
        def choice(icon, title, subtitle, handler, recommended=False):
            title_row = [ft.Text(title, theme_style=ft.TextThemeStyle.TITLE_MEDIUM)]
            if recommended:
                title_row.append(ft.Container(ft.Text(tr._("Recommended"), size=12, color=ft.Colors.ON_PRIMARY),
                                              bgcolor=ft.Colors.PRIMARY, border_radius=10,
                                              padding=ft.Padding.symmetric(horizontal=8, vertical=2)))
            return ft.Card(content=ft.ListTile(
                leading=ft.Icon(icon), title=ft.Row(title_row, wrap=True), subtitle=ft.Text(subtitle),
                on_click=lambda e: self.app.guarded(handler)()))

        self.choices = [
            choice(ft.Icons.ADD_CIRCLE_OUTLINE, tr._("Create a new authenticator"),
                   tr._("Generate your keys, protected by a passphrase"), self.choose_create, recommended=True),
            choice(ft.Icons.RESTORE, tr._("Restore from a backup"), tr._("Use a ZIP archive exported earlier"),
                   self.choose_restore),
            choice(ft.Icons.USB, tr._("I already have one"), tr._("On a USB key or in a folder"), self.choose_existing),
        ]
        return ft.Column(spacing=16, controls=[
            ft.Row([language_selector(self.app)], alignment=ft.MainAxisAlignment.END),
            ft.Icon(ft.Icons.SHIELD_OUTLINED, size=64, color=ft.Colors.PRIMARY),
            ft.Text(tr._("Welcome to Witness Angel Authenticator"), theme_style=ft.TextThemeStyle.HEADLINE_SMALL),
            ft.Text(tr._("As a Key Guardian, you help protect recordings: nobody can decrypt them without your approval.")),
            *self.choices])

    def choose_create(self):
        self.path = "create"
        self.goto("location")

    def choose_restore(self):
        self.path = "restore"
        self.goto("restore_pick")

    def choose_existing(self):
        self.path = "existing"
        self.goto("existing")

    # ------------------------------------------------------------ location cards (create, restore, existing)

    def ensure_probe(self):
        if self.candidates is None and not self.probing:
            self.probing = True
            app = self.app

            def _done(candidates):
                self.probing = False
                self.candidates = candidates
                if self.location is not None:  # Keep the selection up to date
                    self.location = next((c for c in candidates
                                          if c.get("authenticator_dir") == self.location.get("authenticator_dir")), None)
                elif self.preselect_custom:
                    self.location = next((c for c in candidates if c["location_type"] == LocationType.CUSTOM_FOLDER
                                          and c["local_state"] == LocalState.NONE), None)
                self.preselect_custom = False
                if app.stack and app.stack[-1] == self.name:
                    app.refresh_screen(self.name)

            def _error(exc):
                self.probing = False
                return False

            app.run_quiet(lambda: probe_locations(app.storage_roots, app.custom_folder, app.list_authdevices()),
                          _done, _error)

    def location_cards(self, mode):
        """`mode`: "create" (empty valid selectable, occupied -> Use this one), "restore" (empty valid only),
        "existing" (authenticators selectable, empty -> Create one here?)."""
        self.ensure_probe()
        if self.candidates is None:
            return [ft.ProgressBar(), muted(tr._("Looking for your authenticator…"))]
        cards = []
        for candidate in self.candidates:
            if candidate["location_type"] == LocationType.CUSTOM_FOLDER and not candidate.get("custom_folder"):
                continue  # Only reachable through "Other folder…"
            cards.append(self.location_card(candidate, mode))
        cards.append(ft.Card(content=ft.ListTile(
            leading=ft.Icon(ft.Icons.CREATE_NEW_FOLDER_OUTLINED),
            title=ft.Text(tr._("Other folder…") if mode != "existing" else tr._("Choose another folder…")),
            on_click=lambda e: self.app.guarded(self.choose_other_folder)())))
        return cards

    def location_card(self, candidate, mode):
        state = candidate["local_state"]
        primary, secondary = format_location_texts(candidate)
        summary = probe_summary(candidate)
        selected = self.location is not None and self.location.get("authenticator_dir") == candidate.get("authenticator_dir")
        usable, empty = state in LocalState.USABLE, state == LocalState.NONE
        subtitle = [ft.Text(secondary, size=12)]
        trailing = None
        on_click = None
        if mode == "create":
            if usable:
                subtitle.append(ft.Text(summary))
                trailing = ft.FilledTonalButton(tr._("Use this one"), on_click=lambda e: self.app.guarded(self.use_existing)(candidate))
            elif empty:
                on_click = lambda e: self.app.guarded(self.select_location)(candidate)
            else:
                subtitle.append(ft.Text(summary, color=ft.Colors.ERROR))
        elif mode == "restore":
            if empty:
                on_click = lambda e: self.app.guarded(self.select_location)(candidate)
            else:
                subtitle.append(ft.Text(summary, color=None if usable else ft.Colors.ERROR))
        else:  # existing
            subtitle.append(ft.Text(summary, color=ft.Colors.ERROR if not (usable or empty) else None))
            if usable:
                on_click = lambda e: self.app.guarded(self.use_existing)(candidate)
            elif empty:
                on_click = lambda e: self.app.guarded(self.ask_create_here)(candidate)
        title = [ft.Text(primary, theme_style=ft.TextThemeStyle.TITLE_SMALL)]
        if mode == "create" and candidate["location_type"] == LocationType.USER_PROFILE:
            title.append(ft.Text(tr._("Recommended"), size=12, color=ft.Colors.PRIMARY))
        return ft.Card(content=ft.ListTile(
            leading=ft.Icon(ft.Icons.RADIO_BUTTON_CHECKED if selected else location_icon(candidate)),
            title=ft.Row(title, wrap=True), subtitle=ft.Column(subtitle, spacing=2, tight=True), trailing=trailing,
            selected=selected, disabled=on_click is None and trailing is None, on_click=on_click))

    def select_location(self, candidate):
        self.location = candidate
        self.app.refresh_screen(self.name)

    def choose_other_folder(self):
        roots = self.app.storage_roots
        start = self.app.custom_folder
        start = Path(start) if start and is_folder_accessible(start) else (roots.external_app_root or roots.home_dir)
        if not is_folder_accessible(start):
            self.app.toast(tr._("External storage is not accessible"))
            return

        def _selected(folder):
            self.app.custom_folder = str(folder)  # Becomes the custom folder, as in 1.5
            self.candidates = None
            self.location = None
            self.preselect_custom = True  # Selected once probed, if it can be chosen
            self.app.refresh_screen(self.name)

        pick_path(self.app, start, _selected, select_folders=True)

    def use_existing(self, candidate):
        self.app.set_current(candidate, trigger="switch")
        self.app.go(self.app.shell_screen)

    def ask_create_here(self, candidate):
        self.app.show_sheet(tr._("No authenticator here. Create one here?"), ft.Text(probe_summary(candidate)), actions=[
            ft.TextButton(tr._("Cancel"), on_click=lambda e: self.app.close_dialog()),
            self.app.action_button(tr._("Create here"), lambda: self._create_here(candidate), primary=True)])

    def _create_here(self, candidate):
        self.path, self.location, self.preset_location = "create", candidate, True
        self.goto("name")

    # ------------------------------------------------------------ create path

    def build_location(self):
        return ft.Column(spacing=8, horizontal_alignment=STRETCH, controls=[
            ft.Text(tr._("Where to keep it"), theme_style=ft.TextThemeStyle.HEADLINE_SMALL),
            *self.location_cards("create"),
            self.nav_row(on_next=lambda: self.goto("name"),
                         enabled=self.location is not None and self.location["local_state"] == LocalState.NONE)])

    def _field_error(self, key, msgid):
        return tr._(msgid) if msgid and key in self.touched else None

    def build_name(self):
        self.owner_field = ft.TextField(
            label=tr._("Your name"), value=self.owner, autofocus=True, max_length=MAX_WA_CHARFIELD_LENGTH,
            helper=tr._("Shown to the people who choose you as Key Guardian"), helper_max_lines=3,
            error_max_lines=3, error=self._field_error("owner", validate_owner(self.owner)),
            on_change=self._on_owner_change, on_submit=lambda e: self.app.guarded(self._name_next)())
        return ft.Column(spacing=12, horizontal_alignment=STRETCH, controls=[
            ft.Text(tr._("Your name"), theme_style=ft.TextThemeStyle.HEADLINE_SMALL),
            self.owner_field,
            self.nav_row(on_next=self._name_next, enabled=validate_owner(self.owner) is None)])

    def _on_owner_change(self, e):
        self.owner = e.control.value or ""
        self.touched.add("owner")
        error = validate_owner(self.owner)
        self.owner_field.error = self._field_error("owner", error)
        self.next_button.disabled = error is not None
        self.app.page.update()

    def _name_next(self):
        if validate_owner(self.owner) is None:
            self.goto("passphrase")

    def passphrase_counter_text(self):
        return tr.f("{n} / 20 characters minimum", n=len(self.passphrase.strip()))

    def build_passphrase(self):
        errors = validate_passphrase_step(self.passphrase, self.confirmation, self.hint)
        self.passphrase_input = passphrase_field(
            autofocus=True, value=self.passphrase, label_msgid="Passphrase",
            error=self._field_error("passphrase", errors.get("passphrase")), on_change=self._on_passphrase_change)
        self.confirmation_input = passphrase_field(
            value=self.confirmation, label_msgid="Confirm the passphrase",
            error=self._field_error("confirmation", errors.get("confirmation")), on_change=self._on_passphrase_change)
        self.counter = ft.Text(self.passphrase_counter_text(), size=12)
        self.hint_input = ft.TextField(
            label=tr._("Passphrase hint"), value=self.hint, max_length=MAX_WA_CHARFIELD_LENGTH,
            helper=tr._("A public reminder; never write the passphrase itself"), helper_max_lines=3,
            error_max_lines=3, error=self._field_error("hint", errors.get("hint")), on_change=self._on_passphrase_change)
        return ft.Column(spacing=12, horizontal_alignment=STRETCH, controls=[
            ft.Text(tr._("Passphrase"), theme_style=ft.TextThemeStyle.HEADLINE_SMALL),
            muted(tr._("A good passphrase is 4 or more unrelated words.")),
            self.passphrase_input, self.counter, self.confirmation_input, self.hint_input,
            self.nav_row(on_next=lambda: self.goto("safety"), enabled=not errors)])

    def _on_passphrase_change(self, e):
        control = e.control
        if control is self.passphrase_input:
            self.passphrase, key = control.value or "", "passphrase"
        elif control is self.confirmation_input:
            self.confirmation, key = control.value or "", "confirmation"
        else:
            self.hint, key = control.value or "", "hint"
        self.touched.add(key)
        self.refresh_passphrase_errors()

    def refresh_passphrase_errors(self):
        errors = validate_passphrase_step(self.passphrase, self.confirmation, self.hint)
        self.passphrase_input.error = self._field_error("passphrase", errors.get("passphrase"))
        self.confirmation_input.error = self._field_error("confirmation", errors.get("confirmation"))
        self.hint_input.error = self._field_error("hint", errors.get("hint"))
        self.counter.value = self.passphrase_counter_text()
        self.next_button.disabled = bool(errors)
        self.app.page.update()
        return errors

    def location_label(self):
        return location_chip_text(self.app, self.location or {}) if self.location else ""

    def build_safety(self):
        valid = not validate_passphrase_step(self.passphrase, self.confirmation, self.hint) and \
            validate_owner(self.owner) is None
        self.ack_checkbox = ft.Checkbox(label=tr._("I have stored my passphrase somewhere safe"), value=self.acknowledged,
                                        on_change=self._on_ack)
        self.create_button = ft.FilledButton(tr._("Create my authenticator"), icon=ft.Icons.VPN_KEY,
                                             disabled=not (self.acknowledged and valid),
                                             on_click=lambda e: self.app.guarded(self.create)())
        self.safety_valid = valid
        summary = card(ft.Text(tr._("Your name") + tr._(": ") + self.owner.strip()),
                       ft.Text(tr._("Location") + tr._(": ") + self.location_label()),
                       ft.Text(tr._("Passphrase hint") + tr._(": ") + self.hint.strip()))
        return ft.Column(spacing=12, horizontal_alignment=STRETCH, controls=[
            ft.Text(tr._("Before you continue"), theme_style=ft.TextThemeStyle.HEADLINE_SMALL), summary,
            banner(tr._("If you forget your passphrase, nobody can recover it, and the recordings that rely on you may "
                        "never be decrypted."), role="warning"),
            self.ack_checkbox,
            ft.Row([ft.TextButton(tr._("Back"), on_click=lambda e: self.app.guarded(self.on_back)()), self.create_button],
                   alignment=ft.MainAxisAlignment.SPACE_BETWEEN)])

    def _on_ack(self, e):
        self.acknowledged = bool(e.control.value)
        self.create_button.disabled = not (self.acknowledged and self.safety_valid)
        self.app.page.update()

    def create(self):
        values, error = validate_creation_form(self.owner, self.passphrase, self.hint)  # Final guard (03 §4.1)
        if error or validate_passphrase_step(self.passphrase, self.confirmation, self.hint) or not self.acknowledged:
            return
        authenticator_dir = self.location["authenticator_dir"]
        self.passphrase = self.confirmation = ""  # Cleared from the fields when generation starts (06 §5.1)
        self.generating, self.failed = True, False
        self.progress_label, self.progress_value = tr._("Preparing…"), 0
        self.goto("generating")
        count = self.keypair_count

        def _progress(percent):
            self.app.call_on_ui(self._set_progress, percent, count)

        def _task():
            return create_authenticator(authenticator_dir, keypair_count=count, progress_callback=_progress, **values)

        self.app.run_in_background(_task, self._created, self._creation_failed)

    def _set_progress(self, percent, count):
        if not self.generating:
            return
        done = max(0, (percent - 10) * count // 90)
        self.progress_value = percent / 100
        self.progress_label = tr.f("Generating key {i} of {n}", i=min(done + 1, count), n=count) if percent < 100 else ""
        if self.app.stack and self.app.stack[-1] == self.name:
            self.app.refresh_screen(self.name)

    def _created(self, _metadata):
        self.generating = False
        location = probe_location(self.location)
        self.location = location
        self.app.set_current(location, trigger="created")  # Remembered at once (06 §2.2)
        self.history = []
        self.goto("ready", remember=False)

    def _creation_failed(self, exc):
        logger.warning("Creation failed: %r", exc)  # Rolled back by the service (OI-11)
        self.generating, self.failed = False, True
        self.app.refresh_screen(self.name)
        return True

    def try_again(self):
        """Back to the passphrase step: name, location and hint kept, passphrase pair cleared (06 §5.1)."""
        self.failed = False
        self.passphrase = self.confirmation = ""
        self.acknowledged = False
        self.touched.discard("passphrase")
        self.touched.discard("confirmation")
        self.history = [s for s in self.history if s not in ("passphrase", "safety", "generating")]
        self.goto("passphrase")

    def build_generating(self):
        if self.failed:
            return ft.Column(spacing=16, controls=[
                banner(tr._("Creation failed. Nothing was kept, you can try again.")),
                ft.FilledButton(tr._("Try again"), on_click=lambda e: self.app.guarded(self.try_again)())])
        return ft.Column(spacing=16, horizontal_alignment=STRETCH, controls=[
            ft.Text(tr._("Generating"), theme_style=ft.TextThemeStyle.HEADLINE_SMALL),
            ft.Text(self.progress_label),
            ft.ProgressBar(value=self.progress_value),
            muted(tr._("This can take a few minutes on a phone. Keep the app open."))])

    def build_ready(self):
        def next_card(icon, title, subtitle, handler):
            return ft.Card(content=ft.ListTile(leading=ft.Icon(icon), title=ft.Text(title),
                                               subtitle=ft.Text(subtitle) if subtitle else None,
                                               on_click=lambda e: self.app.guarded(handler)()))
        backed_up = self.app.is_backed_up
        return ft.Column(spacing=12, controls=[
            ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINE, size=64, color=ft.Colors.GREEN_700),
            ft.Text(tr._("Your authenticator is ready"), theme_style=ft.TextThemeStyle.HEADLINE_SMALL),
            next_card(ft.Icons.PUBLISH, tr._("Publish it"), tr._("So that people can choose you as Key Guardian"),
                      self.publish_now),
            next_card(ft.Icons.CHECK if backed_up else ft.Icons.SAVE_ALT, tr._("Make a backup"),
                      tr._("Backup saved") if backed_up else None, self.backup_now),
            next_card(ft.Icons.ARROW_FORWARD, tr._("Later"), None, lambda: self.app.go(self.app.shell_screen))])

    def publish_now(self):
        confirm_publication(self.app, on_done=lambda: self.app.go(self.app.shell_screen))

    def backup_now(self):
        BackupSheet(self.app, on_done=lambda path: self.app.refresh_screen(self.name)).show()

    # ------------------------------------------------------------ restore path

    def build_restore_pick(self):
        controls = [ft.Text(tr._("Restore from a backup"), theme_style=ft.TextThemeStyle.HEADLINE_SMALL),
                    ft.Text(tr._("Use a ZIP archive exported earlier"))]
        if self.preset_location and self.location:
            controls.append(muted(tr._("Location") + tr._(": ") + self.location_label()))
        if self.error:
            controls.append(banner(tr._(self.error)))
        controls += [ft.FilledButton(tr._("Choose a ZIP archive"), icon=ft.Icons.FOLDER_ZIP_OUTLINED,
                                     on_click=lambda e: self.app.guarded(self.pick_archive)()),
                     ft.Row([ft.TextButton(tr._("Back"), on_click=lambda e: self.app.guarded(self.on_back)())])]
        return ft.Column(spacing=12, controls=controls)

    def pick_archive(self):
        exports_dir = self.app.storage_roots.exports_dir
        start = exports_dir if is_folder_accessible(exports_dir) else self.app.storage_roots.home_dir
        pick_path(self.app, start, self.archive_chosen, select_folders=False, extensions=[".zip"])

    def archive_chosen(self, archive):
        self.archive = Path(archive)
        if self.preset_location and self.location is not None:
            self.restore()
        else:
            self.goto("restore_location")

    def build_restore_location(self):
        controls = [ft.Text(tr._("Where to restore it"), theme_style=ft.TextThemeStyle.HEADLINE_SMALL),
                    muted(self.archive.name if self.archive else "")]
        if self.error:
            controls.append(banner(tr._(self.error)))
        controls += self.location_cards("restore")
        controls.append(self.nav_row(tr._("Restore"), self.restore,
                                     enabled=self.location is not None and self.location["local_state"] == LocalState.NONE))
        return ft.Column(spacing=8, controls=controls)

    def restore(self):
        archive, authenticator_dir = self.archive, self.location["authenticator_dir"]

        def _done(_):
            location = probe_location(self.location)
            self.location = location
            self.app.set_current(location, trigger="restored")
            self.history = []
            self.goto("restored", remember=False)

        def _error(exc):
            if isinstance(exc, ServiceError):  # OI-20: invalid archive / non-empty target, nothing written
                self.error = exc.msgid
                self.app.refresh_screen(self.name)
                return True
            return False

        self.app.run_in_background(lambda: import_authenticator(archive, authenticator_dir), _done, _error)

    def build_restored(self):
        return ft.Column(spacing=12, controls=[
            ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINE, size=64, color=ft.Colors.GREEN_700),
            ft.Text(tr._("Backup restored"), theme_style=ft.TextThemeStyle.HEADLINE_SMALL),
            ft.Row(wrap=True, controls=[
                ft.FilledButton(tr._("Check my passphrase"), icon=ft.Icons.PASSWORD,
                                on_click=lambda e: self.app.guarded(self.check_now)()),
                ft.OutlinedButton(tr._("Continue"), on_click=lambda e: self.app.go(self.app.shell_screen))])])

    def check_now(self):
        return CheckPassphraseSheet(self.app).show()

    # ------------------------------------------------------------ existing path

    def build_existing(self):
        return ft.Column(spacing=8, horizontal_alignment=STRETCH, controls=[
            ft.Text(tr._("I already have one"), theme_style=ft.TextThemeStyle.HEADLINE_SMALL),
            muted(tr._("On a USB key or in a folder")),
            *self.location_cards("existing"),
            ft.Row([ft.TextButton(tr._("Back"), on_click=lambda e: self.app.guarded(self.on_back)()),
                    ft.TextButton(tr._("Rescan"), icon=ft.Icons.REFRESH, on_click=lambda e: self.app.guarded(self.rescan)())],
                   alignment=ft.MainAxisAlignment.SPACE_BETWEEN)])

    def rescan(self):
        self.candidates = None
        self.app.refresh_screen(self.name)
