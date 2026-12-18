"""Look and small stateless widgets of the "One thumb" prototype: palette, type, pills, sheets parts,
and the simulated phone chrome (status bar, home indicator, soft keyboard)."""
import hashlib

import flet as ft

# ---------------------------------------------------------------- palette (daylight theme, high contrast)
INK = "#0A1020"        # Text, island, dock
INK_SOFT = "#1C2540"
PAPER = "#EDEFF4"      # App background
CARD = "#FFFFFF"
LINE = "#CBD1DD"
TEXT_2 = "#465066"     # Secondary text: 7:1 on PAPER
ACCENT = "#1D4ED8"     # The one action colour: white text at 6.7:1
ACCENT_SOFT = "#DCE6FF"
OK = "#0A6B43"
OK_SOFT = "#D3F2E2"
OK_LAMP = "#3BE3A4"
WARN = "#FFB020"
WARN_SOFT = "#FFEFC7"
WARN_INK = "#6B4100"
BAD = "#C2181B"
BAD_SOFT = "#FCE1E1"
MUTE = "#4A5468"
MUTE_SOFT = "#DFE3EA"
WHITE = "#FFFFFF"
BACKDROP = "#05070C"   # Around the phone column on wide windows

TINTS = {  # Pass gradients, one per authenticator
    "blue": ["#2257E7", "#0B2A8A"],
    "teal": ["#0F8A7E", "#064A46"],
    "violet": ["#6A55D8", "#33267F"],
    "off": ["#7A8294", "#4B5263"],
}
TONES = {  # tone -> (soft background, strong foreground)
    "ok": (OK_SOFT, OK), "warn": (WARN_SOFT, WARN_INK), "bad": (BAD_SOFT, BAD), "mute": (MUTE_SOFT, MUTE),
    "accent": (ACCENT_SOFT, ACCENT),
}
ISLAND = {  # tone -> (background, text, lamp background, lamp icon)
    "ok": (INK, WHITE, OK_LAMP, INK),
    "warn": (WARN, INK, INK, WARN),
    "bad": (BAD, WHITE, WHITE, BAD),
    "mute": (MUTE, WHITE, "#C9CFDA", INK),
    "busy": (INK, WHITE, None, WHITE),
    "info": (INK, WHITE, ACCENT, WHITE),
}

# ---------------------------------------------------------------- type: Barlow (OFL), one family name per weight
R, M, S, B, X = "Barlow", "Barlow Medium", "Barlow SemiBold", "Barlow Bold", "Barlow ExtraBold"
FONTS = {R: "fonts/Barlow-Regular.ttf", M: "fonts/Barlow-Medium.ttf", S: "fonts/Barlow-SemiBold.ttf",
         B: "fonts/Barlow-Bold.ttf", X: "fonts/Barlow-ExtraBold.ttf"}

STRETCH = ft.CrossAxisAlignment.STRETCH
CENTER = ft.CrossAxisAlignment.CENTER
START = ft.CrossAxisAlignment.START
ELLIPSIS = ft.TextOverflow.ELLIPSIS
MID = ft.Alignment.CENTER

SB_H = 40    # Simulated OS status bar (top safe area)
HI_H = 24    # Simulated home indicator (bottom safe area)
TOUCH = 56   # Height of thumb-bar buttons (minimum target everywhere else: 48)


def alpha(color, opacity):
    return ft.Colors.with_opacity(opacity, color)


def T(value, size=15, font=M, color=INK, lh=None, spacing=None, **kw):
    if lh or spacing is not None:
        kw["style"] = ft.TextStyle(height=lh, letter_spacing=spacing)
    return ft.Text(value, size=size, font_family=font, color=color, **kw)


def gap(h=None, w=None):
    return ft.Container(height=h, width=w)


def grow():
    return ft.Container(expand=True)


def fill(control):
    """A Stack layer covering the whole phone."""
    return ft.Container(content=control, left=0, top=0, right=0, bottom=0)


# ---------------------------------------------------------------- buttons

BUTTONS = {  # kind -> (background, foreground, border colour)
    "primary": (ACCENT, WHITE, None),
    "ink": (INK, WHITE, None),
    "calm": (CARD, INK, INK),
    "outline": (CARD, INK, LINE),
    "tonal": (ACCENT_SOFT, ACCENT, None),
    "danger": (BAD, WHITE, None),
    "danger_outline": (CARD, BAD, BAD),
}


def pill(label, on_click=None, kind="primary", icon=None, trailing=None, disabled=False, expand=False, height=TOUCH,
         size=17, tooltip=None):
    """The thumb button: a full pill, at least 56 dp high."""
    bg, fg, border = BUTTONS[kind]
    items = []
    if icon:
        items.append(ft.Icon(icon, size=21, color=fg))
    items.append(T(label, size, B, fg, max_lines=1, overflow=ELLIPSIS, no_wrap=True, expand=True, expand_loose=True))
    if trailing:
        items.append(ft.Icon(trailing, size=21, color=fg))
    return ft.Container(
        height=height, expand=expand, border_radius=height / 2, bgcolor=bg, tooltip=tooltip,
        border=ft.Border.all(1.5, border) if border else None, padding=ft.Padding.symmetric(horizontal=18),
        alignment=MID, opacity=0.4 if disabled else 1, on_click=None if disabled else on_click, ink=not disabled,
        content=ft.Row(items, alignment=ft.MainAxisAlignment.CENTER, vertical_alignment=CENTER, spacing=8))


def round_button(icon, on_click=None, tooltip=None, kind="outline", size=TOUCH, icon_size=24):
    bg, fg, border = BUTTONS[kind]
    return ft.Container(width=size, height=size, border_radius=size / 2, bgcolor=bg, tooltip=tooltip,
                        border=ft.Border.all(1.5, border) if border else None, alignment=MID, on_click=on_click,
                        ink=True, content=ft.Icon(icon, size=icon_size, color=fg))


def link(label, on_click=None, color=ACCENT, icon=None, size=15.5):
    """A text action with a 48 dp target."""
    items = ([ft.Icon(icon, size=19, color=color)] if icon else []) + [T(label, size, B, color)]
    return ft.Container(height=48, padding=ft.Padding.symmetric(horizontal=12), border_radius=24, alignment=MID,
                        on_click=on_click, ink=True,
                        content=ft.Row(items, tight=True, spacing=6, vertical_alignment=CENTER,
                                       alignment=ft.MainAxisAlignment.CENTER))


# ---------------------------------------------------------------- small parts

def chip(label, icon=None, tone="mute", size=13):
    bg, fg = TONES[tone]
    items = ([ft.Icon(icon, size=size + 2, color=fg)] if icon else []) + [T(label, size, B, fg)]
    return ft.Container(bgcolor=bg, border_radius=20, padding=ft.Padding.symmetric(horizontal=10, vertical=4),
                        content=ft.Row(items, tight=True, spacing=5, vertical_alignment=CENTER))


def icon_tile(icon, tone="accent", size=46, icon_size=23):
    bg, fg = TONES[tone]
    return ft.Container(width=size, height=size, border_radius=size * 0.32, bgcolor=bg, alignment=MID,
                        content=ft.Icon(icon, size=icon_size, color=fg))


def eyebrow(label, tone="mute"):
    fg = TONES[tone][1]
    return ft.Row([ft.Container(width=8, height=8, border_radius=4, bgcolor=fg), T(label, 12.5, B, fg, spacing=1.1)],
                  tight=True, spacing=7, vertical_alignment=CENTER)


def card(content, on_click=None, padding=14, radius=22, bgcolor=CARD, border=None, **kw):
    return ft.Container(content=content, bgcolor=bgcolor, border_radius=radius, padding=padding, on_click=on_click,
                        ink=bool(on_click), border=border, **kw)


def note(text, icon, tone="mute"):
    """A tinted information box: icon + text (never colour alone)."""
    bg, fg = TONES[tone]
    return ft.Container(bgcolor=bg, border_radius=16, padding=ft.Padding.symmetric(horizontal=12, vertical=10),
                        content=ft.Row([ft.Icon(icon, size=20, color=fg),
                                        T(text, 14.5, S, fg if tone != "mute" else INK, lh=1.25, expand=True)],
                                       spacing=10, vertical_alignment=START))


def kv(label, value, mono=False):
    return ft.Column([T(label, 12.5, B, TEXT_2, spacing=0.4), T(value, 15, S, INK, selectable=True, lh=1.25)],
                     spacing=1, tight=True)


def field(label, value="", password=False, error=False, on_change=None, on_focus=None, on_submit=None, hint=None,
          autofocus=False, reveal=False, read_only=False):
    """A large text field: 56 dp high, label inside the border, strong focus ring."""
    return ft.TextField(
        label=label, value=value, password=password and not reveal, can_reveal_password=password,
        border_radius=16, border_width=1.5, border_color=BAD if error else LINE, focused_border_width=2.5,
        focused_border_color=BAD if error else ACCENT, filled=True, fill_color=CARD,
        content_padding=ft.Padding.symmetric(horizontal=16, vertical=17), text_size=17,
        text_style=ft.TextStyle(font_family=S, color=INK), label_style=ft.TextStyle(font_family=S, color=TEXT_2),
        hint_text=hint, cursor_color=ACCENT, on_change=on_change, on_focus=on_focus, on_submit=on_submit,
        autofocus=autofocus, read_only=read_only)


def error_line(text):
    return ft.Row([ft.Icon(ft.Icons.ERROR, size=17, color=BAD), T(text, 14, S, BAD, lh=1.2, expand=True)],
                  spacing=6, vertical_alignment=START)


def segmented(options, selected, on_select, height=48):
    """Two or three choices in one pill; the selected one is ink. `options`: [(value, label)]."""
    cells = []
    for value, label in options:
        on = value == selected
        cells.append(ft.Container(
            expand=True, height=height - 8, border_radius=(height - 8) / 2, bgcolor=INK if on else None,
            alignment=MID, on_click=(lambda e, v=value: on_select(v)), ink=not on,
            content=T(label, 15, B, WHITE if on else INK, max_lines=1, overflow=ELLIPSIS)))
    return ft.Container(height=height, border_radius=height / 2, bgcolor=CARD, border=ft.Border.all(1.5, LINE),
                        padding=3, content=ft.Row(cells, spacing=2))


def qr(seed, size=168):
    """A QR-looking placeholder drawn from a hash (not a real QR code)."""
    n = 21
    bits = "".join(format(b, "08b") for b in hashlib.sha256(seed.encode()).digest() * 2)
    cell = size / n

    def finder(x, y):
        return x < 7 and y < 7 or x >= n - 7 and y < 7 or x < 7 and y >= n - 7

    def on(x, y):
        if finder(x, y):
            fx, fy = x % (n - 7) if x >= n - 7 else x, y % (n - 7) if y >= n - 7 else y
            return fx in (0, 6) or fy in (0, 6) or (2 <= fx <= 4 and 2 <= fy <= 4)
        return bits[(y * n + x) % len(bits)] == "1"

    rows = [ft.Row([ft.Container(width=cell, height=cell, bgcolor=INK if on(x, y) else WHITE) for x in range(n)],
                   spacing=0, tight=True) for y in range(n)]
    return ft.Container(bgcolor=WHITE, padding=12, border_radius=18, border=ft.Border.all(1.5, LINE),
                        content=ft.Column(rows, spacing=0, tight=True))


# ---------------------------------------------------------------- simulated phone chrome

def status_bar(color=INK):
    """The OS status bar: stands for the top safe area (notch side)."""
    icons = ft.Row([ft.Icon(ft.Icons.SIGNAL_CELLULAR_ALT, size=16, color=color),
                    ft.Icon(ft.Icons.WIFI, size=16, color=color),
                    ft.Icon(ft.Icons.BATTERY_FULL, size=17, color=color)], spacing=5, tight=True)
    return ft.Container(height=SB_H, padding=ft.Padding.only(left=26, right=22, top=6),
                        content=ft.Row([T("9:41", 15.5, B, color), icons],
                                       alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=CENTER))


def home_indicator(color=INK, bgcolor=None):
    """The gesture bar: stands for the bottom safe area."""
    return ft.Container(height=HI_H, bgcolor=bgcolor, alignment=MID,
                        content=ft.Container(width=124, height=5, border_radius=3, bgcolor=alpha(color, 0.85)))


KEY_ROWS = {"en": ("qwertyuiop", "asdfghjkl", "zxcvbnm"), "fr": ("azertyuiop", "qsdfghjklm", "wxcvbn'")}
KB_BG, KEY_GREY = "#D0D4DC", "#A9AFBC"


def keyboard(width, lang="en"):
    """A drawn soft keyboard (QWERTY or AZERTY), to show what is left of the screen while typing."""
    unit = (width - 6 - 9 * 6) / 10

    def key(label=None, w=1.0, grey=False, icon=None, color=None):
        content = ft.Icon(icon, size=20, color=color or INK) if icon else T(label, 19 if len(label) == 1 else 14,
                                                                            R, color or INK)
        return ft.Container(width=unit * w + 6 * (w - 1) if w != 1 else unit, height=42, border_radius=6,
                            bgcolor=KEY_GREY if grey else WHITE, alignment=MID, content=content,
                            shadow=ft.BoxShadow(blur_radius=0, spread_radius=0, color="#8D929C",
                                                offset=ft.Offset(0, 1)))

    top, mid, low = KEY_ROWS.get(lang, KEY_ROWS["en"])
    rows = [
        ft.Row([key(c) for c in top], spacing=6, alignment=ft.MainAxisAlignment.CENTER),
        ft.Row([key(c) for c in mid], spacing=6, alignment=ft.MainAxisAlignment.CENTER),
        ft.Row([key(icon=ft.Icons.ARROW_UPWARD, w=1.4, grey=True), *[key(c) for c in low],
                key(icon=ft.Icons.BACKSPACE_OUTLINED, w=1.4, grey=True)], spacing=6,
               alignment=ft.MainAxisAlignment.CENTER),
        ft.Row([key("123", w=1.5, grey=True), key(","), key("espace" if lang == "fr" else "space", w=5),
                key("."), key(icon=ft.Icons.KEYBOARD_RETURN, w=1.5, grey=True, color=WHITE)], spacing=6,
               alignment=ft.MainAxisAlignment.CENTER),
    ]
    rows[3].controls[-1].bgcolor = ACCENT
    return ft.Container(bgcolor=KB_BG, padding=ft.Padding.only(top=8),
                        content=ft.Column([*rows, home_indicator(bgcolor=KB_BG)], spacing=10, tight=True,
                                          horizontal_alignment=CENTER))
