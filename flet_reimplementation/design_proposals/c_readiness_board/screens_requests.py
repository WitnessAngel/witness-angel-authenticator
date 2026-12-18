"""Requests: a three-lane board on wide screens (waiting / approved / rejected), tabs on narrow ones,
a detail whose action bar turns in place into the passphrase prompt or the reject confirmation."""
import asyncio
import re

import flet as ft

from fake_data import T, D, TODAY
from shell import shell, page_head, page_body, pad, AUTO
from ui_kit import (
    INK, PAPER, PAPER_DEEP, CARD, LINE, TEXT, BODY, MUTED, LINK, TONES, W6, W7, CENTER, START, STRETCH, ELLIPSIS,
    txt, h1, h2, muted, label, chip, glyph, card, note, kv, divider, icon_text, btn, icon_btn, field, pill_tabs,
    Tile, TileGroup,
)


def plural(n, one_en, many_en, one_fr=None, many_fr=None):
    return (T(one_en, one_fr) if n == 1 else T(many_en, many_fr)).format(n=n)


def status_chip(request):
    if request.status == "PENDING":
        return chip(T("Waiting {t}", "En attente depuis {t}").format(t=request.waited), "warn", ft.Icons.SCHEDULE)
    if request.status == "ACCEPTED":
        return chip(T("Approved on {d}", "Approuvée le {d}").format(d=D(request.answered)), "ok", ft.Icons.CHECK)
    return chip(T("Rejected on {d}", "Rejetée le {d}").format(d=D(request.answered)), "bad", ft.Icons.CLOSE)


def request_card(A, request, selected=False, lines=3):
    """One request as a card: whole card clickable, opens the detail."""
    pending = request.status == "PENDING"
    recordings = plural(len(request.recordings), "1 recording", "{n} recordings", "1 enregistrement",
                        "{n} enregistrements")
    keys = plural(request.key_count, "1 key", "{n} keys", "1 clé", "{n} clés")
    return ft.Container(
        bgcolor=CARD, border_radius=18, padding=14, on_click=lambda e: A.go("/requests/" + request.id),
        border=ft.Border.all(1.5, INK if selected else LINE),
        content=ft.Column(spacing=9, tight=True, controls=[
            ft.Row([status_chip(request), ft.Container(expand=True),
                    muted(D(request.received.split(",")[0]), size=12)], spacing=6),
            ft.Text(request.description, size=14, weight=W6, color=TEXT, max_lines=lines, overflow=ELLIPSIS),
            ft.Row([icon_text(ft.Icons.VIDEOCAM_OUTLINED, recordings), icon_text(ft.Icons.KEY_OUTLINED, keys),
                    ft.Container(expand=True),
                    ft.Row([ft.Text(T("Review", "Examiner") if pending else T("Details", "Détails"), size=13,
                                    weight=W7, color=LINK),
                            ft.Icon(ft.Icons.CHEVRON_RIGHT, size=18, color=LINK)], spacing=0, tight=True)],
                   spacing=12, vertical_alignment=CENTER)]))


_MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def recording_title(name):
    """Recorders name their files `<date>_<time>_<source>.mp4.crypt`: say it in plain words when we can."""
    match = re.match(r"(\d{4})(\d{2})(\d{2})_(\d{2})(\d{2})\d{2}_(.+?)\.mp4\.crypt$", name)
    if not match:
        return name
    year, month, day, hour, minute, source = match.groups()
    when = D("%d %s %s" % (int(day), _MONTHS[int(month) - 1], year))
    return "%s · %s, %s:%s" % (source.replace("_", " ").capitalize(), when, hour, minute)


def request_body(A, request, title_size=18):
    """Detail of a request: plain summary first, recordings and technical data on demand."""
    keys, recordings = request.key_count, len(request.recordings)
    if recordings == 1:
        summary = plural(keys, "This request asks you to unlock 1 key for 1 recording.",
                         "This request asks you to unlock {n} keys for 1 recording.")
    else:
        summary = "This request asks you to unlock {k} keys for {m} recordings.".format(k=keys, m=recordings)
    group = TileGroup()
    tiles = []
    for recording in request.recordings:
        decrypted = request.status == "ACCEPTED"
        rows = []
        for key in recording.keys:
            rows.append(kv([("Authenticator key", key),
                            ("Decryption status", "Decrypted" if decrypted else "Pending")], key_width=128))
        rows += [divider(), kv([("File", recording.name), ("Recording ID", recording.uid_tail),
                                *recording.meta.items()], key_width=128)]
        tiles.append(Tile(
            group, glyph("info", icon=ft.Icons.VIDEOCAM_OUTLINED, size=32), recording_title(recording.name),
            plural(len(recording.keys), "1 of your keys is needed", "{n} of your keys are needed"),
            body=ft.Column(rows, spacing=10, tight=True), title_size=13.5).control)
    tiles.append(Tile(
        group, glyph("later", icon=ft.Icons.DESCRIPTION_OUTLINED, size=32), "Technical details",
        "Identifiers of the request and of the requester",
        body=kv([("Request ID", request.uid), ("Requester ID", request.requester),
                 ("Requester's response key", request.response_key)], key_width=128), title_size=13.5).control)
    return ft.Column(spacing=12, horizontal_alignment=STRETCH, controls=[
        ft.Row([status_chip(request), muted("Received on %s" % request.received)], spacing=10, wrap=True,
               run_spacing=6, vertical_alignment=CENTER),
        ft.Text(request.description, size=title_size, weight=W7, color=TEXT, selectable=True),
        note(summary, "info", ft.Icons.KEY_OUTLINED),
        label("Recordings"),
        *tiles])


class DecisionPanel:
    """The action bar of a pending request. Approve and Reject do not open a dialog: the bar itself
    grows into the passphrase prompt (with the hint) or into the reject confirmation."""

    def __init__(self, A, keyring, request, mode="idle", after="/requests", docked=True, inset=16):
        self.A, self.keyring, self.request, self.after = A, keyring, request, after
        self.box = ft.Container(
            padding=ft.Padding.symmetric(horizontal=inset, vertical=14), bgcolor=CARD,
            border=ft.Border.only(top=ft.BorderSide(1, LINE)) if docked else ft.Border.all(1, LINE),
            border_radius=0 if docked else 18,
            shadow=ft.BoxShadow(blur_radius=18, color="#1A0B2545", offset=ft.Offset(0, -4)) if docked else None)
        self.show(mode, update=False)

    def show(self, mode, update=True):
        self.box.content = getattr(self, "_" + mode)()
        if update:
            self.box.update()

    def _answered(self):
        accepted = self.request.status == "ACCEPTED"
        text = ("You approved this request on %s." if accepted else "You rejected this request on %s.") \
            % self.request.answered
        return note(text, "ok" if accepted else "bad", ft.Icons.CHECK_CIRCLE if accepted else ft.Icons.BLOCK)

    def _idle(self):
        if self.request.status != "PENDING":
            return self._answered()
        return ft.Column(spacing=10, tight=True, horizontal_alignment=STRETCH, controls=[
            muted("Approving needs your passphrase. Rejecting cannot be undone."),
            ft.Row([btn("Reject", lambda e: self.show("reject"), kind="danger-outline", icon=ft.Icons.CLOSE, expand=2),
                    btn("Approve…", lambda e: self.show("accept"), icon=ft.Icons.CHECK, expand=3)], spacing=10)])

    def _prompt(self, wrong):
        self.passphrase = field("Passphrase", password=True, autofocus=True, value="lisbon in the summer" if wrong else "",
                                on_submit=self.approve)
        if wrong:
            self.passphrase.error = "Wrong passphrase, please try again"
        return ft.Column(spacing=10, tight=True, horizontal_alignment=STRETCH, controls=[
            ft.Row([h2("Approve this request"), ft.Container(expand=True),
                    icon_btn(ft.Icons.CLOSE, "Cancel", lambda e: self.show("idle"))], vertical_alignment=CENTER),
            txt("Your passphrase unlocks your keys on this device only; it is never sent.", size=13),
            icon_text(ft.Icons.LIGHTBULB_OUTLINE, "Hint: " + self.keyring.hint, color=TONES["info"][0], size=13),
            self.passphrase,
            ft.Row([btn("Cancel", lambda e: self.show("idle"), kind="ghost-ink"),
                    btn("Unlock and approve", self.approve, icon=ft.Icons.LOCK_OPEN, expand=True)], spacing=10)])

    def _accept(self):
        return self._prompt(False)

    def _wrong(self):
        return self._prompt(True)

    def _reject(self):
        return ft.Column(spacing=10, tight=True, horizontal_alignment=STRETCH, controls=[
            h2("Reject this request?"),
            txt("The requester will not be able to decrypt these recordings with your keys. "
                "This cannot be undone.", size=13),
            ft.Row([btn("Cancel", lambda e: self.show("idle"), kind="ghost-ink"),
                    btn("Reject", self.reject, kind="danger", icon=ft.Icons.CLOSE, expand=True)], spacing=10)])

    def _busy(self):
        return ft.Row([ft.ProgressRing(width=20, height=20, stroke_width=2.5, color=INK),
                       txt("Unlocking keys…", weight=W6, color=TEXT)], spacing=12)

    def approve(self, e=None):
        value = (self.passphrase.value or "").strip()
        if not value or value.lower() == "wrong":  # Prototype rule: anything but "wrong" is the right passphrase
            self.passphrase.error = "Wrong passphrase, please try again"
            self.passphrase.update()
            return
        self.show("busy")

        async def finish():
            await asyncio.sleep(0.9)
            self.request.status, self.request.answered = "ACCEPTED", TODAY
            self.A.toast("Request approved")
            self.A.go(self.after)

        self.A.page.run_task(finish)

    def reject(self, e=None):
        self.request.status, self.request.answered = "REJECTED", TODAY
        self.A.toast("Request rejected")
        self.A.go(self.after)


def _empty(icon, title, text):
    return ft.Container(
        padding=ft.Padding.symmetric(horizontal=18, vertical=26), border_radius=18, bgcolor=CARD,
        border=ft.Border.all(1, LINE),
        content=ft.Column(spacing=8, tight=True, horizontal_alignment=CENTER, controls=[
            glyph("info", icon=icon, size=48),
            ft.Text(title, size=15, weight=W7, color=TEXT, text_align=ft.TextAlign.CENTER),
            ft.Text(text, size=13, color=MUTED, text_align=ft.TextAlign.CENTER)]))


def _blocked(A, keyring):
    """Why there is no inbox for this keyring, and the one thing to do about it."""
    if not keyring.connected:
        return _empty(ft.Icons.USB_OFF, "This keyring is not connected",
                      "Plug in the USB key “%s” to see and answer its requests." % keyring.label)
    return ft.Column(spacing=12, horizontal_alignment=STRETCH, controls=[
        _empty(ft.Icons.CLOUD_OFF_OUTLINED, "Not published yet",
               "Once published, the requests of people who need your approval will appear here."),
        ft.Row([btn("Publish this authenticator", lambda e: A.go("/board/publish"), icon=ft.Icons.PUBLIC)],
               alignment=ft.MainAxisAlignment.CENTER)])


def _lane(title, tone, count, controls, empty_text):
    fg, _, solid = TONES[tone]
    body = controls or [ft.Container(ft.Text(empty_text, size=13, color=MUTED), padding=10)]
    return ft.Container(
        expand=True, bgcolor=PAPER_DEEP, border_radius=22, padding=14,
        content=ft.Column(spacing=10, horizontal_alignment=STRETCH, controls=[
            ft.Row([ft.Container(width=10, height=10, border_radius=10, bgcolor=solid), label(title, color=TEXT),
                    ft.Container(ft.Text(str(count), size=11.5, weight=W7, color=fg), bgcolor=CARD, border_radius=999,
                                 padding=ft.Padding.symmetric(horizontal=8, vertical=1))], spacing=8),
            *body]))


def requests_screen(A, path):
    keyring = A.S.current
    request = keyring.request(path[0]) if path else None
    if request is not None:
        mode = path[1] if len(path) > 1 else "idle"
        if mode == "accept" and len(path) > 2 and path[2] == "wrong":
            mode = "wrong"
        return _detail_screen(A, keyring, request, mode if mode in ("idle", "accept", "wrong", "reject") else "idle")
    tab = "history" if (path and path[0] == "history") else "pending"
    subtitle = "%s · %s" % (keyring.owner, keyring.place)
    refresh = icon_btn(ft.Icons.REFRESH, "Refresh", lambda e: A.toast("Requests are up to date"), color=TEXT)
    head = page_head(A, T("Requests", "Demandes"), subtitle, actions=[refresh])
    blocked = not keyring.connected or not keyring.published
    pending, answered = keyring.pending, keyring.answered
    approved = [r for r in answered if r.status == "ACCEPTED"]
    rejected = [r for r in answered if r.status == "REJECTED"]
    if A.narrow:
        if blocked:
            sections = [pad(A, head), pad(A, _blocked(A, keyring))]
        else:
            tabs = pill_tabs([("pending", "Waiting", len(pending), True), ("history", "Answered", len(answered))], tab,
                             lambda value: A.go("/requests" if value == "pending" else "/requests/history"))
            if tab == "pending":
                cards = [request_card(A, r) for r in pending] or [_empty(
                    ft.Icons.INBOX_OUTLINED, "No pending request",
                    "You will be asked here when someone needs your approval to decrypt recordings.")]
            else:
                cards = [request_card(A, r) for r in answered] or [_empty(
                    ft.Icons.HISTORY, "No request handled yet", "The requests you approve or reject are kept here.")]
            sections = [pad(A, head), pad(A, tabs), *[pad(A, c) for c in cards]]
        return shell(A, "requests", page_body(A, sections))
    if blocked:
        content = page_body(A, [head, ft.Row([ft.Container(_blocked(A, keyring), width=460)])], spacing=20)
        return shell(A, "requests", content)
    lanes = ft.Row(spacing=16, vertical_alignment=START, controls=[
        _lane("Waiting for you", "warn", len(pending), [request_card(A, r) for r in pending],
              "No pending request. You will be asked here when someone needs your approval to decrypt recordings."),
        _lane("Approved", "ok", len(approved), [request_card(A, r) for r in approved], "No request approved yet."),
        _lane("Rejected", "bad", len(rejected), [request_card(A, r) for r in rejected], "No request rejected yet.")])
    return shell(A, "requests", page_body(A, [head, lanes], spacing=20))


def _detail_screen(A, keyring, request, mode):
    panel = DecisionPanel(A, keyring, request, mode=mode, docked=True, inset=16 if A.narrow else 24)
    if A.narrow:
        head = ft.Container(page_head(A, "Request", back="/requests"),
                            padding=ft.Padding.only(left=6, right=16, top=10, bottom=4))
        body = ft.Column([head, ft.Container(request_body(A, request), padding=ft.Padding.only(left=16, right=16,
                                                                                               bottom=20))],
                         spacing=4, horizontal_alignment=STRETCH)
        return shell(A, "requests", body, docked=panel.box, tabs=False)
    pending, answered = keyring.pending, keyring.answered
    queue = [label("Waiting for you"), *[request_card(A, r, selected=r is request, lines=2) for r in pending]]
    if not pending:
        queue.append(muted("No pending request."))
    queue += [ft.Container(height=4), label("Answered"),
              *[request_card(A, r, selected=r is request, lines=2) for r in answered]]
    left = ft.Container(ft.Column(queue, spacing=10, scroll=AUTO, horizontal_alignment=STRETCH), width=372,
                        padding=ft.Padding.only(left=32, top=26, bottom=20, right=4))
    detail = ft.Container(
        expand=True, margin=ft.Margin.only(left=20, right=32, top=26, bottom=26), bgcolor=CARD, border_radius=22,
        border=ft.Border.all(1, LINE), clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        content=ft.Column(spacing=0, horizontal_alignment=STRETCH, controls=[
            ft.Container(ft.Column([ft.Container(request_body(A, request, title_size=20), padding=24)], scroll=AUTO,
                                   horizontal_alignment=STRETCH), expand=True),
            panel.box]))
    content = ft.Row([left, detail], spacing=0, expand=True, vertical_alignment=STRETCH)
    return shell(A, "requests", content, scroll=False)
