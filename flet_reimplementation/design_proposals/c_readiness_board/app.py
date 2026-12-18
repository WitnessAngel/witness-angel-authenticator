"""Readiness board: a clickable UI proposal for the Witness Angel Authenticator (Flet 1.0).

Everything is fake and in memory: no wacryptolib, no gateway, no file is read or written.
Prototype rule for passphrase prompts: any text is "correct", except an empty one or the word `wrong`.

Run:   python app.py            then open http://127.0.0.1:8603
Every screen and state has a route (see README.md), optionally prefixed by a language and a scenario:
    /fr/state/requests/board      French, scenario "requests pending", board
"""
import asyncio
import os
import sys

import flet as ft

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fake_data import Session, set_lang  # noqa: E402
from screens_board import board_screen  # noqa: E402
from screens_flow import welcome_screen, wizard_screen, focus_screen  # noqa: E402
from screens_misc import keyrings_screen, settings_screen, more_screen, danger_screen, help_screen  # noqa: E402
from screens_requests import requests_screen  # noqa: E402
from ui_kit import INK, PAPER, TEXT  # noqa: E402

PORT = 8603
NARROW_BELOW, WIDE_FROM = 720, 1120  # px: tab bar + one column | rail + two columns | rail + three columns

ROUTES = {
    "board": board_screen, "requests": requests_screen, "keyrings": keyrings_screen, "settings": settings_screen,
    "more": more_screen, "danger": danger_screen, "help": help_screen, "focus": focus_screen,
    "welcome": welcome_screen, "wizard": wizard_screen,
}
NEEDS_KEYRING = {"board", "requests", "keyrings", "more", "danger", "focus"}


class App:
    """One browser tab: its fake session, its layout mode, and the router."""

    def __init__(self, page):
        self.page = page
        self.S = Session()
        self.mode = "wide"
        self.scroller = None  # The scrolling column of the current screen (set by shell())
        self.reveal_key = None  # ScrollKey to bring into view once the screen is on the page
        self.after_render = []  # (scrollable, scroll_to arguments) to apply once the screen is on the page

    @property
    def narrow(self):
        return self.mode == "narrow"

    @property
    def wide(self):
        return self.mode == "wide"

    def viewport(self):
        width = self.page.width or 1280
        return "narrow" if width < NARROW_BELOW else ("medium" if width < WIDE_FROM else "wide")

    def go(self, path):
        """Navigate; a navigation to the current route just redraws (the fake state may have changed)."""
        if path == self.page.route:
            self.render()
        else:
            self.page.run_task(self.page.push_route, path)

    def set_language(self, lang):
        self.S.lang = lang
        self.render()

    def toast(self, message):
        self.page.show_dialog(ft.SnackBar(
            ft.Text(message, color="#FFFFFF", size=13.5), bgcolor=INK, behavior=ft.SnackBarBehavior.FLOATING,
            duration=ft.Duration(milliseconds=1800), width=min(420, (self.page.width or 400) - 32)))

    def render(self, e=None):
        segments = self.S.parse_route(self.page.route)
        set_lang(self.S.lang)
        self.mode = self.viewport()
        name = segments[0] if segments else "board"
        if name not in ROUTES:
            name = "board"
        if not self.S.keyrings and name in NEEDS_KEYRING:  # Nothing to show yet: first launch
            name, segments = "welcome", ["welcome"]
        self.scroller = self.reveal_key = None
        self.after_render = []
        root = ROUTES[name](self, segments[1:])
        self.page.controls.clear()
        self.page.add(ft.Container(root, expand=True, bgcolor=PAPER))
        if self.reveal_key:
            self.reveal(self.reveal_key)
        for scroller, arguments in self.after_render:
            self.scroll(scroller, **arguments)

    def reveal(self, key):
        """Scroll the current screen until the control carrying this ScrollKey is in view."""
        if self.scroller is not None:
            self.scroll(self.scroller, scroll_key=key, duration=300)

    def scroll(self, scroller, **arguments):
        # Twice: the first call can come before the new layout is mounted, the second one is then a no-op
        for delay in (0.15, 0.7):
            self.page.run_task(self._scroll, scroller, delay, arguments)

    async def _scroll(self, scroller, delay, arguments):
        await asyncio.sleep(delay)
        try:
            await scroller.scroll_to(**arguments)
        except Exception:  # The screen changed meanwhile: nothing to scroll any more
            pass

    def resized(self, e=None):
        if self.viewport() != self.mode:  # Rebuild only when a breakpoint is crossed
            self.render()


def main(page: ft.Page):
    page.title = "Witness Angel Authenticator · Readiness board (prototype)"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(color_scheme_seed=INK, use_material3=True)
    page.bgcolor = PAPER
    page.padding = 0
    page.spacing = 0
    app = App(page)
    page.on_route_change = app.render
    page.on_resize = app.resized
    app.render()


if __name__ == "__main__":
    ft.run(main, view=ft.AppView.WEB_BROWSER, port=PORT)
