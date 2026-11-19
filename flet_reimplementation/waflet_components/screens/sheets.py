"""Short tasks shown as sheets/dialogs, shared by the dashboard, the wizard and the danger zone (06 §5.2, §7):
Check passphrase, Publish confirmation, Back up, Share, Out-of-sync details."""
import logging
import shutil
import tempfile
from pathlib import Path

import flet as ft

from ..authenticator_services import check_authenticator_passphrase, export_authenticator, check_publishable, ServiceError
from ..formatting import format_path_for_display
from ..i18n import tr
from ..storage import is_folder_accessible
from ..widgets import passphrase_field
from .common import format_check_result, out_of_sync_details, muted

logger = logging.getLogger(__name__)


def hint_text(app):
    hint = app.session.metadata.get("keystore_passphrase_hint", "")
    return ft.Text(tr.f("Hint: {hint}", hint=hint), italic=True) if hint else None


# ---------------------------------------------------------------- Check passphrase (06 §7)

class CheckPassphraseSheet:
    """Hint shown, masked autofocused field, result inline; runs on the blocking worker (crypto)."""

    def __init__(self, app, on_closed=None):
        self.app, self.on_closed = app, on_closed
        self.authenticator_dir = app.session.authenticator_dir

    def show(self):
        self.field = passphrase_field(autofocus=True, on_submit=lambda e: self.app.guarded(self.run)())
        self.result_text = ft.Text(visible=False, selectable=True)
        self.check_button = ft.FilledButton(tr._("Check"), on_click=lambda e: self.app.guarded(self.run)())
        self.try_again_button = ft.FilledButton(tr._("Try again"), visible=False,
                                                on_click=lambda e: self.app.guarded(self.try_again)())
        hint = hint_text(self.app)
        content = ft.Column(tight=True, controls=[
            ft.Text(tr._("Test integrity and passphrase of authenticator")), *([hint] if hint else []),
            self.field, self.result_text])
        self.sheet = self.app.show_sheet(tr._("Check passphrase"), content, actions=[
            ft.TextButton(tr._("Close"), on_click=lambda e: self.app.close_dialog()),
            self.try_again_button, self.check_button], on_close=self.on_closed)
        return self.sheet

    def run(self):
        passphrase, authenticator_dir = self.field.value or "", self.authenticator_dir
        self.app.run_in_background(lambda: check_authenticator_passphrase(authenticator_dir, passphrase), self.show_result)

    def show_result(self, result):
        self.result = result
        if result["success"]:
            self.result_text.value = tr.f("Passphrase correct, all {n} keys can be unlocked.", n=result["keypair_count"])
            self.result_text.color = ft.Colors.GREEN_800
        else:
            title, text = format_check_result(result)
            self.result_text.value = title + "\n" + text
            self.result_text.color = ft.Colors.ERROR
        self.result_text.visible = True
        self.field.disabled = True
        self.check_button.visible = False
        self.try_again_button.visible = not result["success"]
        self.app.page.update()

    def try_again(self):
        self.field.value, self.field.disabled = "", False
        self.result_text.visible = False
        self.check_button.visible, self.try_again_button.visible = True, False
        self.app.page.update()


# ---------------------------------------------------------------- Publish confirmation (05 §I OI-26)

def publication_refusal_msgid(authenticator_dir):
    """OI-28 / OI-32 refusal as an explanation (06 §10), or None when publishable."""
    try:
        check_publishable(authenticator_dir)
    except ServiceError as exc:
        return exc.msgid
    return None


def confirm_publication(app, on_done=None):
    refusal = publication_refusal_msgid(app.session.authenticator_dir)
    if refusal:
        app.show_dialog(tr._("Publish authenticator"), tr._(refusal))
        return
    app.show_sheet(tr._("Publish authenticator"), ft.Text(tr.f(
        "Publish the public keys of this authenticator to {gateway}? A published authenticator can't be modified or deleted.",
        gateway=app.gateway_url)), actions=[
        ft.TextButton(tr._("Cancel"), on_click=lambda e: app.close_dialog()),
        app.action_button(tr._("Publish"), lambda: app.publish_current(on_done), primary=True)])


# ---------------------------------------------------------------- Back up (06 §7, OI-21)

async def choose_backup_destination(app, archive_path: Path):
    """D7: OS save dialog (desktop, mobile); returns the final path or None if cancelled.
    Web mode and desktops without a native dialog fall back to the exports folder, as 1.5."""
    exports_dir = app.storage_roots.exports_dir
    name = archive_path.name
    try:
        picker = ft.FilePicker()
        if app.is_mobile:
            return await picker.save_file(file_name=name, src_bytes=archive_path.read_bytes(),
                                          file_type=ft.FilePickerFileType.CUSTOM, allowed_extensions=["zip"]) or None
        if not app.is_web:
            target = await picker.save_file(dialog_title=tr._("Back up"), file_name=name,
                                            initial_directory=str(exports_dir) if exports_dir else None,
                                            file_type=ft.FilePickerFileType.CUSTOM, allowed_extensions=["zip"])
            if not target:
                return None
            shutil.move(str(archive_path), target)
            return Path(target)
    except Exception as exc:  # No native dialog (e.g. zenity missing), service unavailable...
        logger.warning("Native save dialog unavailable, saving to the exports folder: %r", exc)
    if not is_folder_accessible(exports_dir, require_writable=True):
        raise OSError("External storage is not accessible")
    target = Path(exports_dir) / name
    shutil.move(str(archive_path), target)
    return target


class BackupSheet:
    def __init__(self, app, on_done=None):
        self.app, self.on_done = app, on_done

    def show(self):
        return self.app.show_sheet(tr._("Back up"), ft.Text(tr._(
            "The backup contains your keys (protected by your passphrase) and your gateway secret, which gives access "
            "to your requests. Keep it somewhere safe, for example on a USB key stored apart.")), actions=[
            ft.TextButton(tr._("Cancel"), on_click=lambda e: self.app.close_dialog()),
            self.app.action_button(tr._("Back up"), self.export, primary=True)])

    def export(self):
        authenticator_dir = self.app.session.authenticator_dir
        tmp_dir = Path(tempfile.mkdtemp(prefix="wa-backup-"))

        def _exported(archive):
            async def _save():
                try:
                    target = await choose_backup_destination(self.app, archive)
                except Exception as exc:
                    self.app.report_unexpected_error(exc)
                    target = None
                finally:
                    shutil.rmtree(tmp_dir, ignore_errors=True)
                if target is None:
                    return
                self.saved_path = target
                self.app.record_backup()
                self.app.toast(tr._("Backup saved"))
                if self.on_done:
                    self.on_done(target)
            self.app.page.run_task(_save)

        def _error(exc):
            shutil.rmtree(tmp_dir, ignore_errors=True)
            return False

        self.app.run_in_background(lambda: export_authenticator(authenticator_dir, tmp_dir), _exported, _error)


# ---------------------------------------------------------------- Share, out-of-sync details

def share_authenticator_id(app):
    uid = app.session.keystore_uid
    if app.is_mobile:
        async def _share():
            await ft.Share().share_text(uid, subject=tr._("Authenticator ID"))
        app.page.run_task(_share)
        return
    app.show_dialog(tr._("Authenticator ID"), content=ft.Column(tight=True, controls=[
        muted(tr._("Give this ID to the people who want to choose you as Key Guardian.")),
        ft.Text(uid, selectable=True, size=16, weight=ft.FontWeight.W_500, font_family="monospace")]),
        actions=[ft.TextButton(tr._("Copy"), icon=ft.Icons.COPY,
                               on_click=lambda e: app.copy_to_clipboard(uid, "Authenticator ID copied"))])


def show_out_of_sync_details(app):
    session = app.session
    app.show_dialog(tr._("Out of sync"), "\n\n".join([
        tr._("An inconsistency has been detected between the local and remote authenticator."),
        out_of_sync_details(session.exceeding_keys, session.missing_keys)]))


def display_path(app, path):
    roots = app.storage_roots
    return format_path_for_display(path, roots.home_dir, roots.external_app_root_prefix)
