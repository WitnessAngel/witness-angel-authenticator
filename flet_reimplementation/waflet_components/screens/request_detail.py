"""Request detail (06 §6.2) as a pushed screen (narrow) or the inbox right pane (wide), with the sticky
Accept/Reject bar, the Accept sheet (§6.3) and the Reject confirmation (§6.4)."""
import logging

import flet as ft
from wacryptolib.exceptions import KeyLoadingError

from ..app_base import Screen
from ..authenticator_services import (
    accept_revelation_request, reject_revelation_request, check_revelation_request_acceptable, ServiceError,
    NotPendingError,
)
from ..formatting import format_utc_datetime_label, format_keypair_label, shorten_uid, plural
from ..i18n import tr
from ..widgets import passphrase_field, top_bar
from .common import request_status_chip, muted, key_value_rows, SYMKEY_STATUS_LABELS, gateway_error_msgid
from .sheets import hint_text

logger = logging.getLogger(__name__)


def distinct_cryptainers(request):
    seen = {}
    for symkey_request in request["symkey_decryption_requests"]:
        seen.setdefault(symkey_request["cryptainer_uid"], []).append(symkey_request)
    return seen


def summary_sentence(request):
    keys, recordings = len(request["symkey_decryption_requests"]), len(distinct_cryptainers(request))
    if keys == 1 and recordings == 1:
        return tr._("This request asks you to unlock 1 key for 1 recording.")
    if recordings == 1:
        return tr.f("This request asks you to unlock {k} keys for 1 recording.", k=keys)
    return tr.f("This request asks you to unlock {k} keys for {m} recordings.", k=keys, m=recordings)


def acceptance_refusal(request):
    """OI-03 reason why Accept is hidden for a pending request, or None."""
    try:
        check_revelation_request_acceptable(request)
    except NotPendingError:
        return None
    except ServiceError as exc:
        return exc.msgid
    return None


def metadata_items(metadata):
    if not metadata:
        return [(tr._("Cryptainer metadata"), tr._("None"))]
    if isinstance(metadata, dict):
        return sorted((str(k), v) for k, v in metadata.items())
    return [(tr._("Cryptainer metadata"), metadata)]


class RequestDetailView:
    """Builds the detail of `request`; `on_closed` is called after a decision or Back (pane mode)."""

    def __init__(self, app, request):
        self.app, self.request = app, request

    def build(self):
        request = self.request
        status = request["revelation_request_status"]
        recordings = []
        for cryptainer_uid, symkey_requests in distinct_cryptainers(request).items():
            key_rows = []
            for symkey_request in symkey_requests:
                key = symkey_request["target_public_authenticator_key"]
                decryption_status = symkey_request["symkey_decryption_status"]
                key_rows.append(ft.Container(padding=ft.Padding.only(left=16, bottom=8), content=ft.Column(tight=True, controls=[
                    key_value_rows([
                        (tr._("Concerned authenticator key"), format_keypair_label(key["key_algo"], key["keychain_uid"])),
                        (tr._("Decryption status"), tr._(SYMKEY_STATUS_LABELS.get(decryption_status, decryption_status))),
                    ]),
                    key_value_rows(metadata_items(symkey_request.get("cryptainer_metadata")))])))
            recordings.append(ft.ExpansionTile(
                leading=ft.Icon(ft.Icons.VIDEOCAM_OUTLINED),
                title=ft.Text(symkey_requests[0]["cryptainer_name"]),
                subtitle=ft.Text("%s · %s" % (shorten_uid(cryptainer_uid),
                                               plural(len(symkey_requests), "1 key", "{n} keys"))),
                controls=key_rows))
        technical = ft.ExpansionTile(title=ft.Text(tr._("Technical details")), controls=[
            ft.Container(padding=ft.Padding.only(left=16, bottom=8), content=key_value_rows([
                (tr._("Request ID"), str(request["revelation_request_uid"])),
                (tr._("Requester ID"), str(request.get("revelation_requestor_uid", "-"))),
                (tr._("Requester's response key"), format_keypair_label(request["revelation_response_key_algo"],
                                                                         request["revelation_response_keychain_uid"])),
            ]))])
        body = ft.ListView(expand=True, padding=12, spacing=8, controls=[
            ft.Text(request["revelation_request_description"], theme_style=ft.TextThemeStyle.TITLE_LARGE, selectable=True),
            ft.Row([muted(tr.f("Received on {date}", date=format_utc_datetime_label(request["created_at"]))),
                    request_status_chip(status)], wrap=True),
            ft.Text(summary_sentence(request)),
            ft.Text(tr._("Recordings"), theme_style=ft.TextThemeStyle.TITLE_SMALL),
            *recordings, technical])
        controls = [body]
        if status == "PENDING":
            controls.append(self.build_action_bar())
        return ft.Column(controls, expand=True, spacing=0)

    def build_action_bar(self):
        refusal = acceptance_refusal(self.request)
        self.reject_button = ft.OutlinedButton(tr._("Reject"), icon=ft.Icons.CLOSE,
                                               on_click=lambda e: self.app.guarded(self.ask_reject)())
        self.accept_button = ft.FilledButton(tr._("Accept"), icon=ft.Icons.CHECK, visible=refusal is None,
                                             on_click=lambda e: self.app.guarded(self.ask_accept)())
        self.refusal_text = ft.Text(tr._(refusal), color=ft.Colors.ERROR) if refusal else None
        return ft.Container(  # Sticky: outside the scrolling list
            padding=12, bgcolor=ft.Colors.SURFACE_CONTAINER, content=ft.Column(tight=True, controls=[
                *([self.refusal_text] if refusal else []),
                ft.Row([self.reject_button, self.accept_button], alignment=ft.MainAxisAlignment.END)]))

    # ------------------------------------------------------------ decisions

    def ask_accept(self):
        self.accept_sheet = AcceptSheet(self.app, self.request)
        return self.accept_sheet.show()

    def ask_reject(self):
        app = self.app
        return app.show_sheet(tr._("Reject this request?"), ft.Text(tr._(
            "The requester will not be able to decrypt these recordings with your keys. This cannot be undone.")),
            actions=[ft.TextButton(tr._("Cancel"), on_click=lambda e: app.close_dialog()),
                     app.action_button(tr._("Reject"), self.reject, danger=True)])

    def reject(self):
        app, request = self.app, self.request
        authenticator_dir, proxy = app.session.authenticator_dir, app.get_gateway_proxy()
        app.run_in_background(lambda: reject_revelation_request(authenticator_dir, request, proxy),
                              lambda _: decision_done(app, request, "REJECTED", "Request rejected"),
                              app.handle_gateway_error)


def decision_done(app, request, new_status, toast_msgid):
    """Back to the inbox (narrow) or clear the right pane (wide), then the local update (D6)."""
    app.selected_revelation_request = None
    if app.stack and app.stack[-1] == RequestDetailScreen.name:
        app.go("shell")
    app.apply_decision(request, new_status, toast_msgid)


class AcceptSheet:
    """06 §6.3: hint, autofocused masked field, Enter submits, inline wrong-passphrase error, Back ignored."""

    def __init__(self, app, request):
        self.app, self.request = app, request

    def show(self):
        app = self.app
        self.field = passphrase_field(autofocus=True, on_submit=lambda e: app.guarded(self.submit)())
        self.progress = ft.Row([ft.ProgressRing(width=18, height=18, stroke_width=2), ft.Text(tr._("Unlocking keys…"))],
                               visible=False)
        self.accept_button = ft.FilledButton(tr._("Accept"), on_click=lambda e: app.guarded(self.submit)())
        self.cancel_button = ft.TextButton(tr._("Cancel"), on_click=lambda e: app.close_dialog())
        hint = hint_text(app)
        content = ft.Column(tight=True, controls=[
            ft.Text(tr._("Your passphrase unlocks your keys on this device only; it is never sent.")),
            *([hint] if hint else []), self.field, self.progress])
        self.sheet = app.show_sheet(tr._("Approve this request"), content,
                                    actions=[self.cancel_button, self.accept_button])
        return self.sheet

    def _set_processing(self, processing):
        self.app.dialog_locked = processing
        self.progress.visible = processing
        self.field.disabled = self.accept_button.disabled = self.cancel_button.disabled = processing
        if hasattr(self.sheet, "dismissible"):
            self.sheet.dismissible = not processing
        self.app.page.update()

    def submit(self):
        app, request = self.app, self.request
        passphrase = self.field.value or ""
        authenticator_dir, proxy = app.session.authenticator_dir, app.get_gateway_proxy()
        self.field.error = None
        self._set_processing(True)

        def _done(_):
            self._set_processing(False)
            app.close_dialog()
            decision_done(app, request, "ACCEPTED", "Request approved")

        def _error(exc):
            self._set_processing(False)
            if isinstance(exc, KeyLoadingError):  # Wrong passphrase: nothing was sent (03 §7.3)
                self.field.error = tr._("Wrong passphrase, please try again")
                self.field.selection = ft.TextSelection(base_offset=0, extent_offset=len(self.field.value or ""))
                app.page.update()
                self._focus()
                return True
            if isinstance(exc, ServiceError):
                self.field.error = tr._(exc.msgid)
                app.page.update()
                return True
            msgid = gateway_error_msgid(exc)
            if msgid is None:
                return False
            app.close_dialog()  # The request stays pending
            app.snackbar(tr._(msgid), action=tr._("Retry"), on_action=lambda e: app.guarded(self.show)())
            return True

        app.run_in_background(lambda: accept_revelation_request(authenticator_dir, request, passphrase, proxy),
                              _done, _error)

    def _focus(self):
        async def _do():
            try:
                await self.field.focus()
            except Exception:  # Not mounted (tests) or already closed
                pass
        try:
            self.app.page.run_task(_do)
        except Exception:
            pass


class RequestDetailScreen(Screen):
    name = "request_detail"
    parent_screen = "shell"
    content_padding = 0

    def build(self):
        self.view = RequestDetailView(self.app, self.app.selected_revelation_request)
        return self.view.build()

    def build_appbar(self):
        return top_bar(self.app, tr._("Request"), back=True)
