"""The wallet (home), the empty wallet (first launch), "add a card", restore, settings and help."""
import flet as ft

from fake import GATEWAY_HOST, plural, t
from kit import (
    AMBER, BG, FAINT, GREEN, INK, INK_MUTED, LINE, MUTED, PAPER, RED, STRIP, SURFACE, SURFACE_2, TEXT, WHITE,
    action_row, alpha, button, cap, card_size, card_tag, dashed_box, field, gap, link, mini_card, mono, notice,
    panel, paper, pass_card, round_icon, rows_panel, segmented, short_uid, tx,
)
from shell import bar, reason, scaffold, section, title


# ------------------------------------------------------------------ wallet (home)

def review_pill():
    return ft.Container(
        ft.Row([tx(t("Review"), 15, "s", PAPER), ft.Icon(ft.Icons.ARROW_FORWARD, size=16, color=PAPER)], spacing=6,
               tight=True),
        bgcolor=INK, border_radius=18, height=36, padding=ft.Padding.only(left=14, right=12))


def home_ticket(app, request):
    """A pending request as a paper ticket, on top of the wallet."""
    card = app.S.card(request["card"])
    count = len(request["recordings"])
    content = ft.Column([
        ft.Row([cap("%s · %s" % (t("Request"), t(request["received"])), INK_MUTED), ft.Container(expand=True)]),
        tx(plural(count, "A claimant asks to decrypt 1 recording", "A claimant asks to decrypt {n} recordings"),
           18.5, "s", INK, height=1.18),
        tx(t("“{text}”", text=t(request["description"])), 14.5, "r", INK_MUTED, lines=2, height=1.25),
        gap(2),
        ft.Row([tx(t("for"), 13.5, "r", INK_MUTED), ft.Container(card_tag(card), expand=True), review_pill()],
               spacing=6, vertical_alignment=ft.CrossAxisAlignment.CENTER),
    ], spacing=5, tight=True)
    return paper(content, card, on_click=lambda e: app.go("/requests/" + request["id"]))


def ticket_stack(app, pending):
    """The first ticket in full, the others as edges under it, like stacked notifications."""
    controls = [home_ticket(app, pending[0])]
    shades = ["#C8C3B5", "#96928A"]
    for index in range(min(len(pending) - 1, 2)):
        controls.append(ft.Container(
            height=9, bgcolor=shades[index], margin=ft.Margin.symmetric(horizontal=14 * (index + 1)),
            border_radius=ft.BorderRadius.only(bottom_left=12, bottom_right=12),
            on_click=lambda e: app.go("/requests")))
    return ft.Column(controls, spacing=0, tight=True, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)


def slip(icon, color, heading, text, action=None, on_click=None, kind="primary"):
    """One "next step" for a card: a sentence and at most one button."""
    controls = [ft.Row([
        ft.Container(ft.Icon(icon, color=color, size=22), width=40, height=40, border_radius=20,
                     bgcolor=alpha(color, 0.14), alignment=ft.Alignment.CENTER),
        ft.Column([tx(heading, 16.5, "s", TEXT, height=1.2), tx(text, 14.5, "r", MUTED, height=1.3)], spacing=3,
                  tight=True, expand=True)], spacing=12, vertical_alignment=ft.CrossAxisAlignment.START)]
    if action:
        controls.append(ft.Row([ft.Container(expand=True), button(action, on_click, kind=kind, height=48)]))
    return ft.Container(ft.Column(controls, spacing=10, tight=True), bgcolor=SURFACE, border_radius=18, padding=14,
                        border=ft.Border.all(1, alpha(color, 0.40)))


def usb_slip(app, card):
    return slip(ft.Icons.USB_OFF, AMBER, t("Your USB key is not connected"),
                t("Plug in “{label}” with an OTG adapter, then retry. Your keys never left the key.",
                  label=card["device"]),
                t("Retry"), lambda e: app.toast(t("Not connected")))


def card_stack(app, width, height):
    """Cards overlap like in a wallet: each one shows its header strip, the front card shows everything."""
    session = app.S
    order = list(reversed(session.cards))  # Back of the wallet first, front card last (drawn on top)
    controls = []
    for index, card in enumerate(order):
        control = pass_card(card, width, height, offline=session.offline,
                            on_click=lambda e, card_id=card["id"]: app.open_card(card_id))
        control.top, control.left = index * STRIP, 0
        controls.append(control)
    return ft.Stack(controls, width=width, height=(len(order) - 1) * STRIP + height,
                    clip_behavior=ft.ClipBehavior.NONE)


def wallet(app):
    session = app.S
    if not session.cards:
        return welcome(app)
    width, height = card_size(app.col_w)
    pending = session.pending()
    front = session.cards[0]
    header = ft.Row([
        ft.Column([tx(t("Wallet"), 32, "b", TEXT, height=1.05), tx(t("Key Guardian cards"), 14.5, "r", MUTED)],
                  spacing=2, tight=True, expand=True),
        round_icon(ft.Icons.ADD, t("Add a card"), lambda e: app.go("/add")),
        round_icon(ft.Icons.SETTINGS_OUTLINED, t("Settings"), lambda e: app.go("/settings")),
    ], spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER)
    body = [gap(14), header, gap(10)]

    if session.offline:
        body += [gap(6), slip(ft.Icons.WIFI_OFF, MUTED, t("Can't reach the gateway"),
                              t("Showing what was known {time}.", time=t("2 hours ago")), t("Retry"),
                              lambda e: app.toast(t("Can't reach the gateway")), kind="secondary")]
    elif pending:
        body += [section(t("WAITING FOR YOUR DECISION"), len(pending),
                         link(t("See all"), lambda e: app.go("/requests"), color=TEXT)),
                 ticket_stack(app, pending)]
    elif not front["connected"]:
        body += [gap(6), usb_slip(app, front),
                 ft.Row([link(t("Use another card"), lambda e: app.go("/add"), color=TEXT, icon=ft.Icons.STYLE_OUTLINED)],
                        alignment=ft.MainAxisAlignment.CENTER)]
    elif not front["published"]:
        body += [gap(6), slip(ft.Icons.ERROR_OUTLINE, AMBER, t("This card is not published yet"),
                              t("Nobody can choose you as Key Guardian until you publish it."), t("Publish"),
                              lambda e: app.go("/card/%s/publish" % front["id"]))]
    else:
        body += [gap(6), ft.Container(
            ft.Row([ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINE, color=GREEN, size=24),
                    ft.Column([tx(t("Nothing is waiting for you"), 16.5, "s", TEXT),
                               tx(t("You will be asked here when someone needs your approval to decrypt recordings."),
                                  14.5, "r", MUTED, height=1.3)], spacing=3, tight=True, expand=True)],
                   spacing=12, vertical_alignment=ft.CrossAxisAlignment.START),
            border=ft.Border.all(1, LINE), border_radius=18, padding=14)]

    body += [gap(14), section(t("MY CARDS"), len(session.cards)), gap(4),
             ft.Row([card_stack(app, width, height)], alignment=ft.MainAxisAlignment.CENTER), gap(10)]
    checked = t("Checked {time}", time=t("2 hours ago")) if session.offline else t("Checked just now")
    body += [ft.Row([ft.Container(width=8, height=8, border_radius=4, bgcolor=MUTED if session.offline else GREEN),
                     ft.Container(tx("%s · %s" % (checked, GATEWAY_HOST), 13.5, "r", MUTED, lines=2), expand=True),
                     round_icon(ft.Icons.REFRESH, t("Refresh"), lambda e: app.toast(t("Checked just now")),
                                bg="transparent", color=MUTED)],
                    spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER),
             ft.Row([link(t("How Key Guardian cards work"), lambda e: app.go("/help"), icon=ft.Icons.HELP_OUTLINE)],
                    alignment=ft.MainAxisAlignment.CENTER),
             gap(12)]
    return scaffold(app, body)


# ------------------------------------------------------------------ empty wallet (first launch)

def language_switch(app, width=132):
    return ft.Container(segmented([("en", "EN"), ("fr", "FR")], app.S.lang, app.set_language), width=width)


def welcome(app):
    width, height = card_size(app.col_w)
    create = lambda e: app.start_wizard()
    slot = ft.Stack([
        ft.Container(width=width - 56, height=height, border_radius=22, border=ft.Border.all(1.2, "#23262F"),
                     left=28, top=0),
        ft.Container(width=width - 28, height=height, border_radius=22, border=ft.Border.all(1.2, "#343843"),
                     bgcolor=BG, left=14, top=14),
        ft.Container(
            ft.Stack([dashed_box(width, height, color=MUTED),
                      ft.Container(ft.Column([
                          ft.Container(ft.Icon(ft.Icons.ADD, color=BG, size=30), width=56, height=56,
                                       border_radius=28, bgcolor=TEXT, alignment=ft.Alignment.CENTER),
                          tx(t("Your first Guardian card"), 17.5, "s", TEXT),
                          tx(t("Tap to create it"), 14.5, "r", MUTED)],
                          spacing=6, tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                          alignment=ft.Alignment.CENTER, width=width, height=height)]),
            width=width, height=height, bgcolor=BG, border_radius=22, left=0, top=28, on_click=create),
    ], width=width, height=height + 28)
    top = ft.Row([ft.Icon(ft.Icons.SHIELD, color=TEXT, size=20), tx("Witness Angel", 16.5, "s", TEXT),
                  ft.Container(expand=True), language_switch(app)], spacing=8,
                 vertical_alignment=ft.CrossAxisAlignment.CENTER)
    body = [gap(10), top, gap(26), ft.Row([slot], alignment=ft.MainAxisAlignment.CENTER), gap(26),
            title(t("Become a Key Guardian"),
                  t("As a Key Guardian, you help protect recordings: nobody can decrypt them without your approval."),
                  size=30),
            gap(8),
            tx(t("Your keys live on a card in this wallet, locked by your passphrase."), 15.5, "r", MUTED,
               height=1.35),
            gap(12)]
    bottom = [button(t("Create my first card"), create, icon=ft.Icons.ADD),
              button(t("Restore from a backup"), lambda e: app.go("/restore"), kind="secondary"),
              link(t("I already have one, on a USB key or in a folder"), lambda e: app.go("/add"), size=14.5)]
    return scaffold(app, body, bottom=bottom)


# ------------------------------------------------------------------ add a card

def add_card(app):
    recommended = ft.Container(tx(t("Recommended"), 12, "s", "#04261A"), bgcolor=GREEN, border_radius=9,
                               padding=ft.Padding.symmetric(horizontal=7, vertical=1))
    found = ft.Container(
        padding=ft.Padding.symmetric(horizontal=14, vertical=11),
        content=ft.Row([
            ft.Container(ft.Icon(ft.Icons.FOLDER_OUTLINED, color=TEXT, size=20), width=36, height=36,
                         border_radius=18, bgcolor=alpha(TEXT, 0.12), alignment=ft.Alignment.CENTER),
            ft.Column([tx("Paul Durand", 16.5, "m", TEXT, lines=1),
                       tx("%s Documents/WitnessAngel · ID %s" % (t("Folder"), "…77c0e1b2"), 13.5, "r", MUTED)],
                      spacing=1, tight=True, expand=True),
            button(t("Add"), lambda e: app.toast(t("Add to wallet") + " " + t("(simulated)")),
                   kind="secondary", height=48, size=15)], spacing=12))
    body = [gap(8), title(t("Add a card")), gap(18),
            rows_panel(
                action_row(ft.Icons.ADD_CARD, t("Create a new card"), t("Generate your keys, protected by a passphrase"),
                           lambda e: app.start_wizard(), badge=recommended),
                action_row(ft.Icons.RESTORE, t("Restore from a backup"), t("Use a ZIP archive exported earlier"),
                           lambda e: app.go("/restore"))),
            gap(10), section(t("FOUND NEARBY"), 1),
            rows_panel(
                found,
                action_row(ft.Icons.USB, "%s · SANDISK" % t("USB key"),
                           "%s. %s" % (t("Empty"), t("Create or restore a card here")),
                           lambda e: app.start_wizard("usb")),
                action_row(ft.Icons.FOLDER_OPEN, t("Choose another folder…"), None,
                           lambda e: app.toast(t("System folder picker (simulated)"))),
                action_row(ft.Icons.REFRESH, t("Rescan"), None, lambda e: app.toast(t("Rescan")), chevron=False)),
            gap(16)]
    return scaffold(app, body, top=bar(app, back="/"))


# ------------------------------------------------------------------ restore from a backup (import)

BACKUP_FILES = [("authenticator_helene_martin_20260604.zip", "4 Jun 2026 · 6 kB"),
                ("authenticator_alice_martin_20261119.zip", "19 Nov 2026 · 6 kB")]


def restore(app, step):
    session = app.S
    if step == "done":
        card = session.card("usb-b")
        if card:  # The restored card is now plugged in (also when this screen is opened by its URL)
            card.update(connected=True, last_seen="", checked="never")
        width, height = card_size(app.col_w)
        body = [gap(18)]
        if card:
            body += [ft.Row([pass_card(card, width, height)], alignment=ft.MainAxisAlignment.CENTER), gap(24)]
        body += [ft.Row([ft.Icon(ft.Icons.CHECK_CIRCLE, color=GREEN, size=26),
                         tx(t("Backup restored"), 28, "b", TEXT)], spacing=10),
                 gap(8),
                 tx(t("Your card is back in the wallet. Check that you still know its passphrase."), 15.5, "r", MUTED,
                    height=1.35)]
        bottom = [button(t("Check my passphrase"), lambda e: app.go("/card/usb-b/check")),
                  button(t("Continue"), lambda e: app.go("/"), kind="secondary")]
        return scaffold(app, body, bottom=bottom)
    if step == "where":
        def option(icon, heading, sub, selected=False, disabled=False):
            color = FAINT if disabled else TEXT
            return ft.Container(
                padding=14, border_radius=16, bgcolor=SURFACE,
                border=ft.Border.all(1.5, TEXT if selected else LINE),
                content=ft.Row([
                    ft.Container(ft.Icon(icon, color=color, size=20), width=36, height=36, border_radius=18,
                                 bgcolor=alpha(color, 0.12), alignment=ft.Alignment.CENTER),
                    ft.Column([tx(heading, 16.5, "m", color),
                               ft.Row(([ft.Icon(ft.Icons.BLOCK, size=14, color=FAINT)] if disabled else []) +
                                      [tx(sub, 13.5, "r", MUTED)], spacing=5, tight=True)],
                              spacing=2, tight=True, expand=True),
                    ft.Icon(ft.Icons.RADIO_BUTTON_CHECKED if selected else ft.Icons.RADIO_BUTTON_UNCHECKED,
                            color=TEXT if selected else (LINE if disabled else FAINT), size=24)], spacing=12))
        chosen = ft.Container(
            ft.Row([ft.Icon(ft.Icons.FOLDER_ZIP_OUTLINED, color=TEXT, size=20),
                    ft.Container(mono(BACKUP_FILES[0][0], 12, TEXT, lines=1), expand=True)], spacing=10),
            bgcolor=SURFACE_2, border_radius=12, padding=ft.Padding.symmetric(horizontal=12, vertical=12))
        body = [gap(8), title(t("Where to restore it"), t("Only empty places can receive a restored card.")), gap(14),
                chosen, gap(14),
                option(ft.Icons.SMARTPHONE, t("On this phone"), t("Already holds a card"), disabled=True), gap(10),
                option(ft.Icons.USB, "%s · SANDISK" % t("USB key"), t("Empty"), selected=True), gap(10),
                option(ft.Icons.FOLDER_OPEN, t("Another folder…"), t("Pick one with the system file picker")),
                gap(16)]

        def run(e):
            card = session.card("usb-b")
            if card:
                card.update(connected=True, last_seen="", checked="never")
            app.go("/restore/done")
        return scaffold(app, body, top=bar(app, back="/restore", close="/"),
                        bottom=[button(t("Restore card"), run)])
    files = [action_row(ft.Icons.FOLDER_ZIP_OUTLINED, name, t(sub), lambda e: app.go("/restore/where"))
             for name, sub in BACKUP_FILES]
    for row in files:  # File names are long: let them use a monospace, smaller face
        row.content.controls[1].controls[0] = mono(row.content.controls[1].controls[0].value, 12.5, TEXT, lines=2)
    body = [gap(8), title(t("Choose a backup"), t("A ZIP archive exported earlier by this app.")), gap(18),
            button(t("Browse files…"), lambda e: app.toast(t("System file picker (simulated)")), kind="secondary",
                   icon=ft.Icons.FOLDER_OPEN),
            gap(10), section(t("IN YOUR DOWNLOADS"), len(files)), rows_panel(*files), gap(16)]
    return scaffold(app, body, top=bar(app, back="/add" if session.cards else "/", close="/"))


# ------------------------------------------------------------------ settings

def settings(app):
    session = app.S
    result = ft.Row([ft.Icon(ft.Icons.CHECK_CIRCLE, color=GREEN, size=18), tx(t("Gateway reachable"), 14.5, "m", TEXT)],
                    spacing=6, visible=session.tested)

    def test(e):
        session.tested = True
        result.visible = True
        app.page.update()

    def toggle(name):
        def handler(e):
            setattr(session, name, bool(e.control.value))
        return handler

    def switch_row(heading, sub, name):
        return ft.Container(
            padding=ft.Padding.symmetric(horizontal=14, vertical=11),
            content=ft.Row([ft.Column([tx(heading, 16.5, "m", TEXT), tx(sub, 13.5, "r", MUTED, height=1.3)],
                                      spacing=2, tight=True, expand=True),
                            ft.Switch(value=getattr(session, name), on_change=toggle(name), active_color=BG,
                                      active_track_color=GREEN)],
                           spacing=12, vertical_alignment=ft.CrossAxisAlignment.CENTER))

    def info_row(label, value):
        return ft.Container(padding=ft.Padding.symmetric(horizontal=14, vertical=14), content=ft.Row(
            [tx(label, 15.5, "r", MUTED), ft.Container(tx(value, 15.5, "m", TEXT, align=ft.TextAlign.RIGHT),
                                                       expand=True)], spacing=12))

    def set_url(e):
        session.gateway_url = e.control.value
        session.tested = False
        result.visible = False
        app.page.update()

    body = [gap(8), title(t("Settings")), gap(8),
            section(t("LANGUAGE")),
            segmented([("en", "English"), ("fr", "Français")], session.lang, app.set_language),
            gap(8), section(t("GATEWAY")),
            panel(field(t("Gateway URL"), session.gateway_url, mono_text=True, on_change=set_url,
                        keyboard_type=ft.KeyboardType.URL, multiline=True, min_lines=1, max_lines=3),
                  gap(10),
                  ft.Row([button(t("Test connection"), test, kind="secondary", height=48, size=15),
                          ft.Container(result, expand=True)], spacing=12),
                  padding=14),
            gap(10),
            panel(switch_row(t("Check status automatically"), t("Looks for new requests when you open the wallet"),
                             "auto_check")),
            gap(8), section(t("WALLET")),
            panel(switch_row(t("Remember unplugged cards"),
                             t("Keeps a greyed card for a USB key that is not connected. Only its name and ID are "
                               "remembered, never a secret."), "remember_ghosts")),
            gap(8), section(t("ABOUT")),
            rows_panel(action_row(ft.Icons.HELP_OUTLINE, t("Help"), t("How Key Guardian cards work"),
                                  lambda e: app.go("/help")),
                       info_row(t("App version"), "Authenticator v1.5 (prototype)"),
                       info_row(t("Licence"), "GNU GPL v2+"),
                       info_row(t("Website"), "witnessangel.com")),
            gap(20)]
    return scaffold(app, body, top=bar(app, back="/"))


# ------------------------------------------------------------------ help

HELP = [
    ("What is a Guardian card?",
     "It is your authenticator: a set of keys kept on your phone or on a USB key and locked by your passphrase. "
     "Recorders encrypt their recordings so that they can only be opened with the approval of their Key Guardians."),
    ("What happens when I approve a request?",
     "Your passphrase unlocks your keys on this phone. The app decrypts the small keys of the requested recordings "
     "and re-encrypts them for the requester. Your passphrase and private keys are never sent."),
    ("Why publish a card?",
     "Publishing sends your name, your Guardian ID and your public keys to the gateway, so that people can choose "
     "you as Key Guardian. Until then, nobody can send you a request."),
    ("What if I lose my phone or my USB key?",
     "Restore your card from a backup (a ZIP archive) on another device, with the same passphrase. Without a backup, "
     "the recordings that rely on you may never be decrypted."),
    ("What does a greyed card mean?",
     "The USB key that holds it is not plugged in. The wallet only remembers its name and ID: plug the key in to use "
     "the card again."),
]
GLOSSARY = [("Card", "An authenticator: your keys and their public identity."),
            ("Key Guardian", "The person who holds a card and answers requests."),
            ("Gateway", "The online registry that relays publications and requests."),
            ("Request", "Someone asking for your approval to decrypt recordings.")]


def help_screen(app, opened=(0, 1)):
    def topic(index, question, answer):
        answer_text = ft.Container(tx(t(answer), 15, "r", MUTED, height=1.4),
                                   padding=ft.Padding.only(left=16, right=16, bottom=14), visible=index in opened)
        icon = ft.Icon(ft.Icons.REMOVE if index in opened else ft.Icons.ADD, color=MUTED, size=22)

        def toggle(e):
            answer_text.visible = not answer_text.visible
            icon.icon = ft.Icons.REMOVE if answer_text.visible else ft.Icons.ADD
            app.page.update()
        head = ft.Container(ft.Row([ft.Container(tx(t(question), 16.5, "s", TEXT, height=1.2), expand=True), icon],
                                   spacing=10), padding=ft.Padding.symmetric(horizontal=16, vertical=15),
                            on_click=toggle)
        return panel(head, answer_text)

    body = [gap(8), title(t("Help")), gap(16)]
    for index, (question, answer) in enumerate(HELP):
        body += [topic(index, question, answer), gap(8)]
    body += [gap(2), section(t("GLOSSARY"))]
    rows = []
    for index, (term, meaning) in enumerate(GLOSSARY):
        if index:
            rows.append(ft.Container(height=1, bgcolor=LINE, margin=ft.Margin.only(left=16)))
        rows.append(ft.Container(ft.Column([tx(t(term), 15.5, "s", TEXT), tx(t(meaning), 14.5, "r", MUTED, height=1.3)],
                                           spacing=2, tight=True),
                                 padding=ft.Padding.symmetric(horizontal=16, vertical=12)))
    body += [panel(*rows), gap(20)]
    return scaffold(app, body, top=bar(app, back="/"))
