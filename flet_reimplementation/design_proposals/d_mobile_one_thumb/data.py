"""Fake, in-memory data and EN/FR texts of the "One thumb" prototype. No file, no network, no crypto."""
import copy

GATEWAY = "https://api.witnessangel.com/gateway/jsonrpc/"
GATEWAY_HOST = "api.witnessangel.com"
APP_VERSION = "2.0-proto"

AUTHS = [
    dict(key="phone", kind="phone", place="On this phone", owner="Alice Martin",
         uid="0f8e2a4c-6b1d-9e37-a5c0-4d2b7f91c841", created="19 Nov 2026", keys=3, published=True, backup=None,
         reachable=True, tint="blue", hint="The lighthouse holiday, four words",
         path="/data/user/0/org.witnessangel.authenticator/files/authenticator"),
    dict(key="usb_k", kind="usb", place="USB key KINGSTON", owner="Maison des Lilas",
         uid="0f91c3d7-22ab-4c10-b7e4-91aa03e59f02", created="2 Dec 2026", keys=3, published=False,
         backup="2 Dec 2026", reachable=True, tint="teal", hint="Shelter motto and a year",
         path="KINGSTON/authenticator.keystore"),
    dict(key="usb_s", kind="usb", place="USB key SANDISK", owner="Alice Martin (2025)",
         uid="0e77b1f0-9d3e-41c2-8a65-1c0f6de2b7a4", created="3 Mar 2025", keys=3, published=True,
         backup="3 Mar 2025", reachable=False, tint="violet", hint="Grandmother's recipe",
         path="SANDISK/authenticator.keystore"),
]

REQUESTS = [
    dict(id=1, status="PENDING", desc="Judicial request n° 42: break-in at the shelter, night of 26 October",
         ago="2 hours ago", date="17 Dec 2026, 09:12", keys=3,
         uid="0fa2c1d4-5e6f-4a7b-8c9d-0e1f2a3b4c5d", requestor="0f7d9e21-aa10-4b3c-9d2e-5f6a7b8c9d0e",
         response_key="RSA_OAEP …8c9d0e1f (requester)",
         recordings=[
             dict(name="20261026_223000_hall_camera.mp4.crypt", tail="a3f95b1c77d0", keys=2,
                  meta=[("Device", "Hall camera"), ("Recorded", "26 Oct 2026, 22:30 UTC"), ("Length", "10 min")],
                  key_rows=[("RSA_OAEP …6b1d9e37a5c0", "Pending"), ("RSA_OAEP …c04d2b7f91c8", "Pending")]),
             dict(name="20261026_224000_hall_camera.mp4.crypt", tail="77c0e2d19a4b", keys=1,
                  meta=[("Device", "Hall camera"), ("Recorded", "26 Oct 2026, 22:40 UTC"), ("Length", "10 min")],
                  key_rows=[("RSA_OAEP …6b1d9e37a5c0", "Pending")]),
         ]),
    dict(id=2, status="PENDING", desc="Insurance claim 2026-118: water damage in the archive room",
         ago="yesterday", date="16 Dec 2026, 17:40", keys=1,
         uid="0fa1b7e3-1c2d-4e5f-9a8b-7c6d5e4f3a2b", requestor="0f7d9e21-aa10-4b3c-9d2e-5f6a7b8c9d0e",
         response_key="RSA_OAEP …2e5f6a7b8c9d (requester)",
         recordings=[
             dict(name="20261212_061500_archive_room.mp4.crypt", tail="19be40c2a7f3", keys=1,
                  meta=[("Device", "Archive room camera"), ("Recorded", "12 Dec 2026, 06:15 UTC"), ("Length", "10 min")],
                  key_rows=[("RSA_OAEP …6b1d9e37a5c0", "Pending")]),
         ]),
    dict(id=3, status="ACCEPTED", desc="Judicial request n° 37: assault in the car park",
         ago="on 2 Dec 2026", date="2 Dec 2026, 14:05", keys=4,
         uid="0f9c0a11-7b6a-4d5c-8e3f-2a1b0c9d8e7f", requestor="0f7d9e21-aa10-4b3c-9d2e-5f6a7b8c9d0e",
         response_key="RSA_OAEP …0c9d8e7f6a5b (requester)",
         recordings=[
             dict(name="20261128_190000_car_park.mp4.crypt", tail="5d2e9a0b1c3f", keys=2,
                  meta=[("Device", "Car park camera"), ("Recorded", "28 Nov 2026, 19:00 UTC"), ("Length", "10 min")],
                  key_rows=[("RSA_OAEP …6b1d9e37a5c0", "Decrypted"), ("RSA_OAEP …c04d2b7f91c8", "Decrypted")]),
             dict(name="20261128_191000_car_park.mp4.crypt", tail="8f1a6c4e2b90", keys=2,
                  meta=[("Device", "Car park camera"), ("Recorded", "28 Nov 2026, 19:10 UTC"), ("Length", "10 min")],
                  key_rows=[("RSA_OAEP …6b1d9e37a5c0", "Decrypted"), ("RSA_OAEP …c04d2b7f91c8", "Decrypted")]),
         ]),
    dict(id=4, status="REJECTED", desc="Test request sent by the recorder installer",
         ago="on 21 Nov 2026", date="21 Nov 2026, 11:30", keys=1,
         uid="0f8f3d52-9e8d-4c7b-a6f5-4e3d2c1b0a9f", requestor="0f6b2c90-11de-4f0a-b8c7-d6e5f4a3b2c1",
         response_key="RSA_OAEP …d6e5f4a3b2c1 (requester)",
         recordings=[
             dict(name="20261121_100000_test.mp4.crypt", tail="c7d8e9f0a1b2", keys=1,
                  meta=[("Device", "Test camera"), ("Recorded", "21 Nov 2026, 10:00 UTC"), ("Length", "1 min")],
                  key_rows=[("RSA_OAEP …6b1d9e37a5c0", "Pending")]),
         ]),
]

BACKUP_FILES = [
    ("authenticator_id4d2b7f91c841_date20261120093012.zip", "Downloads · 20 Nov 2026 · 6 kB"),
    ("authenticator_id91aa03e59f02_date20261202181544.zip", "Downloads · 2 Dec 2026 · 6 kB"),
]

WORDS = ["harbor", "violin", "ember", "meadow", "copper", "lantern", "orchard", "pebble", "saffron", "tundra",
         "walnut", "zephyr", "compass", "glacier", "mosaic", "thimble"]


def new_wizard():
    return dict(where="phone", name="", pw="", pw2="", hint="", ack=False, errors=False, reveal=False)


def scenario(name="healthy"):
    """A fresh model for a named state (the `/state/<name>` routes)."""
    m = dict(auths=copy.deepcopy(AUTHS), current=0, requests=copy.deepcopy(REQUESTS), net="online",
             checked="2 minutes ago", hand="right", auto_check=True, gateway=GATEWAY, draft=None, wizard=new_wizard(),
             gateway_test=None)
    if name in ("healthy", "published"):
        for r in m["requests"][:2]:  # Already answered: nothing waits
            r["status"] = "ACCEPTED"
            r["ago"] = "on 10 Dec 2026"
    elif name == "not-published":
        m["auths"][0]["published"] = False
        m["requests"] = []
    elif name == "usb-missing":
        m["current"] = 2
    elif name == "offline":
        m["net"] = "offline"
        m["checked"] = "2 hours ago"
        m["requests"] = m["requests"][1:]
    elif name == "checking":
        m["net"] = "checking"
    elif name == "backed-up":
        m["auths"][0]["backup"] = "20 Nov 2026"
        for r in m["requests"][:2]:
            r["status"] = "ACCEPTED"
    elif name == "first":
        m["auths"], m["requests"] = [], []
    elif name == "resume":
        m["auths"], m["requests"] = [], []
        m["draft"] = dict(step="passphrase", number=3)
        m["wizard"].update(name="Alice Martin")
    elif name == "new":  # Just created by the wizard
        m["auths"] = m["auths"][:1]
        m["auths"][0]["published"] = False
        m["requests"] = []
    return m


FR = {
    # ---- island and home
    "Published · no request waiting": "Publié · aucune demande",
    "1 request is waiting": "1 demande en attente",
    "{n} requests are waiting": "{n} demandes en attente",
    "Not published yet": "Pas encore publié",
    "USB key not connected": "Clé USB non branchée",
    "Offline · checked {time}": "Hors ligne · vérifié {time}",
    "Checking the gateway…": "Vérification en cours…",
    "No authenticator yet": "Aucun authentifieur",
    "2 minutes ago": "il y a 2 minutes",
    "2 hours ago": "il y a 2 heures",
    "just now": "à l'instant",
    "yesterday": "hier",
    "on 2 Dec 2026": "le 2 déc. 2026",
    "on 10 Dec 2026": "le 10 déc. 2026",
    "on 21 Nov 2026": "le 21 nov. 2026",
    "today": "aujourd'hui",
    "On this phone": "Sur ce téléphone",
    "USB key KINGSTON": "Clé USB KINGSTON",
    "USB key SANDISK": "Clé USB SANDISK",
    "Not connected": "Non branchée",
    "ID": "ID",
    "{n} keys": "{n} clés",
    "Created {date}": "Créé le {date}",
    "Switch": "Changer",
    "{i} of {n}": "{i} sur {n}",
    "Add an authenticator": "Ajouter un authentifieur",
    "Create, restore or use one you already have": "Créer, restaurer ou utiliser un authentifieur existant",
    "NOTHING TO DO": "RIEN À FAIRE",
    "NEXT STEP": "PROCHAINE ÉTAPE",
    "YOUR DECISION IS NEEDED": "VOTRE DÉCISION EST ATTENDUE",
    "PROBLEM": "PROBLÈME",
    "OFFLINE": "HORS LIGNE",
    "PLEASE WAIT": "PATIENTEZ",
    "You are all set.": "Tout est en ordre.",
    "You will be asked here when someone needs your approval to decrypt recordings.":
        "Vous serez sollicité ici quand quelqu'un aura besoin de votre accord pour déchiffrer des enregistrements.",
    "1 request needs your decision": "1 demande attend votre décision",
    "{n} requests need your decision": "{n} demandes attendent votre décision",
    "Publish your authenticator": "Publiez votre authentifieur",
    "So that people can choose you as Key Guardian. Until then, nobody can send you a request.":
        "Pour que d'autres puissent vous choisir comme Gardien de Clés. D'ici là, personne ne peut vous envoyer de demande.",
    "Your USB key is not connected": "Votre clé USB n'est pas branchée",
    "Plug “{name}” into this phone (USB-C or OTG adapter), then try again.":
        "Branchez « {name} » sur ce téléphone (USB-C ou adaptateur OTG), puis réessayez.",
    "The gateway cannot be reached": "La passerelle est injoignable",
    "Shown as last known {time}. Check your connection, then try again.":
        "État connu {time}. Vérifiez votre connexion, puis réessayez.",
    "Asking the gateway…": "Interrogation de la passerelle…",
    "This only takes a moment.": "Cela ne prend qu'un instant.",
    "Copy ID": "Copier l'ID",
    "Show QR": "QR code",
    "Back up": "Sauvegarder",
    "Check passphrase": "Vérifier la phrase",
    "Check for requests": "Vérifier les demandes",
    "Review 1 request": "Examiner 1 demande",
    "Review {n} requests": "Examiner {n} demandes",
    "Publish my authenticator": "Publier mon authentifieur",
    "Try again": "Réessayer",
    "Use another authenticator": "Utiliser un autre authentifieur",
    "Checking…": "Vérification…",
    "Home": "Accueil",
    "Requests": "Demandes",
    "More": "Plus",
    "Authenticator ID copied": "ID d'authentifieur copié",
    "Up to date · no new request": "À jour · aucune nouvelle demande",
    "Up to date": "À jour",
    "Still offline": "Toujours hors ligne",
    "Still not connected": "Toujours non branchée",
    # ---- island expanded
    "Status": "État",
    "Keys": "Clés",
    "{n} keys, all usable": "{n} clés, toutes utilisables",
    "Publication": "Publication",
    "Published": "Publié",
    "Not published": "Non publié",
    "Unknown (offline)": "Inconnu (hors ligne)",
    "None waiting": "Aucune en attente",
    "{n} waiting": "{n} en attente",
    "Backup": "Sauvegarde",
    "Not backed up yet": "Pas encore sauvegardé",
    "Saved on {date}": "Faite le {date}",
    "Gateway": "Passerelle",
    "Last check": "Dernière vérification",
    "Location": "Emplacement",
    "Last seen": "Vue pour la dernière fois",
    "yesterday, 18:20": "hier, 18:20",
    "Pull down on Home to check again, or use the button below.":
        "Tirez l'accueil vers le bas pour revérifier, ou utilisez le bouton ci-dessous.",
    "Check now": "Vérifier maintenant",
    "Close": "Fermer",
    # ---- requests
    "1 is waiting for your decision": "1 attend votre décision",
    "{n} are waiting for your decision": "{n} attendent votre décision",
    "Nothing is waiting for you": "Rien ne vous attend",
    "What you have already answered": "Ce que vous avez déjà traité",
    "Pending ({n})": "En attente ({n})",
    "History": "Historique",
    "1 recording": "1 enregistrement",
    "{n} recordings": "{n} enregistrements",
    "1 key": "1 clé",
    "No pending request": "Aucune demande en attente",
    "No request handled yet.": "Aucune demande traitée pour l'instant.",
    "Once published, the requests of people who need your approval will appear here.":
        "Une fois publié, les demandes des personnes ayant besoin de votre accord apparaîtront ici.",
    "Requests are out of reach while the USB key is not connected.":
        "Les demandes sont inaccessibles tant que la clé USB n'est pas branchée.",
    "Pending": "En attente",
    "Accepted": "Acceptée",
    "Rejected": "Rejetée",
    "Decrypted": "Déchiffrée",
    "Received {time}": "Reçue {time}",
    "This request asks you to unlock {k} keys for {m} recordings.":
        "Cette demande vous demande de déverrouiller {k} clés pour {m} enregistrements.",
    "This request asks you to unlock 1 key for 1 recording.":
        "Cette demande vous demande de déverrouiller 1 clé pour 1 enregistrement.",
    "RECORDINGS": "ENREGISTREMENTS",
    "Technical details": "Détails techniques",
    "Request ID": "ID de la demande",
    "Requester ID": "ID du demandeur",
    "Requester's response key": "Clé de réponse du demandeur",
    "Reject": "Rejeter",
    "Accept": "Accepter",
    "Back": "Retour",
    "Approve this request": "Approuver cette demande",
    "Your passphrase unlocks your keys on this device only; it is never sent.":
        "Votre phrase secrète déverrouille vos clés sur cet appareil uniquement ; elle n'est jamais envoyée.",
    "Hint: {hint}": "Indice : {hint}",
    "Passphrase": "Phrase secrète",
    "Wrong passphrase, please try again": "Phrase secrète incorrecte, veuillez réessayer",
    "Unlock and approve": "Déverrouiller et approuver",
    "For your safety, the passphrase was cleared while the app was in the background.":
        "Par sécurité, la phrase secrète a été effacée pendant que l'application était en arrière-plan.",
    "Reject this request?": "Rejeter cette demande ?",
    "The requester will not be able to decrypt these recordings with your keys. This cannot be undone.":
        "Le demandeur ne pourra pas déchiffrer ces enregistrements avec vos clés. Cette action est irréversible.",
    "Request approved": "Demande approuvée",
    "Request rejected": "Demande rejetée",
    "Unlocking keys…": "Déverrouillage des clés…",
    "17 Dec 2026, 09:12": "17 déc. 2026, 09:12",
    "16 Dec 2026, 17:40": "16 déc. 2026, 17:40",
    "2 Dec 2026, 14:05": "2 déc. 2026, 14:05",
    "21 Nov 2026, 11:30": "21 nov. 2026, 11:30",
    "Device": "Appareil",
    "Recorded": "Enregistré",
    "Length": "Durée",
    "Refresh": "Actualiser",
    "Judicial request n° 42: break-in at the shelter, night of 26 October":
        "Réquisition judiciaire n° 42 : effraction au foyer, nuit du 26 octobre",
    "Insurance claim 2026-118: water damage in the archive room":
        "Sinistre 2026-118 : dégât des eaux dans la salle des archives",
    "Judicial request n° 37: assault in the car park": "Réquisition judiciaire n° 37 : agression sur le parking",
    "Test request sent by the recorder installer": "Demande de test envoyée par l'installateur",
    "Hall camera": "Caméra du hall",
    "The lighthouse holiday, four words": "Les vacances au phare, quatre mots",
    # ---- welcome and wizard
    "Welcome, Key Guardian": "Bienvenue, Gardien de Clés",
    "As a Key Guardian, you help protect recordings: nobody can decrypt them without your approval.":
        "En tant que Gardien de Clés, vous aidez à protéger des enregistrements : personne ne peut les déchiffrer "
        "sans votre accord.",
    "Create a new authenticator": "Créer un nouvel authentifieur",
    "Generate your keys, protected by a passphrase": "Générez vos clés, protégées par une phrase secrète",
    "Restore from a backup": "Restaurer depuis une sauvegarde",
    "Use a ZIP archive exported earlier": "Utilisez une archive ZIP exportée auparavant",
    "I already have one": "J'en ai déjà un",
    "On a USB key or in a folder": "Sur une clé USB ou dans un dossier",
    "Recommended": "Recommandé",
    "Pick up where you left off": "Reprenez là où vous en étiez",
    "You were creating the authenticator of {name} (step {i} of {n}). Your passphrase was not kept: you will type it again.":
        "Vous étiez en train de créer l'authentifieur de {name} (étape {i} sur {n}). Votre phrase secrète n'a pas "
        "été conservée : vous la saisirez à nouveau.",
    "Continue setup": "Reprendre la création",
    "Start over": "Recommencer",
    "Step {i} of {n}": "Étape {i} sur {n}",
    "Where should it live?": "Où le conserver ?",
    "Your keys stay where you put them. You can move them later with a backup.":
        "Vos clés restent là où vous les placez. Une sauvegarde permet de les déplacer plus tard.",
    "Stored in the app's private storage": "Stocké dans l'espace privé de l'application",
    "Connected · 14.4 GB · empty": "Branchée · 14,4 Go · vide",
    "Other folder…": "Autre dossier…",
    "Pick a folder with the system file picker": "Choisir un dossier avec le sélecteur du système",
    "Next": "Suivant",
    "What is your name?": "Quel est votre nom ?",
    "Shown to the people who choose you as Key Guardian": "Affiché aux personnes qui vous choisissent comme Gardien de Clés",
    "Your name": "Votre nom",
    "Please enter your name": "Veuillez saisir votre nom",
    "Choose a passphrase": "Choisissez une phrase secrète",
    "A good passphrase is 4 or more unrelated words.":
        "Une bonne phrase secrète est composée d'au moins 4 mots sans rapport entre eux.",
    "Confirm the passphrase": "Confirmez la phrase secrète",
    "{n} / 20 characters minimum": "{n} / 20 caractères minimum",
    "{n} characters · long enough": "{n} caractères · assez longue",
    "Passphrase must be at least 20 characters long.": "La phrase secrète doit contenir au moins 20 caractères.",
    "The passphrases do not match": "Les phrases secrètes ne correspondent pas",
    "Suggest a passphrase": "Proposer une phrase",
    "Show": "Afficher",
    "Hide": "Masquer",
    "Add a public hint": "Ajoutez un indice public",
    "A public reminder; never write the passphrase itself":
        "Un aide-mémoire public ; n'y écrivez jamais la phrase elle-même",
    "Passphrase hint": "Indice de phrase secrète",
    "Please enter a passphrase hint": "Veuillez saisir un indice de phrase secrète",
    "The hint must not contain the passphrase": "L'indice ne doit pas contenir la phrase secrète",
    "Before you continue": "Avant de continuer",
    "Name": "Nom",
    "Hint": "Indice",
    "If you forget your passphrase, nobody can recover it, and the recordings that rely on you may never be decrypted.":
        "Si vous oubliez votre phrase secrète, personne ne pourra la récupérer, et les enregistrements qui comptent "
        "sur vous ne pourront peut-être jamais être déchiffrés.",
    "I have stored my passphrase somewhere safe": "J'ai conservé ma phrase secrète en lieu sûr",
    "Create my authenticator": "Créer mon authentifieur",
    "Preparing…": "Préparation…",
    "Generating key {i} of {n}": "Génération de la clé {i} sur {n}",
    "This can take a few minutes on a phone. Keep the app open.":
        "Cela peut prendre quelques minutes sur un téléphone. Gardez l'application ouverte.",
    "The screen stays on. Back is disabled until your keys are ready.":
        "L'écran reste allumé. Le retour est désactivé jusqu'à ce que vos clés soient prêtes.",
    "Your authenticator is ready": "Votre authentifieur est prêt",
    "Two things make it useful and safe. You can also do them later from Home.":
        "Deux choses le rendent utile et sûr. Vous pourrez aussi les faire plus tard depuis l'accueil.",
    "Publish it": "Le publier",
    "So that people can choose you as Key Guardian": "Pour que d'autres puissent vous choisir comme Gardien de Clés",
    "Make a backup": "Faire une sauvegarde",
    "A ZIP archive to keep apart from this phone": "Une archive ZIP à conserver hors de ce téléphone",
    "Later": "Plus tard",
    # ---- sheets
    "Switch authenticator": "Changer d'authentifieur",
    "Current": "Actuel",
    "Not connected · last seen yesterday": "Non branchée · vue hier",
    "Folder Documents/Guardian": "Dossier Documents/Guardian",
    "Empty": "Vide",
    "Create here": "Créer ici",
    "Restore here": "Restaurer ici",
    "Choose another folder…": "Choisir un autre dossier…",
    "Use an existing authenticator": "Utiliser un authentifieur existant",
    "Use": "Utiliser",
    "System file picker (simulated)": "Sélecteur de fichiers (simulé)",
    "Rescan": "Relancer la recherche",
    "Rescan done": "Recherche terminée",
    "Destroy authenticator…": "Détruire l'authentifieur…",
    "Add or restore": "Ajouter ou restaurer",
    "Settings": "Paramètres",
    "Help": "Aide",
    "Publish authenticator": "Publier l'authentifieur",
    "Publish the public keys of this authenticator to {gateway}? A published authenticator can't be modified or deleted.":
        "Publier les clés publiques de cet authentifieur sur {gateway} ? Un authentifieur publié ne peut pas être "
        "modifié ou supprimé.",
    "Publish": "Publier",
    "The backup contains your keys (protected by your passphrase) and your gateway secret, which gives access to your "
    "requests. Keep it somewhere safe, for example on a USB key stored apart.":
        "La sauvegarde contient vos clés (protégées par votre phrase secrète) et votre secret de passerelle, qui donne "
        "accès à vos demandes. Conservez-la en lieu sûr, par exemple sur une clé USB rangée à part.",
    "Save backup…": "Enregistrer la sauvegarde…",
    "Backup saved": "Sauvegarde enregistrée",
    "Last backup: {date}": "Dernière sauvegarde : {date}",
    "Never backed up": "Jamais sauvegardé",
    "Check": "Vérifier",
    "Check your passphrase": "Vérifiez votre phrase secrète",
    "Nothing is sent: this only tests that your passphrase still unlocks your keys.":
        "Rien n'est envoyé : ceci vérifie seulement que votre phrase secrète déverrouille toujours vos clés.",
    "Passphrase correct, all {n} keys can be unlocked.":
        "Phrase secrète correcte, les {n} clés peuvent être déverrouillées.",
    "Done": "Terminé",
    "Authenticator ID": "ID d'authentifieur",
    "Give this ID to the people who want you as their Key Guardian. It is public: sharing it is safe.":
        "Donnez cet ID aux personnes qui vous veulent comme Gardien de Clés. Il est public : le partager est sans risque.",
    "Copy": "Copier",
    "Share…": "Partager…",
    "Choose the ZIP archive exported earlier.": "Choisissez l'archive ZIP exportée auparavant.",
    "Browse files…": "Parcourir les fichiers…",
    "Restore to": "Restaurer vers",
    "Restore": "Restaurer",
    "Backup restored": "Sauvegarde restaurée",
    "{owner} is back on this phone. Check that you still know its passphrase.":
        "{owner} est de retour sur ce téléphone. Vérifiez que vous connaissez toujours sa phrase secrète.",
    "Check my passphrase": "Vérifier ma phrase secrète",
    "Continue": "Continuer",
    "Language": "Langue",
    "Thumb side": "Côté du pouce",
    "Puts the main button under your thumb.": "Place le bouton principal sous votre pouce.",
    "Left": "Gauche",
    "Right": "Droite",
    "Check status automatically": "Vérifier le statut automatiquement",
    "At launch and when you come back to the app": "Au lancement et au retour dans l'application",
    "Gateway URL": "URL de la passerelle",
    "Test connection": "Tester la connexion",
    "Gateway reachable": "Passerelle joignable",
    "Danger zone": "Zone de danger",
    "Beware, this might make encrypted data using these keys impossible to decrypt.":
        "Attention, cela peut rendre impossible le déchiffrement des données chiffrées utilisant ces clés.",
    "This authenticator is published: people who chose you as Key Guardian will no longer get your approval.":
        "Cet authentifieur est publié : les personnes qui vous ont choisi comme Gardien de Clés n'obtiendront plus "
        "votre accord.",
    "Back up first": "Sauvegarder d'abord",
    "Type {owner} to confirm": "Tapez {owner} pour confirmer",
    "Destroy": "Détruire",
    "Authenticator destroyed": "Authentifieur détruit",
    "Full path": "Chemin complet",
    "Creation date": "Date de création",
    "Keypairs": "Paires de clés",
    "private key present": "clé privée présente",
    "Remote state": "État distant",
    "Published · checked {time}": "Publié · vérifié {time}",
    "App version": "Version de l'application",
    "Copy all": "Tout copier",
    "Details copied": "Détails copiés",
    "What is an authenticator?": "Qu'est-ce qu'un authentifieur ?",
    "A digital identity made of keys, protected by your passphrase. Recorders encrypt with your public keys; only you "
    "can unlock what they recorded.":
        "Une identité numérique faite de clés, protégée par votre phrase secrète. Les enregistreurs chiffrent avec vos "
        "clés publiques ; vous seul pouvez déverrouiller ce qu'ils ont enregistré.",
    "Why publish it?": "Pourquoi le publier ?",
    "What is an authorization request?": "Qu'est-ce qu'une demande d'autorisation ?",
    "What if I lose my phone?": "Et si je perds mon téléphone ?",
    "Gestures, and their buttons": "Les gestes, et leurs boutons",
    "Pull down on Home": "Tirer l'accueil vers le bas",
    "Swipe the card sideways": "Glisser la carte sur le côté",
    "Long-press the card": "Appui long sur la carte",
    "Swipe a sheet down": "Glisser un panneau vers le bas",
    "Back button, bottom corner": "Bouton Retour, en bas",
    "Accepting, rejecting and destroying never work with a swipe.":
        "Accepter, rejeter et détruire ne se font jamais par un glissement.",
    "Glossary": "Glossaire",
    "Key Guardian: the person who holds an authenticator.": "Gardien de Clés : la personne qui détient un authentifieur.",
    "Gateway: the Witness Angel registry that relays requests.":
        "Passerelle : le registre Witness Angel qui relaie les demandes.",
    "Authenticator v{version} by Witness Angel": "Authenticator v{version} by Witness Angel",
}
