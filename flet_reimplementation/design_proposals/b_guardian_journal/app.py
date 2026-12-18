"""Design proposal B: "The guardian's journal".

A clickable Flet 1.0 prototype of the Witness Angel Authenticator. Fake in-memory data only: no wacryptolib, no
gateway, no service of the real app, and no file is read or written (the fonts of `assets/` are only served).

Every screen and state has a URL route (see README.md), so screenshots can be taken without clicking:
    /welcome  /wizard/passphrase-errors  /  /state/not-published  /requests/1/accept  /palette  /settings ...
Optional route prefixes: /fr (French), /night (dark theme), e.g. /fr/night/requests/1.

Run:  <python> app.py          then open http://127.0.0.1:8602/
Prototype rule: any passphrase of 20 characters or more is "correct"; a shorter one is "wrong".
"""
import asyncio
import hashlib
import logging
import os
import random
import struct
import zlib

import flet as ft

PORT = 8602
WIDE_BREAKPOINT = 900  # px: stream + detail side by side at or above, one pane below
HERE = os.path.dirname(os.path.abspath(__file__))
SERIF, SERIF_BOLD, SERIF_ITALIC, MONO = "Spectral", "Spectral SemiBold", "Spectral Italic", "Plex Mono"
W500, W600, W700 = ft.FontWeight.W_500, ft.FontWeight.W_600, ft.FontWeight.W_700
START, CENTER, END, STRETCH = (ft.CrossAxisAlignment.START, ft.CrossAxisAlignment.CENTER, ft.CrossAxisAlignment.END,
                               ft.CrossAxisAlignment.STRETCH)
ELLIPSIS = ft.TextOverflow.ELLIPSIS
I = ft.Icons
logger = logging.getLogger("guardian_journal")


class Palette(dict):
    __getattr__ = dict.__getitem__


PAPER = Palette(
    bg="#F4EFE4", surface="#FFFCF6", sunken="#EBE4D4", ink="#1B2435", muted="#665F52", faint="#978F7E",
    line="#DDD4C0", line_strong="#C4B9A0", primary="#23408E", on_primary="#FFFFFF", primary_soft="#E2E8F9",
    ok="#1B6E45", ok_soft="#DDEFE2", warn="#8A5200", warn_soft="#FBEBC8", bad="#AE2A1F", bad_soft="#FAE3DE",
    on_bad="#FFFFFF", cover="#1B2435", on_cover="#F4EFE4", on_cover_muted="#AEB4C4", shadow="#1B2435")
NIGHT = Palette(
    bg="#11141B", surface="#191E28", sunken="#0B0E14", ink="#ECE6D9", muted="#A8A192", faint="#77726A",
    line="#2A303D", line_strong="#414A5E", primary="#A8BBFF", on_primary="#0F1B45", primary_soft="#222C4D",
    ok="#7AD3A0", ok_soft="#16301F", warn="#F0C36D", warn_soft="#3A2C10", bad="#FF9C91", bad_soft="#3F1F1C",
    on_bad="#3A0B07", cover="#0B0E14", on_cover="#ECE6D9", on_cover_muted="#8D93A6", shadow="#000000")

# ---------------------------------------------------------------------------------------------------- fake data

AUTHS = {
    "device": Palette(owner="Alice Martin", initials="AM", where="On this device", short_where="This device",
                      icon=I.SMARTPHONE, uid="0e9c41d7-5b2a-83f6-a1c4-7d02f3b8c841", ink="#23408E",
                      created="19 November 2026", hint="The usual one about our holidays in Brittany",
                      path="<app storage>/authenticator.keystore"),
    "usb": Palette(owner="Alice Martin (office)", initials="AO", where="USB key E: (KINGSTON)",
                   short_where="USB key E:", icon=I.USB, uid="0e7a22b0-91f4-4c0d-8e35-52c0a9e417bd", ink="#A5482A",
                   created="2 March 2026", hint="Office door code, twice, plus the cat",
                   path="E:/authenticator.keystore"),
}
KEYS = [("RSA_OAEP", "…a1f3c20b9e44"), ("RSA_OAEP", "…5d07e81ac3f2"), ("RSA_OAEP", "…c96b2f4410d8")]
GATEWAY_URL = "https://api.witnessangel.com/gateway/jsonrpc/"
BACKUP_FILE = "authenticator_b8c841.zip"

REQUESTS = {
    "1": Palette(title="Judicial request n° 42", status="PENDING", nkeys=2, nrec=2, more=0,
                 message="Burglary of 24 October at 12 rue des Lilas (case 26/01432). The investigators ask the Key "
                         "Guardians of this household to unlock the two camera recordings made that evening.",
                 requester="…3f9a61c0d2e7", uid="0e9d77a1-04c2-4be1-9d3e-6a10c5e2f7b3", when="today at 08:47",
                 short_when="today 08:47", answered="",
                 recordings=[("20261024_193000_front_door.mp4.crypt", "…77083ebd5268", 1, "Front door", "24 October 2026, 19:30 UTC"),
                             ("20261024_193000_garden.mp4.crypt", "…f2b037232614", 1, "Garden", "24 October 2026, 19:30 UTC")]),
    "2": Palette(title="Insurance claim 2026-118", status="PENDING", nkeys=1, nrec=1, more=0,
                 message="Bike accident of 3 December, boulevard Gambetta. The insurer's expert needs the dashcam "
                         "recording of that morning to settle the claim.",
                 requester="…90b4d1e85a17", uid="0e9d5c02-77ab-4f10-8c2d-1b93e0a4d6c8", when="yesterday at 16:20",
                 short_when="yesterday 16:20", answered="",
                 recordings=[("20261203_081500_dashcam.mp4.crypt", "…51c09a7e33b0", 1, "Dashcam", "3 December 2026, 08:15 UTC")]),
    "3": Palette(title="Family mediation, 14 November", status="ACCEPTED", nkeys=2, nrec=2, more=0,
                 message="Both parties agreed to share the living-room recordings of 14 November with the mediator.",
                 requester="…b27e4409cc1d", uid="0e9c9f31-52d8-49a7-b0e6-3c7715a9e204", when="on 7 December at 10:12",
                 short_when="7 Dec 10:12", answered="yesterday at 18:02",
                 recordings=[("20261114_201500_living_room.mp4.crypt", "…0a61d3f7b925", 1, "Living room", "14 November 2026, 20:15 UTC"),
                             ("20261114_204500_living_room.mp4.crypt", "…e4487c1d6a03", 1, "Living room", "14 November 2026, 20:45 UTC")]),
    "4": Palette(title="Bulk request: everything since January", status="REJECTED", nkeys=12, nrec=9, more=7,
                 message="Please unlock all the recordings made since January.",
                 requester="…6c1f0e77a2b9", uid="0e9c1b64-9e0f-4d55-a7c3-8f2046bd1e97", when="on 3 December at 22:40",
                 short_when="3 Dec 22:40", answered="on 4 December at 11:30",
                 recordings=[("20260112_070000_front_door.mp4.crypt", "…3b9e11f04c7a", 2, "Front door", "12 January 2026, 07:00 UTC"),
                             ("20260112_073000_front_door.mp4.crypt", "…d81a6e25097f", 1, "Front door", "12 January 2026, 07:30 UTC")]),
}
SCENARIOS = ("pending", "healthy", "not-published", "usb", "usb-missing", "offline")
TOPICS = ("all", "requests", "security", "publication")
SUGGESTION_WORDS = ("maple anchor violet lantern tide orchard pebble comet walnut harbor meadow copper ribbon falcon "
                    "ginger tunnel velvet saddle biscuit thunder").split()

FR = {
    # header, strip, filters, command bar
    "Guardian's journal": "Mon journal", "This device": "Cet appareil", "On this device": "Sur cet appareil",
    "Switch authenticator": "Changer d'authentifieur", "Published": "Publié", "Not published": "Non publié",
    "{n} requests": "{n} demandes", "1 request": "1 demande", "to answer": "à traiter", "No request": "Aucune demande",
    "waiting": "en attente", "Passphrase OK": "Phrase OK", "Backed up": "Sauvegardé",
    "Status": "État", "Your authenticators": "Vos authentifieurs", "Add, restore or rescan": "Ajouter, restaurer, rescanner",
    "People can choose you as Key Guardian": "On peut vous choisir comme Gardien de Clés",
    "Nobody can choose you yet": "Personne ne peut encore vous choisir",
    "Last checked on {date}, 3 keys usable": "Vérifiée le {date}, 3 clés utilisables",
    "Last backup on {date}": "Dernière sauvegarde le {date}", "USB key E:": "Clé USB E:",
    "USB key, not connected": "Clé USB, non connectée", "Needs your attention": "Demande votre attention",
    "Checked just now": "Vérifié à l'instant", "Back to the journal": "Retour au journal", "Close": "Fermer",
    "No backup": "Pas de sauvegarde", "make one": "à faire", "publish it": "à publier", "19 Nov": "19 nov.",
    "30 Nov": "30 nov.", "21 Nov": "21 nov.", "All": "Tout", "Requests": "Demandes", "Security": "Sécurité",
    "Publication": "Publication", "What do you want to do?": "Que voulez-vous faire ?",
    # stream
    "Checked 4 minutes ago": "Vérifié il y a 4 minutes", "Refresh": "Actualiser", "Waiting for you": "En attente de vous",
    "Request": "Demande", "received {when}": "reçue {when}", "today 08:47": "aujourd'hui 08:47",
    "yesterday 16:20": "hier 16:20", "today at 08:47": "aujourd'hui à 08:47", "yesterday at 16:20": "hier à 16:20",
    "Asks you to unlock {k} keys for {m} recordings.": "Vous demande de déverrouiller {k} clés pour {m} enregistrements.",
    "Asks you to unlock 1 key for 1 recording.": "Vous demande de déverrouiller 1 clé pour 1 enregistrement.",
    "Accept": "Accepter", "Reject": "Rejeter", "Read": "Lire", "Today": "Aujourd'hui", "Yesterday": "Hier",
    "Friday 4 December": "Vendredi 4 décembre", "Monday 30 November": "Lundi 30 novembre",
    "Saturday 21 November": "Samedi 21 novembre", "Thursday 19 November": "Jeudi 19 novembre",
    "You approved “{title}”": "Vous avez approuvé « {title} »", "You rejected “{title}”": "Vous avez rejeté « {title} »",
    "{k} keys unlocked for {m} recordings.": "{k} clés déverrouillées pour {m} enregistrements.",
    "Nothing was unlocked ({k} keys, {m} recordings).": "Rien n'a été déverrouillé ({k} clés, {m} enregistrements).",
    "Passphrase checked": "Phrase secrète vérifiée", "All 3 keys could be unlocked.": "Les 3 clés ont pu être déverrouillées.",
    "Backup saved": "Sauvegarde enregistrée", "On USB key E: (KINGSTON).": "Sur la clé USB E: (KINGSTON).",
    "Published on the gateway": "Publié sur la passerelle",
    "People can now choose you as Key Guardian with your Authenticator ID.":
        "Les utilisateurs peuvent maintenant vous choisir comme Gardien de Clés grâce à votre ID d'authentifieur.",
    "Copy my ID": "Copier mon ID", "Show my card": "Voir ma carte", "Authenticator created": "Authentifieur créé",
    "On this device, with 3 keys protected by your passphrase. The first page of this journal.":
        "Sur cet appareil, avec 3 clés protégées par votre phrase secrète. La première page de ce journal.",
    "Judicial request n° 42": "Réquisition judiciaire n° 42", "Insurance claim 2026-118": "Sinistre assurance 2026-118",
    "Family mediation, 14 November": "Médiation familiale, 14 novembre",
    "Bulk request: everything since January": "Demande groupée : tout depuis janvier",
    "Nothing is waiting for you": "Rien ne vous attend",
    "No one is asking for your keys": "Personne ne demande vos clés",
    "I check the gateway each time you open the app. You will find new requests here.":
        "Je vérifie la passerelle à chaque ouverture de l'application. Les nouvelles demandes apparaîtront ici.",
    "just now": "à l'instant",
    # palette
    "Suggested now": "Suggéré maintenant", "Guardian duties": "Devoirs du gardien", "Keep it safe": "Mise en sécurité",
    "Journal": "Journal", "App": "Application", "Danger zone": "Zone de danger",
    "Answer the requests": "Répondre aux demandes", "{n} waiting": "{n} en attente",
    "Check my passphrase": "Vérifier ma phrase secrète", "last checked 30 Nov": "vérifiée le 30 nov.",
    "Show my guardian card": "Afficher ma carte de gardien", "copy or share my ID": "copier ou partager mon ID",
    "Publish my authenticator": "Publier mon authentifieur", "Make a backup": "Faire une sauvegarde",
    "last one 21 Nov": "dernière le 21 nov.", "Restore from a backup": "Restaurer depuis une sauvegarde",
    "Technical details": "Détails techniques", "Refresh the status": "Actualiser le statut",
    "checked 4 min ago": "vérifié il y a 4 min", "Settings": "Paramètres", "Help": "Aide",
    "Switch to French": "Passer en français", "Switch to English": "Passer en anglais",
    "Destroy this authenticator…": "Détruire cet authentifieur…", "Enter to run": "Entrée pour lancer",
    "Esc to close": "Échap pour fermer", "Nothing matches “{q}”.": "Aucun résultat pour « {q} ».",
    "Night theme": "Thème nuit", "Paper theme": "Thème papier", "none yet": "aucune pour l'instant",
    # request detail
    "Waiting for your answer": "En attente de votre réponse", "Accepted": "Acceptée", "Rejected": "Rejetée",
    "Received {when}": "Reçue {when}", "Requester {uid} wrote": "Le demandeur {uid} a écrit",
    "This request asks you to unlock {k} keys for {m} recordings.":
        "Cette demande vous demande de déverrouiller {k} clés pour {m} enregistrements.",
    "Recordings": "Enregistrements", "1 key": "1 clé", "{n} keys": "{n} clés",
    "Approve this request": "Approuver cette demande",
    "Your passphrase unlocks your keys on this device only; it is never sent.":
        "Votre phrase secrète déverrouille vos clés sur cet appareil uniquement ; elle n'est jamais envoyée.",
    "Hint: {hint}": "Indice : {hint}", "Passphrase": "Phrase secrète", "Cancel": "Annuler",
    "Unlock and approve": "Déverrouiller et approuver",
    "Wrong passphrase, please try again": "Phrase secrète incorrecte, veuillez réessayer",
    "The usual one about our holidays in Brittany": "Celle de nos vacances en Bretagne",
    "Burglary of 24 October at 12 rue des Lilas (case 26/01432). The investigators ask the Key Guardians of this "
    "household to unlock the two camera recordings made that evening.":
        "Cambriolage du 24 octobre au 12 rue des Lilas (dossier 26/01432). Les enquêteurs demandent aux Gardiens de "
        "Clés de ce foyer de déverrouiller les deux enregistrements de caméra de cette soirée.",
    "Concerned key": "Clé concernée", "Decryption status": "Statut du déchiffrement", "Pending": "En attente",
    "Camera": "Caméra", "Recorded": "Enregistré", "Front door": "Porte d'entrée",
    "24 October 2026, 19:30 UTC": "24 octobre 2026, 19:30 UTC",
    # wizard
    "Hello! I am your guardian's journal.": "Bonjour ! Je suis votre journal de gardien.",
    "As a Key Guardian, you help protect recordings: nobody can decrypt them without your approval.":
        "En tant que Gardien de Clés, vous aidez à protéger des enregistrements : personne ne peut les déchiffrer "
        "sans votre accord.",
    "What would you like to do?": "Que souhaitez-vous faire ?",
    "Create a new authenticator": "Créer un nouvel authentifieur", "Recommended": "Recommandé",
    "Generate your keys, protected by a passphrase": "Générez vos clés, protégées par une phrase secrète",
    "Use a ZIP archive exported earlier": "Utilisez une archive ZIP exportée auparavant",
    "I already have one": "J'en ai déjà un", "On a USB key or in a folder": "Sur une clé USB ou dans un dossier",
    "Where should I keep it?": "Où dois-je le conserver ?", "What is your name?": "Quel est votre nom ?",
    "It is shown to the people who choose you as Key Guardian.":
        "Il est affiché aux personnes qui vous choisissent comme Gardien de Clés.",
    "Now choose a passphrase.": "Choisissez maintenant une phrase secrète.",
    "A good passphrase is 4 or more unrelated words, 20 characters minimum. It protects your keys and never leaves "
    "this device.": "Une bonne phrase secrète est composée d'au moins 4 mots sans rapport entre eux, 20 caractères "
                    "minimum. Elle protège vos clés et ne quitte jamais cet appareil.",
    "Confirm the passphrase": "Confirmez la phrase secrète",
    "Passphrase must be at least 20 characters long.": "La phrase secrète doit contenir au moins 20 caractères.",
    "The passphrases do not match": "Les phrases secrètes ne correspondent pas",
    "{n} / 20 characters minimum": "{n} / 20 caractères minimum", "Suggest one": "En suggérer une",
    "Continue": "Continuer", "Question {n} of 5": "Question {n} sur 5", "Edit": "Modifier",
    "Stored in the app's private storage": "Stocké dans l'espace privé de l'application",
}


def fake_qr_png(seed, size=29, scale=6, dark=(27, 36, 53), light=(255, 252, 246)):
    """A QR-looking placeholder (NOT a decodable QR code): deterministic noise plus the three finder patterns."""
    bits, counter = b"", 0
    while len(bits) < size * size:
        bits += hashlib.sha256(f"{seed}:{counter}".encode()).digest()
        counter += 1
    grid = [[bits[y * size + x] & 1 for x in range(size)] for y in range(size)]
    for ox, oy in ((0, 0), (size - 7, 0), (0, size - 7)):
        for y in range(-1, 8):
            for x in range(-1, 8):
                if 0 <= ox + x < size and 0 <= oy + y < size:
                    grid[oy + y][ox + x] = 1 if max(abs(x - 3), abs(y - 3)) in (0, 1, 3) else 0
    quiet = 2
    full = size + 2 * quiet
    rows = []
    for y in range(full):
        row = b""
        for x in range(full):
            on = quiet <= x < size + quiet and quiet <= y < size + quiet and grid[y - quiet][x - quiet]
            row += bytes(dark if on else light) * scale
        rows.extend([b"\x00" + row] * scale)

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    width = full * scale
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, width, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"".join(rows), 9)) + chunk(b"IEND", b""))


class JournalApp:
    """One instance per browser session. The URL is the source of truth for the screen, language and theme;
    the rest (scenario, decisions taken, wizard answers) lives in memory."""

    def __init__(self, page):
        self.page = page
        self.lang, self.night, self.prefix, self.c = "en", False, "", PAPER
        self.scenario, self.topic = "pending", "all"
        self.decisions = {}  # request id -> "ACCEPTED" | "REJECTED", decided during this session
        self.done = []  # "published", "backup", "check": done during this session (newest last)
        self.wiz = {}  # wizard answers
        self.expanded = {"rec-1-0", "help-0"}  # keys of the opened expanders
        self.under = []  # route segments shown under the command palette
        self.back = None  # route that Back / Escape leads to
        self.was_wide = None
        self.gateway_tested = False
        self.view = ft.View(route="/", padding=0, controls=[])

    # ------------------------------------------------------------------------------------------ plumbing

    def start(self):
        page = self.page
        page.title = "Witness Angel Authenticator: the guardian's journal (design proposal B)"
        page.fonts = {SERIF: "fonts/Spectral-Regular.ttf", SERIF_BOLD: "fonts/Spectral-SemiBold.ttf",
                      SERIF_ITALIC: "fonts/Spectral-Italic.ttf", MONO: "fonts/IBMPlexMono-Regular.ttf"}
        page.padding = 0
        page.on_route_change = lambda e=None: self.render()
        page.on_resize = self.on_resize
        page.on_keyboard_event = self.on_key
        page.views.clear()
        page.views.append(self.view)
        self.render()

    @property
    def width(self):
        width = getattr(self.page, "width", None)
        return width if isinstance(width, (int, float)) and width > 0 else 400

    @property
    def is_wide(self):
        return self.width >= WIDE_BREAKPOINT

    def t(self, text, **kwargs):
        if self.lang == "fr":
            text = FR.get(text, text)
        return text.format(**kwargs) if kwargs else text

    def go(self, route, lang=None, night=None):
        lang = self.lang if lang is None else lang
        night = self.night if night is None else night
        target = ("/fr" if lang == "fr" else "") + ("/night" if night else "") + route
        if target == self.page.route:
            self.render()
        else:
            self.page.run_task(self.page.push_route, target)

    def on_resize(self, e=None):
        if self.is_wide != self.was_wide:
            self.render()

    def on_key(self, e):
        if e.key == "Escape" and self.back is not None:
            self.go(self.back)
        elif e.key.upper() == "K" and (e.ctrl or e.meta):
            self.go("/palette")

    def current_path(self):
        return "/" + "/".join(self.segs)

    def render(self):
        page = self.page
        segs = [s for s in (page.route or "/").split("/") if s]
        flags = []
        while segs and segs[0] in ("fr", "en", "night", "paper"):
            flags.append(segs.pop(0))
        self.lang = "fr" if "fr" in flags else "en"
        self.night = "night" in flags
        self.c = NIGHT if self.night else PAPER
        self.segs = segs
        page.theme_mode = ft.ThemeMode.DARK if self.night else ft.ThemeMode.LIGHT
        page.theme = page.dark_theme = ft.Theme(color_scheme_seed=self.c.primary, use_material3=True)
        self.was_wide = self.is_wide
        try:
            root = self.build_root(list(segs))
        except Exception as exc:  # A prototype should show its bugs, not a blank page
            logger.exception("Cannot build %s", page.route)
            root = ft.Container(ft.Text(f"{page.route}: {exc!r}", color=self.c.bad, selectable=True), padding=24)
        self.view.bgcolor = self.c.bg
        self.view.controls = [ft.SafeArea(expand=True, content=root)]
        page.update()

    def build_root(self, segs):
        head = segs[0] if segs else ""
        if head == "state" and len(segs) > 1 and segs[1] in SCENARIOS:  # /state/<scenario>[/<any other route>]
            if segs[1] != self.scenario:
                self.scenario, self.decisions, self.done = segs[1], {}, []
            segs = segs[2:]
            head = segs[0] if segs else ""
        if head == "splash":
            return self.splash()
        if head in ("welcome", "wizard"):
            return self.wizard(segs)
        overlay = []
        if head == "palette":
            overlay = self.palette(segs[1] if len(segs) > 1 else "")
            segs = list(self.under)
            head = segs[0] if segs else ""
        else:
            self.under = list(segs)
        if head == "filter":
            self.topic = segs[1] if len(segs) > 1 and segs[1] in TOPICS else "all"
            segs = []
        elif head == "requests":
            self.topic = "requests"
        elif head == "":
            self.topic = "all"
        st = self.state()
        detail = self.detail(segs, st)
        if not overlay:
            self.back = detail.back if detail else None
        if self.is_wide:
            main = self.wide_layout(st, detail or self.default_detail(st))
        else:
            main = self.detail_page(detail) if detail else self.home_page(st)
        return ft.Stack([ft.Container(main, left=0, top=0, right=0, bottom=0), *overlay], expand=True)

    # ------------------------------------------------------------------------------------------ state of the story

    def state(self):
        sc = self.scenario
        auth_key = "usb" if sc in ("usb", "usb-missing") else "device"
        new = sc == "not-published"
        pending = [rid for rid in ("1", "2") if sc == "pending" and rid not in self.decisions]
        return Palette(sc=sc, auth_key=auth_key, auth=AUTHS[auth_key], new=new, pending=pending,
                       published=not new or "published" in self.done, backed_up=not new or "backup" in self.done,
                       reachable=sc != "usb-missing", offline=sc == "offline")

    def vitals(self, st):
        """The four vital signs: (icon, label, caption, long caption, tone, route)."""
        t, n = self.t, len(st.pending)
        if st.offline:
            pub = (I.WIFI_OFF, t("Offline"), t("was published"), t("Last known state: published"), "neutral", "/settings")
        elif st.published:
            when = t("today") if st.new else (t("2 Mar") if st.auth_key == "usb" else t("19 Nov"))
            pub = (I.CLOUD_DONE_OUTLINED, t("Published"), when, t("People can choose you as Key Guardian"), "ok", "/publish")
        else:
            pub = (I.CLOUD_OFF_OUTLINED, t("Not published"), t("publish it"), t("Nobody can choose you yet"), "warn", "/publish")
        if st.offline:
            req = (I.MAIL_OUTLINE, t("{n} requests", n=2), t("at 07:10"), t("Waiting at the last check, 07:10"), "neutral", "/requests")
        elif n:
            label = t("1 request") if n == 1 else t("{n} requests", n=n)
            req = (I.MARK_EMAIL_UNREAD_OUTLINED, label, t("to answer"), t("Waiting for your answer"), "info", "/requests")
        else:
            req = (I.MAIL_OUTLINE, t("No request"), t("waiting"), t("No one is asking for your keys"), "ok" if st.published else "neutral", "/requests")
        if "check" in self.done:
            chk = (I.KEY_OUTLINED, t("Passphrase OK"), t("today"), t("Checked just now, 3 keys usable"), "ok", "/check")
        elif st.new:
            chk = (I.KEY_OUTLINED, t("Passphrase set"), t("today"), t("Chosen today, 3 keys usable"), "ok", "/check")
        else:
            when = t("12 Oct") if st.auth_key == "usb" else t("30 Nov")
            chk = (I.KEY_OUTLINED, t("Passphrase OK"), when, t("Last checked on {date}, 3 keys usable", date=when), "ok", "/check")
        if st.backed_up:
            when = t("today") if st.new else (t("2 Mar") if st.auth_key == "usb" else t("21 Nov"))
            bak = (I.SAVE_OUTLINED, t("Backed up"), when, t("Last backup on {date}", date=when), "ok", "/backup")
        else:
            bak = (I.SAVE_OUTLINED, t("No backup"), t("make one"), t("Not backed up yet"), "warn", "/backup")
        return [pub, req, chk, bak]

    def journal(self, st):
        """(pinned entries that need the guardian, [(day label, [entries])]) of the current authenticator."""
        t = self.t

        def entry(key, topic, tone, icon, time, title, text="", chips=(), route=None):
            return Palette(key=key, topic=topic, tone=tone, icon=icon, time=time, title=title, text=text,
                           chips=list(chips), route=route)

        def asks(r):
            return (t("Asks you to unlock 1 key for 1 recording.") if r.nkeys == 1 else
                    t("Asks you to unlock {k} keys for {m} recordings.", k=r.nkeys, m=r.nrec))

        def decided(rid, status, time):
            r = REQUESTS[rid]
            if status == "ACCEPTED":
                return entry("req-" + rid, "requests", "ok", I.CHECK, time, t("You approved “{title}”", title=t(r.title)),
                             t("{k} keys unlocked for {m} recordings.", k=r.nkeys, m=r.nrec), route="/requests/" + rid)
            return entry("req-" + rid, "requests", "bad", I.CLOSE, time, t("You rejected “{title}”", title=t(r.title)),
                         t("Nothing was unlocked ({k} keys, {m} recordings).", k=r.nkeys, m=r.nrec),
                         route="/requests/" + rid)

        pinned, days = [], []
        if not st.reachable:
            pinned.append(entry("usb-missing", "all", "bad", I.USB_OFF, "", t("Your USB key is not connected"),
                                t("Plug in the key that holds this authenticator (last seen as E:, “KINGSTON”), then "
                                  "retry. Below is what I remember of its journal."),
                                [(t("Retry"), "/state/usb", "primary", I.REFRESH), (t("Switch authenticator"), "/switch", "ghost", None)],
                                route="/switch"))
        if st.offline:
            pinned.append(entry("offline", "all", "neutral", I.WIFI_OFF, "", t("I cannot reach the gateway"),
                                t("At the last check (today at 07:10) you were published and 2 requests were waiting. "
                                  "I will show them as soon as the connection is back."),
                                [(t("Retry"), "/state/pending", "primary", I.REFRESH), (t("Gateway settings"), "/settings", "ghost", None)],
                                route="/settings"))
        for rid in st.pending:
            r = REQUESTS[rid]
            base = "/requests/" + rid
            pinned.append(entry("req-" + rid, "requests", "info", I.MARK_EMAIL_UNREAD_OUTLINED,
                                t("received {when}", when=t(r.short_when)), t(r.title), asks(r),
                                [(t("Accept"), base + "/accept", "primary", I.CHECK), (t("Reject"), base + "/reject", "ghost", None),
                                 (t("Read"), base, "ghost", None)], route=base))
        if st.auth_key == "device" and not st.published:
            pinned.append(entry("publish", "publication", "warn", I.CLOUD_UPLOAD_OUTLINED, "", t("Publish your authenticator"),
                                t("Until it is published, nobody can choose you as Key Guardian."),
                                [(t("Publish now"), "/publish", "primary", I.PUBLISH), (t("What does it do?"), "/help", "ghost", None)],
                                route="/publish"))
        if st.auth_key == "device" and not st.backed_up:
            pinned.append(entry("backup", "security", "warn", I.SAVE_OUTLINED, "", t("Make a first backup"),
                                t("If this device is lost, a backup and your passphrase are the only way to keep "
                                  "answering requests."),
                                [(t("Make a backup"), "/backup", "soft", I.SAVE_ALT)], route="/backup"))

        today = []
        for kind in reversed(self.done):
            if kind == "check":
                today.append(entry("check", "security", "ok", I.KEY_OUTLINED, t("just now"), t("Passphrase checked"),
                                   t("All 3 keys could be unlocked."), route="/check"))
            elif kind == "backup":
                today.append(entry("backup-done", "security", "ok", I.SAVE_OUTLINED, t("just now"), t("Backup saved"),
                                   t("In your exports folder. Move it somewhere safe."), route="/backup"))
            elif kind == "published":
                today.append(entry("published", "publication", "ok", I.CLOUD_DONE_OUTLINED, t("just now"),
                                   t("Published on the gateway"),
                                   t("People can now choose you as Key Guardian with your Authenticator ID."),
                                   [(t("Copy my ID"), "/card", "ghost", None), (t("Show my card"), "/card", "ghost", None)],
                                   route="/publish"))
        today = [decided(rid, status, t("just now")) for rid, status in reversed(list(self.decisions.items()))] + today
        created_text = t("On this device, with 3 keys protected by your passphrase. The first page of this journal.")
        if st.auth_key == "usb":
            days = [("Tuesday 8 December", [entry("usb-approved", "requests", "ok", I.CHECK, "14:10",
                                                  t("You approved “{title}”", title=t("Internal audit: meeting room B")),
                                                  t("{k} keys unlocked for {m} recordings.", k=4, m=4))]),
                    ("Monday 12 October", [entry("usb-check", "security", "ok", I.KEY_OUTLINED, "09:30", t("Passphrase checked"),
                                                 t("All 3 keys could be unlocked."))]),
                    ("Monday 2 March", [entry("usb-published", "publication", "ok", I.CLOUD_DONE_OUTLINED, "11:52",
                                              t("Published on the gateway")),
                                        entry("usb-backup", "security", "ok", I.SAVE_OUTLINED, "11:48", t("Backup saved")),
                                        entry("usb-created", "security", "neutral", I.AUTO_STORIES_OUTLINED, "11:40",
                                              t("Authenticator created"),
                                              t("On USB key E: (KINGSTON), with 3 keys protected by your passphrase."))])]
        elif st.new:
            today.append(entry("created", "security", "neutral", I.AUTO_STORIES_OUTLINED, "09:02", t("Authenticator created"),
                               created_text, route="/technical"))
            days = [("Today", today)]
        else:
            days = [("Today", today)] if today else []
            days += [
                ("Yesterday", [decided("3", "ACCEPTED", "18:02")]),
                ("Friday 4 December", [decided("4", "REJECTED", "11:30")]),
                ("Monday 30 November", [entry("check-old", "security", "ok", I.KEY_OUTLINED, "21:14", t("Passphrase checked"),
                                              t("All 3 keys could be unlocked."), route="/check")]),
                ("Saturday 21 November", [entry("backup-old", "security", "ok", I.SAVE_OUTLINED, "10:05", t("Backup saved"),
                                                t("On USB key E: (KINGSTON)."), route="/backup")]),
                ("Thursday 19 November", [
                    entry("published", "publication", "ok", I.CLOUD_DONE_OUTLINED, "17:42", t("Published on the gateway"),
                          t("People can now choose you as Key Guardian with your Authenticator ID."),
                          [(t("Copy my ID"), "/card", "ghost", None), (t("Show my card"), "/card", "ghost", None)],
                          route="/publish"),
                    entry("created", "security", "neutral", I.AUTO_STORIES_OUTLINED, "17:31", t("Authenticator created"),
                          created_text, route="/technical")]),
            ]
        return pinned, days

    # ------------------------------------------------------------------------------------------ small widgets

    def tx(self, value, size=14, color=None, weight=None, font=None, height=None, **kwargs):
        style = ft.TextStyle(height=height) if height else None
        return ft.Text(value, size=size, color=color or self.c.ink, weight=weight, font_family=font, style=style, **kwargs)

    def serif(self, value, size=20, color=None, **kwargs):
        return self.tx(value, size, color, font=SERIF_BOLD, height=1.2, **kwargs)

    def italic(self, value, size=15.5, color=None, **kwargs):
        return self.tx(value, size, color or self.c.muted, font=SERIF_ITALIC, height=1.3, **kwargs)

    def muted(self, value, size=13, **kwargs):
        return self.tx(value, size, self.c.muted, height=1.35, **kwargs)

    def para(self, value, size=14, color=None, **kwargs):
        return self.tx(value, size, color, height=1.45, **kwargs)

    def mono(self, value, size=12.5, color=None, **kwargs):
        return self.tx(value, size, color, font=MONO, **kwargs)

    def label(self, value, color=None):
        return ft.Text(value.upper(), size=11, weight=W700, color=color or self.c.faint,
                       style=ft.TextStyle(letter_spacing=1.1))

    def tone(self, name):
        c = self.c
        return {"ok": (c.ok, c.ok_soft), "warn": (c.warn, c.warn_soft), "bad": (c.bad, c.bad_soft),
                "info": (c.primary, c.primary_soft), "neutral": (c.muted, c.sunken)}[name]

    def chip(self, label, route=None, kind="ghost", icon=None, on_click=None, expand=None, disabled=False, height=38,
             tooltip=None):
        """The action chip: every action of the app is one of these, inline where the story mentions it."""
        c = self.c
        bg, fg, border = {"primary": (c.primary, c.on_primary, None), "soft": (c.primary_soft, c.primary, None),
                          "ghost": (c.surface, c.ink, c.line_strong), "danger": (c.bad, c.on_bad, None),
                          "danger_ghost": (c.surface, c.bad, c.bad), "selected": (c.ink, c.bg, None)}[kind]
        if disabled:
            bg, fg, border = c.sunken, c.faint, None
        handler = None if disabled else (on_click or (lambda e: self.go(route)))
        parts = ([ft.Icon(icon, size=16, color=fg)] if icon else []) + [
            ft.Text(label, size=13.5, weight=W600, color=fg, no_wrap=True)]
        return ft.Container(ft.Row(parts, spacing=6, tight=True, alignment=ft.MainAxisAlignment.CENTER),
                            height=height, padding=ft.Padding.symmetric(horizontal=14), bgcolor=bg,
                            border=ft.Border.all(1, border) if border else None, border_radius=height / 2,
                            on_click=handler, ink=handler is not None, expand=expand, tooltip=tooltip)

    def chips(self, *chips, alignment=ft.MainAxisAlignment.START):
        return ft.Row(list(chips), wrap=True, spacing=8, run_spacing=8, alignment=alignment)

    def pill(self, label, tone="neutral", icon=None):
        fg, bg = self.tone(tone)
        parts = ([ft.Icon(icon, size=14, color=fg)] if icon else []) + [ft.Text(label, size=12, weight=W600, color=fg)]
        return ft.Container(ft.Row(parts, spacing=5, tight=True), bgcolor=bg, border_radius=12,
                            padding=ft.Padding.symmetric(horizontal=9, vertical=4))

    def avatar(self, auth, size=42, on_click=None):
        return ft.Container(ft.Text(auth.initials, size=size * 0.36, weight=W700, color="#FFFFFF", font_family=SERIF_BOLD),
                            width=size, height=size, border_radius=size / 2, bgcolor=auth.ink,
                            alignment=ft.Alignment.CENTER, on_click=on_click)

    def round_icon(self, icon, tone="neutral", size=34, filled=False):
        fg, bg = self.tone(tone)
        return ft.Container(ft.Icon(icon, size=size * 0.5, color=self.c.surface if filled else fg), width=size,
                            height=size, border_radius=size / 2, bgcolor=fg if filled else bg, alignment=ft.Alignment.CENTER)

    def inset(self, *controls, padding=14, tone=None, spacing=8, on_click=None):
        """A box inside a sheet of paper."""
        fg, bg = self.tone(tone) if tone else (self.c.line, self.c.bg)
        return ft.Container(ft.Column(list(controls), spacing=spacing, tight=True, horizontal_alignment=STRETCH),
                            bgcolor=bg, border=ft.Border.all(1, self.c.line if not tone else ft.Colors.with_opacity(0.35, fg)),
                            border_radius=14, padding=padding, on_click=on_click)

    def kv(self, rows, key_width=120):
        return ft.Column([ft.Row([self.muted(self.t(key), 12.5, width=key_width),
                                  self.tx(value, 12 if mono else 13, selectable=True, expand=True, font=MONO if mono else None)],
                                 vertical_alignment=START, spacing=8) for key, value, *mono in rows], spacing=7, tight=True)

    def expander(self, key, title, content, leading=None, subtitle=None):
        opened = key in self.expanded

        def toggle(e):
            self.expanded.symmetric_difference_update({key})
            self.render()

        head = ft.Container(ft.Row([*([leading] if leading else []),
                                    ft.Column([title, *([subtitle] if subtitle else [])], spacing=2, tight=True, expand=True),
                                    ft.Icon(I.EXPAND_LESS if opened else I.EXPAND_MORE, size=20, color=self.c.muted)],
                                   spacing=12, vertical_alignment=CENTER),
                            padding=ft.Padding.symmetric(vertical=10), on_click=toggle)
        return ft.Column([head, *([ft.Container(content, padding=ft.Padding.only(bottom=12))] if opened else [])],
                         spacing=0, tight=True)

    def field(self, label=None, value="", password=False, **kwargs):
        c = self.c
        for key, default in (("error_max_lines", 3), ("border_color", c.line_strong), ("focused_border_color", c.primary)):
            kwargs.setdefault(key, default)
        return ft.TextField(label=label, value=value, password=password, can_reveal_password=password, text_size=15,
                            border_radius=12, bgcolor=c.surface, filled=True, fill_color=c.surface, dense=True, color=c.ink,
                            cursor_color=c.primary, label_style=ft.TextStyle(color=c.muted), **kwargs)

    def hline(self):
        return ft.Container(height=1, bgcolor=self.c.line)

    def vline(self):
        return ft.Container(width=1, bgcolor=self.c.line)

    # ------------------------------------------------------------------------------------------ the stream

    def rail(self, node, content, last=False, first=False):
        """One row of the timeline: a node on the vertical rail, and its content."""
        line = ft.Container(left=13, top=14 if first else 0, width=2, bgcolor=self.c.line)
        if last:
            line.height = 14
        else:
            line.bottom = 0
        return ft.Stack([line, ft.Row([ft.Container(node, width=28, alignment=ft.Alignment.TOP_CENTER),
                                       ft.Container(content, expand=True)], spacing=10, vertical_alignment=START)])

    def now_node(self, st):
        c, t = self.c, self.t
        if not st.reachable:
            color, text = c.bad, t("Last opened 2 days ago")
        elif st.offline:
            color, text = c.faint, t("Gateway unreachable since 09:12")
        else:
            color, text = c.ok, t("Checked just now") if st.new or self.done or self.decisions else t("Checked 4 minutes ago")
        dot = ft.Container(ft.Container(width=10, height=10, border_radius=5, bgcolor=color), width=22, height=22,
                           border_radius=11, bgcolor=ft.Colors.with_opacity(0.18, color), alignment=ft.Alignment.CENTER,
                           margin=ft.Margin.only(top=3))
        refresh = ft.Container(ft.Text(t("Refresh"), size=12.5, weight=W600, color=c.primary), on_click=lambda e: self.go("/"),
                               padding=ft.Padding.symmetric(horizontal=6, vertical=4), border_radius=8)
        return self.rail(dot, ft.Container(ft.Row([self.muted(text, 12.5), refresh], spacing=4, vertical_alignment=CENTER),
                                           padding=ft.Padding.only(top=2, bottom=10)), first=True)

    def section_node(self, text, count=None):
        c = self.c
        dot = ft.Container(width=10, height=10, border_radius=5, bgcolor=c.bg, border=ft.Border.all(2, c.line_strong),
                           margin=ft.Margin.only(top=7))
        parts = [self.italic(text, 16.5, c.ink)]
        if count:
            parts.append(ft.Container(ft.Text(str(count), size=11.5, weight=W700, color=c.on_primary), bgcolor=c.primary,
                                      border_radius=10, padding=ft.Padding.symmetric(horizontal=7, vertical=1)))
        return self.rail(dot, ft.Container(ft.Row(parts, spacing=8, vertical_alignment=CENTER),
                                           padding=ft.Padding.only(top=0, bottom=8)))

    def pinned_entry(self, e, selected=False):
        c = self.c
        fg, bg = self.tone(e.tone)
        node = ft.Container(ft.Icon(e.icon, size=15, color=c.surface), width=28, height=28, border_radius=14, bgcolor=fg,
                            alignment=ft.Alignment.CENTER, margin=ft.Margin.only(top=12))
        body = []
        if e.time:
            body.append(self.label(self.t("Request") + " · " + e.time, fg))
        body.append(self.serif(e.title, 17.5))
        if e.text:
            body.append(self.muted(e.text, 13.5))
        if e.chips:
            body.append(ft.Container(self.chips(*[self.chip(label, route, kind, icon) for label, route, kind, icon in e.chips]),
                                     padding=ft.Padding.only(top=6)))
        card = ft.Container(ft.Column(body, spacing=4, tight=True), bgcolor=c.surface, border_radius=16, padding=14,
                            border=ft.Border.all(1.5 if selected else 1, c.primary if selected else c.line),
                            shadow=ft.BoxShadow(blur_radius=14, color=ft.Colors.with_opacity(0.07, c.shadow), offset=ft.Offset(0, 4)),
                            on_click=(lambda ev: self.go(e.route)) if e.route else None)
        return self.rail(node, ft.Container(card, padding=ft.Padding.only(bottom=12)))

    def quiet_entry(self):
        c = self.c
        node = ft.Container(ft.Icon(I.CHECK, size=15, color=c.surface), width=28, height=28, border_radius=14, bgcolor=c.ok,
                            alignment=ft.Alignment.CENTER, margin=ft.Margin.only(top=10))
        card = ft.Container(ft.Column([self.serif(self.t("Nothing is waiting for you"), 17.5, c.ok),
                                       self.muted(self.t("I check the gateway each time you open the app. You will find "
                                                         "new requests here."), 13.5)], spacing=4, tight=True),
                            bgcolor=c.ok_soft, border_radius=16, padding=14)
        return self.rail(node, ft.Container(card, padding=ft.Padding.only(bottom=12)))

    def history_entry(self, e, selected=False, last=False):
        c = self.c
        fg, bg = self.tone(e.tone)
        node = ft.Container(ft.Icon(e.icon, size=14, color=fg), width=28, height=28, border_radius=14, bgcolor=c.bg,
                            border=ft.Border.all(1.5, fg), alignment=ft.Alignment.CENTER, margin=ft.Margin.only(top=3))
        body = [ft.Row([self.tx(e.title, 14.5, weight=W600, expand=True, height=1.3), self.muted(e.time, 12)],
                       vertical_alignment=START, spacing=8)]
        if e.text:
            body.append(self.muted(e.text, 13))
        if e.chips:
            body.append(ft.Container(self.chips(*[self.chip(label, route, kind, icon, height=32)
                                                  for label, route, kind, icon in e.chips]), padding=ft.Padding.only(top=6)))
        content = ft.Container(ft.Column(body, spacing=3, tight=True), border_radius=12,
                               padding=ft.Padding.only(left=10, right=10, top=6, bottom=8),
                               bgcolor=c.primary_soft if selected else None,
                               on_click=(lambda ev: self.go(e.route)) if e.route else None)
        return self.rail(node, ft.Container(content, padding=ft.Padding.only(bottom=8)), last=last)

    def stream(self, st, selected=None):
        t, topic = self.t, self.topic
        pinned, days = self.journal(st)
        keep = lambda e: topic == "all" or e.topic in (topic, "all")
        pinned = [e for e in pinned if keep(e)]
        days = [(day, [e for e in entries if keep(e)]) for day, entries in days]
        days = [(day, entries) for day, entries in days if entries]
        rows = [self.now_node(st)]
        if pinned:
            alert = not st.reachable or st.offline  # Something is wrong, rather than something to answer
            rows.append(self.section_node(t("Needs your attention") if alert else t("Waiting for you"),
                                          None if alert else len(pinned)))
            rows += [self.pinned_entry(e, selected == e.key) for e in pinned]
        elif st.published and topic in ("all", "requests"):
            rows.append(self.quiet_entry())
        history = []
        for index, (day, entries) in enumerate(days):
            history.append(self.section_node(t(day)))
            for position, e in enumerate(entries):
                final = index == len(days) - 1 and position == len(entries) - 1
                history.append(self.history_entry(e, selected == e.key, last=final))
        if not history and not pinned:
            rows.append(self.rail(ft.Container(), self.muted(t("Nothing in the journal for this filter yet.")), last=True))
        if not st.reachable:  # The journal is remembered, but nothing in it can be acted on
            history = [ft.Container(ft.Column(history, spacing=0, tight=True), opacity=0.5, disabled=True)]
        pad = 20 if self.is_wide else 16
        return ft.ListView(rows + history, expand=True, spacing=0,
                           padding=ft.Padding.only(left=pad, right=pad, top=8, bottom=28))

    # ------------------------------------------------------------------------------------------ home, narrow

    def header(self, st):
        c, a = self.c, st.auth
        location = ft.Container(
            ft.Row([ft.Icon(a.icon if st.reachable else I.USB_OFF, size=15, color=c.ink if st.reachable else c.bad),
                    ft.Text(self.t(a.short_where), size=12.5, weight=W600, color=c.ink, no_wrap=True),
                    ft.Icon(I.UNFOLD_MORE, size=15, color=c.muted)], spacing=4, tight=True),
            height=34, padding=ft.Padding.symmetric(horizontal=10), border=ft.Border.all(1, c.line_strong), border_radius=17,
            bgcolor=c.surface, on_click=lambda e: self.go("/switch"), tooltip=self.t("Switch authenticator"))
        identity = ft.Container(
            ft.Row([self.avatar(a), ft.Column([self.serif(a.owner, 19, max_lines=1, overflow=ELLIPSIS),
                                               self.muted(self.t("Guardian's journal") + " · ID …" + a.uid[-6:], 12,
                                                          max_lines=1, overflow=ELLIPSIS)], spacing=0, tight=True, expand=True)],
                   spacing=12), expand=True, on_click=lambda e: self.go("/card"), tooltip=self.t("Show my guardian card"))
        return ft.Container(ft.Row([identity, location], spacing=10), padding=ft.Padding.only(left=16, right=16, top=14, bottom=10))

    def status_strip(self, st):
        """The compact status strip: four vital signs, each one a door to its part of the story."""
        c = self.c

        def cell(vital):
            icon, label, caption, _long, tone, route = vital
            fg, _bg = self.tone(tone)
            return ft.Container(ft.Row([ft.Icon(icon, size=16, color=fg),
                                        ft.Text(label, size=12.5, weight=W600, color=c.ink, no_wrap=True),
                                        ft.Text(caption, size=12, color=c.muted, expand=True, max_lines=1, overflow=ELLIPSIS)],
                                       spacing=6), padding=ft.Padding.symmetric(horizontal=10, vertical=9), expand=True,
                                on_click=lambda e: self.go(route))

        v = self.vitals(st)
        grid = ft.Column([ft.Row([cell(v[0]), ft.Container(width=1, height=20, bgcolor=c.line), cell(v[1])], spacing=0),
                          self.hline(),
                          ft.Row([cell(v[2]), ft.Container(width=1, height=20, bgcolor=c.line), cell(v[3])], spacing=0)],
                         spacing=0, tight=True)
        return ft.Container(ft.Container(grid, bgcolor=c.surface, border=ft.Border.all(1, c.line), border_radius=14,
                                         opacity=1 if st.reachable else 0.5),
                            padding=ft.Padding.symmetric(horizontal=16))

    def filter_bar(self, st):
        t = self.t
        labels = [("all", t("All"), "/"), ("requests", t("Requests"), "/requests"), ("security", t("Security"), "/filter/security"),
                  ("publication", t("Publication"), "/filter/publication")]
        chips = []
        for key, label, route in labels:
            if key == "requests" and st.pending:
                label += " · %d" % len(st.pending)
            chips.append(self.chip(label, route, "selected" if key == self.topic else "ghost", height=32))
        pad = 20 if self.is_wide else 16
        return ft.Container(ft.Row(chips, spacing=8, scroll=ft.ScrollMode.HIDDEN),
                            padding=ft.Padding.only(left=pad, right=pad, top=12, bottom=6))

    def command_bar(self, docked=True):
        """The only navigation of the app: "What do you want to do?" opens the searchable command palette."""
        c = self.c
        trailing = (ft.Container(ft.Icon(I.ARROW_UPWARD, size=18, color=c.on_primary), width=34, height=34, border_radius=17,
                                 bgcolor=c.primary, alignment=ft.Alignment.CENTER) if docked else
                    ft.Container(ft.Text("Ctrl K", size=11.5, weight=W600, color=c.muted, font_family=MONO), bgcolor=c.sunken,
                                 border_radius=6, padding=ft.Padding.symmetric(horizontal=7, vertical=3)))
        bar = ft.Container(ft.Row([ft.Icon(I.BOLT, size=19, color=c.primary),
                                   ft.Text(self.t("What do you want to do?"), size=14.5, color=c.muted, expand=True),
                                   trailing], spacing=10),
                           height=50 if docked else 46, border_radius=25, bgcolor=c.surface, border=ft.Border.all(1, c.line_strong),
                           padding=ft.Padding.only(left=16, right=8 if docked else 14),
                           shadow=ft.BoxShadow(blur_radius=16, color=ft.Colors.with_opacity(0.10, c.shadow), offset=ft.Offset(0, 4)),
                           on_click=lambda e: self.go("/palette"))
        if docked:
            return ft.Container(bar, padding=ft.Padding.only(left=16, right=16, top=8, bottom=14), bgcolor=c.bg,
                                border=ft.Border.only(top=ft.BorderSide(1, c.line)))
        return ft.Container(bar, padding=ft.Padding.only(left=20, right=20, top=18, bottom=2))

    def home_page(self, st):
        return ft.Column([self.header(st), self.status_strip(st), self.filter_bar(st), self.stream(st), self.command_bar()],
                         spacing=0, expand=True)

    # ------------------------------------------------------------------------------------------ wide: three columns

    def left_rail(self, st):
        c, t, a = self.c, self.t, st.auth

        def vital_row(vital):
            icon, label, _caption, long_caption, tone, route = vital
            return ft.Container(ft.Row([self.round_icon(icon, tone, 32),
                                        ft.Column([self.tx(label, 13.5, weight=W600), self.muted(long_caption, 12)],
                                                  spacing=0, tight=True, expand=True)], spacing=10),
                                padding=ft.Padding.symmetric(vertical=6, horizontal=8), border_radius=10,
                                on_click=lambda e: self.go(route))

        def shelf_row(key, auth, sub, current, connected=True):
            return ft.Container(ft.Row([ft.Container(width=5, height=34, border_radius=3, bgcolor=auth.ink if connected else c.faint),
                                        ft.Column([self.tx(auth.owner, 13.5, weight=W600 if current else W500, max_lines=1,
                                                           overflow=ELLIPSIS), self.muted(sub, 12, max_lines=1, overflow=ELLIPSIS)],
                                                  spacing=0, tight=True, expand=True),
                                        *([ft.Icon(I.BOOKMARK, size=16, color=c.primary if self.night else auth.ink)] if current else [])],
                                       spacing=10),
                                padding=ft.Padding.symmetric(vertical=6, horizontal=8), border_radius=10,
                                bgcolor=c.surface if current else None, border=ft.Border.all(1, c.line) if current else None,
                                on_click=lambda e: self.go("/state/" + ("usb" if key == "usb" else "pending")))

        usb_sub = t("USB key E:") if st.reachable or st.auth_key != "usb" else t("USB key, not connected")
        identity = ft.Container(ft.Row([self.avatar(a, 46), ft.Column([self.serif(a.owner, 18, max_lines=2),
                                                                      self.mono("ID …" + a.uid[-12:], 11.5, c.muted)],
                                                                     spacing=2, tight=True, expand=True)], spacing=12),
                                on_click=lambda e: self.go("/card"), tooltip=t("Show my guardian card"), border_radius=10)
        tools = ft.Row([ft.IconButton(icon=I.SETTINGS_OUTLINED, icon_color=c.muted, tooltip=t("Settings"),
                                      on_click=lambda e: self.go("/settings")),
                        ft.IconButton(icon=I.HELP_OUTLINE, icon_color=c.muted, tooltip=t("Help"), on_click=lambda e: self.go("/help")),
                        ft.IconButton(icon=I.TRANSLATE, icon_color=c.muted, tooltip=t("Switch to French") if self.lang == "en"
                                      else t("Switch to English"),
                                      on_click=lambda e: self.go(self.current_path(), lang="en" if self.lang == "fr" else "fr")),
                        ft.IconButton(icon=I.LIGHT_MODE_OUTLINED if self.night else I.DARK_MODE_OUTLINED, icon_color=c.muted,
                                      tooltip=t("Paper theme") if self.night else t("Night theme"),
                                      on_click=lambda e: self.go(self.current_path(), night=not self.night))], spacing=0)
        return ft.Container(ft.Column([
            ft.Row([ft.Icon(I.AUTO_STORIES, size=18, color=c.primary), self.label("Witness Angel", c.primary)], spacing=8),
            ft.Container(height=14), identity, ft.Container(height=18),
            self.label(t("Status")), ft.Container(height=2),
            ft.Container(ft.Column([vital_row(v) for v in self.vitals(st)], spacing=0, tight=True),
                         opacity=1 if st.reachable else 0.5),
            ft.Container(height=16), self.label(t("Your authenticators")), ft.Container(height=4),
            shelf_row("device", AUTHS["device"], t("On this device"), st.auth_key == "device"),
            shelf_row("usb", AUTHS["usb"], usb_sub, st.auth_key == "usb", st.reachable or st.auth_key != "usb"),
            ft.Container(ft.Row([ft.Icon(I.ADD, size=16, color=c.primary),
                                 ft.Text(t("Add, restore or rescan"), size=13, weight=W600, color=c.primary)], spacing=8),
                         padding=ft.Padding.symmetric(vertical=8, horizontal=8), border_radius=10, on_click=lambda e: self.go("/switch")),
            ft.Container(expand=True), tools], spacing=0), padding=ft.Padding.only(left=20, right=16, top=20, bottom=10))

    def wide_layout(self, st, detail):
        c = self.c
        left = ft.Container(self.left_rail(st), width=286, bgcolor=c.sunken)
        middle = ft.Container(ft.Column([self.command_bar(docked=False), self.filter_bar(st), self.stream(st, detail.key)],
                                        spacing=0, expand=True), width=456, bgcolor=c.bg)
        right = ft.Container(self.detail_pane(detail), expand=True, bgcolor=c.surface)
        return ft.Row([left, self.vline(), middle, self.vline(), right], spacing=0, expand=True, vertical_alignment=STRETCH)

    # ------------------------------------------------------------------------------------------ detail frame

    def detail_pane(self, detail):
        """Wide: the sheet of paper to the right of the stream."""
        head = ft.Container(ft.Row([self.label(detail.kind), ft.Container(expand=True), *detail.get("aside", [])],
                                   vertical_alignment=CENTER), padding=ft.Padding.only(left=32, right=32, top=24, bottom=4))
        body = ft.ListView(detail.body, expand=True, spacing=14, padding=ft.Padding.only(left=32, right=32, top=8, bottom=28))
        parts = [head, body]
        if detail.get("composer"):
            parts.append(ft.Container(detail.composer, padding=ft.Padding.only(left=32, right=32, top=16, bottom=20),
                                      border=ft.Border.only(top=ft.BorderSide(1, self.c.line)), bgcolor=self.c.surface))
        return ft.Column(parts, spacing=0, expand=True)

    def detail_page(self, detail):
        """Narrow: the same sheet, pushed over the stream."""
        c = self.c
        top = ft.Container(ft.Row([ft.IconButton(icon=I.ARROW_BACK, icon_color=c.ink, tooltip=self.t("Back to the journal"),
                                                 on_click=lambda e: self.go(detail.back)),
                                   self.label(detail.kind), ft.Container(expand=True), *detail.get("aside", []),
                                   ft.IconButton(icon=I.BOLT, icon_color=c.primary, tooltip=self.t("What do you want to do?"),
                                                 on_click=lambda e: self.go("/palette"))], spacing=4, vertical_alignment=CENTER),
                           padding=ft.Padding.only(left=4, right=6, top=6, bottom=0))
        body = ft.ListView(detail.body, expand=True, spacing=14, padding=ft.Padding.only(left=18, right=18, top=6, bottom=24))
        parts = [top, body]
        if detail.get("composer"):
            parts.append(ft.Container(detail.composer, padding=ft.Padding.only(left=16, right=16, top=14, bottom=16),
                                      border=ft.Border.only(top=ft.BorderSide(1, c.line)), bgcolor=c.bg))
        return ft.Container(ft.Column(parts, spacing=0, expand=True), bgcolor=c.surface, expand=True)

    def detail(self, segs, st):
        head = segs[0] if segs else ""
        arg = segs[1] if len(segs) > 1 else None
        if head == "requests" and arg in REQUESTS:
            return self.d_request(st, arg, segs[2] if len(segs) > 2 else None)
        builder = {"card": self.d_card, "publish": self.d_publish, "check": self.d_check, "backup": self.d_backup,
                   "technical": self.d_technical, "settings": self.d_settings, "help": self.d_help, "danger": self.d_danger,
                   "switch": self.d_switch}.get(head)
        return builder(st, arg) if builder else None

    def default_detail(self, st):
        """Wide screens never show an empty right pane: it holds the next thing that needs the guardian."""
        if not st.reachable:
            return self.d_switch(st, None)
        if st.pending:
            return self.d_request(st, st.pending[0], None)
        if self.topic == "requests" and st.sc != "not-published" and st.auth_key == "device":
            return self.d_request(st, "3", None)
        if not st.published:
            return self.d_publish(st, None)
        return self.d_card(st, None)

    # ------------------------------------------------------------------------------------------ request: a thread

    def request_status(self, rid):
        return self.decisions.get(rid, REQUESTS[rid].status)

    def d_request(self, st, rid, mode):
        c, t, r = self.c, self.t, REQUESTS[rid]
        status = self.request_status(rid)
        base = "/requests/" + rid
        status_pill = {"PENDING": self.pill(t("Waiting for your answer"), "info", I.SCHEDULE),
                       "ACCEPTED": self.pill(t("Accepted"), "ok", I.CHECK),
                       "REJECTED": self.pill(t("Rejected"), "bad", I.CLOSE)}[status]
        bubble = ft.Row([
            ft.Container(ft.Icon(I.PERSON_OUTLINE, size=18, color=c.muted), width=32, height=32, border_radius=16,
                         bgcolor=c.sunken, alignment=ft.Alignment.CENTER),
            ft.Container(ft.Column([self.muted(t("Requester {uid} wrote", uid=r.requester), 11.5), self.para(t(r.message))],
                                   spacing=4, tight=True), bgcolor=c.bg, border=ft.Border.all(1, c.line), padding=12,
                         border_radius=ft.BorderRadius.only(top_left=4, top_right=16, bottom_left=16, bottom_right=16), expand=True)],
            spacing=10, vertical_alignment=START)
        note = ft.Row([ft.Icon(I.AUTO_STORIES_OUTLINED, size=17, color=c.primary),
                       self.italic(t("This request asks you to unlock 1 key for 1 recording.") if r.nkeys == 1 else
                                   t("This request asks you to unlock {k} keys for {m} recordings.", k=r.nkeys, m=r.nrec),
                                   15.5, c.ink, expand=True)], spacing=10, vertical_alignment=START)
        rows = []
        for index, (name, tail, keys, camera, recorded) in enumerate(r.recordings):
            meta = self.kv([("Concerned key", "RSA_OAEP " + KEYS[index % 3][1], True),
                            ("Decryption status", t("Decrypted") if status == "ACCEPTED" else t("Pending")),
                            ("Camera", t(camera)), ("Recorded", t(recorded))], key_width=128)
            rows.append(self.expander("rec-%s-%d" % (rid, index), self.tx(name, 13.5, weight=W600, max_lines=1, overflow=ELLIPSIS),
                                      ft.Container(meta, padding=ft.Padding.only(left=30)),
                                      leading=ft.Icon(I.VIDEOCAM_OUTLINED, size=18, color=c.muted),
                                      subtitle=self.muted(tail + " · " + (t("1 key") if keys == 1 else t("{n} keys", n=keys)), 12)))
            rows.append(self.hline())
        if r.more:
            rows.append(ft.Container(self.muted(t("and {n} more recordings", n=r.more)), padding=ft.Padding.symmetric(vertical=10)))
        else:
            rows.pop()
        recordings = self.inset(self.label(t("Recordings")), *rows, spacing=0, padding=ft.Padding.only(left=14, right=14, top=12, bottom=4))
        technical = self.expander("tech-" + rid, self.tx(t("Technical details"), 13.5, weight=W600),
                                  self.kv([("Request ID", r.uid, True), ("Requester ID", "0e9a51f7-…" + r.requester[1:], True),
                                           ("Requester's response key", "RSA_OAEP …9f3d02ab71c6", True)], key_width=128))
        body = [ft.Row([status_pill, self.muted(t("Received {when}", when=t(r.when)), 12.5)], spacing=10, wrap=True),
                self.serif(t(r.title), 24), bubble, note, recordings, technical]
        if status != "PENDING":
            accepted = status == "ACCEPTED"
            when = t(r.answered) if rid not in self.decisions else t("just now")
            text = (t("{k} keys were unlocked on this device, re-encrypted for the requester and sent to the gateway.", k=r.nkeys)
                    if accepted else t("The requester will not be able to decrypt these recordings with your keys."))
            reply = ft.Container(ft.Column([ft.Text(t("You approved this request") if accepted else t("You rejected this request"),
                                                    size=14.5, weight=W700, color=c.on_primary if accepted else c.bad),
                                            ft.Text(text, size=13, color=c.on_primary if accepted else c.ink,
                                                    style=ft.TextStyle(height=1.4)),
                                            ft.Text(when, size=11.5, color=c.on_primary if accepted else c.muted)], spacing=4, tight=True),
                                 bgcolor=c.primary if accepted else c.bad_soft, padding=12,
                                 border_radius=ft.BorderRadius.only(top_left=16, top_right=16, bottom_left=16, bottom_right=4))
            body.append(ft.Row([ft.Container(width=44), ft.Container(reply, expand=True, alignment=ft.Alignment.CENTER_RIGHT)]))
        composer = None
        if status == "PENDING":
            composer = {None: self.reply_bar, "accept": self.accept_composer, "accept-wrong": self.accept_composer,
                        "reject": self.reject_composer}.get(mode, self.reply_bar)(st, rid, mode)
        return Palette(kind=t("Request"), key="req-" + rid, body=body, composer=composer,
                       back=base if mode else ("/requests" if self.topic == "requests" else "/"))

    def reply_bar(self, st, rid, mode):
        base = "/requests/" + rid
        return ft.Row([self.chip(self.t("Reject"), base + "/reject", "danger_ghost", I.CLOSE, expand=2, height=46),
                       self.chip(self.t("Accept"), base + "/accept", "primary", I.CHECK, expand=3, height=46)], spacing=10)

    def passphrase_prompt(self, st, title, text, button, on_done, cancel_route, wrong=False, icon=I.LOCK_OPEN):
        """Shared by Accept and Check: hint shown, masked field, error under the field, and the prompt stays open."""
        c, t = self.c, self.t
        field = self.field(t("Passphrase"), "blue kite" if wrong else "", password=True, autofocus=not wrong,
                           error=t("Wrong passphrase, please try again") if wrong else None)
        progress = ft.Column([ft.ProgressBar(color=c.primary, bgcolor=c.primary_soft), self.muted(t("Unlocking keys…"))],
                             spacing=8, tight=True, visible=False)
        buttons = ft.Row([self.chip(t("Cancel"), cancel_route, "ghost", expand=2, height=44),
                          self.chip(button, kind="primary", icon=icon, expand=3, height=44,
                                    on_click=lambda e: self.page.run_task(submit))], spacing=10)

        async def submit(e=None):
            if len(field.value or "") < 20:  # Prototype rule: 20 characters or more is the right passphrase
                field.error = t("Wrong passphrase, please try again")
                self.page.update()
                return
            field.error, field.disabled, buttons.visible, progress.visible = None, True, False, True
            self.page.update()
            await asyncio.sleep(1.1)
            on_done()

        field.on_submit = submit
        hint = ft.Container(ft.Row([ft.Icon(I.LIGHTBULB_OUTLINE, size=16, color=c.warn),
                                    self.tx(t("Hint: {hint}", hint=t(st.auth.hint)), 13, c.ink, expand=True)],
                                   spacing=8, vertical_alignment=START), padding=ft.Padding.only(bottom=8))
        return ft.Column([self.tx(title, 15.5, weight=W700), self.muted(text, 13), hint, field, progress, buttons],
                         spacing=10, tight=True, horizontal_alignment=STRETCH)

    def accept_composer(self, st, rid, mode):
        def done():
            self.decisions[rid] = "ACCEPTED"
            self.go("/requests/" + rid)

        return self.passphrase_prompt(st, self.t("Approve this request"),
                                      self.t("Your passphrase unlocks your keys on this device only; it is never sent."),
                                      self.t("Unlock and approve"), done, "/requests/" + rid, wrong=mode == "accept-wrong")

    def reject_composer(self, st, rid, mode):
        t = self.t

        def reject(e):
            self.decisions[rid] = "REJECTED"
            self.go("/requests/" + rid)

        return ft.Column([self.tx(t("Reject this request?"), 15.5, weight=W700, color=self.c.bad),
                          self.muted(t("The requester will not be able to decrypt these recordings with your keys. "
                                       "This cannot be undone."), 13),
                          ft.Row([self.chip(t("Cancel"), "/requests/" + rid, "ghost", expand=2, height=44),
                                  self.chip(t("Reject"), kind="danger", icon=I.CLOSE, expand=3, height=44, on_click=reject)],
                                 spacing=10)], spacing=10, tight=True, horizontal_alignment=STRETCH)

    # ------------------------------------------------------------------------------------------ other details

    def d_card(self, st, arg):
        c, t, a = self.c, self.t, st.auth
        qr = ft.Container(ft.Image(src=fake_qr_png(a.uid), width=168, height=168), border_radius=12, border=ft.Border.all(1, c.line),
                          padding=6, bgcolor="#FFFCF6")
        card = ft.Container(ft.Column([
            ft.Row([self.avatar(a, 48), ft.Column([self.serif(a.owner, 21), self.muted(t("Key Guardian"), 12.5)], spacing=0,
                                                  tight=True, expand=True)], spacing=12),
            ft.Row([qr], alignment=ft.MainAxisAlignment.CENTER),
            ft.Column([self.label(t("Authenticator ID")), self.mono(a.uid, 13, selectable=True)], spacing=4, tight=True),
            self.chips(self.chip(t("Copy"), kind="primary", icon=I.CONTENT_COPY, on_click=lambda e: self.copy_id(a)),
                       self.chip(t("Share"), kind="ghost", icon=I.IOS_SHARE, on_click=lambda e: self.copy_id(a)))],
            spacing=16, tight=True), bgcolor=c.bg, border=ft.Border.all(1, c.line), border_radius=20, padding=20,
            shadow=ft.BoxShadow(blur_radius=18, color=ft.Colors.with_opacity(0.08, c.shadow), offset=ft.Offset(0, 6)))
        body = [self.serif(t("Your guardian card"), 24),
                self.para(t("Give this ID to the people who want to choose you as Key Guardian. They can scan the code "
                            "from the Witness Angel recorder."), color=c.muted), card]
        if not st.published:
            body.append(self.inset(ft.Row([ft.Icon(I.CLOUD_OFF_OUTLINED, size=18, color=c.warn),
                                           self.tx(t("Not published yet: nobody can find this ID on the gateway."), 13.5, expand=True)],
                                          spacing=10), self.chips(self.chip(t("Publish now"), "/publish", "primary", I.PUBLISH)), tone="warn"))
        else:
            body.append(self.muted(t("Created on {date} · {where} · 3 keys, all usable", date=t(a.created), where=t(a.where)), 12.5))
        return Palette(kind=t("Guardian card"), key="card", body=body, back="/")

    def copy_id(self, auth):
        self.page.run_task(self._copy, auth.uid)

    async def _copy(self, text):
        try:
            await ft.Clipboard().set(text)
        except Exception:  # Clipboard access can be refused in a browser: the prototype only shows the feedback
            logger.debug("Clipboard not available")
        self.page.show_dialog(ft.SnackBar(ft.Text(self.t("Authenticator ID copied")), duration=ft.Duration(milliseconds=1500)))

    def d_publish(self, st, arg):
        c, t = self.c, self.t
        gateway = self.inset(self.label(t("Gateway")), self.mono(GATEWAY_URL, 12.5, selectable=True))
        if st.published:
            body = [ft.Row([self.pill(t("Published"), "ok", I.CLOUD_DONE_OUTLINED),
                            self.muted(t("checked 4 min ago") if not st.new else t("just now"), 12.5)], spacing=10),
                    self.serif(t("Published on the gateway"), 24),
                    self.para(t("People can now choose you as Key Guardian with your Authenticator ID."), color=c.muted),
                    gateway,
                    self.inset(self.kv([("Published keys", t("3 of 3, in sync with this device")),
                                        ("Authenticator ID", st.auth.uid, True), ("Owner name", st.auth.owner)])),
                    self.chips(self.chip(t("Show my card"), "/card", "soft", I.QR_CODE_2),
                               self.chip(t("Check again"), "/publish", "ghost", I.REFRESH))]
            return Palette(kind=t("Publication"), key="published", body=body, back="/")

        def publish(e):
            self.done.append("published")
            self.go("/publish")

        body = [ft.Row([self.pill(t("Not published"), "warn", I.CLOUD_OFF_OUTLINED)]),
                self.serif(t("Publish your authenticator"), 24),
                self.para(t("Publishing sends your name, your Authenticator ID and your 3 public keys to the gateway below, "
                            "so that people can choose you as Key Guardian."), color=c.muted),
                gateway,
                self.inset(ft.Row([ft.Icon(I.LOCK_OUTLINE, size=18, color=c.ok),
                                   self.tx(t("Your passphrase and your private keys never leave this device."), 13.5, expand=True)],
                                  spacing=10),
                           ft.Row([ft.Icon(I.INFO_OUTLINE, size=18, color=c.warn),
                                   self.tx(t("A publication cannot be changed or removed afterwards."), 13.5, expand=True)],
                                  spacing=10), spacing=10)]
        composer = ft.Row([self.chip(t("Not now"), "/", "ghost", expand=2, height=46),
                           self.chip(t("Publish"), kind="primary", icon=I.PUBLISH, expand=3, height=46, on_click=publish)], spacing=10)
        return Palette(kind=t("Publication"), key="publish", body=body, composer=composer, back="/")

    def d_check(self, st, arg):
        c, t = self.c, self.t
        body = [self.serif(t("Check my passphrase"), 24),
                self.para(t("A two-minute habit: make sure you still remember your passphrase and that every key can be "
                            "unlocked. Nothing is sent anywhere."), color=c.muted)]
        if arg == "ok":
            body.append(self.inset(ft.Row([self.round_icon(I.CHECK, "ok", 34, filled=True),
                                           ft.Column([self.tx(t("Passphrase correct"), 15, weight=W700, color=c.ok),
                                                      self.tx(t("All 3 keys can be unlocked."), 13.5)], spacing=2, tight=True, expand=True)],
                                          spacing=12), tone="ok"))
            body.append(self.inset(self.label(t("Keys")), *[
                ft.Row([ft.Icon(I.KEY_OUTLINED, size=16, color=c.ok), self.mono(algo + " " + tail, 12.5, expand=True),
                        self.muted(t("unlocked"), 12)], spacing=10) for algo, tail in KEYS]))
            body.append(self.italic(t("Written in your journal: “Passphrase checked”.")))
            return Palette(kind=t("Security"), key="check", body=body, back="/",
                           composer=ft.Row([self.chip(t("Back to the journal"), "/", "primary", expand=1, height=46)]))
        body.append(self.inset(self.kv([("Last check", t("just now") if "check" in self.done else t("30 November, all 3 keys unlocked")),
                                        ("Keys", t("3 keys, all usable"))])))

        def done():
            if "check" not in self.done:
                self.done.append("check")
            self.go("/check/ok")

        composer = self.passphrase_prompt(st, t("Enter your passphrase"),
                                          t("Your passphrase unlocks your keys on this device only; it is never sent."),
                                          t("Check"), done, "/", wrong=arg == "wrong", icon=I.FACT_CHECK_OUTLINED)
        return Palette(kind=t("Security"), key="check-old", body=body, composer=composer, back="/")

    def d_backup(self, st, arg):
        c, t = self.c, self.t
        saved = "backup" in self.done

        def save(e):
            if "backup" not in self.done:
                self.done.append("backup")
            self.go("/backup")

        last = (t("just now, in your exports folder") if saved else t("none yet") if not st.backed_up
                else t("21 November, on USB key E: (KINGSTON)"))
        export = self.inset(
            ft.Row([self.round_icon(I.SAVE_ALT, "info", 36), ft.Column([self.tx(t("Make a backup"), 15.5, weight=W700),
                                                                         self.muted(t("Export a ZIP archive"), 12.5)],
                                                                        spacing=0, tight=True, expand=True)], spacing=12),
            self.para(t("The backup contains your keys (protected by your passphrase) and your gateway secret, which gives "
                        "access to your requests. Keep it somewhere safe, for example on a USB key stored apart."), 13.5),
            self.kv([("Last backup", last), ("File", BACKUP_FILE if st.backed_up or saved else "–", True)], key_width=84),
            *([ft.Row([ft.Icon(I.CHECK_CIRCLE_OUTLINE, size=18, color=c.ok),
                       self.tx(t("Backup saved. Written in your journal."), 13.5, c.ok, weight=W600)], spacing=8)] if saved else []),
            self.chips(self.chip(t("Save a backup…"), kind="primary", icon=I.SAVE_ALT, on_click=save)), spacing=12)
        restore = self.inset(
            ft.Row([self.round_icon(I.RESTORE, "neutral", 36), ft.Column([self.tx(t("Restore from a backup"), 15.5, weight=W700),
                                                                          self.muted(t("Import a ZIP archive"), 12.5)],
                                                                         spacing=0, tight=True, expand=True)], spacing=12),
            self.para(t("A backup is restored into an empty location only, so it can never overwrite an authenticator. "
                        "Choose an empty USB key or folder, then pick the archive."), 13.5),
            self.chips(self.chip(t("Choose where to restore"), "/switch", "ghost", I.CREATE_NEW_FOLDER_OUTLINED),
                       self.chip(t("Pick an archive"), "/wizard/restore", "ghost", I.FOLDER_ZIP_OUTLINED)), spacing=12)
        body = [self.serif(t("Backups"), 24),
                self.para(t("If this device or key is lost, a backup and your passphrase are the only way to keep answering "
                            "requests."), color=c.muted), export, restore]
        return Palette(kind=t("Security"), key="backup-done" if saved else "backup-old" if st.backed_up else "backup", body=body, back="/")

    def d_technical(self, st, arg):
        t, a = self.t, st.auth
        body = [self.serif(t("Technical details"), 24),
                self.inset(self.kv([("Authenticator ID", a.uid, True), ("Owner", a.owner), ("Location", t(a.where)),
                                    ("Path", a.path, True), ("Created on", t(a.created) + ", 17:31 UTC"),
                                    ("Passphrase hint", t(a.hint))])),
                self.inset(self.label(t("Keys")), *[
                    ft.Row([ft.Icon(I.KEY_OUTLINED, size=16, color=self.c.ok), self.mono(algo + " " + tail, 12.5, expand=True),
                            self.muted(t("private key present"), 12)], spacing=10) for algo, tail in KEYS]),
                self.inset(self.kv([("Gateway", GATEWAY_URL, True),
                                    ("Remote state", t("Published, in sync") if st.published else t("Not published")),
                                    ("Last check", t("Today at 09:12")), ("Journal", t("14 entries, kept on this device only")),
                                    ("App version", "Authenticator v2.0-proto by Witness Angel")]))]
        return Palette(kind=t("Technical details"), key="created", body=body, back="/")

    def d_settings(self, st, arg):
        c, t = self.c, self.t
        path = self.current_path()

        def section(title, *controls):
            return ft.Column([self.label(title), *controls], spacing=10, tight=True, horizontal_alignment=STRETCH)

        def test(e):
            self.gateway_tested = True
            self.render()

        language = self.chips(self.chip("English", kind="selected" if self.lang == "en" else "ghost",
                                        on_click=lambda e: self.go(path, lang="en")),
                              self.chip("Français", kind="selected" if self.lang == "fr" else "ghost",
                                        on_click=lambda e: self.go(path, lang="fr")))
        appearance = self.chips(self.chip(t("Paper"), kind="ghost" if self.night else "selected", icon=I.LIGHT_MODE_OUTLINED,
                                          on_click=lambda e: self.go(path, night=False)),
                                self.chip(t("Night"), kind="selected" if self.night else "ghost", icon=I.DARK_MODE_OUTLINED,
                                          on_click=lambda e: self.go(path, night=True)))
        tested = [self.pill(t("Gateway reachable"), "ok", I.CHECK)] if self.gateway_tested or arg == "tested" else []
        auto = ft.Row([ft.Column([self.tx(t("Check status automatically"), 14, weight=W600),
                                  self.muted(t("At launch and when you come back to the app. When off, only “Refresh” checks."), 12.5)],
                                 spacing=2, tight=True, expand=True),
                       ft.Switch(value=True, active_color=c.primary)], spacing=12)
        body = [self.serif(t("Settings"), 24),
                section(t("Language"), language, self.muted(t("Applied at once and remembered."), 12.5)),
                self.hline(),
                section(t("Appearance"), appearance),
                self.hline(),
                section(t("Gateway"), self.field(t("Gateway URL"), GATEWAY_URL, helper=t("Must start with https://")),
                        ft.Row([self.chip(t("Test connection"), kind="ghost", icon=I.DNS_OUTLINED, on_click=test), *tested],
                               spacing=10, vertical_alignment=CENTER), auto),
                self.hline(),
                section(t("Journal"),
                        self.muted(t("The journal is kept on this device only. It holds no passphrase, no key and no secret; "
                                     "erasing it never harms your authenticator."), 13),
                        self.chips(self.chip(t("Erase the journal history…"), kind="ghost", icon=I.HISTORY, on_click=lambda e: None))),
                self.hline(),
                section(t("About"), self.tx("Authenticator v2.0-proto by Witness Angel", 13.5, weight=W600),
                        self.muted(t("Licence: GNU GPL v2 or later") + " · witnessangel.com", 12.5))]
        return Palette(kind=t("App"), key="settings", body=body, back="/")

    def d_help(self, st, arg):
        t = self.t
        topics = [
            ("What is a Key Guardian?",
             "Recordings made with Witness Angel are encrypted with keys held by trusted people: the Key Guardians. Nobody, "
             "not even the person who recorded, can decrypt them without the approval of the guardians. This app holds your "
             "guardian keys: your authenticator."),
            ("What happens when I accept a request?",
             "Your passphrase unlocks your keys on this device. The app decrypts the small keys of the recordings named in "
             "the request, re-encrypts them for the requester only, and sends them to the gateway. Your passphrase and your "
             "private keys never leave this device."),
            ("What if I forget my passphrase?",
             "Nobody can recover it, and the recordings that rely on you may never be decrypted. Use “Check my passphrase” "
             "from time to time, and keep the hint meaningful to you only."),
            ("What does publishing do?",
             "It sends your name, your Authenticator ID and your public keys to the gateway, so that people can choose you "
             "as Key Guardian. It cannot be undone."),
            ("Where is my authenticator kept?",
             "On this device, on a USB key or in a folder of your choice. Each authenticator has its own journal; switch "
             "from the location button at the top."),
            ("What is the journal?",
             "The list of everything that happened to your authenticator, newest first. What needs you is pinned at the top. "
             "It is kept on this device and holds no secret."),
        ]
        rows = []
        for index, (question, answer) in enumerate(topics):
            rows.append(self.expander("help-%d" % index, self.serif(t(question), 16.5), self.para(t(answer), 13.5, self.c.muted)))
            rows.append(self.hline())
        glossary = self.inset(self.label(t("Glossary")), self.kv([
            ("Authenticator", t("Your set of guardian keys, protected by your passphrase.")),
            ("Gateway", t("The Witness Angel server that relays publications and requests.")),
            ("Request", t("Someone asks you to unlock the keys of some recordings.")),
            ("Recording", t("An encrypted container made by a Witness Angel recorder."))], key_width=104))
        body = [self.serif(t("Help"), 24), self.para(t("Ask the command bar, or read the short answers below."), color=self.c.muted),
                ft.Column(rows[:-1], spacing=0, tight=True), glossary]
        return Palette(kind=t("App"), key="help", body=body, back="/")

    def d_danger(self, st, arg):
        c, t, a = self.c, self.t, st.auth
        confirm = self.field(t("Type {owner} to confirm", owner=a.owner), a.owner if arg == "armed" else "",
                             border_color=c.bad, focused_border_color=c.bad)
        button_box = ft.Container()

        def destroy(e):
            self.scenario, self.wiz, self.decisions, self.done = "not-published", {}, {}, []
            self.go("/welcome")

        def refresh(e=None):
            armed = (confirm.value or "").strip() == a.owner
            # The safe answer is the wide one
            button_box.content = ft.Row([self.chip(t("Keep my authenticator"), "/", "ghost", expand=3, height=46),
                                         self.chip(t("Destroy"), kind="danger", icon=I.DELETE_FOREVER_OUTLINED, expand=2, height=46,
                                                   disabled=not armed, on_click=destroy)], spacing=10)
            if e is not None:
                self.page.update()

        confirm.on_change = refresh
        refresh()
        warnings = [ft.Row([ft.Icon(I.WARNING_AMBER_ROUNDED, size=20, color=c.bad),
                            self.tx(t("The keys of this authenticator will be erased from “{where}”. The recordings that rely "
                                      "on them may never be decrypted.", where=t(a.where)), 13.5, expand=True, height=1.4)],
                           spacing=10, vertical_alignment=START)]
        if st.published:
            warnings.append(ft.Row([ft.Icon(I.CLOUD_DONE_OUTLINED, size=20, color=c.bad),
                                    self.tx(t("This authenticator is published: people who chose you as Key Guardian will no "
                                              "longer get your approval."), 13.5, expand=True, height=1.4)],
                                   spacing=10, vertical_alignment=START))
        if st.pending:
            warnings.append(ft.Row([ft.Icon(I.MARK_EMAIL_UNREAD_OUTLINED, size=20, color=c.bad),
                                    self.tx(t("{n} requests are still waiting for your answer.", n=len(st.pending)), 13.5,
                                            expand=True, height=1.4)], spacing=10, vertical_alignment=START))
        backup = self.inset(ft.Row([ft.Icon(I.SAVE_OUTLINED, size=18, color=c.muted),
                                    self.tx(t("Last backup: 21 November. A newer one costs nothing.") if st.backed_up
                                            else t("You have no backup of this authenticator."), 13.5, expand=True)], spacing=10),
                            self.chips(self.chip(t("Back up first"), "/backup", "soft", I.SAVE_ALT)), spacing=10)
        body = [ft.Row([self.pill(t("Cannot be undone"), "bad", I.WARNING_AMBER_ROUNDED)]),
                self.serif(t("Destroy this authenticator"), 24, c.bad),
                self.inset(*warnings, tone="bad", spacing=12), backup,
                self.italic(t("This will be the last entry of this journal.")), confirm]
        return Palette(kind=t("Danger zone"), key="danger", body=body, composer=button_box, back="/")

    def d_switch(self, st, arg):
        c, t = self.c, self.t

        def row(icon, ink, title, sub, pills=(), chips=(), route=None, current=False, dim=False):
            head = ft.Row([ft.Container(ft.Icon(icon, size=18, color="#FFFFFF"), width=38, height=38, border_radius=10, bgcolor=ink,
                                        alignment=ft.Alignment.CENTER),
                           ft.Column([self.tx(title, 15, weight=W700, max_lines=1, overflow=ELLIPSIS), self.muted(sub, 12.5)],
                                     spacing=1, tight=True, expand=True),
                           *([ft.Icon(I.BOOKMARK, size=20, color=ink)] if current else
                             [ft.Icon(I.CHEVRON_RIGHT, size=20, color=c.muted)] if route else [])], spacing=12)
            extra = ([ft.Row(list(pills), wrap=True, spacing=6, run_spacing=6)] if pills else []) + ([self.chips(*chips)] if chips else [])
            return ft.Container(ft.Column([head, *extra], spacing=10, tight=True), bgcolor=c.bg, border_radius=14, padding=14,
                                border=ft.Border.all(1.5 if current else 1, ink if current else c.line), opacity=0.6 if dim else 1,
                                on_click=(lambda e: self.go(route)) if route else None)

        device, usb = AUTHS["device"], AUTHS["usb"]
        on_usb = st.auth_key == "usb"
        connected = st.reachable
        rows = [
            row(I.SMARTPHONE, device.ink, device.owner, t("On this device") + " · ID …" + device.uid[-6:],
                [self.pill(t("Current"), "info")] * (not on_usb) + [self.pill(t("Published"), "ok", I.CLOUD_DONE_OUTLINED),
                                                                    self.pill(t("{n} requests", n=2), "info", I.MARK_EMAIL_UNREAD_OUTLINED)],
                route="/state/pending", current=not on_usb),
            row(I.USB if connected else I.USB_OFF, usb.ink if connected else c.faint, usb.owner,
                (t("USB key E: (KINGSTON)") + " · ID …" + usb.uid[-6:]) if connected else t("USB key, not connected · last seen as E:"),
                [self.pill(t("Current"), "info")] * on_usb + ([self.pill(t("Published"), "ok", I.CLOUD_DONE_OUTLINED)] if connected
                                                             else [self.pill(t("Not connected"), "bad", I.USB_OFF)]),
                chips=[] if connected else [self.chip(t("Retry"), "/state/usb", "primary", I.REFRESH, height=34)],
                route="/state/usb" if connected else None, current=on_usb),
            row(I.USB, c.muted, t("USB key F: (SANDISK)"), t("28.9 GB · FAT32"), [self.pill(t("Empty"), "neutral")],
                chips=[self.chip(t("Create here"), "/wizard/name", "soft", I.ADD, height=34),
                       self.chip(t("Restore a backup here"), "/wizard/restore", "ghost", I.RESTORE, height=34)]),
            row(I.FOLDER_OUTLINED, c.muted, t("Folder ~/Documents/old-keys"), t("Custom folder"),
                [self.pill(t("Damaged data"), "bad", I.BROKEN_IMAGE_OUTLINED)], dim=True),
        ]
        title = t("Which authenticator do you use?") if arg == "startup" else t("Your authenticators")
        body = [self.serif(title, 24),
                self.para(t("Each authenticator keeps its own journal. Plug in a USB key and it appears here."), color=c.muted),
                *rows,
                self.chips(self.chip(t("Choose another folder…"), kind="ghost", icon=I.FOLDER_OUTLINED, on_click=lambda e: None),
                           self.chip(t("Rescan"), "/switch", "ghost", I.REFRESH))]
        return Palette(kind=t("Authenticators"), key="usb-missing", body=body, back="/")

    # ------------------------------------------------------------------------------------------ command palette

    def palette_groups(self, st):
        t, n = self.t, len(st.pending)
        suggested, duties = [], []
        if n:
            suggested.append((I.MARK_EMAIL_UNREAD_OUTLINED, t("Answer the requests"), t("{n} waiting", n=n), "/requests", "request inbox accept reject demandes"))
        if not st.published:
            suggested.append((I.PUBLISH, t("Publish my authenticator"), GATEWAY_URL.split("/")[2], "/publish", "publish gateway publier"))
        if not st.backed_up:
            suggested.append((I.SAVE_ALT, t("Make a backup"), t("none yet"), "/backup", "backup export zip sauvegarde"))
        if not suggested:
            suggested.append((I.KEY_OUTLINED, t("Check my passphrase"), t("last checked 30 Nov"), "/check", "passphrase check verify"))
        if n == 0:
            duties.append((I.MAIL_OUTLINE, t("See the requests"), t("none waiting"), "/requests", "request inbox history demandes"))
        duties += [(I.KEY_OUTLINED, t("Check my passphrase"), t("last checked 30 Nov"), "/check", "passphrase check verify phrase"),
                   (I.QR_CODE_2, t("Show my guardian card"), t("copy or share my ID"), "/card", "id copy share qr identity carte")]
        if st.published:
            duties.append((I.CLOUD_DONE_OUTLINED, t("See my publication"), t("Published"), "/publish", "publish gateway publication"))
        return [
            (t("Suggested now"), suggested),
            (t("Guardian duties"), duties),
            (t("Keep it safe"), [(I.SAVE_ALT, t("Make a backup"), t("last one 21 Nov") if st.backed_up else t("none yet"), "/backup", "backup export zip sauvegarde"),
                                 (I.RESTORE, t("Restore from a backup"), "", "/backup", "restore import zip restaurer"),
                                 (I.INFO_OUTLINE, t("Technical details"), "", "/technical", "technical keys path id details")]),
            (t("Journal"), [(I.SWAP_HORIZ, t("Switch authenticator"), t(st.auth.short_where), "/switch", "switch usb folder location changer"),
                            (I.REFRESH, t("Refresh the status"), t("checked 4 min ago"), "/", "refresh reload status actualiser")]),
            (t("App"), [(I.SETTINGS_OUTLINED, t("Settings"), "", "/settings", "settings gateway url language theme parametres"),
                        (I.TRANSLATE, t("Switch to French") if self.lang == "en" else t("Switch to English"), "", "@lang", "language langue french english francais"),
                        (I.DARK_MODE_OUTLINED, t("Paper theme") if self.night else t("Night theme"), "", "@night", "theme dark night light paper"),
                        (I.HELP_OUTLINE, t("Help"), "", "/help", "help faq glossary aide")]),
            (t("Danger zone"), [(I.DELETE_FOREVER_OUTLINED, t("Destroy this authenticator…"), "", "/danger", "destroy delete remove erase detruire")]),
        ]

    def run_command(self, route):
        under = "/" + "/".join(self.under)
        if route == "@lang":
            self.go(under, lang="en" if self.lang == "fr" else "fr")
        elif route == "@night":
            self.go(under, night=not self.night)
        else:
            self.go(route)

    def palette_rows(self, st, query):
        c = self.c
        query = query.strip().lower()
        rows, first = [], None
        for title, items in self.palette_groups(st):
            items = [item for item in items if not query or query in (item[1] + " " + item[4]).lower()]
            if query and title == self.t("Suggested now"):
                continue  # A search shows each action once
            if not items:
                continue
            rows.append(ft.Container(self.label(title, c.bad if title == self.t("Danger zone") else None),
                                     padding=ft.Padding.only(left=18, right=18, top=14, bottom=4)))
            for icon, label, hint, route, _keywords in items:
                danger = route == "/danger"
                is_first = first is None
                first = first or route
                rows.append(ft.Container(
                    ft.Row([ft.Icon(icon, size=19, color=c.bad if danger else c.primary),
                            ft.Text(label, size=14.5, weight=W500, color=c.bad if danger else c.ink, expand=True),
                            *([self.muted(hint, 12.5)] if hint else []),
                            *([ft.Icon(I.KEYBOARD_RETURN, size=15, color=c.muted)] if is_first and query else [])], spacing=12),
                    padding=ft.Padding.symmetric(horizontal=12, vertical=11), margin=ft.Margin.symmetric(horizontal=6),
                    border_radius=10, bgcolor=c.primary_soft if is_first and query else None,
                    on_click=lambda e, route=route: self.run_command(route)))
        if not rows:
            rows.append(ft.Container(self.muted(self.t("Nothing matches “{q}”.", q=query)), padding=18))
        return rows, first

    def palette(self, query):
        """The overlay of the command bar: a searchable list of everything the app can do."""
        c, t = self.c, self.t
        st = self.state()
        rows, first = self.palette_rows(st, query)
        listing = ft.ListView(rows, expand=True, spacing=0, padding=ft.Padding.only(bottom=10))
        state = {"first": first}
        close_route = "/" + "/".join(self.under)
        self.back = close_route

        def changed(e):
            listing.controls, state["first"] = self.palette_rows(st, e.control.value or "")
            self.page.update()

        def submit(e):
            if state["first"]:
                self.run_command(state["first"])

        search = ft.TextField(value=query, hint_text=t("What do you want to do?"), autofocus=True, border=ft.NoInputBorder(),
                              text_size=16, color=c.ink, hint_style=ft.TextStyle(color=c.faint), cursor_color=c.primary,
                              on_change=changed, on_submit=submit, expand=True, dense=True)
        head = ft.Container(ft.Row([ft.Icon(I.BOLT, size=20, color=c.primary), search,
                                    ft.IconButton(icon=I.CLOSE, icon_color=c.muted, icon_size=18, tooltip=t("Close"),
                                                  on_click=lambda e: self.go(close_route))], spacing=8),
                            padding=ft.Padding.only(left=18, right=8, top=8, bottom=8))
        foot = ft.Container(ft.Row([self.muted(t("Enter to run"), 11.5), self.muted("·", 11.5), self.muted(t("Esc to close"), 11.5)],
                                   spacing=8), padding=ft.Padding.symmetric(horizontal=18, vertical=10),
                            border=ft.Border.only(top=ft.BorderSide(1, c.line)))
        wide = self.is_wide
        radius = ft.BorderRadius.all(20) if wide else ft.BorderRadius.only(top_left=22, top_right=22)
        panel = ft.Container(ft.Column([head, self.hline(), listing, *([foot] if wide else [])], spacing=0), bgcolor=c.surface,
                             border_radius=radius, width=620 if wide else None, height=560 if wide else None, expand=not wide,
                             shadow=ft.BoxShadow(blur_radius=40, color=ft.Colors.with_opacity(0.30, c.shadow), offset=ft.Offset(0, 12)),
                             on_click=lambda e: None, clip_behavior=ft.ClipBehavior.ANTI_ALIAS)
        # Narrow: a sheet that fills the width and the height under the header. Wide: a centred floating panel.
        holder = ft.Column([panel], spacing=0, horizontal_alignment=CENTER if wide else ft.CrossAxisAlignment.STRETCH)
        return [ft.Container(holder, left=0, top=0, right=0, bottom=0, bgcolor=ft.Colors.with_opacity(0.45, c.cover),
                             padding=ft.Padding.only(top=84 if wide else 110), on_click=lambda e: self.go(close_route))]

    # ------------------------------------------------------------------------------------------ splash

    def splash(self):
        c = self.c
        return ft.Container(ft.Column([ft.Icon(I.AUTO_STORIES, size=56, color=c.primary),
                                       self.serif("Witness Angel Authenticator", 22),
                                       self.italic(self.t("Looking for your authenticator…")),
                                       ft.Container(ft.ProgressBar(color=c.primary, bgcolor=c.primary_soft), width=180,
                                                    padding=ft.Padding.only(top=8))],
                                      spacing=10, tight=True, horizontal_alignment=CENTER), alignment=ft.Alignment.CENTER, expand=True)

    # ------------------------------------------------------------------------------------------ wizard: a conversation

    WIZARD_STEPS = ("location", "name", "passphrase", "hint", "safety")

    def bot(self, *lines, extra=None):
        c = self.c
        bubbles = [ft.Container(self.para(line, 14.5), bgcolor=c.surface, border=ft.Border.all(1, c.line), padding=12,
                                border_radius=ft.BorderRadius.only(top_left=4 if index == 0 else 16, top_right=16, bottom_left=16,
                                                                   bottom_right=16)) for index, line in enumerate(lines)]
        if extra is not None:
            bubbles.append(extra)
        avatar = ft.Container(ft.Icon(I.AUTO_STORIES, size=16, color=c.on_primary), width=30, height=30, border_radius=15,
                              bgcolor=c.primary, alignment=ft.Alignment.CENTER)
        return ft.Row([avatar, ft.Column(bubbles, spacing=6, tight=True, expand=True, horizontal_alignment=START),
                       ft.Container(width=24)], spacing=10, vertical_alignment=START)

    def me(self, text, edit_route=None):
        c = self.c
        bubble = ft.Container(ft.Text(text, size=14.5, color=c.on_primary, style=ft.TextStyle(height=1.4)), bgcolor=c.primary,
                              padding=12, border_radius=ft.BorderRadius.only(top_left=16, top_right=16, bottom_left=16, bottom_right=4))
        column = [bubble]
        if edit_route:
            column.append(ft.Container(ft.Text(self.t("Edit"), size=11.5, weight=W600, color=c.muted),
                                       on_click=lambda e: self.go(edit_route), padding=ft.Padding.symmetric(horizontal=4)))
        return ft.Row([ft.Container(width=56), ft.Container(ft.Column(column, spacing=2, tight=True, horizontal_alignment=END),
                                                            expand=True, alignment=ft.Alignment.CENTER_RIGHT)])

    def choice(self, icon, title, subtitle, route=None, recommended=False, disabled=False, on_click=None):
        c = self.c
        handler = None if disabled else (on_click or (lambda e: self.go(route)))
        title_row = [ft.Text(title, size=14.5, weight=W600, color=c.faint if disabled else c.ink)]
        if recommended:
            title_row.append(self.pill(self.t("Recommended"), "info"))
        return ft.Container(ft.Row([self.round_icon(icon, "neutral" if disabled else "info", 36),
                                    ft.Column([ft.Row(title_row, spacing=8, wrap=True, run_spacing=2),
                                               self.tx(subtitle, 12.5, c.bad if disabled else c.muted)], spacing=1, tight=True, expand=True),
                                    *([] if disabled else [ft.Icon(I.CHEVRON_RIGHT, size=20, color=c.muted)])], spacing=12),
                            bgcolor=c.surface, border=ft.Border.all(1, c.line_strong if not disabled else c.line), border_radius=14,
                            padding=ft.Padding.symmetric(horizontal=12, vertical=10), on_click=handler, ink=handler is not None)

    def send_button(self, on_click, disabled=False):
        c = self.c
        return ft.Container(ft.Icon(I.ARROW_UPWARD, size=20, color=c.faint if disabled else c.on_primary), width=44, height=44,
                            border_radius=22, bgcolor=c.sunken if disabled else c.primary, alignment=ft.Alignment.CENTER,
                            on_click=None if disabled else on_click, tooltip=self.t("Continue"))

    def wizard(self, segs):
        c, t, w = self.c, self.t, self.wiz
        step = "welcome" if segs[0] == "welcome" else (segs[1] if len(segs) > 1 else "location")
        demo_errors = step == "passphrase-errors"
        if demo_errors:
            step = "passphrase"
            w["passphrase"], w["confirm"] = "blue kite", "blue kitten"
        order = ("welcome",) + self.WIZARD_STEPS + ("generating", "ready")
        reached = order.index(step) if step in order else 0
        defaults = (("location", "On this device"), ("name", "Alice Martin"), ("passphrase", "maple anchor violet lantern tide"),
                    ("hint", AUTHS["device"].hint))
        for index, (key, value) in enumerate(defaults):  # Reached by URL: earlier answers get demo values
            if index + 1 < reached and not w.get(key):
                w[key] = value
                if key == "passphrase":
                    w["confirm"] = value
        self.back = None
        chat = [self.bot(t("Hello! I am your guardian's journal."),
                         t("As a Key Guardian, you help protect recordings: nobody can decrypt them without your approval."),
                         t("What would you like to do?"))]
        composer, question = None, 0
        if step == "welcome":
            composer = self.wz_welcome()
        elif step == "restore":
            chat += [self.me(t("Restore from a backup"), "/welcome"),
                     self.bot(t("Which backup should I restore?"),
                              t("I looked in your exports folder. You can also browse for another ZIP archive."))]
            composer = self.wz_restore()
        elif step == "existing":
            chat += [self.me(t("I already have one"), "/welcome"),
                     self.bot(t("Here is what I found on this computer."),
                              t("Pick the authenticator you use, or an empty place to create one."))]
            composer = self.wz_existing()
        else:
            chat.append(self.me(t("Create a new authenticator"), "/welcome"))
            questions = {
                "location": ([t("Where should I keep it?")], lambda: t(w["location"])),
                "name": ([t("What is your name?"), t("It is shown to the people who choose you as Key Guardian.")], lambda: w["name"]),
                "passphrase": ([t("Now choose a passphrase."),
                                t("A good passphrase is 4 or more unrelated words, 20 characters minimum. It protects your keys "
                                  "and never leaves this device.")],
                               lambda: "•" * 14 + "   " + t("{n} characters", n=len(w["passphrase"]))),
                "hint": ([t("Give me a hint that will help you remember it."),
                          t("It is a public reminder: never write the passphrase itself.")], lambda: w["hint"]),
                "safety": ([t("One last thing before I create your keys.")], lambda: t("I have stored my passphrase somewhere safe")),
            }
            for number, key in enumerate(self.WIZARD_STEPS, start=1):
                lines, answer = questions[key]
                chat.append(self.bot(*lines, extra=self.wz_summary() if key == "safety" else None))
                if key == step:
                    composer, question = getattr(self, "wz_" + key)(demo_errors), number
                    break
                chat.append(self.me(answer(), "/wizard/" + key))
            else:
                question = 5
                if step == "generating":
                    chat.append(self.bot(t("Creating your authenticator…"), extra=self.wz_progress()))
                    composer = ft.Row([ft.Icon(I.HOURGLASS_EMPTY, size=16, color=c.muted),
                                       self.muted(t("This can take a few minutes on a phone. Keep the app open."), expand=True)], spacing=8)
                    if w.pop("run", False):
                        self.page.run_task(self.wz_generate)
                else:
                    chat.append(self.bot(t("Your authenticator is ready."),
                                         t("I have written the first entry of your journal. Two things are worth doing next:")))
                    composer = self.wz_ready()

        progress = ft.Container()
        if question:
            progress = ft.Row([ft.Container(ft.ProgressBar(value=question / 5, color=c.primary, bgcolor=c.line, bar_height=4,
                                                           border_radius=2), expand=True),
                               self.muted(t("Question {n} of 5", n=question), 12)], spacing=12, vertical_alignment=CENTER)
        language = ft.Row([self.chip("EN", kind="selected" if self.lang == "en" else "ghost", height=30,
                                     on_click=lambda e: self.go(self.current_path(), lang="en")),
                           self.chip("FR", kind="selected" if self.lang == "fr" else "ghost", height=30,
                                     on_click=lambda e: self.go(self.current_path(), lang="fr"))], spacing=6, tight=True)
        wide = self.is_wide
        brand = [] if wide else [ft.Icon(I.AUTO_STORIES, size=20, color=c.primary),
                                 self.tx("Witness Angel Authenticator", 13.5, weight=W700, expand=True, max_lines=1, overflow=ELLIPSIS)]
        top = ft.Container(ft.Column([ft.Row([*brand, *([ft.Container(expand=True)] if wide else []), language], spacing=8,
                                             vertical_alignment=CENTER), progress], spacing=10, tight=True),
                           padding=ft.Padding.only(left=16, right=16, top=12, bottom=8))
        pad = 16
        conversation = ft.ListView(chat, expand=True, spacing=12, auto_scroll=True,
                                   padding=ft.Padding.only(left=pad, right=pad, top=8, bottom=16))
        dock = ft.Container(composer, padding=ft.Padding.only(left=pad, right=pad, top=14, bottom=16), bgcolor=c.bg,
                            border=ft.Border.only(top=ft.BorderSide(1, c.line)))
        column = ft.Column([top, conversation, dock], spacing=0, expand=True)
        if not wide:
            return column
        chapters = [("welcome", t("What you want to do"))] + list(zip(self.WIZARD_STEPS, (
            t("Where to keep it"), t("Your name"), t("Your passphrase"), t("A hint"), t("Before you continue")))) + [
            ("ready", t("Your journal opens"))]
        rows = []
        for index, (key, title) in enumerate(chapters):
            past, here = order.index(key) < reached, key == step or (key == "ready" and step == "generating")
            if step in ("restore", "existing"):
                past, here = key == "welcome", False
            ink = c.cover if here else c.on_cover_muted
            if past:
                mark = ft.Icon(I.CHECK, size=14, color=c.cover)
            elif key in ("welcome", "ready"):  # Only the five questions are numbered, like "Question n of 5"
                mark = ft.Icon(I.WAVING_HAND_OUTLINED if key == "welcome" else I.AUTO_STORIES_OUTLINED, size=13, color=ink)
            else:
                mark = ft.Text(str(index), size=11.5, weight=W700, color=ink)
            rows.append(ft.Row([ft.Container(mark, width=24, height=24, border_radius=12, alignment=ft.Alignment.CENTER,
                                             bgcolor=c.on_cover if past or here else None,
                                             border=None if past or here else ft.Border.all(1, c.on_cover_muted)),
                                ft.Text(title, size=14, weight=W700 if here else W500,
                                        color=c.on_cover if past or here else c.on_cover_muted)], spacing=12))
        cover = ft.Container(ft.Column([
            ft.Row([ft.Icon(I.AUTO_STORIES, size=20, color=c.on_cover), self.label("Witness Angel Authenticator", c.on_cover)], spacing=10),
            ft.Container(height=40),
            ft.Text(t("A journal of everything you guard."), size=38, color=c.on_cover, font_family=SERIF_BOLD,
                    style=ft.TextStyle(height=1.12)),
            ft.Container(height=10),
            ft.Text(t("Recordings stay sealed until their Key Guardians agree to open them. This journal is where you are "
                      "asked, where you answer, and where everything is written down."), size=15, color=c.on_cover_muted,
                    style=ft.TextStyle(height=1.5)),
            ft.Container(height=30), ft.Column(rows, spacing=14, tight=True)], spacing=0),
            width=440, bgcolor=c.cover, padding=ft.Padding.only(left=44, right=40, top=36, bottom=36))
        return ft.Row([cover, ft.Container(ft.Row([ft.Container(column, width=640)], alignment=ft.MainAxisAlignment.CENTER,
                                                  vertical_alignment=STRETCH), expand=True)],
                      spacing=0, expand=True, vertical_alignment=STRETCH)

    def wz_welcome(self):
        t = self.t

        def choose(path, route):
            self.wiz = {}
            self.go(route)

        return ft.Column([
            self.choice(I.ADD_CIRCLE_OUTLINE, t("Create a new authenticator"), t("Generate your keys, protected by a passphrase"),
                        recommended=True, on_click=lambda e: choose("create", "/wizard/location")),
            self.choice(I.RESTORE, t("Restore from a backup"), t("Use a ZIP archive exported earlier"),
                        on_click=lambda e: choose("restore", "/wizard/restore")),
            self.choice(I.USB, t("I already have one"), t("On a USB key or in a folder"),
                        on_click=lambda e: choose("existing", "/wizard/existing"))], spacing=8, tight=True, horizontal_alignment=STRETCH)

    def wz_location(self, demo=False):
        t = self.t

        def pick(label):
            self.wiz["location"] = label
            self.go("/wizard/name")

        return ft.Column([
            self.choice(I.SMARTPHONE, t("On this device"), t("Stored in the app's private storage"), recommended=True,
                        on_click=lambda e: pick("On this device")),
            self.choice(I.USB, t("USB key E: (KINGSTON)"), t("14.4 GB · FAT32 · empty"), on_click=lambda e: pick("USB key E: (KINGSTON)")),
            self.choice(I.USB, t("USB key F: (SANDISK)"), t("This key is read-only: nothing can be written on it"), disabled=True),
            self.choice(I.FOLDER_OUTLINED, t("Other folder…"), t("Choose a folder of this computer"),
                        on_click=lambda e: pick("Folder ~/Documents/guardian"))], spacing=8, tight=True, horizontal_alignment=STRETCH)

    def wz_name(self, demo=False):
        t, w = self.t, self.wiz
        counter = self.muted("%d / 100" % len(w.get("name", "")), 12)
        field = self.field(t("Your name"), w.get("name", ""), autofocus=True, expand=True)

        def changed(e):
            counter.value = "%d / 100" % len(field.value.strip())
            self.page.update()

        def send(e=None):
            name = (field.value or "").strip()
            if not name or len(name) > 100:
                field.error = t("Please enter your name") if not name else t("100 characters maximum")
                self.page.update()
                return
            w["name"] = name
            self.go("/wizard/passphrase")

        field.on_change, field.on_submit = changed, send
        return ft.Column([ft.Row([field, self.send_button(send)], spacing=10, vertical_alignment=START),
                          ft.Row([ft.Container(expand=True), counter])], spacing=4, tight=True)

    def passphrase_errors(self, passphrase, confirm, strict):
        t = self.t
        first = second = None
        if (passphrase or strict) and len(passphrase) < 20:
            first = t("Passphrase must be at least 20 characters long.")
        elif len(passphrase) > 100:
            first = t("100 characters maximum")
        if (confirm or strict) and confirm != passphrase:
            second = t("The passphrases do not match")
        return first, second

    def wz_passphrase(self, demo=False):
        c, t, w = self.c, self.t, self.wiz
        first, second = self.passphrase_errors(w.get("passphrase", ""), w.get("confirm", ""), demo)
        one = self.field(t("Passphrase"), w.get("passphrase", ""), password=True, autofocus=not demo, error=first)
        two = self.field(t("Confirm the passphrase"), w.get("confirm", ""), password=True, error=second)
        counter = self.tx("", 12.5, weight=W600)
        action = ft.Container()

        def refresh(e=None, strict=False):
            value, again = one.value or "", two.value or ""
            if e is not None:
                one.error, two.error = self.passphrase_errors(value, again, strict)
            valid = 20 <= len(value) <= 100 and value == again
            counter.value = t("{n} / 20 characters minimum", n=len(value))
            counter.color = c.ok if len(value) >= 20 else c.muted
            action.content = self.chip(t("Continue"), kind="primary", icon=I.ARROW_FORWARD, disabled=not valid, height=42,
                                       on_click=lambda ev: send())
            if e is not None:
                self.page.update()

        def send(e=None):
            value, again = one.value or "", two.value or ""
            if not (20 <= len(value) <= 100 and value == again):
                refresh(True, strict=True)
                return
            w["passphrase"], w["confirm"] = value, again
            self.go("/wizard/hint")

        def suggest(e):
            words = " ".join(random.SystemRandom().sample(SUGGESTION_WORDS, 5))
            one.value = two.value = words
            one.password = two.password = False  # A suggested passphrase is shown, so that it can be written down
            refresh(True)

        one.on_change = two.on_change = refresh
        two.on_submit = send
        refresh()
        meter = ft.Container(ft.Row([ft.Icon(I.STRAIGHTEN, size=15, color=c.muted), counter], spacing=6),
                             padding=ft.Padding.only(left=2, bottom=10))
        return ft.Column([one, meter, two,
                          ft.Row([self.chip(t("Suggest one"), kind="ghost", icon=I.AUTO_AWESOME, on_click=suggest, height=42),
                                  ft.Container(expand=True), action], spacing=8)],
                         spacing=8, tight=True, horizontal_alignment=STRETCH)

    def wz_hint(self, demo=False):
        t, w = self.t, self.wiz
        field = self.field(t("Passphrase hint"), w.get("hint", ""), autofocus=True, expand=True,
                           helper=t("Anyone holding your authenticator can read it."))

        def send(e=None):
            hint = (field.value or "").strip()
            if not hint:
                field.error = t("Please enter a passphrase hint")
            elif w.get("passphrase", "").lower() in hint.lower():
                field.error = t("The hint must not contain the passphrase")
            else:
                w["hint"] = hint
                self.go("/wizard/safety")
                return
            self.page.update()

        field.on_submit = send
        return ft.Row([field, self.send_button(send)], spacing=10, vertical_alignment=START)

    def wz_summary(self):
        c, t, w = self.c, self.t, self.wiz
        return ft.Container(ft.Column([
            self.kv([("Name", w.get("name", "")), ("Kept", t(w.get("location", ""))), ("Hint", w.get("hint", ""))], key_width=56),
            self.hline(),
            ft.Row([ft.Icon(I.WARNING_AMBER_ROUNDED, size=18, color=c.warn),
                    self.tx(t("If you forget your passphrase, nobody can recover it, and the recordings that rely on you may "
                              "never be decrypted."), 13.5, expand=True, height=1.4)], spacing=10, vertical_alignment=START)],
            spacing=10, tight=True), bgcolor=c.warn_soft, border_radius=16, padding=14)

    def wz_safety(self, demo=False):
        t, w = self.t, self.wiz
        action = ft.Container()

        def refresh(e=None):
            if e is not None:
                w["safe"] = bool(e.control.value)
            action.content = self.chip(t("Create my authenticator"), kind="primary", icon=I.KEY, disabled=not w.get("safe"),
                                       height=46, on_click=create)
            if e is not None:
                self.page.update()

        def create(e):
            w["run"] = True
            self.go("/wizard/generating")

        refresh()
        return ft.Column([ft.Checkbox(label=t("I have stored my passphrase somewhere safe"), value=bool(w.get("safe")),
                                      on_change=refresh, active_color=self.c.primary,
                                      label_style=ft.TextStyle(size=14.5, color=self.c.ink)), action],
                         spacing=10, tight=True, horizontal_alignment=STRETCH)

    def wz_progress(self):
        c, t = self.c, self.t
        self.gen_label = self.tx(t("Generating key {n} of 3", n=2), 13.5, weight=W600)
        self.gen_bar = ft.ProgressBar(value=0.5, color=c.primary, bgcolor=c.line, bar_height=6, border_radius=3)
        steps = ft.Row([self.pill(t("Prepared"), "ok", I.CHECK), self.pill(t("Key 1"), "ok", I.CHECK),
                        self.pill(t("Key 2"), "info", I.HOURGLASS_EMPTY), self.pill(t("Key 3"), "neutral")], spacing=6, wrap=True, run_spacing=6)
        return ft.Container(ft.Column([self.gen_label, self.gen_bar, steps], spacing=10, tight=True), bgcolor=c.surface,
                            border=ft.Border.all(1, c.line), border_radius=16, padding=14)

    async def wz_generate(self):
        for number, value in ((2, 0.5), (3, 0.8), (3, 1.0)):
            await asyncio.sleep(1.0)
            self.gen_label.value, self.gen_bar.value = self.t("Generating key {n} of 3", n=number), value
            self.page.update()
        self.scenario, self.decisions, self.done = "not-published", {}, []
        self.go("/wizard/ready")

    def wz_ready(self):
        t = self.t

        def leave(route):
            self.scenario, self.decisions, self.done = "not-published", {}, []
            self.go(route)

        return ft.Column([
            self.choice(I.PUBLISH, t("Publish it"), t("So that people can choose you as Key Guardian"), recommended=True,
                        on_click=lambda e: leave("/publish")),
            self.choice(I.SAVE_ALT, t("Make a backup"), t("A ZIP archive to keep somewhere safe"), on_click=lambda e: leave("/backup")),
            self.choice(I.AUTO_STORIES_OUTLINED, t("Later"), t("Open my journal: both will be waiting at the top"),
                        on_click=lambda e: leave("/"))], spacing=8, tight=True, horizontal_alignment=STRETCH)

    def wz_restore(self):
        t = self.t

        def restore(e):
            self.scenario, self.decisions, self.done = "healthy", {}, []
            self.go("/check")

        return ft.Column([
            self.choice(I.FOLDER_ZIP_OUTLINED, BACKUP_FILE, t("Alice Martin · 21 November 2026 · 3 keys"), on_click=restore),
            self.choice(I.FOLDER_ZIP_OUTLINED, "authenticator_e417bd.zip",
                        t("Alice Martin (office) · 2 March 2026 · 3 keys"), on_click=restore),
            self.choice(I.FOLDER_OUTLINED, t("Browse for another archive…"), t("ZIP archives exported by this app")),
        ], spacing=8, tight=True, horizontal_alignment=STRETCH)

    def wz_existing(self):
        t = self.t

        def use(scenario):
            self.scenario, self.decisions, self.done = scenario, {}, []
            self.go("/")

        return ft.Column([
            self.choice(I.USB, AUTHS["usb"].owner, t("USB key E: (KINGSTON)") + " · ID …" + AUTHS["usb"].uid[-6:],
                        on_click=lambda e: use("usb")),
            self.choice(I.USB, t("USB key F: (SANDISK)"), t("Empty: create an authenticator here"),
                        on_click=lambda e: self.go("/wizard/name")),
            self.choice(I.FOLDER_OUTLINED, t("Folder ~/Documents/old-keys"), t("Damaged data: it cannot be used"), disabled=True),
            self.choice(I.FOLDER_OUTLINED, t("Choose another folder…"), t("Look somewhere else on this computer")),
        ], spacing=8, tight=True, horizontal_alignment=STRETCH)


def main(page: ft.Page):
    JournalApp(page).start()


if __name__ == "__main__":
    logging.basicConfig(level=os.environ.get("WA_LOG_LEVEL", "INFO").upper())
    # FLET_FORCE_WEB_SERVER=1 serves without opening a browser tab (used to take the screenshots)
    ft.run(main, view=ft.AppView.WEB_BROWSER, port=PORT, assets_dir=os.path.join(HERE, "assets"))
