"""Keyrings side by side, settings, the "More" menu of narrow screens, the danger zone and help."""
import flet as ft

from fake_data import T, D, GATEWAY_URL, GATEWAY_HOST, steps, score, ring_states
from shell import shell, page_head, page_body, pad, KIND_ICONS, lane_status
from screens_flow import language_switch
from ui_kit import (
    INK, PAPER, PAPER_DEEP, CARD, LINE, LINE_STRONG, TEXT, BODY, MUTED, LINK, TONES, W5, W6, W7, W8, CENTER, START,
    STRETCH, ELLIPSIS, txt, h1, h2, muted, label, mono, ring, chip, glyph, avatar, card, note, kv, divider,
    icon_text, btn, icon_btn, field, Tile, TileGroup,
)


# ---------------------------------------------------------------- keyrings

def _lane_rows(keyring):
    states = {s["id"]: s for s in steps(keyring)}
    verified = keyring.verified_days
    values = {
        "created": ("Created", D(keyring.created)),
        "passphrase": ("Passphrase", "Never verified" if verified is None else
                       ("Today" if verified == 0 else "%d days ago" % verified)),
        "backup": ("Backup", D(keyring.backup) if keyring.backup else "None yet"),
        "publish": ("Published", "Yes" if keyring.published else "Not yet"),
    }
    rows = []
    for step_id, (name, value) in values.items():
        step = states[step_id]
        done = step["state"] == "done"
        rows.append(ft.Row([glyph(step["state"] if keyring.connected else "later", step["index"], size=24),
                            ft.Text(name, size=13, weight=W6, color=TEXT, expand=True),
                            ft.Text(value, size=12.5, color=MUTED if done else TONES["warn"][0],
                                    weight=None if done else W6)], spacing=10, vertical_alignment=CENTER))
    return rows


def keyring_lane(A, keyring):
    current = keyring.key == A.S.current_key
    if keyring.connected:
        center = ft.Text("%d/4" % score(keyring), size=14, weight=W8, color=TEXT)
    else:
        center = ft.Icon(ft.Icons.USB_OFF, size=20, color=MUTED)
    place = keyring.place if (keyring.drive or keyring.kind != "usb") else "USB key"
    if keyring.label:
        place += " (%s)" % keyring.label

    def open_board(e):
        A.S.current_key = keyring.key
        A.go("/board")

    def destroy(e):
        A.S.current_key = keyring.key
        A.go("/danger")

    def backup(e):
        A.S.current_key = keyring.key
        A.go("/board/backup")

    def retry(e):
        keyring.connected = True
        A.toast("USB key “%s” found" % keyring.label)
        A.render()

    head = [ring(58, ring_states(keyring), stroke=6, center=center),
            ft.Column([ft.Text(keyring.owner, size=15, weight=W7, color=TEXT, max_lines=1, overflow=ELLIPSIS),
                       ft.Row([ft.Icon(KIND_ICONS[keyring.kind], size=14, color=MUTED),
                               ft.Text(place, size=12.5, color=MUTED, max_lines=1, overflow=ELLIPSIS, expand=True)],
                              spacing=4),
                       muted("ID " + keyring.uid_tail, size=12)], spacing=2, tight=True, expand=True)]
    pending = len(keyring.pending)
    if not keyring.connected:
        duty = note("Not connected · last seen %s" % keyring.last_seen, "mute", ft.Icons.USB_OFF)
        actions = [btn("Retry", retry, kind="secondary", small=True, icon=ft.Icons.REFRESH)]
    else:
        if pending:
            duty = icon_text(ft.Icons.INBOX, "%d requests waiting" % pending if pending > 1 else "1 request waiting",
                             color=TONES["warn"][0], size=13)
        elif keyring.published:
            duty = icon_text(ft.Icons.INBOX_OUTLINED, "No pending request", size=13)
        else:
            duty = icon_text(ft.Icons.LOCK_OUTLINE, "No requests until published", size=13)
        actions = [btn("Open board", open_board, kind="secondary" if current else "primary", small=True),
                   btn("Back up", backup, kind="ghost-ink", small=True), ft.Container(expand=True),
                   icon_btn(ft.Icons.DELETE_OUTLINE, "Destroy this keyring…", destroy, color=TONES["bad"][0])]
    marker = [chip("Current", "info")] if current else []
    return ft.Container(
        bgcolor=CARD, border_radius=22, padding=16, border=ft.Border.all(1.5, INK if current else LINE),
        content=ft.Column(spacing=12, horizontal_alignment=STRETCH, controls=[
            ft.Row(head, spacing=12, vertical_alignment=CENTER),
            ft.Row([*marker, muted(lane_status(keyring), size=12.5)], spacing=8, vertical_alignment=CENTER),
            divider(),
            ft.Container(ft.Column(_lane_rows(keyring), spacing=9), opacity=1 if keyring.connected else 0.55),
            divider(), duty,
            ft.Row(actions, spacing=4, vertical_alignment=CENTER)]))


def _add_option(A, icon, title, subtitle, route):
    return ft.Container(
        bgcolor=CARD, border_radius=14, padding=ft.Padding.symmetric(horizontal=12, vertical=10),
        border=ft.Border.all(1, LINE), on_click=lambda e: A.go(route),
        content=ft.Row([glyph("info", icon=icon, size=34),
                        ft.Column([ft.Text(title, size=13.5, weight=W7, color=TEXT), muted(subtitle, size=12)],
                                  spacing=1, tight=True, expand=True),
                        ft.Icon(ft.Icons.CHEVRON_RIGHT, size=20, color=MUTED)], spacing=10, vertical_alignment=CENTER))


def add_lane(A, highlighted=False):
    return ft.Container(
        bgcolor=PAPER_DEEP, border_radius=22, padding=16,
        border=ft.Border.all(1.5, INK if highlighted else PAPER_DEEP),
        content=ft.Column(spacing=10, horizontal_alignment=STRETCH, controls=[
            label("Add a keyring", color=TEXT),
            muted("Another place, another set of keys, its own passphrase.", size=12.5),
            _add_option(A, ft.Icons.ADD_MODERATOR_OUTLINED, "Create a new authenticator", "On this device or a USB key",
                        "/wizard/where"),
            _add_option(A, ft.Icons.RESTORE, "Restore from a backup", "From a ZIP archive", "/wizard/restore"),
            _add_option(A, ft.Icons.FOLDER_OPEN, "Open a folder or a USB key", "That already holds one",
                        "/wizard/existing"),
            ft.Row([btn("Rescan USB keys", lambda e: A.toast("Looking for USB keys…"), kind="ghost", small=True,
                        icon=ft.Icons.REFRESH)])]))


def keyrings_screen(A, path):
    adding = bool(path) and path[0] == "add"
    head = page_head(A, T("Keyrings", "Trousseaux"),
                     "Each keyring is one authenticator: a set of keys kept in one place, with its own passphrase.")
    lanes = [keyring_lane(A, keyring) for keyring in A.S.keyrings] + [add_lane(A, adding)]
    if A.narrow:
        ordered = [lanes[-1], *lanes[:-1]] if adding else lanes
        return shell(A, "keyrings", page_body(A, [pad(A, head), *[pad(A, lane) for lane in ordered]]))
    if A.wide:
        board = ft.Row([ft.Container(lane, expand=True) for lane in lanes], spacing=16, vertical_alignment=START)
    else:
        board = ft.Column([ft.Row([ft.Container(lane, expand=True) for lane in lanes[i:i + 2]], spacing=16,
                                  vertical_alignment=START) for i in range(0, len(lanes), 2)], spacing=16)
    return shell(A, "keyrings", page_body(A, [head, board], spacing=20))


# ---------------------------------------------------------------- settings

def _setting_card(title, subtitle, *controls):
    head = [ft.Text(title, size=15, weight=W7, color=TEXT)]
    if subtitle:
        head.append(muted(subtitle, size=12.5))
    return card(ft.Column([ft.Column(head, spacing=2, tight=True), *controls], spacing=12,
                          horizontal_alignment=STRETCH), padding=18)


def settings_screen(A, path):
    settings = A.S.settings
    tested = bool(path) and path[0] == "tested"
    result = ft.Container(note(T("Gateway reachable", "Passerelle joignable"), "ok"), visible=tested)

    def test(e):
        url = (gateway.value or "").strip()
        if not url.startswith("https://"):
            gateway.error = T("The gateway URL must start with https://",
                              "L'URL de la passerelle doit commencer par https://")
            result.visible = False
        else:
            gateway.error = None
            settings["gateway"] = url
            result.visible = True
        gateway.update(), result.update()

    def set_auto(e):
        settings["auto_check"] = bool(e.control.value)

    def set_recheck(e):
        settings["recheck"] = e.control.value

    gateway = field(T("Gateway URL", "URL de la passerelle"), value=settings["gateway"])
    language = _setting_card(T("Language", "Langue"),
                             T("Applied at once and remembered.", "Appliquée immédiatement et mémorisée."),
                             ft.Row([language_switch(A)]))
    gateway_card = _setting_card(
        T("Gateway", "Passerelle"),
        T("The registry where authenticators are published and requests exchanged.",
          "Le registre où les authentifieurs sont publiés et les demandes échangées."),
        gateway, ft.Row([btn(T("Test connection", "Tester la connexion"), test, kind="secondary", small=True,
                             icon=ft.Icons.WIFI_TETHERING)]), result)
    checks = _setting_card(
        T("Automatic checks", "Vérifications automatiques"), None,
        ft.Row([ft.Column([ft.Text(T("Check status automatically", "Vérifier le statut automatiquement"), size=14,
                                   weight=W6, color=TEXT),
                           muted(T("Publication and requests, at launch and when you come back to the app.",
                                   "Publication et demandes, au lancement et au retour dans l'application."))],
                          spacing=2, tight=True, expand=True),
                ft.Switch(value=settings["auto_check"], active_color=INK, on_change=set_auto)],
               vertical_alignment=CENTER),
        divider(),
        ft.Row([ft.Column([ft.Text(T("Passphrase memory check", "Contrôle de mémoire de la phrase secrète"), size=14,
                                   weight=W6, color=TEXT),
                           muted(T("How often the board asks you to prove you still remember it.",
                                   "À quel rythme le tableau vous demande de prouver que vous la connaissez."))],
                          spacing=2, tight=True, expand=True),
                ft.Dropdown(value=settings["recheck"], width=170, dense=True, border_radius=12, text_size=13,
                            border_color=LINE_STRONG, on_select=set_recheck, options=[
                                ft.DropdownOption(key="30", text=T("Every month", "Tous les mois")),
                                ft.DropdownOption(key="90", text=T("Every 3 months", "Tous les 3 mois")),
                                ft.DropdownOption(key="180", text=T("Every 6 months", "Tous les 6 mois")),
                                ft.DropdownOption(key="0", text=T("Never", "Jamais"))])],
               vertical_alignment=CENTER))
    about = _setting_card(
        T("About", "À propos"), None,
        kv([("Version", "Authenticator v2.0-proto by Witness Angel"), (T("Licence", "Licence"), "GNU GPL v2 or later"),
            (T("Website", "Site"), "witnessangel.com")], key_width=80),
        ft.Row([btn(T("Help and glossary", "Aide et glossaire"), lambda e: A.go("/help"), kind="ghost", small=True,
                    icon=ft.Icons.HELP_OUTLINE)]))
    danger = ft.Container(
        border_radius=18, padding=ft.Padding.symmetric(horizontal=18, vertical=14), bgcolor=TONES["bad"][1],
        on_click=lambda e: A.go("/danger"),
        content=ft.Row([ft.Icon(ft.Icons.DELETE_FOREVER_OUTLINED, size=22, color=TONES["bad"][0]),
                        ft.Column([ft.Text(T("Danger zone", "Zone de danger"), size=14.5, weight=W7,
                                           color=TONES["bad"][0]),
                                   ft.Text(T("Destroy the authenticator of the current keyring",
                                             "Détruire l'authentifieur du trousseau actuel"), size=12.5,
                                           color=TONES["bad"][0])], spacing=1, tight=True, expand=True),
                        ft.Icon(ft.Icons.CHEVRON_RIGHT, size=22, color=TONES["bad"][0])], spacing=12,
                       vertical_alignment=CENTER))
    head = page_head(A, T("Settings", "Réglages"), back="/more" if A.narrow else None)
    if A.narrow:
        cards = [language, gateway_card, checks, about, danger]
        return shell(A, "more", page_body(A, [pad(A, head), *[pad(A, c) for c in cards]]))
    columns = ft.Row(spacing=20, vertical_alignment=START, controls=[
        ft.Column([language, gateway_card], spacing=16, expand=True, horizontal_alignment=STRETCH),
        ft.Column([checks, about, danger], spacing=16, expand=True, horizontal_alignment=STRETCH)])
    return shell(A, "settings", page_body(A, [head, columns], spacing=20, max_width=1100))


# ---------------------------------------------------------------- "More" (narrow screens)

def more_screen(A, path):
    if not A.narrow:
        return settings_screen(A, path)

    def row(icon, title, subtitle, route, tone=None):
        color = TONES["bad"][0] if tone == "bad" else TEXT
        return ft.Container(
            padding=ft.Padding.symmetric(horizontal=14, vertical=13), on_click=lambda e: A.go(route),
            content=ft.Row([glyph("bad" if tone == "bad" else "info", icon=icon, size=36),
                            ft.Column([ft.Text(title, size=14.5, weight=W7, color=color),
                                       muted(subtitle, size=12.5)], spacing=1, tight=True, expand=True),
                            ft.Icon(ft.Icons.CHEVRON_RIGHT, size=22, color=MUTED)], spacing=12,
                           vertical_alignment=CENTER))

    keyring = A.S.current
    menu = card(ft.Column([
        row(ft.Icons.SETTINGS_OUTLINED, T("Settings", "Réglages"),
            T("Language, gateway, automatic checks", "Langue, passerelle, vérifications"), "/settings"),
        divider(),
        row(ft.Icons.HELP_OUTLINE, T("Help", "Aide"), T("How it works, glossary", "Fonctionnement, glossaire"), "/help"),
        divider(),
        row(ft.Icons.SAVE_ALT, T("Back up (export)", "Sauvegarder (exporter)"),
            T("Save the keys of this keyring as a ZIP archive", "Enregistrer les clés de ce trousseau en archive ZIP"),
            "/board/backup"),
        divider(),
        row(ft.Icons.RESTORE, T("Restore (import)", "Restaurer (importer)"),
            T("Bring a keyring back from a ZIP archive", "Retrouver un trousseau depuis une archive ZIP"),
            "/wizard/restore"),
        divider(),
        row(ft.Icons.DESCRIPTION_OUTLINED, T("Technical details", "Détails techniques"),
            T("Full ID, location, keys", "ID complet, emplacement, clés"), "/board/created/details"),
    ], spacing=0), padding=4)
    danger = card(row(ft.Icons.DELETE_FOREVER_OUTLINED, T("Danger zone", "Zone de danger"),
                      T("Destroy the authenticator of “{owner}”", "Détruire l'authentifieur de « {owner} »").format(
                          owner=keyring.owner), "/danger", tone="bad"), padding=4)
    version = ft.Row([muted("Authenticator v2.0-proto by Witness Angel", size=12)],
                     alignment=ft.MainAxisAlignment.CENTER)
    sections = [pad(A, page_head(A, T("More", "Plus"))), pad(A, menu), pad(A, danger), pad(A, version)]
    return shell(A, "more", page_body(A, sections))


# ---------------------------------------------------------------- danger zone

def danger_screen(A, path):
    keyring = A.S.current
    armed = bool(path) and path[0] == "armed"
    word = keyring.owner
    red = TONES["bad"][0]

    def destroy(e):
        A.S.keyrings = [k for k in A.S.keyrings if k is not keyring]
        A.S.current_key = A.S.keyrings[0].key if A.S.keyrings else None
        A.toast("Authenticator destroyed")
        A.go("/board" if A.S.keyrings else "/welcome")

    button = btn("Destroy", destroy, kind="danger", icon=ft.Icons.DELETE_FOREVER_OUTLINED, disabled=not armed)

    def typed(e):
        button.disabled = (confirm.value or "") != word
        button.update()

    confirm = field("Type %s to confirm" % word, value=word if armed else "", on_change=typed)
    pending = len(keyring.pending)

    def loss(icon, title, text):
        return ft.Row([ft.Icon(icon, size=20, color=red),
                       ft.Column([ft.Text(title, size=14, weight=W7, color=TEXT), muted(text, size=12.5)], spacing=1,
                                 tight=True, expand=True)], spacing=12, vertical_alignment=START)

    losses = [loss(ft.Icons.KEY_OFF_OUTLINED, "%d private keys, gone for good" % keyring.keys,
                   "Recordings that rely on them can no longer be decrypted with your help.")]
    if keyring.published:
        losses.append(loss(ft.Icons.PUBLIC, "Your published identity stays on the gateway",
                           "This authenticator is published: people who chose you as Key Guardian will no longer "
                           "get your approval."))
    if pending:
        losses.append(loss(ft.Icons.INBOX_OUTLINED, "%d pending requests will never be answered" % pending,
                           "Answer or reject them first if you can."))
    if keyring.backup:
        backup = note("Your last backup, of %s, is not deleted: with it and your passphrase you can restore this "
                      "keyring." % keyring.backup, "info")
    else:
        backup = note("This keyring has no backup. After destruction nothing can bring it back.", "warn",
                      action=btn("Back up first", lambda e: A.go("/board/backup"), kind="secondary", small=True))
    target = ft.Row([ring(46, ring_states(keyring), stroke=5,
                          center=ft.Text(str(score(keyring)), size=14, weight=W8, color=TEXT)),
                     ft.Column([ft.Text(keyring.owner, size=15, weight=W7, color=TEXT),
                                muted("%s · ID %s" % (keyring.place, keyring.uid_tail))], spacing=1, tight=True,
                               expand=True)], spacing=12, vertical_alignment=CENTER)
    panel = ft.Container(
        bgcolor=CARD, border_radius=22, padding=20, border=ft.Border.all(1.5, "#E7B4AD"),
        content=ft.Column(spacing=14, horizontal_alignment=STRETCH, controls=[
            label("You are about to destroy", color=red), target, divider(),
            ft.Text("Beware, this will delete all authenticator keys and metadata.", size=14.5, weight=W7,
                    color=red),
            *losses, backup, divider(), confirm,
            ft.Row([btn("Cancel", lambda e: A.go("/board"), kind="ghost-ink"), ft.Container(expand=True), button],
                   vertical_alignment=CENTER)]))
    head = page_head(A, T("Danger zone", "Zone de danger"),
                     "Destroying is final. It is here, away from the board, so that it cannot be tapped by mistake.",
                     back="/more" if A.narrow else None)
    if A.narrow:
        return shell(A, "more", page_body(A, [pad(A, head), pad(A, panel)]))
    return shell(A, "settings", page_body(A, [head, ft.Row([ft.Container(panel, width=640)])], spacing=20))


# ---------------------------------------------------------------- help

HELP_TOPICS = [
    ("What is a Key Guardian?", ft.Icons.SHIELD_OUTLINED,
     "Witness Angel recorders encrypt what they record. The keys needed to decrypt are themselves locked with the "
     "public keys of one or several Key Guardians, chosen by the owner of the recorder. As a guardian you hold the "
     "matching private keys: nobody can decrypt those recordings without your approval."),
    ("What does “ready” mean?", ft.Icons.TASK_ALT,
     "Four things make you a guardian people can rely on: your keys exist, you have proven that you remember your "
     "passphrase, your keys are backed up, and your authenticator is published so that people can choose you. The "
     "ring shows these four steps; the board always tells you the next one."),
    ("What happens when I approve a request?", ft.Icons.INBOX_OUTLINED,
     "Your passphrase unlocks your private keys on this device only. The app decrypts the small keys of the "
     "recordings listed in the request and re-encrypts them for the requester. Your passphrase and your private "
     "keys are never sent."),
    ("What if I forget my passphrase?", ft.Icons.PSYCHOLOGY_OUTLINED,
     "Nobody can recover it, and the recordings that rely on you may never be decrypted. This is why the board "
     "asks you to type it from memory every few months, and shows your hint whenever it asks."),
    ("Why several keyrings?", ft.Icons.KEY_OUTLINED,
     "A keyring is one authenticator kept in one place: this device, a USB key, a folder. You may keep one for "
     "yourself and one for an association, each with its own passphrase and its own readiness."),
]
GLOSSARY = [
    ("Authenticator", "Your set of keys, protected by your passphrase. Also the name of this app."),
    ("Keyring", "One authenticator in one place (this device, a USB key, a folder)."),
    ("Key Guardian", "The person who holds an authenticator and answers requests."),
    ("Gateway", "The Witness Angel registry where authenticators are published and requests exchanged."),
    ("Request", "Someone asking for your approval to decrypt recordings (an “authorization request”)."),
]


def help_screen(A, path):
    opened = int(path[0]) if (path and path[0].isdigit()) else 2
    group = TileGroup()
    tiles = [Tile(group, glyph("info", icon=icon, size=34), title, None, body=txt(text, size=13.5),
                  expanded=index == opened).control
             for index, (title, icon, text) in enumerate(HELP_TOPICS, start=1)]
    glossary = card(ft.Column([label("Glossary"),
                               *[ft.Column([ft.Text(term, size=13.5, weight=W7, color=TEXT), muted(text, size=13)],
                                           spacing=1, tight=True) for term, text in GLOSSARY]],
                              spacing=11, horizontal_alignment=STRETCH), padding=18)
    head = page_head(A, T("Help", "Aide"), "How the Authenticator works, in plain words.",
                     back="/more" if A.narrow else None)
    if A.narrow:
        return shell(A, "more", page_body(A, [pad(A, head), *[pad(A, t) for t in tiles], pad(A, glossary)],
                                          spacing=10))
    columns = ft.Row(spacing=20, vertical_alignment=START, controls=[
        ft.Column(tiles, spacing=10, expand=3, horizontal_alignment=STRETCH),
        ft.Column([glossary], expand=2, horizontal_alignment=STRETCH)])
    return shell(A, "help", page_body(A, [head, columns], spacing=20, max_width=1100))
