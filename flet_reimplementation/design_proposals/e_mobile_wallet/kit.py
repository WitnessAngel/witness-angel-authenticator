"""Visual kit of the "Wallet pass" prototype: palette, type, pass cards, paper tickets, buttons, rows, fields."""
import hashlib

import flet as ft
import flet.canvas as cv

from fake import t, GATEWAY_HOST

# ------------------------------------------------------------------ palette (dark wallet, coloured passes)

BG = "#050608"          # the wallet: near black, so that cards carry the colour
SURFACE = "#14161B"     # grouped panels
SURFACE_2 = "#1E2129"   # raised controls
LINE = "#2C303B"
TEXT = "#F5F6F8"        # 18.6:1 on BG
MUTED = "#A9AEBB"       # 8.9:1 on BG
FAINT = "#868C9B"       # 5.9:1 on BG (labels only)
PAPER = "#F4F0E6"       # request tickets are paper, cards are plastic
PAPER_DIM = "#D9D4C6"
INK = "#15171C"
INK_MUTED = "#575B67"   # 6.1:1 on PAPER
GREEN = "#3DDC97"
GREEN_INK = "#0B6B45"   # on paper
AMBER = "#FFC44D"
RED = "#FF7B7B"         # text on dark, 7.3:1
RED_FILL = "#D7343A"    # white text on it: 4.9:1
RED_INK = "#B3262C"     # on paper
WHITE = "#FFFFFF"

# Card colours: (gradient start, gradient end). White text keeps 4.5:1 on the lighter end.
THEMES = {
    "blue": ("#2459E8", "#15279C"),
    "teal": ("#0B8476", "#0A4E66"),
    "plum": ("#A8327A", "#4E1B6C"),
    "amber": ("#C2571A", "#882C14"),
    "blank": ("#3A3F4C", "#1F222B"),
}

FONTS = {
    "Barlow": "fonts/Barlow-Regular.ttf", "Barlow Medium": "fonts/Barlow-Medium.ttf",
    "Barlow SemiBold": "fonts/Barlow-SemiBold.ttf", "Barlow Bold": "fonts/Barlow-Bold.ttf",
    "Barlow SC Medium": "fonts/BarlowSemiCondensed-Medium.ttf",
    "Barlow SC SemiBold": "fonts/BarlowSemiCondensed-SemiBold.ttf",
    "Plex Mono": "fonts/IBMPlexMono-Medium.ttf",
}
F = {"r": "Barlow", "m": "Barlow Medium", "s": "Barlow SemiBold", "b": "Barlow Bold", "cm": "Barlow SC Medium",
     "c": "Barlow SC SemiBold", "mono": "Plex Mono"}

CARD_RATIO = 1.62   # close to a bank card (1.586)
STRIP = 64          # visible height of a card tucked behind another one
RADIUS = 22
MIN_TOUCH = 48


def alpha(color, opacity):
    return ft.Colors.with_opacity(opacity, color)


# ------------------------------------------------------------------ text

def tx(value, size=16, w="r", color=TEXT, lines=None, align=None, spacing=None, height=None, **kwargs):
    style = None
    if spacing is not None or height is not None:
        style = ft.TextStyle(letter_spacing=spacing, height=height)
    return ft.Text(value, size=size, font_family=F[w], color=color, max_lines=lines,
                   overflow=ft.TextOverflow.ELLIPSIS if lines else None, text_align=align, style=style, **kwargs)


def cap(value, color=FAINT, size=11.5, **kwargs):
    """Small capital label, as printed on passes."""
    return tx(value.upper(), size, "c", color, spacing=0.9, **kwargs)


def mono(value, size=13, color=TEXT, **kwargs):
    return tx(value, size, "mono", color, **kwargs)


def gap(height=12):
    return ft.Container(height=height)


# ------------------------------------------------------------------ buttons and rows

_BUTTONS = {  # kind: (background, text, border)
    "primary": (TEXT, "#0A0B0E", None),
    "secondary": (SURFACE_2, TEXT, None),
    "outline": ("transparent", TEXT, LINE),
    "danger": (RED_FILL, WHITE, None),
    "danger-outline": ("transparent", RED, "#6E2A2E"),
    "approve": (GREEN, "#04261A", None),
    "ink": (INK, PAPER, None),
    "quiet": ("transparent", MUTED, None),
}


def button(label, on_click=None, kind="primary", icon=None, disabled=False, height=54, expand=None, size=16.5):
    """A real Material button (focusable, labelled), styled as a pill. Height >= 48 for touch."""
    bg, fg, border = _BUTTONS[kind]
    style = ft.ButtonStyle(
        bgcolor={ft.ControlState.DISABLED: "#22252D", ft.ControlState.DEFAULT: bg},
        color={ft.ControlState.DISABLED: "#7A7F8D", ft.ControlState.DEFAULT: fg},
        icon_color={ft.ControlState.DISABLED: "#7A7F8D", ft.ControlState.DEFAULT: fg},
        shape=ft.RoundedRectangleBorder(radius=height / 2), elevation=0,
        side=ft.BorderSide(1.5, border) if border and not disabled else None,
        padding=ft.Padding.symmetric(horizontal=18),
        text_style=ft.TextStyle(size=size, font_family=F["s"]))
    return ft.FilledButton(label, icon=icon, style=style, on_click=on_click, disabled=disabled, height=height,
                           expand=expand)


def round_icon(icon, tooltip, on_click=None, bg=SURFACE_2, color=TEXT, size=22):
    return ft.IconButton(icon=icon, icon_color=color, icon_size=size, bgcolor=bg, width=MIN_TOUCH, height=MIN_TOUCH,
                         tooltip=tooltip, on_click=on_click)


def link(label, on_click=None, color=MUTED, icon=None, size=15):
    """Text button with a 48 px touch height."""
    style = ft.ButtonStyle(color=color, icon_color=color, text_style=ft.TextStyle(size=size, font_family=F["m"]),
                           padding=ft.Padding.symmetric(horizontal=12))
    return ft.TextButton(label, icon=icon, style=style, on_click=on_click, height=MIN_TOUCH)


def panel(*controls, padding=0, bg=SURFACE, radius=18, **kwargs):
    return ft.Container(bgcolor=bg, border_radius=radius, padding=padding, clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                        content=ft.Column(list(controls), spacing=0, tight=True,
                                          horizontal_alignment=ft.CrossAxisAlignment.STRETCH), **kwargs)


def hairline(indent=62):
    return ft.Container(height=1, bgcolor=LINE, margin=ft.Margin.only(left=indent))


def action_row(icon, title, sub=None, on_click=None, color=TEXT, trailing=None, icon_color=None, chevron=True,
               badge=None):
    """Full-width row, at least 62 px tall: icon bubble, title (+ badge), optional second line, chevron."""
    texts = [tx(title, 16.5, "m", color, lines=2)]
    if badge is not None:  # Next to the title, wrapping under it if needed: the second line keeps its full width
        texts = [ft.Row([texts[0], badge], spacing=8, wrap=True, run_spacing=4)]
    if sub:
        texts.append(tx(sub, 13.5, "r", MUTED, lines=2))
    end = [trailing] if trailing is not None else []
    if chevron:
        end.append(ft.Icon(ft.Icons.CHEVRON_RIGHT, color=FAINT, size=22))
    return ft.Container(
        padding=ft.Padding.symmetric(horizontal=14, vertical=11), on_click=on_click, ink=on_click is not None,
        content=ft.Row([
            ft.Container(ft.Icon(icon, color=icon_color or color, size=20), width=36, height=36, border_radius=18,
                         bgcolor=alpha(icon_color or color, 0.12), alignment=ft.Alignment.CENTER),
            ft.Column(texts, spacing=1, tight=True, expand=True), *end],
            spacing=12, vertical_alignment=ft.CrossAxisAlignment.CENTER),
        height=None)


def rows_panel(*rows):
    controls = []
    for index, row in enumerate(rows):
        if index:
            controls.append(hairline())
        controls.append(row)
    return panel(*controls)


def segmented(options, selected, on_select):
    """Two or three equal segments, 44 px tall inside a 48 px pill. options: [(value, label)]."""
    def segment(value, label):
        active = value == selected
        return ft.Container(
            tx(label, 15, "s" if active else "m", "#0A0B0E" if active else MUTED, lines=1), expand=True, height=40,
            alignment=ft.Alignment.CENTER, border_radius=20, bgcolor=TEXT if active else None,
            on_click=lambda e, value=value: on_select(value))
    return ft.Container(ft.Row([segment(v, label) for v, label in options], spacing=4), bgcolor=SURFACE,
                        border_radius=24, padding=4)


def field(label, value="", password=False, error=None, helper=None, on_change=None, on_submit=None, autofocus=False,
          mono_text=False, **kwargs):
    return ft.TextField(
        label=label, value=value, password=password, can_reveal_password=password, autofocus=autofocus,
        text_size=17, text_style=ft.TextStyle(font_family=F["mono" if mono_text else "m"], color=TEXT),
        label_style=ft.TextStyle(font_family=F["r"], color=MUTED), filled=True, fill_color=SURFACE,
        border_radius=14, border_color=LINE, focused_border_color=TEXT, focused_border_width=1.5, cursor_color=TEXT,
        content_padding=ft.Padding.symmetric(horizontal=16, vertical=18),
        error=error, error_style=ft.TextStyle(font_family=F["m"], color=RED, size=13.5), error_max_lines=3,
        helper=helper, helper_style=ft.TextStyle(font_family=F["r"], color=MUTED, size=13.5), helper_max_lines=2,
        on_change=on_change, on_submit=on_submit, **kwargs)


def notice(icon, text, color=AMBER, title=None):
    texts = ([tx(title, 15.5, "s", TEXT)] if title else []) + [tx(text, 14.5, "r", TEXT if not title else MUTED,
                                                                 height=1.3)]
    return ft.Container(
        bgcolor=alpha(color, 0.10), border=ft.Border.all(1, alpha(color, 0.45)), border_radius=16, padding=14,
        content=ft.Row([ft.Icon(icon, color=color, size=22), ft.Column(texts, spacing=3, tight=True, expand=True)],
                       spacing=12, vertical_alignment=ft.CrossAxisAlignment.START))


def dashed_line(color=INK_MUTED, opacity=0.5):
    paint = ft.Paint(color=alpha(color, opacity), stroke_width=1.5, stroke_dash_pattern=[5, 5],
                     style=ft.PaintingStyle.STROKE)
    return ft.Container(cv.Canvas([cv.Line(0, 1, 2000, 1, paint=paint)], height=2), height=2,
                        clip_behavior=ft.ClipBehavior.HARD_EDGE)


def dashed_box(width, height, radius=RADIUS, color=FAINT, stroke=1.5):
    paint = ft.Paint(color=color, stroke_width=stroke, stroke_dash_pattern=[7, 6], style=ft.PaintingStyle.STROKE)
    return cv.Canvas([cv.Rect(1, 1, width - 2, height - 2, border_radius=radius, paint=paint)], width=width,
                     height=height)


# ------------------------------------------------------------------ pass cards

def card_size(column_width):
    width = column_width - 32
    return width, round(width / CARD_RATIO)


def uid_tail(uid):
    """Like a card number: the last 12 hex digits of the keystore uid, in groups of 4."""
    if not uid:
        return "••••  ••••  ••••  ••••"
    tail = uid.replace("-", "")[-12:]
    return "••••  %s  %s  %s" % (tail[0:4], tail[4:8], tail[8:12])


def short_uid(uid):
    return "…" + uid.replace("-", "")[-12:]


def place_label(card):
    label = t(card["place"])
    return "%s · %s" % (label, card["device"]) if card.get("device") else label


def place_icon(card):
    return {"phone": ft.Icons.SMARTPHONE, "usb": ft.Icons.USB, "folder": ft.Icons.FOLDER_OUTLINED}[card["kind"]]


def card_status(card, offline=False):
    """(icon, text, colour): never colour alone."""
    if card.get("blank"):
        return ft.Icons.EDIT_OUTLINED, t("Being created"), WHITE
    if not card["connected"]:
        return ft.Icons.USB_OFF, t("Not connected"), MUTED
    if offline:
        return ft.Icons.WIFI_OFF, t("Offline"), WHITE
    if card["published"]:
        return ft.Icons.CHECK_CIRCLE, t("Published"), GREEN
    return ft.Icons.ERROR_OUTLINE, t("Not published"), AMBER


def status_chip(card, offline=False, ghost=False):
    icon, text, color = card_status(card, offline)
    return ft.Container(
        ft.Row([ft.Icon(icon, size=14, color=color), tx(text, 12.5, "s", MUTED if ghost else WHITE)], spacing=5,
               tight=True),
        bgcolor=alpha("#000000", 0.0 if ghost else 0.30), border_radius=11, height=22,
        border=ft.Border.all(1, LINE) if ghost else None, padding=ft.Padding.symmetric(horizontal=8))


def count_badge(count, size=26, ring=BG):
    return ft.Container(tx(str(count), 13.5, "b", WHITE), width=size, height=size, border_radius=size / 2,
                        bgcolor=RED_FILL, alignment=ft.Alignment.CENTER, border=ft.Border.all(2, ring),
                        tooltip=t("{n} requests", n=count) if count != 1 else t("1 request"))


def _card_header(card, offline, ghost):
    """The top 64 px of a card: what stays visible when the card is tucked in the stack."""
    fg = MUTED if ghost else WHITE
    owner = card["owner"] or t("Your name")
    return ft.Column([
        tx(owner, 18, "s", alpha(fg, 0.55) if not card["owner"] else fg, lines=1),
        ft.Row([ft.Icon(place_icon(card), size=14, color=alpha(fg, 0.85)),
                ft.Container(cap(place_label(card), alpha(fg, 0.85), lines=1), expand=True),
                status_chip(card, offline, ghost)], spacing=5, vertical_alignment=ft.CrossAxisAlignment.CENTER),
    ], spacing=3, tight=True)


def _gradient(theme):
    start, end = THEMES[theme]
    return ft.LinearGradient(begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT, colors=[start, end])


def _art(width):
    """Abstract card art: two soft discs, clipped by the card."""
    return [
        ft.Container(width=width * 0.9, height=width * 0.9, border_radius=width, bgcolor=alpha(WHITE, 0.07),
                     right=-width * 0.32, top=-width * 0.50),
        ft.Container(width=width * 0.62, height=width * 0.62, border_radius=width, bgcolor=alpha("#000000", 0.10),
                     left=-width * 0.22, bottom=-width * 0.40),
    ]


def pass_card(card, width, height, offline=False, on_click=None, badge=True, shadow=True):
    """Front of a card. A card that is not connected is drawn as a dashed, colourless "ghost"."""
    ghost = not card["connected"]
    fg = MUTED if ghost else WHITE
    label_color = alpha(fg, 0.72)
    if ghost:
        footer_label, footer_value = t("LAST SEEN"), t(card["last_seen"] or "never")
    elif card.get("blank"):
        footer_label, footer_value = t("PASSPHRASE"), t("set") if card.get("passphrase_set") else t("not set")
    else:
        footer_label, footer_value = t("PASSPHRASE CHECKED"), t(card["checked"])
    footer = ft.Row([
        ft.Column([cap(footer_label, label_color, 10.5), tx(footer_value, 15, "m", fg, lines=1)], spacing=0, tight=True),
        ft.Column([cap(t("KEYS"), label_color, 10.5),
                   tx("–" if card.get("blank") and not card.get("uid") else str(card["keys"]), 15, "m", fg)],
                  spacing=0, tight=True),
        ft.Container(expand=True),
        ft.Row([ft.Icon(ft.Icons.SHIELD, size=13, color=alpha(fg, 0.9)),
                tx("WITNESS ANGEL", 10.5, "c", alpha(fg, 0.9), spacing=1.3)], spacing=4, tight=True),
    ], spacing=18, vertical_alignment=ft.CrossAxisAlignment.END)
    body = ft.Container(
        padding=ft.Padding.only(left=16, right=16, top=10, bottom=14),
        content=ft.Column([
            _card_header(card, offline, ghost),
            ft.Container(expand=True),
            cap(t("GUARDIAN ID"), label_color, 10.5),
            mono(uid_tail(card.get("uid")), 17.5, fg),
            gap(10),
            footer], spacing=0))
    if ghost:
        face = ft.Container(width=width, height=height, border_radius=RADIUS, bgcolor="#0B0C10", on_click=on_click,
                            content=ft.Stack([dashed_box(width, height), body]))
    else:
        face = ft.Container(
            width=width, height=height, border_radius=RADIUS, gradient=_gradient(card["theme"]), on_click=on_click,
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS, content=ft.Stack([*_art(width), body]),
            shadow=ft.BoxShadow(blur_radius=18, color=alpha("#000000", 0.55), offset=ft.Offset(0, -3))
            if shadow else None)
    layers = [face]
    if badge and card.get("pending") and card["connected"] and not offline:
        layers.append(ft.Container(count_badge(card["pending"]), right=-5, top=-9))
    return ft.Stack(layers, width=width, height=height, clip_behavior=ft.ClipBehavior.NONE)


def card_back(card, width, height, offline=False, on_click=None):
    """Back of a card: magnetic stripe, the passphrase hint on the signature strip, the full ID, the gateway."""
    if not card["connected"]:
        gateway = t("Not connected")
    elif offline:
        gateway = t("Unknown, offline")
    else:
        gateway = t("Published, in sync") if card["published"] else t("Not published yet")
    gateway_icon, _text, gateway_color = card_status(card, offline)
    start, end = THEMES[card["theme"]]
    body = ft.Column([
        gap(16),
        ft.Container(height=34, bgcolor="#07080A"),
        gap(12),
        ft.Container(padding=ft.Padding.symmetric(horizontal=16), content=ft.Row([
            ft.Container(tx(t("Hint: {hint}", hint=t(card["hint"])), 13.5, "m", INK, lines=2, italic=True),
                         bgcolor=PAPER, border_radius=4, padding=ft.Padding.symmetric(horizontal=10, vertical=6), expand=True,
                         alignment=ft.Alignment.CENTER_LEFT),
            ft.Container(tx(t("3 KEYS"), 12, "c", WHITE, spacing=0.8), height=32, border_radius=4,
                         padding=ft.Padding.symmetric(horizontal=10), alignment=ft.Alignment.CENTER,
                         border=ft.Border.all(1, alpha(WHITE, 0.5)))], spacing=8)),
        ft.Container(expand=True),
        ft.Container(padding=ft.Padding.only(left=16, right=16, bottom=14), content=ft.Column([
            cap(t("AUTHENTICATOR ID"), alpha(WHITE, 0.72), 10.5),
            mono(card["uid"], 11.8 if width < 340 else 12.8, WHITE, lines=1, selectable=True),
            gap(8),
            ft.Row([
                ft.Column([cap(t("GATEWAY"), alpha(WHITE, 0.72), 10.5),
                           ft.Row([ft.Icon(gateway_icon, size=14, color=gateway_color),
                                   tx(gateway, 14, "m", WHITE, lines=1)], spacing=5, tight=True)],
                          spacing=1, tight=True, expand=True),
                ft.Column([cap(t("CREATED"), alpha(WHITE, 0.72), 10.5), tx(t(card["created"]), 14, "m", WHITE)],
                          spacing=1, tight=True, horizontal_alignment=ft.CrossAxisAlignment.END)],
                vertical_alignment=ft.CrossAxisAlignment.END)], spacing=0, tight=True)),
    ], spacing=0)
    return ft.Container(
        width=width, height=height, border_radius=RADIUS, on_click=on_click, clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        gradient=ft.LinearGradient(begin=ft.Alignment.TOP_RIGHT, end=ft.Alignment.BOTTOM_LEFT, colors=[end, "#101219"]),
        border=ft.Border.all(1, alpha(start, 0.9)), content=body)


def mini_card(card, offline=False, on_click=None, radius=18):
    """The header strip of a card, alone: says "this is about that card" on task screens."""
    ghost = not card["connected"]
    content = ft.Container(_card_header(card, offline, ghost), padding=ft.Padding.only(left=16, right=16, top=9))
    if ghost:
        return ft.Container(content, height=STRIP, border_radius=radius, bgcolor="#0B0C10", on_click=on_click,
                            border=ft.Border.all(1.2, LINE))
    return ft.Container(content, height=STRIP, border_radius=radius, gradient=_gradient(card["theme"]),
                        on_click=on_click, clip_behavior=ft.ClipBehavior.ANTI_ALIAS)


def card_tag(card, on_paper=True):
    """A tiny card swatch and its owner: names the card a request is addressed to."""
    fg = INK if on_paper else TEXT
    if card is None:
        return tx("?", 13.5, "m", fg)
    swatch = ft.Container(width=20, height=13, border_radius=3.5, gradient=_gradient(card["theme"]))
    return ft.Row([swatch, tx(card["owner"], 13.5, "s", fg, lines=1)], spacing=7, tight=True,
                  vertical_alignment=ft.CrossAxisAlignment.CENTER)


def pile_strip(card, offline=False, on_click=None):
    """A card seen from its top edge, at the bottom of a card screen: tap to bring that card forward."""
    ghost = not card["connected"]
    fg = MUTED if ghost else WHITE
    icon, _text, color = card_status(card, offline)
    end = [ft.Icon(icon, size=15, color=color)]
    if card.get("pending") and not ghost and not offline:
        end = [count_badge(card["pending"], 22, ring=alpha(WHITE, 0.0))]
    row = ft.Row([ft.Icon(place_icon(card), size=15, color=alpha(fg, 0.9)),
                  ft.Container(tx(card["owner"], 15, "s", fg, lines=1), expand=True), *end],
                 spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER)
    radius = ft.BorderRadius.only(top_left=16, top_right=16)
    if ghost:
        return ft.Container(row, height=MIN_TOUCH, padding=ft.Padding.only(left=16, right=14, bottom=4),
                            border_radius=radius, bgcolor="#0B0C10", border=ft.Border.all(1.2, LINE),
                            on_click=on_click)
    return ft.Container(row, height=MIN_TOUCH, padding=ft.Padding.only(left=16, right=14, bottom=4),
                        border_radius=radius, gradient=_gradient(card["theme"]), on_click=on_click,
                        shadow=ft.BoxShadow(blur_radius=12, color=alpha("#000000", 0.6), offset=ft.Offset(0, -2)))


# ------------------------------------------------------------------ paper tickets (requests)

def stamp(text, color):
    return ft.Container(tx(text, 14, "b", color, spacing=2), border=ft.Border.all(2.5, color), border_radius=7,
                        padding=ft.Padding.symmetric(horizontal=9, vertical=2), rotate=ft.Rotate(-0.14),
                        opacity=0.92)


def status_stamp(status):
    if status == "ACCEPTED":
        return stamp(t("APPROVED"), GREEN_INK)
    if status == "REJECTED":
        return stamp(t("REJECTED"), RED_INK)
    return None


def paper(content, card=None, on_click=None, dim=False, radius=18, padding=None):
    """A paper slip with the colour of its card on the left edge."""
    edge = THEMES[card["theme"]][0] if card else INK_MUTED
    padding = padding or ft.Padding.only(left=20, right=14, top=12, bottom=12)
    return ft.Container(
        bgcolor=PAPER_DIM if dim else PAPER, border_radius=radius, clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        on_click=on_click, ink=on_click is not None,
        content=ft.Stack([ft.Container(content, padding=padding),
                          ft.Container(width=7, left=0, top=0, bottom=0, bgcolor=edge)]))


def qr_code(uid, size=220):
    """A fake but plausible QR code (finder patterns + modules derived from the uid). Not scannable."""
    modules = 29
    cell = size / modules
    bits = b""
    seed = uid.encode()
    while len(bits) < modules * modules:
        seed = hashlib.sha256(seed).digest()
        bits += seed
    dark = ft.Paint(color=INK)
    shapes = []

    def in_finder(row, col):
        return (row < 8 and col < 8) or (row < 8 and col >= modules - 8) or (row >= modules - 8 and col < 8)

    for row in range(modules):
        for col in range(modules):
            if not in_finder(row, col) and bits[row * modules + col] % 2:
                shapes.append(cv.Rect(col * cell, row * cell, cell + 0.4, cell + 0.4, paint=dark))
    for row, col in ((0, 0), (0, modules - 7), (modules - 7, 0)):
        x, y = col * cell, row * cell
        shapes.append(cv.Rect(x, y, 7 * cell, 7 * cell, border_radius=cell, paint=dark))
        shapes.append(cv.Rect(x + cell, y + cell, 5 * cell, 5 * cell, border_radius=cell * 0.6,
                              paint=ft.Paint(color=WHITE)))
        shapes.append(cv.Rect(x + 2 * cell, y + 2 * cell, 3 * cell, 3 * cell, border_radius=cell * 0.5, paint=dark))
    return cv.Canvas(shapes, width=size, height=size)


def fake_keyboard():
    """A drawn keyboard, only to prove in screenshots that the layout holds when the real one is open."""
    def key(label, flex=1, dark=False):
        return ft.Container(tx(label, 17, "r", TEXT), expand=flex, height=42, border_radius=6,
                            bgcolor="#3A3C43" if dark else "#5A5D66", alignment=ft.Alignment.CENTER)
    rows = ["qwertyuiop", "asdfghjkl", "zxcvbnm"]
    return ft.Container(
        bgcolor="#24262C", padding=ft.Padding.only(left=4, right=4, top=8, bottom=22),
        content=ft.Column([
            ft.Row([key(c) for c in rows[0]], spacing=5),
            ft.Container(ft.Row([key(c) for c in rows[1]], spacing=5), padding=ft.Padding.symmetric(horizontal=18)),
            ft.Row([key("⇧", 3, True), *[key(c, 2) for c in rows[2]], key("⌫", 3, True)], spacing=5),
            ft.Row([key("123", 2, True), key("space", 6), key("return", 3, True)], spacing=5),
            ft.Container(tx("simulated keyboard (layout proof)", 11, "r", FAINT), alignment=ft.Alignment.CENTER),
        ], spacing=9, tight=True))


__all__ = [name for name in dir() if not name.startswith("_")] + ["GATEWAY_HOST"]
