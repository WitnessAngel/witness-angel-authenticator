"""Design kit of proposal A, "The guardian's vault": palette, type, the dial, buttons, cards.

Nothing here knows about the app state. Everything is plain Flet 1.0 controls plus one canvas (the dial).
"""
import math

import flet as ft
import flet.canvas as cv

# ---------------------------------------------------------------- palette
PAPER = "#F3EFE6"   # page background: warm paper
CARD = "#FFFDF8"    # cards on paper
INK = "#17262D"     # main text
INK_2 = "#55656C"   # secondary text (5.6:1 on PAPER)
LINE = "#E0D9CA"    # hairlines
SLAB = "#12222A"    # the vault: midnight teal
SLAB_HI = "#1D3640"
ON_SLAB = "#EEF3F1"
ON_SLAB_2 = "#A9BBBE"

# One tone per meaning. fg: icons and fills on paper; ink: text on `soft`; glow: on the dark slab.
TONES = {
    "ok":   {"fg": "#1E7A5F", "ink": "#0F4D3B", "glow": "#6FE0B5", "soft": "#DDEFE7"},
    "warn": {"fg": "#9A5B00", "ink": "#6B3F00", "glow": "#F4B851", "soft": "#F9EBCB"},
    "call": {"fg": "#3B4CC0", "ink": "#27338A", "glow": "#A9B4FF", "soft": "#E3E7FC"},
    "bad":  {"fg": "#B03A26", "ink": "#7A2415", "glow": "#FF8F78", "soft": "#F9DFD8"},
    "mute": {"fg": "#667479", "ink": "#3F4B50", "glow": "#8FA2A8", "soft": "#E9E6DD"},
    "new":  {"fg": "#8A6A2F", "ink": "#5E4718", "glow": "#E6C37A", "soft": "#F3E8D0"},
}

SERIF = "WASerif"
W500, W600, W700 = ft.FontWeight.W_500, ft.FontWeight.W_600, ft.FontWeight.W_700


def alpha(color, opacity):
    """#RRGGBB + opacity -> #AARRGGBB (accepted everywhere, including canvas gradients)."""
    return "#%02X%s" % (round(opacity * 255), color.lstrip("#"))


# ---------------------------------------------------------------- type
def serif(text, size=28, color=INK, **kw):
    return ft.Text(text, font_family=SERIF, size=size, color=color, style=ft.TextStyle(height=1.12), **kw)


def body(text, size=14, color=INK_2, **kw):
    return ft.Text(text, size=size, color=color, style=ft.TextStyle(height=1.4), **kw)


def strong(text, size=15, color=INK, **kw):
    return ft.Text(text, size=size, color=color, weight=W600, **kw)


def caps(text, color=INK_2, size=11, **kw):
    return ft.Text(text.upper(), size=size, color=color, weight=W700, style=ft.TextStyle(letter_spacing=1.3), **kw)


def mono(text, size=13, color=INK, **kw):
    return ft.Text(text, size=size, color=color, font_family="monospace", **kw)


# ---------------------------------------------------------------- buttons
def btn(text, on_click=None, kind="primary", tone=None, icon=None, disabled=False, expand=None, height=48,
        on_dark=False):
    """kind: primary (filled), soft (tonal), outline, quiet (text)."""
    shape = ft.RoundedRectangleBorder(radius=16)
    text_style = ft.TextStyle(size=15, weight=W600)
    padding = ft.Padding.symmetric(horizontal=20, vertical=12)
    off = ft.ControlState.DISABLED
    if kind == "primary":
        bg = TONES[tone]["fg"] if tone else INK
        fg = "#FFFFFF"
        if on_dark:
            bg, fg = (TONES[tone]["glow"] if tone else ON_SLAB), SLAB
        style = ft.ButtonStyle(bgcolor={ft.ControlState.DEFAULT: bg, off: "#DAD4C5"},
                               color={ft.ControlState.DEFAULT: fg, off: "#8B8778"},
                               shape=shape, padding=padding, text_style=text_style, elevation=0)
        return ft.FilledButton(text, icon=icon, style=style, on_click=on_click, disabled=disabled, expand=expand,
                               height=height)
    if kind == "soft":
        t = TONES[tone or "mute"]
        style = ft.ButtonStyle(bgcolor=t["soft"], color=t["ink"], shape=shape, padding=padding,
                               text_style=text_style, elevation=0)
        return ft.FilledButton(text, icon=icon, style=style, on_click=on_click, disabled=disabled, expand=expand,
                               height=height)
    color = (TONES[tone]["glow"] if on_dark else TONES[tone]["fg"]) if tone else (ON_SLAB if on_dark else INK)
    if kind == "outline":
        side = ft.BorderSide(1.4, alpha(color, 0.55))
        style = ft.ButtonStyle(color=color, shape=shape, padding=padding, text_style=text_style, side=side)
        return ft.OutlinedButton(text, icon=icon, style=style, on_click=on_click, disabled=disabled, expand=expand,
                                 height=height)
    style = ft.ButtonStyle(color=color, shape=shape, padding=ft.Padding.symmetric(horizontal=12, vertical=10),
                           text_style=text_style)
    return ft.TextButton(text, icon=icon, style=style, on_click=on_click, disabled=disabled, expand=expand,
                         height=height)


def icon_btn(icon, tooltip, on_click, color=INK, size=22, bg=None):
    return ft.IconButton(icon=icon, tooltip=tooltip, on_click=on_click, icon_color=color, icon_size=size,
                         bgcolor=bg, width=44, height=44)


# ---------------------------------------------------------------- surfaces
def card(content, on_click=None, padding=16, bg=CARD, border=LINE, radius=22, **kw):
    return ft.Container(content, bgcolor=bg, border_radius=radius, padding=padding,
                        border=ft.Border.all(1, border) if border else None, on_click=on_click,
                        ink=bool(on_click), **kw)


def icon_tile(icon, tone="mute", size=44, on_dark=False):
    t = TONES[tone]
    return ft.Container(ft.Icon(icon, size=size * 0.5, color=t["glow"] if on_dark else t["fg"]),
                        width=size, height=size, border_radius=size * 0.32, alignment=ft.Alignment.CENTER,
                        bgcolor=alpha(t["glow"], 0.14) if on_dark else t["soft"])


def pill(text, tone="mute", icon=None, on_dark=False):
    t = TONES[tone]
    color = t["glow"] if on_dark else t["ink"]
    bits = [ft.Icon(icon, size=14, color=color)] if icon else []
    bits.append(ft.Text(text, size=12, weight=W600, color=color))
    return ft.Container(ft.Row(bits, spacing=5, tight=True), bgcolor=alpha(t["glow"], 0.16) if on_dark else t["soft"],
                        border_radius=999, padding=ft.Padding.symmetric(horizontal=10, vertical=4))


def action_card(tone, icon, title, text, actions=(), lead=False):
    """A contextual card: it exists only while its subject needs the guardian. `lead` = the most pressing one."""
    t = TONES[tone]
    texts = [strong(title, size=16 if lead else 15, color=t["ink"] if lead else INK)]
    if text:
        texts.append(body(text, size=13, color=t["ink"] if lead else INK_2))
    if actions:
        texts.append(ft.Container(ft.Row(list(actions), spacing=4, wrap=True, run_spacing=4),
                                  padding=ft.Padding.only(top=6)))
    return card(ft.Row([icon_tile(icon, tone), ft.Column(texts, spacing=4, expand=True, tight=True)],
                       spacing=14, vertical_alignment=ft.CrossAxisAlignment.START),
                bg=t["soft"] if lead else CARD, border=alpha(t["fg"], 0.35) if lead else LINE)


def tool_tile(icon, title, caption=None, on_click=None, tone=None, chevron=True, dense=False, one_line=False):
    """A quiet entry of "Inside the vault": icon, name, and a caption that carries the state of the thing.

    `one_line`: grid use (wide layout), where every tile must keep the same height.
    """
    color = TONES[tone]["fg"] if tone else INK
    clip = {"max_lines": 1, "overflow": ft.TextOverflow.ELLIPSIS} if one_line else {}
    texts = [strong(title, size=14, color=TONES[tone]["ink"] if tone == "bad" else INK, **clip)]
    if caption:
        texts.append(ft.Text(caption, size=12, color=TONES[tone]["ink"] if tone else INK_2,
                             max_lines=1 if one_line else 2, overflow=ft.TextOverflow.ELLIPSIS))
    row = [ft.Icon(icon, size=22, color=color), ft.Column(texts, spacing=1, expand=True, tight=True)]
    if chevron:
        row.append(ft.Icon(ft.Icons.CHEVRON_RIGHT, size=20, color=alpha(INK, 0.35)))
    return card(ft.Row(row, spacing=14), on_click=on_click, radius=18,
                padding=ft.Padding.symmetric(horizontal=14, vertical=10 if dense else 13),
                border=alpha(TONES["bad"]["fg"], 0.35) if tone == "bad" else LINE)


def field(label, value="", password=False, error=None, helper=None, on_change=None, on_submit=None, autofocus=False,
          multiline=False, counter=None, read_only=False):
    outline = lambda width, color: ft.OutlineInputBorder(side=ft.BorderSide(width, color), border_radius=14)
    return ft.TextField(label=label, value=value, password=password, can_reveal_password=password, error=error,
                        helper=helper, helper_max_lines=3, error_max_lines=3, counter=counter, on_change=on_change,
                        on_submit=on_submit, autofocus=autofocus, multiline=multiline, read_only=read_only,
                        filled=True, fill_color="#FFFFFF", text_size=15, color=INK,
                        border={ft.ControlState.DEFAULT: outline(1, "#CFC7B6"),
                                ft.ControlState.FOCUSED: outline(1.6, INK),
                                ft.ControlState.ERROR: outline(1.5, TONES["bad"]["fg"])},
                        label_style=ft.TextStyle(color=INK_2), cursor_color=INK,
                        error_style=ft.TextStyle(color=TONES["bad"]["fg"], size=12.5, weight=W500),
                        helper_style=ft.TextStyle(color=INK_2, size=12.5),
                        content_padding=ft.Padding.symmetric(horizontal=16, vertical=16))


def kv(key, value, monospace=False):
    return ft.Row([ft.Container(ft.Text(key, size=13, color=INK_2), width=120),
                   ft.Container((mono if monospace else body)(value, size=13, color=INK, selectable=True),
                                expand=True)],
                  vertical_alignment=ft.CrossAxisAlignment.START, spacing=10)


# ---------------------------------------------------------------- the dial
# Four wards, one per quadrant, in reading order: top-left, top-right, bottom-left, bottom-right.
_QUADRANT_START = (180, 270, 90, 0)  # degrees, 0 = 3 o'clock, clockwise


def dial(size, wards=("ok", "ok", "ok", "ok"), tone="ok", centre=None, on_dark=True, halo=None):
    """The guardian's dial.

    `wards`: status of the 4 ring segments: ok (solid), warn/bad/new (stitched: open), mute (empty socket),
    lit (solid brass, wizard). `tone`: overall state, drives the halo and the heart of the dial.
    `centre`: None, ("icon", ft.Icons.X) or ("count", "2", "REQUESTS").
    Returns a Stack; its `._halo` is the breathing glow (animated by the app), or None.
    """
    s, c = size, size / 2
    big = size >= 110
    hue = TONES[tone]["glow" if on_dark else "fg"]
    track = alpha(ON_SLAB if on_dark else INK, 0.10)
    ring_r = s * (0.405 if big else 0.40)
    ring_w = s * (0.052 if big else 0.13)
    gap = 20 if big else 30
    stroke = lambda color, width: ft.Paint(style=ft.PaintingStyle.STROKE, stroke_width=width, color=color,
                                           stroke_cap=ft.StrokeCap.ROUND)
    arc = lambda start, sweep, paint: cv.Arc(x=c - ring_r, y=c - ring_r, width=2 * ring_r, height=2 * ring_r,
                                             start_angle=math.radians(start), sweep_angle=math.radians(sweep),
                                             paint=paint)
    shapes = []
    for status, start in zip(wards, _QUADRANT_START):
        a0, sweep = start + gap / 2, 90 - gap
        shapes.append(arc(a0, sweep, stroke(track, ring_w)))
        if status in ("ok", "lit"):
            color = TONES["new" if status == "lit" else "ok"]["glow" if on_dark else "fg"]
            shapes.append(arc(a0, sweep, stroke(color, ring_w)))
        elif status in ("warn", "bad", "new"):  # an open ward: stitches instead of a closed bar
            color = TONES[status]["glow" if on_dark else "fg"]
            n = 5 if big else 3
            for i in range(n):
                shapes.append(arc(a0 + sweep * i / (n - 1), 0.5, stroke(color, ring_w * (0.62 if big else 0.8))))
    if big:  # the fine graduation of a safe dial
        for i in range(60):
            a = math.radians(i * 6)
            major = i % 5 == 0
            r1, r2 = s * 0.325, s * (0.352 if major else 0.341)
            shapes.append(cv.Line(c + r1 * math.cos(a), c + r1 * math.sin(a), c + r2 * math.cos(a),
                                  c + r2 * math.sin(a),
                                  paint=stroke(alpha(ON_SLAB if on_dark else INK, 0.42 if major else 0.2), 1.2)))
    heart_r = s * (0.275 if big else 0.2)
    if big:
        hi, lo = (SLAB_HI, "#0E1B21") if on_dark else ("#FFFFFF", TONES[tone]["soft"])
        shapes.append(cv.Circle(c, c, heart_r, paint=ft.Paint(style=ft.PaintingStyle.FILL, gradient=ft.PaintLinearGradient(
            begin=(c - heart_r, c - heart_r), end=(c + heart_r, c + heart_r), colors=[hi, lo]))))
        shapes.append(cv.Circle(c, c, heart_r, paint=stroke(alpha(hue, 0.55), 1.4)))
    else:
        shapes.append(cv.Circle(c, c, heart_r, paint=ft.Paint(style=ft.PaintingStyle.FILL, color=hue)))

    layers = []
    glow = None
    if halo if halo is not None else big:
        glow = ft.Container(width=s, height=s, shape=ft.BoxShape.CIRCLE, scale=1.0, opacity=1.0,
                            animate_scale=ft.Animation(1900, ft.AnimationCurve.EASE_IN_OUT_SINE),
                            animate_opacity=ft.Animation(1900, ft.AnimationCurve.EASE_IN_OUT_SINE),
                            gradient=ft.RadialGradient(colors=[alpha(hue, 0.0), alpha(hue, 0.30), alpha(hue, 0.0)],
                                                       stops=[0.48, 0.74, 1.0], radius=0.5))
        layers.append(glow)
    layers.append(cv.Canvas(shapes=shapes, width=s, height=s))
    if centre and big:
        if centre[0] == "icon":
            inner = ft.Icon(centre[1], size=s * 0.25, color=hue)
        else:
            inner = ft.Column([ft.Text(centre[1], font_family=SERIF, size=s * 0.27, color=hue,
                                       style=ft.TextStyle(height=1.0)),
                               ft.Text(centre[2].upper(), size=max(9, s * 0.043), color=hue, weight=W700,
                                       style=ft.TextStyle(letter_spacing=1.2))],
                              spacing=0, tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        layers.append(ft.Container(inner, width=s, height=s, alignment=ft.Alignment.CENTER))
    stack = ft.Stack(layers, width=s, height=s, clip_behavior=ft.ClipBehavior.NONE)
    stack._halo = glow
    return stack


def qr_placeholder(seed, size=168):
    """A fake QR code (deterministic pattern from `seed`); the real app would encode the Authenticator ID."""
    n = 25
    cell = size / n
    bits = []
    state = sum(ord(ch) * (i + 7) for i, ch in enumerate(seed)) or 1
    for _ in range(n * n):
        state = (state * 1103515245 + 12345) % 2147483648
        bits.append(state >> 16 & 1)
    paint = ft.Paint(style=ft.PaintingStyle.FILL, color=INK)
    white = ft.Paint(style=ft.PaintingStyle.FILL, color="#FFFFFF")
    shapes = [cv.Rect(x=0, y=0, width=size, height=size, paint=white)]

    def in_finder(x, y):
        return (x < 8 and y < 8) or (x >= n - 8 and y < 8) or (x < 8 and y >= n - 8)

    for y in range(n):
        for x in range(n):
            if not in_finder(x, y) and bits[y * n + x]:
                shapes.append(cv.Rect(x=x * cell, y=y * cell, width=cell + 0.3, height=cell + 0.3, paint=paint))
    for fx, fy in ((0, 0), (n - 7, 0), (0, n - 7)):
        shapes.append(cv.Rect(x=fx * cell, y=fy * cell, width=7 * cell, height=7 * cell, paint=paint))
        shapes.append(cv.Rect(x=(fx + 1) * cell, y=(fy + 1) * cell, width=5 * cell, height=5 * cell, paint=white))
        shapes.append(cv.Rect(x=(fx + 2) * cell, y=(fy + 2) * cell, width=3 * cell, height=3 * cell, paint=paint))
    return ft.Container(cv.Canvas(shapes=shapes, width=size, height=size), padding=10, bgcolor="#FFFFFF",
                        border_radius=14, border=ft.Border.all(1, LINE))
