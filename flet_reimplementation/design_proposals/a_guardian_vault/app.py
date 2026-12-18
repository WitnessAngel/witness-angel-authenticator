"""Witness Angel Authenticator, design proposal A: "The guardian's vault".

A clickable prototype with fake, in-memory data. It imports neither wacryptolib nor the app services, and
touches no file of the user. Run it with the Flet 1.0 venv, then open http://127.0.0.1:8601/ :

    ../../.venv/Scripts/python.exe app.py            # web server on port 8601 (PORT=... to change)

Every screen and state has a URL (see ROUTES in README.md); prefix any of them with /fr for French.
Passphrase prompts accept any text of 8 characters or more; anything shorter is "wrong".
"""
import asyncio
import os
import random
import sys

import flet as ft

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fake_data import BACKUP_FILES, HINT, KEYPAIRS, ROUTE_SCENARIOS, TODAY, Model  # noqa: E402
from kit import (  # noqa: E402
    CARD, INK, INK_2, LINE, ON_SLAB, ON_SLAB_2, PAPER, SERIF, SLAB, TONES, W600, W700,
    action_card, alpha, body, btn, caps, card, dial, field, icon_btn, icon_tile, kv, mono, pill, qr_placeholder,
    serif, strong, tool_tile,
)

WIDE = 900  # dp: at or above, the vault stays on the left and the "room" opens on the right
STRETCH = ft.CrossAxisAlignment.STRETCH
CENTER = ft.CrossAxisAlignment.CENTER
WORDS = ["harbor", "violin", "ember", "meadow", "copper", "lantern", "orchard", "pebble", "saffron", "tundra",
         "walnut", "zephyr", "compass", "glacier", "mosaic", "thimble"]
# What "Switch authenticator" loads for each place of the keyring.
PLACE_STATE = {"device": {}, "usb_e": {"published": False, "backup": None, "inbox": []}}


def gap(height):
    return ft.Container(height=height)


class VaultApp:
    def __init__(self, page: ft.Page):
        self.page = page
        self.m = Model()
        self.epoch = 0
        self.wide = False
        self.width = 0
        self.alive = True
        self.route = "/"
        self._halo = None
        self._halo_fast = False
        self.root = ft.Container(expand=True, bgcolor=PAPER)

    # ------------------------------------------------------------------ plumbing
    def start(self):
        page = self.page
        page.title = "Witness Angel Authenticator · proposal A"
        page.fonts = {SERIF: "fonts/DMSerifDisplay-Regular.ttf"}
        page.theme = ft.Theme(color_scheme_seed=TONES["ok"]["fg"], use_material3=True)
        page.theme_mode = ft.ThemeMode.LIGHT
        page.bgcolor = PAPER
        page.padding = 0
        page.on_route_change = self._route_changed
        page.on_resize = self._resized
        page.on_disconnect = self._disconnected
        self.width = page.width or 0
        page.add(self.root)
        self.render()

    async def _route_changed(self, e=None):
        self.render()

    async def _resized(self, e=None):
        self.width = getattr(e, "width", None) or self.page.width or 0
        if (self.width >= WIDE) != self.wide:
            self.render()

    async def _disconnected(self, e=None):
        self.alive = False

    def t(self, en, fr=None):
        """English / French. Accepts two strings or an (en, fr) pair from the fake data."""
        if isinstance(en, tuple):
            en, fr = en
        if self.m.lang == "fr" and fr:
            for mark in ":;?!»":  # French typography: no line break before these
                fr = fr.replace(" " + mark, "\u00a0" + mark)
            return fr.replace("« ", "«\u00a0")
        return en

    def url(self, route):
        return ("/fr" if self.m.lang == "fr" else "") + route

    def go(self, route):
        target = self.url(route)
        if target.rstrip("/") == (self.page.route or "/").split("?")[0].rstrip("/"):
            self.render()
        else:
            self.page.run_task(self.page.push_route, target)

    def nav(self, route):
        async def handler(e=None):
            self.go(route)
        return handler

    def on(self, fn, *args):
        async def handler(e=None):
            fn(*args)
        return handler

    def toast(self, text):
        self.page.show_dialog(ft.SnackBar(ft.Text(text, color=ON_SLAB), bgcolor=SLAB,
                                          behavior=ft.SnackBarBehavior.FLOATING,
                                          duration=ft.Duration(milliseconds=2600)))

    def render(self):
        self.epoch += 1
        self._halo = None
        m = self.m
        parts = [p for p in (self.page.route or "/").split("?")[0].split("/") if p]
        m.lang = "fr" if parts[:1] == ["fr"] else "en"
        if parts[:1] in (["fr"], ["en"]):
            parts = parts[1:]
        self.route = "/" + "/".join(parts)
        name = parts[0] if parts else "home"
        if name == "state":
            m.apply(parts[1] if len(parts) > 1 else "healthy")
            name, parts = "home", ["home"]
        elif m.scenario is None:  # first URL of the session: pick a scenario that makes it meaningful
            m.apply(ROUTE_SCENARIOS.get(name, "healthy"))
        self.wide = self.width >= WIDE
        build = getattr(self, "screen_" + name.replace("-", "_"), None) or self.screen_home
        self.root.content = build(parts[1:])
        self.page.update()
        if self._halo is not None:
            self.page.run_task(self._breathe, self.epoch, self._halo, self._halo_fast)

    async def _breathe(self, epoch, halo, fast):
        """The halo of the dial breathes slowly when calm, and knocks faster when someone waits."""
        period = 0.85 if fast else 2.0
        halo.animate_scale = ft.Animation(int(period * 1000), ft.AnimationCurve.EASE_IN_OUT_SINE)
        halo.animate_opacity = ft.Animation(int(period * 1000), ft.AnimationCurve.EASE_IN_OUT_SINE)
        grow = True
        for _ in range(600):
            if epoch != self.epoch or not self.alive:
                return
            halo.scale = 1.09 if grow else 0.95
            halo.opacity = 1.0 if grow else 0.5
            try:
                halo.update()
            except Exception:
                return
            grow = not grow
            await asyncio.sleep(period)

    # ------------------------------------------------------------------ the state of the vault
    def hero_state(self):
        """Everything the dial says: overall tone, heart, headline, and the four wards."""
        m, T = self.m, self.t
        auth = m.auth
        ward = lambda icon, label, value, status, route: {"icon": icon, "label": label, "value": value,
                                                          "status": status, "route": route}
        labels = [(ft.Icons.KEY_OUTLINED, T("Keys", "Clés")), (ft.Icons.PASSWORD, T("Passphrase", "Phrase secrète")),
                  (ft.Icons.PUBLIC, T("Publication", "Publication")),
                  (ft.Icons.INVENTORY_2_OUTLINED, T("Backup", "Sauvegarde"))]
        if not m.usable:
            damaged = auth["state"] == "damaged"
            wards = [ward(icon, label, "—", "bad" if damaged else "mute", None) for icon, label in labels]
            if damaged:
                return {"tone": "bad", "centre": ("icon", ft.Icons.BROKEN_IMAGE_OUTLINED), "wards": wards,
                        "error": "damaged",
                        "headline": T("The authenticator data in this location is damaged.",
                                      "Les données de l'authentifieur à cet emplacement sont endommagées."),
                        "sub": T("Nothing was changed. Use another authenticator, or restore a backup into an "
                                 "empty location.",
                                 "Rien n'a été modifié. Utilisez un autre authentifieur, ou restaurez une "
                                 "sauvegarde dans un emplacement vide.")}
            return {"tone": "mute", "centre": ("icon", ft.Icons.USB_OFF), "wards": wards, "error": "absent",
                    "headline": T("Your USB key is not connected.", "Votre clé USB n'est pas branchée."),
                    "sub": T("Plug in KINGSTON (E:) to reach “Alice Martin (work)”. Nothing is lost.",
                             "Branchez KINGSTON (E:) pour retrouver « Alice Martin (travail) ». Rien n'est perdu.")}

        checked = {"today": T("Checked today", "Vérifiée aujourd'hui"),
                   "recent": T("Checked 12 days ago", "Vérifiée il y a 12 jours"),
                   "stale": T("Checked 7 months ago", "Vérifiée il y a 7 mois")}[m.passphrase]
        if m.offline:
            publication = (T("Offline · was published", "Hors ligne · était publié"), "mute", "/share")
        elif m.published:
            publication = (T("Published", "Publié"), "ok", "/share")
        else:
            publication = (T("Not published", "Non publié"), "warn", "/publish")
        wards = [
            ward(*labels[0], T("3, all usable", "3, toutes utilisables"), "ok", "/details"),
            ward(*labels[1], checked, "warn" if m.passphrase == "stale" else "ok", "/check"),
            ward(*labels[2], *publication),
            ward(*labels[3], T(m.backup) if m.backup else T("Never", "Jamais"), "ok" if m.backup else "warn",
                 "/backup"),
        ]
        n = len(m.pending)
        reminders = sum(1 for w in (wards[1], wards[3]) if w["status"] == "warn")
        state = {"wards": wards, "error": None, "centre": ("icon", ft.Icons.KEY)}
        if n:
            state.update(tone="call", centre=("count", str(n), T("request", "demande") if n == 1
                                              else T("requests", "demandes")),
                         headline=T("1 request is waiting for you.", "1 demande vous attend.") if n == 1 else
                         T(f"{n} requests are waiting for you.", f"{n} demandes vous attendent."),
                         sub=T("Someone needs your approval to decrypt recordings.",
                               "Quelqu'un a besoin de votre accord pour déchiffrer des enregistrements."))
        elif m.fresh and not m.published:
            state.update(tone="ok", headline=T("Your authenticator is ready.", "Votre authentifieur est prêt."),
                         sub=T("Two wards of the dial are still open: publish it so that people can choose you, "
                               "then make a backup.",
                               "Deux segments du cadran restent ouverts : publiez-le pour que l'on puisse vous "
                               "choisir, puis faites une sauvegarde."))
        elif m.offline:
            state.update(tone="mute", headline=T("The gateway can't be reached.", "La passerelle est injoignable."),
                         sub=T("Your keys are safe here. Showing what was known 2 hours ago.",
                               "Vos clés sont en sécurité ici. Affichage de l'état connu il y a 2 heures."))
        elif not m.published:
            state.update(tone="warn", headline=T("One step left: publish.", "Plus qu'une étape : publier."),
                         sub=T("Nobody can choose you as Key Guardian until your authenticator is published.",
                               "Personne ne peut vous choisir comme Gardien de Clés tant que votre authentifieur "
                               "n'est pas publié."))
        elif reminders:
            state.update(tone="ok", headline=T("All is well, with 1 reminder.", "Tout va bien, avec 1 rappel.")
                         if reminders == 1 else
                         T(f"All is well, with {reminders} reminders.", f"Tout va bien, avec {reminders} rappels."),
                         sub=T("Nothing urgent. Closing the open wards makes you safer the day it matters.",
                               "Rien d'urgent. Refermer les segments ouverts vous protège le jour où cela compte."))
        else:
            state.update(tone="ok", headline=T("All is well.", "Tout va bien."),
                         sub=T("Your authenticator is safe, published and backed up. Nothing needs you.",
                               "Votre authentifieur est en sécurité, publié et sauvegardé. Rien à faire."))
        return state

    # ------------------------------------------------------------------ the hero
    def keyring_pill(self):
        T, auth = self.t, self.m.auth
        owner = T(auth["owner"]) if auth["owner"] else T("No authenticator", "Aucun authentifieur")
        initials = "".join(word[0] for word in owner.replace("(", "").split()[:2]).upper() if auth["owner"] else "?"
        return ft.Container(
            ft.Row([ft.Container(ft.Text(initials, size=12, weight=W700, color=SLAB), width=30, height=30,
                                 shape=ft.BoxShape.CIRCLE, bgcolor=ON_SLAB, alignment=ft.Alignment.CENTER),
                    ft.Column([ft.Text(owner, size=13.5, weight=W600, color=ON_SLAB),
                               ft.Text(T(auth["where"]), size=11.5, color=ON_SLAB_2)], spacing=0, tight=True),
                    ft.Icon(ft.Icons.UNFOLD_MORE, size=18, color=ON_SLAB_2)], spacing=10, tight=True),
            bgcolor=alpha(ON_SLAB, 0.08), border_radius=999, padding=ft.Padding.only(left=6, right=12, top=5, bottom=5),
            on_click=self.nav("/keyring"), tooltip=T("Switch authenticator", "Changer d'authentifieur"))

    def ward_chip(self, w):
        tone = w["status"] if w["status"] in ("ok", "warn", "bad") else "mute"
        glow = TONES[tone]["glow"]
        mark = {"ok": ft.Icons.CHECK_CIRCLE, "warn": ft.Icons.ERROR_OUTLINE, "bad": ft.Icons.ERROR_OUTLINE}.get(
            tone, ft.Icons.REMOVE)
        open_ward = tone in ("warn", "bad")
        return ft.Container(
            ft.Column([ft.Row([ft.Icon(w["icon"], size=15, color=ON_SLAB_2),
                               ft.Container(ft.Text(w["label"], size=12.5, weight=W600, color=ON_SLAB, max_lines=1,
                                                    overflow=ft.TextOverflow.ELLIPSIS), expand=True),
                               ft.Icon(mark, size=15, color=glow)], spacing=6),
                       ft.Text(w["value"], size=12, color=glow if open_ward else ON_SLAB_2, max_lines=1,
                               overflow=ft.TextOverflow.ELLIPSIS)], spacing=3, tight=True),
            bgcolor=alpha(glow, 0.10) if open_ward else alpha(ON_SLAB, 0.06), border_radius=16,
            border=ft.Border.all(1, alpha(glow, 0.45) if open_ward else alpha(ON_SLAB, 0.08)),
            padding=ft.Padding.symmetric(horizontal=12, vertical=9), expand=True,
            on_click=self.nav(w["route"]) if w["route"] else None)

    def hero_slab(self, state, wide=False, refresh=True):
        m, T = self.m, self.t
        size = 236 if wide else 204
        the_dial = dial(size, [w["status"] for w in state["wards"]], state["tone"], state["centre"])
        self._halo, self._halo_fast = the_dial._halo, state["tone"] == "call"
        top = ft.Row([self.keyring_pill(), ft.Container(expand=True)])
        if refresh:
            top.controls.append(icon_btn(ft.Icons.REFRESH, T("Check again now", "Vérifier maintenant"),
                                         self.on(self.refresh), color=ON_SLAB_2))
        texts = [serif(state["headline"], 30 if wide else 26, ON_SLAB, text_align=ft.TextAlign.CENTER),
                 body(state["sub"], 13.5, ON_SLAB_2, text_align=ft.TextAlign.CENTER)]
        if state["error"]:
            buttons = [btn(T("Switch authenticator", "Changer d'authentifieur"), self.nav("/keyring"),
                           kind="primary" if state["error"] == "damaged" else "outline", on_dark=True,
                           icon=ft.Icons.SWAP_HORIZ)]
            if state["error"] == "absent":
                buttons.insert(0, btn(T("Retry", "Réessayer"), self.on(self.retry_usb), on_dark=True,
                                      icon=ft.Icons.REFRESH))
            below = ft.Row(buttons, alignment=ft.MainAxisAlignment.CENTER, wrap=True, spacing=8, run_spacing=8)
        else:
            chips = [self.ward_chip(w) for w in state["wards"]]
            below = ft.Column([ft.Row(chips[:2], spacing=8), ft.Row(chips[2:], spacing=8)], spacing=8)
        controls = [top, gap(2 if wide else 0),
                    ft.Container(the_dial, on_click=self.nav("/vault" if m.usable else "/keyring"),
                                 tooltip=T("Open the vault", "Ouvrir le coffre") if m.usable else None),
                    gap(4 if wide else 0), *texts, gap(8 if wide else 4), below]
        if wide:
            when = T("Could not check · last success 2 hours ago", "Vérification impossible · dernier succès il y a 2 h") \
                if m.offline else T("Checked 2 minutes ago", "Vérifié il y a 2 minutes")
            controls += [ft.Container(expand=True),
                         ft.Row([ft.Icon(ft.Icons.SCHEDULE, size=14, color=ON_SLAB_2),
                                 ft.Text(when if m.usable else T("Looking for USB keys every 3 seconds",
                                                                 "Recherche de clés USB toutes les 3 secondes"),
                                         size=12, color=ON_SLAB_2)], spacing=6,
                                alignment=ft.MainAxisAlignment.CENTER)]
        return ft.Container(
            ft.Column(controls, horizontal_alignment=CENTER, spacing=8, tight=not wide),
            gradient=ft.LinearGradient(begin=ft.Alignment.TOP_CENTER, end=ft.Alignment.BOTTOM_CENTER,
                                       colors=["#1A323C", SLAB]),
            border_radius=32, padding=ft.Padding.only(left=18, right=18, top=14, bottom=18) if not wide else 24)

    def mini_status(self):
        state = self.hero_state()
        return ft.Container(dial(38, [w["status"] for w in state["wards"]], state["tone"], on_dark=False),
                            on_click=self.nav("/"), tooltip=self.t("Back to your vault", "Retour à votre coffre"))

    # ------------------------------------------------------------------ frames
    def stacked(self, base, overlay=None):
        if not overlay:
            return base
        return ft.Stack([ft.Container(base, left=0, top=0, right=0, bottom=0), *overlay], expand=True)

    def frame(self, pane, overlay=None, side=None):
        """Wide: the vault stays on the left, `pane` is the room on the right. Narrow: `pane` alone."""
        if self.wide:
            side = side or ft.Container(self.hero_slab(self.hero_state(), wide=True), width=412,
                                        padding=ft.Padding.only(left=20, top=20, bottom=20))
            base = ft.Row([side, ft.Container(pane, expand=True)], spacing=0, expand=True, vertical_alignment=STRETCH)
        else:
            base = pane
        return self.stacked(base, overlay)

    def pane(self, title, controls, back="/", bottom=None, max_width=640, intro=None):
        """A room: title, scrolling content, optional sticky bottom bar."""
        T = self.t
        if intro:
            controls = [body(intro), *controls]
        if self.wide:
            back_label = {"/": T("Overview", "Vue d'ensemble"), "/requests": T("Requests", "Demandes")}.get(
                back, T("Back", "Retour"))
            column = ft.Column([ft.Row([btn(back_label, self.nav(back), kind="quiet", icon=ft.Icons.ARROW_BACK,
                                            height=40)]),
                                serif(title, 36), gap(2), *controls, gap(24)], spacing=12, horizontal_alignment=STRETCH)
            main = ft.Container(ft.Column([ft.Container(column, width=max_width)], scroll=ft.ScrollMode.AUTO,
                                          expand=True),
                                padding=ft.Padding.only(left=48, right=48, top=20), expand=True)
            if not bottom:
                return main
            bar = ft.Container(ft.Row([ft.Container(bottom, width=max_width)]),
                               padding=ft.Padding.only(left=48, right=48, top=14, bottom=22),
                               border=ft.Border.only(top=ft.BorderSide(1, LINE)))
            return ft.Column([main, bar], spacing=0, expand=True)
        top = ft.Container(ft.Row([icon_btn(ft.Icons.ARROW_BACK, T("Back", "Retour"), self.nav(back)),
                                   ft.Container(serif(title, 22, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                                                expand=True),
                                   self.mini_status()], spacing=4),
                           padding=ft.Padding.only(left=6, right=14, top=8, bottom=6))
        main = ft.Container(ft.Column([*controls, gap(20)], scroll=ft.ScrollMode.HIDDEN, expand=True, spacing=12,
                                      horizontal_alignment=STRETCH),
                            expand=True, padding=ft.Padding.symmetric(horizontal=16))
        parts = [top, main]
        if bottom:
            parts.append(ft.Container(bottom, bgcolor=CARD, border=ft.Border.only(top=ft.BorderSide(1, LINE)),
                                      padding=ft.Padding.only(left=16, right=16, top=12, bottom=14)))
        return ft.Column(parts, spacing=0, expand=True)

    def sheet(self, title, controls, actions=(), close="/", tall=False, width=480, kicker=None):
        """A short task over the current room: bottom sheet when narrow, dialog when wide. Returns Stack layers."""
        T = self.t
        heading = [caps(kicker, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS)] if kicker else []
        heading.append(serif(title, 24))
        head = ft.Row([ft.Column(heading, expand=True, spacing=4, tight=True),
                       icon_btn(ft.Icons.CLOSE, T("Close", "Fermer"), self.nav(close), color=INK_2)],
                      vertical_alignment=ft.CrossAxisAlignment.START)
        inner = [head, *controls]
        if actions:
            inner.append(ft.Row(list(actions), alignment=ft.MainAxisAlignment.END, spacing=8, wrap=True,
                                run_spacing=8))
        scrim_color = alpha("#0B151A", 0.58)
        shadow = ft.BoxShadow(blur_radius=40, color=alpha("#000000", 0.25), offset=ft.Offset(0, 12))
        swallow = lambda e: None  # taps inside the panel must not reach the scrim
        if self.wide:  # a dialog that hugs its content (a scrolling column would stretch to the full height)
            panel = ft.Container(ft.Column(inner, tight=True, spacing=14, horizontal_alignment=STRETCH),
                                 width=width, bgcolor=PAPER, border_radius=28, padding=28, shadow=shadow,
                                 on_click=swallow, margin=ft.Margin.symmetric(vertical=24))
            return [ft.Container(panel, alignment=ft.Alignment.CENTER, bgcolor=scrim_color, left=0, top=0, right=0,
                                 bottom=0, on_click=self.nav(close))]
        grip = ft.Container(ft.Container(width=44, height=4, border_radius=2, bgcolor="#CFC7B6"),
                            alignment=ft.Alignment.CENTER, padding=ft.Padding.only(bottom=2))
        panel = ft.Container(ft.Column([grip, *inner], tight=not tall, spacing=14, scroll=ft.ScrollMode.HIDDEN,
                                       horizontal_alignment=STRETCH),
                             bgcolor=PAPER, border_radius=ft.BorderRadius.only(top_left=28, top_right=28),
                             padding=ft.Padding.only(left=20, right=20, top=10, bottom=22), left=0, right=0, bottom=0,
                             top=64 if tall else None, on_click=swallow, shadow=shadow)
        return [ft.Container(bgcolor=scrim_color, left=0, top=0, right=0, bottom=0, on_click=self.nav(close)), panel]

    def lang_toggle(self, on_dark=False):
        m = self.m
        fg, bg = (ON_SLAB, alpha(ON_SLAB, 0.10)) if on_dark else (INK, "#E6E0D2")

        def option(code, label):
            selected = m.lang == code
            return ft.Container(ft.Text(label, size=12, weight=W700, color=(SLAB if on_dark else "#FFFFFF")
                                        if selected else fg),
                                bgcolor=(ON_SLAB if on_dark else INK) if selected else None, border_radius=999,
                                padding=ft.Padding.symmetric(horizontal=12, vertical=6),
                                on_click=self.on(self.set_language, code))
        return ft.Container(ft.Row([option("en", "English"), option("fr", "Français")], spacing=2, tight=True),
                            bgcolor=bg, border_radius=999, padding=3)

    # ------------------------------------------------------------------ actions on the fake model
    def set_language(self, code):
        self.m.lang = code
        self.page.run_task(self.page.push_route, self.url(self.route))

    def refresh(self):
        self.toast(self.t("Checked just now: nothing new", "Vérifié à l'instant : rien de nouveau"))

    def retry_usb(self):
        self.m.connected = True
        self.toast(self.t("USB key found", "Clé USB trouvée"))
        self.go("/")

    def snooze(self, key):
        self.m.snoozed.add(key)
        self.render()

    def switch_to(self, key):
        m = self.m
        place = next(a for a in m.keyring if a["key"] == key)
        lang, wizard = m.lang, m.wizard
        m.apply("healthy")
        m.lang, m.wizard, m.current = lang, wizard, key
        for name, value in PLACE_STATE.get(key, {}).items():
            setattr(m, name, value)
        if place["state"] == "ready":
            self.toast(self.t("Now using “%s”" % self.t(place["owner"]), "Vous utilisez « %s »" % self.t(place["owner"])))
        self.go("/")

    def publish(self):
        self.m.published, self.m.fresh = True, False
        self.toast(self.t("Authenticator published", "Authentifieur publié"))
        self.go("/")

    def save_backup(self):
        self.m.backup = TODAY
        self.toast(self.t("Backup saved", "Sauvegarde enregistrée"))
        self.go("/")

    def decide(self, rid, status):
        self.m.requests[rid]["status"] = status
        self.m.requests[rid]["decided"] = TODAY
        self.toast(self.t("Request approved", "Demande approuvée") if status == "accepted" else
                   self.t("Request rejected", "Demande rejetée"))
        self.go("/requests" if self.m.pending else "/")

    # ------------------------------------------------------------------ home
    def home_cards(self, state):
        """The contextual cards: each exists only while its subject needs the guardian."""
        m, T = self.m, self.t
        cards = []
        if state["error"]:
            other = next(a for a in m.keyring if a["state"] == "ready" and a["key"] != m.current)
            cards.append(action_card(
                "ok", other["icon"], T("Another authenticator is available", "Un autre authentifieur est disponible"),
                "%s · %s" % (T(other["owner"]), T(other["where"])),
                [btn(T("Use it", "L'utiliser"), self.on(self.switch_to, other["key"]), kind="soft", tone="ok", height=40)]))
            return cards
        pending = m.pending
        if pending:
            first = pending[0]
            count = len(first["recordings"])
            actions = [btn(T("Review", "Examiner"), self.nav("/requests/%d" % first["id"]), tone="call", height=42,
                           icon=ft.Icons.ARROW_FORWARD)]
            if len(pending) > 1:
                actions.append(btn(T(f"See all {len(pending)}", f"Voir les {len(pending)}"), self.nav("/requests"),
                                   kind="quiet", tone="call", height=42))
            cards.append(action_card("call", ft.Icons.MARK_EMAIL_UNREAD_OUTLINED, T(first["title"]),
                                     T(f"{count} recordings · received {T(first['ago'])}",
                                       f"{count} enregistrements · reçue {T(first['ago'])}"), actions, lead=True))
        if m.offline:
            cards.append(action_card(
                "mute", ft.Icons.CLOUD_OFF_OUTLINED, T("Requests can't be checked", "Impossible de vérifier les demandes"),
                T("Check your Internet connection. A new attempt is made every 5 minutes.",
                  "Vérifiez votre connexion Internet. Une nouvelle tentative a lieu toutes les 5 minutes."),
                [btn(T("Retry now", "Réessayer"), self.on(self.refresh), kind="soft", tone="mute", height=40,
                     icon=ft.Icons.REFRESH)], lead=True))
        elif not m.published:
            cards.append(action_card(
                "warn", ft.Icons.PUBLIC, T("Publish your authenticator", "Publiez votre authentifieur"),
                T("So that people can choose you as Key Guardian. Only your name, your ID and your public keys "
                  "are sent.",
                  "Pour que d'autres puissent vous choisir comme Gardien de Clés. Seuls votre nom, votre ID et "
                  "vos clés publiques sont envoyés."),
                [btn(T("Publish", "Publier"), self.nav("/publish"), tone="warn", height=42)], lead=True))
        if not m.backup and "backup" not in m.snoozed:
            cards.append(action_card(
                "warn", ft.Icons.INVENTORY_2_OUTLINED, T("Never backed up", "Jamais sauvegardé"),
                T("If this device is lost, your keys are lost with it. A backup takes ten seconds.",
                  "Si cet appareil est perdu, vos clés le sont aussi. Une sauvegarde prend dix secondes."),
                [btn(T("Make a backup", "Sauvegarder"), self.nav("/backup"), kind="soft", tone="warn", height=40),
                 btn(T("Not now", "Plus tard"), self.on(self.snooze, "backup"), kind="quiet", height=40)]))
        if m.passphrase == "stale" and "passphrase" not in m.snoozed:
            cards.append(action_card(
                "warn", ft.Icons.PASSWORD, T("Still remember your passphrase?", "Vous souvenez-vous de votre phrase secrète ?"),
                T("Last checked 7 months ago. Trying it now avoids a bad surprise later.",
                  "Dernière vérification il y a 7 mois. L'essayer maintenant évite une mauvaise surprise."),
                [btn(T("Check it", "La vérifier"), self.nav("/check"), kind="soft", tone="warn", height=40),
                 btn(T("Not now", "Plus tard"), self.on(self.snooze, "passphrase"), kind="quiet", height=40)]))
        return cards

    def doorbell(self):
        """The quiet line about requests, when nobody waits."""
        m, T = self.m, self.t
        if not m.usable or m.pending:
            return []
        if not m.published:
            return [card(ft.Row([ft.Icon(ft.Icons.MAIL_OUTLINE, size=22, color=INK_2),
                                 ft.Container(body(T("Once published, the requests of people who need your approval "
                                                     "will appear here.",
                                                     "Une fois publié, les demandes des personnes ayant besoin de "
                                                     "votre accord apparaîtront ici."), 13), expand=True)], spacing=14),
                         bg=None, border="#D5CDBC", radius=18, padding=14)]
        history = m.listed("accepted", "rejected")
        caption = T(f"{len(history)} past requests · see history", f"{len(history)} demandes passées · voir l'historique") \
            if history else T("You will be asked here when someone needs your approval.",
                              "Vous serez sollicité ici quand quelqu'un aura besoin de votre accord.")
        return [tool_tile(ft.Icons.MAIL_OUTLINE, T("No one is waiting", "Personne n'attend"), caption,
                          self.nav("/requests"))]

    def lately(self):
        m, T = self.m, self.t
        if not m.usable or m.scenario not in ("healthy", "requests", "one-request", "offline"):
            return []
        rows = [(ft.Icons.PASSWORD, T("Passphrase checked", "Phrase secrète vérifiée"), T("28 Nov", "28 nov.")),
                (ft.Icons.INVENTORY_2_OUTLINED, T("Backup saved", "Sauvegarde enregistrée"), T("19 Nov", "19 nov.")),
                (ft.Icons.CHECK_CIRCLE_OUTLINE, T("You approved “Family request: grandma's fall…”",
                                                  "Vous avez approuvé « Demande familiale : chute de mamie… »"),
                 T("5 Sept", "5 sept."))]
        lines = [ft.Row([ft.Icon(icon, size=16, color=INK_2),
                         ft.Container(ft.Text(text, size=13, color=INK_2, max_lines=1,
                                              overflow=ft.TextOverflow.ELLIPSIS), expand=True),
                         ft.Text(when, size=12, color=INK_2)], spacing=10) for icon, text, when in rows]
        return [ft.Container(ft.Column([caps(T("Lately", "Dernièrement")), *lines], spacing=9),
                             padding=ft.Padding.only(left=6, right=6, top=10))]

    def vault_tools(self):
        """Everything rare, in one place, each entry carrying its own state. [(group, [tiles])]"""
        m, T = self.m, self.t
        tile, W = self.tile, self.wide_text
        if not m.usable:
            return [(T("Keyring", "Trousseau"), [
                tile(ft.Icons.SWAP_HORIZ, T("Switch authenticator", "Changer d'authentifieur"),
                     T("1 other found", "1 autre trouvé"), self.nav("/keyring")),
                tile(ft.Icons.UNARCHIVE_OUTLINED, T("Restore a backup", "Restaurer une sauvegarde"),
                     T("Into an empty location", "Dans un emplacement vide"), self.nav("/restore"))]),
                (T("App", "Application"), self.app_tiles())]
        checked = {"today": T("Checked today", "Vérifiée aujourd'hui"),
                   "recent": T("Checked 12 days ago", "Vérifiée il y a 12 jours"),
                   "stale": T("Not checked for 7 months", "Pas vérifiée depuis 7 mois")}[m.passphrase]
        safekeeping = [
            tile(ft.Icons.PASSWORD, T("Check my passphrase", "Vérifier ma phrase secrète"), checked,
                 self.nav("/check"), tone="warn" if m.passphrase == "stale" else None),
            tile(ft.Icons.INVENTORY_2_OUTLINED, T("Make a backup", "Faire une sauvegarde"),
                 T(f"Last one: {T(m.backup)}", f"Dernière : {T(m.backup)}") if m.backup else
                 T("Never backed up", "Jamais sauvegardé"), self.nav("/backup"), tone=None if m.backup else "warn"),
            tile(ft.Icons.UNARCHIVE_OUTLINED, T("Restore a backup", "Restaurer une sauvegarde"),
                 T("Into an empty location", "Dans un emplacement vide"), self.nav("/restore"))]
        identity = [
            tile(ft.Icons.QR_CODE_2, T("My Authenticator ID", "Mon ID d'authentifieur"),
                 W(T("…\u2060c841 · copy, share, QR code", "…\u2060c841 · copier, partager, QR code"),
                   T("…\u2060c841 · copy, share, QR", "…\u2060c841 · copier, partager")), self.nav("/share")),
            tile(ft.Icons.DESCRIPTION_OUTLINED, T("Technical details", "Détails techniques"),
                 T("Keys, storage path, gateway", "Clés, emplacement, passerelle"), self.nav("/details")),
            tile(ft.Icons.SWAP_HORIZ, T("Switch authenticator", "Changer d'authentifieur"),
                 W(T("3 other places on the keyring", "3 autres emplacements au trousseau"),
                   T("3 other places", "3 autres emplacements")), self.nav("/keyring"))]
        danger = [tile(ft.Icons.DELETE_FOREVER_OUTLINED,
                       W(T("Destroy this authenticator…", "Détruire cet authentifieur…"),
                         T("Destroy authenticator…", "Détruire l'authentifieur…")),
                       W(T("Danger zone: asks you to type your name", "Zone de danger : demande de saisir votre nom"),
                         T("Asks you to type your name", "Demande de saisir votre nom")),
                       self.nav("/danger"), tone="bad")]
        return [(T("Safekeeping", "Mise en sûreté"), safekeeping), (T("Identity & keyring", "Identité et trousseau"), identity),
                (T("App", "Application"), self.app_tiles()), (T("Danger zone", "Zone de danger"), danger)]

    def tile(self, *args, **kw):
        """A tool tile: a full-width row in the drawer (narrow), a one-line cell of the grid (wide)."""
        return tool_tile(*args, chevron=not self.wide, one_line=self.wide, **kw)

    def wide_text(self, text, short):
        """The grid cells of the wide layout are narrower than the rows of the drawer: they get the short text."""
        return short if self.wide else text

    def app_tiles(self):
        m, T, W = self.m, self.t, self.wide_text
        return [self.tile(ft.Icons.TUNE, T("Settings", "Réglages"),
                          W(T("English · automatic checks on", "Français · vérifications automatiques"),
                            T("English · automatic checks", "Français · suivi automatique")) if m.auto_check
                          else W(T("English · automatic checks off", "Français · vérifications manuelles"),
                                 T("English · manual checks", "Français · suivi manuel")),
                          self.nav("/settings")),
                self.tile(ft.Icons.MENU_BOOK_OUTLINED, T("Help & glossary", "Aide et glossaire"),
                          W(T("How to read the dial, what a Key Guardian does", "Lire le cadran, le rôle du Gardien de Clés"),
                            T("How to read the dial", "Comment lire le cadran")),
                          self.nav("/help"))]

    def vault_handle(self):
        T = self.t
        return ft.Container(
            ft.Row([ft.Icon(ft.Icons.GRID_VIEW_ROUNDED, size=20, color=INK),
                    ft.Column([strong(T("Inside the vault", "Dans le coffre"), 14.5),
                               ft.Text(T("Backup, passphrase, ID, settings, help",
                                         "Sauvegarde, phrase secrète, ID, réglages, aide"), size=12, color=INK_2)],
                              spacing=0, tight=True, expand=True),
                    ft.Icon(ft.Icons.KEYBOARD_ARROW_UP, color=INK_2)], spacing=14),
            bgcolor=CARD, border=ft.Border.only(top=ft.BorderSide(1, LINE)),
            border_radius=ft.BorderRadius.only(top_left=24, top_right=24),
            padding=ft.Padding.only(left=20, right=18, top=12, bottom=14), on_click=self.nav("/vault"), ink=True)

    def home_pane(self):
        m, T = self.m, self.t
        state = self.hero_state()
        cards = self.home_cards(state)
        if not self.wide:
            calm = [] if cards else self.lately()  # recent activity only when nothing needs the guardian
            column = ft.Column([self.hero_slab(state), *cards, *self.doorbell(), *calm, gap(12)],
                               scroll=ft.ScrollMode.HIDDEN, expand=True, spacing=10, horizontal_alignment=STRETCH)
            return ft.Column([ft.Container(column, expand=True, padding=ft.Padding.only(left=12, right=12, top=12)),
                              self.vault_handle()], spacing=0, expand=True)
        name = T(m.auth["owner"]).split()[0] if m.auth["owner"] else ""
        greeting = T("Good evening, %s." % name, "Bonsoir, %s." % name) if m.usable else \
            T("Let's find your authenticator.", "Retrouvons votre authentifieur.")
        header = ft.Row([ft.Column([caps(T("Thursday 10 December", "Jeudi 10 décembre")), serif(greeting, 38)],
                                   spacing=6, expand=True),
                         icon_btn(ft.Icons.HELP_OUTLINE, T("Help", "Aide"), self.nav("/help"), color=INK_2),
                         icon_btn(ft.Icons.TUNE, T("Settings", "Réglages"), self.nav("/settings"), color=INK_2)],
                        vertical_alignment=ft.CrossAxisAlignment.START)
        if cards:
            needs = [caps(T("Needs you", "À faire")), *cards]
        else:
            needs = [caps(T("Needs you", "À faire")),
                     card(ft.Row([icon_tile(ft.Icons.SPA_OUTLINED, "ok"),
                                  ft.Column([strong(T("Nothing needs you", "Rien à faire")),
                                             body(T("This space fills up only when something deserves your attention: "
                                                    "a request, a missing backup, a passphrase to practise.",
                                                    "Cet espace ne se remplit que lorsque quelque chose mérite votre "
                                                    "attention : une demande, une sauvegarde manquante, une phrase "
                                                    "secrète à réviser."), 13)], spacing=4, expand=True, tight=True)],
                                 spacing=14, vertical_alignment=ft.CrossAxisAlignment.START), bg=None,
                          border="#D5CDBC")]
        side = [caps(T("Requests", "Demandes")), *self.doorbell()] if self.doorbell() else []
        if m.pending:
            side = [caps(T("Requests", "Demandes")),
                    tool_tile(ft.Icons.MAIL_OUTLINE, T("All requests", "Toutes les demandes"),
                              T(f"{len(m.pending)} waiting · {len(m.listed('accepted', 'rejected'))} answered",
                                f"{len(m.pending)} en attente · {len(m.listed('accepted', 'rejected'))} traitées"),
                              self.nav("/requests"))]
        side += self.lately()
        top = ft.Row([ft.Column(needs, spacing=10, expand=5, horizontal_alignment=STRETCH),
                      ft.Column(side, spacing=10, expand=4, horizontal_alignment=STRETCH)],
                     spacing=28, vertical_alignment=ft.CrossAxisAlignment.START)
        tiles = [tile for _group, group_tiles in self.vault_tools() for tile in group_tiles]
        rows = [ft.Row([ft.Container(tile, expand=True) for tile in tiles[i:i + 3]]
                       + [ft.Container(expand=True)] * (3 - len(tiles[i:i + 3])), spacing=12)
                for i in range(0, len(tiles), 3)]
        column = ft.Column([header, gap(8), top, gap(12), caps(T("Inside the vault", "Dans le coffre")), *rows, gap(20)],
                           spacing=10, scroll=ft.ScrollMode.AUTO, expand=True, horizontal_alignment=STRETCH)
        return ft.Container(column, padding=ft.Padding.only(left=44, right=40, top=30), expand=True)

    def screen_home(self, args):
        return self.frame(self.home_pane())

    def screen_vault(self, args):
        """Narrow: the drawer of rare actions, pulled up over the home. Wide: it is already on the home."""
        if self.wide:
            return self.frame(self.home_pane())
        T = self.t
        controls = []
        for group, tiles in self.vault_tools():
            danger = group == T("Danger zone", "Zone de danger")
            controls.append(ft.Container(caps(group, color=TONES["bad"]["fg"] if danger else INK_2),
                                         padding=ft.Padding.only(top=6, left=4)))
            controls += tiles
        layers = self.sheet(T("Inside the vault", "Dans le coffre"),
                            [ft.Column(controls, spacing=8, horizontal_alignment=STRETCH)], tall=True)
        return self.stacked(self.home_pane(), layers)

    # ------------------------------------------------------------------ keyring (switch authenticator)
    def keyring_rows(self, pick=None, expanded=None, only_empty=False):
        m, T = self.m, self.t
        rows = []
        for place in m.keyring:
            state, key = place["state"], place["key"]
            current = key == m.current and pick is None
            if state == "ready":
                published = key == "device"
                unplugged = key == m.current and not m.connected
                glyph = dial(44, ("ok", "ok", "ok" if published else "warn", "ok" if published else "warn")
                             if not unplugged else ("mute",) * 4, "mute" if unplugged else ("ok" if published else "warn"),
                             on_dark=False)
                title = T(place["owner"])
                caption = "%s · ID\u00a0…\u2060%s" % (T(place["where"]), place["uid"][-4:])
                note = pill(T("Not connected", "Non branchée"), "mute", ft.Icons.USB_OFF) if unplugged else (
                    pill(T("Published", "Publié"), "ok") if published else pill(T("Not published", "Non publié"), "warn"))
                handler = self.on(pick or self.switch_to, key)
            elif state == "empty":
                glyph = dial(44, ("new",) * 4, "new", on_dark=False)
                title, caption = T(place["where"]), T("Empty: no authenticator here", "Vide : aucun authentifieur ici")
                note = None
                handler = self.on(pick, key) if pick else self.nav("/keyring/" + key)
            else:
                glyph = dial(44, ("bad",) * 4, "bad", on_dark=False)
                title, caption = T(place["where"]), T("Damaged data: cannot be used", "Données endommagées : inutilisable")
                note = None
                handler = None if pick else self.on(self.switch_to, key)
            if only_empty and state != "empty":
                handler = None
            texts = [strong(title, 15), ft.Text(caption, size=12.5, color=INK_2)]
            if only_empty and state != "empty":
                texts.append(ft.Text(T("Already holds an authenticator", "Contient déjà un authentifieur") if state == "ready"
                                     else T("Cannot be used", "Inutilisable"), size=12, color=TONES["mute"]["fg"]))
            trailing = [pill(T("Current", "Actuel"), "ok", ft.Icons.CHECK)] if current else ([note] if note else [])
            selected = expanded == key
            inner = [ft.Row([glyph, ft.Column(texts, spacing=2, expand=True, tight=True), *trailing], spacing=12)]
            if selected and not pick:
                inner.append(ft.Row([btn(T("Create here", "Créer ici"), self.nav("/wizard/name"), height=40),
                                     btn(T("Restore a backup here", "Restaurer une sauvegarde ici"),
                                         self.nav("/restore"), kind="outline", height=40)],
                                    spacing=8, wrap=True, run_spacing=8))
            rows.append(card(ft.Column(inner, spacing=12, tight=True), on_click=handler, radius=20, padding=12,
                             bg=TONES["ok"]["soft"] if current else (CARD if handler else "#EFEADF"),
                             border=TONES["ok"]["fg"] if current or selected else LINE,
                             opacity=1.0 if handler or current else 0.75))
        return rows

    def keyring_sheet(self, close="/", expanded=None, first_run=False):
        T = self.t
        footer = ft.Row([btn(T("Choose another folder…", "Choisir un autre dossier…"), self.on(self.toast, T(
            "A folder picker would open here", "Un sélecteur de dossier s'ouvrirait ici")), kind="quiet",
            icon=ft.Icons.FOLDER_OUTLINED, height=40),
            ft.Row([ft.ProgressRing(width=12, height=12, stroke_width=2, color=INK_2),
                    ft.Text(T("Watching USB ports", "Ports USB surveillés"), size=12, color=INK_2)], spacing=8,
                   tight=True)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, wrap=True, run_spacing=4,
            vertical_alignment=CENTER)
        return self.sheet(T("Which authenticator do you use?", "Quel authentifieur utilisez-vous ?") if first_run
                          else T("Your keyring", "Votre trousseau"),
                          [body(T("Every place where an authenticator can live. Tap one to use it.",
                                  "Tous les emplacements où peut se trouver un authentifieur. Touchez-en un pour l'utiliser.")),
                           ft.Column(self.keyring_rows(expanded=expanded), spacing=8, horizontal_alignment=STRETCH),
                           footer], close=close, width=560)

    def screen_keyring(self, args):
        return self.frame(self.home_pane(), self.keyring_sheet(expanded=args[0] if args else None))

    # ------------------------------------------------------------------ requests
    def request_card(self, request):
        T = self.t
        n = len(request["recordings"])
        return card(ft.Row([icon_tile(ft.Icons.MARK_EMAIL_UNREAD_OUTLINED, "call"),
                            ft.Column([strong(T(request["title"]), 15),
                                       body(T(f"{n} recordings · received {T(request['ago'])}",
                                              f"{n} enregistrements · reçue {T(request['ago'])}"), 13),
                                       ft.Container(ft.Row([btn(T("Review", "Examiner"), self.nav("/requests/%d" % request["id"]),
                                                                tone="call", height=40, icon=ft.Icons.ARROW_FORWARD)]),
                                                    padding=ft.Padding.only(top=6))],
                                      spacing=4, expand=True, tight=True)],
                           spacing=14, vertical_alignment=ft.CrossAxisAlignment.START),
                    on_click=self.nav("/requests/%d" % request["id"]), border=alpha(TONES["call"]["fg"], 0.35))

    def answered_row(self, request):
        T = self.t
        ok = request["status"] == "accepted"
        tone = "ok" if ok else "bad"
        label = T("Approved on %s", "Approuvée le %s") if ok else T("Rejected on %s", "Rejetée le %s")
        return ft.Container(
            ft.Row([ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINE if ok else ft.Icons.CANCEL_OUTLINED, size=20,
                            color=TONES[tone]["fg"]),
                    ft.Column([ft.Text(T(request["title"]), size=13.5, color=INK, max_lines=1,
                                       overflow=ft.TextOverflow.ELLIPSIS),
                               ft.Text(label % T(request["decided"]), size=12, color=TONES[tone]["ink"])],
                              spacing=1, expand=True, tight=True),
                    ft.Icon(ft.Icons.CHEVRON_RIGHT, size=18, color=alpha(INK, 0.35))], spacing=12),
            padding=ft.Padding.symmetric(horizontal=6, vertical=8), border_radius=12,
            on_click=self.nav("/requests/%d" % request["id"]), ink=True)

    def requests_pane(self):
        m, T = self.m, self.t
        pending, answered = m.pending, m.listed("accepted", "rejected")
        if not m.published:
            waiting = [action_card("warn", ft.Icons.PUBLIC, T("Not published yet", "Pas encore publié"),
                                   T("Once published, the requests of people who need your approval will appear here.",
                                     "Une fois publié, les demandes des personnes ayant besoin de votre accord "
                                     "apparaîtront ici."),
                                   [btn(T("Publish", "Publier"), self.nav("/publish"), tone="warn", height=40)], lead=True)]
        elif pending:
            waiting = [caps(T(f"Waiting for you · {len(pending)}", f"En attente · {len(pending)}"),
                            color=TONES["call"]["fg"]), *[self.request_card(r) for r in pending]]
        else:
            waiting = [card(ft.Column([dial(72, ("ok",) * 4, "ok", on_dark=False),
                                       strong(T("No one is waiting", "Personne n'attend"), 16),
                                       body(T("You will be asked here when someone needs your approval to decrypt "
                                              "recordings.",
                                              "Vous serez sollicité ici quand quelqu'un aura besoin de votre accord "
                                              "pour déchiffrer des enregistrements."), 13,
                                            text_align=ft.TextAlign.CENTER)],
                                      horizontal_alignment=CENTER, spacing=8), padding=22, bg=None, border="#D5CDBC")]
        history = [caps(T("Answered", "Déjà traitées")),
                   *([self.answered_row(r) for r in answered] or
                     [body(T("No request handled yet.", "Aucune demande traitée pour l'instant."), 13)])]
        if self.wide:
            content = [ft.Row([ft.Column(waiting, spacing=10, expand=5, horizontal_alignment=STRETCH),
                               ft.Column(history, spacing=4, expand=4, horizontal_alignment=STRETCH)],
                              spacing=32, vertical_alignment=ft.CrossAxisAlignment.START)]
        else:
            content = [*waiting, gap(4), ft.Column(history, spacing=4, horizontal_alignment=STRETCH)]
        return self.pane(T("Requests", "Demandes"), content, max_width=780)

    def request_pane(self, request):
        T = self.t
        status = request["status"]
        n = len(request["recordings"])
        chip = {"pending": pill(T("Waiting for your answer", "En attente de votre réponse"), "call", ft.Icons.SCHEDULE),
                "accepted": pill(T("Approved on %s", "Approuvée le %s") % T(request.get("decided", TODAY)), "ok",
                                 ft.Icons.CHECK),
                "rejected": pill(T("Rejected on %s", "Rejetée le %s") % T(request.get("decided", TODAY)), "bad",
                                 ft.Icons.CLOSE)}[status]
        keys = (T("1 key", "1 clé") if n == 1 else T(f"{n} keys", f"{n} clés"),
                T("1 recording", "1 enregistrement") if n == 1 else T(f"{n} recordings", f"{n} enregistrements"))
        ask, tone, key_status = {
            "pending": (T("This request asks you to unlock %s for %s.",
                          "Cette demande vous demande de déverrouiller %s pour %s."), "call",
                        T("Waiting for your decision", "En attente de votre décision")),
            "accepted": (T("You unlocked %s for %s.", "Vous avez déverrouillé %s pour %s."), "ok",
                         T("Unlocked by you", "Déverrouillée par vous")),
            "rejected": (T("You refused to unlock %s for %s.", "Vous avez refusé de déverrouiller %s pour %s."), "mute",
                         T("Kept locked", "Restée verrouillée"))}[status]
        letter = card(ft.Column([
            ft.Row([chip]), serif(T(request["title"]), 23),
            body(T("Received on %s · from requester\u00a0…\u2060%s", "Reçue le %s · du demandeur\u00a0…\u2060%s")
                 % (T(request["date"]), request["requester"][-4:]), 13),
            ft.Container(ft.Row([ft.Icon(ft.Icons.KEY, size=18, color=TONES[tone]["fg"]),
                                 ft.Container(ft.Text(ask % keys, size=14, color=TONES[tone]["ink"], weight=W600),
                                              expand=True)], spacing=10),
                         bgcolor=TONES[tone]["soft"], border_radius=14, padding=12)], spacing=12), padding=18)
        tiles = []
        shape = ft.RoundedRectangleBorder(radius=16, side=ft.BorderSide(1, LINE))
        for index, (name, uid, key) in enumerate(request["recordings"]):
            tiles.append(ft.ExpansionTile(
                leading=ft.Icon(ft.Icons.VIDEOCAM_OUTLINED, color=INK_2),
                title=ft.Text(name, size=13.5 if self.wide else 12, color=INK, weight=W600, max_lines=1,
                              overflow=ft.TextOverflow.ELLIPSIS),
                subtitle=ft.Text(T(f"{uid} · 1 key", f"{uid} · 1 clé"), size=12, color=INK_2),
                expanded=index == 0, shape=shape, collapsed_shape=shape, bgcolor=CARD, collapsed_bgcolor=CARD,
                tile_padding=ft.Padding.symmetric(horizontal=14), controls_padding=ft.Padding.only(left=16, right=16, bottom=14),
                expanded_cross_axis_alignment=STRETCH,
                controls=[kv(T("Your key", "Votre clé"), "RSA_OAEP " + key, True),
                          kv(T("Status", "Statut"), key_status),
                          kv(T("Recorded", "Enregistré"), name[:4] + "-" + name[4:6] + "-" + name[6:8] + " "
                             + name[9:11] + ":" + name[11:13] + " UTC"),
                          kv(T("Device", "Appareil"), "Witness Angel Recorder · Raspberry Pi")]))
        technical = ft.ExpansionTile(
            leading=ft.Icon(ft.Icons.DESCRIPTION_OUTLINED, color=INK_2),
            title=ft.Text(T("Technical details", "Détails techniques"), size=13.5, color=INK, weight=W600),
            shape=shape, collapsed_shape=shape, bgcolor=CARD, collapsed_bgcolor=CARD,
            tile_padding=ft.Padding.symmetric(horizontal=14), controls_padding=ft.Padding.only(left=16, right=16, bottom=14),
            expanded_cross_axis_alignment=STRETCH,
            controls=[kv(T("Request ID", "ID de la demande"), request["uid"], True),
                      kv(T("Requester ID", "ID du demandeur"), request["requester"], True),
                      kv(T("Requester's response key", "Clé de réponse du demandeur"), request["response_key"], True)])
        bottom = None
        if status == "pending":
            bottom = ft.Row([btn(T("Reject", "Rejeter"), self.nav("/requests/%d/reject" % request["id"]), kind="outline",
                                 tone="bad", expand=2),
                             btn(T("Approve…", "Approuver…"), self.nav("/requests/%d/accept" % request["id"]), tone="call",
                                 icon=ft.Icons.KEY, expand=3)], spacing=10)
        return self.pane(T("Request", "Demande"), [letter, caps(T("Recordings", "Enregistrements")), *tiles, technical],
                         back="/requests", bottom=bottom)

    def passphrase_prompt(self, on_submit, wrong=False):
        """Hint + masked field, shared by Approve and Check. The sheet stays open on a wrong passphrase."""
        T = self.t
        error_text = T("Wrong passphrase, please try again", "Phrase secrète incorrecte, veuillez réessayer")
        entry = field(T("Passphrase", "Phrase secrète"), value="lantern orchard" if wrong else "", password=True,
                      autofocus=True, error=error_text if wrong else None)

        async def submit(e=None):
            if len(entry.value or "") >= 8:
                on_submit()
            else:
                entry.error = error_text
                entry.update()
        entry.on_submit = submit
        hint = ft.Container(ft.Row([ft.Icon(ft.Icons.LIGHTBULB_OUTLINE, size=18, color=TONES["new"]["fg"]),
                                    ft.Container(ft.Text(spans=[
                                        ft.TextSpan(T("Hint: ", "Indice : "), ft.TextStyle(weight=W700)),
                                        ft.TextSpan(T(HINT))], size=13.5, color=TONES["new"]["ink"]), expand=True)],
                                   spacing=10), bgcolor=TONES["new"]["soft"], border_radius=14, padding=12)
        note = ft.Row([ft.Icon(ft.Icons.LOCK_OUTLINE, size=16, color=INK_2),
                       ft.Container(body(T("Your passphrase unlocks your keys on this device only; it is never sent.",
                                           "Votre phrase secrète déverrouille vos clés sur cet appareil uniquement ; "
                                           "elle n'est jamais envoyée."), 12.5), expand=True)], spacing=8,
                      vertical_alignment=ft.CrossAxisAlignment.START)
        return [hint, entry, note], submit

    def screen_requests(self, args):
        m, T = self.m, self.t
        if not args:
            return self.frame(self.requests_pane())
        request = m.requests.get(int(args[0])) if args[0].isdigit() else None
        if request is None:
            return self.frame(self.requests_pane())
        back = "/requests/%d" % request["id"]
        step = args[1] if len(args) > 1 else None
        layers = None
        if step in ("accept", "accept-wrong") and request["status"] == "pending":
            controls, submit = self.passphrase_prompt(lambda: self.decide(request["id"], "accepted"),
                                                      wrong=step == "accept-wrong")
            layers = self.sheet(T("Approve this request", "Approuver cette demande"), controls,
                                [btn(T("Cancel", "Annuler"), self.nav(back), kind="quiet"),
                                 btn(T("Approve", "Approuver"), submit, tone="call", icon=ft.Icons.KEY)],
                                close=back, kicker=T(request["title"]))
        elif step == "reject" and request["status"] == "pending":
            layers = self.sheet(T("Reject this request?", "Rejeter cette demande ?"),
                                [body(T("The requester will not be able to decrypt these recordings with your keys. "
                                        "This cannot be undone.",
                                        "Le demandeur ne pourra pas déchiffrer ces enregistrements avec vos clés. "
                                        "Cette action est irréversible."), 14.5, INK)],
                                [btn(T("Cancel", "Annuler"), self.nav(back), kind="quiet"),
                                 btn(T("Reject", "Rejeter"), self.on(self.decide, request["id"], "rejected"), tone="bad")],
                                close=back, kicker=T(request["title"]))
        return self.frame(self.request_pane(request), layers)

    # ------------------------------------------------------------------ short tasks over the home
    def screen_check(self, args):
        m, T = self.m, self.t
        if args[:1] == ["ok"]:
            controls = [ft.Column([dial(96, ("ok",) * 4, "ok", on_dark=False),
                                   strong(T("Passphrase correct, all 3 keys can be unlocked.",
                                            "Phrase secrète correcte, les 3 clés peuvent être déverrouillées."), 16,
                                          text_align=ft.TextAlign.CENTER),
                                   body(T("You will be reminded to try it again in 6 months.",
                                          "Un rappel vous proposera de la réessayer dans 6 mois."), 13,
                                        text_align=ft.TextAlign.CENTER)], horizontal_alignment=CENTER, spacing=10)]
            layers = self.sheet(T("Check my passphrase", "Vérifier ma phrase secrète"), controls,
                                [btn(T("Done", "Terminé"), self.nav("/"))])
        else:
            def success():
                m.passphrase = "today"
                self.go("/check/ok")
            controls, submit = self.passphrase_prompt(success, wrong=args[:1] == ["wrong"])
            controls.insert(0, body(T("A rehearsal: nothing is sent, nothing changes. It only proves that you can "
                                      "still unlock your keys.",
                                      "Une répétition : rien n'est envoyé, rien ne change. Elle prouve seulement que "
                                      "vous pouvez encore déverrouiller vos clés.")))
            layers = self.sheet(T("Check my passphrase", "Vérifier ma phrase secrète"), controls,
                                [btn(T("Cancel", "Annuler"), self.nav("/"), kind="quiet"),
                                 btn(T("Check", "Vérifier"), submit)])
        return self.frame(self.home_pane(), layers)

    def screen_publish(self, args):
        m, T = self.m, self.t
        layers = self.sheet(
            T("Publish your authenticator?", "Publier votre authentifieur ?"),
            [body(T("Your name, your Authenticator ID and your 3 public keys will be sent to the gateway:",
                    "Votre nom, votre ID d'authentifieur et vos 3 clés publiques seront envoyés à la passerelle :"),
                  14.5, INK),
             ft.Container(mono(m.gateway_url, 12.5), bgcolor="#E9E4D8", border_radius=12, padding=12),
             ft.Row([ft.Icon(ft.Icons.INFO_OUTLINE, size=16, color=INK_2),
                     ft.Container(body(T("People can then choose you as Key Guardian. A publication cannot be "
                                         "changed or withdrawn. Your private keys and your passphrase never leave "
                                         "this device.",
                                         "Les utilisateurs pourront alors vous choisir comme Gardien de Clés. Une "
                                         "publication ne peut être ni modifiée ni retirée. Vos clés privées et votre "
                                         "phrase secrète ne quittent jamais cet appareil."), 12.5), expand=True)],
                    spacing=8, vertical_alignment=ft.CrossAxisAlignment.START)],
            [btn(T("Cancel", "Annuler"), self.nav("/"), kind="quiet"),
             btn(T("Publish", "Publier"), self.on(self.publish), tone="warn", icon=ft.Icons.PUBLIC)])
        return self.frame(self.home_pane(), layers)

    def screen_backup(self, args):
        m, T = self.m, self.t
        last = T(f"Last backup: {T(m.backup)}", f"Dernière sauvegarde : {T(m.backup)}") if m.backup else \
            T("No backup has been made from this app yet.", "Aucune sauvegarde n'a encore été faite depuis cette application.")
        layers = self.sheet(
            T("Make a backup", "Faire une sauvegarde"),
            [body(T("The backup contains your keys (protected by your passphrase) and your gateway secret, which "
                    "gives access to your requests. Keep it somewhere safe, for example on a USB key stored apart.",
                    "La sauvegarde contient vos clés (protégées par votre phrase secrète) et votre secret de "
                    "passerelle, qui donne accès à vos demandes. Conservez-la en lieu sûr, par exemple sur une clé USB "
                    "rangée à part."), 14, INK),
             card(ft.Row([ft.Icon(ft.Icons.FOLDER_ZIP_OUTLINED, color=INK_2),
                          ft.Column([mono("authenticator_alice-martin_c841.zip", 12.5),
                                     ft.Text(T("Goes to Documents/WitnessAngel/exports", "Ira dans Documents/WitnessAngel/exports"),
                                             size=12, color=INK_2)], spacing=2, expand=True, tight=True)], spacing=12),
                  radius=16, padding=12),
             pill(last, "ok" if m.backup else "warn", ft.Icons.SCHEDULE)],
            [btn(T("Cancel", "Annuler"), self.nav("/"), kind="quiet"),
             btn(T("Save the backup", "Enregistrer la sauvegarde"), self.on(self.save_backup), icon=ft.Icons.SAVE_ALT)])
        return self.frame(self.home_pane(), layers)

    def screen_share(self, args):
        m, T = self.m, self.t
        uid = m.auth["uid"] or ""
        layers = self.sheet(
            T("My Authenticator ID", "Mon ID d'authentifieur"),
            [body(T("Give this ID to the people who want you as Key Guardian. It is public: it unlocks nothing.",
                    "Donnez cet ID aux personnes qui vous veulent comme Gardien de Clés. Il est public : il ne "
                    "déverrouille rien.")),
             ft.Row([qr_placeholder(uid, 150)], alignment=ft.MainAxisAlignment.CENTER),
             ft.Container(mono(uid, 13, selectable=True, text_align=ft.TextAlign.CENTER), bgcolor="#E9E4D8",
                          border_radius=12, padding=12, alignment=ft.Alignment.CENTER),
             ft.Row([pill(T("Published on the gateway", "Publié sur la passerelle"), "ok", ft.Icons.PUBLIC) if m.published
                     else pill(T("Not published yet", "Pas encore publié"), "warn", ft.Icons.PUBLIC)],
                    alignment=ft.MainAxisAlignment.CENTER)],
            [btn(T("Share…", "Partager…"), self.on(self.toast, T("The share sheet of the system would open here",
                                                                 "Le partage du système s'ouvrirait ici")),
                 kind="outline", icon=ft.Icons.IOS_SHARE),
             btn(T("Copy the ID", "Copier l'ID"), self.on(self.toast, T("Authenticator ID copied", "ID d'authentifieur copié")),
                 icon=ft.Icons.CONTENT_COPY)])
        return self.frame(self.home_pane(), layers)

    # ------------------------------------------------------------------ rooms
    def group(self, title, controls, tone=None):
        return card(ft.Column([caps(title, color=TONES[tone]["fg"] if tone else INK_2), *controls], spacing=12,
                              horizontal_alignment=STRETCH), padding=18)

    def toggle(self, title, text, value, attribute):
        def changed(e):
            setattr(self.m, attribute, bool(e.control.value))
        return ft.Row([ft.Column([strong(title, 14.5), body(text, 12.5)], spacing=2, expand=True, tight=True),
                       ft.Switch(value=value, on_change=changed, active_track_color=TONES["ok"]["fg"])],
                      vertical_alignment=ft.CrossAxisAlignment.START, spacing=12)

    def screen_settings(self, args):
        m, T = self.m, self.t
        result = ft.Row([pill(T("Gateway reachable · tested 2 minutes ago", "Passerelle joignable · testée il y a 2 minutes"),
                              "ok", ft.Icons.CHECK)])

        def test(e=None):
            result.controls = [pill(T("Gateway reachable · tested just now", "Passerelle joignable · testée à l'instant"),
                                    "ok", ft.Icons.CHECK)]
            result.update()
        controls = [
            self.group(T("Language", "Langue"), [ft.Row([self.lang_toggle()]),
                                                 body(T("Applied immediately, and remembered.",
                                                        "Appliquée immédiatement, et mémorisée."), 12.5)]),
            self.group(T("Gateway", "Passerelle"), [
                field(T("Gateway URL", "URL de la passerelle"), m.gateway_url,
                      helper=T("Where your authenticator is published and where requests arrive. Must start with https://",
                               "Là où votre authentifieur est publié et où arrivent les demandes. Doit commencer par https://")),
                ft.Row([btn(T("Test connection", "Tester la connexion"), test, kind="outline", height=40,
                            icon=ft.Icons.WIFI_TETHERING)]), result]),
            self.group(T("Watching", "Surveillance"), [
                self.toggle(T("Check status automatically", "Vérifier le statut automatiquement"),
                            T("Looks for new requests when the app opens, and every 5 minutes while it stays open.",
                              "Recherche de nouvelles demandes à l'ouverture, puis toutes les 5 minutes."),
                            m.auto_check, "auto_check"),
                ft.Divider(height=1, color=LINE),
                self.toggle(T("Remind me to check my passphrase", "Me rappeler de vérifier ma phrase secrète"),
                            T("Every 6 months, the Passphrase ward of the dial opens until you try it.",
                              "Tous les 6 mois, le segment « Phrase secrète » du cadran s'ouvre jusqu'à ce que vous l'essayiez."),
                            m.remind_passphrase, "remind_passphrase")]),
            self.group(T("About", "À propos"), [
                ft.Text("Authenticator v2.0-proto by Witness Angel", size=14, weight=W600, color=INK),
                body(T("Licence: GNU GPL v2 or later · witnessangel.com", "Licence : GNU GPL v2 ou ultérieure · witnessangel.com"), 12.5)]),
        ]
        return self.frame(self.pane(T("Settings", "Réglages"), controls))

    def screen_details(self, args):
        m, T = self.m, self.t
        auth = m.auth
        state = T("Published, in sync", "Publié, synchronisé") if m.published else T("Not published", "Non publié")
        controls = [
            self.group(T("Identity", "Identité"), [
                kv(T("Owner", "Propriétaire"), T(auth["owner"]) if auth["owner"] else "—"),
                kv(T("Authenticator ID", "ID d'authentifieur"), auth["uid"] or "—", True),
                kv(T("Created on", "Créé le"), T(auth.get("created", ("Unknown", "Inconnue"))) + ", 09:31 UTC"),
                ft.Row([btn(T("Copy the ID", "Copier l'ID"), self.on(self.toast, T("Authenticator ID copied", "ID d'authentifieur copié")),
                            kind="outline", height=38, icon=ft.Icons.CONTENT_COPY)])]),
            self.group(T("Storage", "Stockage"), [kv(T("Location", "Emplacement"), T(auth["where"])),
                                                 kv(T("Path", "Chemin"), auth["path"], True)]),
            self.group(T("Keys", "Clés"), [
                ft.Row([ft.Icon(ft.Icons.KEY, size=16, color=TONES["ok"]["fg"]),
                        ft.Column([mono(label, 12.5),
                                   ft.Text(T("Private key present", "Clé privée présente"), size=12,
                                           color=TONES["ok"]["ink"])], spacing=1, expand=True, tight=True)],
                       spacing=12) for label in KEYPAIRS]),
            self.group(T("Gateway", "Passerelle"), [kv("URL", m.gateway_url, True), kv(T("State", "État"), state),
                                                    kv(T("Last check", "Dernière vérification"),
                                                       T("10 Dec 2026, 18:22 (2 minutes ago)", "10 déc. 2026, 18:22 (il y a 2 minutes)"))]),
            self.group(T("App", "Application"), [kv("Version", "2.0-proto"),
                                                 kv(T("Log file", "Fichier de log"), "~/.witnessangel/logs/app.log", True)]),
        ]
        return self.frame(self.pane(T("Technical details", "Détails techniques"), controls))

    def screen_danger(self, args):
        m, T = self.m, self.t
        owner = T(m.auth["owner"]) if m.auth["owner"] else T("DELETE", "SUPPRIMER")
        bad = TONES["bad"]
        destroy = btn(T("Destroy for ever", "Détruire définitivement"), self.on(self.destroy), tone="bad", disabled=True,
                      icon=ft.Icons.DELETE_FOREVER_OUTLINED, expand=True)

        def typed(e):
            destroy.disabled = (e.control.value or "").strip() != owner
            destroy.update()
        warning = card(ft.Column([
            ft.Row([dial(64, ("bad",) * 4, "bad", on_dark=False),
                    ft.Column([strong(T("This cannot be undone.", "Cette action est irréversible."), 17, bad["ink"]),
                               body(T("Your keys are erased from “%s”." % T(m.auth["where"]),
                                      "Vos clés sont effacées de « %s »." % T(m.auth["where"])), 13, bad["ink"])],
                              spacing=4, expand=True, tight=True)], spacing=14),
            body(T("Beware: recordings that were encrypted for you may become impossible to decrypt, for ever. "
                   "Nobody, not even Witness Angel, can rebuild your keys.",
                   "Attention : les enregistrements chiffrés pour vous pourraient devenir impossibles à déchiffrer, "
                   "pour toujours. Personne, pas même Witness Angel, ne peut reconstituer vos clés."), 14, bad["ink"]),
            *([body(T("This authenticator is published: people who chose you as Key Guardian will no longer get "
                      "your approval.",
                      "Cet authentifieur est publié : les personnes qui vous ont choisi comme Gardien de Clés "
                      "n'obtiendront plus votre accord."), 14, bad["ink"])] if m.published else [])],
            spacing=12), bg=bad["soft"], border=alpha(bad["fg"], 0.4), padding=18)
        backup = action_card(
            "warn" if not m.backup else "ok", ft.Icons.INVENTORY_2_OUTLINED,
            T("Back up first", "Sauvegarder d'abord") if not m.backup else T("A backup exists", "Une sauvegarde existe"),
            T("No backup was ever made. Without one, there is no way back.",
              "Aucune sauvegarde n'a été faite. Sans elle, aucun retour possible.") if not m.backup else
            T(f"Made on {T(m.backup)}. Make sure you still have the file before going on.",
              f"Faite le {T(m.backup)}. Vérifiez que vous avez toujours le fichier avant de continuer."),
            [btn(T("Make a backup", "Faire une sauvegarde"), self.nav("/backup"), kind="soft",
                 tone="warn" if not m.backup else "ok", height=40)])
        confirm = self.group(T("Confirm", "Confirmer"), [
            body(T(f"Type {owner} to confirm", f"Tapez {owner} pour confirmer"), 14, INK),
            field(T("Owner name", "Nom du propriétaire"), on_change=typed)], tone="bad")
        bottom = ft.Row([btn(T("Keep it", "Le conserver"), self.nav("/"), kind="outline", expand=True), destroy], spacing=10)
        return self.frame(self.pane(T("Danger zone", "Zone de danger"), [warning, backup, confirm], bottom=bottom))

    def destroy(self):
        self.toast(self.t("Authenticator destroyed", "Authentifieur détruit"))
        self.go("/welcome")

    def screen_help(self, args):
        T = self.t
        legend_rows = [
            (("ok",) * 4, "ok", T("All is well", "Tout va bien"),
             T("Four closed wards, a green heart: nothing to do.", "Quatre segments fermés, un cœur vert : rien à faire.")),
            (("ok", "warn", "ok", "warn"), "ok", T("A ward is open", "Un segment est ouvert"),
             T("Dotted, amber: something would make you safer (publish, back up, check your passphrase).",
               "En pointillés, ambre : un geste vous protégerait mieux (publier, sauvegarder, vérifier la phrase).")),
            (("ok",) * 4, "call", T("Someone is waiting", "Quelqu'un attend"),
             T("A blue heart with a number: requests need your answer.",
               "Un cœur bleu avec un nombre : des demandes attendent votre réponse.")),
            (("mute",) * 4, "mute", T("Out of reach", "Hors de portée"),
             T("Grey and empty: the USB key is unplugged, or the gateway can't be reached.",
               "Gris et vide : la clé USB est débranchée, ou la passerelle est injoignable.")),
        ]
        legend = self.group(T("Reading the dial", "Lire le cadran"), [
            ft.Row([dial(46, wards, tone, on_dark=False),
                    ft.Column([strong(title, 14.5), body(text, 12.5)], spacing=2, expand=True, tight=True)], spacing=14)
            for wards, tone, title, text in legend_rows])
        wards = self.group(T("The four wards", "Les quatre segments"), [
            ft.Row([ft.Icon(icon, size=18, color=INK_2),
                    ft.Column([strong(title, 14), body(text, 12.5)], spacing=1, expand=True, tight=True)], spacing=12,
                   vertical_alignment=ft.CrossAxisAlignment.START)
            for icon, title, text in [
                (ft.Icons.KEY_OUTLINED, T("Keys (top left)", "Clés (en haut à gauche)"),
                 T("Your keys are present and complete in the chosen location.",
                   "Vos clés sont présentes et complètes à l'emplacement choisi.")),
                (ft.Icons.PASSWORD, T("Passphrase (top right)", "Phrase secrète (en haut à droite)"),
                 T("You proved recently that you still know it.", "Vous avez prouvé récemment que vous la connaissez encore.")),
                (ft.Icons.PUBLIC, T("Publication (bottom left)", "Publication (en bas à gauche)"),
                 T("The gateway knows you, so people can choose you.", "La passerelle vous connaît : on peut vous choisir.")),
                (ft.Icons.INVENTORY_2_OUTLINED, T("Backup (bottom right)", "Sauvegarde (en bas à droite)"),
                 T("A copy of your keys exists outside this device.", "Une copie de vos clés existe hors de cet appareil."))]])
        shape = ft.RoundedRectangleBorder(radius=16, side=ft.BorderSide(1, LINE))
        topics = [
            (T("What does a Key Guardian do?", "Que fait un Gardien de Clés ?"),
             T("Recordings made by Witness Angel devices are encrypted so that nobody can watch them alone. You hold "
               "one of the keys. When someone has a legitimate need, they send you a request; you approve it with "
               "your passphrase, or reject it.",
               "Les enregistrements des appareils Witness Angel sont chiffrés pour que personne ne puisse les voir "
               "seul. Vous détenez l'une des clés. En cas de besoin légitime, on vous envoie une demande ; vous "
               "l'approuvez avec votre phrase secrète, ou vous la rejetez.")),
            (T("About your passphrase", "À propos de votre phrase secrète"),
             T("It protects your private keys. It is never stored and never sent. If you forget it, nobody can "
               "recover it. The hint is public: never write the passphrase in it.",
               "Elle protège vos clés privées. Elle n'est jamais stockée ni envoyée. Si vous l'oubliez, personne ne "
               "peut la retrouver. L'indice est public : n'y écrivez jamais la phrase elle-même.")),
            (T("Publishing", "Publier"),
             T("Publishing sends your name, your Authenticator ID and your public keys to the gateway, once. "
               "It cannot be changed afterwards.",
               "Publier envoie votre nom, votre ID d'authentifieur et vos clés publiques à la passerelle, une seule "
               "fois. Cela ne peut plus être modifié ensuite.")),
            (T("Backups", "Sauvegardes"),
             T("A backup is a ZIP archive of your authenticator. Your keys stay protected by your passphrase inside it.",
               "Une sauvegarde est une archive ZIP de votre authentifieur. Vos clés y restent protégées par votre "
               "phrase secrète.")),
        ]
        tiles = [ft.ExpansionTile(title=ft.Text(title, size=14, weight=W600, color=INK), shape=shape, collapsed_shape=shape,
                                  bgcolor=CARD, collapsed_bgcolor=CARD, expanded=index == 0,
                                  tile_padding=ft.Padding.symmetric(horizontal=16),
                                  controls_padding=ft.Padding.only(left=16, right=16, bottom=14),
                                  expanded_cross_axis_alignment=STRETCH, controls=[body(text, 13.5)])
                 for index, (title, text) in enumerate(topics)]
        glossary = self.group(T("Glossary", "Glossaire"), [
            kv(T("Authenticator", "Authentifieur"), T("Your set of keys, protected by your passphrase.",
                                                      "Votre jeu de clés, protégé par votre phrase secrète.")),
            kv(T("Key Guardian", "Gardien de Clés"), T("You: the person who approves or rejects requests.",
                                                       "Vous : la personne qui approuve ou rejette les demandes.")),
            kv(T("Gateway", "Passerelle"), T("The Witness Angel server that relays publications and requests.",
                                             "Le serveur Witness Angel qui relaie publications et demandes.")),
            kv(T("Request", "Demande"), T("Someone asking you to unlock keys for some recordings.",
                                          "Quelqu'un vous demande de déverrouiller des clés pour des enregistrements."))])
        return self.frame(self.pane(T("Help", "Aide"), [legend, wards, *tiles, glossary]))

    def screen_restore(self, args):
        m, T = self.m, self.t
        if args[:1] == ["done"]:
            done = card(ft.Column([dial(96, ("ok", "warn", "ok", "ok"), "ok", on_dark=False),
                                   serif(T("Backup restored", "Sauvegarde restaurée"), 26, text_align=ft.TextAlign.CENTER),
                                   body(T("“Alice Martin” now also lives on USB key F: · SANDISK. Check your passphrase "
                                          "to close the last ward.",
                                          "« Alice Martin » se trouve désormais aussi sur la clé USB F: · SANDISK. "
                                          "Vérifiez votre phrase secrète pour refermer le dernier segment."),
                                        text_align=ft.TextAlign.CENTER),
                                   ft.Row([btn(T("Continue", "Continuer"), self.nav("/"), kind="quiet"),
                                           btn(T("Check my passphrase", "Vérifier ma phrase secrète"), self.nav("/check"))],
                                          alignment=ft.MainAxisAlignment.CENTER, wrap=True)],
                                  horizontal_alignment=CENTER, spacing=12), padding=24)
            return self.frame(self.pane(T("Restore a backup", "Restaurer une sauvegarde"), [done]))
        files = [card(ft.Row([ft.Icon(ft.Icons.RADIO_BUTTON_CHECKED if index == 0 else ft.Icons.RADIO_BUTTON_UNCHECKED,
                                      color=TONES["ok"]["fg"] if index == 0 else INK_2, size=20),
                              ft.Icon(ft.Icons.FOLDER_ZIP_OUTLINED, color=INK_2, size=20),
                              ft.Column([mono(name, 12.5), ft.Text(T(info), size=12, color=INK_2)], spacing=1,
                                        expand=True, tight=True)], spacing=10),
                      radius=16, padding=12, border=TONES["ok"]["fg"] if index == 0 else LINE)
                 for index, (name, info) in enumerate(BACKUP_FILES)]
        places = self.keyring_rows(pick=lambda key: None, only_empty=True, expanded="usb_f")
        controls = [caps(T("1 · Choose the ZIP archive", "1 · Choisir l'archive ZIP")),
                    body(T("From Documents/WitnessAngel/exports", "Depuis Documents/WitnessAngel/exports"), 12.5),
                    *files,
                    ft.Row([btn(T("Browse…", "Parcourir…"), self.on(self.toast, T("A file picker would open here",
                                                                               "Un sélecteur de fichier s'ouvrirait ici")),
                                kind="quiet", icon=ft.Icons.FOLDER_OUTLINED, height=40)]),
                    caps(T("2 · Where to restore it", "2 · Où la restaurer")),
                    body(T("Only empty locations can receive a backup.",
                           "Seuls les emplacements vides peuvent recevoir une sauvegarde."), 12.5),
                    *places]
        bottom = ft.Row([btn(T("Restore to USB key F:", "Restaurer sur la clé USB F:"), self.nav("/restore/done"),
                             icon=ft.Icons.UNARCHIVE_OUTLINED, expand=True)])
        return self.frame(self.pane(T("Restore a backup", "Restaurer une sauvegarde"), controls, bottom=bottom))

    # ------------------------------------------------------------------ first launch and wizard
    def choice(self, icon, title, text, route, lead=False):
        T = self.t
        heading = [strong(title, 16, "#FFFFFF" if lead else INK)]
        if lead:
            heading.append(ft.Container(ft.Text(T("Recommended", "Recommandé"), size=11, weight=W700, color=INK),
                                        bgcolor=TONES["new"]["glow"], border_radius=999,
                                        padding=ft.Padding.symmetric(horizontal=8, vertical=2)))
        return card(ft.Row([ft.Icon(icon, size=24, color=TONES["new"]["glow"] if lead else INK),
                            ft.Column([ft.Row(heading, spacing=8, wrap=True, run_spacing=4),
                                       ft.Text(text, size=13, color=alpha("#FFFFFF", 0.78) if lead else INK_2)],
                                      spacing=3, expand=True, tight=True),
                            ft.Icon(ft.Icons.ARROW_FORWARD, size=20, color="#FFFFFF" if lead else alpha(INK, 0.4))],
                           spacing=14),
                    on_click=self.nav(route), bg=INK if lead else CARD, border=None if lead else LINE, padding=16)

    def welcome_parts(self):
        T = self.t
        choices = [
            self.choice(ft.Icons.KEY, T("Create a new authenticator", "Créer un nouvel authentifieur"),
                        T("Generate your keys, protected by a passphrase. About 2 minutes.",
                          "Générez vos clés, protégées par une phrase secrète. Environ 2 minutes."), "/wizard/where", lead=True),
            self.choice(ft.Icons.UNARCHIVE_OUTLINED, T("Restore from a backup", "Restaurer depuis une sauvegarde"),
                        T("Use a ZIP archive exported earlier", "Utilisez une archive ZIP exportée auparavant"), "/restore"),
            self.choice(ft.Icons.USB, T("I already have one", "J'en ai déjà un"),
                        T("On a USB key or in a folder", "Sur une clé USB ou dans un dossier"), "/welcome/existing")]
        headline = serif(T("Become a Key Guardian", "Devenez Gardien de Clés"), 38 if self.wide else 30, ON_SLAB,
                         text_align=ft.TextAlign.CENTER)
        text = body(T("As a Key Guardian, you help protect recordings: nobody can decrypt them without your approval.",
                      "En tant que Gardien de Clés, vous aidez à protéger des enregistrements : personne ne peut les "
                      "déchiffrer sans votre accord."), 14.5 if self.wide else 13.5, ON_SLAB_2, text_align=ft.TextAlign.CENTER)
        the_dial = dial(250 if self.wide else 188, ("new",) * 4, "new", ("icon", ft.Icons.KEY_OUTLINED))
        self._halo, self._halo_fast = the_dial._halo, False
        return the_dial, headline, text, choices

    def slab(self, controls, wide=False, **kw):
        return ft.Container(ft.Column(controls, horizontal_alignment=CENTER, spacing=10, tight=not wide),
                            gradient=ft.LinearGradient(begin=ft.Alignment.TOP_CENTER, end=ft.Alignment.BOTTOM_CENTER,
                                                       colors=["#1A323C", SLAB]),
                            border_radius=32, padding=24 if wide else ft.Padding.only(left=18, right=18, top=14, bottom=20),
                            **kw)

    def brand(self):
        return ft.Row([ft.Icon(ft.Icons.SHIELD_OUTLINED, size=16, color=ON_SLAB_2), caps("Witness Angel", ON_SLAB_2)],
                      spacing=6, tight=True)

    def screen_welcome(self, args):
        T = self.t
        the_dial, headline, text, choices = self.welcome_parts()
        overlay = self.keyring_sheet(close="/welcome", first_run=True) if args[:1] == ["existing"] else None
        if self.wide:
            side = ft.Container(self.slab([ft.Row([self.brand()]), ft.Container(expand=True), the_dial, gap(8), headline,
                                           text, ft.Container(expand=True),
                                           ft.Text(T("Your keys never leave this device.", "Vos clés ne quittent jamais cet appareil."),
                                                   size=12, color=ON_SLAB_2)], wide=True),
                                width=520, padding=ft.Padding.only(left=20, top=20, bottom=20))
            pane = ft.Container(ft.Column([
                ft.Row([ft.Container(expand=True), self.lang_toggle()]), ft.Container(expand=True),
                ft.Container(ft.Column([caps(T("First launch", "Premier lancement")),
                                        serif(T("How would you like to start?", "Comment souhaitez-vous commencer ?"), 34),
                                        gap(6), *choices], spacing=12, horizontal_alignment=STRETCH), width=520),
                ft.Container(expand=True), gap(30)], horizontal_alignment=CENTER), padding=28, expand=True)
            return self.frame(pane, overlay, side=side)
        top = ft.Row([self.brand(), ft.Container(expand=True), self.lang_toggle(on_dark=True)])
        promise = ft.Row([ft.Icon(ft.Icons.LOCK_OUTLINE, size=15, color=INK_2),
                          ft.Container(body(T("Your private keys and your passphrase never leave this device.",
                                              "Vos clés privées et votre phrase secrète ne quittent jamais cet appareil."),
                                            12.5), expand=True)], spacing=8,
                         vertical_alignment=ft.CrossAxisAlignment.START)
        column = ft.Column([self.slab([top, gap(2), the_dial, gap(2), headline, text]), gap(2), *choices,
                            ft.Container(promise, padding=ft.Padding.only(left=8, right=8, top=8)), gap(12)],
                           scroll=ft.ScrollMode.HIDDEN, expand=True, spacing=10, horizontal_alignment=STRETCH)
        return self.stacked(ft.Container(column, padding=ft.Padding.only(left=12, right=12, top=12), expand=True), overlay)

    # The four steps of the creation, each closing one ward of the dial under construction.
    STEPS = ["where", "name", "passphrase", "promise"]

    def wizard_wards(self, index):
        return tuple("lit" if i < index else ("new" if i == index else "mute") for i in range(4))

    def wizard_frame(self, step, title, intro, controls, next_button, back):
        T = self.t
        index = self.STEPS.index(step)
        names = [T("Where to keep it", "Où le conserver"), T("Your name", "Votre nom"),
                 T("Passphrase", "Phrase secrète"), T("Before you continue", "Avant de continuer")]
        back_button = btn(T("Back", "Retour"), self.nav(back), kind="quiet")
        if self.wide:
            the_dial = dial(220, self.wizard_wards(index), "new", ("count", str(index + 1), T("of 4", "sur 4")))
            self._halo, self._halo_fast = the_dial._halo, False
            steps = []
            for i, name in enumerate(names):
                done, current = i < index, i == index
                color = TONES["new"]["glow"] if done or current else ON_SLAB_2
                steps.append(ft.Row([ft.Icon(ft.Icons.CHECK_CIRCLE if done else (
                    ft.Icons.RADIO_BUTTON_CHECKED if current else ft.Icons.RADIO_BUTTON_UNCHECKED), size=18, color=color),
                    ft.Text(name, size=14, color=ON_SLAB if current else ON_SLAB_2, weight=W600 if current else None)],
                    spacing=10))
            side = ft.Container(self.slab([ft.Row([self.brand()]), gap(10), the_dial, gap(6),
                                           serif(T("Each step closes a ward of your dial.",
                                                   "Chaque étape referme un segment de votre cadran."), 24, ON_SLAB,
                                                 text_align=ft.TextAlign.CENTER), gap(10),
                                           ft.Container(ft.Column(steps, spacing=12), width=240), ft.Container(expand=True),
                                           ft.Text(T("Your passphrase never leaves this device.",
                                                     "Votre phrase secrète ne quitte jamais cet appareil."), size=12,
                                                   color=ON_SLAB_2)], wide=True),
                                width=412, padding=ft.Padding.only(left=20, top=20, bottom=20))
            column = ft.Column([ft.Row([caps(T(f"Step {index + 1} of 4", f"Étape {index + 1} sur 4")),
                                        ft.Container(expand=True),
                                        btn(T("Cancel", "Annuler"), self.nav("/welcome"), kind="quiet", height=36)]),
                                serif(title, 36), body(intro, 14.5), gap(4), *controls, gap(10),
                                ft.Row([back_button, ft.Container(expand=True), next_button]), gap(24)],
                               spacing=12, horizontal_alignment=STRETCH)
            pane = ft.Container(ft.Column([ft.Container(column, width=560)], scroll=ft.ScrollMode.AUTO, expand=True),
                                padding=ft.Padding.only(left=56, right=48, top=36), expand=True)
            return self.frame(pane, side=side)
        top = ft.Container(ft.Row([icon_btn(ft.Icons.ARROW_BACK, T("Back", "Retour"), self.nav(back)),
                                   ft.Column([caps(T(f"Step {index + 1} of 4", f"Étape {index + 1} sur 4")),
                                              ft.Text(names[index], size=13, color=INK_2)], spacing=0, expand=True, tight=True),
                                   dial(46, self.wizard_wards(index), "new", on_dark=False)], spacing=4),
                           padding=ft.Padding.only(left=6, right=16, top=8, bottom=4))
        main = ft.Container(ft.Column([serif(title, 28), body(intro), gap(2), *controls, gap(20)], spacing=12,
                                      scroll=ft.ScrollMode.HIDDEN, expand=True, horizontal_alignment=STRETCH),
                            padding=ft.Padding.symmetric(horizontal=18), expand=True)
        next_button.expand = True
        bar = ft.Container(ft.Row([next_button], spacing=8), bgcolor=CARD,
                           border=ft.Border.only(top=ft.BorderSide(1, LINE)),
                           padding=ft.Padding.only(left=16, right=16, top=12, bottom=14))
        return ft.Column([top, main, bar], spacing=0, expand=True)

    def screen_wizard(self, args):
        step = args[0] if args else "where"
        demo_errors = step == "passphrase-errors"
        if demo_errors:
            step = "passphrase"
            self.m.wizard.update(pp="sunny-days!", pp2="sunny-day!", hint="sunny-days! on the fridge")
        elif step == "passphrase" and not self.m.wizard["pp"]:
            phrase = "harbor violin ember meadow copper"
            self.m.wizard.update(pp=phrase, pp2=phrase, hint=self.t(HINT))
        build = getattr(self, "wizard_" + step, None) or self.wizard_where
        return build()

    def wizard_where(self):
        m, T = self.m, self.t
        options = [
            ("device", ft.Icons.SMARTPHONE, T("On this device", "Sur cet appareil"),
             T("Stored in the app's private storage", "Stocké dans l'espace privé de l'application"), True, None),
            ("usb_f", ft.Icons.USB, T("USB key F: · SANDISK", "Clé USB F: · SANDISK"),
             T("Empty · 28.6 GB free. You carry your keys with you.", "Vide · 28,6 Go libres. Vos clés vous suivent."), False, None),
            ("usb_e", ft.Icons.USB, T("USB key E: · KINGSTON", "Clé USB E: · KINGSTON"),
             T("Already holds “Alice Martin (work)” · ID\u00a0…\u20607f3e", "Contient déjà « Alice Martin (travail) » · ID\u00a0…\u20607f3e"), False,
             T("Use this one", "Utiliser celui-ci")),
            ("other", ft.Icons.FOLDER_OUTLINED, T("Other folder…", "Autre dossier…"),
             T("Choose a folder on this computer", "Choisissez un dossier sur cet ordinateur"), False, None)]

        def select(key):
            m.wizard["where"] = key
            self.render()
        cards = []
        for key, icon, title, text, recommended, action in options:
            selected = m.wizard["where"] == key and not action
            heading = [strong(title, 15)]
            if recommended:
                heading.append(pill(T("Recommended", "Recommandé"), "new"))
            texts = [ft.Row(heading, spacing=8, wrap=True, run_spacing=2), ft.Text(text, size=12.5, color=INK_2)]
            if action:  # an authenticator already lives there: offer it instead of a radio button
                texts.append(ft.Container(ft.Row([btn(action, self.on(self.switch_to, key), kind="soft", tone="ok",
                                                      height=38)]), padding=ft.Padding.only(top=6)))
            trailing = [] if action else [
                ft.Icon(ft.Icons.RADIO_BUTTON_CHECKED if selected else ft.Icons.RADIO_BUTTON_UNCHECKED,
                        color=INK if selected else alpha(INK, 0.35))]
            cards.append(card(ft.Row([icon_tile(icon, "new" if selected else "mute"),
                                      ft.Column(texts, spacing=2, expand=True, tight=True), *trailing], spacing=12,
                                     vertical_alignment=ft.CrossAxisAlignment.START if action else CENTER),
                              on_click=None if action else self.on(select, key), padding=14,
                              border=INK if selected else LINE, bg="#FFFFFF" if selected else CARD))
        return self.wizard_frame("where", T("Where to keep it", "Où le conserver"),
                                 T("Your authenticator is a small folder of keys. Choose where it lives.",
                                   "Votre authentifieur est un petit dossier de clés. Choisissez où il réside."),
                                 cards, btn(T("Next", "Suivant"), self.nav("/wizard/name"), icon=ft.Icons.ARROW_FORWARD),
                                 back="/welcome")

    def wizard_name(self):
        m, T = self.m, self.t
        counter = ft.Text("%d / 100" % len(m.wizard["name"]), size=12, color=INK_2)
        next_button = btn(T("Next", "Suivant"), self.nav("/wizard/passphrase"), icon=ft.Icons.ARROW_FORWARD,
                          disabled=not m.wizard["name"].strip())

        def changed(e):
            value = (e.control.value or "").strip()
            m.wizard["name"] = value
            counter.value = "%d / 100" % len(value)
            e.control.error = None if value else T("Please enter your name", "Veuillez saisir votre nom")
            if len(value) > 100:
                e.control.error = T("100 characters maximum", "100 caractères maximum")
            next_button.disabled = not value or len(value) > 100
            self.page.update()
        entry = field(T("Your name", "Votre nom"), m.wizard["name"], on_change=changed, autofocus=True,
                      helper=T("Shown to the people who choose you as Key Guardian",
                               "Affiché aux personnes qui vous choisissent comme Gardien de Clés"))
        preview = card(ft.Row([ft.Container(ft.Text("AM", size=13, weight=W700, color="#FFFFFF"), width=38, height=38,
                                            shape=ft.BoxShape.CIRCLE, bgcolor=INK, alignment=ft.Alignment.CENTER),
                               ft.Column([caps(T("What others will see", "Ce que les autres verront")),
                                          ft.Text(T("Key Guardian: %s · ID\u00a0…\u2060c841", "Gardien de Clés : %s · ID\u00a0…\u2060c841")
                                                  % (m.wizard["name"] or "…"), size=13.5, color=INK)],
                                         spacing=2, expand=True, tight=True)], spacing=12), bg=None, border="#D5CDBC",
                       padding=14)
        return self.wizard_frame("name", T("Your name", "Votre nom"),
                                 T("People who pick a Key Guardian need to recognise you.",
                                   "Les personnes qui choisissent un Gardien de Clés doivent vous reconnaître."),
                                 [entry, ft.Row([ft.Container(expand=True), counter]), preview], next_button,
                                 back="/wizard/where")

    def wizard_passphrase(self):
        m, T = self.m, self.t
        w = m.wizard
        meter = ft.ProgressBar(value=0, bar_height=6, border_radius=3, bgcolor="#E3DDCF")
        meter_text = ft.Text("", size=12.5, weight=W600)
        first = field(T("Passphrase", "Phrase secrète"), w["pp"], password=True)
        second = field(T("Type it again", "Saisissez-la à nouveau"), w["pp2"], password=True)
        hint = field(T("Hint", "Indice"), w["hint"],
                     helper=T("A public reminder; never write the passphrase itself",
                              "Un aide-mémoire public ; n'y écrivez jamais la phrase elle-même"))
        next_button = btn(T("Next", "Suivant"), self.nav("/wizard/promise"), icon=ft.Icons.ARROW_FORWARD)

        def validate(update=True):
            pp, pp2, reminder = first.value or "", second.value or "", (hint.value or "").strip()
            w.update(pp=pp, pp2=pp2, hint=reminder)
            n = len(pp)
            good = 20 <= n <= 100
            meter.value = min(n / 20, 1)
            meter.color = TONES["ok" if good else "warn"]["fg"]
            meter_text.value = T(f"{n} / 20 characters minimum", f"{n} / 20 caractères minimum")
            meter_text.color = TONES["ok" if good else "warn"]["ink"]
            first.error = None
            if n and n < 20:
                first.error = T(f"Too short: {20 - n} more characters needed", f"Trop courte : encore {20 - n} caractères")
            elif n > 100:
                first.error = T("100 characters maximum", "100 caractères maximum")
            second.error = T("The passphrases do not match", "Les phrases secrètes ne correspondent pas") \
                if pp2 and pp2 != pp else None
            hint.error = None
            if pp and pp.casefold() in reminder.casefold():
                hint.error = T("The hint must not contain the passphrase", "L'indice ne doit pas contenir la phrase secrète")
            next_button.disabled = not (good and pp2 == pp and reminder and not hint.error)
            if update:
                self.page.update()

        def suggest(e=None):
            phrase = " ".join(random.SystemRandom().sample(WORDS, 5))
            first.value = second.value = phrase
            first.password = second.password = False
            first.can_reveal_password = second.can_reveal_password = False
            validate()
        for entry in (first, second, hint):
            entry.on_change = lambda e: validate()
        validate(update=False)
        tip = ft.Row([ft.Icon(ft.Icons.LIGHTBULB_OUTLINE, size=18, color=TONES["new"]["fg"]),
                      ft.Container(body(T("A good passphrase is 4 or more unrelated words.",
                                          "Une bonne phrase secrète est composée d'au moins 4 mots sans rapport entre eux."),
                                        13, TONES["new"]["ink"]), expand=True),
                      btn(T("Suggest one", "En suggérer une"), suggest, kind="soft", tone="new", height=36)], spacing=10)
        controls = [first, ft.Row([ft.Container(meter, expand=True), meter_text], spacing=12), gap(0), second, gap(0),
                    hint, gap(0),
                    ft.Container(tip, bgcolor=TONES["new"]["soft"], border_radius=16,
                                 padding=ft.Padding.only(left=12, right=8, top=8, bottom=8))]
        return self.wizard_frame("passphrase", T("Choose your passphrase", "Choisissez votre phrase secrète"),
                                 T("It locks your keys. You will type it each time you approve a request.",
                                   "Elle verrouille vos clés. Vous la saisirez à chaque demande que vous approuverez."),
                                 controls, next_button, back="/wizard/name")

    def wizard_promise(self):
        m, T = self.m, self.t
        w = m.wizard
        where = {"device": T("On this device", "Sur cet appareil"), "usb_f": T("USB key F: · SANDISK", "Clé USB F: · SANDISK"),
                 "other": T("Other folder", "Autre dossier")}.get(w["where"], T("On this device", "Sur cet appareil"))
        create = btn(T("Create my authenticator", "Créer mon authentifieur"), self.on(self.forge), icon=ft.Icons.KEY,
                     disabled=not w["promised"])

        def ticked(e):
            w["promised"] = bool(e.control.value)
            create.disabled = not w["promised"]
            self.page.update()
        summary = self.group(T("Summary", "Récapitulatif"), [kv(T("Name", "Nom"), w["name"] or "Alice Martin"),
                                                             kv(T("Kept", "Conservé"), where),
                                                             kv(T("Hint", "Indice"), w["hint"] or T(HINT))])
        warn = TONES["warn"]
        warning = card(ft.Row([ft.Icon(ft.Icons.WARNING_AMBER_ROUNDED, color=warn["fg"]),
                               ft.Container(ft.Text(T("If you forget your passphrase, nobody can recover it, and the "
                                                      "recordings that rely on you may never be decrypted.",
                                                      "Si vous oubliez votre phrase secrète, personne ne pourra la "
                                                      "récupérer, et les enregistrements qui comptent sur vous ne "
                                                      "pourront peut-être jamais être déchiffrés."), size=14.5,
                                                    color=warn["ink"], weight=W600), expand=True)], spacing=12,
                              vertical_alignment=ft.CrossAxisAlignment.START), bg=warn["soft"], border=alpha(warn["fg"], 0.4))
        promise = card(ft.Row([ft.Checkbox(value=w["promised"], on_change=ticked, active_color=INK),
                               ft.Container(ft.Text(T("I have stored my passphrase somewhere safe",
                                                      "J'ai conservé ma phrase secrète en lieu sûr"), size=14.5, color=INK,
                                                    weight=W600), expand=True)], spacing=6), padding=10)
        return self.wizard_frame("promise", T("Before you continue", "Avant de continuer"),
                                 T("One last look, and one promise.", "Un dernier regard, et une promesse."),
                                 [summary, warning, promise], create, back="/wizard/passphrase")

    def forge(self):
        self.m.wizard["live"] = True
        self.go("/wizard/forging")

    def wizard_forging(self):
        """Key generation: no way back, the dial closes ward after ward."""
        m, T = self.m, self.t
        labels = [T("Preparing…", "Préparation…"), T("Generating key 1 of 3", "Génération de la clé 1 sur 3"),
                  T("Generating key 2 of 3", "Génération de la clé 2 sur 3"),
                  T("Generating key 3 of 3", "Génération de la clé 3 sur 3")]
        live = m.wizard.pop("live", False)
        holder = ft.Container()
        title = serif("", 30 if self.wide else 26, ON_SLAB, text_align=ft.TextAlign.CENTER)
        progress = ft.ProgressBar(value=0, bar_height=6, border_radius=3, color=TONES["new"]["glow"],
                                  bgcolor=alpha(ON_SLAB, 0.12), width=240)

        def show(stage):
            the_dial = dial(260 if self.wide else 220, self.wizard_wards(stage), "new", ("icon", ft.Icons.KEY))
            holder.content = the_dial
            title.value = labels[stage]
            progress.value = (stage + 0.5) / 4
            return the_dial
        the_dial = show(0 if live else 2)
        self._halo, self._halo_fast = the_dial._halo, True

        async def run(epoch):
            for stage in range(1, 4):
                await asyncio.sleep(1.3)
                if epoch != self.epoch:
                    return
                show(stage)
                self.page.update()
            await asyncio.sleep(1.3)
            if epoch == self.epoch:
                m.apply("not-published")
                m.fresh = True
                self.go("/")
        if live:
            self.page.run_task(run, self.epoch + 0)
        column = ft.Column([ft.Container(expand=True), holder, gap(18), title, progress, gap(6),
                            ft.Container(body(T("This can take a few minutes on a phone. Keep the app open.",
                                                "Cela peut prendre quelques minutes sur un téléphone. Gardez "
                                                "l'application ouverte."), 13.5, ON_SLAB_2, text_align=ft.TextAlign.CENTER),
                                         width=300),
                            ft.Container(expand=True),
                            ft.Row([ft.Icon(ft.Icons.LOCK_OUTLINE, size=14, color=ON_SLAB_2),
                                    ft.Text(T("Back is disabled while your keys are made", "Retour désactivé pendant la création des clés"),
                                            size=12, color=ON_SLAB_2)], spacing=6, alignment=ft.MainAxisAlignment.CENTER)],
                           horizontal_alignment=CENTER, spacing=10)
        return ft.Container(column, expand=True, padding=24,
                            gradient=ft.LinearGradient(begin=ft.Alignment.TOP_CENTER, end=ft.Alignment.BOTTOM_CENTER,
                                                       colors=["#1A323C", "#0D1A20"]))

    def wizard_ready(self):
        """The wizard ends in the vault itself: the two wards still open are the next steps."""
        self.m.apply("not-published")
        self.m.fresh = True
        return self.frame(self.home_pane())


def main(page: ft.Page):
    page.vault_app = VaultApp(page)
    page.vault_app.start()


if __name__ == "__main__":
    ft.run(main, view=ft.AppView.WEB_BROWSER, port=int(os.environ.get("PORT", "8601")),
           assets_dir=os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets"))
