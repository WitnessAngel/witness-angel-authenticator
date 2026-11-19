"""French catalog of the components (texts from spec 02; OI-51 typos fixed).

Strings marked NEW do not exist in 1.5 (fixed/decided open issues); their French is ours.
"""

CATALOG = {"fr": {
    # Shell, feedback, top bars
    ": ": " : ",
    "at": "à",
    "Back": "Retour",
    "Refresh": "Rafraîchir",
    "Language": "Langue",
    "Help": "Aide",
    "Settings": "Paramètres",
    "Close": "Fermer",
    "Cancel": "Annuler",
    "Confirm": "Confirmer",
    "OK": "OK",
    "Success": "Succès",
    "Failure": "Échec",
    "Unknown": "Inconnu(e)",
    "Empty": "Vide",
    "Passphrase": "Phrase secrète",
    "External storage is not accessible": "Stockage externe non accessible",
    "Select a folder": "Sélectionner un dossier",  # NEW (in-app browser)
    "Select a file": "Sélectionner un fichier",  # NEW
    "Select this folder": "Sélectionner ce dossier",  # NEW
    "(missing private key)": "(clé privée manquante)",
    'Request "{description}" ({date})': 'Demande "{description}" ({date})',
    # Main screen
    "Authenticators": "Authentifieurs",
    "Custom location": "Emplacement personnalisé",
    "Please select a folder": "Veuillez sélectionner un dossier",
    "Drive {drive} ({label})": "Disque {drive} ({label})",
    "no name": "sans nom",
    "Size: {size}, Filesystem: {filesystem}": "Taille : {size}, Format : {filesystem}",
    "Please select an authenticator folder": "Veuillez sélectionner un dossier d'authentifieur",
    "Path": "Chemin",
    "Selected folder is invalid!": "Le dossier sélectionné est invalide !",
    "Beware, parent folder is NOT writable!": "Attention, le dossier parent n'est PAS accessible en écriture !",
    "Beware, this is not a folder!": "Attention, ce n'est pas un dossier !",
    "Beware, this folder is NOT writable!": "Attention, ce dossier n'est PAS accessible en écriture !",
    "Invalid authenticator data in {path}": "Données d'authentifieur invalides dans {path}",
    "User": "Utilisateur",
    "Password hint": "Indice de phrase secrète",
    "Creation date": "Date de création",
    "ID": "ID",
    "Keypairs": "Paires de clés",
    "Initialize": "Initialiser",
    "Check": "Vérifier",
    "Destroy": "Détruire",
    "Publish": "Publier",
    "On this page, you can manage your authenticators, which are actually digital keychains identified by unique IDs.":
        "Sur cette page, vous pouvez gérer vos authentifieurs, qui sont en fait des trousseaux de clés numériques identifiés par des ID uniques.",
    "These keychains contain both public keys, which can be freely shared, and their corresponding private keys, protected by passphrases, which must be kept hidden.":
        "Ces trousseaux contiennent à la fois des clés publiques, qui peuvent être partagées librement, et les clés privées correspondantes, protégées par des phrases secrètes, qui doivent rester cachées.",
    "Authenticators can be stored in your user profile or in a custom folder, especially at the root of removable devices.":
        "Les authentifieurs peuvent être stockés dans votre profil utilisateur ou dans un dossier personnalisé, notamment à la racine des périphériques amovibles.",
    "You can initialize new authenticators from scratch, import/export them from/to ZIP archives, or check their integrity by providing their passphrases.":
        "Vous pouvez initialiser de nouveaux authentifieurs à partir de zéro, les importer/exporter depuis/vers des archives ZIP, ou vérifier leur intégrité en fournissant leurs phrases secrètes.",
    "Note that if you destroy an authenticator, or lose its passphrase, the WitnessAngel recordings which used it as a trusted third party might not be decryptable anymore.":
        "Notez que si vous détruisez un authentifieur, ou perdez sa phrase secrète, les enregistrements WitnessAngel qui l'utilisaient en tant que tiers de confiance risquent de ne plus pouvoir être déchiffrés.",
    "The archive does not contain a valid authenticator": "L'archive ne contient pas d'authentifieur valide",  # NEW (OI-20)
    "The target folder is not empty": "Le dossier cible n'est pas vide",  # NEW (OI-20)
    "Test integrity and passphrase of authenticator": "Tester l'intégrité et la phrase secrète de l'authentifieur",
    "Checkup result: {result}": "Résultat du contrôle : {result}",
    "Keypairs successfully tested: {count}": "Paires de clés testées avec succès : {count}",
    "Keypairs tested: {keypair_count}\nMissing private keys: {missing_private_keys}\nWrong passphrase for keys:  {undecodable_private_keys}":
        "Paires de clés testées : {keypair_count}\nClés privées manquantes : {missing_private_keys}\nMauvaise phrase secrète pour les clés :  {undecodable_private_keys}",
    "Destroy authenticator": "Détruire l'authentifieur",
    "Beware, this might make encrypted data using these keys impossible to decrypt.":
        "Attention, cela peut rendre impossible le déchiffrement des données chiffrées utilisant ces clés.",
    "Deletion failed: {error}": "La suppression a échoué : {error}",  # NEW (OI-19)
    "No authenticator found in this folder": "Aucun authentifieur trouvé dans ce dossier",  # NEW (OI-19)
    "This authenticator has no gateway secret and cannot be published or receive requests":  # NEW (OI-17)
        "Cet authentifieur n'a pas de secret de passerelle et ne peut pas être publié ni recevoir de demandes",
    # Creation form
    "Authenticator": "Authentifieur",
    "Passphrase hint": "Indice de phrase secrète",
    "Please enter a username, passphrase and passphrase hint.":
        "Veuillez entrer un nom d'utilisateur, une phrase secrète et son indice.",
    "Username, passphrase and passphrase hint must not exceed 100 characters":
        "Le nom d'utilisateur, la phrase secrète et son indice ne doivent pas dépasser 100 caractères.",
    "Passphrase must be at least 20 characters long.": "La phrase secrète doit faire au moins 20 caractères de long.",
    "Operation failed, check logs.": "Opération échouée, vérifiez les logs.",
    "To proceed, you have to input your user name or pseudo, a long passphrase (e.g. consisting of 4 different words), and a public hint to help your remember your passphrase later.":
        "Pour procéder, vous devez entrer votre nom d'utilisateur ou pseudo, une longue phrase secrète (par exemple, composée de 4 mots différents), et un indice public pour vous aider à vous souvenir de votre phrase secrète plus tard.",
    "You should keep your passphrase somewhere safe (in a digital password manager, on a paper in a vault...), because if you forget any of its aspects (upper/lower case, accents, spaces...), there is no way to recover it.":
        "Vous devez conserver votre phrase secrète en lieu sûr (dans un gestionnaire de mots de passe numérique, sur un papier dans un coffre-fort...), car si vous oubliez l'un de ses aspects (majuscules/minuscules, accents, espaces...), il n'y a aucun moyen de la récupérer.",
    # Publication
    "Publish authenticator": "Publier l'authentifieur",
    "Authenticator path": "Chemin d'authentifieur",
    "Gateway": "Passerelle",
    "Remote status": "Statut distant",
    "Message": "Message",
    "PUBLISHED": "PUBLIÉ",
    "NOT PUBLISHED": "NON PUBLIÉ",
    "The local authenticator does not exist in the remote repository.": "L'authentifieur local n'existe pas dans le dépôt distant.",
    "The remote authenticator is up to date.": "L'authentifieur distant est à jour.",
    "An inconsistency has been detected between the local and remote authenticator.":
        "Une incohérence a été détectée entre l'authentifieur local et distant",
    "Error details": "Détails d'erreurs",
    "Exceeding key(s) in remote": "Clés en excès côté distant",
    "Missing key(s) in remote": "Clés manquantes côté distant",
    "Error querying gateway server, please check its url and your connectivity":
        "Erreur lors de l'appel au serveur gateway, veuillez vérifier son url et votre connectivité",
    "This authenticator ID is already published with another secret":  # NEW (OI-29)
        "Cet ID d'authentifieur est déjà publié avec un autre secret",
    "Some private keys are missing, publication is refused (run a Check first)":  # NEW (OI-28)
        "Des clés privées sont manquantes, la publication est refusée (lancez d'abord une Vérification)",
    "This authenticator has no keypair and cannot be published":  # NEW (OI-32)
        "Cet authentifieur n'a aucune paire de clés et ne peut pas être publié",
    "Publish the public keys of this authenticator to {gateway}? A published authenticator can't be modified or deleted.":  # NEW (OI-26)
        "Publier les clés publiques de cet authentifieur sur {gateway} ? Un authentifieur publié ne peut pas être modifié ou supprimé.",
    "This page allows to publish the PUBLIC part of an authenticator to a remote Witness Angel Gateway, so that other users may import it to secure their recordings.":
        "Cette page permet de publier la partie PUBLIC d'un authentifieur sur une passerelle Witness Angel distante, afin que d'autres utilisateurs puissent l'importer pour sécuriser leurs enregistrements.",
    "For now, a published authenticator can't be modified or deleted.":
        "Pour l'instant, un authentifieur publié ne peut pas être modifié ou supprimé.",
    "In case of incoherences between the keys locally and remotely stored, these errors are displayed here.":
        "En cas d'incohérences entre les clés stockées localement et à distance, ces erreurs sont affichées ici.",
    # Revelation requests
    "Authorization requests": "Demandes d'autorisation",
    "Pending": "En attente",  # 06 §6.1 (was "En cours")
    "Accepted": "Acceptée",  # 06 §6.1: "une demande"
    "Rejected": "Rejetée",
    "Decrypted": "Déchiffré",  # NEW (OI-51, translated statuses)
    "Private key missing": "Clé privée manquante",  # NEW
    "Corrupted": "Corrompu",  # NEW
    "Metadata mismatch": "Métadonnées incohérentes",  # NEW
    "Authenticator does not exist in remote registry": "L'authentifieur n'existe pas dans le registre distant",
    "The keystore secret of authenticator is not valid": "Le secret de keystore de l'authentifieur n'est pas valide",
    "This page summarizes the authorization requests that have been sent to the selected authenticator, by people wishing to decrypt some of their containers.":
        "Cette page résume les demandes d'autorisation qui ont été envoyées à l'authentifieur sélectionné, par des personnes souhaitant déchiffrer certains de leurs conteneurs.",
    "These requests can be freely rejected. Else, to accept them, you must input your passphrase, which will be used to load your private keys and generate authorization tokens for the requester.":
        "Les demandes peuvent être librement rejetées. Sinon, pour les accepter, vous devez saisir votre phrase secrète, qui sera utilisée pour charger vos clés privées et générer des jetons d'autorisation pour le demandeur.",
    "For now, it is not possible to change the status of a request which has been accepted or rejected.":
        "Pour l'instant, il n'est pas possible de modifier le statut d'une demande qui a été acceptée ou rejetée.",
    "Symkey decryption request": "Requête de déchiffrement de la Symkey",
    "Concerned authenticator key": "Clé d'authentifieur concernée",
    "Cryptainer metadata": "Metadata du cryptainer",
    "Decryption status": "Statut de déchiffrement",
    "Accept": "Accepter",
    "Reject": "Rejeter",
    "Unsupported algorithm in this request": "Algorithme non supporté dans cette demande",  # NEW (OI-03)
    "This request contains no key to decrypt": "Cette demande ne contient aucune clé à déchiffrer",  # NEW (OI-03)
    "Only pending requests can be accepted or rejected": "Seules les demandes en attente peuvent être acceptées ou rejetées",  # NEW

    # ------------------------------------------------------------------ guardian-first UX (06), all NEW.
    # French taken verbatim from 06 when it gives one; the others are ours (listed in SPEC_GAPS.md).
    # Feedback (06 §8)
    "Something went wrong. Please try again.": "Une erreur est survenue. Veuillez réessayer.",  # NEW
    "Details": "Détails",  # NEW
    "Log file: {path}": "Fichier de log : {path}",  # NEW
    "Another authenticator was found at this location": "Un autre authentifieur a été trouvé à cet emplacement",  # NEW
    "just now": "à l'instant",  # NEW
    "1 minute ago": "il y a 1 minute",  # NEW
    "{n} minutes ago": "il y a {n} minutes",  # NEW
    "1 hour ago": "il y a 1 heure",  # NEW
    "{n} hours ago": "il y a {n} heures",  # NEW
    "yesterday": "hier",  # NEW
    "{n} days ago": "il y a {n} jours",  # NEW
    "on {date}": "le {date}",  # NEW
    # Navigation, splash, locations (06 §2, §4, §5.3)
    "My authenticator": "Mon authentifieur",  # NEW
    "Requests": "Demandes",  # NEW
    "Looking for your authenticator…": "Recherche de votre authentifieur…",  # NEW
    "On this device": "Sur cet appareil",  # NEW
    "Stored in the app's private storage": "Stocké dans l'espace privé de l'application",  # NEW
    "USB key {drive}": "Clé USB {drive}",  # NEW
    "USB key": "Clé USB",  # NEW
    "Folder {path}": "Dossier {path}",  # NEW
    "{owner} — ID {uid}": "{owner} — ID {uid}",  # NEW
    "Damaged data": "Données endommagées",  # NEW
    "Switch authenticator": "Changer d'authentifieur",  # NEW
    "Which authenticator do you use?": "Quel authentifieur utilisez-vous ?",  # NEW
    "Current": "Actuel",  # NEW
    "Choose another folder…": "Choisir un autre dossier…",  # NEW
    "Rescan": "Relancer la recherche",  # NEW
    "No authenticator here.": "Aucun authentifieur ici.",  # NEW
    "Create here": "Créer ici",  # NEW
    "Restore a backup here": "Restaurer une sauvegarde ici",  # NEW
    "Your USB key is not connected": "Votre clé USB n'est pas branchée",  # NEW
    "The folder of your authenticator was not found": "Le dossier de votre authentifieur est introuvable",  # NEW
    "The authenticator data in this location is damaged":  # NEW
        "Les données d'authentifieur de cet emplacement sont endommagées",
    "Retry": "Réessayer",  # NEW
    # Remote states (06 §3)
    "Checking…": "Vérification…",  # NEW
    "Not published": "Non publié",  # NEW
    "Published": "Publié",  # NEW
    "Out of sync": "Désynchronisé",  # NEW
    "Published with another secret": "Publié avec un autre secret",  # NEW
    "Cannot be published": "Publication impossible",  # NEW
    "Offline": "Hors ligne",  # NEW
    "Automatic check off": "Vérification automatique désactivée",  # NEW
    "Check now": "Vérifier maintenant",  # NEW
    # Welcome wizard (06 §5.1)
    "Welcome to Witness Angel Authenticator": "Bienvenue dans Witness Angel Authenticator",  # NEW
    "As a Key Guardian, you help protect recordings: nobody can decrypt them without your approval.":  # NEW
        "En tant que Gardien de Clés, vous aidez à protéger des enregistrements : personne ne peut les déchiffrer sans votre accord.",
    "Create a new authenticator": "Créer un nouvel authentifieur",  # NEW
    "Generate your keys, protected by a passphrase": "Générez vos clés, protégées par une phrase secrète",  # NEW
    "Restore from a backup": "Restaurer depuis une sauvegarde",  # NEW (06 §5.1; §7 says "Restaurer une sauvegarde")
    "Use a ZIP archive exported earlier": "Utilisez une archive ZIP exportée auparavant",  # NEW
    "I already have one": "J'en ai déjà un",  # NEW
    "On a USB key or in a folder": "Sur une clé USB ou dans un dossier",  # NEW
    "Recommended": "Recommandé",  # NEW
    "Next": "Suivant",  # NEW
    "Where to keep it": "Où le conserver",  # NEW
    "Other folder…": "Autre dossier…",  # NEW
    "Use this one": "Utiliser celui-ci",  # NEW
    "No authenticator here. Create one here?": "Aucun authentifieur ici. En créer un ici ?",  # NEW
    "Your name": "Votre nom",  # NEW
    "Shown to the people who choose you as Key Guardian":  # NEW
        "Affiché aux personnes qui vous choisissent comme Gardien de Clés",
    "Please enter your name": "Veuillez saisir votre nom",  # NEW
    "100 characters maximum": "100 caractères maximum",  # NEW
    "Confirm the passphrase": "Confirmez la phrase secrète",  # NEW
    "{n} / 20 characters minimum": "{n} / 20 caractères minimum",  # NEW
    "A good passphrase is 4 or more unrelated words.":  # NEW
        "Une bonne phrase secrète est composée d'au moins 4 mots sans rapport entre eux.",
    "A public reminder; never write the passphrase itself":  # NEW
        "Un aide-mémoire public ; n'y écrivez jamais la phrase elle-même",
    "The passphrases do not match": "Les phrases secrètes ne correspondent pas",  # NEW
    "Please enter a passphrase hint": "Veuillez saisir un indice de phrase secrète",  # NEW
    "The hint must not contain the passphrase": "L'indice ne doit pas contenir la phrase secrète",  # NEW
    "Before you continue": "Avant de continuer",  # NEW
    "Location": "Emplacement",  # NEW
    "If you forget your passphrase, nobody can recover it, and the recordings that rely on you may never be decrypted.":  # NEW
        "Si vous oubliez votre phrase secrète, personne ne pourra la récupérer, et les enregistrements qui comptent sur "
        "vous ne pourront peut-être jamais être déchiffrés.",
    "I have stored my passphrase somewhere safe": "J'ai conservé ma phrase secrète en lieu sûr",  # NEW
    "Create my authenticator": "Créer mon authentifieur",  # NEW
    "Generating": "Génération",  # NEW
    "Preparing…": "Préparation…",  # NEW
    "Generating key {i} of {n}": "Génération de la clé {i} sur {n}",  # NEW
    "This can take a few minutes on a phone. Keep the app open.":  # NEW
        "Cela peut prendre quelques minutes sur un téléphone. Gardez l'application ouverte.",
    "Creation failed. Nothing was kept, you can try again.":  # NEW
        "La création a échoué. Rien n'a été conservé, vous pouvez réessayer.",
    "Try again": "Réessayer",  # NEW
    "Your authenticator is ready": "Votre authentifieur est prêt",  # NEW
    "Publish it": "Le publier",  # NEW
    "So that people can choose you as Key Guardian": "Pour que d'autres puissent vous choisir comme Gardien de Clés",  # NEW
    "Make a backup": "Faire une sauvegarde",  # NEW
    "Later": "Plus tard",  # NEW
    "Choose a ZIP archive": "Choisir une archive ZIP",  # NEW
    "Where to restore it": "Où la restaurer",  # NEW
    "Restore": "Restaurer",  # NEW
    "Backup restored": "Sauvegarde restaurée",  # NEW
    "Check my passphrase": "Vérifier ma phrase secrète",  # NEW
    "Continue": "Continuer",  # NEW
    # Dashboard (06 §5.2)
    "More options": "Plus d'options",  # NEW
    "1 pending request": "1 demande en attente",  # NEW
    "{n} pending requests": "{n} demandes en attente",  # NEW
    "Review": "Examiner",  # NEW
    "No pending request": "Aucune demande en attente",  # NEW
    "Checked {time}": "Vérifié {time}",  # NEW
    "Once published, the requests of people who need your approval will appear here.":  # NEW
        "Une fois publié, les demandes des personnes ayant besoin de votre accord apparaîtront ici.",
    "Authenticator ID": "ID d'authentifieur",  # NEW
    "Copy": "Copier",  # NEW
    "Authenticator ID copied": "ID d'authentifieur copié",  # NEW
    "Share": "Partager",  # NEW
    "Give this ID to the people who want to choose you as Key Guardian.":  # NEW
        "Donnez cet ID aux personnes qui veulent vous choisir comme Gardien de Clés.",
    "Created on {date}": "Créé le {date}",  # NEW
    "Publication": "Publication",  # NEW
    "Publish your authenticator so that people can choose you as Key Guardian.":  # NEW
        "Publiez votre authentifieur pour que d'autres puissent vous choisir comme Gardien de Clés.",
    "People can now choose you as Key Guardian with your Authenticator ID.":  # NEW
        "Les utilisateurs peuvent maintenant vous choisir comme Gardien de Clés grâce à votre ID d'authentifieur.",
    "Copy ID": "Copier l'ID",  # NEW
    "Show details": "Afficher les détails",  # NEW
    "{n} keys, all usable": "{n} clés, toutes utilisables",  # NEW
    "{m} of {n} private keys are missing": "{m} clés privées sur {n} sont manquantes",  # NEW
    "Not backed up yet": "Pas encore sauvegardé",  # NEW
    # Requests (06 §6)
    "Pending ({n})": "En attente ({n})",  # NEW
    "History": "Historique",  # NEW
    "1 container": "1 conteneur",  # NEW
    "{n} containers": "{n} conteneurs",  # NEW
    "No pending request. You will be asked here when someone needs your approval to decrypt recordings.":  # NEW
        "Aucune demande en attente. Vous serez sollicité ici quand quelqu'un aura besoin de votre accord pour "
        "déchiffrer des enregistrements.",
    "No request handled yet.": "Aucune demande traitée pour l'instant.",  # NEW
    "Select a request to see its details.": "Sélectionnez une demande pour en voir le détail.",  # NEW
    "Request": "Demande",  # NEW
    "Received on {date}": "Reçue le {date}",  # NEW
    "This request asks you to unlock {k} keys for {m} recordings.":  # NEW
        "Cette demande vous demande de déverrouiller {k} clés pour {m} enregistrements.",
    "This request asks you to unlock {k} keys for 1 recording.":  # NEW
        "Cette demande vous demande de déverrouiller {k} clés pour 1 enregistrement.",
    "This request asks you to unlock 1 key for 1 recording.":  # NEW
        "Cette demande vous demande de déverrouiller 1 clé pour 1 enregistrement.",
    "Recordings": "Enregistrements",  # NEW
    "1 key": "1 clé",  # NEW
    "{n} keys": "{n} clés",  # NEW
    "None": "Aucune",  # NEW
    "Request ID": "ID de la demande",  # NEW
    "Requester ID": "ID du demandeur",  # NEW
    "Requester's response key": "Clé de réponse du demandeur",  # NEW (replaces "Local key for response")
    "Approve this request": "Approuver cette demande",  # NEW
    "Your passphrase unlocks your keys on this device only; it is never sent.":  # NEW
        "Votre phrase secrète déverrouille vos clés sur cet appareil uniquement ; elle n'est jamais envoyée.",
    "Hint: {hint}": "Indice : {hint}",  # NEW
    "Unlocking keys…": "Déverrouillage des clés…",  # NEW
    "Wrong passphrase, please try again": "Phrase secrète incorrecte, veuillez réessayer",  # NEW
    "Request approved": "Demande approuvée",  # NEW
    "Reject this request?": "Rejeter cette demande ?",  # NEW
    "The requester will not be able to decrypt these recordings with your keys. This cannot be undone.":  # NEW
        "Le demandeur ne pourra pas déchiffrer ces enregistrements avec vos clés. Cette action est irréversible.",
    "Request rejected": "Demande rejetée",  # NEW
    # Overflow menu features (06 §7)
    "Check passphrase": "Vérifier la phrase secrète",  # NEW
    "Passphrase correct, all {n} keys can be unlocked.":  # NEW
        "Phrase secrète correcte, les {n} clés peuvent être déverrouillées.",
    "Back up": "Sauvegarder",  # NEW
    "The backup contains your keys (protected by your passphrase) and your gateway secret, which gives access to your requests. Keep it somewhere safe, for example on a USB key stored apart.":  # NEW
        "La sauvegarde contient vos clés (protégées par votre phrase secrète) et votre secret de passerelle, qui donne "
        "accès à vos demandes. Conservez-la en lieu sûr, par exemple sur une clé USB rangée à part.",
    "Backup saved": "Sauvegarde enregistrée",  # NEW
    "Technical details": "Détails techniques",  # NEW
    "Last check": "Dernière vérification",  # NEW
    "Never": "Jamais",  # NEW
    "Version": "Version",  # NEW
    "About": "À propos",  # NEW
    "Licence: GNU GPL v2 or later": "Licence : GNU GPL v2 ou ultérieure",  # NEW
    "Destroy authenticator…": "Détruire l'authentifieur…",  # NEW
    "Danger zone": "Zone de danger",  # NEW
    "This authenticator is published: people who chose you as Key Guardian will no longer get your approval.":  # NEW
        "Cet authentifieur est publié : les personnes qui vous ont choisi comme Gardien de Clés n'obtiendront plus "
        "votre accord.",
    "Back up first": "Sauvegarder d'abord",  # NEW
    "Type {owner} to confirm": "Tapez {owner} pour confirmer",  # NEW
    "DELETE": "SUPPRIMER",  # NEW
    "Authenticator destroyed": "Authentifieur détruit",  # NEW
    # Settings (06 §7)
    "Gateway URL": "URL de la passerelle",  # NEW
    "Save": "Enregistrer",  # NEW
    "Gateway URL saved": "URL de la passerelle enregistrée",  # NEW
    "Test connection": "Tester la connexion",  # NEW
    "Gateway reachable": "Passerelle joignable",  # NEW
    "Check status automatically": "Vérifier le statut automatiquement",  # NEW
    "Publication and requests are checked at launch, and when the app comes back after 5 minutes.":  # NEW
        "La publication et les demandes sont vérifiées au lancement, et au retour dans l'application après 5 minutes.",
    # Help (06 §7)
    "Your authenticator": "Votre authentifieur",  # NEW
    "Creating an authenticator": "Créer un authentifieur",  # NEW
    "Publishing": "Publication",  # NEW
    "Glossary": "Glossaire",  # NEW
    "Key Guardian": "Gardien de Clés",  # NEW
    "Your digital keychain: public keys that can be shared, and private keys protected by your passphrase.":  # NEW
        "Votre trousseau de clés numérique : des clés publiques, qui peuvent être partagées, et des clés privées "
        "protégées par votre phrase secrète.",
    "A trusted person whose approval is needed to decrypt some recordings.":  # NEW
        "Une personne de confiance dont l'accord est nécessaire pour déchiffrer certains enregistrements.",
    "The Witness Angel server where authenticators are published and requests are exchanged.":  # NEW
        "Le serveur Witness Angel sur lequel les authentifieurs sont publiés et les demandes échangées.",
    "A demand, sent by someone who wants to decrypt recordings, that you can approve or reject.":  # NEW
        "Une sollicitation, envoyée par quelqu'un qui veut déchiffrer des enregistrements, que vous pouvez approuver "
        "ou rejeter.",
}}
