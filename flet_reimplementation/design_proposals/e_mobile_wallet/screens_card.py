"""A card brought forward: its two sides, its actions, and the full-screen tasks that start from it."""
import asyncio

import flet as ft

from fake import t
from kit import (
    AMBER, BG, GREEN, INK, INK_MUTED, LINE, MUTED, PAPER, RED, SURFACE, SURFACE_2, TEXT, THEMES, WHITE, action_row,
    alpha, button, cap, card_back, card_size, field, gap, link, mini_card, mono, notice, panel, paper, pass_card,
    pile_strip, place_icon, place_label, qr_code, round_icon, rows_panel, short_uid, tx,
)
from shell import bar, reason, scaffold, section, title
from screens_wallet import review_pill, slip, usb_slip

FLIP_MS = 170


def next_step(app, card):
    """The single next step of a card, by priority (06 §1.2: one state, one action)."""
    session = app.S
    card_id = card["id"]
    if not card["connected"]:
        return usb_slip(app, card)
    if session.offline:
        return slip(ft.Icons.WIFI_OFF, MUTED, t("Can't reach the gateway"),
                    t("Showing what was known {time}.", time=t("2 hours ago")) + " " + t("Last known: published"),
                    t("Retry"), lambda e: app.toast(t("Can't reach the gateway")), kind="secondary")
    pending = session.pending(card_id)
    if pending:
        heading = t("1 request is waiting for this card") if len(pending) == 1 else \
            t("{n} requests are waiting for this card", n=len(pending))
        target = "/requests/" + pending[0]["id"] if len(pending) == 1 else "/requests"
        return paper(ft.Row([ft.Container(tx(heading, 17, "s", INK, height=1.2), expand=True), review_pill()],
                            spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                     card, on_click=lambda e: app.go(target), padding=ft.Padding.only(left=20, right=14, top=14,
                                                                                    bottom=14))
    if not card["published"]:
        return slip(ft.Icons.ERROR_OUTLINE, AMBER, t("This card is not published yet"),
                    t("Nobody can choose you as Key Guardian until you publish it."), t("Publish"),
                    lambda e: app.go("/card/%s/publish" % card_id))
    if not card["backup"]:
        return slip(ft.Icons.SAVE_ALT, AMBER, t("Not backed up yet"),
                    t("If this card is lost, the recordings that rely on you may never be decrypted."), t("Back up"),
                    lambda e: app.go("/card/%s/backup" % card_id))
    return ft.Container(
        ft.Row([ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINE, color=GREEN, size=24),
                ft.Column([tx(t("All good, nothing to do"), 16.5, "s", TEXT),
                           tx(t("Requests will show up here when someone needs your approval."), 14.5, "r", MUTED,
                              height=1.3)], spacing=3, tight=True, expand=True)],
               spacing=12, vertical_alignment=ft.CrossAxisAlignment.START),
        border=ft.Border.all(1, LINE), border_radius=18, padding=14)


def pile(app, current):
    """The other cards, tucked at the bottom edge: the visible way to switch card without going back."""
    others = [c for c in app.S.cards if c["id"] != current["id"]]
    if not others:
        return None
    others = list(reversed(others))
    step = 38
    controls = []
    for index, card in enumerate(others):
        inset = 16 + (len(others) - 1 - index) * 12
        strip = pile_strip(card, app.S.offline, on_click=lambda e, card_id=card["id"]: app.open_card(card_id))
        strip.left, strip.right, strip.top = inset, inset, index * step
        controls.append(strip)
    return ft.Stack(controls, height=48 + (len(others) - 1) * step, clip_behavior=ft.ClipBehavior.HARD_EDGE)


def card_screen(app, card, side="front"):
    session = app.S
    width, height = card_size(app.col_w)
    card_id = card["id"]
    arriving, session.flip_from = session.flip_from == card_id, None
    face = pass_card(card, width, height, offline=session.offline, shadow=False) if side == "front" \
        else card_back(card, width, height, offline=session.offline)
    holder = ft.Container(face, scale=ft.Scale(scale_x=0.03 if arriving else 1.0, scale_y=1.0),
                          animate_scale=ft.Animation(FLIP_MS, ft.AnimationCurve.EASE_OUT))
    other = "/card/%s%s" % (card_id, "/back" if side == "front" else "")

    async def flip(e=None):
        holder.scale = ft.Scale(scale_x=0.03, scale_y=1.0)
        holder.update()
        await asyncio.sleep(FLIP_MS / 1000)
        session.flip_from = card_id
        app.go(other)

    if arriving:
        async def land():
            await asyncio.sleep(0.04)
            holder.scale = ft.Scale(scale_x=1.0, scale_y=1.0)
            holder.update()
        app.page.run_task(land)

    flip_label = t("Flip card") if side == "front" else t("Front side")
    body = [gap(6),
            ft.Row([ft.GestureDetector(content=holder, on_tap=flip, on_horizontal_drag_end=flip,
                                       mouse_cursor=ft.MouseCursor.CLICK)], alignment=ft.MainAxisAlignment.CENTER),
            ft.Row([link(flip_label, flip, icon=ft.Icons.FLIP_CAMERA_ANDROID_OUTLINED, color=TEXT)],
                   alignment=ft.MainAxisAlignment.CENTER)]

    if side == "front":
        body += [next_step(app, card), gap(12)]
        if card["connected"]:
            backup_sub = t("Last: {date}", date=t(card["backup"])) if card["backup"] else t("Not backed up yet")
            rows = [action_row(ft.Icons.QR_CODE_2, t("Show my Guardian ID"), t("QR code, copy, share"),
                               lambda e: app.go("/card/%s/present" % card_id)),
                    action_row(ft.Icons.PASSWORD, t("Check my passphrase"),
                               t("Last check: {time}", time=t(card["checked"])),
                               lambda e: app.go("/card/%s/check" % card_id)),
                    action_row(ft.Icons.SAVE_ALT, t("Back up this card"), backup_sub,
                               lambda e: app.go("/card/%s/backup" % card_id))]
            body += [rows_panel(*rows), gap(4),
                     ft.Row([link(t("Destroy this card…"), lambda e: app.go("/card/%s/destroy" % card_id), color=RED,
                                  icon=ft.Icons.DELETE_OUTLINE)], alignment=ft.MainAxisAlignment.CENTER)]
        else:
            usable = any(c["connected"] for c in session.cards)
            body += [tx(t("Last seen {time}. 1 request was waiting then." if card["pending"] else "Last seen {time}.",
                       time=t(card["last_seen"])), 14.5, "r",
                        MUTED, height=1.35, align=ft.TextAlign.CENTER), gap(4),
                     ft.Row([link(t("Use another card"), lambda e: app.go("/" if usable else "/add"), color=TEXT,
                                  icon=ft.Icons.STYLE_OUTLINED)], alignment=ft.MainAxisAlignment.CENTER)]
    else:
        def key_row(keychain):
            return ft.Container(
                padding=ft.Padding.symmetric(horizontal=14, vertical=10),
                content=ft.Row([ft.Icon(ft.Icons.KEY, size=18, color=MUTED),
                                ft.Column([mono("RSA_OAEP " + short_uid(keychain), 12.5, TEXT, lines=1),
                                           ft.Row([ft.Icon(ft.Icons.CHECK, size=13, color=GREEN),
                                                   tx(t("private key present"), 13, "r", MUTED)], spacing=4,
                                                  tight=True)], spacing=1, tight=True, expand=True)], spacing=12))

        def info(label, *values):
            return ft.Container(padding=ft.Padding.symmetric(horizontal=14, vertical=10),
                                content=ft.Column([cap(label), *values], spacing=3, tight=True))
        if card["connected"]:
            gateway_state = t("Not published yet") if not card["published"] else \
                t("Checked {time}, keys in sync", time=t("just now"))
            if session.offline:
                gateway_state = t("Unknown, offline")
            keys = [key_row(k) for k in card["keychains"]]
            separated = []
            for index, row in enumerate(keys):
                if index:
                    separated.append(ft.Container(height=1, bgcolor=LINE, margin=ft.Margin.only(left=44)))
                separated.append(row)
            body += [section(t("KEY PAIRS"), len(keys)), panel(*separated), gap(10),
                     panel(info(t("AUTHENTICATOR ID"),
                                ft.Row([ft.Container(mono(card["uid"], 12, TEXT), expand=True),
                                        round_icon(ft.Icons.COPY, t("Copy"),
                                                   lambda e: app.toast(t("Authenticator ID copied")),
                                                   bg=SURFACE_2, size=18)], spacing=8)),
                           ft.Container(height=1, bgcolor=LINE, margin=ft.Margin.only(left=14)),
                           info(t("STORAGE"), tx(t("App private storage") if card["kind"] == "phone"
                                                 else place_label(card), 15, "m", TEXT),
                                mono(card["path"], 11.5, MUTED)),
                           ft.Container(height=1, bgcolor=LINE, margin=ft.Margin.only(left=14)),
                           info(t("GATEWAY"), mono(session.gateway_url, 11.5, TEXT),
                                tx(gateway_state, 14, "r", MUTED))),
                     gap(16)]
        else:
            body += [next_step(app, card), gap(16)]
    return scaffold(app, body, top=bar(app, back="/", center=tx(t("Wallet"), 15, "m", MUTED)), footer=pile(app, card))


# ------------------------------------------------------------------ present the ID (share)

def present(app, card):
    width, _height = card_size(app.col_w)
    start, end = THEMES[card["theme"]]
    qr = 208 if width < 340 else 228
    header = ft.Container(
        gradient=ft.LinearGradient(begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT, colors=[start, end]),
        padding=ft.Padding.symmetric(horizontal=18, vertical=14),
        content=ft.Row([ft.Column([tx(card["owner"], 19, "s", WHITE, lines=1),
                                   cap(t("Key Guardian"), alpha(WHITE, 0.85))], spacing=1, tight=True, expand=True),
                        ft.Icon(ft.Icons.SHIELD, color=WHITE, size=26)]))
    ticket = ft.Container(
        bgcolor=WHITE, border_radius=24, clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        content=ft.Column([
            header, gap(22),
            ft.Row([qr_code(card["uid"], qr)], alignment=ft.MainAxisAlignment.CENTER), gap(18),
            ft.Container(ft.Column([cap(t("GUARDIAN ID"), INK_MUTED),
                                    mono(card["uid"], 11.6 if width < 340 else 12.8, INK, selectable=True)],
                                   spacing=3, tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                         alignment=ft.Alignment.CENTER),
            gap(20)], spacing=0, tight=True, horizontal_alignment=ft.CrossAxisAlignment.STRETCH))
    body = [gap(6), ticket, gap(16),
            tx(t("Give this ID to the people who want you as their Key Guardian."), 15.5, "r", TEXT,
               align=ft.TextAlign.CENTER, height=1.35),
            gap(6),
            ft.Row([ft.Icon(ft.Icons.LIGHT_MODE_OUTLINED, size=15, color=MUTED),
                    tx(t("Brightness is raised while this pass is shown."), 13.5, "r", MUTED)], spacing=6,
                   alignment=ft.MainAxisAlignment.CENTER), gap(8)]
    bottom = [ft.Row([button(t("Copy ID"), lambda e: app.toast(t("Authenticator ID copied")), kind="secondary",
                             icon=ft.Icons.COPY, expand=1),
                      button(t("Share…"), lambda e: app.toast(t("Share sheet opened (simulated)")),
                             icon=ft.Icons.IOS_SHARE, expand=1)], spacing=10)]
    return scaffold(app, body, top=bar(app, close="/card/" + card["id"],
                                       center=tx(t("Present to a scanner"), 15, "m", MUTED)), bottom=bottom)


# ------------------------------------------------------------------ check passphrase

def hint_box(card):
    return ft.Container(
        ft.Row([ft.Icon(ft.Icons.LIGHTBULB_OUTLINE, color=AMBER, size=20),
                ft.Container(tx(t("Hint: {hint}", hint=t(card["hint"])), 15, "m", TEXT, height=1.25), expand=True)],
               spacing=10), bgcolor=SURFACE, border_radius=14, padding=ft.Padding.symmetric(horizontal=14, vertical=12))


def check(app, card, variant=None):
    card_id = card["id"]
    if variant == "ok":
        card["checked"] = "today"
        body = [gap(8), mini_card(card, app.S.offline), gap(40),
                ft.Row([ft.Container(ft.Icon(ft.Icons.CHECK, color="#04261A", size=40), width=76, height=76,
                                     border_radius=38, bgcolor=GREEN, alignment=ft.Alignment.CENTER)],
                       alignment=ft.MainAxisAlignment.CENTER),
                gap(22), tx(t("Passphrase correct"), 28, "b", TEXT, align=ft.TextAlign.CENTER), gap(8),
                tx(t("All 3 keys can be unlocked."), 16, "r", MUTED, align=ft.TextAlign.CENTER)]
        return scaffold(app, body, top=bar(app, close="/card/" + card_id),
                        bottom=[button(t("Done"), lambda e: app.go("/card/" + card_id))])
    wrong = variant == "wrong"
    entry = field(t("Passphrase"), "wrong" if wrong else "", password=True, autofocus=variant is None,
                  error=t("Wrong passphrase, please try again") if wrong else None)

    def submit(e=None):
        if app.S.passphrase_ok(entry.value):
            app.go("/card/%s/check/ok" % card_id)
        else:
            entry.error = t("Wrong passphrase, please try again")
            app.page.update()
            app.focus(entry)
    entry.on_submit = submit
    body = [gap(8), mini_card(card, app.S.offline), gap(22),
            title(t("Check your passphrase"),
                  t("Nothing is sent: the app only tries to unlock the keys of this card.")),
            gap(16), hint_box(card), gap(12), entry, gap(12)]
    return scaffold(app, body, top=bar(app, close="/card/" + card_id), bottom=[button(t("Check"), submit)],
                    keyboard=variant == "keyboard")


# ------------------------------------------------------------------ publish

def publish(app, card):
    card_id = card["id"]

    def run(e):
        card["published"] = True
        app.toast(t("Card published"))
        app.go("/card/" + card_id)
    body = [gap(8), mini_card(card, app.S.offline), gap(22),
            title(t("Publish this card?"),
                  t("Your name, your Guardian ID and your 3 public keys will be sent to the gateway:")),
            gap(10),
            ft.Container(mono(app.S.gateway_url, 12, TEXT), bgcolor=SURFACE, border_radius=12,
                         padding=ft.Padding.symmetric(horizontal=14, vertical=12)),
            gap(14),
            notice(ft.Icons.INFO_OUTLINE, t(
                "People will then be able to choose you as Key Guardian. A publication cannot be changed or "
                "withdrawn."), color=AMBER),
            gap(12),
            ft.Row([ft.Icon(ft.Icons.LOCK_OUTLINE, size=18, color=GREEN),
                    ft.Container(tx(t("Your private keys and your passphrase never leave this card."), 14.5, "r",
                                    MUTED, height=1.3), expand=True)], spacing=10,
                   vertical_alignment=ft.CrossAxisAlignment.START),
            gap(12)]
    return scaffold(app, body, top=bar(app, close="/card/" + card_id),
                    bottom=[button(t("Publish"), run, icon=ft.Icons.CLOUD_UPLOAD_OUTLINED),
                            button(t("Not now"), lambda e: app.go("/card/" + card_id), kind="quiet", height=48)])


# ------------------------------------------------------------------ back up (export)

def backup(app, card, variant=None):
    card_id = card["id"]
    filename = "authenticator_%s_20261210.zip" % card["owner"].lower().replace(" ", "_").replace("é", "e").replace(
        "è", "e")[:24]
    file_chip = ft.Container(
        ft.Row([ft.Icon(ft.Icons.FOLDER_ZIP_OUTLINED, color=TEXT, size=22),
                ft.Column([mono(filename, 12, TEXT, lines=2), tx("ZIP · 6 kB", 13, "r", MUTED)], spacing=2, tight=True,
                          expand=True)], spacing=12),
        bgcolor=SURFACE, border_radius=14, padding=ft.Padding.symmetric(horizontal=14, vertical=12))
    if variant == "done":
        card["backup"] = "10 Dec 2026"
        body = [gap(8), mini_card(card, app.S.offline), gap(40),
                ft.Row([ft.Container(ft.Icon(ft.Icons.CHECK, color="#04261A", size=40), width=76, height=76,
                                     border_radius=38, bgcolor=GREEN, alignment=ft.Alignment.CENTER)],
                       alignment=ft.MainAxisAlignment.CENTER),
                gap(22), tx(t("Backup saved"), 28, "b", TEXT, align=ft.TextAlign.CENTER), gap(18), file_chip]
        return scaffold(app, body, top=bar(app, close="/card/" + card_id),
                        bottom=[button(t("Done"), lambda e: app.go("/card/" + card_id))])
    body = [gap(8), mini_card(card, app.S.offline), gap(22),
            title(t("Back up this card?"), t(
                "The backup contains your keys (protected by your passphrase) and your gateway secret, which gives "
                "access to your requests. Keep it somewhere safe, for example on a USB key stored apart.")),
            gap(16), file_chip, gap(10),
            tx(t("Last backup: {date}", date=t(card["backup"]) if card["backup"] else t("Never")), 14, "r", MUTED), gap(12)]
    return scaffold(app, body, top=bar(app, close="/card/" + card_id),
                    bottom=[button(t("Save backup…"), lambda e: app.go("/card/%s/backup/done" % card_id),
                                   icon=ft.Icons.IOS_SHARE),
                            reason(t("Opens the system's save and share sheet."))])


# ------------------------------------------------------------------ danger zone (destroy)

def destroy(app, card, variant=None):
    card_id = card["id"]
    owner = card["owner"]
    armed = variant == "armed"
    cta = button(t("Destroy"), None, kind="danger", icon=ft.Icons.DELETE_FOREVER_OUTLINED, disabled=not armed)
    why = reason(t("Type the name exactly to enable the button"))
    why.visible = not armed

    def run(e):
        app.S.destroy(card_id)
        app.toast(t("Card destroyed"))
        app.go("/")
    cta.on_click = run

    def changed(e):
        cta.disabled = why.visible = e.control.value != owner
        app.page.update()
    entry = field(t("Type {owner} to confirm", owner=owner), owner if armed else "", on_change=changed)
    entry.focused_border_color = RED

    def bullet(text):
        return ft.Row([ft.Icon(ft.Icons.CLOSE, size=18, color=RED),
                       ft.Container(tx(text, 15, "r", TEXT, height=1.33), expand=True)], spacing=10,
                      vertical_alignment=ft.CrossAxisAlignment.START)
    warnings = [bullet(t("Its keys will be erased from this phone. Without a backup, the recordings that rely on you "
                         "can never be decrypted."))]
    if card["published"]:
        warnings += [gap(10), bullet(t("This card is published: people who chose you as Key Guardian will no longer "
                                       "get your approval."))]
    if card["backup"]:
        backup_line = ft.Row([ft.Icon(ft.Icons.CHECK_CIRCLE, size=18, color=GREEN),
                              tx(t("Last backup: {date}", date=t(card["backup"])), 14.5, "m", TEXT)], spacing=8)
    else:
        backup_line = ft.Row([button(t("Back up first"), lambda e: app.go("/card/%s/backup" % card_id),
                                     kind="secondary", height=48, icon=ft.Icons.SAVE_ALT, size=15)])
    body = [gap(8),
            ft.Container(mini_card(card, app.S.offline), opacity=0.55), gap(20),
            cap(t("Danger zone"), RED, 12.5), gap(4),
            title(t("Destroy this card?"), color=TEXT), gap(14),
            ft.Container(ft.Column(warnings, spacing=0, tight=True), bgcolor=alpha(RED, 0.08), border_radius=16,
                         border=ft.Border.all(1, alpha(RED, 0.45)), padding=14),
            gap(14), backup_line, gap(16), entry, gap(12)]
    return scaffold(app, body, top=bar(app, close="/card/" + card_id),
                    bottom=[why, cta, button(t("Keep my card"), lambda e: app.go("/card/" + card_id),
                                             kind="secondary")])
