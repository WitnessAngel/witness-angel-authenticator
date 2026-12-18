"""Witness Angel Authenticator, design proposal D: "One thumb" (phones, portrait only).

A clickable prototype with fake, in-memory data. It imports neither wacryptolib nor the app services and reads or
writes no file of the user. Run it with the Flet 1.0 venv, then open http://127.0.0.1:8604/ in a narrow window:

    ../../.venv/Scripts/python.exe app.py        # web server on port 8604 (PORT=... to change)

Every screen and state has a URL (table in README.md). Prefix any of them with /fr for French and/or /left for
the left-handed layout. Passphrase prompts accept any text of 8 characters or more; a shorter one is "wrong".
"""
import asyncio
import os
import random
import sys
import traceback

import flet as ft

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from data import APP_VERSION, AUTHS, BACKUP_FILES, FR, GATEWAY_HOST, WORDS, new_wizard, scenario  # noqa: E402
from kit import (  # noqa: E402
    ACCENT, ACCENT_SOFT, B, BACKDROP, BAD, BAD_SOFT, CARD, CENTER, ELLIPSIS, FONTS, HI_H, INK, ISLAND, LINE, M, MID,
    OK, OK_LAMP, PAPER, S, SB_H, START, STRETCH, T, TEXT_2, TINTS, WARN, WHITE, X, alpha, card, chip, error_line,
    eyebrow, field, fill, gap, grow, home_indicator, icon_tile, keyboard, kv, link, note, pill, qr, round_button,
    segmented, status_bar,
)

I = ft.Icons
ISLAND_H = 60
WIZARD_STEPS = ["where", "name", "passphrase", "hint", "safety"]
WIZARD_TITLES = {"where": "Where should it live?", "name": "What is your name?", "passphrase": "Choose a passphrase",
                 "hint": "Add a public hint", "safety": "Before you continue"}
FLASHES = {"copied": ("ok", I.CHECK, "Authenticator ID copied"), "approved": ("ok", I.CHECK, "Request approved"),
           "rejected": ("mute", I.BLOCK, "Request rejected"), "saved": ("ok", I.CHECK, "Backup saved")}
KEYBOARD_VARIANTS = ("keyboard", "errors", "wrong", "armed", "resumed")


class App:
    def __init__(self, page: ft.Page):
        self.page = page
        self.m = scenario("healthy")
        self.lang = "en"
        self.fresh = True          # Nothing rendered yet: the first route picks the scenario
        self.hist = []             # In-app paths, for the Back button
        self.origin = "/"          # Base screen under the sheets: "/" or "/requests"
        self.flash = None          # (tone, icon, text) shown by the island instead of a snackbar
        self.flash_token = 0
        self.flash_sticky = False
        self.busy = None           # Text of the blocking overlay (crypto operations)
        self.kb_on = False         # Simulated soft keyboard
        self.pull = 0.0
        self.pager_index = 0
        self.gen_step = 2
        self.open_recording = (1, 0)
        self.tech_open = False
        self.help_open = {0, 4}
        self.accept_value, self.accept_error = "", False
        self.check_value, self.check_error = "", False
        self.danger_value = ""
        self.restore_choice = 0
        self.slot_island = self.kb_slot = self.hi_slot = None
        self.root = ft.Container(expand=True, bgcolor=BACKDROP, alignment=MID)
        page.title = "WA Authenticator · One thumb"
        page.fonts = FONTS
        page.theme = ft.Theme(color_scheme_seed=ACCENT, font_family=M, use_material3=True)
        page.theme_mode = ft.ThemeMode.LIGHT
        page.bgcolor = BACKDROP
        page.padding = 0
        page.spacing = 0
        page.on_route_change = lambda e: self._enter()
        page.on_resize = lambda e: self.render()
        page.add(self.root)
        self._enter()

    # ================================================================ texts

    def t(self, text, **kw):
        if self.lang == "fr":
            text = FR.get(text, text)
        return text.format(**kw) if kw else text

    def plural(self, n, one, many, **kw):
        return self.t(one if n == 1 else many, n=n, **kw)

    # ================================================================ routes and navigation

    def _parts(self):
        """(language, hand or None, path segments) of the current URL."""
        parts = [p for p in (self.page.route or "/").split("?")[0].split("/") if p]
        lang, hand = "en", None
        while parts and parts[0] in ("fr", "left", "right"):
            if parts[0] == "fr":
                lang = "fr"
            else:
                hand = parts[0]
            parts = parts[1:]
        return lang, hand, parts

    @property
    def path(self):
        return "/" + "/".join(self._parts()[2])

    def url(self, path):
        prefix = "/fr" if self.lang == "fr" else ""
        return (prefix + path) if path != "/" else (prefix or "/")

    def _goto(self, path):
        target = self.url(path)
        if target.rstrip("/") == (self.page.route or "/").split("?")[0].rstrip("/"):
            self.render()
        else:
            self.page.run_task(self.page.push_route, target)

    def go(self, path):
        if path != self.path:
            self.hist.append(self.path)
        self._goto(path)

    def nav(self, path):
        return lambda e=None: self.go(path)

    def top(self, path):
        """A top-level destination (dock, end of a flow): nothing to go back to."""
        def handler(e=None):
            self.hist.clear()
            self._goto(path)
        return handler

    def back(self, default="/"):
        self._goto(self.hist.pop() if self.hist else default)

    def backer(self, default="/"):
        return lambda e=None: self.back(default)

    def _default_scenario(self, parts):
        head, sub = (parts + ["", ""])[:2]
        if head == "welcome":
            return "resume" if sub == "resume" else "first"
        if head == "wizard":
            return "new" if sub == "ready" else "first"
        if head == "restore":
            return "healthy" if sub == "done" else "first"
        if head == "requests":
            return "healthy" if sub == "empty" else "pending"
        if parts[:2] == ["sheet", "publish"]:
            return "not-published"
        return "healthy"

    def _enter(self):
        """A new route: language, scenario it names, demo values of a direct visit, then render."""
        self.lang, hand, parts = self._parts()
        direct = self.fresh
        keep_hand = hand or self.m["hand"]
        if parts[:1] == ["state"] and len(parts) > 1:
            self.m = scenario(parts[1])
        elif self.fresh:
            self.m = scenario(self._default_scenario(parts))
        self.m["hand"] = keep_hand
        self.fresh = False
        self.kb_on = bool(parts) and parts[-1] in KEYBOARD_VARIANTS
        self.accept_error = self.check_error = False
        self.accept_value = self.check_value = self.danger_value = ""
        if self.flash_sticky:
            self.flash, self.flash_sticky = None, False
        if "flash" in parts and parts[-1] in FLASHES:
            tone, icon, text = FLASHES[parts[-1]]
            self.flash, self.flash_sticky = (tone, icon, self.t(text)), True
            if parts[-1] == "approved" and direct and self.m["requests"]:
                self.m["requests"][0].update(status="ACCEPTED", ago="today")
        self._preset(parts, direct)
        self.render()

    def _preset(self, parts, direct):
        """What a visitor would have typed before reaching a wizard step opened by its URL."""
        w = self.m["wizard"]
        if parts[:1] == ["wizard"] and len(parts) > 1:
            step, variant = parts[1], (parts + [""])[2]
            good = "lantern orchard copper zephyr"
            if direct and step != "where":
                w["name"] = w["name"] or "Alice Martin"
            if step == "passphrase" and variant == "errors":
                w.update(pw="correct horse", pw2="correct hors", errors=True)
            elif step == "passphrase" and variant == "keyboard":
                w.update(pw=good, pw2=good, errors=False)
            elif direct and step in ("hint", "safety"):
                w.update(pw=good, pw2=good, hint=self.t("The lighthouse holiday, four words"), ack=step == "safety")
        if parts[-1:] == ["armed"] and self.m["auths"]:
            self.danger_value = self.cur["owner"]
        if parts[-1:] == ["wrong"]:
            self.accept_value, self.accept_error = "sunny lighthouse", True

    # ================================================================ render

    def render(self):
        _, _, parts = self._parts()
        pw, ph = self.page.width or 390, self.page.height or 844
        framed = pw > 520  # Wide window: a phone-width column in the middle
        self.W, self.H = (400, min(ph - 32, 860)) if framed else (pw, ph)
        try:
            layers = self.build(parts)
        except Exception:  # A prototype: show the error instead of a blank page
            traceback.print_exc()
            layers = [ft.Container(padding=20, content=ft.Text(traceback.format_exc(), size=11, selectable=True))]
        if self.busy:
            layers += [ft.Container(bgcolor=alpha("#050912", 0.6), alignment=MID, content=ft.Container(
                bgcolor=CARD, border_radius=26, padding=26, content=ft.Column(
                    [ft.ProgressRing(width=40, height=40, stroke_width=4, color=ACCENT), T(self.busy, 17, B)],
                    tight=True, spacing=16, horizontal_alignment=CENTER)))]
        self.root.content = ft.Container(
            width=self.W, height=self.H, bgcolor=PAPER, clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            border_radius=38 if framed else 0, content=ft.Stack([fill(layer) for layer in layers]))
        self.page.update()

    def build(self, parts):
        if parts[:1] == ["state"]:
            parts = parts[2:]
        head = parts[0] if parts else ""
        if head == "wizard":
            return self.wizard(parts[1:])
        if not self.m["auths"]:
            if head in ("restore", "help", "settings", "sheet", "add"):
                return [self.welcome(), *self.overlay(parts)]
            return [self.welcome()]
        if head == "welcome":
            return [self.welcome()]
        if head == "requests":
            return self.requests_screen(parts[1:])
        if not parts or head == "flash":
            self.origin = "/"
        base = self.requests_base("pending") if self.origin == "/requests" else self.home()
        return [base, *self.overlay(parts)]

    def overlay(self, parts):
        head, sub = (parts[0] if parts else ""), parts[1:]
        if head == "island":
            return self.island_layers()
        if head == "sheet" and sub:
            builder = getattr(self, "sheet_" + sub[0], None)
            return builder(sub[1:]) if builder else []
        if head in ("settings", "danger", "details", "help", "restore", "add"):
            return getattr(self, "sheet_" + head)(sub)
        return []

    def screen(self, *children):
        return ft.Column(list(children), spacing=0, horizontal_alignment=STRETCH)

    # ================================================================ model helpers

    @property
    def cur(self):
        return self.m["auths"][self.m["current"]]

    def reqs(self):
        return self.m["requests"] if self.m["auths"] and self.cur["key"] == "phone" else []

    def pending(self):
        return [r for r in self.reqs() if r["status"] == "PENDING"]

    def state(self):
        if not self.m["auths"]:
            return "none"
        if self.m["net"] == "checking":
            return "checking"
        if not self.cur["reachable"]:
            return "missing"
        if self.m["net"] == "offline":
            return "offline"
        if not self.cur["published"]:
            return "unpublished"
        return "pending" if self.pending() else "healthy"

    @staticmethod
    def tail(uid, n=12):
        return "…" + uid.replace("-", "")[-n:]

    # ================================================================ island (status, feedback)

    def island_info(self, with_flash=True):
        t = self.t
        if with_flash and self.flash:
            return self.flash
        state, n = self.state(), len(self.pending())
        return {
            "none": ("mute", I.SHIELD_OUTLINED, t("No authenticator yet")),
            "healthy": ("ok", I.CHECK, t("Published · no request waiting")),
            "pending": ("warn", I.NOTIFICATIONS_ACTIVE, self.plural(n, "1 request is waiting", "{n} requests are waiting")),
            "unpublished": ("warn", I.CLOUD_OFF, t("Not published yet")),
            "missing": ("bad", I.USB_OFF, t("USB key not connected")),
            "offline": ("mute", I.WIFI_OFF, t("Offline · checked {time}", time=t(self.m["checked"]))),
            "checking": ("busy", None, t("Checking the gateway…")),
        }[state]

    @staticmethod
    def lamp(tone, icon, size=28):
        _bg, fg, lamp_bg, lamp_fg = ISLAND[tone]
        if tone == "busy":
            return ft.Container(width=size, height=size, alignment=MID, content=ft.ProgressRing(
                width=size * 0.62, height=size * 0.62, stroke_width=2.5, color=fg))
        return ft.Container(width=size, height=size, border_radius=size / 2, bgcolor=lamp_bg, alignment=MID,
                            content=ft.Icon(icon, size=size * 0.6, color=lamp_fg))

    def island_pill(self):
        tone, icon, text = self.island_info()
        bg, fg = ISLAND[tone][:2]
        expandable = bool(self.m["auths"]) and not self.flash
        items = [self.lamp(tone, icon),
                 T(text, 15.5, B, fg, max_lines=1, overflow=ELLIPSIS, no_wrap=True, expand=True, expand_loose=True)]
        if expandable:
            items.append(ft.Icon(I.KEYBOARD_ARROW_DOWN, size=20, color=fg))
        target = "/requests/island" if self.origin == "/requests" else "/island"
        return ft.Container(
            height=44, border_radius=22, bgcolor=bg, padding=ft.Padding.only(left=8, right=12 if expandable else 18),
            on_click=self.nav(target) if expandable else None, tooltip=self.t("Status") if expandable else None,
            shadow=ft.BoxShadow(blur_radius=16, color=alpha(INK, 0.22), offset=ft.Offset(0, 5)),
            content=ft.Row(items, tight=True, spacing=9, vertical_alignment=CENTER))

    def island(self):
        self.slot_island = ft.Container(height=ISLAND_H, alignment=MID, padding=ft.Padding.symmetric(horizontal=14),
                                        content=self.island_pill())
        return self.slot_island

    def set_flash(self, tone, icon, text):
        """Feedback goes to the island: a snackbar would cover the thumb zone."""
        self.flash_token += 1
        self.flash, self.flash_sticky = (tone, icon, self.t(text)), False
        self.page.run_task(self._clear_flash, self.flash_token)

    async def _clear_flash(self, token):
        await asyncio.sleep(2.8)
        if token == self.flash_token and self.flash and not self.flash_sticky:
            self.flash = None
            try:
                self.slot_island.content = self.island_pill()
                self.slot_island.update()
            except Exception:  # The island is not on screen any more
                pass

    def status_rows(self):
        t, a, state, n = self.t, self.cur, self.state(), len(self.pending())
        if state == "missing":
            return [(I.USB, t("Location"), t(a["place"]), "mute"), (I.USB_OFF, t("Status"), t("Not connected"), "bad"),
                    (I.SCHEDULE, t("Last seen"), t("yesterday, 18:20"), "mute")]
        offline = state == "offline"
        publication = (t("Unknown (offline)"), "mute") if offline else \
            (t("Published"), "ok") if a["published"] else (t("Not published"), "warn")
        requests = (t("{n} waiting", n=n), "warn") if n else (t("None waiting"), "mute" if offline else "ok")
        backup = (t("Saved on {date}", date=a["backup"]), "ok") if a["backup"] else (t("Not backed up yet"), "warn")
        return [(I.KEY, t("Keys"), t("{n} keys, all usable", n=a["keys"]), "ok"),
                (I.CLOUD_QUEUE, t("Publication"), *publication), (I.INBOX, t("Requests"), *requests),
                (I.SAVE_ALT, t("Backup"), *backup), (I.DNS_OUTLINED, t("Gateway"), GATEWAY_HOST, "mute"),
                (I.SCHEDULE, t("Last check"), t(self.m["checked"]), "mute")]

    def island_layers(self):
        """The island, expanded in place: reading up there, the two actions down under the thumb."""
        t = self.t
        tone, icon, text = self.island_info(with_flash=False)
        close = self.backer(self.origin)
        marks = {"ok": (I.CHECK_CIRCLE, OK_LAMP), "warn": (I.ERROR, WARN), "bad": (I.CANCEL, "#FF8F8F"),
                 "mute": (None, None)}

        def row(row_icon, label, value, row_tone):
            mark, color = marks[row_tone]
            return ft.Row([ft.Icon(row_icon, size=20, color=alpha(WHITE, 0.7)), T(label, 15, M, alpha(WHITE, 0.75)),
                           T(value, 15.5, B, WHITE, expand=True, text_align=ft.TextAlign.RIGHT, max_lines=1,
                             overflow=ELLIPSIS),
                           ft.Icon(mark, size=18, color=color) if mark else gap(w=18)],
                          spacing=10, vertical_alignment=CENTER)

        header = ft.Row([self.lamp(tone if tone != "busy" else "ok", icon or I.CHECK, 38),
                         T(text, 19, X, WHITE, lh=1.15, expand=True),
                         ft.Container(width=44, height=44, border_radius=22, bgcolor=alpha(WHITE, 0.14), alignment=MID,
                                      on_click=close, tooltip=t("Close"),
                                      content=ft.Icon(I.KEYBOARD_ARROW_UP, color=WHITE, size=24))],
                        spacing=12, vertical_alignment=CENTER)
        expanded = ft.Container(
            margin=ft.Margin.only(left=10, right=10, top=SB_H + 8), bgcolor=INK, border_radius=30,
            padding=ft.Padding.only(left=14, right=14, top=12, bottom=18),
            shadow=ft.BoxShadow(blur_radius=30, color=alpha("#000000", 0.4), offset=ft.Offset(0, 10)),
            content=ft.Column([header, ft.Container(height=1, bgcolor=alpha(WHITE, 0.16)),
                               *[ft.Container(padding=ft.Padding.symmetric(horizontal=6), content=row(*r))
                                 for r in self.status_rows()],
                               ft.Container(padding=ft.Padding.only(left=6, right=6, top=4), content=T(
                                   t("Pull down on Home to check again, or use the button below."), 13.5, M,
                                   alpha(WHITE, 0.62), lh=1.3))],
                              spacing=13, tight=True))
        label = "Try again" if self.state() in ("missing", "offline") else "Check now"
        bottom = ft.Container(
            bgcolor=PAPER, border_radius=ft.BorderRadius.only(top_left=30, top_right=30),
            content=ft.Column([self.bar(pill(t(label), self.check_now, icon=I.REFRESH, expand=True), back=close,
                                        back_icon=I.CLOSE, back_tip="Close", pad_top=14), home_indicator()],
                              spacing=0, tight=True))
        return [ft.Container(bgcolor=alpha("#050912", 0.55), on_click=close),
                ft.Column([expanded, ft.Container(expand=True, on_click=close), bottom], spacing=0,
                          horizontal_alignment=STRETCH)]

    # ================================================================ thumb zone: bar, dock, keyboard inset

    def bar(self, *actions, back=None, back_icon=I.ARROW_BACK, back_tip="Back", pad_top=10):
        """The action bar of a sheet or flow: Back in the bottom corner, the main action under the thumb."""
        items = []
        if back is not None:
            handler = back if callable(back) else self.backer(back)
            items.append(round_button(back_icon, handler, tooltip=self.t(back_tip)))
        items += list(actions) or [grow()]
        if self.m["hand"] == "left":
            items.reverse()
        return ft.Container(padding=ft.Padding.only(left=16, right=16, top=pad_top, bottom=8),
                            content=ft.Row(items, spacing=10, vertical_alignment=CENTER))

    def inset(self, live=True):
        """Bottom safe area: the home indicator, replaced by the keyboard while a field has the focus."""
        if not live:
            return home_indicator()
        self.kb_slot = ft.Container(visible=self.kb_on, content=keyboard(self.W, self.lang))
        self.hi_slot = ft.Container(visible=not self.kb_on, content=home_indicator())
        return ft.Column([self.kb_slot, self.hi_slot], spacing=0, tight=True, horizontal_alignment=STRETCH)

    def _focus(self, e=None):
        if not self.kb_on:
            self.kb_on = True
            self.kb_slot.visible, self.hi_slot.visible = True, False
            self.page.update()

    def dock(self, active):
        n = len(self.pending()) if self.state() == "pending" else 0

        def cell(key, icon, label, handler):
            on = key == active
            fg = INK if on else WHITE
            lead = ft.Icon(icon, size=22, color=fg)
            if key == "requests" and n:
                lead = ft.Container(width=24, height=24, border_radius=12, bgcolor=WARN, alignment=MID,
                                    content=T(str(n), 14.5, X, INK))
            return ft.Container(expand=True, height=52, border_radius=26, bgcolor=WHITE if on else None,
                                alignment=MID, on_click=handler, ink=not on,
                                content=ft.Row([lead, T(self.t(label), 15.5, B, fg, max_lines=1)], tight=True,
                                               spacing=7, vertical_alignment=CENTER))

        return ft.Container(
            height=64, border_radius=32, bgcolor=INK, padding=6,
            shadow=ft.BoxShadow(blur_radius=18, color=alpha(INK, 0.28), offset=ft.Offset(0, 6)),
            content=ft.Row([cell("home", I.SHIELD, "Home", self.top("/")),
                            cell("requests", I.INBOX, "Requests", self.top("/requests")),
                            cell("more", I.APPS, "More", self.nav("/sheet/menu"))], spacing=4))

    def thumb_zone(self, active, primary=None, secondary=None):
        items = [x for x in (secondary, primary) if x is not None] + [self.dock(active)]
        return ft.Container(padding=ft.Padding.only(left=14, right=14, top=6, bottom=4),
                            content=ft.Column(items, spacing=10, tight=True, horizontal_alignment=STRETCH))

    def sheet(self, body, bar, back="/", title=None, tall=False, scrim=0.52, title_color=INK, lead=None,
              trailing=None, live=True):
        """A bottom sheet: grabber, title, body, action bar, then the safe area or the keyboard."""
        close = self.backer(back)
        head = [ft.Container(height=24, alignment=MID, on_click=close, tooltip=self.t("Close"),
                             content=ft.Container(width=44, height=5, border_radius=3, bgcolor=alpha(INK, 0.28)))]
        if title:
            row = ([lead] if lead else []) + [T(title, 25, X, title_color, lh=1.1, expand=True)] + \
                ([trailing] if trailing else [])
            head.append(ft.Container(padding=ft.Padding.only(left=20, right=8 if trailing else 20, bottom=12),
                                     content=ft.Row(row, spacing=12, vertical_alignment=CENTER)))
        panel = ft.Container(
            bgcolor=PAPER, expand=tall, border_radius=ft.BorderRadius.only(top_left=30, top_right=30),
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            content=ft.Column([*head, ft.Container(padding=ft.Padding.symmetric(horizontal=18), content=body,
                                                   expand=tall), bar, self.inset(live)],
                              spacing=0, tight=not tall, horizontal_alignment=STRETCH))
        above = ft.Container(height=SB_H + ISLAND_H + 6, on_click=close) if tall else \
            ft.Container(expand=True, on_click=close)
        return [ft.Container(bgcolor=alpha("#050912", scrim)),
                ft.Column([above, panel], spacing=0, horizontal_alignment=STRETCH)]

    # ================================================================ actions (all simulated)

    def copy_id(self, e=None):
        self.set_flash("ok", I.CHECK, "Authenticator ID copied")
        if self.path in ("/", "/requests") or self.path.startswith("/state"):
            self.render()
        else:
            self.back(self.origin)

    def check_now(self, e=None):
        """Manual gateway check: the island shows the progress, then the result."""
        previous = self.m["net"] if self.m["net"] != "checking" else "online"
        self.m["net"], self.flash = "checking", None
        if self.path in ("/", "/requests", "/requests/history") or self.path.startswith("/state"):
            self.render()
        else:
            self.back(self.origin)
        self.page.run_task(self._finish_check, previous)

    async def _finish_check(self, previous):
        await asyncio.sleep(1.5)
        self.m["net"] = previous
        if not self.cur["reachable"]:
            self.set_flash("bad", I.USB_OFF, "Still not connected")
        elif previous == "offline":
            self.set_flash("mute", I.WIFI_OFF, "Still offline")
        else:
            self.m["checked"] = "just now"
            self.set_flash("ok", I.CHECK, "Up to date" if self.pending() else "Up to date · no new request")
        if self.path in ("/", "/requests", "/requests/history", "/island") or self.path.startswith("/state"):
            self.render()

    def run_busy(self, text, done, seconds=1.1):
        """A crypto operation: blocking overlay, then `done()`."""
        async def task():
            await asyncio.sleep(seconds)
            self.busy = None
            done()
        self.busy = self.t(text)
        self.render()
        self.page.run_task(task)

    def switch_to(self, index):
        self.m["current"] = index
        self.top("/")()

    def switch_language(self, lang):
        path = self.path
        self.lang = lang
        self._goto(path)

    # ================================================================ home

    def pass_card(self, a):
        t, off = self.t, not a["reachable"]
        white = alpha(WHITE, 0.18)
        place_icon = I.USB_OFF if off else I.SMARTPHONE if a["kind"] == "phone" else I.USB
        place = ft.Container(bgcolor=white, border_radius=17, padding=ft.Padding.symmetric(horizontal=11, vertical=6),
                             content=ft.Row([ft.Icon(place_icon, size=17, color=WHITE), T(t(a["place"]), 14, B, WHITE)],
                                            tight=True, spacing=6, vertical_alignment=CENTER))
        corner = T(t("Not connected"), 14, B, WHITE) if off else ft.Container(
            width=46, height=46, border_radius=23, bgcolor=white, alignment=MID, on_click=self.nav("/sheet/share"),
            tooltip=t("Authenticator ID"), content=ft.Icon(I.QR_CODE_2, size=24, color=WHITE))
        id_row = ft.Container(
            on_click=None if off else self.copy_id, border_radius=14, tooltip=None if off else t("Copy ID"),
            content=ft.Row([T("ID " + self.tail(a["uid"]), 15.5, S, alpha(WHITE, 0.92)),
                            ft.Icon(I.CONTENT_COPY, size=16, color=alpha(WHITE, 0 if off else 0.85))],
                           tight=True, spacing=8, vertical_alignment=CENTER))
        content = ft.Column([ft.Row([place, grow(), corner], vertical_alignment=CENTER), grow(),
                             T(a["owner"], 26, X, WHITE, max_lines=1, overflow=ELLIPSIS),
                             ft.Row([id_row, grow(), T(t("{n} keys", n=a["keys"]), 14, S, alpha(WHITE, 0.8))],
                                    vertical_alignment=CENTER)], spacing=3)
        return ft.Container(
            margin=ft.Margin.symmetric(horizontal=5), border_radius=28, clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            gradient=ft.LinearGradient(begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT,
                                       colors=TINTS["off" if off else a["tint"]]),
            on_long_press=None if off else self.nav("/sheet/share"),
            content=ft.Stack([ft.Container(ft.Icon(I.SHIELD, size=170, color=alpha(WHITE, 0.08)), right=-34, bottom=-52),
                              ft.Container(padding=ft.Padding.only(left=18, right=14, top=14, bottom=14),
                                           content=content, left=0, top=0, right=0, bottom=0)]))

    def add_card(self):
        t = self.t
        return ft.Container(
            margin=ft.Margin.symmetric(horizontal=5), border_radius=28, bgcolor=alpha(INK, 0.04),
            border=ft.Border.all(2, LINE), alignment=MID, on_click=self.nav("/add"), padding=16,
            content=ft.Column([ft.Container(width=52, height=52, border_radius=26, bgcolor=INK, alignment=MID,
                                            content=ft.Icon(I.ADD, color=WHITE, size=28)),
                               T(t("Add an authenticator"), 18, B),
                               T(t("Create, restore or use one you already have"), 14, M, TEXT_2,
                                 text_align=ft.TextAlign.CENTER)],
                              tight=True, spacing=6, horizontal_alignment=CENTER))

    def pass_dots(self):
        t, n, i = self.t, len(self.m["auths"]), self.pager_index
        dots = [ft.Container(width=22 if k == i else 8, height=8, border_radius=4,
                             bgcolor=INK if k == i else alpha(INK, 0.25)) for k in range(n + 1)]
        label = t("{i} of {n}", i=i + 1, n=n) if i < n else ""
        return ft.Container(height=46, padding=ft.Padding.only(left=24, right=8), content=ft.Row(
            [ft.Row(dots, spacing=5, tight=True), T(label, 14, S, TEXT_2), grow(),
             link(t("Switch"), self.nav("/sheet/switch"), icon=I.SWAP_HORIZ, color=INK)],
            vertical_alignment=CENTER, spacing=10))

    def quick_actions(self):
        t, a = self.t, self.cur

        def action(icon, label, handler, dot=False):
            d = 56 if self.H >= 820 else 52  # Still above the 48 dp minimum on short phones
            circle = ft.Container(width=d, height=d, border_radius=d / 2, bgcolor=CARD, border=ft.Border.all(1.5, LINE),
                                  alignment=MID, content=ft.Icon(icon, size=24, color=INK))
            if dot:  # "Not backed up yet": a mark, plus the text in the island sheet
                circle = ft.Stack([circle, ft.Container(width=14, height=14, border_radius=7, bgcolor=WARN,
                                                        border=ft.Border.all(2, PAPER), right=0, top=0)],
                                  width=d, height=d)
            return ft.Container(expand=True, on_click=handler, border_radius=18, padding=ft.Padding.only(bottom=6),
                                clip_behavior=ft.ClipBehavior.NONE,
                                content=ft.Column(
                [circle, T(label, 13, S, INK, text_align=ft.TextAlign.CENTER, max_lines=2, lh=1.2)],
                tight=True, spacing=5, horizontal_alignment=CENTER))

        return ft.Row([action(I.CONTENT_COPY, t("Copy ID"), self.copy_id),
                       action(I.QR_CODE_2, t("Show QR"), self.nav("/sheet/share")),
                       action(I.SAVE_ALT, t("Back up"), self.nav("/sheet/backup"), dot=not a["backup"]),
                       action(I.PASSWORD, t("Check passphrase"), self.nav("/sheet/check"))],
                      spacing=4, vertical_alignment=START)

    def request_row(self, r):
        t = self.t
        done = r["status"] != "PENDING"
        meta = " · ".join([self.plural(len(r["recordings"]), "1 recording", "{n} recordings"),
                           self.plural(r["keys"], "1 key", "{n} keys"), t(r["ago"])])
        trailing = ft.Icon(I.CHEVRON_RIGHT, color=TEXT_2, size=24)
        tone, icon = ("accent", I.GAVEL) if not done else ("ok", I.CHECK) if r["status"] == "ACCEPTED" \
            else ("bad", I.CLOSE)
        texts = [T(t(r["desc"]), 16, B, lh=1.2, max_lines=2, overflow=ELLIPSIS),
                 T(meta, 13.5, M, TEXT_2, lh=1.2)]
        if done:
            texts.append(ft.Row([chip(t("Accepted") if r["status"] == "ACCEPTED" else t("Rejected"),
                                      I.CHECK if r["status"] == "ACCEPTED" else I.CLOSE,
                                      "ok" if r["status"] == "ACCEPTED" else "bad")], tight=True))
        return card(ft.Row([icon_tile(icon, tone), ft.Column(texts, spacing=4, tight=True, expand=True), trailing],
                           spacing=12, vertical_alignment=CENTER),
                    on_click=self.nav("/requests/%d" % r["id"]), padding=ft.Padding.only(left=12, right=8, top=12, bottom=12))

    def hero(self, label, tone, title, text=None, extra=()):
        items = [eyebrow(label, tone), T(title, 28, X, lh=1.1)]
        if text:
            items.append(T(text, 16, M, TEXT_2, lh=1.32))
        return [*items, *extra]

    def home_body(self):
        t, m, state = self.t, self.m, self.state()
        if self.pager_index >= len(m["auths"]):
            blocks = self.hero(t("NEXT STEP"), "accent", t("Add an authenticator"),
                               t("Create, restore or use one you already have"))
            return ft.Container(padding=ft.Padding.only(left=22, right=22, bottom=10),
                                content=ft.Column([grow(), *blocks], spacing=10, horizontal_alignment=STRETCH))
        a, pending = self.cur, self.pending()
        quick = True
        if state == "healthy":
            blocks = self.hero(t("NOTHING TO DO"), "ok", t("You are all set."), t(
                "You will be asked here when someone needs your approval to decrypt recordings."))
        elif state == "pending":
            rows = [self.request_row(r) for r in pending[:2]]
            blocks = self.hero(t("YOUR DECISION IS NEEDED"), "warn", self.plural(
                len(pending), "1 request needs your decision", "{n} requests need your decision"), extra=rows)
            quick = False  # One thing at a time: the shortcuts stay on the pass (ID, QR) and in More
        elif state == "unpublished":
            blocks = self.hero(t("NEXT STEP"), "warn", t("Publish your authenticator"), t(
                "So that people can choose you as Key Guardian. Until then, nobody can send you a request."))
        elif state == "missing":
            name = a["place"].split()[-1]
            blocks = self.hero(t("PROBLEM"), "bad", t("Your USB key is not connected"), t(
                "Plug “{name}” into this phone (USB-C or OTG adapter), then try again.", name=name))
            quick = False
        elif state == "offline":
            blocks = self.hero(t("OFFLINE"), "mute", t("The gateway cannot be reached"), t(
                "Shown as last known {time}. Check your connection, then try again.", time=t(m["checked"])))
        else:
            blocks = self.hero(t("PLEASE WAIT"), "mute", t("Asking the gateway…"), t("This only takes a moment."))
        column = [grow(), *blocks]
        if quick:
            column += [gap(10), self.quick_actions()]
        return ft.Container(padding=ft.Padding.only(left=22, right=22, bottom=8),
                            content=ft.Column(column, spacing=10, horizontal_alignment=STRETCH))

    def home_thumb(self):
        t, state, primary, secondary = self.t, self.state(), None, None
        if self.pager_index >= len(self.m["auths"]):
            primary = pill(t("Add an authenticator"), self.nav("/add"), icon=I.ADD)
        elif state == "healthy":
            primary = pill(t("Check for requests"), self.check_now, kind="calm", icon=I.REFRESH)
        elif state == "pending":
            primary = pill(self.plural(len(self.pending()), "Review 1 request", "Review {n} requests"),
                           self.top("/requests"), trailing=I.ARROW_FORWARD)
        elif state == "unpublished":
            primary = pill(t("Publish my authenticator"), self.nav("/sheet/publish"), icon=I.CLOUD_UPLOAD_OUTLINED)
        elif state in ("missing", "offline"):
            primary = pill(t("Try again"), self.check_now, icon=I.REFRESH)
            if state == "missing":
                secondary = link(t("Use another authenticator"), self.nav("/sheet/switch"), icon=I.SWAP_HORIZ, color=INK)
        else:
            primary = pill(t("Checking…"), disabled=True, kind="calm")
        return self.thumb_zone("home", primary, secondary)

    def home(self):
        m = self.m
        self.pager_index = m["current"]
        pass_h = 186 if self.H >= 820 else 152  # Short phones: a slimmer pass keeps the hero and its actions whole
        self.slot_dots = ft.Container(content=self.pass_dots())
        self.slot_body = ft.Container(expand=True, content=self.home_body())
        self.slot_thumb = ft.Container(content=self.home_thumb())
        pager = ft.Container(height=pass_h, content=ft.PageView(
            controls=[*[self.pass_card(a) for a in m["auths"]], self.add_card()], selected_index=m["current"],
            viewport_fraction=0.9, on_change=self._swiped))
        body = ft.GestureDetector(content=self.slot_body, expand=True, on_vertical_drag_update=self._pull,
                                  on_vertical_drag_end=self._pull_end)
        return self.screen(status_bar(), self.island(), pager, self.slot_dots, body, self.slot_thumb, home_indicator())

    def _swiped(self, e):
        """Swiping the passes switches authenticator; only what depends on it is redrawn."""
        self.pager_index = int(e.data)
        if self.pager_index < len(self.m["auths"]):
            self.m["current"] = self.pager_index
        self.flash = None
        self.slot_island.content = self.island_pill()
        self.slot_dots.content = self.pass_dots()
        self.slot_body.content = self.home_body()
        self.slot_thumb.content = self.home_thumb()
        self.page.update()

    def _pull(self, e):
        self.pull += e.primary_delta or 0

    def _pull_end(self, e):
        pulled, self.pull = self.pull, 0.0
        if pulled > 60 and self.state() != "checking":  # Pull down to refresh; "Check for requests" does the same
            self.check_now()

    # ================================================================ requests

    def requests_base(self, tab, empty=False):
        t, state = self.t, self.state()
        self.origin = "/requests"
        pending = [] if empty else self.pending()
        history = [r for r in self.reqs() if r["status"] != "PENDING"]
        primary = None

        def empty_state(icon, title, text=None, tone="mute"):
            items = [icon_tile(icon, tone, 76, 38), T(title, 21, X, text_align=ft.TextAlign.CENTER)]
            if text:
                items.append(T(text, 15.5, M, TEXT_2, text_align=ft.TextAlign.CENTER, lh=1.32))
            return ft.Container(expand=True, alignment=ft.Alignment.BOTTOM_CENTER,
                                padding=ft.Padding.only(left=34, right=34, bottom=44),
                                content=ft.Column(items, tight=True, spacing=12, horizontal_alignment=CENTER))

        if state == "missing":
            subtitle = t("USB key not connected")
            listing = empty_state(I.USB_OFF, t("Your USB key is not connected"),
                                  t("Requests are out of reach while the USB key is not connected."), "bad")
        elif state == "unpublished":
            subtitle = t("Not published yet")
            listing = empty_state(I.CLOUD_OFF, t("Not published yet"), t(
                "Once published, the requests of people who need your approval will appear here."), "warn")
            primary = pill(t("Publish my authenticator"), self.nav("/sheet/publish"), icon=I.CLOUD_UPLOAD_OUTLINED)
        elif tab == "pending":
            subtitle = self.plural(len(pending), "1 is waiting for your decision", "{n} are waiting for your decision") \
                if pending else t("Nothing is waiting for you")
            listing = self.request_list(pending) if pending else empty_state(I.INBOX, t("No pending request"), t(
                "You will be asked here when someone needs your approval to decrypt recordings."), "ok")
        else:
            subtitle = t("What you have already answered")
            listing = self.request_list(history) if history else empty_state(I.HISTORY, t("No request handled yet."))
        header = ft.Container(padding=ft.Padding.only(left=22, right=22, top=6), content=ft.Column(
            [T(t("Requests"), 36, X, lh=1.05), T(subtitle, 16, M, TEXT_2)], spacing=2, tight=True))
        tabs = segmented([("pending", t("Pending ({n})", n=len(pending))), ("history", t("History"))], tab,
                         lambda v: self._goto("/requests" if v == "pending" else "/requests/history"), height=52)
        tabs.expand = True
        tools = ft.Container(padding=ft.Padding.only(left=14, right=14, top=4, bottom=2), content=ft.Row(
            [tabs, round_button(I.REFRESH, self.check_now, tooltip=t("Refresh"), size=52)], spacing=8))
        return self.screen(status_bar(), self.island(), header, listing, tools,
                           self.thumb_zone("requests", primary), home_indicator())

    def request_list(self, requests):
        """Bottom-anchored, like a chat: the rows sit just above the thumb, and scroll up when there are many."""
        return ft.ListView(controls=[self.request_row(r) for r in requests], reverse=True, spacing=10, expand=True,
                           padding=ft.Padding.only(left=14, right=14, top=10, bottom=8))

    def requests_screen(self, parts):
        head = parts[0] if parts else ""
        self.origin = "/requests"
        tab = "history" if head == "history" else "pending"
        if head.isdigit():
            request = next((r for r in self.m["requests"] if r["id"] == int(head)), None)
            if request:
                tab = "pending" if request["status"] == "PENDING" else "history"
                return [self.requests_base(tab), *self.request_layers(request, parts[1:])]
        layers = [self.requests_base(tab, empty=head == "empty")]
        if head == "island":
            layers += self.island_layers()
        return layers

    def recording_row(self, request, index, recording):
        t = self.t
        opened = self.open_recording == (request["id"], index)

        def toggle(e):
            self.open_recording = None if opened else (request["id"], index)
            self.render()

        items = [ft.Row([icon_tile(I.VIDEOCAM_OUTLINED, "mute", 42, 22),
                         ft.Column([T(recording["name"], 15, B, max_lines=1, overflow=ELLIPSIS),
                                    T("ID %s · %s" % (self.tail(recording["tail"]), self.plural(
                                        recording["keys"], "1 key", "{n} keys")), 13.5, M, TEXT_2)],
                                   spacing=2, tight=True, expand=True),
                         ft.Icon(I.EXPAND_LESS if opened else I.EXPAND_MORE, color=TEXT_2)],
                        spacing=12, vertical_alignment=CENTER)]
        if opened:
            items.append(ft.Container(height=1, bgcolor=LINE))
            for label, status in recording["key_rows"]:
                tone = "ok" if status == "Decrypted" else "warn"
                items.append(ft.Row([ft.Icon(I.KEY, size=18, color=TEXT_2), T(label, 14.5, S, expand=True),
                                     chip(t(status), tone=tone)], spacing=8, vertical_alignment=CENTER))
            for label, value in recording["meta"]:
                items.append(ft.Row([T(t(label), 14, M, TEXT_2, width=92), T(t(value), 14.5, S, expand=True)],
                                    spacing=8))
        return card(ft.Column(items, spacing=9, tight=True), on_click=toggle, padding=12, radius=20)

    def request_layers(self, r, sub):
        t = self.t
        back = "/requests" if r["status"] == "PENDING" else "/requests/history"
        base = "/requests/%d" % r["id"]
        status = {"PENDING": chip(t("Pending"), I.SCHEDULE, "warn"), "ACCEPTED": chip(t("Accepted"), I.CHECK, "ok"),
                  "REJECTED": chip(t("Rejected"), I.CLOSE, "bad")}[r["status"]]
        k, m = r["keys"], len(r["recordings"])
        summary = t("This request asks you to unlock 1 key for 1 recording.") if (k, m) == (1, 1) else \
            t("This request asks you to unlock {k} keys for {m} recordings.", k=k, m=m)

        def toggle_tech(e):
            self.tech_open = not self.tech_open
            self.render()

        tech = [ft.Row([ft.Icon(I.INFO_OUTLINE, size=20, color=TEXT_2), T(t("Technical details"), 15.5, B, expand=True),
                        ft.Icon(I.EXPAND_LESS if self.tech_open else I.EXPAND_MORE, color=TEXT_2)],
                       spacing=10, vertical_alignment=CENTER)]
        if self.tech_open:
            tech += [kv(t("Request ID"), r["uid"]), kv(t("Requester ID"), r["requestor"]),
                     kv(t("Requester's response key"), r["response_key"])]
        body = ft.Column(
            [ft.Row([status, T("%s · %s" % (t("Received {time}", time=t(r["ago"])), t(r["date"])), 13.5, M,
                               TEXT_2, expand=True, lh=1.25)], spacing=8, vertical_alignment=CENTER),
             T(t(r["desc"]), 23, X, lh=1.15), note(summary, I.KEY, "accent"), gap(2),
             T(t("RECORDINGS"), 12.5, B, TEXT_2, spacing=1.1),
             *[self.recording_row(r, i, rec) for i, rec in enumerate(r["recordings"])],
             card(ft.Column(tech, spacing=10, tight=True), on_click=toggle_tech, padding=14, radius=20,
                  bgcolor=None, border=ft.Border.all(1.5, LINE)), gap(4)],
            spacing=10, scroll=ft.ScrollMode.AUTO, expand=True)
        if r["status"] == "PENDING":
            bar = self.bar(pill(t("Reject"), self.nav(base + "/reject"), kind="danger_outline", expand=2),
                           pill(t("Accept"), self.nav(base + "/accept"), icon=I.LOCK_OPEN, expand=3), back=back)
        else:
            bar = self.bar(pill(t("Back"), self.backer(back), kind="outline", icon=I.ARROW_BACK, expand=True))
        stacked = sub[:1] in (["accept"], ["reject"])
        layers = self.sheet(body, bar, back, tall=True, live=not stacked)
        if sub[:1] == ["accept"]:
            layers += self.accept_layers(r, sub[1:])
        elif sub[:1] == ["reject"]:
            layers += self.reject_layers(r)
        return layers

    def request_recap(self, r):
        meta = " · ".join([self.plural(r["keys"], "1 key", "{n} keys"),
                           self.plural(len(r["recordings"]), "1 recording", "{n} recordings")])
        return card(ft.Row([icon_tile(I.GAVEL, "accent", 40, 20),
                            ft.Column([T(self.t(r["desc"]), 15, B, max_lines=1, overflow=ELLIPSIS),
                                       T(meta, 13.5, M, TEXT_2)], spacing=1, tight=True, expand=True)],
                           spacing=10, vertical_alignment=CENTER), padding=10, radius=18)

    def hint_line(self):
        return ft.Row([ft.Icon(I.LIGHTBULB_OUTLINE, size=19, color=ACCENT),
                       T(self.t("Hint: {hint}", hint=self.t(self.cur["hint"])), 15, B, expand=True, lh=1.2)],
                      spacing=8, vertical_alignment=START)

    def accept_layers(self, r, sub):
        """The deliberate step: no swipe, the passphrase. Hint above the field, error under it, sheet stays."""
        t = self.t
        base = "/requests/%d" % r["id"]

        def changed(e):
            self.accept_value = e.control.value

        def done():
            r.update(status="ACCEPTED", ago="today")
            self.hist.clear()
            self.set_flash("ok", I.CHECK, "Request approved")
            self._goto("/requests")

        def submit(e=None):
            if len(self.accept_value.strip()) >= 8 and self.accept_value != "sunny lighthouse":
                self.accept_error = False
                self.run_busy("Unlocking keys…", done)
            else:
                self.accept_error = True
                self.render()

        items = [self.request_recap(r)]
        if sub[:1] == ["resumed"]:
            items.append(note(t("For your safety, the passphrase was cleared while the app was in the background."),
                              I.SHIELD_OUTLINED, "warn"))
        else:
            items.append(ft.Row([ft.Icon(I.LOCK_OUTLINE, size=18, color=TEXT_2), T(t(
                "Your passphrase unlocks your keys on this device only; it is never sent."), 14, M, TEXT_2, lh=1.25,
                expand=True)], spacing=8, vertical_alignment=START))
        items += [self.hint_line(), field(t("Passphrase"), self.accept_value, password=True, error=self.accept_error,
                                          on_change=changed, on_focus=self._focus, on_submit=submit)]
        if self.accept_error:
            items.append(error_line(t("Wrong passphrase, please try again")))
        bar = self.bar(pill(t("Unlock and approve"), submit, icon=I.LOCK_OPEN, expand=True), back=base)
        return self.sheet(ft.Column(items, spacing=10, tight=True, horizontal_alignment=STRETCH), bar, base,
                          title=t("Approve this request"),
                          scrim=0.42)

    def reject_layers(self, r):
        t = self.t
        base = "/requests/%d" % r["id"]

        def done(e=None):
            r.update(status="REJECTED", ago="today")
            self.hist.clear()
            self.set_flash("mute", I.BLOCK, "Request rejected")
            self._goto("/requests")

        body = ft.Column([self.request_recap(r), T(t(
            "The requester will not be able to decrypt these recordings with your keys. This cannot be undone."),
            16, M, INK, lh=1.32)], spacing=12, tight=True)
        bar = self.bar(pill(t("Reject"), done, kind="danger", icon=I.BLOCK, expand=True), back=base)
        return self.sheet(body, bar, base, title=t("Reject this request?"), scrim=0.42)

    # ================================================================ sheets over Home

    def sheet_switch(self, sub):
        t, m = self.t, self.m
        rows = []
        if not m["auths"]:  # First launch, "I already have one": what the scan found on the plugged USB keys
            for a in AUTHS:
                if a["kind"] == "usb" and a["reachable"]:
                    rows.append(card(ft.Row([icon_tile(I.USB, "accent"), ft.Column(
                        [T(t(a["place"]), 16.5, B), T("%s · ID %s" % (a["owner"], self.tail(a["uid"], 4)), 14, M,
                                                      TEXT_2, max_lines=1, overflow=ELLIPSIS)],
                        spacing=2, tight=True, expand=True), chip(t("Use"), I.ARROW_FORWARD, "accent")],
                        spacing=12, vertical_alignment=CENTER), on_click=lambda e, a=a: self.adopt(a), padding=12))
        for index, a in enumerate(m["auths"]):
            current, off = index == m["current"], not a["reachable"]
            detail = t("Not connected · last seen yesterday") if off else "%s · ID %s" % (a["owner"], self.tail(a["uid"], 4))
            mark = chip(t("Current"), I.CHECK, "accent") if current else \
                ft.Icon(I.RADIO_BUTTON_UNCHECKED, color=TEXT_2, size=24)
            icon = I.USB_OFF if off else I.SMARTPHONE if a["kind"] == "phone" else I.USB
            rows.append(card(ft.Row([icon_tile(icon, "mute" if off else "accent"),
                                     ft.Column([T(t(a["place"]), 16.5, B), T(detail, 14, M, TEXT_2, max_lines=1,
                                                                             overflow=ELLIPSIS)],
                                               spacing=2, tight=True, expand=True), mark],
                                    spacing=12, vertical_alignment=CENTER),
                             on_click=lambda e, i=index: self.switch_to(i), padding=12,
                             border=ft.Border.all(2.5, ACCENT) if current else None))
        small = dict(height=44, size=15, kind="tonal", expand=True)
        rows.append(card(ft.Column([
            ft.Row([icon_tile(I.FOLDER_OUTLINED, "mute"),
                    ft.Column([T(t("Folder Documents/Guardian"), 16.5, B), T(t("Empty"), 14, M, TEXT_2)], spacing=2,
                              tight=True, expand=True)], spacing=12, vertical_alignment=CENTER),
            ft.Row([pill(t("Create here"), self.nav("/wizard/name"), icon=I.ADD, **small),
                    pill(t("Restore here"), self.nav("/restore"), icon=I.RESTORE, **small)], spacing=8)],
            spacing=10, tight=True), padding=12))
        rows.append(link(t("Choose another folder…"), self.nav("/sheet/switch"), icon=I.FOLDER_OPEN, color=INK))

        def rescan(e=None):
            self.set_flash("ok", I.CHECK, "Rescan done")
            self.back(self.origin)

        bar = self.bar(pill(t("Rescan"), rescan, kind="outline", icon=I.REFRESH, expand=True), back=self.origin)
        title = t("Switch authenticator") if m["auths"] else t("Use an existing authenticator")
        return self.sheet(ft.Column(rows, spacing=8, tight=True), bar, self.origin, title=title)

    def adopt(self, found):
        """An authenticator found on a USB key becomes the current one (nothing is copied)."""
        self.m["auths"].append(dict(found))
        self.m["current"] = len(self.m["auths"]) - 1
        self.top("/")()

    def sheet_add(self, sub):
        t = self.t
        base = "/" if self.m["auths"] else "/welcome"

        def row(icon, title, text, path, tone="mute"):
            return card(ft.Row([icon_tile(icon, tone), ft.Column([T(title, 16.5, B), T(text, 14, M, TEXT_2)], spacing=2,
                                                                 tight=True, expand=True),
                                ft.Icon(I.CHEVRON_RIGHT, color=TEXT_2)], spacing=12, vertical_alignment=CENTER),
                        on_click=self.nav(path), padding=12)

        rows = [row(I.ADD_CIRCLE_OUTLINE, t("Create a new authenticator"),
                    t("Generate your keys, protected by a passphrase"), "/wizard/where", "accent"),
                row(I.RESTORE, t("Restore from a backup"), t("Use a ZIP archive exported earlier"), "/restore"),
                row(I.USB, t("I already have one"), t("On a USB key or in a folder"), "/sheet/switch")]
        return self.sheet(ft.Column(rows, spacing=8, tight=True), self.bar(back=base), base,
                          title=t("Add an authenticator"))

    def sheet_menu(self, sub):
        """Everything rare. The destructive entry is at the top, out of the thumb's natural arc, on purpose."""
        t = self.t
        usable = self.state() not in ("missing", "none")
        a = self.cur

        def tile(icon, label, path, caption=None, tone="mute", enabled=True):
            texts = [T(label, 16, B, lh=1.15, max_lines=2)]
            if caption:
                texts.append(T(caption, 13, S, TEXT_2, max_lines=1, overflow=ELLIPSIS))
            return card(ft.Column([icon_tile(icon, tone, 42, 22), ft.Column(texts, spacing=1, tight=True)], spacing=8,
                                  tight=True),
                        on_click=self.nav(path) if enabled else None, padding=14, expand=True, height=118,
                        opacity=1 if enabled else 0.4)

        backup_caption = t("Saved on {date}", date=a["backup"]) if a["backup"] else t("Not backed up yet")
        grid = [ft.Row([tile(I.PASSWORD, t("Check passphrase"), "/sheet/check", enabled=usable),
                        tile(I.SAVE_ALT, t("Back up"), "/sheet/backup", backup_caption,
                             "mute" if a["backup"] else "warn", usable)], spacing=8),
                ft.Row([tile(I.INFO_OUTLINE, t("Technical details"), "/details", enabled=usable),
                        tile(I.ADD_CIRCLE_OUTLINE, t("Add or restore"), "/add")], spacing=8),
                ft.Row([tile(I.SETTINGS_OUTLINED, t("Settings"), "/settings"),
                        tile(I.HELP_OUTLINE, t("Help"), "/help")], spacing=8),
                ft.Container(padding=ft.Padding.only(top=4), alignment=MID, content=T(
                    t("Authenticator v{version} by Witness Angel", version=APP_VERSION), 13, M, TEXT_2))]
        danger = link(t("Destroy authenticator…"), self.nav("/danger"), color=BAD, icon=I.DELETE_FOREVER_OUTLINED,
                      size=14.5) if usable else None
        bar = self.bar(pill(t("Close"), self.backer(self.origin), kind="outline", expand=True))
        return self.sheet(ft.Column(grid, spacing=8, tight=True), bar, self.origin, title=t("More"), trailing=danger)

    def sheet_publish(self, sub):
        t, a = self.t, self.cur

        def done():
            a["published"] = True
            self.hist.clear()
            self.set_flash("ok", I.CLOUD_DONE, "Published")
            self._goto("/")

        body = ft.Column([
            T(t("Publish the public keys of this authenticator to {gateway}? A published authenticator can't be "
                "modified or deleted.", gateway=GATEWAY_HOST), 16, M, INK, lh=1.32),
            card(ft.Row([icon_tile(I.SHIELD, "accent", 40, 20),
                         ft.Column([T(a["owner"], 15.5, B), T("ID " + self.tail(a["uid"]), 13.5, M, TEXT_2)], spacing=1,
                                   tight=True, expand=True)], spacing=10, vertical_alignment=CENTER),
                 padding=10, radius=18)], spacing=12, tight=True)
        bar = self.bar(pill(t("Publish"), lambda e: self.run_busy("Checking…", done), icon=I.CLOUD_UPLOAD_OUTLINED,
                            expand=True), back="/")
        return self.sheet(body, bar, "/", title=t("Publish authenticator"))

    def sheet_backup(self, sub):
        t, a = self.t, self.cur

        def done(e=None):
            a["backup"] = "17 Dec 2026"
            self.set_flash("ok", I.CHECK, "Backup saved")
            self.back("/")

        name = "authenticator_id%s_date20261217094100.zip" % a["uid"].split("-")[-1]
        last = t("Last backup: {date}", date=a["backup"]) if a["backup"] else t("Never backed up")
        body = ft.Column([
            T(t("The backup contains your keys (protected by your passphrase) and your gateway secret, which gives "
                "access to your requests. Keep it somewhere safe, for example on a USB key stored apart."),
              15.5, M, INK, lh=1.32),
            card(ft.Row([icon_tile(I.FOLDER_ZIP_OUTLINED, "mute" if a["backup"] else "warn", 40, 20),
                         ft.Column([T(name, 14, B, max_lines=1, overflow=ELLIPSIS), T(last, 13.5, M, TEXT_2)],
                                   spacing=1, tight=True, expand=True)], spacing=10, vertical_alignment=CENTER),
                 padding=10, radius=18)], spacing=12, tight=True)
        bar = self.bar(pill(t("Save backup…"), done, icon=I.SAVE_ALT, expand=True), back="/")
        return self.sheet(body, bar, "/", title=t("Back up"))

    def sheet_check(self, sub):
        t, a = self.t, self.cur
        ok = sub[:1] == ["ok"]

        def changed(e):
            self.check_value = e.control.value

        def submit(e=None):
            if len(self.check_value.strip()) >= 8:
                self.run_busy("Unlocking keys…", lambda: self._goto("/sheet/check/ok"))
            else:
                self.check_error = True
                self.render()

        if ok:
            body = ft.Column([note(t("Passphrase correct, all {n} keys can be unlocked.", n=a["keys"]),
                                   I.CHECK_CIRCLE, "ok")], tight=True)
            bar = self.bar(pill(t("Done"), self.backer("/"), kind="ink", expand=True))
        else:
            items = [ft.Row([ft.Icon(I.LOCK_OUTLINE, size=18, color=TEXT_2), T(t(
                "Nothing is sent: this only tests that your passphrase still unlocks your keys."), 14, M, TEXT_2,
                lh=1.25, expand=True)], spacing=8, vertical_alignment=START), self.hint_line(),
                field(t("Passphrase"), self.check_value, password=True, error=self.check_error, on_change=changed,
                      on_focus=self._focus, on_submit=submit)]
            if self.check_error:
                items.append(error_line(t("Wrong passphrase, please try again")))
            body = ft.Column(items, spacing=10, tight=True, horizontal_alignment=STRETCH)
            bar = self.bar(pill(t("Check"), submit, icon=I.PASSWORD, expand=True), back="/")
        return self.sheet(body, bar, "/", title=t("Check your passphrase"))

    def sheet_share(self, sub):
        t, a = self.t, self.cur
        body = ft.Column([
            ft.Container(alignment=MID, content=qr(a["uid"], 168 if self.H >= 820 else 140)),
            card(T(a["uid"], 15.5, B, selectable=True, text_align=ft.TextAlign.CENTER), padding=12, radius=18,
                 alignment=MID),
            T(t("Give this ID to the people who want you as their Key Guardian. It is public: sharing it is safe."),
              14.5, M, TEXT_2, lh=1.3, text_align=ft.TextAlign.CENTER)], spacing=12, tight=True,
            horizontal_alignment=STRETCH)
        bar = self.bar(pill(t("Copy"), self.copy_id, kind="outline", icon=I.CONTENT_COPY, expand=True),
                       pill(t("Share…"), self.copy_id, icon=I.IOS_SHARE, expand=True), back="/")
        return self.sheet(body, bar, "/", title=t("Authenticator ID"))

    def sheet_settings(self, sub):
        t, m = self.t, self.m

        def label(text, helper=None):
            items = [T(text, 16, B)] + ([T(helper, 13.5, M, TEXT_2, lh=1.25)] if helper else [])
            return ft.Column(items, spacing=1, tight=True)

        def set_hand(value):
            m["hand"] = value
            self.render()

        def set_auto(e):
            m["auto_check"] = bool(e.control.value)

        def test(e=None):
            m["gateway_test"] = True
            self.render()

        test_row = [pill(t("Test connection"), test, kind="outline", height=48, size=15, icon=I.WIFI_TETHERING)]
        if m["gateway_test"]:
            test_row.append(chip(t("Gateway reachable"), I.CHECK_CIRCLE, "ok", 13.5))
        body = ft.Column([
            label(t("Language")),
            segmented([("en", "English"), ("fr", "Français")], self.lang, self.switch_language),
            gap(4), label(t("Thumb side"), t("Puts the main button under your thumb.")),
            segmented([("left", t("Left")), ("right", t("Right"))], m["hand"], set_hand),
            gap(4),
            ft.Row([ft.Container(expand=True, content=label(t("Check status automatically"),
                                                            t("At launch and when you come back to the app"))),
                    ft.Switch(value=m["auto_check"], active_color=ACCENT, on_change=set_auto)],
                   vertical_alignment=CENTER, spacing=10),
            gap(4), label(t("Gateway")),
            field(t("Gateway URL"), m["gateway"], on_focus=self._focus),
            ft.Row(test_row, spacing=10, vertical_alignment=CENTER), gap(8)],
            spacing=8, scroll=ft.ScrollMode.AUTO, expand=True, horizontal_alignment=STRETCH)
        bar = self.bar(pill(t("Done"), self.backer("/sheet/menu"), kind="ink", expand=True))
        return self.sheet(body, bar, "/sheet/menu", title=t("Settings"), tall=True)

    def sheet_danger(self, sub):
        t, a = self.t, self.cur

        def destroy(e=None):
            def done():
                self.m["auths"].remove(a)
                self.m["current"] = 0
                self.hist.clear()
                if self.m["auths"]:
                    self.set_flash("mute", I.DELETE_OUTLINE, "Authenticator destroyed")
                self._goto("/" if self.m["auths"] else "/welcome")
            self.run_busy("Destroy", done, 0.8)

        def danger_bar():
            armed = self.danger_value.strip() == a["owner"]
            return self.bar(pill(t("Destroy"), destroy, kind="danger", icon=I.DELETE_FOREVER, expand=True,
                                 disabled=not armed), back="/sheet/menu")

        def changed(e):
            was = self.danger_value.strip() == a["owner"]
            self.danger_value = e.control.value
            if was != (self.danger_value.strip() == a["owner"]):
                slot.content = danger_bar()
                slot.update()

        slot = ft.Container(content=danger_bar())
        items = [T(t("Beware, this might make encrypted data using these keys impossible to decrypt."), 16.5, B, INK,
                   lh=1.3)]
        if a["published"]:
            items.append(note(t("This authenticator is published: people who chose you as Key Guardian will no longer "
                                "get your approval."), I.WARNING_AMBER, "bad"))
        if not a["backup"]:
            items.append(ft.Row([pill(t("Back up first"), self.nav("/sheet/backup"), kind="outline", icon=I.SAVE_ALT,
                                      height=48, size=15)], tight=True))
        items.append(field(t("Type {owner} to confirm", owner=a["owner"]), self.danger_value, error=False,
                           on_change=changed, on_focus=self._focus))
        lead = icon_tile(I.WARNING_AMBER, "bad", 40, 22)
        return self.sheet(ft.Column(items, spacing=12, tight=True, horizontal_alignment=STRETCH), slot, "/sheet/menu",
                          title=t("Danger zone"),
                          title_color=BAD, lead=lead)

    def sheet_details(self, sub):
        t, a, m = self.t, self.cur, self.m
        keypairs = "\n".join("RSA_OAEP %s · %s" % (self.tail(x, 8), t("private key present"))
                             for x in ("6b1d9e37a5c0", "c04d2b7f91c8", "1e52aa07b3d9"))
        remote = t("Published · checked {time}", time=t(m["checked"])) if a["published"] else t("Not published")
        rows = [kv(t("Authenticator ID"), a["uid"]), kv(t("Location"), t(a["place"])), kv(t("Full path"), a["path"]),
                kv(t("Creation date"), a["created"] + ", 14:02 UTC"), kv(t("Keypairs"), keypairs),
                kv(t("Gateway URL"), m["gateway"]), kv(t("Remote state"), remote), kv(t("App version"), APP_VERSION)]
        body = ft.Column([card(ft.Column(rows, spacing=12, tight=True), padding=16), gap(6)],
                         scroll=ft.ScrollMode.AUTO, expand=True)

        def copy(e=None):
            self.set_flash("ok", I.CHECK, "Details copied")
            self.back("/sheet/menu")

        bar = self.bar(pill(t("Copy all"), copy, kind="outline", icon=I.CONTENT_COPY, expand=True), back="/sheet/menu")
        return self.sheet(body, bar, "/sheet/menu", title=t("Technical details"), tall=True)

    def sheet_help(self, sub):
        t = self.t
        gestures = [(I.SWIPE_DOWN, "Pull down on Home", "Check for requests"),
                    (I.SWIPE, "Swipe the card sideways", "Switch"),
                    (I.TOUCH_APP, "Long-press the card", "Show QR"),
                    (I.SWIPE_DOWN_ALT, "Swipe a sheet down", "Back button, bottom corner")]
        topics = [
            ("What is an authenticator?", [T(t(
                "A digital identity made of keys, protected by your passphrase. Recorders encrypt with your public "
                "keys; only you can unlock what they recorded."), 15, M, TEXT_2, lh=1.32)]),
            ("Why publish it?", [T(t("So that people can choose you as Key Guardian"), 15, M, TEXT_2)]),
            ("What is an authorization request?", [T(t(
                "You will be asked here when someone needs your approval to decrypt recordings."), 15, M, TEXT_2,
                lh=1.32)]),
            ("What if I lose my phone?", [T(t(
                "The backup contains your keys (protected by your passphrase) and your gateway secret, which gives "
                "access to your requests. Keep it somewhere safe, for example on a USB key stored apart."), 15, M,
                TEXT_2, lh=1.32)]),
            ("Gestures, and their buttons", [
                *[ft.Row([ft.Icon(icon, size=21, color=ACCENT), T(t(gesture), 14.5, S, expand=True),
                          ft.Icon(I.ARROW_FORWARD, size=15, color=TEXT_2),
                          T(t(button), 14.5, B, expand=True)], spacing=8, vertical_alignment=CENTER)
                  for icon, gesture, button in gestures],
                note(t("Accepting, rejecting and destroying never work with a swipe."), I.LOCK_OUTLINE, "mute")]),
            ("Glossary", [T(t("Key Guardian: the person who holds an authenticator."), 15, M, TEXT_2, lh=1.32),
                          T(t("Gateway: the Witness Angel registry that relays requests."), 15, M, TEXT_2, lh=1.32)]),
        ]

        def toggle(index):
            self.help_open ^= {index}
            self.render()

        cards = []
        for index, (title, content) in enumerate(topics):
            opened = index in self.help_open
            items = [ft.Row([T(t(title), 16.5, B, expand=True),
                             ft.Icon(I.EXPAND_LESS if opened else I.EXPAND_MORE, color=TEXT_2)],
                            vertical_alignment=CENTER)]
            cards.append(card(ft.Column(items + (content if opened else []), spacing=10, tight=True),
                              on_click=lambda e, i=index: toggle(i), padding=14, radius=20))
        cards.append(ft.Container(alignment=MID, padding=8, content=T(
            t("Authenticator v{version} by Witness Angel", version=APP_VERSION), 13, M, TEXT_2)))
        body = ft.Column(cards, spacing=8, scroll=ft.ScrollMode.AUTO, expand=True)
        back = "/sheet/menu" if self.m["auths"] else "/welcome"
        bar = self.bar(pill(t("Back"), self.backer(back), kind="outline", icon=I.ARROW_BACK, expand=True))
        return self.sheet(body, bar, back, title=t("Help"), tall=True)

    def sheet_restore(self, sub):
        t = self.t
        base = "/" if self.m["auths"] else "/welcome"
        if sub[:1] == ["done"]:
            a = self.cur
            body = ft.Column([
                ft.Row([icon_tile(I.CHECK, "ok", 56, 30)], tight=True),
                T(t("{owner} is back on this phone. Check that you still know its passphrase.", owner=a["owner"]),
                  16, M, INK, lh=1.32),
                ft.Row([link(t("Continue"), self.top("/"), color=INK)], alignment=ft.MainAxisAlignment.CENTER)],
                spacing=12, tight=True)
            bar = self.bar(pill(t("Check my passphrase"), self.top("/sheet/check"), icon=I.PASSWORD, expand=True))
            return self.sheet(body, bar, "/", title=t("Backup restored"))

        def choose(index):
            self.restore_choice = index
            self.render()

        def done():
            fresh = scenario("new")["auths"][0]
            fresh.update(published=True, backup="20 Nov 2026")
            if not any(x["key"] == "phone" for x in self.m["auths"]):
                self.m["auths"].insert(0, fresh)
            self.m["current"] = 0
            self.hist.clear()
            self._goto("/restore/done")

        rows = [T(t("Choose the ZIP archive exported earlier."), 15.5, M, TEXT_2)]
        for index, (name, detail) in enumerate(BACKUP_FILES):
            on = index == self.restore_choice
            rows.append(card(ft.Row([icon_tile(I.FOLDER_ZIP_OUTLINED, "accent" if on else "mute", 42, 22),
                                     ft.Column([T(name, 14, B, max_lines=1, overflow=ELLIPSIS),
                                                T(detail, 13.5, M, TEXT_2)], spacing=1, tight=True, expand=True),
                                     ft.Icon(I.RADIO_BUTTON_CHECKED if on else I.RADIO_BUTTON_UNCHECKED,
                                             color=ACCENT if on else TEXT_2)], spacing=10, vertical_alignment=CENTER),
                             on_click=lambda e, i=index: choose(i), padding=12,
                             border=ft.Border.all(2.5, ACCENT if on else PAPER)))
        def browse(e=None):
            self.set_flash("info", I.FOLDER_OPEN, "System file picker (simulated)")
            self.render()

        rows.append(ft.Row([link(t("Browse files…"), browse, icon=I.FOLDER_OPEN, color=INK), grow(),
                            T(t("Restore to"), 13.5, M, TEXT_2), chip(t("On this phone"), I.SMARTPHONE, "mute", 13.5)],
                           spacing=6, vertical_alignment=CENTER))
        bar = self.bar(pill(t("Restore"), lambda e: self.run_busy("Checking…", done), icon=I.RESTORE, expand=True),
                       back=base)
        return self.sheet(ft.Column(rows, spacing=8, tight=True), bar, base, title=t("Restore from a backup"))

    # ================================================================ welcome

    def welcome(self):
        t, m = self.t, self.m
        draft = m.get("draft")

        def choice(icon, title, text, path):
            return card(ft.Row([icon_tile(icon, "mute"), ft.Column([T(title, 16.5, B), T(text, 14, M, TEXT_2)],
                                                                   spacing=1, tight=True, expand=True),
                                ft.Icon(I.CHEVRON_RIGHT, color=TEXT_2)], spacing=12, vertical_alignment=CENTER),
                        on_click=self.nav(path), padding=12)

        def start_over(e=None):
            m["draft"], m["wizard"] = None, new_wizard()
            self.render()

        brand = ft.Row([ft.Container(width=64, height=64, border_radius=20, bgcolor=INK, alignment=MID,
                                     content=ft.Icon(I.SHIELD, color=OK_LAMP, size=36)),
                        ft.Column([T("WITNESS ANGEL", 13, X, INK, spacing=1.6), T("Authenticator", 19, B, TEXT_2)],
                                  spacing=0, tight=True)], spacing=14, vertical_alignment=CENTER)
        top = [gap(18), brand, gap(14), T(t("Welcome, Key Guardian"), 36, X, lh=1.04),
               T(t("As a Key Guardian, you help protect recordings: nobody can decrypt them without your approval."),
                 17, M, TEXT_2, lh=1.35)]
        if draft:
            text = t("You were creating the authenticator of {name} (step {i} of {n}). Your passphrase was not kept: "
                     "you will type it again.", name=m["wizard"]["name"], i=draft["number"], n=len(WIZARD_STEPS))
            bottom = [card(ft.Column([eyebrow(t("Pick up where you left off").upper(), "accent"),
                                      T(text, 16, M, INK, lh=1.32)], spacing=8, tight=True),
                           padding=16, bgcolor=ACCENT_SOFT),
                      pill(t("Continue setup"), self.nav("/wizard/" + draft["step"]), trailing=I.ARROW_FORWARD),
                      ft.Row([link(t("Start over"), start_over, color=INK)], alignment=ft.MainAxisAlignment.CENTER)]
        else:
            create = ft.Container(
                bgcolor=ACCENT, border_radius=26, padding=ft.Padding.only(left=14, right=10, top=14, bottom=14),
                on_click=self.nav("/wizard/where"), ink=True,
                content=ft.Row([ft.Container(width=46, height=46, border_radius=15, bgcolor=alpha(WHITE, 0.2),
                                             alignment=MID, content=ft.Icon(I.ADD, color=WHITE, size=26)),
                                ft.Column([T(t("Create a new authenticator"), 18, B, WHITE, lh=1.15),
                                           T(t("Generate your keys, protected by a passphrase"), 14, M,
                                             alpha(WHITE, 0.9), lh=1.2)], spacing=2, tight=True, expand=True),
                                ft.Icon(I.ARROW_FORWARD, color=WHITE)], spacing=12, vertical_alignment=CENTER))
            bottom = [create,
                      choice(I.RESTORE, t("Restore from a backup"), t("Use a ZIP archive exported earlier"), "/restore"),
                      choice(I.USB, t("I already have one"), t("On a USB key or in a folder"), "/sheet/switch")]
        language = segmented([("en", "English"), ("fr", "Français")], self.lang, self.switch_language, height=46)
        body = ft.Container(expand=True, padding=ft.Padding.only(left=20, right=20, bottom=8), content=ft.Column(
            [*top, grow(), *bottom, gap(2), ft.Row([ft.Icon(I.LANGUAGE, size=20, color=TEXT_2),
                                                    ft.Container(language, expand=True),
                                                    round_button(I.HELP_OUTLINE, self.nav("/help"),
                                                                 tooltip=t("Help"), size=46, icon_size=22)],
                                                   spacing=10, vertical_alignment=CENTER)],
            spacing=10, horizontal_alignment=STRETCH))
        self.origin = "/welcome"
        return self.screen(status_bar(), self.island(), body, home_indicator())

    # ================================================================ wizard (one question per screen)

    def wizard(self, sub):
        step = sub[0] if sub else "where"
        if step == "generating":
            return [self.wizard_generating()]
        if step == "ready":
            return [self.wizard_ready()]
        t, index = self.t, WIZARD_STEPS.index(step)
        segments = [ft.Container(width=22, height=6, border_radius=3,
                                 bgcolor=WHITE if k <= index else alpha(WHITE, 0.28)) for k in range(len(WIZARD_STEPS))]
        progress = ft.Container(height=ISLAND_H, alignment=MID, content=ft.Container(
            height=44, border_radius=22, bgcolor=INK, padding=ft.Padding.symmetric(horizontal=18),
            content=ft.Row([T(t("Step {i} of {n}", i=index + 1, n=len(WIZARD_STEPS)), 15.5, B, WHITE),
                            ft.Row(segments, spacing=4, tight=True)], tight=True, spacing=14,
                           vertical_alignment=CENTER)))
        content, accessory, label, valid, on_next = getattr(self, "wizard_" + step)()
        first = "/" if self.m["auths"] else "/welcome"
        previous = (lambda e=None: self.back(first)) if index == 0 else \
            (lambda e=None: self._goto("/wizard/" + WIZARD_STEPS[index - 1]))
        # Never a dead button: when the step is not valid yet, Next looks muted and a tap shows what is missing
        next_button = pill(label, on_next, kind="primary" if valid else "tonal", trailing=I.ARROW_FORWARD, expand=True)
        title = T(t(WIZARD_TITLES[step]), 31, X, lh=1.06)
        body = ft.Container(expand=True, padding=ft.Padding.only(left=20, right=20, top=4), content=ft.Column(
            [title, *content], spacing=10, horizontal_alignment=STRETCH))
        children = [status_bar(), progress, body]
        if accessory:
            children.append(accessory)
        return [self.screen(*children, self.bar(next_button, back=previous), self.inset())]

    def wizard_goto(self, step):
        self.m["draft"] = dict(step=step if step in WIZARD_STEPS else "safety",
                               number=WIZARD_STEPS.index(step) + 1 if step in WIZARD_STEPS else 5)
        self._goto("/wizard/" + step)

    def wizard_where(self):
        t, w = self.t, self.m["wizard"]
        options = [("phone", I.SMARTPHONE, t("On this phone"), t("Stored in the app's private storage"), True),
                   ("usb", I.USB, t("USB key KINGSTON"), t("Connected · 14.4 GB · empty"), False),
                   ("folder", I.FOLDER_OUTLINED, t("Other folder…"), t("Pick a folder with the system file picker"),
                    False)]

        def choose(value):
            w["where"] = value
            self.render()

        cards = []
        for value, icon, title, text, recommended in options:
            on = w["where"] == value
            head = [T(title, 17, B)] + ([chip(t("Recommended"), tone="ok", size=12.5)] if recommended else [])
            cards.append(card(
                ft.Row([icon_tile(icon, "accent" if on else "mute"),
                        ft.Column([ft.Row(head, spacing=8, wrap=True, run_spacing=2, vertical_alignment=CENTER),
                                   T(text, 14, M, TEXT_2, lh=1.2)], spacing=2, tight=True, expand=True),
                        ft.Icon(I.RADIO_BUTTON_CHECKED if on else I.RADIO_BUTTON_UNCHECKED,
                                color=ACCENT if on else TEXT_2, size=26)], spacing=12, vertical_alignment=CENTER),
                on_click=lambda e, v=value: choose(v), padding=14, border=ft.Border.all(2.5, ACCENT if on else CARD)))
        content = [T(t("Your keys stay where you put them. You can move them later with a backup."), 16, M, TEXT_2,
                     lh=1.32), grow(), *cards, gap(2)]
        return content, None, t("Next"), True, lambda e=None: self.wizard_goto("name")

    def wizard_name(self):
        t, w = self.t, self.m["wizard"]
        counter = T("%d / 100" % len(w["name"]), 13.5, S, TEXT_2)

        def changed(e):
            w["name"] = e.control.value
            counter.value = "%d / 100" % len(w["name"].strip())
            counter.update()

        def on_next(e=None):
            if w["name"].strip():
                w["errors"] = False
                self.wizard_goto("passphrase")
            else:
                w["errors"] = True
                self.render()

        missing = w["errors"] and not w["name"].strip()
        content = [T(t("Shown to the people who choose you as Key Guardian"), 16, M, TEXT_2, lh=1.32), gap(2),
                   field(t("Your name"), w["name"], on_change=changed, on_focus=self._focus, on_submit=on_next,
                         error=missing),
                   ft.Row([error_line(t("Please enter your name")) if missing else grow(), counter],
                          alignment=ft.MainAxisAlignment.SPACE_BETWEEN)]
        if missing:
            content[-1].controls[0].expand = True
        return content, None, t("Next"), bool(w["name"].strip()), on_next

    def wizard_passphrase(self):
        t, w = self.t, self.m["wizard"]

        def meter_values():
            n = len(w["pw"])
            enough = n >= 20
            text = t("{n} characters · long enough", n=n) if enough else t("{n} / 20 characters minimum", n=n)
            return min(n / 20, 1), (OK if enough else WARN), text, (OK if enough else TEXT_2)

        value, color, text, text_color = meter_values()
        meter = ft.ProgressBar(value=value, color=color, bgcolor=LINE, bar_height=6, border_radius=3)
        meter_text = T(text, 14, B, text_color)

        def changed(e):
            w["pw"] = e.control.value
            meter.value, meter.color, meter_text.value, meter_text.color = meter_values()
            meter.update()
            meter_text.update()

        def changed_again(e):
            w["pw2"] = e.control.value

        def on_next(e=None):
            if 20 <= len(w["pw"]) <= 100 and w["pw"] == w["pw2"]:
                w["errors"] = False
                self.wizard_goto("hint")
            else:
                w["errors"] = True
                self.render()

        def suggest(e=None):
            w["pw"] = w["pw2"] = " ".join(random.sample(WORDS, 5))
            w.update(reveal=True, errors=False)
            self.render()

        def toggle_reveal(e=None):
            w["reveal"] = not w["reveal"]
            self.render()

        short = w["errors"] and len(w["pw"]) < 20
        mismatch = w["errors"] and w["pw"] != w["pw2"]
        content = [T(t("A good passphrase is 4 or more unrelated words."), 15.5, M, TEXT_2, lh=1.3), gap(2),
                   field(t("Passphrase"), w["pw"], password=True, reveal=w["reveal"], error=short, on_change=changed,
                         on_focus=self._focus),
                   ft.Column([meter, error_line(t("Passphrase must be at least 20 characters long.")) if short
                              else meter_text], spacing=5, tight=True),
                   field(t("Confirm the passphrase"), w["pw2"], password=True, reveal=w["reveal"], error=mismatch,
                         on_change=changed_again, on_focus=self._focus, on_submit=on_next)]
        if mismatch:
            content.append(error_line(t("The passphrases do not match")))
        small = dict(height=44, size=14.5, kind="outline")
        # The keyboard accessory row: what would be "toolbar buttons" stays just above the keys
        accessory = ft.Container(padding=ft.Padding.only(left=16, right=16, top=6), content=ft.Row(
            [pill(t("Suggest a passphrase"), suggest, icon=I.AUTO_AWESOME, expand=True, **small),
             pill(t("Hide") if w["reveal"] else t("Show"), toggle_reveal,
                  icon=I.VISIBILITY_OFF if w["reveal"] else I.VISIBILITY, **small)], spacing=8))
        valid = 20 <= len(w["pw"]) <= 100 and w["pw"] == w["pw2"]
        return content, accessory, t("Next"), valid, on_next

    def wizard_hint(self):
        t, w = self.t, self.m["wizard"]

        def problem():
            hint = w["hint"].strip()
            if not hint:
                return "Please enter a passphrase hint"
            if w["pw"] and w["pw"].casefold() in hint.casefold():
                return "The hint must not contain the passphrase"
            return None

        def changed(e):
            w["hint"] = e.control.value

        def on_next(e=None):
            w["errors"] = bool(problem())
            if w["errors"]:
                self.render()
            else:
                self.wizard_goto("safety")

        error = problem() if w["errors"] else None
        content = [T(t("A public reminder; never write the passphrase itself"), 16, M, TEXT_2, lh=1.32), gap(2),
                   field(t("Passphrase hint"), w["hint"], on_change=changed, on_focus=self._focus, on_submit=on_next,
                         error=bool(error))]
        if error:
            content.append(error_line(t(error)))
        return content, None, t("Next"), not problem(), on_next

    def wizard_safety(self):
        t, w = self.t, self.m["wizard"]
        place = {"phone": "On this phone", "usb": "USB key KINGSTON", "folder": "Folder Documents/Guardian"}[w["where"]]

        def toggle(e=None):
            w["ack"] = not w["ack"]
            self.render()

        def create(e=None):
            if not w["ack"]:
                return
            self.gen_step = 0
            self._goto("/wizard/generating")
            self.page.run_task(self._generate)

        def row(label, value):
            return ft.Row([T(t(label), 14.5, M, TEXT_2, width=84), T(value, 15.5, B, expand=True, lh=1.2)],
                          spacing=8, vertical_alignment=START)

        check = ft.Container(
            on_click=toggle, border_radius=20, bgcolor=CARD, padding=ft.Padding.only(left=12, right=14, top=12, bottom=12),
            border=ft.Border.all(2.5, ACCENT if w["ack"] else LINE),
            content=ft.Row([ft.Container(width=30, height=30, border_radius=9, bgcolor=ACCENT if w["ack"] else CARD,
                                         border=ft.Border.all(2, ACCENT if w["ack"] else TEXT_2), alignment=MID,
                                         content=ft.Icon(I.CHECK, size=22, color=WHITE if w["ack"] else CARD)),
                            T(t("I have stored my passphrase somewhere safe"), 16, B, expand=True, lh=1.2)],
                           spacing=12, vertical_alignment=CENTER))
        content = [card(ft.Column([row("Name", w["name"]), row("Location", t(place)), row("Hint", w["hint"])],
                                  spacing=8, tight=True), padding=14), grow(),
                   note(t("If you forget your passphrase, nobody can recover it, and the recordings that rely on you "
                          "may never be decrypted."), I.WARNING_AMBER, "warn"), check, gap(2)]
        return content, None, t("Create my authenticator"), w["ack"], create

    async def _generate(self):
        """Fake key generation: three keys, then the authenticator joins the wallet."""
        for step in (0, 1, 2, 3):
            self.gen_step = step
            if self.path == "/wizard/generating":
                self.render()
            await asyncio.sleep(1.2)
        w = self.m["wizard"]
        kind = "phone" if w["where"] == "phone" else "usb"
        place = {"phone": "On this phone", "usb": "USB key KINGSTON", "folder": "Folder Documents/Guardian"}[w["where"]]
        uid = "0fb3%04x-%04x-4c2e-9a71-%012x" % (random.getrandbits(16), random.getrandbits(16), random.getrandbits(48))
        self.m["auths"].append(dict(key="new", kind=kind, place=place, owner=w["name"].strip() or "Alice Martin",
                                    uid=uid, created="17 Dec 2026", keys=3, published=False, backup=None,
                                    reachable=True, tint="blue" if kind == "phone" else "teal", hint=w["hint"],
                                    path="…/authenticator"))
        self.m["current"] = len(self.m["auths"]) - 1
        self.m["wizard"], self.m["draft"] = new_wizard(), None
        self.hist.clear()
        self._goto("/wizard/ready")

    def wizard_generating(self):
        t, step, total = self.t, self.gen_step, 3
        label = t("Preparing…") if step == 0 else t("Generating key {i} of {n}", i=min(step, total), n=total)
        ring = ft.Stack([ft.ProgressRing(width=190, height=190, stroke_width=14, value=max(step - 0.45, 0.06) / total,
                                         color=OK_LAMP, bgcolor=alpha(WHITE, 0.14)),
                         ft.Container(width=190, height=190, alignment=MID, content=ft.Column(
                             [ft.Icon(I.KEY, size=34, color=OK_LAMP), T("%d / %d" % (min(step, total), total), 34, X,
                                                                         WHITE)],
                             tight=True, spacing=2, horizontal_alignment=CENTER))], width=190, height=190)
        body = ft.Container(expand=True, padding=ft.Padding.symmetric(horizontal=28), content=ft.Column(
            [grow(), ring, gap(18), T(label, 26, X, WHITE, text_align=ft.TextAlign.CENTER),
             T(t("This can take a few minutes on a phone. Keep the app open."), 16, M, alpha(WHITE, 0.82),
               text_align=ft.TextAlign.CENTER, lh=1.32), grow(),
             ft.Row([ft.Icon(I.LOCK_CLOCK, size=20, color=alpha(WHITE, 0.7)),
                     T(t("The screen stays on. Back is disabled until your keys are ready."), 14, M,
                       alpha(WHITE, 0.7), lh=1.25, expand=True)], spacing=10, vertical_alignment=START),
             gap(14)], spacing=8, horizontal_alignment=CENTER))
        return ft.Container(bgcolor=INK, content=self.screen(status_bar(WHITE), body, home_indicator(WHITE)))

    def wizard_ready(self):
        t = self.t

        def step_card(icon, title, text, path, primary=False):
            fg, sub = (WHITE, alpha(WHITE, 0.9)) if primary else (INK, TEXT_2)
            tile = ft.Container(width=46, height=46, border_radius=15, bgcolor=alpha(WHITE, 0.2), alignment=MID,
                                content=ft.Icon(icon, color=WHITE, size=24)) if primary else icon_tile(icon, "mute")
            return card(ft.Row([tile, ft.Column([T(title, 17.5, B, fg), T(text, 14, M, sub, lh=1.2)], spacing=2,
                                                tight=True, expand=True), ft.Icon(I.ARROW_FORWARD, color=fg)],
                               spacing=12, vertical_alignment=CENTER),
                        on_click=self.top(path), padding=14, radius=26, bgcolor=ACCENT if primary else CARD)

        body = ft.Container(expand=True, padding=ft.Padding.only(left=20, right=20, bottom=6), content=ft.Column(
            [gap(22), ft.Row([icon_tile(I.CHECK, "ok", 72, 40)], tight=True), gap(8),
             T(t("Your authenticator is ready"), 34, X, lh=1.05),
             T(t("Two things make it useful and safe. You can also do them later from Home."), 17, M, TEXT_2, lh=1.35),
             grow(),
             step_card(I.CLOUD_UPLOAD_OUTLINED, t("Publish it"), t("So that people can choose you as Key Guardian"),
                       "/sheet/publish", primary=True),
             step_card(I.SAVE_ALT, t("Make a backup"), t("A ZIP archive to keep apart from this phone"),
                       "/sheet/backup"),
             ft.Row([link(t("Later"), self.top("/"), color=INK, size=16.5)], alignment=ft.MainAxisAlignment.CENTER)],
            spacing=10, horizontal_alignment=STRETCH))
        return self.screen(status_bar(), body, home_indicator())


def main(page: ft.Page):
    page.one_thumb = App(page)


if __name__ == "__main__":
    ft.run(main, view=ft.AppView.WEB_BROWSER, port=int(os.environ.get("PORT", "8604")),
           assets_dir=os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets"))
