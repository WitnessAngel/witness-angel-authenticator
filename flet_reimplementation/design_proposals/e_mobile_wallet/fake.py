"""Fake, in-memory data of the "Wallet pass" prototype, and its EN -> FR catalogue.

Nothing here touches the disk, the network or wacryptolib. A `Session` is created per browser tab and dies with it.
"""
import copy
import re

GATEWAY_URL = "https://api.witnessangel.com/gateway/jsonrpc/"
GATEWAY_HOST = "api.witnessangel.com"

# ------------------------------------------------------------------ i18n

_LANG = {"code": "en"}


def set_lang(code):
    _LANG["code"] = code if code in ("en", "fr") else "en"


def lang():
    return _LANG["code"]


_MONTHS_FR = {"Jan": "janv.", "Feb": "févr.", "Mar": "mars", "Apr": "avr.", "May": "mai", "Jun": "juin",
              "Jul": "juil.", "Aug": "août", "Sep": "sept.", "Oct": "oct.", "Nov": "nov.", "Dec": "déc."}
_DATE = re.compile(r"\b(\d{1,2}) (%s) (\d{4})\b" % "|".join(_MONTHS_FR))


def t(en, **params):
    """English text is the key; French comes from FR (missing entries fall back to English, with French dates)."""
    if _LANG["code"] == "fr":
        text = FR.get(en) or _DATE.sub(lambda m: "%s %s %s" % (m.group(1), _MONTHS_FR[m.group(2)], m.group(3)), en)
    else:
        text = en
    return text.format(**params) if params else text


def plural(n, one, many):
    return t(one if n == 1 else many, n=n)


def n_recordings(n):
    return plural(n, "1 recording", "{n} recordings")


def n_requests(n):
    return plural(n, "1 request", "{n} requests")


FR = {
    # wallet
    "Wallet": "Portefeuille",
    "Key Guardian cards": "Cartes de Gardien de Clés",
    "WAITING FOR YOUR DECISION": "EN ATTENTE DE VOTRE DÉCISION",
    "NEEDS YOU": "À FAIRE",
    "MY CARDS": "MES CARTES",
    "See all": "Tout voir",
    "Review": "Examiner",
    "A claimant asks to decrypt 1 recording": "Un demandeur veut déchiffrer 1 enregistrement",
    "A claimant asks to decrypt {n} recordings": "Un demandeur veut déchiffrer {n} enregistrements",
    "1 recording": "1 enregistrement",
    "{n} recordings": "{n} enregistrements",
    "1 request": "1 demande",
    "{n} requests": "{n} demandes",
    "for": "pour",
    "Nothing is waiting for you": "Rien n'attend votre décision",
    "You will be asked here when someone needs your approval to decrypt recordings.":
        "Vous serez sollicité ici quand quelqu'un aura besoin de votre accord pour déchiffrer des enregistrements.",
    "Checked just now": "Vérifié à l'instant",
    "Checked {time}": "Vérifié {time}",
    "Refresh": "Actualiser",
    "Add a card": "Ajouter une carte",
    "Settings": "Paramètres",
    "Help": "Aide",
    "How Key Guardian cards work": "Comment fonctionnent les cartes de Gardien",
    "This card is not published yet": "Cette carte n'est pas encore publiée",
    "Nobody can choose you as Key Guardian until you publish it.":
        "Personne ne peut vous choisir comme Gardien de Clés tant qu'elle n'est pas publiée.",
    "Publish": "Publier",
    "Can't reach the gateway": "Passerelle injoignable",
    "Showing what was known {time}.": "Affichage de l'état connu {time}.",
    "Retry": "Réessayer",
    "Your USB key is not connected": "Votre clé USB n'est pas branchée",
    "Plug in “{label}” with an OTG adapter, then retry. Your keys never left the key.":
        "Branchez « {label} » avec un adaptateur OTG, puis réessayez. Vos clés n'ont jamais quitté la clé USB.",
    "Use another card": "Utiliser une autre carte",
    # card face
    "On this phone": "Sur ce téléphone",
    "USB key": "Clé USB",
    "Folder": "Dossier",
    "Published": "Publiée",
    "Not published": "Non publiée",
    "Offline": "Hors ligne",
    "Checking…": "Vérification…",
    "Not connected": "Non branchée",
    "Being created": "En création",
    "GUARDIAN ID": "ID DE GARDIEN",
    "PASSPHRASE CHECKED": "PHRASE VÉRIFIÉE",
    "PASSPHRASE": "PHRASE SECRÈTE",
    "KEYS": "CLÉS",
    "LAST SEEN": "DERNIÈRE CONNEXION",
    "Your name": "Votre nom",
    "never": "jamais",
    "today": "aujourd'hui",
    "12 days ago": "il y a 12 jours",
    "3 months ago": "il y a 3 mois",
    "3 days ago": "il y a 3 jours",
    "2 hours ago": "il y a 2 heures",
    "yesterday": "hier",
    "just now": "à l'instant",
    "set": "définie",
    "not set": "à définir",
    # card back
    "Hint": "Indice",
    "AUTHENTICATOR ID": "ID D'AUTHENTIFIEUR",
    "GATEWAY": "PASSERELLE",
    "CREATED": "CRÉÉE LE",
    "3 KEYS": "3 CLÉS",
    "Published, in sync": "Publiée, synchronisée",
    "Not published yet": "Pas encore publiée",
    "Unknown, offline": "Inconnu, hors ligne",
    "Last known: published": "Dernier état connu : publiée",
    # card screen
    "Flip card": "Retourner la carte",
    "Front side": "Recto",
    "{n} requests are waiting for this card": "{n} demandes attendent cette carte",
    "1 request is waiting for this card": "1 demande attend cette carte",
    "All good, nothing to do": "Tout va bien, rien à faire",
    "Requests will show up here when someone needs your approval.":
        "Les demandes apparaîtront ici quand quelqu'un aura besoin de votre accord.",
    "Not backed up yet": "Pas encore sauvegardée",
    "If this card is lost, the recordings that rely on you may never be decrypted.":
        "Si cette carte est perdue, les enregistrements qui comptent sur vous pourraient ne jamais être déchiffrés.",
    "Back up": "Sauvegarder",
    "Show my Guardian ID": "Présenter mon ID de Gardien",
    "QR code, copy, share": "QR code, copie, partage",
    "Check my passphrase": "Vérifier ma phrase secrète",
    "Back up this card": "Sauvegarder cette carte",
    "Technical side": "Côté technique",
    "Keys, gateway, storage": "Clés, passerelle, stockage",
    "Destroy this card…": "Détruire cette carte…",
    "Publish this card": "Publier cette carte",
    "So that people can choose you": "Pour qu'on puisse vous choisir",
    "Last: {date}": "Dernière : {date}",
    "Never": "Jamais",
    "Last check: {time}": "Dernière vérif. : {time}",
    "Last seen {time}. 1 request was waiting then.": "Dernière connexion {time}. 1 demande était alors en attente.",
    "Last seen {time}.": "Dernière connexion {time}.",
    "KEY PAIRS": "PAIRES DE CLÉS",
    "private key present": "clé privée présente",
    "STORAGE": "STOCKAGE",
    "App private storage": "Espace privé de l'application",
    "Copy": "Copier",
    "Authenticator ID copied": "ID d'authentifieur copié",
    "Checked {time}, keys in sync": "Vérifiée {time}, clés synchronisées",
    "App version": "Version de l'application",
    "Created on": "Créée le",
    # requests
    "Requests": "Demandes",
    "Waiting": "En attente",
    "Answered": "Traitées",
    "No pending request": "Aucune demande en attente",
    "No request handled yet.": "Aucune demande traitée pour l'instant.",
    "APPROVED": "APPROUVÉE",
    "REJECTED": "REJETÉE",
    "REQUEST TO DECRYPT": "DEMANDE DE DÉCHIFFREMENT",
    "FROM": "DE",
    "RECEIVED": "REÇUE",
    "Requester": "Demandeur",
    "ADDRESSED TO": "ADRESSÉE À",
    "ASKS FOR": "DEMANDE",
    "1 of your keys": "1 de vos clés",
    "{n} of your keys": "{n} de vos clés",
    "RECORDINGS": "ENREGISTREMENTS",
    "1 key": "1 clé",
    "{n} keys": "{n} clés",
    "Technical details": "Détails techniques",
    "Request ID": "ID de la demande",
    "Requester ID": "ID du demandeur",
    "Requester's response key": "Clé de réponse du demandeur",
    "Reject": "Rejeter",
    "Continue": "Continuer",
    "Review": "Examiner",
    "Unlock": "Déverrouiller",
    "Confirm": "Confirmer",
    "If you approve, the requester can decrypt these recordings with your keys.":
        "Si vous approuvez, le demandeur pourra déchiffrer ces enregistrements avec vos clés.",
    "Unlock your keys": "Déverrouillez vos clés",
    "Your passphrase unlocks your keys on this phone only; it is never sent.":
        "Votre phrase secrète déverrouille vos clés sur ce téléphone uniquement ; elle n'est jamais envoyée.",
    "Passphrase": "Phrase secrète",
    "Wrong passphrase, please try again": "Phrase secrète incorrecte, veuillez réessayer",
    "Unlock keys": "Déverrouiller les clés",
    "Keys unlocked.": "Clés déverrouillées.",
    "Nothing has left this phone yet.": "Rien n'a encore quitté ce téléphone.",
    "Approve and send?": "Approuver et envoyer ?",
    "YOU ARE ABOUT TO GIVE": "VOUS ALLEZ DONNER À",
    "ACCESS TO": "L'ACCÈS À",
    "WITH": "AVEC",
    "This cannot be undone.": "Cette action est irréversible.",
    "Approve request": "Approuver la demande",
    "Cancel, send nothing": "Annuler, ne rien envoyer",
    "Request approved": "Demande approuvée",
    "The requester has been given your keys for these recordings. Your passphrase stayed on this phone.":
        "Le demandeur a reçu vos clés pour ces enregistrements. Votre phrase secrète est restée sur ce téléphone.",
    "Back to wallet": "Retour au portefeuille",
    "Next request": "Demande suivante",
    "Reject this request?": "Rejeter cette demande ?",
    "The requester will not be able to decrypt these recordings with your keys. This cannot be undone.":
        "Le demandeur ne pourra pas déchiffrer ces enregistrements avec vos clés. Cette action est irréversible.",
    "No passphrase is needed to reject.": "Aucune phrase secrète n'est nécessaire pour rejeter.",
    "Reject request": "Rejeter la demande",
    "Keep it waiting": "La laisser en attente",
    "Request rejected": "Demande rejetée",
    "The requester has been told that you refused. Nothing was decrypted.":
        "Le demandeur a été informé de votre refus. Rien n'a été déchiffré.",
    "Step {n} of {total}": "Étape {n} sur {total}",
    "Answered on {date}": "Traitée le {date}",
    # welcome / wizard
    "Become a Key Guardian": "Devenez Gardien de Clés",
    "As a Key Guardian, you help protect recordings: nobody can decrypt them without your approval.":
        "En tant que Gardien de Clés, vous aidez à protéger des enregistrements : personne ne peut les déchiffrer "
        "sans votre accord.",
    "Your keys live on a card in this wallet, locked by your passphrase.":
        "Vos clés vivent sur une carte de ce portefeuille, verrouillée par votre phrase secrète.",
    "Your first Guardian card": "Votre première carte de Gardien",
    "Tap to create it": "Touchez pour la créer",
    "Create my first card": "Créer ma première carte",
    "Restore from a backup": "Restaurer depuis une sauvegarde",
    "I already have one, on a USB key or in a folder": "J'en ai déjà une, sur une clé USB ou dans un dossier",
    "Where should this card live?": "Où cette carte doit-elle vivre ?",
    "You can keep other cards elsewhere later.": "Vous pourrez garder d'autres cartes ailleurs plus tard.",
    "Stored in the app's private storage": "Stockée dans l'espace privé de l'application",
    "Recommended": "Recommandé",
    "Plugged in with an OTG adapter. Unplug it and your keys leave with it.":
        "Branchée par adaptateur OTG. Débranchez-la et vos clés partent avec elle.",
    "Another folder…": "Autre dossier…",
    "Pick one with the system file picker": "Choisissez-le avec le sélecteur de fichiers du système",
    "Whose card is it?": "À qui est cette carte ?",
    "Shown to the people who choose you as Key Guardian.":
        "Affiché aux personnes qui vous choisissent comme Gardien de Clés.",
    "Please enter your name": "Veuillez saisir votre nom",
    "Choose a passphrase": "Choisissez une phrase secrète",
    "It locks the keys of this card. A good passphrase is 4 or more unrelated words.":
        "Elle verrouille les clés de cette carte. Une bonne phrase secrète est composée d'au moins 4 mots sans "
        "rapport entre eux.",
    "Confirm passphrase": "Confirmez la phrase secrète",
    "{n} / 20 characters minimum": "{n} / 20 caractères minimum",
    "20 characters minimum, {n} so far": "20 caractères minimum, {n} pour l'instant",
    "The passphrases do not match": "Les phrases secrètes ne correspondent pas",
    "Suggest a passphrase": "Suggérer une phrase secrète",
    "Enter the same passphrase twice to continue": "Saisissez deux fois la même phrase secrète pour continuer",
    "Add a public hint": "Ajoutez un indice public",
    "A reminder shown whenever your passphrase is asked. Never write the passphrase itself.":
        "Un aide-mémoire affiché chaque fois que votre phrase secrète est demandée. N'y écrivez jamais la phrase "
        "elle-même.",
    "Passphrase hint": "Indice de phrase secrète",
    "It is written on the back of your card:": "Il est inscrit au dos de votre carte :",
    "Please enter a passphrase hint": "Veuillez saisir un indice de phrase secrète",
    "The hint must not contain the passphrase": "L'indice ne doit pas contenir la phrase secrète",
    "One promise before we print it": "Une promesse avant de l'imprimer",
    "If you forget your passphrase, nobody can recover it, and the recordings that rely on you may never be "
    "decrypted.":
        "Si vous oubliez votre phrase secrète, personne ne pourra la récupérer, et les enregistrements qui comptent "
        "sur vous ne pourront peut-être jamais être déchiffrés.",
    "I have stored my passphrase somewhere safe": "J'ai conservé ma phrase secrète en lieu sûr",
    "Create my card": "Créer ma carte",
    "Tick the box to continue": "Cochez la case pour continuer",
    "NAME": "NOM",
    "LIVES": "EMPLACEMENT",
    "HINT": "INDICE",
    "Printing your card…": "Impression de votre carte…",
    "Preparing…": "Préparation…",
    "Generating key {n} of 3": "Génération de la clé {n} sur 3",
    "This can take a few minutes on a phone. Keep the app open.":
        "Cela peut prendre quelques minutes sur un téléphone. Gardez l'application ouverte.",
    "Your card is ready": "Votre carte est prête",
    "Its colour comes from its ID: it will look the same on every device.":
        "Sa couleur vient de son ID : elle sera la même sur tous les appareils.",
    "Publish it": "La publier",
    "So that people can choose you as Key Guardian": "Pour que d'autres puissent vous choisir comme Gardien de Clés",
    "Make a backup": "Faire une sauvegarde",
    "A ZIP archive to keep somewhere safe": "Une archive ZIP à conserver en lieu sûr",
    "Later": "Plus tard",
    "Back": "Retour",
    "Close": "Fermer",
    # add / restore
    "Create a new card": "Créer une nouvelle carte",
    "Generate your keys, protected by a passphrase": "Générez vos clés, protégées par une phrase secrète",
    "Use a ZIP archive exported earlier": "Utilisez une archive ZIP exportée auparavant",
    "FOUND NEARBY": "TROUVÉES À PROXIMITÉ",
    "Add to wallet": "Ajouter au portefeuille",
    "Add": "Ajouter",
    "Empty": "Vide",
    "Create or restore a card here": "Créer ou restaurer une carte ici",
    "Choose another folder…": "Choisir un autre dossier…",
    "Rescan": "Relancer la recherche",
    "Choose a backup": "Choisissez une sauvegarde",
    "A ZIP archive exported earlier by this app.": "Une archive ZIP exportée auparavant par cette application.",
    "Browse files…": "Parcourir les fichiers…",
    "IN YOUR DOWNLOADS": "DANS VOS TÉLÉCHARGEMENTS",
    "Where to restore it": "Où la restaurer",
    "Only empty places can receive a restored card.": "Seuls les emplacements vides peuvent recevoir une carte restaurée.",
    "Already holds a card": "Contient déjà une carte",
    "Restore card": "Restaurer la carte",
    "Backup restored": "Sauvegarde restaurée",
    "Your card is back in the wallet. Check that you still know its passphrase.":
        "Votre carte est de retour dans le portefeuille. Vérifiez que vous connaissez toujours sa phrase secrète.",
    # sub-flows
    "Check your passphrase": "Vérifiez votre phrase secrète",
    "Nothing is sent: the app only tries to unlock the keys of this card.":
        "Rien n'est envoyé : l'application essaie seulement de déverrouiller les clés de cette carte.",
    "Check": "Vérifier",
    "Passphrase correct": "Phrase secrète correcte",
    "All 3 keys can be unlocked.": "Les 3 clés peuvent être déverrouillées.",
    "Done": "Terminé",
    "Publish this card?": "Publier cette carte ?",
    "Your name, your Guardian ID and your 3 public keys will be sent to the gateway:":
        "Votre nom, votre ID de Gardien et vos 3 clés publiques seront envoyés à la passerelle :",
    "People will then be able to choose you as Key Guardian. A publication cannot be changed or withdrawn.":
        "D'autres pourront alors vous choisir comme Gardien de Clés. Une publication ne peut être ni modifiée ni "
        "retirée.",
    "Your private keys and your passphrase never leave this card.":
        "Vos clés privées et votre phrase secrète ne quittent jamais cette carte.",
    "Not now": "Pas maintenant",
    "Card published": "Carte publiée",
    "Back up this card?": "Sauvegarder cette carte ?",
    "The backup contains your keys (protected by your passphrase) and your gateway secret, which gives access to "
    "your requests. Keep it somewhere safe, for example on a USB key stored apart.":
        "La sauvegarde contient vos clés (protégées par votre phrase secrète) et votre secret de passerelle, qui "
        "donne accès à vos demandes. Conservez-la en lieu sûr, par exemple sur une clé USB rangée à part.",
    "Save backup…": "Enregistrer la sauvegarde…",
    "Backup saved": "Sauvegarde enregistrée",
    "Opens the system's save and share sheet.": "Ouvre le panneau d'enregistrement et de partage du système.",
    "Present to a scanner": "Présentez à un lecteur",
    "Give this ID to the people who want you as their Key Guardian.":
        "Donnez cet ID aux personnes qui vous veulent comme Gardien de Clés.",
    "Copy ID": "Copier l'ID",
    "Share…": "Partager…",
    "Brightness is raised while this pass is shown.": "La luminosité est augmentée pendant l'affichage.",
    "Share sheet opened (simulated)": "Panneau de partage ouvert (simulé)",
    # danger
    "Danger zone": "Zone de danger",
    "Destroy this card?": "Détruire cette carte ?",
    "Its keys will be erased from this phone. Without a backup, the recordings that rely on you can never be "
    "decrypted.":
        "Ses clés seront effacées de ce téléphone. Sans sauvegarde, les enregistrements qui comptent sur vous ne "
        "pourront jamais être déchiffrés.",
    "This card is published: people who chose you as Key Guardian will no longer get your approval.":
        "Cette carte est publiée : les personnes qui vous ont choisi comme Gardien de Clés n'obtiendront plus votre "
        "accord.",
    "Back up first": "Sauvegarder d'abord",
    "Type {owner} to confirm": "Tapez {owner} pour confirmer",
    "Destroy": "Détruire",
    "Keep my card": "Garder ma carte",
    "Type the name exactly to enable the button": "Tapez le nom exact pour activer le bouton",
    "Card destroyed": "Carte détruite",
    "Last backup: {date}": "Dernière sauvegarde : {date}",
    # settings / help
    "LANGUAGE": "LANGUE",
    "Gateway URL": "URL de la passerelle",
    "Test connection": "Tester la connexion",
    "Gateway reachable": "Passerelle joignable",
    "Check status automatically": "Vérifier le statut automatiquement",
    "Looks for new requests when you open the wallet": "Cherche les nouvelles demandes à l'ouverture du portefeuille",
    "WALLET": "PORTEFEUILLE",
    "Remember unplugged cards": "Mémoriser les cartes débranchées",
    "Keeps a greyed card for a USB key that is not connected. Only its name and ID are remembered, never a secret.":
        "Garde une carte grisée pour une clé USB non branchée. Seuls son nom et son ID sont mémorisés, jamais un "
        "secret.",
    "ABOUT": "À PROPOS",
    "Licence": "Licence",
    "Website": "Site web",
    "What is a Guardian card?": "Qu'est-ce qu'une carte de Gardien ?",
    "It is your authenticator: a set of keys kept on your phone or on a USB key and locked by your passphrase. "
    "Recorders encrypt their recordings so that they can only be opened with the approval of their Key Guardians.":
        "C'est votre authentifieur : un jeu de clés conservé sur votre téléphone ou sur une clé USB, verrouillé par "
        "votre phrase secrète. Les enregistreurs chiffrent leurs enregistrements pour qu'ils ne puissent être ouverts "
        "qu'avec l'accord de leurs Gardiens de Clés.",
    "What happens when I approve a request?": "Que se passe-t-il quand j'approuve une demande ?",
    "Your passphrase unlocks your keys on this phone. The app decrypts the small keys of the requested recordings "
    "and re-encrypts them for the requester. Your passphrase and private keys are never sent.":
        "Votre phrase secrète déverrouille vos clés sur ce téléphone. L'application déchiffre les petites clés des "
        "enregistrements demandés et les rechiffre pour le demandeur. Votre phrase secrète et vos clés privées ne "
        "sont jamais envoyées.",
    "Why publish a card?": "Pourquoi publier une carte ?",
    "Publishing sends your name, your Guardian ID and your public keys to the gateway, so that people can choose "
    "you as Key Guardian. Until then, nobody can send you a request.":
        "La publication envoie votre nom, votre ID de Gardien et vos clés publiques à la passerelle, pour que "
        "d'autres puissent vous choisir comme Gardien de Clés. D'ici là, personne ne peut vous envoyer de demande.",
    "What if I lose my phone or my USB key?": "Et si je perds mon téléphone ou ma clé USB ?",
    "Restore your card from a backup (a ZIP archive) on another device, with the same passphrase. Without a backup, "
    "the recordings that rely on you may never be decrypted.":
        "Restaurez votre carte depuis une sauvegarde (une archive ZIP) sur un autre appareil, avec la même phrase "
        "secrète. Sans sauvegarde, les enregistrements qui comptent sur vous pourraient ne jamais être déchiffrés.",
    "What does a greyed card mean?": "Que signifie une carte grisée ?",
    "The USB key that holds it is not plugged in. The wallet only remembers its name and ID: plug the key in to use "
    "the card again.":
        "La clé USB qui la contient n'est pas branchée. Le portefeuille ne retient que son nom et son ID : branchez "
        "la clé pour utiliser à nouveau la carte.",
    "(simulated)": "(simulé)",
    "System file picker (simulated)": "Sélecteur de fichiers du système (simulé)",
    "System folder picker (simulated)": "Sélecteur de dossiers du système (simulé)",
    "Hint: {hint}": "Indice : {hint}",
    # demo content written by people (requests, hints): translated so that French screenshots read naturally
    "Judicial request n° 42: burglary of 24 October, 12 rue des Lilas":
        "Réquisition judiciaire n° 42 : cambriolage du 24 octobre, 12 rue des Lilas",
    "Insurance claim 2026-118: water damage in the lobby, 2 November":
        "Sinistre 2026-118 : dégât des eaux dans le hall, 2 novembre",
    "Dispute over parking space 14, footage of 30 November": "Litige sur la place de parking 14, images du 30 novembre",
    "Break-in at the bike shed, night of 12 September": "Effraction du local à vélos, nuit du 12 septembre",
    "Test request, please ignore": "Demande de test, merci d'ignorer",
    "The lighthouse trip, four words": "Le voyage au phare, quatre mots",
    "Our street in 1998, plus the cat": "Notre rue en 1998, plus le chat",
    "Grandma's recipe book": "Le cahier de recettes de mamie",
    "GLOSSARY": "GLOSSAIRE",
    "Card": "Carte",
    "An authenticator: your keys and their public identity.": "Un authentifieur : vos clés et leur identité publique.",
    "Key Guardian": "Gardien de Clés",
    "The person who holds a card and answers requests.": "La personne qui détient une carte et répond aux demandes.",
    "Gateway": "Passerelle",
    "The online registry that relays publications and requests.":
        "Le registre en ligne qui relaie les publications et les demandes.",
    "Request": "Demande",
    "Someone asking for your approval to decrypt recordings.":
        "Quelqu'un qui demande votre accord pour déchiffrer des enregistrements.",
}

# ------------------------------------------------------------------ cards and requests

PHONE = {
    "id": "phone", "owner": "Alice Martin", "kind": "phone", "place": "On this phone", "device": "",
    "uid": "0f3a6c1e-9d2b-4e7a-8c41-ebaf11a92f8e", "theme": "blue", "connected": True,
    "published": True, "pending": 2, "checked": "12 days ago", "keys": 3, "backup": "19 Nov 2026",
    "created": "14 Mar 2025", "hint": "The lighthouse trip, four words", "last_seen": "",
    "path": "/data/user/0/org.witnessangel.authenticator/files/authenticator.keystore",
    "keychains": ["0f3a6c1e-a04b-4c1f-b6d2-7c9e5a10d3f1", "0f3a6c1e-a17e-49d8-93aa-02b4e8c6715c",
                  "0f3a6c1e-a2c0-4b63-8f5e-d19a3b7c2e48"],
}
USB_A = {
    "id": "usb-a", "owner": "Résidence Les Tilleuls", "kind": "usb", "place": "USB key", "device": "KINGSTON",
    "uid": "0f8d21b7-4c3e-4a90-b1f6-5d02c7e9a6b3", "theme": "teal", "connected": True,
    "published": True, "pending": 1, "checked": "3 months ago", "keys": 3, "backup": "",
    "created": "2 Sep 2025", "hint": "Our street in 1998, plus the cat", "last_seen": "",
    "path": "/storage/3A1F-0C2B/authenticator.keystore",
    "keychains": ["0f8d21b7-b10c-4e2a-a7d3-9f1c6b5e0842", "0f8d21b7-b2f4-4d17-8c69-e3a05d7b1c96",
                  "0f8d21b7-b3a8-47f0-9e21-6c4d8a2f5b07"],
}
USB_B = {
    "id": "usb-b", "owner": "Hélène Martin", "kind": "usb", "place": "USB key", "device": "SANDISK",
    "uid": "0e71f4a9-8b25-43dc-a6e0-c93f1d7b5a24", "theme": "plum", "connected": False,
    "published": True, "pending": 0, "checked": "3 months ago", "keys": 3, "backup": "4 Jun 2026",
    "created": "21 Jan 2025", "hint": "Grandma's recipe book", "last_seen": "3 days ago",
    "path": "", "keychains": [],
}

REQUESTS = [
    {"id": "1", "card": "phone", "description": "Judicial request n° 42: burglary of 24 October, 12 rue des Lilas",
     "received": "2 hours ago", "received_abs": "10 Dec 2026, 09:14", "requester": "a7f2", "status": "PENDING",
     "uid": "0fb2c6d1-73a4-4e58-9c0b-1d6e8f2a7b35", "requester_uid": "0e9a4410-5cd7-4b1e-8f36-2b7c9d01a7f2",
     "response_key": "RSA_OAEP …6f0c41d2e9b8",
     "recordings": [("20261024_183000_lobby.mp4", "c2d81f", 1), ("20261024_190000_lobby.mp4", "c2d97a", 1),
                    ("20261024_193000_stairs.mp4", "c2dbe0", 1)]},
    {"id": "2", "card": "phone", "description": "Insurance claim 2026-118: water damage in the lobby, 2 November",
     "received": "yesterday", "received_abs": "9 Dec 2026, 17:40", "requester": "51c9", "status": "PENDING",
     "uid": "0fb1e07a-2f6b-47c3-a1d9-8e4c5b3f9d60", "requester_uid": "0ea3b7f2-91d4-4c6a-b5e8-7f0d2c4a51c9",
     "response_key": "RSA_OAEP …a41b77c0d3e5",
     "recordings": [("20261102_061500_lobby.mp4", "c41a09", 1)]},
    {"id": "3", "card": "usb-a", "description": "Dispute over parking space 14, footage of 30 November",
     "received": "3 days ago", "received_abs": "7 Dec 2026, 11:02", "requester": "d03e", "status": "PENDING",
     "uid": "0fb0a93c-6e1d-4f82-b7c4-3a9d0e5f1c28", "requester_uid": "0e88c1d5-3a7f-42b9-9d60-e1b5f8a2d03e",
     "response_key": "RSA_OAEP …19e2c8f4a07b",
     "recordings": [("20261130_074500_car_park.mp4", "c5f312", 1), ("20261130_081500_car_park.mp4", "c5f4a8", 1)]},
]
HISTORY = [
    {"id": "8", "card": "phone", "description": "Break-in at the bike shed, night of 12 September",
     "received": "15 Sep 2026", "received_abs": "13 Sep 2026, 08:21", "requester": "a7f2", "status": "ACCEPTED",
     "uid": "0f9c11e4-8d2a-4b70-a3f5-6c1e9d4b7a02", "requester_uid": "0e9a4410-5cd7-4b1e-8f36-2b7c9d01a7f2",
     "response_key": "RSA_OAEP …2b90d6e1f3a4",
     "recordings": [("20260912_231500_bike_shed.mp4", "b90c11", 1), ("20260912_234500_bike_shed.mp4", "b90d37", 1),
                    ("20260913_001500_bike_shed.mp4", "b90e5c", 1), ("20260913_004500_yard.mp4", "b90f80", 1)]},
    {"id": "9", "card": "phone", "description": "Test request, please ignore",
     "received": "2 Aug 2026", "received_abs": "2 Aug 2026, 14:03", "requester": "77b0", "status": "REJECTED",
     "uid": "0f8e5a20-1c7d-4e39-9b84-d2f6a0c3e517", "requester_uid": "0e6f2d9b-7a14-4c85-b3e0-5d8c1f9a77b0",
     "response_key": "RSA_OAEP …c7e30a5b9d12",
     "recordings": [("20260801_120000_lobby.mp4", "a7700e", 1)]},
]

LOCATIONS = [  # for the wizard, "add" and "restore" screens
    {"id": "phone", "kind": "phone", "title": "On this phone", "sub": "Stored in the app's private storage"},
    {"id": "usb", "kind": "usb", "title": "USB key", "device": "KINGSTON", "size": "32 GB, exFAT",
     "sub": "Plugged in with an OTG adapter. Unplug it and your keys leave with it."},
    {"id": "folder", "kind": "folder", "title": "Another folder…", "sub": "Pick one with the system file picker"},
]

SCENARIOS = ("full", "empty", "healthy", "not-published", "usb-missing", "offline")


def _card(base, **changes):
    card = copy.deepcopy(base)
    card.update(changes)
    return card


class Session:
    """State of one browser tab. `cards[0]` is the front card of the wallet."""

    def __init__(self):
        self.lang = "en"
        self.scenario = None
        self.gateway_url = GATEWAY_URL
        self.auto_check = True
        self.remember_ghosts = True
        self.tested = False
        self.flip_from = None  # Card id whose flip animation must finish on the next render
        self.printing_live = False
        self.load("full")

    def load(self, name):
        name = name if name in SCENARIOS else "full"
        self.scenario = name
        self.offline = name == "offline"
        self.requests = copy.deepcopy(REQUESTS)
        self.history = copy.deepcopy(HISTORY)
        self.reset_wizard()
        if name == "empty":
            self.cards, self.requests, self.history = [], [], []
        elif name == "healthy":
            self.cards, self.requests = [_card(PHONE, pending=0)], []
        elif name == "not-published":
            self.cards = [_card(PHONE, published=False, pending=0, checked="never", backup="", created="10 Dec 2026")]
            self.requests, self.history = [], []
        elif name == "usb-missing":
            self.cards = [_card(USB_A, owner="Alice Martin", connected=False, last_seen="3 days ago", pending=1,
                                theme="blue", uid=PHONE["uid"], hint=PHONE["hint"])]
            self.requests, self.history = [], []
        elif name == "offline":
            self.cards = [_card(PHONE), _card(USB_A)]
        else:
            self.cards = [_card(PHONE), _card(USB_A), _card(USB_B)]

    def reset_wizard(self):
        self.wizard = {"where": "phone", "name": "", "passphrase": "", "confirm": "", "hint": "", "promised": False,
                       "show_errors": False}

    # ---- lookups
    def card(self, card_id):
        return next((c for c in self.cards if c["id"] == card_id), None)

    def request(self, request_id):
        return next((r for r in self.requests + self.history if r["id"] == request_id), None)

    def pending(self, card_id=None):
        return [r for r in self.requests if r["status"] == "PENDING" and (card_id is None or r["card"] == card_id)
                and (self.card(r["card"]) or {}).get("connected")]

    # ---- fake operations
    @staticmethod
    def passphrase_ok(value):
        """Prototype rule: anything of 4+ characters is "correct", except the word `wrong`."""
        return len(value or "") >= 4 and value.strip().lower() != "wrong"

    def decide(self, request_id, status):
        request = self.request(request_id)
        if request and request in self.requests:
            self.requests.remove(request)
            request["status"] = status
            request["received"] = "10 Dec 2026"
            self.history.insert(0, request)
            card = self.card(request["card"])
            if card:
                card["pending"] = len(self.pending(card["id"]))

    def bring_forward(self, card_id):
        card = self.card(card_id)
        if card and card["connected"]:
            self.cards.remove(card)
            self.cards.insert(0, card)

    def create_from_wizard(self):
        wizard = self.wizard
        usb = wizard["where"] == "usb"
        card = _card(PHONE, id="new", owner=wizard["name"].strip() or "Alice Martin", theme="amber",
                     kind="usb" if usb else "phone", place="USB key" if usb else "On this phone",
                     device="KINGSTON" if usb else "", uid="0fc4d2a8-61b7-4f3e-9a05-b8e2c7d14f69", published=False,
                     pending=0, checked="today", backup="", created="10 Dec 2026",
                     hint=wizard["hint"].strip() or PHONE["hint"])
        self.cards = [c for c in self.cards if c["id"] != "new"]
        self.cards.insert(0, card)
        return card

    def destroy(self, card_id):
        self.cards = [c for c in self.cards if c["id"] != card_id]
        self.requests = [r for r in self.requests if r["card"] != card_id]
