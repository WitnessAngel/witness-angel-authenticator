"""The Readiness board: a hero with the readiness ring and ONE next step, the four "get ready" tiles
that expand in place into their action, the requests, and the routine checks."""
import flet as ft

from fake_data import T, D, TODAY, GATEWAY_HOST, RECHECK_DAYS, steps, score, ring_states, focus_queue
from shell import shell, page_head, page_body, pad, lanes_strip, logo
from screens_requests import request_card, plural
from ui_kit import (
    INK, INK_SOFT, PAPER, CARD, LINE, LINE_STRONG, TEXT, BODY, MUTED, ON_INK, ON_INK_SOFT, SIGNAL, LINK, TONES,
    W6, W7, W8, CENTER, START, STRETCH, ELLIPSIS, txt, h1, h2, muted, label, mono, ring, ring_score, chip, glyph,
    avatar, card, note, kv, divider, icon_text, btn, icon_btn, field, Tile, TileGroup, fake_qr,
)


# ---------------------------------------------------------------- texts of the four steps

def step_texts(keyring, step_id, state):
    """(title, status line) of a step, worded as a duty while open and as a fact once done."""
    done = state == "done"
    if step_id == "created":
        return (T("Authenticator created", "Authentifieur créé"),
                T("{n} keys, all usable · created on {d}", "{n} clés, toutes utilisables · créé le {d}").format(
                    n=keyring.keys, d=D(keyring.created)))
    if step_id == "passphrase":
        if done:
            return (T("Passphrase remembered", "Phrase secrète mémorisée"),
                    T("Verified {n} days ago · next check in {m} days",
                      "Vérifiée il y a {n} jours · prochain contrôle dans {m} jours").format(
                        n=keyring.verified_days, m=RECHECK_DAYS - keyring.verified_days)
                    if keyring.verified_days else T("Verified today · next check in 90 days",
                                                    "Vérifiée aujourd'hui · prochain contrôle dans 90 jours"))
        if state == "due":
            return (T("Prove you still remember your passphrase", "Prouvez que vous connaissez encore votre phrase"),
                    T("Verified {n} days ago: time to check again",
                      "Vérifiée il y a {n} jours : à contrôler de nouveau").format(n=keyring.verified_days))
        return (T("Prove you remember your passphrase", "Prouvez que vous connaissez votre phrase secrète"),
                T("Before anyone depends on you", "Avant que quelqu'un ne compte sur vous"))
    if step_id == "backup":
        if done:
            return (T("Backed up", "Sauvegardé"),
                    T("Last backup on {d}", "Dernière sauvegarde le {d}").format(d=D(keyring.backup)))
        return (T("Back up your keys", "Sauvegardez vos clés"),
                T("A lost device would mean lost keys", "Un appareil perdu, ce sont des clés perdues"))
    if done:
        return (T("Published", "Publié"),
                T("People can choose you as Key Guardian", "On peut vous choisir comme Gardien de Clés"))
    return (T("Publish your authenticator", "Publiez votre authentifieur"),
            T("Nobody can choose you yet", "Personne ne peut encore vous choisir"))


STEP_ICONS = {"created": ft.Icons.KEY, "passphrase": ft.Icons.PSYCHOLOGY_OUTLINED, "backup": ft.Icons.SAVE_ALT,
              "publish": ft.Icons.PUBLIC}


def step_cta(step_id):
    return {"passphrase": T("Check my passphrase", "Vérifier ma phrase secrète"),
            "backup": T("Back up now", "Sauvegarder maintenant"),
            "publish": T("Publish now", "Publier maintenant")}[step_id]


def headline(keyring):
    """The single sentence and the single action of the hero, from the detected state."""
    if not keyring.connected:
        return dict(tone="mute", kicker=T("Not connected", "Non branchée"),
                    title=T("Your USB key is not connected", "Votre clé USB n'est pas branchée"),
                    body=T("Plug in “{label}” to use this keyring. It was {n}/4 ready when last seen on {d}.",
                           "Branchez « {label} » pour utiliser ce trousseau. Il était prêt à {n}/4 le {d}.").format(
                        label=keyring.label, n=score(keyring), d=D(keyring.last_seen)),
                    cta=T("Retry", "Réessayer"), icon=ft.Icons.REFRESH, action="retry")
    if keyring.offline:
        return dict(tone="warn", kicker=T("Offline", "Hors ligne"),
                    title=T("{n}/4 ready when last checked", "Prêt à {n}/4 au dernier contrôle").format(
                        n=score(keyring)),
                    body=T("The gateway cannot be reached, so new requests cannot be seen. This is what we knew "
                           "{t}.", "La passerelle est injoignable : les nouvelles demandes ne sont pas visibles. "
                           "Voici l'état connu {t}.").format(t=T(keyring.checked, "il y a 2 heures")),
                    cta=T("Retry", "Réessayer"), icon=ft.Icons.REFRESH, action="online")
    pending = keyring.pending
    states = {s["id"]: s["state"] for s in steps(keyring)}
    if pending:
        return dict(tone="warn", kicker=T("Needs you now", "À faire maintenant"),
                    title=plural(len(pending), "1 request is waiting for you", "{n} requests are waiting for you",
                                 "1 demande vous attend", "{n} demandes vous attendent"),
                    body=T("Someone needs your approval to decrypt recordings. The oldest has waited {t}.",
                           "Quelqu'un a besoin de votre accord pour déchiffrer des enregistrements. "
                           "La plus ancienne attend depuis {t}.").format(t=pending[0].waited),
                    cta=T("Answer now", "Répondre maintenant"), icon=ft.Icons.CENTER_FOCUS_STRONG, action="focus")
    if states["passphrase"] == "due":
        return dict(tone="warn", kicker=T("Needs you now", "À faire maintenant"),
                    title=T("Time for a memory check", "C'est l'heure du contrôle de mémoire"),
                    body=T("You last proved you remember your passphrase {n} days ago. Check it again to stay ready.",
                           "Vous avez prouvé connaître votre phrase secrète il y a {n} jours. "
                           "Vérifiez-la de nouveau pour rester prêt.").format(n=keyring.verified_days),
                    cta=step_cta("passphrase"), icon=ft.Icons.CENTER_FOCUS_STRONG, action="focus")
    done = score(keyring)
    if done < 4:
        next_id = next(s["id"] for s in steps(keyring) if s["state"] == "next")
        body = {
            "passphrase": T("Your keys exist. Now prove you remember your passphrase, before anyone depends on you.",
                            "Vos clés existent. Prouvez maintenant que vous connaissez votre phrase secrète."),
            "backup": T("Back up your keys: today they only live in one place.",
                        "Sauvegardez vos clés : elles n'existent aujourd'hui qu'à un seul endroit."),
            "publish": T("One step left to protect testimonies: publish, so that people can choose you as "
                         "Key Guardian.",
                         "Encore une étape pour protéger des témoignages : publiez, pour que l'on puisse vous "
                         "choisir comme Gardien de Clés."),
        }[next_id]
        left = 4 - done
        return dict(tone="warn", kicker=T("Getting ready", "Préparation"),
                    title=T("Almost ready", "Presque prêt") if left == 1 else
                    T("{n} steps to go", "Encore {n} étapes").format(n=left),
                    body=body, cta=step_cta(next_id), icon=ft.Icons.CENTER_FOCUS_STRONG, action="focus")
    return dict(tone="ok", kicker=T("All set", "Tout est en ordre"),
                title=T("You are ready", "Vous êtes prêt"),
                body=T("People can choose you as Key Guardian, and nothing needs you right now.",
                       "On peut vous choisir comme Gardien de Clés, et rien ne vous attend pour l'instant."),
                cta=None, icon=None, action=None)


# ---------------------------------------------------------------- hero

def hero_card(A, keyring, vertical=False):
    info = headline(keyring)
    size = 136 if vertical else 96
    if keyring.connected:
        center = ring_score(size, score(keyring), caption=T("ready", "prêt") if vertical else None, dark=True)
    else:
        center = ft.Icon(ft.Icons.USB_OFF, size=size * 0.32, color=ON_INK_SOFT)
    the_ring = ring(size, ring_states(keyring), dark=True, center=center)
    if keyring.offline:  # A last known state is shown dimmed
        the_ring = ft.Container(the_ring, opacity=0.45)
    pending = len(keyring.pending)
    if pending:  # The ring says "ready"; the amber dot says "and someone is waiting"
        the_ring = ft.Stack(width=size, height=size, controls=[the_ring, ft.Container(
            ft.Text(str(pending), size=12, weight=W8, color=INK), width=24, height=24, border_radius=24,
            bgcolor=SIGNAL, alignment=ft.Alignment.CENTER, right=0, top=0, border=ft.Border.all(2, INK))])
    kicker_color = {"warn": SIGNAL, "ok": "#7BE3A4", "mute": ON_INK_SOFT}[info["tone"]]
    align = ft.TextAlign.CENTER if vertical else ft.TextAlign.START
    texts = ft.Column(spacing=5, tight=True, horizontal_alignment=CENTER if vertical else START, controls=[
        label(info["kicker"], color=kicker_color),
        ft.Text(info["title"], size=22 if vertical else 20, weight=W8, color=ON_INK, text_align=align),
        ft.Text(info["body"], size=13, color=ON_INK_SOFT, text_align=align)])

    def act(e):
        if info["action"] == "retry":
            keyring.connected = True
            A.toast(T("USB key “{label}” found", "Clé USB « {label} » trouvée").format(label=keyring.label))
            A.render()
        elif info["action"] == "online":
            keyring.offline, keyring.checked = False, "just now"
            A.toast(T("Gateway reachable", "Passerelle joignable"))
            A.render()
        else:
            A.go("/focus")

    def copy_id(e):
        A.toast(T("Authenticator ID copied", "ID d'authentifieur copié"))

    id_pill = ft.Container(
        ft.Row([ft.Text("ID " + keyring.uid_tail, size=12, color=ON_INK, weight=W6),
                ft.Icon(ft.Icons.CONTENT_COPY, size=14, color=ON_INK_SOFT)], spacing=7, tight=True),
        bgcolor=INK_SOFT, border_radius=999, padding=ft.Padding.symmetric(horizontal=11, vertical=6),
        tooltip=T("Copy the Authenticator ID", "Copier l'ID d'authentifieur"), on_click=copy_id)
    if keyring.offline:
        checked = ft.Row([ft.Icon(ft.Icons.WIFI_OFF, size=14, color=SIGNAL),
                          ft.Text(T("Offline", "Hors ligne"), size=12, color=SIGNAL, weight=W6)], spacing=5, tight=True)
    elif not keyring.connected:
        checked = ft.Text(T("Last seen {d}", "Vue le {d}").format(d=D(keyring.last_seen)), size=12, color=ON_INK_SOFT)
    else:
        checked = ft.Text(T("Checked {t}", "Vérifié {t}").format(t=T(keyring.checked, "il y a 2 min")), size=12,
                          color=ON_INK_SOFT)
    footer = ft.Row([id_pill, ft.Container(expand=True), checked], vertical_alignment=CENTER)
    cta = []
    if info["cta"]:
        cta = [ft.Row([btn(info["cta"], act, kind="accent", icon=info["icon"], expand=True)])]
    if vertical:
        content = ft.Column([ft.Container(the_ring, padding=ft.Padding.only(top=4, bottom=2)), texts, *cta,
                             ft.Container(height=1, bgcolor=INK_SOFT), footer],
                            spacing=14, horizontal_alignment=CENTER)
    else:
        content = ft.Column([ft.Row([the_ring, ft.Container(texts, expand=True)], spacing=16,
                                    vertical_alignment=CENTER), *cta, footer], spacing=14,
                            horizontal_alignment=STRETCH)
    return ft.Container(content, bgcolor=INK, border_radius=26, padding=22 if vertical else 18)


# ---------------------------------------------------------------- bodies of the step tiles

def id_box(A, keyring):
    return ft.Container(
        ft.Row([ft.Column([muted(T("Authenticator ID", "ID d'authentifieur"), size=11.5), mono(keyring.uid, size=12.5)],
                          spacing=1, tight=True, expand=True),
                icon_btn(ft.Icons.CONTENT_COPY, T("Copy", "Copier"),
                         lambda e: A.toast(T("Authenticator ID copied", "ID d'authentifieur copié")), color=INK)],
               spacing=6, vertical_alignment=CENTER),
        bgcolor=PAPER, border_radius=12, padding=ft.Padding.only(left=12, right=4, top=6, bottom=6))


def created_body(A, keyring, variant=None, done_route=None):
    share = ft.Container(visible=variant == "share", content=ft.Row(
        [fake_qr(keyring.uid, size=120),
         ft.Column([txt(T("Recorder owners scan this code, or paste your ID, to choose you as Key Guardian.",
                          "Les propriétaires d'enregistreurs scannent ce code, ou collent votre ID, pour vous "
                          "choisir comme Gardien de Clés."), size=13),
                    muted(T("It contains your Authenticator ID only.",
                            "Il ne contient que votre ID d'authentifieur."))], spacing=6, tight=True, expand=True)],
        spacing=14, vertical_alignment=CENTER))
    details = ft.Container(visible=variant == "details", bgcolor=PAPER, border_radius=12, padding=12, content=kv([
        (T("Location", "Emplacement"), keyring.path),
        (T("Created", "Création"), D(keyring.created) + ", 10:24 UTC"),
        (T("Keys", "Clés"), "RSA_OAEP …5b3b767dc3f2a06d\nRSA_OAEP …8b03bffbdf7ff1d8\nRSA_OAEP …0464b9af4f6bfc42"),
        (T("Gateway", "Passerelle"), GATEWAY_HOST),
        (T("App version", "Version"), "Authenticator v2.0-proto"),
    ], key_width=92))

    def toggle(panel):
        def handler(e):
            panel.visible = not panel.visible
            panel.update()
        return handler

    return ft.Column(spacing=12, horizontal_alignment=STRETCH, controls=[
        ft.Row([avatar(keyring.initials), ft.Column([ft.Text(keyring.owner, size=15, weight=W7, color=TEXT),
                                                    muted(keyring.place + " · " + T("{n} keys", "{n} clés").format(
                                                        n=keyring.keys))], spacing=1, tight=True, expand=True)],
               spacing=12),
        id_box(A, keyring),
        ft.Row([btn(T("Share", "Partager"), toggle(share), kind="secondary", icon=ft.Icons.QR_CODE_2, small=True),
                btn(T("Technical details", "Détails techniques"), toggle(details), kind="ghost-ink", small=True)],
               spacing=8, wrap=True),
        share, details])


def passphrase_body(A, keyring, variant=None, done_route="/board/passphrase/ok"):
    wrong_text = T("Wrong passphrase, please try again", "Phrase secrète incorrecte, veuillez réessayer")

    def check(e=None):
        value = (entry.value or "").strip()
        if not value or value.lower() == "wrong":  # Prototype rule: anything but "wrong" is the right passphrase
            entry.error = wrong_text
            entry.update()
            return
        keyring.verified_days = 0
        A.toast(T("Passphrase correct", "Phrase secrète correcte"))
        A.go(done_route)

    entry = field(T("Passphrase", "Phrase secrète"), password=True, on_submit=check,
                  value="lisbon in the summer" if variant == "wrong" else "")
    if variant == "wrong":
        entry.error = wrong_text
    if variant == "ok":
        return ft.Column(spacing=10, horizontal_alignment=STRETCH, controls=[
            note(T("Passphrase correct, all {n} keys can be unlocked.",
                   "Phrase secrète correcte, les {n} clés peuvent être déverrouillées.").format(n=keyring.keys), "ok"),
            muted(T("We will ask you again in 90 days. You can change the rhythm in the settings.",
                    "Nous vous le redemanderons dans 90 jours. Le rythme se règle dans les paramètres."))])
    return ft.Column(spacing=12, horizontal_alignment=STRETCH, controls=[
        txt(T("Type it from memory. It unlocks your keys on this device only; it is never sent or stored.",
              "Saisissez-la de mémoire. Elle déverrouille vos clés sur cet appareil uniquement ; elle n'est jamais "
              "envoyée ni conservée."), size=13),
        icon_text(ft.Icons.LIGHTBULB_OUTLINE, T("Hint: ", "Indice : ") + keyring.hint, color=TONES["info"][0], size=13),
        entry,
        ft.Row([btn(T("Check passphrase", "Vérifier la phrase secrète"), check, icon=ft.Icons.CHECK)])])


def backup_body(A, keyring, variant=None, done_route="/board/backup/done"):
    def save(e=None):
        keyring.backup = TODAY
        A.toast(T("Backup saved", "Sauvegarde enregistrée"))
        A.go(done_route)

    controls = [txt(T("The backup contains your keys (protected by your passphrase) and your gateway secret, which "
                      "gives access to your requests. Keep it somewhere safe, for example on a USB key stored apart.",
                      "La sauvegarde contient vos clés (protégées par votre phrase secrète) et votre secret de "
                      "passerelle, qui donne accès à vos demandes. Conservez-la en lieu sûr, par exemple sur une clé "
                      "USB rangée à part."), size=13)]
    if variant == "done":
        controls.append(note(T("Backup saved in Documents/WitnessAngel/exports", "Sauvegarde enregistrée dans "
                               "Documents/WitnessAngel/exports"), "ok"))
    if keyring.backup:
        controls.append(kv([(T("Last backup", "Dernière sauvegarde"), D(keyring.backup)),
                            (T("Archive", "Archive"), "authenticator_%s.zip" % keyring.uid[-12:])], key_width=110))
    controls.append(ft.Row([btn(T("Save a new backup…", "Enregistrer une nouvelle sauvegarde…") if keyring.backup
                                else T("Save a backup archive…", "Enregistrer une sauvegarde…"), save,
                                kind="secondary" if keyring.backup else "primary", icon=ft.Icons.SAVE_ALT)]))
    return ft.Column(controls, spacing=12, horizontal_alignment=STRETCH)


def publish_body(A, keyring, variant=None, done_route="/board/publish"):
    if keyring.published:
        return ft.Column(spacing=12, horizontal_alignment=STRETCH, controls=[
            txt(T("People can now choose you as Key Guardian with your Authenticator ID.",
                  "Les utilisateurs peuvent maintenant vous choisir comme Gardien de Clés grâce à votre ID "
                  "d'authentifieur."), size=13),
            id_box(A, keyring),
            kv([(T("Gateway", "Passerelle"), GATEWAY_HOST), (T("In sync", "Synchronisé"),
                                                             T("Yes, {n} keys", "Oui, {n} clés").format(n=keyring.keys))],
               key_width=110)])

    def publish(e=None):
        keyring.published = True
        A.toast(T("Authenticator published", "Authentifieur publié"))
        A.go(done_route)

    return ft.Column(spacing=12, horizontal_alignment=STRETCH, controls=[
        txt(T("Publishing sends your name and your public keys to the gateway, so that recorder owners can choose "
              "you as Key Guardian. Your private keys and your passphrase never leave this device.",
              "Publier envoie votre nom et vos clés publiques à la passerelle, pour que les propriétaires "
              "d'enregistreurs puissent vous choisir comme Gardien de Clés. Vos clés privées et votre phrase secrète "
              "ne quittent jamais cet appareil."), size=13),
        kv([(T("Gateway", "Passerelle"), GATEWAY_HOST),
            (T("Sent", "Envoyé"), T("{owner} · {n} public keys", "{owner} · {n} clés publiques").format(
                owner=keyring.owner, n=keyring.keys))], key_width=110),
        note(T("Publication cannot be undone or changed afterwards.",
               "La publication ne peut être ni annulée ni modifiée ensuite."), "warn"),
        ft.Row([btn(T("Publish on {host}", "Publier sur {host}").format(host=GATEWAY_HOST), publish,
                    icon=ft.Icons.PUBLIC)])])


STEP_BODIES = {"created": created_body, "passphrase": passphrase_body, "backup": backup_body, "publish": publish_body}


def step_tile(A, keyring, step, group, expanded=False, variant=None):
    step_id, state = step["id"], step["state"]
    title, status = step_texts(keyring, step_id, state)
    trailing = None
    if state == "next":
        trailing = chip(T("Next step", "À faire"), "warn")
    elif state == "due":
        trailing = chip(T("Due", "À refaire"), "warn")
    body = STEP_BODIES[step_id](A, keyring, variant if expanded else None)
    return Tile(group, glyph(state, step["index"]), title, status, trailing=trailing, body=body, expanded=expanded)


# ---------------------------------------------------------------- requests and routine checks

def requests_block(A, keyring, group, roomy=False):
    """The main duty, shown on the board itself: the waiting requests, or why there are none."""
    if not keyring.published:
        return [Tile(group, glyph("later", icon=ft.Icons.LOCK_OUTLINE),
                     T("Requests start once you are published", "Les demandes arrivent une fois publié"),
                     T("The requests of people who need your approval will appear here.",
                       "Les demandes des personnes ayant besoin de votre accord apparaîtront ici.")).control]
    pending = keyring.pending
    if pending:
        cards = [request_card(A, request, lines=2) for request in pending]
        return cards + [ft.Row([btn(T("All requests and history", "Toutes les demandes et l'historique"),
                                    lambda e: A.go("/requests"), kind="ghost", small=True)],
                               alignment=ft.MainAxisAlignment.END)]
    history = len(keyring.answered)
    status = T("You will be asked here when someone needs your approval.",
               "Vous serez sollicité ici quand quelqu'un aura besoin de votre accord.")
    if roomy:
        return [ft.Container(
            padding=ft.Padding.symmetric(horizontal=18, vertical=24), border_radius=18, bgcolor=CARD,
            border=ft.Border.all(1, LINE),
            content=ft.Column(spacing=8, tight=True, horizontal_alignment=CENTER, controls=[
                glyph("done", icon=ft.Icons.INBOX_OUTLINED, size=48),
                ft.Text(T("No pending request", "Aucune demande en attente"), size=15, weight=W7, color=TEXT),
                ft.Text(status, size=13, color=MUTED, text_align=ft.TextAlign.CENTER),
                btn(plural(history, "History: 1 answered request", "History: {n} answered requests",
                           "Historique : 1 demande traitée", "Historique : {n} demandes traitées"),
                    lambda e: A.go("/requests"), kind="ghost", small=True)]))]
    return [Tile(group, glyph("done", icon=ft.Icons.INBOX_OUTLINED),
                 T("No pending request", "Aucune demande en attente"), status,
                 on_click=lambda e: A.go("/requests")).control]


def memory_tile(A, keyring, group):
    days = keyring.verified_days
    title = T("Passphrase memory check", "Contrôle de mémoire")
    open_check = lambda e: A.go("/board/passphrase")
    if days is None:
        return Tile(group, glyph("later", icon=ft.Icons.PSYCHOLOGY_OUTLINED), title,
                    T("Starts once your passphrase is verified", "Commence une fois la phrase secrète vérifiée"))
    if days > RECHECK_DAYS:
        return Tile(group, glyph("due"), title, T("Due now: last verified {n} days ago",
                                                   "À refaire : vérifiée il y a {n} jours").format(n=days),
                    trailing=btn(T("Check", "Vérifier"), open_check, kind="secondary", small=True))
    bar = ft.Container(ft.ProgressBar(value=days / RECHECK_DAYS, color=TONES["ok"][2], bgcolor=LINE, bar_height=4,
                                      border_radius=4), padding=ft.Padding.only(top=5, right=8))
    return Tile(group, glyph("done", icon=ft.Icons.PSYCHOLOGY_OUTLINED), title,
                T("Next check in {n} days", "Prochain contrôle dans {n} jours").format(n=RECHECK_DAYS - days),
                footer=bar, on_click=open_check)


def gateway_tile(A, keyring, group):
    def retry(e):
        keyring.offline, keyring.checked = False, "just now"
        A.toast(T("Gateway reachable", "Passerelle joignable"))
        A.render()

    if keyring.offline:
        return Tile(group, glyph("bad", icon=ft.Icons.WIFI_OFF), T("Gateway unreachable", "Passerelle injoignable"),
                    T("Showing what we knew {t}", "Affichage de l'état connu {t}").format(t=keyring.checked),
                    trailing=btn(T("Retry", "Réessayer"), retry, kind="secondary", small=True))
    return Tile(group, glyph("done", icon=ft.Icons.PUBLIC), T("Gateway connection", "Connexion à la passerelle"),
                T("Online · checked {t}", "En ligne · vérifié {t}").format(t=T(keyring.checked, "il y a 2 min")),
                trailing=icon_btn(ft.Icons.REFRESH, T("Refresh", "Actualiser"),
                                  lambda e: A.toast(T("Status checked", "Statut vérifié"))))


def unreachable_block(A, keyring, group):
    """A keyring whose USB key is away: its lane is greyed, the other lanes stay usable."""
    def retry(e):
        keyring.connected = True
        A.toast(T("USB key “{label}” found", "Clé USB « {label} » trouvée").format(label=keyring.label))
        A.render()

    return [
        Tile(group, glyph("next", icon=ft.Icons.USB),
             T("Plug the key in, then retry", "Branchez la clé, puis réessayez"),
             T("We look for the volume “{label}” and for this authenticator's ID.",
               "Nous cherchons le volume « {label} » et l'ID de cet authentifieur.").format(label=keyring.label),
             trailing=btn(T("Retry", "Réessayer"), retry, kind="secondary", small=True)).control,
        Tile(group, glyph("later", icon=ft.Icons.SWAP_HORIZ),
             T("Use another keyring", "Utiliser un autre trousseau"),
             T("Your other keyrings stay usable: pick one in the row above.",
               "Vos autres trousseaux restent utilisables : choisissez-en un ci-dessus.")).control,
        Tile(group, glyph("later", icon=ft.Icons.RESTORE), T("Lost this key?", "Clé perdue ?"),
             T("Restore its backup of {d} onto a new keyring.",
               "Restaurez sa sauvegarde du {d} sur un nouveau trousseau.").format(d=D(keyring.backup)),
             on_click=lambda e: A.go("/wizard/restore")).control,
        note(T("Last known state, on {d}: {n}/4 ready, published, no pending request.",
               "Dernier état connu, le {d} : prêt à {n}/4, publié, aucune demande en attente.").format(
            d=D(keyring.last_seen), n=score(keyring)), "mute"),
    ]


def section_head(title, aside=None):
    controls = [label(title)]
    if aside:
        controls += [ft.Container(expand=True), muted(aside, size=12)]
    return ft.Container(ft.Row(controls, vertical_alignment=CENTER), padding=ft.Padding.only(left=4, right=4, top=6))


# ---------------------------------------------------------------- the board

def board_screen(A, path):
    keyring = A.S.current
    open_tile = path[0] if path else None
    variant = path[1] if len(path) > 1 else None
    done = score(keyring)
    group = TileGroup()
    step_tiles = [step_tile(A, keyring, step, group, expanded=open_tile == step["id"], variant=variant)
                  for step in steps(keyring)]
    ready_aside = T("{n} of 4 done", "{n} sur 4").format(n=done)
    refresh = icon_btn(ft.Icons.REFRESH, T("Refresh", "Actualiser"),
                       lambda e: A.toast(T("Status checked", "Statut vérifié")), color=TEXT)

    groups = [group]

    def wire_reveal(controls, wrappers=None):
        """An opened tile slides into view together with the row above it, so that its action is never
        below the fold. `controls` is the column holding the tiles; `wrappers` are what the page really holds."""
        anchors = {}
        for index, (control, wrapper) in enumerate(zip(controls, wrappers or controls)):
            wrapper.key = ft.ScrollKey("row%d" % index)
            anchors[id(control)] = "row%d" % max(index - 1, 0)

        def reveal(tile):
            if id(tile.control) in anchors:
                A.reveal(anchors[id(tile.control)])

        for one in groups:
            one.on_open = reveal
        for tile in step_tiles:
            if tile.expanded:
                A.reveal_key = anchors.get(id(tile.control))

    if A.narrow:
        head = ft.Row([logo(34), ft.Text(T("Readiness board", "Tableau de préparation"), size=19, weight=W8,
                                         color=TEXT, expand=True), refresh], spacing=10, vertical_alignment=CENTER)
        sections = [pad(A, head), lanes_strip(A), pad(A, hero_card(A, keyring))]
        if not keyring.connected:
            sections += [pad(A, section_head(T("What you can do", "Ce que vous pouvez faire"))),
                         *[pad(A, c) for c in unreachable_block(A, keyring, group)]]
            return shell(A, "board", page_body(A, sections, spacing=12))
        get_ready = [section_head(T("Get ready", "Se préparer"), ready_aside)]
        if done == 4 and open_tile not in ("created", "passphrase", "backup", "publish"):
            # Once ready, the checklist folds into one line; it opens again on demand
            marks = ft.Row([ft.Row([ft.Icon(ft.Icons.CHECK_CIRCLE, size=15, color=TONES["ok"][2]),
                                    ft.Text(text, size=12, color=MUTED)], spacing=3, tight=True)
                            for text in (T("Created", "Créé"), T("Remembered", "Mémorisée"),
                                         T("Backed up", "Sauvegardé"), T("Published", "Publié"))],
                           spacing=10, wrap=True, run_spacing=2)
            outer = TileGroup()
            groups.append(outer)
            get_ready = [Tile(outer, glyph("done", icon=ft.Icons.TASK_ALT),
                              T("Get ready: 4 of 4 done", "Se préparer : 4 sur 4"), marks,
                              body=ft.Column([t.control for t in step_tiles], spacing=8,
                                             horizontal_alignment=STRETCH)).control]
        else:
            get_ready += [t.control for t in step_tiles]
        requests = [section_head(T("Requests", "Demandes")), *requests_block(A, keyring, group)]
        routine = [section_head(T("Routine checks", "Contrôles de routine")),
                   memory_tile(A, keyring, group).control, gateway_tile(A, keyring, group).control]
        if keyring.pending:
            ordered = requests + get_ready + routine
        elif done < 4 or open_tile:
            ordered = get_ready + requests + routine
        else:
            ordered = requests + routine + get_ready
        wrapped = [pad(A, c) for c in ordered]
        wire_reveal(ordered, wrapped)
        sections += wrapped
        return shell(A, "board", page_body(A, sections, spacing=10))

    title = T("Readiness board", "Tableau de préparation")
    tagline = T("What it takes to be a dependable Key Guardian, keyring by keyring.",
                "Ce qu'il faut pour être un Gardien de Clés fiable, trousseau par trousseau.")
    if A.wide:  # One line: the height saved lets an opened step fit a 800 px high window without scrolling
        head = ft.Row(spacing=8, vertical_alignment=CENTER, controls=[
            h1(title, size=26),
            ft.Container(muted(tagline, size=13, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS), expand=True,
                         padding=ft.Padding.only(left=8, top=9)),
            refresh])
    else:
        head = page_head(A, title, tagline, actions=[refresh])
    gap = 14 if A.wide else 18
    hero = hero_card(A, keyring, vertical=True)
    if not keyring.connected:
        columns = ft.Row(spacing=22, vertical_alignment=START, controls=[
            ft.Column([hero], width=340, horizontal_alignment=STRETCH),
            ft.Column([section_head(T("What you can do", "Ce que vous pouvez faire")),
                       *unreachable_block(A, keyring, group)], spacing=10,
                      expand=True, horizontal_alignment=STRETCH),
            ft.Container(expand=True) if A.wide else ft.Container(width=0)])
        return shell(A, "board", page_body(A, [head, lanes_strip(A), columns], spacing=gap, bottom=16))
    routine = [section_head(T("Routine checks", "Contrôles de routine")),
               memory_tile(A, keyring, group).control, gateway_tile(A, keyring, group).control]
    get_ready = [section_head(T("Get ready", "Se préparer"), ready_aside), *[t.control for t in step_tiles]]
    pending = len(keyring.pending)
    requests = [section_head(T("Requests", "Demandes"),
                             plural(pending, "1 waiting for you", "{n} waiting for you", "1 en attente",
                                    "{n} en attente") if pending else None),
                *requests_block(A, keyring, group, roomy=True)]
    if A.wide:
        wire_reveal(get_ready)
        columns = ft.Row(spacing=22, vertical_alignment=START, controls=[
            ft.Column([hero], width=340, spacing=8, horizontal_alignment=STRETCH),
            ft.Column(get_ready, spacing=8, expand=True, horizontal_alignment=STRETCH),
            ft.Column([*requests, *routine], spacing=8, expand=True, horizontal_alignment=STRETCH)])
    else:  # Tablet: two columns
        second = requests + get_ready if pending else get_ready + requests
        wire_reveal(second)
        columns = ft.Row(spacing=20, vertical_alignment=START, controls=[
            ft.Column([hero, *routine], width=320, spacing=10, horizontal_alignment=STRETCH),
            ft.Column(second, spacing=10, expand=True, horizontal_alignment=STRETCH)])
    return shell(A, "board", page_body(A, [head, lanes_strip(A), columns], spacing=gap, bottom=16))
