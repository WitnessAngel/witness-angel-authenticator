"""Requests: the list of paper tickets, and the full-screen decision flow (review, unlock, confirm)."""
import flet as ft

from fake import n_recordings, plural, t
from kit import (
    BG, GREEN, GREEN_INK, INK, INK_MUTED, LINE, MUTED, PAPER, RED, RED_INK, SURFACE, TEXT, alpha, button, cap,
    card_tag, dashed_line, field, gap, mini_card, mono, notice, panel, paper, place_label, segmented, stamp,
    status_stamp, tx,
)
from shell import bar, reason, scaffold, steps, title
from screens_card import hint_box


def key_count(request):
    return sum(keys for _name, _uid, keys in request["recordings"])


def n_keys(count):
    return plural(count, "1 of your keys", "{n} of your keys")


# ------------------------------------------------------------------ list

def list_ticket(app, request):
    card = app.S.card(request["card"])
    answered = request["status"] != "PENDING"
    mark = status_stamp(request["status"]) or ft.Icon(ft.Icons.CHEVRON_RIGHT, color=INK_MUTED, size=22)
    content = ft.Column([
        ft.Row([tx(n_recordings(len(request["recordings"])), 18.5, "s", INK), ft.Container(expand=True),
                cap(t(request["received"]), INK_MUTED)], vertical_alignment=ft.CrossAxisAlignment.CENTER),
        tx(t("“{text}”", text=t(request["description"])), 14.5, "r", INK_MUTED, lines=2, height=1.25),
        gap(2),
        ft.Row([tx(t("for"), 13.5, "r", INK_MUTED), ft.Container(card_tag(card), expand=True), mark], spacing=6,
               vertical_alignment=ft.CrossAxisAlignment.CENTER),
    ], spacing=5, tight=True)
    return paper(content, card, on_click=lambda e: app.go("/requests/" + request["id"]), dim=answered)


def requests_list(app, tab="waiting"):
    session = app.S
    pending = session.pending()
    items = pending if tab == "waiting" else session.history
    body = [gap(8), title(t("Requests")), gap(14),
            segmented([("waiting", "%s · %d" % (t("Waiting"), len(pending))),
                       ("answered", "%s · %d" % (t("Answered"), len(session.history)))], tab,
                      lambda value: app.go("/requests" if value == "waiting" else "/requests/history")),
            gap(16)]
    if not items:
        empty = t("You will be asked here when someone needs your approval to decrypt recordings.") \
            if tab == "waiting" else t("No request handled yet.")
        body += [gap(40), ft.Row([ft.Icon(ft.Icons.CONFIRMATION_NUMBER_OUTLINED, color=LINE, size=64)],
                                 alignment=ft.MainAxisAlignment.CENTER), gap(12)]
        if tab == "waiting":
            body.append(tx(t("No pending request"), 18, "s", TEXT, align=ft.TextAlign.CENTER))
        body += [gap(6), tx(empty, 15, "r", MUTED, align=ft.TextAlign.CENTER, height=1.35)]
    for request in items:
        body += [list_ticket(app, request), gap(10)]
    return scaffold(app, body, top=bar(app, back="/", center=tx(t("Wallet"), 15, "m", MUTED)))


# ------------------------------------------------------------------ the ticket, in full

def big_ticket(app, request, card, mark=None):
    count = len(request["recordings"])
    top = paper(
        ft.Column([
            ft.Row([cap(t("REQUEST TO DECRYPT"), INK_MUTED), ft.Container(expand=True),
                    cap(t(request["received"]), INK_MUTED)]),
            ft.Row([ft.Container(tx(n_recordings(count), 34, "b", INK, height=1.1), expand=True), *([mark] if mark
                                                                                                    else [])],
                   vertical_alignment=ft.CrossAxisAlignment.CENTER),
            tx(t("“{text}”", text=t(request["description"])), 16.5, "m", INK, height=1.3),
            gap(6),
            ft.Row([ft.Column([cap(t("FROM"), INK_MUTED),
                               mono("%s …%s" % (t("Requester"), request["requester"]), 12.5, INK, lines=1)],
                              spacing=2, tight=True, expand=True),
                    ft.Column([cap(t("RECEIVED"), INK_MUTED), tx(t(request["received_abs"]), 14, "m", INK, lines=1)],
                              spacing=2, tight=True, expand=True)], spacing=10),
        ], spacing=5, tight=True),
        card, radius=ft.BorderRadius.only(top_left=20, top_right=20, bottom_left=14, bottom_right=14),
        padding=ft.Padding.only(left=22, right=16, top=16, bottom=16))

    details = ft.Column([
        cap(t("Request ID"), INK_MUTED), mono(request["uid"], 11, INK),
        cap(t("Requester ID"), INK_MUTED), mono(request["requester_uid"], 11, INK),
        cap(t("Requester's response key"), INK_MUTED), mono(request["response_key"], 11, INK),
    ], spacing=2, tight=True, visible=False)
    chevron = ft.Icon(ft.Icons.EXPAND_MORE, color=INK_MUTED, size=20)

    def toggle(e):
        details.visible = not details.visible
        chevron.icon = ft.Icons.EXPAND_LESS if details.visible else ft.Icons.EXPAND_MORE
        app.page.update()
    recordings = [ft.Row([ft.Icon(ft.Icons.VIDEOCAM_OUTLINED, size=16, color=INK_MUTED),
                          ft.Container(mono(name, 12, INK, lines=1), expand=True),
                          tx(plural(keys, "1 key", "{n} keys"), 13, "r", INK_MUTED)], spacing=8)
                  for name, _uid, keys in request["recordings"]]
    bottom = paper(
        ft.Column([
            ft.Row([ft.Column([cap(t("ADDRESSED TO"), INK_MUTED), card_tag(card)], spacing=3, tight=True, expand=True),
                    ft.Column([cap(t("ASKS FOR"), INK_MUTED), tx(n_keys(key_count(request)), 14, "s", INK)],
                              spacing=3, tight=True, expand=True)], spacing=10),
            gap(6), cap(t("RECORDINGS"), INK_MUTED), *recordings, gap(2),
            ft.Container(ft.Row([tx(t("Technical details"), 13.5, "m", INK_MUTED), chevron], spacing=2, tight=True),
                         on_click=toggle, height=36, alignment=ft.Alignment.CENTER_LEFT),
            details,
        ], spacing=5, tight=True),
        card, radius=ft.BorderRadius.only(top_left=14, top_right=14, bottom_left=20, bottom_right=20),
        padding=ft.Padding.only(left=22, right=16, top=14, bottom=8))
    tear = ft.Container(dashed_line(), bgcolor=PAPER, padding=ft.Padding.symmetric(horizontal=16),
                        margin=ft.Margin.symmetric(horizontal=14))
    return ft.Column([top, tear, bottom], spacing=0, tight=True, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)


def flow_bar(app, request, step, label, back=None):
    return bar(app, back=back, close="/requests", center=steps(step, 3, label))


# ------------------------------------------------------------------ step 1: review

def review(app, request):
    card = app.S.card(request["card"])
    request_id = request["id"]
    if request["status"] != "PENDING":  # Answered: the stamped ticket, read-only
        body = [gap(8), big_ticket(app, request, card, status_stamp(request["status"])), gap(14),
                tx(t("Answered on {date}", date=t(request["received"])), 14.5, "r", MUTED, align=ft.TextAlign.CENTER),
                gap(16)]
        return scaffold(app, body, top=bar(app, back="/requests/history"))
    body = [gap(8), big_ticket(app, request, card), gap(14),
            tx(t("If you approve, the requester can decrypt these recordings with your keys."), 14.5, "r", MUTED,
               align=ft.TextAlign.CENTER, height=1.35), gap(12)]
    bottom = [ft.Row([button(t("Reject"), lambda e: app.go("/requests/%s/reject" % request_id), kind="danger-outline",
                             expand=2),
                      button(t("Continue"), lambda e: app.go("/requests/%s/passphrase" % request_id), expand=3,
                             icon=ft.Icons.ARROW_FORWARD)], spacing=10)]
    return scaffold(app, body, top=flow_bar(app, request, 1, t("Review")), bottom=bottom)


def summary_line(request, card):
    """The request in one paper line, to keep it in sight on the following steps."""
    return paper(
        ft.Row([ft.Column([tx(n_recordings(len(request["recordings"])), 16, "s", INK),
                           tx(t("“{text}”", text=t(request["description"])), 13.5, "r", INK_MUTED, lines=2, height=1.2)], spacing=1, tight=True,
                          expand=True)]),
        card, radius=14, padding=ft.Padding.only(left=20, right=14, top=9, bottom=9))


# ------------------------------------------------------------------ step 2: unlock (passphrase)

def unlock(app, request, variant=None):
    card = app.S.card(request["card"])
    request_id = request["id"]
    wrong = variant == "wrong"
    entry = field(t("Passphrase"), "wrong" if wrong else "", password=True, autofocus=variant is None,
                  error=t("Wrong passphrase, please try again") if wrong else None)

    def submit(e=None):
        if app.S.passphrase_ok(entry.value):
            app.go("/requests/%s/confirm" % request_id)
        else:  # Stay here, say it under the field, keep the hint in sight; nothing was sent
            entry.error = t("Wrong passphrase, please try again")
            app.page.update()
            app.focus(entry)
    entry.on_submit = submit
    body = [gap(8), mini_card(card, app.S.offline), gap(8), summary_line(request, card), gap(18),
            title(t("Unlock your keys"),
                  t("Your passphrase unlocks your keys on this phone only; it is never sent.")),
            gap(14), hint_box(card), gap(12), entry, gap(12)]
    return scaffold(app, body, top=flow_bar(app, request, 2, t("Unlock"), back="/requests/" + request_id),
                    bottom=[button(t("Unlock keys"), submit, icon=ft.Icons.LOCK_OPEN)],
                    keyboard=variant == "keyboard")


# ------------------------------------------------------------------ step 3: confirm

def confirm(app, request):
    card = app.S.card(request["card"])
    request_id = request["id"]

    def approve(e):
        app.S.decide(request_id, "ACCEPTED")
        app.go("/requests/%s/done" % request_id)

    def row(label, *values):
        return ft.Container(ft.Column([cap(label), *values], spacing=3, tight=True),
                            padding=ft.Padding.symmetric(horizontal=16, vertical=11))
    line = lambda: ft.Container(height=1, bgcolor=LINE, margin=ft.Margin.only(left=16))
    names = [mono(name, 12, MUTED, lines=1) for name, _uid, _keys in request["recordings"][:3]]
    body = [gap(8),
            ft.Container(
                ft.Row([ft.Icon(ft.Icons.LOCK_OPEN, color=GREEN, size=20),
                        ft.Container(tx("%s %s" % (t("Keys unlocked."), t("Nothing has left this phone yet.")), 15,
                                        "m", TEXT, height=1.25), expand=True)], spacing=10),
                bgcolor=alpha(GREEN, 0.10), border=ft.Border.all(1, alpha(GREEN, 0.45)), border_radius=14,
                padding=ft.Padding.symmetric(horizontal=14, vertical=12)),
            gap(20), title(t("Approve and send?")), gap(14),
            panel(row(t("YOU ARE ABOUT TO GIVE"),
                      mono("%s …%s" % (t("Requester"), request["requester"]), 14, TEXT)),
                  line(),
                  row(t("ACCESS TO"), tx(n_recordings(len(request["recordings"])), 16.5, "s", TEXT), *names),
                  line(),
                  row(t("WITH"), ft.Row([card_tag(card, on_paper=False),
                                         tx("· " + n_keys(key_count(request)), 13.5, "r", MUTED)], spacing=6))),
            gap(12),
            ft.Row([ft.Icon(ft.Icons.WARNING_AMBER, size=18, color=MUTED),
                    tx(t("This cannot be undone."), 14.5, "r", MUTED)], spacing=8,
                   alignment=ft.MainAxisAlignment.CENTER), gap(12)]
    bottom = [button(t("Approve request"), approve, kind="approve", icon=ft.Icons.CHECK),
              button(t("Cancel, send nothing"), lambda e: app.go("/requests/" + request_id), kind="quiet", height=48)]
    return scaffold(app, body, top=flow_bar(app, request, 3, t("Confirm"),
                                            back="/requests/%s/passphrase" % request_id), bottom=bottom)


# ------------------------------------------------------------------ receipts and rejection

def receipt(app, request, approved):
    card = app.S.card(request["card"])
    heading = t("Request approved") if approved else t("Request rejected")
    text = t("The requester has been given your keys for these recordings. Your passphrase stayed on this phone.") \
        if approved else t("The requester has been told that you refused. Nothing was decrypted.")
    mark = stamp(t("APPROVED"), GREEN_INK) if approved else stamp(t("REJECTED"), RED_INK)
    ticket = paper(
        ft.Column([
            ft.Row([ft.Container(tx(n_recordings(len(request["recordings"])), 24, "b", INK), expand=True), mark],
                   vertical_alignment=ft.CrossAxisAlignment.CENTER),
            tx(t("“{text}”", text=t(request["description"])), 14.5, "r", INK_MUTED, lines=2, height=1.25),
            gap(2),
            ft.Row([tx(t("for"), 13.5, "r", INK_MUTED), card_tag(card)], spacing=6)], spacing=5, tight=True),
        card, padding=ft.Padding.only(left=22, right=16, top=16, bottom=16))
    body = [gap(56), ticket, gap(28),
            ft.Row([ft.Icon(ft.Icons.CHECK_CIRCLE if approved else ft.Icons.CANCEL,
                            color=GREEN if approved else RED, size=28),
                    ft.Container(tx(heading, 28, "b", TEXT, height=1.12), expand=True)], spacing=10),
            gap(8), tx(text, 15.5, "r", MUTED, height=1.35)]
    waiting = app.S.pending()
    bottom = []
    if waiting:
        bottom.append(button("%s (%d)" % (t("Next request"), len(waiting)),
                             lambda e: app.go("/requests/" + waiting[0]["id"]), icon=ft.Icons.ARROW_FORWARD))
    bottom.append(button(t("Back to wallet"), lambda e: app.go("/"), kind="secondary" if waiting else "primary"))
    return scaffold(app, body, bottom=bottom)


def reject(app, request):
    card = app.S.card(request["card"])
    request_id = request["id"]

    def run(e):
        app.S.decide(request_id, "REJECTED")
        app.go("/requests/%s/rejected" % request_id)
    body = [gap(8), summary_line(request, card), gap(22),
            title(t("Reject this request?"),
                  t("The requester will not be able to decrypt these recordings with your keys. This cannot be "
                    "undone.")),
            gap(14),
            ft.Row([ft.Icon(ft.Icons.INFO_OUTLINE, size=18, color=MUTED),
                    ft.Container(tx(t("No passphrase is needed to reject."), 14.5, "r", MUTED), expand=True)],
                   spacing=8), gap(12)]
    bottom = [button(t("Reject request"), run, kind="danger", icon=ft.Icons.CLOSE),
              button(t("Keep it waiting"), lambda e: app.go("/requests/" + request_id), kind="secondary")]
    return scaffold(app, body, top=bar(app, back="/requests/" + request_id, close="/requests"), bottom=bottom)
