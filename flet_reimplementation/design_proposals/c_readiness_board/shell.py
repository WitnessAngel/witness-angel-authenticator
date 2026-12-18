"""Navigation shell of the Readiness board: a tab bar with badges on narrow screens, a navy rail on
wide ones, plus the keyring lanes that every screen of the shell can show."""
import flet as ft

from fake_data import T, ring_states, score, todo_count
from ui_kit import (
    INK, INK_SOFT, PAPER, CARD, LINE, LINE_STRONG, TEXT, BODY, MUTED, ON_INK, ON_INK_SOFT, SIGNAL, TONES, W5, W6, W7,
    W8, CENTER, START, STRETCH, ELLIPSIS, txt, h1, muted, label, ring, icon_btn,
)

AUTO = ft.ScrollMode.AUTO


def _badge(count):
    if not count:
        return None
    return ft.Badge(label=str(count), bgcolor=SIGNAL, text_color=INK, text_style=ft.TextStyle(size=10, weight=W8))


def nav_items(A):
    keyring = A.S.current
    todo = todo_count(keyring) if keyring else 0
    pending = len(keyring.pending) if keyring else 0
    return [
        ("board", "/board", ft.Icons.SPACE_DASHBOARD_OUTLINED, ft.Icons.SPACE_DASHBOARD, T("Board", "Tableau"), todo),
        ("requests", "/requests", ft.Icons.INBOX_OUTLINED, ft.Icons.INBOX, T("Requests", "Demandes"), pending),
        ("keyrings", "/keyrings", ft.Icons.KEY_OUTLINED, ft.Icons.KEY, T("Keyrings", "Trousseaux"), 0),
    ]


def tab_bar(A, active):
    items = nav_items(A) + [("more", "/more", ft.Icons.MORE_HORIZ, ft.Icons.MORE_HORIZ, T("More", "Plus"), 0)]

    def one(key, route, icon, icon_selected, text, count):
        on = key == active
        return ft.Container(
            expand=True, on_click=lambda e: A.go(route), padding=ft.Padding.symmetric(vertical=7),
            content=ft.Column(spacing=3, tight=True, horizontal_alignment=CENTER, controls=[
                ft.Container(ft.Icon(icon_selected if on else icon, size=22, color=INK if on else MUTED,
                                     badge=_badge(count)),
                             bgcolor=TONES["info"][1] if on else None, border_radius=999,
                             padding=ft.Padding.symmetric(horizontal=18, vertical=4)),
                ft.Text(text, size=11.5, weight=W7 if on else W5, color=INK if on else MUTED)]))

    return ft.Container(ft.Row([one(*item) for item in items], spacing=0), bgcolor=CARD,
                        border=ft.Border.only(top=ft.BorderSide(1, LINE)),
                        padding=ft.Padding.symmetric(horizontal=6))


def logo(size=40):
    return ft.Container(ft.Icon(ft.Icons.SHIELD, size=size * 0.58, color=INK), width=size, height=size,
                        border_radius=size * 0.3, bgcolor=SIGNAL, alignment=ft.Alignment.CENTER)


def rail(A, active):
    def one(key, route, icon, icon_selected, text, count):
        on = key == active
        return ft.Container(
            width=78, on_click=lambda e: A.go(route), border_radius=16, bgcolor=INK_SOFT if on else None,
            padding=ft.Padding.symmetric(vertical=10),
            content=ft.Column(spacing=4, tight=True, horizontal_alignment=CENTER, controls=[
                ft.Icon(icon_selected if on else icon, size=24, color=ON_INK if on else ON_INK_SOFT,
                        badge=_badge(count)),
                ft.Text(text, size=11.5, weight=W7 if on else W5, color=ON_INK if on else ON_INK_SOFT)]))

    def language(code):
        on = A.S.lang == code
        return ft.Container(ft.Text(code.upper(), size=11.5, weight=W8 if on else W5, color=INK if on else ON_INK_SOFT),
                            bgcolor=SIGNAL if on else None, border_radius=8, on_click=lambda e: A.set_language(code),
                            padding=ft.Padding.symmetric(horizontal=8, vertical=4))

    bottom = [("settings", "/settings", ft.Icons.SETTINGS_OUTLINED, ft.Icons.SETTINGS, T("Settings", "Réglages"), 0),
              ("help", "/help", ft.Icons.HELP_OUTLINE, ft.Icons.HELP, T("Help", "Aide"), 0)]
    return ft.Container(
        width=96, bgcolor=INK, padding=ft.Padding.symmetric(vertical=20, horizontal=9),
        content=ft.Column(spacing=6, horizontal_alignment=CENTER, controls=[
            logo(), ft.Container(height=14),
            *[one(*item) for item in nav_items(A)],
            ft.Container(expand=True),
            *[one(*item) for item in bottom],
            ft.Container(height=6),
            ft.Row([language("en"), language("fr")], spacing=2, tight=True)]))


def shell(A, active, content, scroll=True, docked=None, tabs=True):
    """Wrap a screen with the navigation. `content` scrolls unless the screen manages its own scrolling."""
    inner = content
    if scroll:
        inner = A.scroller = ft.Column([content], scroll=AUTO, expand=True, spacing=0, horizontal_alignment=STRETCH)
    if A.narrow:
        parts = [ft.Container(inner, expand=True)]
        if docked is not None:
            parts.append(docked)
        if tabs:
            parts.append(tab_bar(A, active))
        return ft.Column(parts, spacing=0, expand=True, horizontal_alignment=STRETCH)
    main = ft.Container(inner, expand=True)
    if docked is not None:
        main = ft.Column([main, docked], spacing=0, expand=True, horizontal_alignment=STRETCH)
    return ft.Row([rail(A, active), main], spacing=0, expand=True, vertical_alignment=STRETCH)


def page_head(A, title, subtitle=None, actions=(), back=None):
    """Title row of a screen (the narrow one carries the Back arrow of pushed pages)."""
    texts = [h1(title, size=22 if A.narrow else 26)]
    if subtitle:
        texts.append(muted(subtitle, size=13))
    row = []
    if back:
        row.append(icon_btn(ft.Icons.ARROW_BACK, T("Back", "Retour"), lambda e: A.go(back), color=TEXT, size=22))
    row.append(ft.Column(texts, spacing=2, tight=True, expand=True))
    row.extend(actions)
    return ft.Row(row, spacing=8, vertical_alignment=CENTER)


def pad(A, control, top=0, bottom=0):
    side = 16 if A.narrow else 0
    return ft.Container(control, padding=ft.Padding.only(left=side, right=side, top=top, bottom=bottom))


def page_body(A, sections, spacing=14, max_width=None, bottom=32):
    """Vertical stack of the sections of a screen, with the page margins of the current layout."""
    column = ft.Column(sections, spacing=spacing, horizontal_alignment=STRETCH)
    if A.narrow:
        return ft.Container(column, padding=ft.Padding.only(top=14, bottom=24))
    if max_width:
        max_width = min(max_width, (A.page.width or 1280) - 96)  # 96 = the rail
    box = ft.Container(column, padding=ft.Padding.only(left=32, right=32, top=26, bottom=bottom), width=max_width)
    return ft.Row([box], alignment=ft.MainAxisAlignment.START) if max_width else box


# ---------------------------------------------------------------- keyring lanes

KIND_ICONS = {"device": ft.Icons.SMARTPHONE, "usb": ft.Icons.USB, "folder": ft.Icons.FOLDER_OUTLINED}


def lane_status(keyring):
    if not keyring.connected:
        return T("Not connected", "Non branchée")
    text = T("{n}/4 ready", "{n}/4 prêt").format(n=score(keyring))
    pending = len(keyring.pending)
    if pending:
        text += " · " + (T("1 request", "1 demande") if pending == 1 else
                         T("{n} requests", "{n} demandes").format(n=pending))
    return text


def lane_pill(A, keyring, width):
    selected = keyring.key == A.S.current_key
    if keyring.connected:
        center = ft.Text(str(score(keyring)), size=13, weight=W8, color=TEXT)
    else:
        center = ft.Icon(ft.Icons.USB_OFF, size=15, color=MUTED)
    place = keyring.place if keyring.drive or keyring.kind != "usb" else "USB " + keyring.label

    def select(e):
        A.S.current_key = keyring.key
        A.render()

    return ft.Container(
        width=width, height=76, padding=ft.Padding.symmetric(horizontal=12, vertical=10), border_radius=16,
        on_click=select,
        bgcolor=CARD if selected else None, border=ft.Border.all(1.5, INK if selected else LINE_STRONG),
        content=ft.Row(spacing=10, vertical_alignment=CENTER, controls=[
            ring(40, ring_states(keyring), stroke=5, center=center),
            ft.Column(spacing=1, tight=True, expand=True, controls=[
                ft.Text(keyring.owner, size=13, weight=W7, color=TEXT, max_lines=1, overflow=ELLIPSIS),
                ft.Row([ft.Icon(KIND_ICONS[keyring.kind], size=13, color=MUTED),
                        ft.Text(place, size=11.5, color=MUTED, max_lines=1, overflow=ELLIPSIS, expand=True)],
                       spacing=3),
                ft.Text(lane_status(keyring), size=11.5, weight=W6, max_lines=1, overflow=ELLIPSIS,
                        color=TONES["warn"][0] if (keyring.connected and (score(keyring) < 4 or keyring.pending))
                        else (MUTED if not keyring.connected else TONES["ok"][0]))])]))


def lanes_strip(A):
    """The keyrings side by side: each one is a lane with its own readiness ring; tap to switch."""
    narrow = A.narrow
    pills = [lane_pill(A, keyring, 196 if narrow else 248) for keyring in A.S.keyrings]
    if narrow:
        add = ft.Container(ft.Icon(ft.Icons.ADD, size=22, color=INK), width=52, height=76, border_radius=16,
                           border=ft.Border.all(1.5, LINE_STRONG), alignment=ft.Alignment.CENTER,
                           tooltip=T("Add a keyring", "Ajouter un trousseau"), on_click=lambda e: A.go("/keyrings/add"))
        strip = ft.Row([ft.Container(width=6), *pills, add, ft.Container(width=6)], spacing=10,
                       scroll=ft.ScrollMode.HIDDEN)
        # Keep the selected lane in view (with a peek of the one before it)
        count = len(pills)
        index = next((i for i, keyring in enumerate(A.S.keyrings) if keyring.key == A.S.current_key), 0)
        overflow = 64 + 196 * count + 10 * (count + 2) - (A.page.width or 400)
        offset = min(16 + index * 206 - 44, overflow)
        if index and offset > 0:
            A.after_render.append((strip, {"offset": offset}))
        return strip
    add = ft.Container(
        ft.Row([ft.Icon(ft.Icons.ADD, size=20, color=INK),
                ft.Text(T("Add a keyring", "Ajouter"), size=13, weight=W6, color=INK)], spacing=6,
               tight=True, alignment=ft.MainAxisAlignment.CENTER),
        width=176, height=76, border_radius=16, border=ft.Border.all(1.5, LINE_STRONG), alignment=ft.Alignment.CENTER,
        on_click=lambda e: A.go("/keyrings/add"))
    return ft.Row([*pills, add], spacing=12, wrap=True, run_spacing=10)
