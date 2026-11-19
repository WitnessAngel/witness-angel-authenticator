""""Requests" pane of the shell (06 §6.1): Pending (n) / History, whole-row tap, inline error banner, the
not-published explanation, and on wide screens the detail as a right pane. The list is the one fetched by the
remote check and kept in `app.session` (no second gateway call when the inbox opens)."""
import flet as ft

from ..authenticator_session import RemoteState, history_requests
from ..formatting import format_relative_time, format_utc_datetime_label, plural
from ..i18n import tr
from ..widgets import icon_action
from .common import banner, muted, request_status_chip, gateway_error_msgid, NO_SECRET_MSGID, card
from .request_detail import RequestDetailView, distinct_cryptainers
from .sheets import confirm_publication

PENDING, HISTORY = "pending", "history"


class InboxPane:
    def __init__(self, app):
        self.app = app
        self.segment = PENDING

    @property
    def session(self):
        return self.app.session

    def build_appbar(self):
        return ft.AppBar(title=ft.Text(tr._("Requests")), automatically_imply_leading=False, actions=[
            icon_action(ft.Icons.REFRESH, "Refresh", lambda e: self.app.guarded(self.refresh)())])

    def refresh(self):
        self.app.start_remote_check("manual")

    # ------------------------------------------------------------ content

    def build(self):
        self.rows = []
        list_part = self.build_list_part()
        selected = self.app.selected_revelation_request
        if self.app.is_wide:
            detail = (RequestDetailView(self.app, selected).build() if selected else ft.Container(
                expand=True, alignment=ft.Alignment.CENTER, content=muted(tr._("Select a request to see its details."))))
            return ft.Row(expand=True, spacing=0, vertical_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
                ft.Container(list_part, width=420), ft.VerticalDivider(width=1), ft.Container(detail, expand=True)])
        return list_part

    def build_list_part(self):
        session = self.session
        if not session.has_secret:
            return ft.Container(padding=16, content=muted(tr._(NO_SECRET_MSGID)))
        state, remote = session.effective_state, session.remote_state
        controls = []
        if remote == RemoteState.CHECKING:
            controls.append(ft.ProgressBar())
        if remote in (RemoteState.OFFLINE, RemoteState.FOREIGN_SECRET) and session.error is not None:
            self.error_banner = banner(tr._(gateway_error_msgid(session.error) or "Something went wrong. Please try again."),
                                       actions=[ft.TextButton(tr._("Retry"), on_click=lambda e: self.app.guarded(self.refresh)())])
            controls.append(ft.Container(self.error_banner, padding=ft.Padding.symmetric(horizontal=12, vertical=6)))
        if state not in (RemoteState.PUBLISHED, RemoteState.OUT_OF_SYNC):  # Offline keeps the last known state
            if state == RemoteState.NOT_PUBLISHED or remote == RemoteState.NOT_PUBLISHED:
                controls.append(ft.Container(padding=16, content=card(
                    ft.Text(tr._("Once published, the requests of people who need your approval will appear here.")),
                    ft.FilledButton(tr._("Publish"), icon=ft.Icons.PUBLISH,
                                    on_click=lambda e: self.app.guarded(confirm_publication)(self.app)))))
            elif remote == RemoteState.DISABLED:
                controls.append(ft.Container(padding=16, content=ft.OutlinedButton(
                    tr._("Check now"), on_click=lambda e: self.app.guarded(self.refresh)())))
            return ft.Column(controls, expand=True)
        grouped = session.grouped_requests or {}
        pending, history = grouped.get("PENDING", []), history_requests(grouped)
        self.segmented = ft.SegmentedButton(
            selected=[self.segment], show_selected_icon=False, on_change=self._on_segment,
            segments=[ft.Segment(value=PENDING, label=ft.Text(tr.f("Pending ({n})", n=len(pending)))),
                      ft.Segment(value=HISTORY, label=ft.Text(tr._("History")))])
        items = pending if self.segment == PENDING else history
        if items:
            self.rows = [self.build_row(r, show_status=self.segment == HISTORY) for r in items]
            listing = ft.ListView(controls=self.rows, expand=True)
        else:
            listing = ft.Container(padding=24, content=muted(tr._(
                "No pending request. You will be asked here when someone needs your approval to decrypt recordings."
                if self.segment == PENDING else "No request handled yet.")))
        greyed = remote == RemoteState.OFFLINE
        controls += [ft.Container(self.segmented, padding=ft.Padding.symmetric(horizontal=12, vertical=8)),
                     ft.Container(listing, expand=True, opacity=0.5 if greyed else 1.0)]
        return ft.Column(controls, expand=True, spacing=0)

    def build_row(self, request, show_status=False):
        created = request["created_at"]
        containers = len(distinct_cryptainers(request))
        selected = self.app.selected_revelation_request
        is_selected = bool(selected) and selected["revelation_request_uid"] == request["revelation_request_uid"]
        return ft.ListTile(  # OI-44: the whole row opens the detail
            title=ft.Text(request["revelation_request_description"], max_lines=2, overflow=ft.TextOverflow.ELLIPSIS),
            subtitle=ft.Text("%s · %s" % (plural(containers, "1 container", "{n} containers"),
                                          format_relative_time(created))),
            tooltip=format_utc_datetime_label(created, show_time=True),
            trailing=request_status_chip(request["revelation_request_status"]) if show_status
            else ft.Icon(ft.Icons.CHEVRON_RIGHT),
            selected=is_selected,
            on_click=lambda e, r=request: self.app.guarded(self.open)(r))

    def _on_segment(self, e):
        selected = e.control.selected
        self.segment = selected[0] if selected else PENDING
        self.app.refresh_screen("shell")

    def open(self, request):
        self.app.selected_revelation_request = request
        if self.app.is_wide:
            self.app.refresh_screen("shell")
        else:
            self.app.go("request_detail")

    def on_back(self):
        """Wide: Back clears the selected request first (D4)."""
        if self.app.is_wide and self.app.selected_revelation_request is not None:
            self.app.selected_revelation_request = None
            self.app.refresh_screen("shell")
            return True
        return False
