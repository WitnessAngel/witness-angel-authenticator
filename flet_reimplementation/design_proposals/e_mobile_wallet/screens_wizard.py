"""Creation wizard: one question per screen, while the card being issued fills in at the top."""
import asyncio

import flet as ft

from fake import LOCATIONS, t
from kit import (
    AMBER, FAINT, GREEN, INK, LINE, MUTED, PAPER, SURFACE, TEXT, action_row, alpha, button, cap, card_size, field,
    gap, link, mini_card, notice, pass_card, rows_panel, tx,
)
from shell import bar, reason, scaffold, steps, title

STEPS = ["where", "name", "passphrase", "hint", "promise"]
LABELS = {"where": "Where", "name": "Name", "passphrase": "Passphrase", "hint": "Hint", "promise": "Promise"}
LABELS_FR = {"where": "Emplacement", "name": "Nom", "passphrase": "Phrase secrète", "hint": "Indice",
             "promise": "Promesse"}
DEMO_PASSPHRASE = "cobalt meadow violin lantern"
SUGGESTION = "amber falcon quiet harbour window"
DEMO_HINT = "The lighthouse trip, four words"


def preview(session):
    """The card being issued, as far as the wizard knows it."""
    wizard = session.wizard
    location = next(l for l in LOCATIONS if l["id"] == wizard["where"])
    return {"id": "new", "owner": wizard["name"].strip(), "kind": location["kind"],
            "place": "On this phone" if location["kind"] == "phone" else location["title"].rstrip("…"),
            "device": location.get("device", ""), "uid": None, "theme": "blank", "connected": True,
            "published": False, "pending": 0, "keys": 3, "blank": True, "checked": "",
            "passphrase_set": passphrase_valid(wizard), "hint": wizard["hint"]}


def passphrase_valid(wizard):
    return 20 <= len(wizard["passphrase"]) <= 100 and wizard["passphrase"] == wizard["confirm"]


def demo_fill(session, step, variant):
    """Deep links (screenshots) land on a step with the previous answers already given."""
    wizard = session.wizard
    index = STEPS.index(step) if step in STEPS else len(STEPS)
    if index >= 1 and not wizard["name"]:
        wizard["name"] = "Alice Martin"
    if step == "passphrase" and variant == "errors":
        wizard.update(passphrase="correct horse", confirm="correct hose", show_errors=True)
    elif index >= 2 and not wizard["passphrase"]:
        wizard.update(passphrase=DEMO_PASSPHRASE, confirm=DEMO_PASSPHRASE)
    if index >= 3 and not wizard["hint"]:
        wizard["hint"] = t(DEMO_HINT)


def chrome(app, step):
    index = STEPS.index(step)
    label = (LABELS_FR if app.S.lang == "fr" else LABELS)[step]
    back = "/wizard/" + STEPS[index - 1] if index else "/"
    return bar(app, back=back, close="/", center=steps(index + 1, len(STEPS), label))


def option(location, selected, on_click):
    heading = t(location["title"])
    if location.get("device"):
        heading = "%s · %s" % (heading, location["device"])
    badge = []
    if location["id"] == "phone":
        badge = [ft.Container(tx(t("Recommended"), 12, "s", "#04261A"), bgcolor=GREEN, border_radius=9,
                              padding=ft.Padding.symmetric(horizontal=7, vertical=1))]  # No alignment: it would stretch
    icon = {"phone": ft.Icons.SMARTPHONE, "usb": ft.Icons.USB, "folder": ft.Icons.FOLDER_OPEN}[location["kind"]]
    return ft.Container(
        padding=14, border_radius=16, bgcolor=SURFACE, border=ft.Border.all(1.5, TEXT if selected else LINE),
        on_click=on_click,
        content=ft.Row([
            ft.Container(ft.Icon(icon, color=TEXT, size=20), width=36, height=36, border_radius=18,
                         bgcolor=alpha(TEXT, 0.12), alignment=ft.Alignment.CENTER),
            ft.Column([ft.Row([tx(heading, 16.5, "m", TEXT), *badge], spacing=8, wrap=True, run_spacing=2),
                       tx(t(location["sub"]), 13.5, "r", MUTED, height=1.3)], spacing=3, tight=True, expand=True),
            ft.Icon(ft.Icons.RADIO_BUTTON_CHECKED if selected else ft.Icons.RADIO_BUTTON_UNCHECKED,
                    color=TEXT if selected else FAINT, size=24)], spacing=12))


def wizard(app, step, variant=None, demo=False):
    session = app.S
    wizard_data = session.wizard
    if demo:
        demo_fill(session, step, variant)
    width, height = card_size(app.col_w)
    keyboard = variant == "keyboard"

    if step == "where":
        def choose(location_id):
            wizard_data["where"] = location_id
            app.render()
        body = [gap(8), ft.Row([pass_card(preview(session), width, height)], alignment=ft.MainAxisAlignment.CENTER),
                gap(20), title(t("Where should this card live?"), t("You can keep other cards elsewhere later.")),
                gap(16)]
        for location in LOCATIONS:
            body += [option(location, wizard_data["where"] == location["id"],
                            lambda e, location_id=location["id"]: choose(location_id)), gap(10)]
        return scaffold(app, body, top=chrome(app, step),
                        bottom=[button(t("Continue"), lambda e: app.go("/wizard/name"))])

    if step == "name":
        holder = ft.Container(mini_card(preview(session)))
        cta = button(t("Continue"), lambda e: app.go("/wizard/passphrase"), disabled=not wizard_data["name"].strip())
        why = reason(t("Please enter your name"))
        why.visible = not wizard_data["name"].strip()

        def changed(e):
            wizard_data["name"] = e.control.value
            holder.content = mini_card(preview(session))
            cta.disabled = why.visible = not wizard_data["name"].strip()
            app.page.update()
        body = [gap(8), holder, gap(22), title(t("Whose card is it?")), gap(16),
                field(t("Your name"), wizard_data["name"], on_change=changed, autofocus=not demo, max_length=100,
                      helper=t("Shown to the people who choose you as Key Guardian."),
                      capitalization=ft.TextCapitalization.WORDS,
                      on_submit=lambda e: app.go("/wizard/passphrase") if wizard_data["name"].strip() else None),
                gap(12)]
        return scaffold(app, body, top=chrome(app, step), bottom=[why, cta], keyboard=keyboard)

    if step == "passphrase":
        def counter_text():
            return t("{n} / 20 characters minimum", n=len(wizard_data["passphrase"]))

        def first_error():
            count = len(wizard_data["passphrase"])
            if wizard_data["show_errors"] and count < 20:
                return t("20 characters minimum, {n} so far", n=count)
            return None

        def second_error():
            confirm = wizard_data["confirm"]
            if confirm and confirm != wizard_data["passphrase"]:
                return t("The passphrases do not match")
            return None

        first = field(t("Passphrase"), wizard_data["passphrase"], password=True, error=first_error(),
                      helper=counter_text(), autofocus=not demo)
        second = field(t("Confirm passphrase"), wizard_data["confirm"], password=True, error=second_error())
        cta = button(t("Continue"), lambda e: app.go("/wizard/hint"), disabled=not passphrase_valid(wizard_data))
        why = reason(t("Enter the same passphrase twice to continue"))
        why.visible = not passphrase_valid(wizard_data)
        holder = ft.Container(mini_card(preview(session)))

        def refresh():
            first.helper, first.error, second.error = counter_text(), first_error(), second_error()
            cta.disabled = why.visible = not passphrase_valid(wizard_data)
            holder.content = mini_card(preview(session))
            app.page.update()

        def first_changed(e):
            wizard_data["passphrase"] = e.control.value
            refresh()

        def second_changed(e):
            wizard_data["confirm"] = e.control.value
            wizard_data["show_errors"] = True
            refresh()

        def suggest(e):
            wizard_data.update(passphrase=SUGGESTION, confirm=SUGGESTION)
            first.value = second.value = SUGGESTION
            first.password = second.password = False  # A suggestion is shown in clear so that it can be written down
            refresh()
        first.on_change, second.on_change = first_changed, second_changed
        body = [gap(8), holder, gap(22),
                title(t("Choose a passphrase"),
                      t("It locks the keys of this card. A good passphrase is 4 or more unrelated words.")),
                gap(16), first, gap(12), second,
                ft.Row([link(t("Suggest a passphrase"), suggest, color=TEXT, icon=ft.Icons.AUTO_AWESOME)]), gap(8)]
        return scaffold(app, body, top=chrome(app, step), bottom=[why, cta], keyboard=keyboard)

    if step == "hint":
        strip_text = tx(t("Hint: {hint}", hint=wizard_data["hint"] or "…"), 14, "m", INK, lines=1, italic=True)
        cta = button(t("Continue"), lambda e: app.go("/wizard/promise"), disabled=not wizard_data["hint"].strip())
        why = reason(t("Please enter a passphrase hint"))
        why.visible = not wizard_data["hint"].strip()
        contains = tx(t("The hint must not contain the passphrase"), 13.5, "m", "#FF7B7B", visible=False)

        def changed(e):
            wizard_data["hint"] = e.control.value
            strip_text.value = t("Hint: {hint}", hint=wizard_data["hint"] or "…")
            leak = bool(wizard_data["passphrase"]) and wizard_data["passphrase"].lower() in wizard_data["hint"].lower()
            contains.visible = leak
            cta.disabled = leak or not wizard_data["hint"].strip()
            why.visible = not wizard_data["hint"].strip()
            app.page.update()
        body = [gap(8), mini_card(preview(session)), gap(22),
                title(t("Add a public hint"),
                      t("A reminder shown whenever your passphrase is asked. Never write the passphrase itself.")),
                gap(16),
                field(t("Passphrase hint"), wizard_data["hint"], on_change=changed, autofocus=not demo, max_length=100),
                contains, gap(6),
                tx(t("It is written on the back of your card:"), 13.5, "r", MUTED), gap(8),
                ft.Container(
                    ft.Column([ft.Container(height=14, bgcolor="#07080A"),
                               ft.Container(ft.Container(strip_text, height=32, bgcolor=PAPER, border_radius=4,
                                                         padding=ft.Padding.symmetric(horizontal=10),
                                                         alignment=ft.Alignment.CENTER_LEFT),
                                            padding=ft.Padding.only(left=14, right=14, top=10, bottom=12))],
                              spacing=0, tight=True),
                    bgcolor="#1F222B", border_radius=14, clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                    padding=ft.Padding.only(top=12)),
                gap(12)]
        return scaffold(app, body, top=chrome(app, step), bottom=[why, cta], keyboard=keyboard)

    if step == "promise":
        def create(e):
            session.printing_live = True
            app.go("/wizard/printing")
        cta = button(t("Create my card"), create, disabled=not wizard_data["promised"])
        why = reason(t("Tick the box to continue"))
        why.visible = not wizard_data["promised"]

        box = ft.Checkbox(value=wizard_data["promised"], active_color=TEXT, check_color="#0A0B0E")

        def ticked(e=None, toggle=False):
            if toggle:  # A tap on the sentence ticks the box too: the whole row is the touch target
                box.value = not box.value
            wizard_data["promised"] = bool(box.value)
            cta.disabled = why.visible = not wizard_data["promised"]
            app.page.update()
        box.on_change = ticked
        check = ft.Container(  # Checkbox + wrapping label (Checkbox(label=…) would clip a long sentence)
            ft.Row([box, ft.Container(tx(t("I have stored my passphrase somewhere safe"), 16, "m", TEXT, height=1.25),
                                      expand=True)], spacing=4, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            bgcolor=SURFACE, border_radius=14, padding=ft.Padding.only(left=4, right=14, top=6, bottom=6),
            on_click=lambda e: ticked(toggle=True))
        summary = ft.Row([cap(t("HINT")), ft.Container(tx(wizard_data["hint"], 15, "m", TEXT, lines=2, italic=True),
                                                       expand=True)],
                         spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER)
        body = [gap(8), ft.Row([pass_card(preview(session), width, height)], alignment=ft.MainAxisAlignment.CENTER),
                gap(10), ft.Container(summary, padding=ft.Padding.symmetric(horizontal=4)),
                gap(18), title(t("One promise before we print it"), size=26), gap(14),
                notice(ft.Icons.WARNING_AMBER, t(
                    "If you forget your passphrase, nobody can recover it, and the recordings that rely on you may "
                    "never be decrypted.")),
                gap(12), check, gap(12)]
        return scaffold(app, body, top=chrome(app, step), bottom=[why, cta])

    if step == "printing":
        live, session.printing_live = session.printing_live, False
        status = tx(t("Generating key {n} of 3", n=2), 17, "s", TEXT)
        dots = [ft.Container(width=34, height=6, border_radius=3, bgcolor=TEXT if i < 2 else LINE) for i in range(3)]
        ring = ft.ProgressRing(width=22, height=22, stroke_width=2.5, color=TEXT)
        if live:
            status.value = t("Preparing…")
            for dot in dots:
                dot.bgcolor = LINE

            async def run():
                await asyncio.sleep(0.7)
                for number in (1, 2, 3):
                    status.value = t("Generating key {n} of 3", n=number)
                    for i, dot in enumerate(dots):
                        dot.bgcolor = TEXT if i < number else LINE
                    app.page.update()
                    await asyncio.sleep(1.0)
                session.create_from_wizard()
                session.reset_wizard()
                app.go("/wizard/ready")
            app.page.run_task(run)
        body = [gap(64), ft.Row([ft.Container(pass_card(preview(session), width, height), opacity=0.85)],
                                alignment=ft.MainAxisAlignment.CENTER),
                gap(34),
                ft.Row([ring, tx(t("Printing your card…"), 26, "b", TEXT)], spacing=12,
                       alignment=ft.MainAxisAlignment.CENTER),
                gap(18), ft.Row(dots, spacing=8, alignment=ft.MainAxisAlignment.CENTER), gap(10),
                ft.Row([status], alignment=ft.MainAxisAlignment.CENTER), gap(18),
                tx(t("This can take a few minutes on a phone. Keep the app open."), 15, "r", MUTED,
                   align=ft.TextAlign.CENTER, height=1.35)]
        return scaffold(app, body)  # No Back, no Close while keys are generated

    # ready
    card = session.card("new")
    if card is None:
        card = session.create_from_wizard()
        session.reset_wizard()
    body = [gap(28), ft.Row([pass_card(card, width, height)], alignment=ft.MainAxisAlignment.CENTER), gap(26),
            ft.Row([ft.Icon(ft.Icons.CHECK_CIRCLE, color=GREEN, size=28), tx(t("Your card is ready"), 28, "b", TEXT)],
                   spacing=10),
            gap(8),
            tx(t("Its colour comes from its ID: it will look the same on every device."), 15.5, "r", MUTED,
               height=1.35),
            gap(18),
            rows_panel(
                action_row(ft.Icons.CLOUD_UPLOAD_OUTLINED, t("Publish it"),
                           t("So that people can choose you as Key Guardian"),
                           lambda e: app.go("/card/new/publish"), icon_color=AMBER),
                action_row(ft.Icons.SAVE_ALT, t("Make a backup"), t("A ZIP archive to keep somewhere safe"),
                           lambda e: app.go("/card/new/backup"))),
            gap(12)]
    return scaffold(app, body, bottom=[button(t("Later"), lambda e: app.go("/"), kind="secondary")])
