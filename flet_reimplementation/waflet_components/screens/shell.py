"""Navigation shell (06 §4, design D4): "My authenticator" and "Requests" destinations, as a NavigationBar
below 840 dp and a NavigationRail above, with the pending-count badge. The view is rebuilt from the session
model whenever it changes, and on breakpoint crossings only (app_base `_on_resize`)."""
import flet as ft

from ..app_base import Screen
from ..authenticator_session import RemoteState
from ..i18n import tr
from .dashboard import DashboardPane
from .inbox import InboxPane

TAB_DASHBOARD, TAB_REQUESTS = 0, 1


class ShellScreen(Screen):
    name = "shell"
    content_padding = 0

    def __init__(self, app):
        super().__init__(app)
        self.tab = TAB_DASHBOARD
        self.dashboard = DashboardPane(app)
        self.inbox = InboxPane(app)

    @property
    def show_navigation(self):
        return self.app.session.is_usable  # No navigation in error states (06 §4)

    @property
    def badge_count(self):
        session = self.app.session
        if not session.has_secret or session.effective_state not in (RemoteState.PUBLISHED, RemoteState.OUT_OF_SYNC):
            return 0
        return session.pending_count

    def _requests_icon(self, selected=False):
        icon = ft.Icons.INBOX if selected else ft.Icons.INBOX_OUTLINED
        count = self.badge_count
        if not count:
            return icon
        return ft.Icon(icon, badge=ft.Badge(label=str(count)))

    def build_view(self):
        tab = self.tab if self.show_navigation else TAB_DASHBOARD
        pane = self.inbox if tab == TAB_REQUESTS else self.dashboard
        appbar = pane.build_appbar()
        body = pane.build()
        self.navigation = None
        navigation_bar = None
        if self.show_navigation:
            if self.app.is_wide:
                self.navigation = ft.NavigationRail(
                    selected_index=tab, label_type=ft.NavigationRailLabelType.ALL, on_change=self._on_nav_change,
                    destinations=[
                        ft.NavigationRailDestination(icon=ft.Icons.SHIELD_OUTLINED, selected_icon=ft.Icons.SHIELD,
                                                     label=tr._("My authenticator")),
                        ft.NavigationRailDestination(icon=self._requests_icon(), selected_icon=self._requests_icon(True),
                                                     label=tr._("Requests"))])
                body = ft.Row([self.navigation, ft.VerticalDivider(width=1), ft.Container(body, expand=True)],
                              expand=True, spacing=0, vertical_alignment=ft.CrossAxisAlignment.STRETCH)
            else:
                navigation_bar = self.navigation = ft.NavigationBar(
                    selected_index=tab, on_change=self._on_nav_change, destinations=[
                        ft.NavigationBarDestination(icon=ft.Icons.SHIELD_OUTLINED, selected_icon=ft.Icons.SHIELD,
                                                    label=tr._("My authenticator")),
                        ft.NavigationBarDestination(icon=self._requests_icon(), selected_icon=self._requests_icon(True),
                                                    label=tr._("Requests"))])
        return ft.View(route="/" + self.name, appbar=appbar, navigation_bar=navigation_bar, padding=0,
                       can_pop=True, controls=[ft.SafeArea(expand=True, content=ft.Container(body, expand=True))])

    def _on_nav_change(self, e):
        self.app.guarded(self.select_tab)(int(e.control.selected_index))

    def select_tab(self, index):
        self.tab = index
        self.app.refresh_screen(self.name)

    def on_back(self):
        """Back goes up one level: right pane -> list, Requests -> My authenticator, then the OS (06 §4)."""
        if self.tab == TAB_REQUESTS:
            if not self.inbox.on_back():
                self.select_tab(TAB_DASHBOARD)
            return True
        return False

    def on_refresh(self):
        if self.app.session.is_usable:
            self.dashboard.refresh()
        else:
            self.app.reload_current()

    def on_session_changed(self):
        self.app.refresh_screen(self.name)
