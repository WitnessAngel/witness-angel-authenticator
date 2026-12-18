"""Visual kit of the Readiness board prototype: palette, text styles, the segmented readiness ring,
chips, step glyphs, buttons and the expand-in-place tile."""
import math
import random

import flet as ft
import flet.canvas as cv

# ---------------------------------------------------------------- palette ("paper and ink")

INK = "#0B2545"  # Navy: hero, rail, primary buttons
INK_SOFT = "#1A3A6C"  # Raised surfaces on navy
PAPER = "#F4F1EA"  # Page background
PAPER_DEEP = "#EAE5D9"  # Lanes, wells
CARD = "#FFFFFF"
LINE = "#E2DCCF"
LINE_STRONG = "#C9C1AF"
TEXT = "#12213A"  # Titles
BODY = "#35435C"  # Paragraphs
MUTED = "#5F6B80"  # Secondary text (5.3:1 on white)
ON_INK = "#FFFFFF"
ON_INK_SOFT = "#C6D1E3"
SIGNAL = "#FFB020"  # Amber accent: "needs you"
LINK = "#1D4ED8"

TONES = {  # name: (foreground, soft background, solid)
    "ok": ("#17663F", "#DCF1E4", "#1E9E5A"),
    "warn": ("#8A4B08", "#FCE9C3", "#E08A00"),
    "bad": ("#A1271B", "#FBE2DE", "#C8372A"),
    "info": ("#1F3B63", "#E2E9F4", "#2F5FA8"),
    "mute": ("#5F6B80", "#ECE8DE", "#9AA3B2"),
}
RING_ON_INK = {"done": "#4ADE80", "next": SIGNAL, "due": SIGNAL, "later": "#2C4675", "off": "#2C4675"}
RING_ON_PAPER = {"done": "#1E9E5A", "next": "#E08A00", "due": "#E08A00", "later": "#DCD6C8", "off": "#DCD6C8"}

W5, W6, W7, W8 = ft.FontWeight.W_500, ft.FontWeight.W_600, ft.FontWeight.W_700, ft.FontWeight.W_800
CENTER, START, END, STRETCH = (ft.CrossAxisAlignment.CENTER, ft.CrossAxisAlignment.START, ft.CrossAxisAlignment.END,
                               ft.CrossAxisAlignment.STRETCH)
ELLIPSIS = ft.TextOverflow.ELLIPSIS


# ---------------------------------------------------------------- text

def txt(value, size=14, color=BODY, weight=None, **kwargs):
    return ft.Text(value, size=size, color=color, weight=weight, **kwargs)


def h1(value, color=TEXT, size=24, **kwargs):
    return ft.Text(value, size=size, color=color, weight=W8, **kwargs)


def h2(value, color=TEXT, size=17, **kwargs):
    return ft.Text(value, size=size, color=color, weight=W7, **kwargs)


def muted(value, size=12.5, color=MUTED, **kwargs):
    return ft.Text(value, size=size, color=color, **kwargs)


def label(value, color=MUTED, size=11):
    """Small spaced capitals: section names of the board."""
    return ft.Text(value.upper(), size=size, color=color, weight=W7, style=ft.TextStyle(letter_spacing=1.3))


def mono(value, size=12.5, color=TEXT, **kwargs):
    return ft.Text(value, size=size, color=color, font_family="monospace", selectable=True, **kwargs)


# ---------------------------------------------------------------- readiness ring

def ring(size, states, dark=False, stroke=None, center=None, partial=None):
    """Segmented ring: one arc per readiness step. `states` are done / next / due / later / off.
    `partial=(index, fraction)` fills part of one segment (used by the creation wizard)."""
    stroke = stroke or max(3.0, size * 0.1)
    radius = (size - stroke) / 2
    segment = 2 * math.pi / len(states)
    gap = stroke / radius + (0.10 if size >= 70 else 0.18)  # Round caps eat stroke/radius radians
    palette = RING_ON_INK if dark else RING_ON_PAPER
    shapes = []

    def arc(index, color, fraction=1.0):
        shapes.append(cv.Arc(
            x=stroke / 2, y=stroke / 2, width=size - stroke, height=size - stroke,
            start_angle=-math.pi / 2 + index * segment + gap / 2, sweep_angle=(segment - gap) * fraction,
            paint=ft.Paint(color=color, stroke_width=stroke, style=ft.PaintingStyle.STROKE,
                           stroke_cap=ft.StrokeCap.ROUND)))

    for index, state in enumerate(states):
        arc(index, palette[state])
    if partial and partial[1] > 0:
        arc(partial[0], palette["next"], min(1.0, partial[1]))
    layers = [cv.Canvas(shapes=shapes, width=size, height=size)]
    if center is not None:
        layers.append(ft.Container(center, width=size, height=size, alignment=ft.Alignment.CENTER))
    return ft.Stack(layers, width=size, height=size)


def ring_score(size, done, total=4, caption=None, dark=False):
    """Centre of a big ring: "3/4" and a caption."""
    color, soft = (ON_INK, ON_INK_SOFT) if dark else (TEXT, MUTED)
    controls = [ft.Text(spans=[ft.TextSpan(text=str(done), style=ft.TextStyle(size=size * 0.30, weight=W8, color=color)),
                               ft.TextSpan(text="/%d" % total,
                                           style=ft.TextStyle(size=size * 0.17, weight=W6, color=soft))])]
    if caption:
        controls.append(ft.Text(caption, size=max(10, size * 0.085), color=soft, weight=W6))
    return ft.Column(controls, spacing=0, tight=True, horizontal_alignment=CENTER)


# ---------------------------------------------------------------- small parts

def chip(text, tone="mute", icon=None, solid=False):
    fg, bg, strong = TONES[tone]
    if solid:
        fg, bg = "#FFFFFF", strong
    controls = ([ft.Icon(icon, size=14, color=fg)] if icon else []) + [ft.Text(text, size=11.5, color=fg, weight=W7)]
    return ft.Container(ft.Row(controls, spacing=5, tight=True), bgcolor=bg, border_radius=999,
                        padding=ft.Padding.symmetric(horizontal=9, vertical=4))


def glyph(state, index=None, size=34, icon=None):
    """Leading mark of a checklist tile; state is never colour alone (icon or number changes too)."""
    def circle(content, bgcolor, border=None):
        return ft.Container(content, width=size, height=size, border_radius=size, bgcolor=bgcolor, border=border,
                            alignment=ft.Alignment.CENTER)
    if state == "done":
        return circle(ft.Icon(icon or ft.Icons.CHECK, size=size * 0.58, color=TONES["ok"][0]), TONES["ok"][1])
    if state == "due":
        return circle(ft.Icon(icon or ft.Icons.HISTORY, size=size * 0.58, color=TONES["warn"][0]), TONES["warn"][1])
    if state == "next":
        content = ft.Icon(icon, size=size * 0.58, color=INK) if icon else ft.Text(str(index), size=size * 0.44,
                                                                                  weight=W8, color=INK)
        return circle(content, SIGNAL)
    if state == "bad":
        return circle(ft.Icon(icon or ft.Icons.ERROR_OUTLINE, size=size * 0.58, color=TONES["bad"][0]), TONES["bad"][1])
    if state == "info":
        return circle(ft.Icon(icon, size=size * 0.58, color=TONES["info"][0]), TONES["info"][1])
    content = ft.Icon(icon, size=size * 0.56, color=MUTED) if icon else ft.Text(str(index), size=size * 0.44, weight=W7,
                                                                               color=MUTED)
    return circle(content, PAPER, border=ft.Border.all(1.5, LINE_STRONG))


def avatar(initials, size=44, dark=True):
    return ft.Container(ft.Text(initials, size=size * 0.36, weight=W7, color=ON_INK if dark else INK),
                        width=size, height=size, border_radius=size, bgcolor=INK if dark else TONES["info"][1],
                        alignment=ft.Alignment.CENTER)


def card(content, padding=16, radius=18, **kwargs):
    kwargs.setdefault("bgcolor", CARD)
    kwargs.setdefault("border", ft.Border.all(1, LINE))
    return ft.Container(content, padding=padding, border_radius=radius, **kwargs)


def note(text, tone="info", icon=None, action=None):
    fg, bg, _ = TONES[tone]
    icon = icon or {"ok": ft.Icons.CHECK_CIRCLE, "warn": ft.Icons.WARNING_AMBER_ROUNDED, "bad": ft.Icons.ERROR_OUTLINE,
                    "info": ft.Icons.INFO_OUTLINE, "mute": ft.Icons.INFO_OUTLINE}[tone]
    controls = [ft.Icon(icon, size=18, color=fg), ft.Text(text, size=13, color=fg, expand=True)]
    if action is not None:
        controls.append(action)
    return ft.Container(ft.Row(controls, spacing=10, vertical_alignment=START if action is None else CENTER),
                        bgcolor=bg, border_radius=12, padding=12)


def kv(rows, key_width=118):
    """Plain key/value list (never a raw dict)."""
    return ft.Column(spacing=6, tight=True, controls=[
        ft.Row([ft.Text(key, size=12.5, color=MUTED, width=key_width),
                value if isinstance(value, ft.Control) else ft.Text(str(value), size=12.5, color=TEXT, expand=True,
                                                                     selectable=True)],
               spacing=8, vertical_alignment=START)
        for key, value in rows])


def divider():
    return ft.Container(height=1, bgcolor=LINE)


def spacer(height=None, width=None):
    return ft.Container(height=height, width=width)


def icon_text(icon, value, color=MUTED, size=12.5):
    return ft.Row([ft.Icon(icon, size=size + 3, color=color), ft.Text(value, size=size, color=color)], spacing=5,
                  tight=True)


# ---------------------------------------------------------------- buttons and fields

_BUTTONS = {  # kind: (class, background, foreground, border colour)
    "primary": (ft.FilledButton, INK, "#FFFFFF", None),
    "accent": (ft.FilledButton, SIGNAL, INK, None),
    "danger": (ft.FilledButton, TONES["bad"][2], "#FFFFFF", None),
    "secondary": (ft.OutlinedButton, CARD, INK, LINE_STRONG),
    "danger-outline": (ft.OutlinedButton, CARD, TONES["bad"][0], "#E7B4AD"),
    "on-ink": (ft.OutlinedButton, INK_SOFT, "#FFFFFF", "#3A5688"),
    "ghost": (ft.TextButton, None, LINK, None),
    "ghost-ink": (ft.TextButton, None, INK, None),
    "ghost-danger": (ft.TextButton, None, TONES["bad"][0], None),
    "ghost-on-ink": (ft.TextButton, None, ON_INK_SOFT, None),
}


def btn(text, on_click=None, kind="primary", icon=None, small=False, disabled=False, expand=None, **kwargs):
    cls, bg, fg, side = _BUTTONS[kind]
    style = ft.ButtonStyle(
        color={ft.ControlState.DISABLED: "#8D929C", ft.ControlState.DEFAULT: fg},
        bgcolor={ft.ControlState.DISABLED: "#DDD8CC", ft.ControlState.DEFAULT: bg} if bg else None,
        icon_color={ft.ControlState.DISABLED: "#8D929C", ft.ControlState.DEFAULT: fg},
        side=ft.BorderSide(1, side) if side else None,
        shape=ft.RoundedRectangleBorder(radius=12),
        padding=ft.Padding.symmetric(horizontal=12 if small else 18, vertical=8 if small else 15),
        text_style=ft.TextStyle(size=13 if small else 14, weight=W6))
    return cls(text, icon=icon, on_click=on_click, style=style, disabled=disabled, expand=expand, **kwargs)


def icon_btn(icon, tooltip, on_click=None, color=MUTED, size=20, **kwargs):
    return ft.IconButton(icon=icon, tooltip=tooltip, on_click=on_click, icon_color=color, icon_size=size, **kwargs)


def field(label_text, value="", password=False, **kwargs):
    kwargs.setdefault("error_max_lines", 3)
    kwargs.setdefault("helper_max_lines", 2)
    return ft.TextField(
        label=label_text, value=value, password=password, can_reveal_password=password, text_size=14,
        border_radius=12, border_color=LINE_STRONG, focused_border_color=INK, focused_border_width=2,
        bgcolor=CARD, filled=True, color=TEXT, label_style=ft.TextStyle(color=MUTED, size=14),
        content_padding=ft.Padding.symmetric(horizontal=14, vertical=14), **kwargs)


def pill_tabs(items, selected, on_select):
    """Segmented control: items = [(value, text, count or None[, alert])]; an alert count is amber."""
    def one(value, text, count, alert=False):
        active = value == selected
        controls = [ft.Text(text, size=13, weight=W7 if active else W5, color=ON_INK if active else BODY)]
        if count is not None:
            controls.append(ft.Container(
                ft.Text(str(count), size=11, weight=W7, color=INK if (active or (alert and count)) else MUTED),
                bgcolor=SIGNAL if (alert and count) else (ON_INK_SOFT if active else CARD),
                border_radius=999, padding=ft.Padding.symmetric(horizontal=7, vertical=1)))
        return ft.Container(ft.Row(controls, spacing=7, tight=True, alignment=ft.MainAxisAlignment.CENTER),
                            bgcolor=INK if active else None, border_radius=999, expand=True,
                            padding=ft.Padding.symmetric(horizontal=14, vertical=9),
                            on_click=lambda e, value=value: on_select(value))
    return ft.Container(ft.Row([one(*item) for item in items], spacing=4), bgcolor=PAPER_DEEP, border_radius=999,
                        padding=4)


# ---------------------------------------------------------------- expand-in-place tile

class TileGroup:
    """Accordion: opening a tile closes the others of its group."""

    def __init__(self, on_open=None):
        self.tiles = []
        self.on_open = on_open  # Called with the tile that was just opened by a tap


class Tile:
    """A checklist row that expands in place into its action (no page change)."""

    def __init__(self, group, leading, title, status, trailing=None, body=None, expanded=False, on_click=None,
                 status_color=MUTED, footer=None, title_size=14.5):
        self.group = group
        group.tiles.append(self)
        self.expandable = body is not None
        self.expanded = bool(expanded and self.expandable)
        texts = [ft.Text(title, size=title_size, weight=W7, color=TEXT)]
        if status:
            texts.append(status if isinstance(status, ft.Control) else ft.Text(status, size=12.5, color=status_color))
        if footer is not None:
            texts.append(footer)
        row = [leading, ft.Column(texts, spacing=2, tight=True, expand=True)]
        if trailing is not None:
            row.append(trailing)
        self.chevron = None
        if self.expandable:
            self.chevron = ft.Icon(self._chevron_icon(), size=22, color=MUTED)
            row.append(self.chevron)
        elif on_click is not None and trailing is None:
            row.append(ft.Icon(ft.Icons.CHEVRON_RIGHT, size=22, color=MUTED))
        self.header = ft.Container(ft.Row(row, spacing=12, vertical_alignment=CENTER), padding=14, border_radius=18,
                                   on_click=self.toggle if self.expandable else on_click)
        parts = [self.header]
        self.body = None
        if self.expandable:
            self.body = ft.Container(body, padding=ft.Padding.only(left=16, right=16, bottom=16),
                                     visible=self.expanded)
            parts.append(self.body)
        self.control = ft.Container(ft.Column(parts, spacing=0, tight=True), bgcolor=CARD, border_radius=18,
                                    border=self._border())

    def _chevron_icon(self):
        return ft.Icons.KEYBOARD_ARROW_UP if self.expanded else ft.Icons.KEYBOARD_ARROW_DOWN

    def _border(self):
        return ft.Border.all(1.5, INK if self.expanded else LINE)

    def set(self, expanded):
        self.expanded = expanded
        self.body.visible = expanded
        self.chevron.icon = self._chevron_icon()
        self.control.border = self._border()

    def toggle(self, e=None):
        target = not self.expanded
        for other in self.group.tiles:
            if other is not self and other.expandable and other.expanded:
                other.set(False)
                other.control.update()
        self.set(target)
        self.control.update()
        if target and self.group.on_open:
            self.group.on_open(self)


# ---------------------------------------------------------------- decorative QR placeholder

def fake_qr(seed, size=132, modules=25):
    """A QR-looking pattern (not a real code): enough to show where the real one goes."""
    rng = random.Random(seed)
    cell = size / modules
    black = ft.Paint(color=INK, style=ft.PaintingStyle.FILL)
    white = ft.Paint(color="#FFFFFF", style=ft.PaintingStyle.FILL)
    shapes = []

    def in_finder(x, y):
        return (x < 8 and y < 8) or (x >= modules - 8 and y < 8) or (x < 8 and y >= modules - 8)

    for y in range(modules):
        for x in range(modules):
            if not in_finder(x, y) and rng.random() < 0.48:
                shapes.append(cv.Rect(x=x * cell, y=y * cell, width=cell + 0.3, height=cell + 0.3, paint=black))
    for fx, fy in ((0, 0), (modules - 7, 0), (0, modules - 7)):
        shapes.append(cv.Rect(x=fx * cell, y=fy * cell, width=7 * cell, height=7 * cell, paint=black))
        shapes.append(cv.Rect(x=(fx + 1) * cell, y=(fy + 1) * cell, width=5 * cell, height=5 * cell, paint=white))
        shapes.append(cv.Rect(x=(fx + 2) * cell, y=(fy + 2) * cell, width=3 * cell, height=3 * cell, paint=black))
    return ft.Container(cv.Canvas(shapes=shapes, width=size, height=size), padding=10, bgcolor="#FFFFFF",
                        border_radius=12, border=ft.Border.all(1, LINE))
