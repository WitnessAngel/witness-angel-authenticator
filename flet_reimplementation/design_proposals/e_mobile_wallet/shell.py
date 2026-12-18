"""Screen scaffolding shared by every screen: the phone-width column, top bars, step indicator, titles."""
import flet as ft

from fake import t
from kit import (
    BG, LINE, MUTED, SURFACE_2, TEXT, fake_keyboard, gap, round_icon, tx,
)

MAX_WIDTH = 430  # Portrait phones only: wider windows just get a centred phone-width column


def scaffold(app, body, top=None, bottom=None, footer=None, keyboard=False, pad=16, bg=BG):
    """Fixed top bar, scrolling body, bottom bar pinned to the bottom of the *visible* area.

    On a phone the page is resized when the keyboard opens, so the pinned bar rides on top of the keyboard and the
    body scrolls above it. `keyboard=True` draws a fake keyboard to prove it in screenshots.
    `footer` is a raw control under the bottom bar (the pile of other cards)."""
    column = []
    if top is not None:
        column.append(ft.Container(top, padding=ft.Padding.only(left=8, right=8, top=4), height=56))
    column.append(ft.Container(
        ft.Column(body, spacing=0, scroll=ft.ScrollMode.AUTO, expand=True,
                  horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
        expand=True, padding=ft.Padding.symmetric(horizontal=pad)))
    if bottom:
        column.append(ft.Container(
            ft.Column(bottom, spacing=6, tight=True, horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
            padding=ft.Padding.only(left=16, right=16, top=10, bottom=12 if keyboard else 16)))
    if footer is not None:
        column.append(footer)
    if keyboard:
        column.append(fake_keyboard())
    wide = (app.page.width or 0) > MAX_WIDTH + 2
    return ft.Container(
        expand=True, bgcolor="#000000" if wide else bg, alignment=ft.Alignment.TOP_CENTER,
        content=ft.Container(
            width=app.col_w, bgcolor=bg,
            border=ft.Border(left=ft.BorderSide(1, LINE), right=ft.BorderSide(1, LINE)) if wide else None,
            content=ft.SafeArea(ft.Column(column, spacing=0), expand=True)))


def bar(app, back=None, close=None, center=None, right=None):
    """Top bar: Back on the left, Close on the right, each a 48 px target with a tooltip."""
    left = round_icon(ft.Icons.ARROW_BACK, t("Back"), lambda e: app.go(back), bg="transparent") if back \
        else ft.Container(width=48)
    if right is None:
        right = round_icon(ft.Icons.CLOSE, t("Close"), lambda e: app.go(close), bg=SURFACE_2, size=20) if close \
            else ft.Container(width=48)
    return ft.Row([left, ft.Container(center, expand=True, alignment=ft.Alignment.CENTER,
                                      padding=ft.Padding.symmetric(horizontal=10)), right],
                  spacing=0, vertical_alignment=ft.CrossAxisAlignment.CENTER)


def steps(n, total, label):
    """Progress of a full-screen flow: segments plus words (never the bar alone)."""
    segments = ft.Row([ft.Container(height=4, expand=True, border_radius=2, bgcolor=TEXT if i < n else LINE)
                       for i in range(total)], spacing=5)
    return ft.Column([segments, tx("%s · %s" % (t("Step {n} of {total}", n=n, total=total), label), 12.5, "cm",
                                   MUTED, lines=1)],
                     spacing=6, tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER)


def title(text, sub=None, size=28, color=TEXT):
    controls = [tx(text, size, "b", color, height=1.12)]
    if sub:
        controls += [gap(8), tx(sub, 15.5, "r", MUTED, height=1.35)]
    return ft.Column(controls, spacing=0, tight=True)


def section(label, count=None, action=None):
    """Label of a zone of the wallet, with an optional count and a trailing control."""
    left = [tx(label.upper(), 12.5, "c", MUTED, spacing=1.0)]
    if count is not None:
        left.append(ft.Container(tx(str(count), 12, "s", TEXT), bgcolor=SURFACE_2, border_radius=9, height=18,
                                 padding=ft.Padding.symmetric(horizontal=7), alignment=ft.Alignment.CENTER))
    return ft.Container(
        ft.Row([ft.Row(left, spacing=7, tight=True), ft.Container(expand=True), *([action] if action else [])],
               vertical_alignment=ft.CrossAxisAlignment.CENTER), height=40, padding=ft.Padding.only(left=2))


def reason(text, color=MUTED):
    """Why the button above/below is disabled: a greyed control always comes with its reason."""
    return ft.Container(tx(text, 13.5, "r", color, align=ft.TextAlign.CENTER), alignment=ft.Alignment.CENTER,
                        padding=ft.Padding.only(bottom=2))
