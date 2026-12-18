"""Wallet pass: a clickable UI proposal for the Witness Angel Authenticator on portrait phones (Flet 1.0).

Everything is fake and in memory: no wacryptolib, no gateway, no file of the user is read or written.
Prototype rule for passphrase prompts: any text of 4+ characters is "correct", except the word `wrong`.

Run:   python app.py            then open http://127.0.0.1:8605 in a phone-sized window
Every screen and state has a route (see README.md), optionally prefixed by a language and a scenario:
    /fr/state/not-published/card/phone      French, scenario "not published", the card brought forward
"""
import logging
import os
import sys
import traceback

import flet as ft

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from fake import SCENARIOS, Session, set_lang, t  # noqa: E402
from kit import BG, FONTS, INK, PAPER, RED, tx  # noqa: E402
from shell import MAX_WIDTH  # noqa: E402
import screens_card  # noqa: E402
import screens_requests  # noqa: E402
import screens_wallet  # noqa: E402
import screens_wizard  # noqa: E402

PORT = int(os.environ.get("PORT", "8605"))
logger = logging.getLogger("wallet")


class App:
    """One browser tab: its fake session and the router."""

    def __init__(self, page):
        self.page = page
        self.S = Session()
        self.internal = False  # True when the current navigation comes from a tap (not from a typed URL)

    @property
    def col_w(self):
        return max(320, min(self.page.width or 390, MAX_WIDTH))

    # ------------------------------------------------------------ navigation

    def go(self, path):
        """Navigate; going to the current route just redraws (the fake state may have changed)."""
        self.internal = True
        if path == self.page.route:
            self.render()
        else:
            self.page.run_task(self.page.push_route, path)

    def open_card(self, card_id):
        self.S.bring_forward(card_id)  # The card tapped becomes the front card of the wallet (persisted choice)
        self.go("/card/" + card_id)

    def start_wizard(self, where="phone"):
        self.S.reset_wizard()
        self.S.wizard["where"] = where
        self.go("/wizard/where")

    def set_language(self, code):
        self.S.lang = code
        self.internal = True
        self.render()

    def toast(self, message):
        self.page.show_dialog(ft.SnackBar(
            tx(message, 15, "m", INK), bgcolor=PAPER, behavior=ft.SnackBarBehavior.FLOATING,
            duration=ft.Duration(milliseconds=1800), width=self.col_w - 32))

    def focus(self, control):
        async def _focus():
            await control.focus()
        self.page.run_task(_focus)

    # ------------------------------------------------------------ routing

    def parse(self, route):
        segments = [s for s in (route or "/").split("?")[0].split("/") if s]
        if segments and segments[0] in ("en", "fr"):
            self.S.lang = segments.pop(0)
        if len(segments) >= 2 and segments[0] == "state":
            if segments[1] in SCENARIOS and segments[1] != self.S.scenario:
                self.S.load(segments[1])
            segments = segments[2:]
        return segments

    def dispatch(self, segments, demo):
        session = self.S
        name = segments[0] if segments else "wallet"
        rest = segments[1:]
        arg = lambda index: rest[index] if len(rest) > index else None
        if name == "welcome":
            if session.cards:
                session.load("empty")
            return screens_wallet.welcome(self)
        if name == "wizard":
            return screens_wizard.wizard(self, arg(0) or "where", arg(1), demo=demo)
        if name == "restore":
            return screens_wallet.restore(self, arg(0))
        if name == "add":
            return screens_wallet.add_card(self)
        if name == "settings":
            return screens_wallet.settings(self)
        if name == "help":
            return screens_wallet.help_screen(self)
        if not session.cards:
            return screens_wallet.welcome(self)
        if name == "card":
            card = session.card(arg(0) or "") or session.cards[0]
            sub, variant = arg(1), arg(2)
            if not card["connected"] and sub not in (None, "back"):
                sub = None  # Nothing can be done with a card whose USB key is away
            if sub == "present":
                return screens_card.present(self, card)
            if sub == "check":
                return screens_card.check(self, card, variant)
            if sub == "publish":
                return screens_card.publish(self, card)
            if sub == "backup":
                return screens_card.backup(self, card, variant)
            if sub == "destroy":
                return screens_card.destroy(self, card, variant)
            return screens_card.card_screen(self, card, "back" if sub == "back" else "front")
        if name == "requests":
            if arg(0) in (None, "history"):
                return screens_requests.requests_list(self, "answered" if arg(0) else "waiting")
            request = session.request(arg(0))
            if request is None:
                return screens_requests.requests_list(self)
            sub, variant = arg(1), arg(2)
            pending = request["status"] == "PENDING"
            if sub == "done" or (sub == "rejected"):
                if pending and demo:  # Deep link to a receipt: decide first, so that the screenshot is truthful
                    session.decide(request["id"], "ACCEPTED" if sub == "done" else "REJECTED")
                return screens_requests.receipt(self, request, sub == "done")
            if pending and sub == "passphrase":
                return screens_requests.unlock(self, request, variant)
            if pending and sub == "confirm":
                return screens_requests.confirm(self, request)
            if pending and sub == "reject":
                return screens_requests.reject(self, request)
            return screens_requests.review(self, request)
        return screens_wallet.wallet(self)

    def render(self, e=None):
        demo, self.internal = not self.internal, False
        segments = self.parse(self.page.route)
        set_lang(self.S.lang)
        try:
            root = self.dispatch(segments, demo)
        except Exception:  # A prototype should say what broke rather than show a blank page
            logger.exception("Cannot render %s", self.page.route)
            root = ft.Container(tx(traceback.format_exc(), 12, "mono", RED, selectable=True), padding=16, bgcolor=BG,
                                expand=True)
        self.page.controls.clear()
        self.page.add(root)

    def resized(self, e=None):
        width = self.col_w
        if width != getattr(self, "_last_width", None):
            self._last_width = width
            self.internal = True  # Keep what was typed: a resize is not a deep link
            self.render()


def main(page: ft.Page):
    page.title = "Witness Angel Authenticator · Wallet pass (prototype)"
    page.fonts = FONTS
    page.theme_mode = ft.ThemeMode.DARK
    page.theme = page.dark_theme = ft.Theme(color_scheme_seed="#8FB4FF", font_family="Barlow", use_material3=True)
    page.bgcolor = BG
    page.padding = 0
    page.spacing = 0
    app = App(page)
    app._last_width = app.col_w
    page.on_route_change = app.render
    page.on_resize = app.resized
    app.render()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    ft.run(main, view=ft.AppView.WEB_BROWSER, port=PORT, assets_dir=os.path.join(HERE, "assets"))
