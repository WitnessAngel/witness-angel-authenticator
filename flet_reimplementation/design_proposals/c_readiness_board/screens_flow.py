"""Full-screen flows, all on the same split layout (navy context panel + one task): the welcome
screen, the creation and restore wizards, and the focus mode that walks through what needs the guardian."""
import asyncio
import random
import unicodedata

import flet as ft

from fake_data import T, D, TODAY, PRESETS, STEP_IDS, steps, score, ring_states, focus_queue
from shell import logo, AUTO
from screens_board import STEP_BODIES, step_texts
from screens_requests import DecisionPanel, request_body
from ui_kit import (
    INK, INK_SOFT, PAPER, PAPER_DEEP, CARD, LINE, LINE_STRONG, TEXT, BODY, MUTED, ON_INK, ON_INK_SOFT, SIGNAL, LINK,
    TONES, W5, W6, W7, W8, CENTER, START, STRETCH, ELLIPSIS, txt, h1, h2, muted, label, ring, ring_score, chip,
    glyph, card, note, kv, divider, icon_text, btn, icon_btn, field,
)

READY_STEPS = lambda: [T("Create your authenticator", "Créer votre authentifieur"),
                       T("Prove you remember your passphrase", "Prouver que vous connaissez votre phrase secrète"),
                       T("Back up your keys", "Sauvegarder vos clés"),
                       T("Publish your authenticator", "Publier votre authentifieur")]


# ---------------------------------------------------------------- shared split layout

def _item_row(index, item):
    state = item["state"]
    if state == "done":
        mark = ft.Container(ft.Icon(ft.Icons.CHECK, size=14, color=INK), width=24, height=24, border_radius=24,
                            bgcolor="#4ADE80", alignment=ft.Alignment.CENTER)
    elif state == "current":
        mark = ft.Container(ft.Text(str(index), size=12, weight=W8, color=INK), width=24, height=24, border_radius=24,
                            bgcolor=SIGNAL, alignment=ft.Alignment.CENTER)
    else:
        mark = ft.Container(ft.Text(str(index), size=12, weight=W6, color=ON_INK_SOFT), width=24, height=24,
                            border_radius=24, border=ft.Border.all(1.5, "#3A5688"), alignment=ft.Alignment.CENTER)
    texts = [ft.Text(item["label"], size=14, weight=W7 if state == "current" else W5, max_lines=2, overflow=ELLIPSIS,
                     color=ON_INK if state != "todo" else ON_INK_SOFT)]
    if item.get("sub"):
        texts.append(ft.Row(spacing=4, wrap=True, run_spacing=4, controls=[
            ft.Container(ft.Text(text, size=11, weight=W7 if sub_state == "current" else W5,
                                 color=INK if sub_state == "current" else (ON_INK if sub_state == "done"
                                                                           else ON_INK_SOFT)),
                         bgcolor=SIGNAL if sub_state == "current" else INK_SOFT, border_radius=999,
                         padding=ft.Padding.symmetric(horizontal=8, vertical=3))
            for text, sub_state in item["sub"]]))
    return ft.Row([mark, ft.Column(texts, spacing=7, tight=True, expand=True)], spacing=12, vertical_alignment=START)


def flow_layout(A, *, kicker, title, ring_fn, items, body, footer=None, docked=None, close=None, progress=None):
    """`ring_fn(size)` draws the ring; `items` are the steps listed in the context panel; `progress` is
    (done, total) for the thin bar of the narrow header; `footer` is a row of buttons under the task."""
    if A.narrow:
        head = [ring_fn(54), ft.Column([label(kicker, color=SIGNAL), ft.Text(title, size=17, weight=W8, color=ON_INK)],
                                       spacing=2, tight=True, expand=True)]
        if close:
            head.append(icon_btn(ft.Icons.CLOSE, T("Close", "Fermer"), lambda e: A.go(close), color=ON_INK, size=22))
        top = [ft.Row(head, spacing=14, vertical_alignment=CENTER)]
        if progress:
            done, total = progress
            top.append(ft.Row([ft.Container(height=4, border_radius=4, expand=True,
                                            bgcolor="#4ADE80" if i < done else (SIGNAL if i == done else "#2C4675"))
                               for i in range(total)], spacing=5))
        header = ft.Container(ft.Column(top, spacing=14, horizontal_alignment=STRETCH), bgcolor=INK,
                              padding=ft.Padding.only(left=18, right=12, top=16, bottom=16),
                              border_radius=ft.BorderRadius.only(bottom_left=24, bottom_right=24))
        parts = [header, ft.Container(ft.Column([ft.Container(body, padding=ft.Padding.only(left=16, right=16, top=18,
                                                                                            bottom=20))],
                                                scroll=AUTO, horizontal_alignment=STRETCH), expand=True)]
        if docked is not None:
            parts.append(docked)
        if footer is not None:
            parts.append(ft.Container(footer, bgcolor=CARD, border=ft.Border.only(top=ft.BorderSide(1, LINE)),
                                      padding=ft.Padding.symmetric(horizontal=16, vertical=10)))
        return ft.Column(parts, spacing=0, expand=True, horizontal_alignment=STRETCH)

    side = [ft.Row([logo(38), ft.Text("Witness Angel Authenticator", size=14, weight=W7, color=ON_INK)], spacing=12,
                   vertical_alignment=CENTER),
            ft.Container(height=26),
            ft.Row([ring_fn(150)], alignment=ft.MainAxisAlignment.START),
            ft.Container(height=14),
            label(kicker, color=SIGNAL),
            ft.Text(title, size=25, weight=W8, color=ON_INK),
            ft.Container(height=10),
            *[_item_row(i + 1, item) for i, item in enumerate(items)],
            ft.Container(expand=True)]
    if close:
        side.append(ft.Row([btn(T("Back to the board", "Retour au tableau"), lambda e: A.go(close), kind="on-ink",
                                icon=ft.Icons.ARROW_BACK, small=True)]))
    panel = ft.Container(ft.Column(side, spacing=12, horizontal_alignment=STRETCH), width=404, bgcolor=INK,
                         padding=ft.Padding.only(left=36, right=32, top=30, bottom=28))
    column = [ft.Container(body, padding=ft.Padding.only(top=44, bottom=20))]
    if footer is not None:
        column.append(ft.Container(footer, padding=ft.Padding.only(bottom=36)))
    task = ft.Container(ft.Column(column, spacing=0, horizontal_alignment=STRETCH), width=620)
    main = [ft.Container(ft.Column([ft.Row([task], alignment=ft.MainAxisAlignment.CENTER)], scroll=AUTO,
                                   horizontal_alignment=STRETCH), expand=True)]
    if docked is not None:
        main.append(ft.Row([ft.Container(docked, width=620)], alignment=ft.MainAxisAlignment.CENTER))
        main.append(ft.Container(height=28))
    return ft.Row([panel, ft.Column(main, spacing=0, expand=True, horizontal_alignment=STRETCH)], spacing=0,
                  expand=True, vertical_alignment=STRETCH)


def _empty_ring(size, partial=None, done=0):
    states = ["done"] * done + ["later"] * (4 - done)
    return ring(size, states, dark=True, partial=partial,
                center=ring_score(size, done, caption=T("ready", "prêt") if size >= 120 else None, dark=True))


def _ready_items(current=None, sub=None, done=0):
    items = []
    for index, text in enumerate(READY_STEPS()):
        state = "done" if index < done else ("current" if index == current else "todo")
        items.append({"label": text, "state": state, "sub": sub if index == current else None})
    return items


def _footer(*controls):
    return ft.Row(list(controls), spacing=10, vertical_alignment=CENTER)


# ---------------------------------------------------------------- welcome

def _choice(A, icon, title, subtitle, route, recommended=False):
    head = [ft.Text(title, size=15, weight=W7, color=TEXT)]
    if recommended:
        head.append(chip(T("Recommended", "Recommandé"), "ok"))
    return ft.Container(
        bgcolor=CARD, border_radius=18, padding=16, on_click=lambda e: A.go(route),
        border=ft.Border.all(1.5, INK if recommended else LINE),
        content=ft.Row(spacing=14, vertical_alignment=CENTER, controls=[
            glyph("next" if recommended else "info", icon=icon, size=44),
            ft.Column([ft.Row(head, spacing=8, wrap=True, run_spacing=4), muted(subtitle, size=13)], spacing=3,
                      tight=True, expand=True),
            ft.Icon(ft.Icons.CHEVRON_RIGHT, size=22, color=MUTED)]))


def language_switch(A):
    def changed(e):
        if e.control.selected:
            A.set_language(list(e.control.selected)[0])
    return ft.SegmentedButton(
        selected=[A.S.lang], show_selected_icon=False, on_change=changed,
        segments=[ft.Segment(value="en", label=ft.Text("English")), ft.Segment(value="fr", label=ft.Text("Français"))])


def welcome_screen(A, path):
    body = ft.Column(spacing=14, horizontal_alignment=STRETCH, controls=[
        ft.Row([language_switch(A)], alignment=ft.MainAxisAlignment.END),
        h1(T("Welcome to Witness Angel Authenticator", "Bienvenue dans Witness Angel Authenticator"),
           size=24 if A.narrow else 30),
        txt(T("As a Key Guardian, you help protect recordings: nobody can decrypt them without your approval.",
              "En tant que Gardien de Clés, vous aidez à protéger des enregistrements : personne ne peut les "
              "déchiffrer sans votre accord."), size=15),
        ft.Container(height=2),
        _choice(A, ft.Icons.ADD_MODERATOR_OUTLINED, T("Create a new authenticator", "Créer un nouvel authentifieur"),
                T("Generate your keys, protected by a passphrase", "Générez vos clés, protégées par une phrase secrète"),
                "/wizard/where", recommended=True),
        _choice(A, ft.Icons.RESTORE, T("Restore from a backup", "Restaurer depuis une sauvegarde"),
                T("Use a ZIP archive exported earlier", "Utilisez une archive ZIP exportée auparavant"),
                "/wizard/restore"),
        _choice(A, ft.Icons.USB, T("I already have one", "J'en ai déjà un"),
                T("On a USB key or in a folder", "Sur une clé USB ou dans un dossier"), "/wizard/existing"),
        muted(T("Four steps make you ready. The first one takes about three minutes.",
                "Quatre étapes pour être prêt. La première prend environ trois minutes."), size=13)])
    if A.narrow:  # The wide layout lists the four steps in its side panel
        words = (T("Create", "Créer"), T("Remember", "Mémoriser"), T("Back up", "Sauvegarder"),
                 T("Publish", "Publier"))
        body.controls.append(ft.Row(spacing=14, wrap=True, run_spacing=8, controls=[
            ft.Row([glyph("later", index + 1, size=24), ft.Text(word, size=13, weight=W6, color=BODY)], spacing=6,
                   tight=True) for index, word in enumerate(words)]))
    return flow_layout(A, kicker=T("Welcome", "Bienvenue"),
                       title=T("Ready in 4 steps", "Prêt en 4 étapes"),
                       ring_fn=_empty_ring, items=_ready_items(), body=body, progress=(0, 4))


# ---------------------------------------------------------------- creation wizard

WIZARD_STEPS = ["where", "name", "passphrase", "safety", "generating"]
WIZARD_LABELS = lambda: [T("Where", "Où"), T("Name", "Nom"), T("Passphrase", "Phrase secrète"),
                         T("Promise", "Engagement"), T("Keys", "Clés")]
SUGGESTION_WORDS = ["lantern", "orchard", "velvet", "glacier", "pepper", "compass", "willow", "harbor", "saffron",
                    "meadow", "copper", "thunder", "ribbon", "walnut", "feather", "island"]

LOCATIONS = [
    # key, icon, title, subtitle, flag
    ("device", ft.Icons.SMARTPHONE, "On this device", "Stored in the app's private storage", "recommended"),
    ("usb-f", ft.Icons.USB, "USB key F: (BACKUP)", "32 GB, exFAT · Empty", None),
    ("usb-e", ft.Icons.USB, "USB key E: (WA-KEY)", "16 GB, FAT32 · Already holds “Alice Martin (work)”, ID …06d2f41bc841",
     "taken"),
    ("folder", ft.Icons.FOLDER_OUTLINED, "Other folder…", "Choose a folder on this computer", None),
    ("readonly", ft.Icons.SD_STORAGE_OUTLINED, "Drive D: (ARCHIVE)", "Beware, this folder is NOT writable!", "invalid"),
]


def _location_cards(A, selected, on_select, mode="create"):
    """Location choice shared by create / restore / existing. `mode` changes what a non-empty place offers."""
    cards = []
    for key, icon, title, subtitle, flag in LOCATIONS:
        invalid = flag == "invalid" or (mode == "restore" and flag == "taken")
        if mode == "restore" and key == "device":
            subtitle, invalid, flag = "Already holds “Alice Martin”: only empty places can receive a backup", True, None
        if mode == "existing" and key == "device":
            subtitle, flag = "Alice Martin, ID …ebaf11a92f8e", "taken"
        chosen = key == selected and not invalid
        head = [ft.Text(title, size=14.5, weight=W7, color=TEXT)]
        if flag == "recommended" and mode == "create":
            head.append(chip("Recommended", "ok"))
        trailing = []
        if flag == "taken" and mode != "restore":
            trailing = [btn("Use this one", lambda e, key=key: _use_existing(A, key), kind="secondary", small=True)]
        cards.append(ft.Container(
            bgcolor=CARD, border_radius=16, padding=ft.Padding.symmetric(horizontal=14, vertical=12),
            border=ft.Border.all(1.5, INK if chosen else LINE), opacity=0.62 if invalid else 1,
            on_click=None if (invalid or flag == "taken") else (lambda e, key=key: on_select(key)),
            content=ft.Row(spacing=12, vertical_alignment=CENTER, controls=[
                ft.Icon(ft.Icons.RADIO_BUTTON_CHECKED if chosen else ft.Icons.RADIO_BUTTON_UNCHECKED, size=20,
                        color=INK if chosen else LINE_STRONG),
                ft.Icon(icon, size=22, color=TEXT),
                ft.Column([ft.Row(head, spacing=8, wrap=True, run_spacing=2),
                           ft.Text(subtitle, size=12.5, color=TONES["bad"][0] if invalid else MUTED)], spacing=2,
                          tight=True, expand=True),
                *trailing])))
    return cards


def _use_existing(A, key):
    target = "usb-e" if key == "usb-e" else "device"
    A.S.load("ready")
    A.S.current_key = target
    A.toast("Keyring selected")
    A.go("/board")


def _step_head(kicker, title, text=None):
    controls = [label(kicker), h1(title)]
    if text:
        controls.append(txt(text))
    return ft.Column(controls, spacing=6, tight=True)


def _where_step(A, variant):
    wizard = A.S.wizard

    def select(key):
        wizard["where"] = key
        A.render()

    body = ft.Column(spacing=10, horizontal_alignment=STRETCH, controls=[
        _step_head("Create · part 1 of 5", "Where to keep it",
                   "Your keys stay in one place. You can add other keyrings later."),
        ft.Container(height=2),
        *_location_cards(A, wizard["where"], select)])
    footer = _footer(btn("Back", lambda e: A.go("/welcome"), kind="ghost-ink"), ft.Container(expand=True),
                     btn("Next", lambda e: A.go("/wizard/name"), icon=ft.Icons.ARROW_FORWARD))
    return body, footer


def _name_step(A, variant):
    wizard = A.S.wizard
    counter = muted("")
    next_button = btn("Next", lambda e: A.go("/wizard/passphrase"), icon=ft.Icons.ARROW_FORWARD)

    def changed(e=None):
        value = (name.value or "").strip()
        wizard["name"] = value
        counter.value = "%d / 100" % len(value)
        name.error = "100 characters maximum" if len(value) > 100 else None
        next_button.disabled = not value or len(value) > 100
        if e is not None:
            name.update(), counter.update(), next_button.update()

    name = field("Your name", value=wizard["name"] or "Alice Martin", autofocus=True, on_change=changed,
                 helper="Shown to the people who choose you as Key Guardian")
    changed()
    body = ft.Column(spacing=10, horizontal_alignment=STRETCH, controls=[
        _step_head("Create · part 2 of 5", "Your name",
                   "Recorder owners see this name when they pick their Key Guardians."),
        ft.Container(height=2), name, ft.Row([ft.Container(expand=True), counter])])
    footer = _footer(btn("Back", lambda e: A.go("/wizard/where"), kind="ghost-ink"), ft.Container(expand=True),
                     next_button)
    return body, footer


def _nfkc(text):
    return unicodedata.normalize("NFKC", text or "").casefold()


def _passphrase_step(A, variant):
    wizard = A.S.wizard
    errors = variant == "errors"
    passphrase = field("Passphrase", password=True, value="lisbon1987" if errors else "")
    confirm = field("Confirm the passphrase", password=True, value="lisbon1978" if errors else "")
    hint = field("Passphrase hint", value="lisbon1987 road trip" if errors else wizard["hint"],
                 helper="A public reminder; never write the passphrase itself")
    counter = ft.Text("", size=12.5, weight=W6)
    next_button = btn("Next", lambda e: A.go("/wizard/safety"), icon=ft.Icons.ARROW_FORWARD)

    def validate(e=None):
        p, c, h = passphrase.value or "", confirm.value or "", (hint.value or "").strip()
        passphrase.error = None
        if p and len(p) < 20:
            passphrase.error = "Passphrase must be at least 20 characters long."
        elif len(p) > 100:
            passphrase.error = "Passphrase must be at most 100 characters long."
        counter.value = "%d / 20 characters minimum" % len(p)
        counter.color = TONES["ok"][0] if 20 <= len(p) <= 100 else (TONES["bad"][0] if p else MUTED)
        confirm.error = "The passphrases do not match" if (c and c != p) else None
        hint.error = None
        if h and p and _nfkc(p) in _nfkc(h):
            hint.error = "The hint must not contain the passphrase"
        elif len(h) > 100:
            hint.error = "100 characters maximum"
        wizard["hint"] = h
        next_button.disabled = not (20 <= len(p) <= 100 and c == p and h and not hint.error)
        if e is not None:
            A.page.update()

    def suggest(e):
        words = " ".join(random.SystemRandom().sample(SUGGESTION_WORDS, 5))
        for control in (passphrase, confirm):
            control.value, control.password, control.can_reveal_password = words, False, False
        validate(e)

    for control in (passphrase, confirm, hint):
        control.on_change = validate
    validate()
    body = ft.Column(spacing=10, horizontal_alignment=STRETCH, controls=[
        _step_head("Create · part 3 of 5", "Passphrase"),
        note("A good passphrase is 4 or more unrelated words. Nobody can recover it for you.", "info",
             ft.Icons.LIGHTBULB_OUTLINE),
        passphrase,
        ft.Row([counter, ft.Container(expand=True),
                btn("Suggest a passphrase", suggest, kind="ghost", icon=ft.Icons.CASINO_OUTLINED, small=True)],
               vertical_alignment=CENTER),
        ft.Container(height=2), confirm, ft.Container(height=2), hint])
    footer = _footer(btn("Back", lambda e: A.go("/wizard/name"), kind="ghost-ink"), ft.Container(expand=True),
                     next_button)
    return body, footer


def _safety_step(A, variant):
    wizard = A.S.wizard
    place = next(title for key, _icon, title, _sub, _flag in LOCATIONS if key == wizard["where"])
    create = btn("Create my authenticator", None, icon=ft.Icons.KEY, disabled=True)

    def ticked(e):
        create.disabled = not e.control.value
        create.update()

    def start(e):
        A.S.generating = True
        A.go("/wizard/generating")

    create.on_click = start
    body = ft.Column(spacing=12, horizontal_alignment=STRETCH, controls=[
        _step_head("Create · part 4 of 5", "Before you continue"),
        card(kv([("Name", wizard["name"] or "Alice Martin"), ("Kept", place),
                 ("Hint", wizard["hint"] or "The summer we drove to Lisbon")], key_width=70), padding=14, radius=16),
        note("If you forget your passphrase, nobody can recover it, and the recordings that rely on you may never "
             "be decrypted.", "warn"),
        ft.Checkbox(label="I have stored my passphrase somewhere safe", value=False, on_change=ticked,
                    active_color=INK, label_style=ft.TextStyle(size=14, color=TEXT, weight=W6)),
        muted("Right after creation, we will ask you to type it once from memory: that is step 2 of your "
              "readiness.", size=13)])
    footer = _footer(btn("Back", lambda e: A.go("/wizard/passphrase"), kind="ghost-ink"), ft.Container(expand=True),
                     create)
    return body, footer


def _generating_step(A, variant):
    status = ft.Text("Generating key 2 of 3", size=17, weight=W7, color=TEXT)
    bar = ft.ProgressBar(value=0.55, color=INK, bgcolor=LINE, bar_height=8, border_radius=8)
    body = ft.Column(spacing=14, horizontal_alignment=STRETCH, controls=[
        _step_head("Create · part 5 of 5", "Generating your keys"),
        ft.Container(height=4),
        card(ft.Column([ft.Row([ft.ProgressRing(width=22, height=22, stroke_width=3, color=INK), status], spacing=12),
                        bar,
                        muted("This can take a few minutes on a phone. Keep the app open.", size=13)],
                       spacing=14, horizontal_alignment=STRETCH), padding=18),
        note("Back is disabled while keys are generated, so nothing is left half-written.", "mute")])

    if A.S.generating:  # Reached by clicking "Create": play the three keys, then move on
        A.S.generating = False
        status.value, bar.value = "Preparing…", 0.05

        async def play():
            for index, value in ((1, 0.25), (2, 0.55), (3, 0.9)):
                await asyncio.sleep(0.9)
                status.value, bar.value = "Generating key %d of 3" % index, value
                status.update(), bar.update()
            await asyncio.sleep(0.8)
            name = A.S.wizard["name"] or "Alice Martin"
            A.S.load("new")
            A.S.current.owner = name
            A.go("/wizard/done")

        A.page.run_task(play)
    return body, None


def _done_step(A):
    if not A.S.keyrings or score(A.S.current) != 1:
        A.S.load("new")
    keyring = A.S.current
    rows = []
    for index, (text, minutes) in enumerate(zip(READY_STEPS()[1:], ("1 min", "1 min", "30 s")), start=2):
        rows.append(ft.Row([glyph("next" if index == 2 else "later", index, size=30),
                            ft.Text(text, size=14, weight=W6, color=TEXT, expand=True), muted(minutes)], spacing=12))
    body = ft.Column(spacing=14, horizontal_alignment=STRETCH, controls=[
        _step_head("Created", "Your authenticator is created",
                   "Your keys exist, so you are 1/4 ready. Three short steps turn them into a real protection."),
        card(ft.Column([*rows], spacing=12), padding=16),
        note("You can stop here and finish later: the board will keep showing what is left.", "info")])
    footer = _footer(btn("Later", lambda e: A.go("/board"), kind="ghost-ink"), ft.Container(expand=True),
                     btn("Continue: check my passphrase", lambda e: A.go("/focus"), icon=ft.Icons.ARROW_FORWARD))
    return flow_layout(A, kicker="Get ready · 1 of 4 done", title="%s, you are on your way" % keyring.owner.split()[0],
                       ring_fn=lambda size: _empty_ring(size, done=1), items=_ready_items(current=1, done=1),
                       body=body, footer=footer, progress=(1, 4))


def wizard_screen(A, path):
    step = path[0] if path else "where"
    variant = path[1] if len(path) > 1 else None
    if step == "restore":
        return _restore_screen(A, variant)
    if step == "existing":
        return _existing_screen(A)
    if step == "done":
        return _done_step(A)
    if step not in WIZARD_STEPS:
        step = "where"
    index = WIZARD_STEPS.index(step)
    body, footer = {"where": _where_step, "name": _name_step, "passphrase": _passphrase_step, "safety": _safety_step,
                    "generating": _generating_step}[step](A, variant)
    sub = [(text, "done" if i < index else ("current" if i == index else "todo"))
           for i, text in enumerate(WIZARD_LABELS())]
    fraction = (index + 0.6) / len(WIZARD_STEPS)
    return flow_layout(A, kicker="Get ready · step 1 of 4", title="Create your authenticator",
                       ring_fn=lambda size: _empty_ring(size, partial=(0, fraction)),
                       items=_ready_items(current=0, sub=sub), body=body, footer=footer, progress=(index, 5))


# ---------------------------------------------------------------- restore / existing

BACKUPS = [("authenticator_ebaf11a92f8e.zip", "Alice Martin · saved on 2 Mar 2026 · 14 kB"),
           ("authenticator_c70be5d2a9f3.zip", "Martin family · saved on 14 Jan 2025 · 14 kB")]


def _restore_screen(A, variant):
    wizard = A.S.wizard
    wizard.setdefault("zip", BACKUPS[0][0])
    wizard.setdefault("restore_to", "usb-f")
    done = variant == "done"

    def pick(name):
        wizard["zip"] = name
        A.render()

    def place(key):
        wizard["restore_to"] = key
        A.render()

    archives = []
    for name, detail in BACKUPS:
        chosen = name == wizard["zip"]
        archives.append(ft.Container(
            bgcolor=CARD, border_radius=16, padding=ft.Padding.symmetric(horizontal=14, vertical=12),
            border=ft.Border.all(1.5, INK if chosen else LINE), on_click=lambda e, name=name: pick(name),
            content=ft.Row(spacing=12, vertical_alignment=CENTER, controls=[
                ft.Icon(ft.Icons.RADIO_BUTTON_CHECKED if chosen else ft.Icons.RADIO_BUTTON_UNCHECKED, size=20,
                        color=INK if chosen else LINE_STRONG),
                ft.Icon(ft.Icons.FOLDER_ZIP_OUTLINED, size=22, color=TEXT),
                ft.Column([ft.Text(name, size=13.5, weight=W7, color=TEXT), muted(detail)], spacing=2, tight=True,
                          expand=True)])))
    if done:
        body = ft.Column(spacing=14, horizontal_alignment=STRETCH, controls=[
            _step_head("Restore", "Backup restored",
                       "The keys of “Alice Martin” are back, on USB key F: (BACKUP)."),
            note("A restored keyring starts at 2/4: created and backed up. Prove your passphrase to go on.", "ok"),
        ])
        footer = _footer(btn("Continue", lambda e: A.go("/board"), kind="ghost-ink"), ft.Container(expand=True),
                         btn("Check my passphrase", lambda e: A.go("/board/passphrase"), icon=ft.Icons.ARROW_FORWARD))
    else:
        body = ft.Column(spacing=10, horizontal_alignment=STRETCH, controls=[
            _step_head("Import", "Restore from a backup", "Pick the archive, then an empty place to put it."),
            ft.Container(height=2),
            ft.Row([label("1 · Choose a ZIP archive"), ft.Container(expand=True),
                    btn("Browse…", lambda e: A.toast("The file browser opens here"), kind="ghost", small=True)],
                   vertical_alignment=CENTER),
            muted("Found in Documents/WitnessAngel/exports"),
            *archives,
            ft.Container(height=4),
            label("2 · Where to restore it"),
            *_location_cards(A, wizard["restore_to"], place, mode="restore")])
        footer = _footer(btn("Back", lambda e: A.go("/welcome"), kind="ghost-ink"), ft.Container(expand=True),
                         btn("Restore", lambda e: A.go("/wizard/restore/done"), icon=ft.Icons.RESTORE))
    items = [{"label": "Restore your keys from a backup", "state": "done" if done else "current"},
             {"label": READY_STEPS()[1], "state": "current" if done else "todo"},
             {"label": "Back up your keys (already done)", "state": "done"},
             {"label": READY_STEPS()[3], "state": "todo"}]
    ring_fn = lambda size: ring(size, ["done", "next", "done", "later"] if done else ["later"] * 4, dark=True,
                                partial=None if done else (0, 0.5),
                                center=ring_score(size, 2 if done else 0, dark=True,
                                                  caption="ready" if size >= 120 else None))
    return flow_layout(A, kicker="Restore", title="Bring a keyring back", ring_fn=ring_fn, items=items, body=body,
                       footer=footer, progress=(1 if done else 0, 2))


def _existing_screen(A):
    body = ft.Column(spacing=10, horizontal_alignment=STRETCH, controls=[
        _step_head("Existing authenticator", "I already have one",
                   "Here is what we found. Pick the place that holds your authenticator."),
        ft.Container(height=2),
        *_location_cards(A, None, lambda key: A.toast("No authenticator here. Create one here?"), mode="existing"),
        ft.Row([btn("Rescan", lambda e: A.toast("Looking for USB keys…"), kind="ghost", icon=ft.Icons.REFRESH,
                    small=True)])])
    footer = _footer(btn("Back", lambda e: A.go("/welcome"), kind="ghost-ink"))
    return flow_layout(A, kicker="Welcome", title="Use an existing keyring", ring_fn=_empty_ring,
                       items=_ready_items(), body=body, footer=footer, progress=(0, 4))


# ---------------------------------------------------------------- focus mode

FOCUS_WHY = lambda: {
    "passphrase": T("A guardian who forgot their passphrase cannot help anyone, and nobody can recover it for you. "
                    "Prove it now, while it is fresh.",
                    "Un gardien qui a oublié sa phrase secrète ne peut aider personne, et nul ne peut la récupérer. "
                    "Prouvez-la maintenant."),
    "backup": T("Your keys live in one place only. A backup lets you restore them after a loss or a breakdown.",
                "Vos clés n'existent qu'à un seul endroit. Une sauvegarde permet de les restaurer après une perte."),
    "publish": T("Until you publish, recorder owners cannot find you, so nobody can choose you as Key Guardian.",
                 "Tant que vous n'avez pas publié, personne ne peut vous choisir comme Gardien de Clés."),
}


def _queue_label(keyring, item):
    kind, ref = item
    if kind == "request":
        return "Answer: " + keyring.request(ref).description
    state = next(s["state"] for s in steps(keyring) if s["id"] == ref)
    return step_texts(keyring, ref, state)[0]


def focus_screen(A, path):
    keyring = A.S.current
    queue = focus_queue(keyring)
    ring_fn = lambda size: ring(size, ring_states(keyring), dark=True,
                                center=ring_score(size, score(keyring), dark=True,
                                                  caption=T("ready", "prêt") if size >= 120 else None))
    if not queue or (path and path[0] == "done"):
        body = ft.Column(spacing=14, horizontal_alignment=CENTER, controls=[
            ft.Container(height=30),
            ring(132, ring_states(keyring), center=ft.Icon(ft.Icons.CHECK, size=54, color=TONES["ok"][2])),
            h1("All clear", size=28),
            ft.Text("Nothing else needs you. The board will tell you when something does: a new request, "
                    "or the next memory check.", size=15, color=BODY, text_align=ft.TextAlign.CENTER),
            ft.Container(height=6),
            btn("Back to the board", lambda e: A.go("/board"), icon=ft.Icons.SPACE_DASHBOARD_OUTLINED)])
        return flow_layout(A, kicker="Focus", title="Nothing needs you", ring_fn=ring_fn,
                           items=[{"label": "Everything on your list is done", "state": "done"}], body=body,
                           close="/board", progress=(1, 1))
    index = int(path[0]) - 1 if (path and path[0].isdigit()) else 0
    index = max(0, min(index, len(queue) - 1))
    variant = path[1] if len(path) > 1 else None
    kind, ref = queue[index]
    items = [{"label": _queue_label(keyring, item), "state": "done" if i < index else
              ("current" if i == index else "todo")} for i, item in enumerate(queue)]
    following = "/focus/%d" % (index + 2) if index + 1 < len(queue) else "/board"
    counter = "%d of %d" % (index + 1, len(queue))
    skip = btn("Skip for now", lambda e: A.go(following), kind="ghost-ink")
    docked = None
    if kind == "request":
        request = keyring.request(ref)
        mode = variant if variant in ("accept", "wrong", "reject") else "idle"
        docked = DecisionPanel(A, keyring, request, mode=mode, after="/focus", docked=A.narrow).box
        body = ft.Column([label("A request for your approval"), request_body(A, request, title_size=20),
                          ft.Row([skip], alignment=ft.MainAxisAlignment.END)],
                         spacing=10, horizontal_alignment=STRETCH)
        footer = None
    else:
        state = next(s["state"] for s in steps(keyring) if s["id"] == ref)
        title = step_texts(keyring, ref, state)[0]
        body = ft.Column(spacing=12, horizontal_alignment=STRETCH, controls=[
            label("Readiness step %d of 4" % (STEP_IDS.index(ref) + 1)), h1(title), txt(FOCUS_WHY()[ref], size=15),
            card(STEP_BODIES[ref](A, keyring, variant, done_route="/focus"), padding=18)])
        footer = _footer(ft.Container(expand=True), skip)
    return flow_layout(A, kicker="Focus · " + counter, title="What needs you now", ring_fn=ring_fn, items=items,
                       body=body, footer=footer, docked=docked, close="/board", progress=(index, len(queue)))
