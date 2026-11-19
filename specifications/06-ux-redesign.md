# 06 — UX redesign: a "guardian-first" interface

This file specifies a **new user interface** for the Witness Angel Authenticator. It is meant to replace the 1.5 screens described in [02](02-ux-and-screens.md). It is a **proposal**: no shipped version implements it yet. The implementation plan is the OpenSpec change [`openspec/changes/guardian-first-ux/`](../openspec/changes/guardian-first-ux/), targeting the reference reimplementation [`flet_reimplementation/`](../flet_reimplementation/), which implements it. The decisions that reimplementation had to take where this file was silent are recorded in [§12](#12-implementation-decisions-reference-reimplementation).

Scope and precedence:
- **What changes:** screens, navigation, wording, what is computed automatically, and a few new config keys (§2.1).
- **What does not change:** everything in [03](03-business-logic.md) (algorithms, validation rules, state machines) and [04](04-data-and-protocols.md) (disk and wire formats, gateway calls). Every MUST of [04 §0](04-data-and-protocols.md#0-normative-interop-requirements-checklist) still applies. The redesign reuses the operations exactly as specified there, with the *fix*/*decide* resolutions of [05](05-open-issues.md) as taken by the reference reimplementation ([05 §J](05-open-issues.md#j-choices-made-by-the-reference-reimplementation)), except where §8 below says otherwise.
- Where 06 and 02 disagree about what the user sees, **06 wins** for an implementation of the redesign. Texts of 02 that are not replaced here (help paragraphs, validation messages, gateway error messages) are reused as they are.

Normative tags follow the [README](README.md#normative-language). UI texts are given as **EN / FR**; the French is proposed and must be reviewed by a translator, as in [05 §I](05-open-issues.md#i-texts-for-the-resolutions).

---

## 0. Why: problems of the 1.5 interface

| # | Problem in 1.5 | Where | Effect on the user |
|---|---|---|---|
| P1 | The home screen is a **location picker**, not an authenticator view: banner "Please select an authenticator location", a list of locations, a three-state status icon, a raw text block. | [02 §3.1](02-ux-and-screens.md#31-layout-top-to-bottom-whole-screen-vertically-scrollable) | The guardian has to understand "locations" before seeing their own authenticator. |
| P2 | The selected location is **not persisted**; every launch starts on "User profile". | [05 OI-25](05-open-issues.md#c-local-storage-import-export-destroy) | A USB-key user re-selects the drive at every launch. |
| P3 | **Seven buttons in two groups** that are enabled or greyed depending on the status. Rare and dangerous actions (Export, Destroy) sit next to the main ones (Publish, Authorizations). | [02 §3.1](02-ux-and-screens.md#31-layout-top-to-bottom-whole-screen-vertically-scrollable) | Visual noise; greyed buttons with no explanation; risk of a mis-tap on Destroy. |
| P4 | **Publication state is invisible** until the Publish screen is opened. | [02 §5](02-ux-and-screens.md#5-publish-screen--publish-authenticator-authenticator_publication_form) | A guardian may never realise their authenticator is unpublished, so nobody can choose them. |
| P5 | **Requests are two taps deep**, with no pending counter; rows react only to a small icon. | [02 §6.1](02-ux-and-screens.md#61-list-screen--authorization-requests-authenticator_revelation_request_management), [05 OI-44](05-open-issues.md#f-user-interface) | The guardian's main duty, answering requests, is hidden. |
| P6 | Accept asks for the passphrase without showing the **hint**; a wrong passphrase gives a snackbar and closes the dialog. | [02 §6.3](02-ux-and-screens.md#63-accept-flow) | Retry needs three taps; the hint stored for that purpose is not shown where it is needed. |
| P7 | First launch shows an empty status and a greyed button grid. Creation is one form, with **no confirmation field**. The importance of the passphrase is explained only in the Help popup, and after success nothing suggests the next steps (publish, back up). | [02 §4](02-ux-and-screens.md#4-create-screen--create-authenticator-authenticator_creation_form) | Users create an authenticator they cannot use, or mistype a passphrase they cannot recover. |
| P8 | Technical data is shown by default (full path, uid tails of keypairs, raw cryptainer metadata dict), and errors appear as `Abnormal error caught: <ClassName>`. | [02 §3.3](02-ux-and-screens.md#33-status-computation-ternary), [02 §1.4](02-ux-and-screens.md#14-feedback-primitives-framework-neutral-definitions) | Intimidating for non-technical guardians. |
| P9 | Language choice is a globe icon whose choice is not persisted; settings are a separate panel. | [02 §8](02-ux-and-screens.md#8-settings-i18n-platform-specifics) | French users who are detected as English must switch at every launch. |

---

## 1. Design principles

1. **One current authenticator, always visible.** The location is an attribute of the authenticator ("On this device", "USB key E:"), changed in a dedicated place (§5).
2. **State is detected, not asked.** At startup the app finds the authenticator, checks whether it is published, and counts pending requests (§2). Each state is shown in plain language with **one** "next step" action.
3. **Primary tasks up front, rare tasks in a menu.** Up front: review requests, publish when needed, copy/share the Authenticator ID. In the overflow menu (⋮): check passphrase, back up, restore, technical details, destroy, settings, help.
4. **Guided flows instead of disabled buttons.** A first-run wizard, bottom sheets for short tasks. An action that is not possible is hidden, and the reason is stated where the user looks for it. A greyed control always comes with a reason.
5. **Plain language first, technical data on demand.** Full ID, path, keypair uids, response key, cryptainer metadata are behind "Technical details" expanders.
6. **Errors where the user acted.** Form errors under the field; passphrase errors inside the sheet, which stays open; background errors in a snackbar with a human message and an optional "Details" action that shows the technical message. The exception class is logged, never the only text shown.
7. **Modern, consistent look.** Material 3, seed colour Blue 900 (the 1.5 palette), light and dark themes following the OS, cards, touch targets ≥ 48 dp, text scaling respected, every icon-only button has a tooltip/semantic label.
8. **Responsive.** Phone (width < 840 dp): bottom navigation bar, sheets from the bottom, single pane. Desktop and tablet (≥ 840 dp): navigation rail, dialogs instead of bottom sheets, two-pane request inbox (list | detail).

---

## 2. Startup, detection and automatic status

### 2.1 New configuration keys

Stored in the existing `wakeygen_config.ini` ([01 §3](01-architecture-and-platform.md#3-configuration-framework-neutral)). Existing keys keep their meaning; `custom_authenticator_dir` keeps its migration rules ([01 §4.4](01-architecture-and-platform.md#44-folder-access-requirement-level)).

| Section | Key | Default | Meaning |
|---|---|---|---|
| `[authenticator]` | `current_location` | empty | Type of the current location: `user_profile`, `custom` or `usb`. Empty means "not chosen yet". |
| `[authenticator]` | `current_keystore_uid` | empty | `keystore_uid` of the current authenticator, as a canonical UUID string. Used to find a USB key again when its mount point changes, and to detect that the folder now holds another authenticator. |
| `[app]` | `language` | empty | `en` or `fr` once the user picked one. Empty means "detect at startup" ([01 §2.6](01-architecture-and-platform.md#26-internationalisation)). |
| `[network]` | `auto_status_check` | `1` | `1`: check publication and requests automatically (§2.3). `0`: only on manual refresh. |
| `[network]` | `status_cache` | empty | JSON object keyed by `<gateway_url>|<keystore_uid>`, values `{"published_synced": bool, "pending_count": int, "checked_at": ISO-8601 UTC}`. A cache, never a source of truth: deleting it is always safe. |
| `[authenticator]` | `last_backup` | empty | JSON object keyed by `keystore_uid`, value the ISO-8601 UTC date of the last successful export from this app. |

These keys hold no secret. The keystore secret, the hint and the passphrase MUST NOT be written to the config file.

### 2.2 Finding the current authenticator

Runs on the background worker at startup. Meanwhile, a splash shows the app logo and "Looking for your authenticator…" / "Recherche de votre authentifieur…".

```mermaid
flowchart TD
    S([Start]) --> K{current_location stored?}
    K -- yes --> R[Resolve its folder<br/>usb: rescan drives, match current_keystore_uid]
    R --> V{Initialized and valid?}
    V -- yes --> D([Dashboard])
    V -- no --> P
    K -- no --> P[Probe every candidate:<br/>user profile, custom folder, each USB partition]
    P --> N{Initialized authenticators found}
    N -- exactly 1 --> SEL[Select it, persist] --> D
    N -- 2 or more --> SW([Switch sheet:<br/>Which authenticator do you use?])
    N -- 0, some corrupted --> E([Dashboard in error state])
    N -- 0 --> W([Welcome wizard])
```

Rules:
- The probe of each location is the 1.5 status computation ([02 §3.3](02-ux-and-screens.md#33-status-computation-ternary), with the OI-17/OI-18 fixes). "Initialized and valid" means status `True`.
- A stored `usb` location whose key is not plugged in is **not** silently replaced: the dashboard shows "Your USB key is not connected" / "Votre clé USB n'est pas branchée" with the actions **Retry** / `Réessayer` and **Switch authenticator** / `Changer d'authentifieur`. Only if the user has never chosen a location (empty `current_location`) does the probe pick one automatically.
- A stored location whose folder now holds an authenticator with another `keystore_uid` is selected, and `current_keystore_uid` is updated, with the toast "Another authenticator was found at this location" / "Un autre authentifieur a été trouvé à cet emplacement".
- On mobile there is no USB probe (OI-24); the custom folder plays that role.
- The wizard and the switch sheet persist the chosen location as soon as an authenticator is selected or created.

### 2.3 Automatic remote check

**When:** right after a local authenticator is selected (startup, switch, creation, restore); on manual refresh; when the app returns to the foreground if the last check is older than **5 minutes**; when the gateway URL changes. Not when `auto_status_check = 0` (except manual refresh). Not when the authenticator has no gateway secret (OI-17).

**What:**

```mermaid
sequenceDiagram
    participant A as App
    participant C as status_cache
    participant GW as Gateway
    A->>C: read <gateway_url>|<keystore_uid>
    alt cached published_synced = true and not a manual refresh
        A->>GW: list_authenticator_revelation_requests(secret, uid)
        alt KeystoreDoesNotExist
            A->>C: drop entry
            A->>GW: get_public_authenticator(uid, secret)
        end
    else
        A->>GW: get_public_authenticator(uid, secret)  (OI-29)
        opt published
            A->>GW: list_authenticator_revelation_requests(secret, uid)
        end
    end
    A->>C: write published_synced, pending_count, checked_at
```

- Publication cannot be undone or changed on the gateway ([05 OI-30](05-open-issues.md#d-publication)), so once "published and in sync" has been seen for a gateway URL and keystore uid, the app does not need to call `get_public_authenticator` again on every launch. This also avoids increasing the gateway's `retrieval_count` at each launch. A **manual refresh** always re-runs the full check.
- The request list fetched here is kept in memory and shown directly by the inbox (§6), so opening the inbox right after startup needs no second call.
- Results map to the **remote state** of §3. A transport or protocol error keeps the last known state from the cache, shown greyed, with "Offline" (§3).
- The check runs on the single worker ([01 §2.3](01-architecture-and-platform.md#23-threading-model-requirement-no-blocking-of-the-ui-thread)). It MUST NOT block input: the cards show a small progress indicator of their own instead of the global blocking overlay. Crypto operations (keygen, Check, Accept) keep the blocking behaviour.

---

## 3. State model shown on the dashboard

The dashboard combines a **local state** (from [03 §3.1](03-business-logic.md#31-local-authenticator-state)) and a **remote state** (from [03 §3.2](03-business-logic.md#32-remote-publication-state), extended).

| Local state | Detected when | Dashboard |
|---|---|---|
| `READY` | status `True`, secret present | Full dashboard |
| `READY_NO_SECRET` | status `True`, no `keystore_secret` (OI-17) | Full dashboard; publication card says it cannot be published or receive requests; no Requests badge |
| `KEYS_INCOMPLETE` | `READY*` and a private key is missing, or zero keypairs | Full dashboard with a warning on the health line; Publish replaced by an explanation (OI-28, OI-32) |
| `CORRUPTED` | metadata present but invalid (OI-18) | Error state: "The authenticator data in this location is damaged" + Switch action; Destroy stays unavailable (OI-64) |
| `UNAVAILABLE` | stored location missing (USB unplugged, folder gone or unreadable) | Error state "not connected / not found" + Retry + Switch |
| `NONE` | no authenticator anywhere | Wizard |

| Remote state | Chip EN / FR | Colour | Card action |
|---|---|---|---|
| `CHECKING` | Checking… / Vérification… | neutral, with progress | – |
| `NOT_PUBLISHED` | Not published / Non publié | warning (amber) | **Publish** / `Publier` |
| `PUBLISHED` | Published / Publié | success (green) | **Copy ID** / `Copier l'ID` |
| `OUT_OF_SYNC` | Out of sync / Désynchronisé | error | "Show details" (exceeding/missing keys, plain lists, OI-33) |
| `FOREIGN_SECRET` | Published with another secret / Publié avec un autre secret | error | Help text: this ID is already used on the gateway by another copy |
| `NO_SECRET` | Cannot be published / Publication impossible | neutral | – |
| `OFFLINE` | Offline / Hors ligne | neutral, last known state greyed | **Retry** / `Réessayer` |
| `DISABLED` | Automatic check off / Vérification automatique désactivée | neutral | **Check now** / `Vérifier maintenant` |

```mermaid
stateDiagram-v2
    [*] --> CHECKING: authenticator selected / refresh / resume (>5 min)
    CHECKING --> NOT_PUBLISHED: ExistenceError
    CHECKING --> PUBLISHED: remote keys == local keys
    CHECKING --> OUT_OF_SYNC: key sets differ
    CHECKING --> FOREIGN_SECRET: AuthenticationError
    CHECKING --> OFFLINE: JSONRPCError / OSError
    NOT_PUBLISHED --> CHECKING: Publish confirmed and succeeded
    OFFLINE --> CHECKING: Retry
    PUBLISHED --> CHECKING: refresh / resume
```

---

## 4. Navigation

```mermaid
flowchart TD
    SP["Splash / detection (§2.2)"]
    W["Welcome wizard (§5.1)"]
    SW["Switch authenticator (§5.3)"]
    D["Tab 1 — My authenticator (§5.2)"]
    I["Tab 2 — Requests (badge) (§6.1)"]
    RD["Request detail (§6.2)"]
    AS[["Accept sheet (§6.3)"]]
    RJ[["Reject confirmation (§6.4)"]]
    M[["⋮ menu (§7)"]]
    CK[["Check passphrase"]]
    BK[["Back up"]]
    TD["Technical details"]
    DZ["Destroy (danger zone)"]
    ST["Settings"]

    SP --> W & SW & D
    W --> D
    SW --> D
    SW -- "empty location: Create / Restore here" --> W
    D <--> I
    D -- "location chip" --> SW
    D -- "Publish" --> PB[["Publish confirmation"]]
    D -- "Review requests" --> I
    I --> RD
    RD --> AS & RJ
    D --> M
    M --> CK & BK & TD & DZ & ST
    M -- "Restore (empty location)" --> W
```

- Two top-level destinations: **My authenticator** / `Mon authentifieur` and **Requests** / `Demandes` (with the pending count as a badge). They are shown only when a usable authenticator is selected; the wizard and error states have no navigation bar.
- **Back / Escape** goes up one level everywhere (closes the sheet or dialog, then detail → inbox, then Requests tab → My authenticator tab, then OS default) ([05 OI-43](05-open-issues.md#f-user-interface)). It is ignored while keys are generated ([05 OI-12](05-open-issues.md#b-creation-check-passphrase)) and while an Accept is being processed.

---

## 5. Authenticator screens

### 5.1 Welcome wizard

Full-screen stepper with a progress indicator, **Back** / `Retour` and **Next** / `Suivant`. Next is enabled only when the step is valid; the reason is shown under the field, not in a dialog.

**Step 0 — Welcome.** Title "Welcome to Witness Angel Authenticator" / "Bienvenue dans Witness Angel Authenticator". Text: "As a Key Guardian, you help protect recordings: nobody can decrypt them without your approval." / "En tant que Gardien de Clés, vous aidez à protéger des enregistrements : personne ne peut les déchiffrer sans votre accord." Three choice cards:

| Card EN / FR | Subtitle EN / FR | Leads to |
|---|---|---|
| **Create a new authenticator** / Créer un nouvel authentifieur *(recommended badge)* | Generate your keys, protected by a passphrase / Générez vos clés, protégées par une phrase secrète | Create path |
| **Restore from a backup** / Restaurer depuis une sauvegarde | Use a ZIP archive exported earlier / Utilisez une archive ZIP exportée auparavant | Restore path |
| **I already have one** / J'en ai déjà un | On a USB key or in a folder / Sur une clé USB ou dans un dossier | Existing path |

The language selector (English / Français) is available at the top of step 0.

**Create path**

| Step | Content | Validation (inline) |
|---|---|---|
| 1. Where to keep it / Où le conserver | Cards: **On this device** / `Sur cet appareil` (recommended; "Stored in the app's private storage" / "Stocké dans l'espace privé de l'application"), one card per detected USB key (desktop; label as [02 §3.2](02-ux-and-screens.md#32-location-list--entries-and-ordering)), **Other folder…** / `Autre dossier…` (OS or in-app folder picker). | The location probe: an invalid location shows its 1.5 message ([02 §3.3](02-ux-and-screens.md#33-status-computation-ternary)) under the card and cannot be chosen. A location that already holds an authenticator offers **Use this one** / `Utiliser celui-ci` instead of Next. |
| 2. Your name / Votre nom | Owner field, helper "Shown to the people who choose you as Key Guardian" / "Affiché aux personnes qui vous choisissent comme Gardien de Clés". | Not empty, ≤ 100 characters after trimming ([03 §4.1](03-business-logic.md#41-inputs-and-validation-gui)); live counter `n / 100`. |
| 3. Passphrase / Phrase secrète | Masked passphrase field with reveal toggle; **confirmation** field; live counter "n / 20 characters minimum" / "n / 20 caractères minimum"; tip "A good passphrase is 4 or more unrelated words." / "Une bonne phrase secrète est composée d'au moins 4 mots sans rapport entre eux."; optional **Suggest a passphrase** / `Suggérer une phrase secrète` (§9). Hint field, helper "A public reminder; never write the passphrase itself" / "Un aide-mémoire public ; n'y écrivez jamais la phrase elle-même". | Rules of [03 §4.1](03-business-logic.md#41-inputs-and-validation-gui) (length 20–100, no back door, OI-10). Confirmation must match: "The passphrases do not match" / "Les phrases secrètes ne correspondent pas". Hint not empty, ≤ 100. If the hint contains the passphrase (case-insensitive, after NFKC): blocking error "The hint must not contain the passphrase" / "L'indice ne doit pas contenir la phrase secrète". |
| 4. Before you continue / Avant de continuer | Summary (name, location, hint). Warning: "If you forget your passphrase, nobody can recover it, and the recordings that rely on you may never be decrypted." / "Si vous oubliez votre phrase secrète, personne ne pourra la récupérer, et les enregistrements qui comptent sur vous ne pourront peut-être jamais être déchiffrés." Mandatory checkbox "I have stored my passphrase somewhere safe" / "J'ai conservé ma phrase secrète en lieu sûr". Button **Create my authenticator** / `Créer mon authentifieur`. | Checkbox ticked. |
| 5. Generating / Génération | Progress with step labels: "Preparing…" / "Préparation…", "Generating key 1 of 3" / "Génération de la clé 1 sur 3" (2, 3). Text: "This can take a few minutes on a phone. Keep the app open." / "Cela peut prendre quelques minutes sur un téléphone. Gardez l'application ouverte." No Back. | Creation as [03 §4.2](03-business-logic.md#42-algorithm-gui-path), rollback on failure (OI-11). On failure: "Creation failed. Nothing was kept, you can try again." / "La création a échoué. Rien n'a été conservé, vous pouvez réessayer." + **Try again** / `Réessayer` (back to step 3, the passphrase step: name, location and hint kept, the passphrase pair cleared, and the step 4 checkbox has to be ticked again. Step 4 has no passphrase field, so creation cannot go on from there). |
| 6. Ready / Prêt | Title "Your authenticator is ready" / "Votre authentifieur est prêt". Next steps as cards: **Publish it** / `Le publier` ("So that people can choose you as Key Guardian" / "Pour que d'autres puissent vous choisir comme Gardien de Clés") → Publish confirmation (§5.2); **Make a backup** / `Faire une sauvegarde` → Back up (§7); **Later** / `Plus tard` → dashboard. | – |

The passphrase is held only in memory, only until generation ends, and is cleared from the fields when step 5 starts.

**Restore path:** 1. pick the ZIP (OS picker on mobile, file browser filtered to `.zip` on desktop, starting in the exports folder); 2. choose the target location (step 1 of the create path; only empty locations can be chosen); 3. restore with the OI-20 checks (texts in [05 §I](05-open-issues.md#i-texts-for-the-resolutions)); 4. success: "Backup restored" / "Sauvegarde restaurée" + **Check my passphrase** / `Vérifier ma phrase secrète` (opens the Check sheet) or **Continue** / `Continuer`.

**Existing path:** cards of step 1, without "recommended", where each card shows what the probe found ("Alice — ID …c841" or "Empty" / "Vide"). Choosing an authenticator selects it; choosing an empty location asks "No authenticator here. Create one here?" / "Aucun authentifieur ici. En créer un ici ?" with **Create here** / `Créer ici` and **Cancel** / `Annuler`.

### 5.2 Dashboard — "My authenticator"

Top bar: title = the owner name, or "My authenticator" / "Mon authentifieur" if the owner is empty; under it the **location chip** with a drop-down arrow: "On this device" / "Sur cet appareil", "USB key {drive}" / "Clé USB {drive}", "Folder {path}" / "Dossier {path}" (shortened path, [02 §7.4](02-ux-and-screens.md#74-path-display-shortening)). Actions: **Refresh** (tooltip as 1.5) and the **⋮ menu** (§7).

Body, as cards, top to bottom:

1. **Requests card** (first when the remote state is `PUBLISHED` and `pending_count > 0`, otherwise third). "{n} pending requests" / "{n} demandes en attente" (singular forms: "1 pending request" / "1 demande en attente") with the primary button **Review** / `Examiner` (opens the Requests tab). With no pending request: "No pending request" / "Aucune demande en attente", subtitle "Checked {time}" / "Vérifié {time}" (relative time). When the authenticator is not published: "Once published, the requests of people who need your approval will appear here." / "Une fois publié, les demandes des personnes ayant besoin de votre accord apparaîtront ici."
2. **Identity card.** Avatar with the owner's initials; owner name; "Authenticator ID" / "ID d'authentifieur" `…<tail>` ([02 §3.3 `shorten_uid`](02-ux-and-screens.md#33-status-computation-ternary)); **Copy** / `Copier` (copies the **full** keystore uid, toast "Authenticator ID copied" / "ID d'authentifieur copié"); **Share** / `Partager` (mobile share sheet; desktop: shows the full ID and a QR code of it, §9); "Created on {date}" / "Créé le {date}" (or "Unknown" / "Inconnu(e)", OI-51).
3. **Publication card.** Remote state chip (§3) and one sentence: `NOT_PUBLISHED` "Publish your authenticator so that people can choose you as Key Guardian." / "Publiez votre authentifieur pour que d'autres puissent vous choisir comme Gardien de Clés." with **Publish** / `Publier`; `PUBLISHED` "People can now choose you as Key Guardian with your Authenticator ID." / "Les utilisateurs peuvent maintenant vous choisir comme Gardien de Clés grâce à votre ID d'authentifieur."; other states as §3.
   - **Publish** opens the confirmation of [05 §I OI-26](05-open-issues.md#i-texts-for-the-resolutions) (names the gateway URL; buttons Publish / Cancel). The publish operation is that of [03 §6](03-business-logic.md#6-publication-to-the-gateway) with the OI-27/28/32 rules; it is followed by a full remote check.
   - In `KEYS_INCOMPLETE` the button is replaced by the explanation of OI-28 or OI-32 and the link **Check passphrase** / `Vérifier la phrase secrète`.
4. **Health line** (small, at the bottom): "{n} keys, all usable" / "{n} clés, toutes utilisables", or warning "{m} of {n} private keys are missing" / "{m} clés privées sur {n} sont manquantes". Plus, when `last_backup` has no entry for this uid: "Not backed up yet" / "Pas encore sauvegardé" with **Back up** / `Sauvegarder`.

Error states (`CORRUPTED`, `UNAVAILABLE`) replace the cards with an illustration, the message of §3, and the buttons **Retry** and **Switch authenticator**.

### 5.3 Switch authenticator

Bottom sheet on phones, dialog on wide screens. Title "Switch authenticator" / "Changer d'authentifieur"; when opened by startup detection (§2.2): "Which authenticator do you use?" / "Quel authentifieur utilisez-vous ?".

- One row per candidate location, in the 1.5 order ([02 §3.2](02-ux-and-screens.md#32-location-list--entries-and-ordering)), each with the **result of its probe**: an authenticator ("Alice — ID …c841"), "Empty" / "Vide", "Damaged data" / "Données endommagées", or the 1.5 invalid-location message. The current one is marked "Current" / "Actuel".
- Last rows: **Choose another folder…** / `Choisir un autre dossier…` (folder picker; the chosen folder becomes the custom folder, as in 1.5) and **Rescan** / `Relancer la recherche`.
- On desktop, USB drives are rescanned every 3 seconds while the sheet is open, so plugging a key in makes it appear.
- Tapping an authenticator row: it becomes current (persisted, §2.1), the sheet closes, the dashboard reloads and the remote check runs (§2.3).
- Tapping an empty, valid location: "No authenticator here." with **Create here** and **Restore a backup here** / `Restaurer une sauvegarde ici`, which open the wizard at step 2 of the create path or at step 1 of the restore path, with the location already chosen.
- Probes run on the worker; rows show a placeholder while probing.

---

## 6. Authorization requests

The UI keeps the 1.5 word "authorization request" in help texts, but the navigation label is the shorter **Requests** / `Demandes`.

### 6.1 Requests inbox (tab 2)

- Segmented control: **Pending ({n})** / `En attente ({n})` and **History** / `Historique`. History merges ACCEPTED and REJECTED, newest first, each row with a status chip "Accepted" / "Acceptée" or "Rejected" / "Rejetée".
- Row (whole row tappable, OI-44): description (2 lines, ellipsis), "{n} containers" / "{n} conteneurs" (number of distinct cryptainer uids), received date as relative time, with the absolute date in the tooltip.
- Pull-to-refresh on mobile, Refresh action on desktop; uses the listing of [03 §7.2](03-business-logic.md#72-fetching-and-classifying-requests) with the OI-05 fix. Error messages are those of [02 §6.1](02-ux-and-screens.md#61-list-screen--authorization-requests-authenticator_revelation_request_management) (with the OI-29 addition), shown as an inline banner above the list (with **Retry**) instead of a snackbar; the last list stays visible but greyed.
- Empty states: Pending: "No pending request. You will be asked here when someone needs your approval to decrypt recordings." / "Aucune demande en attente. Vous serez sollicité ici quand quelqu'un aura besoin de votre accord pour déchiffrer des enregistrements." History: "No request handled yet." / "Aucune demande traitée pour l'instant."
- Not published: the tab shows the explanation of the Requests card (§5.2) and a **Publish** button, instead of the gateway error.
- Wide screens: two panes, the detail of the selected request on the right.

### 6.2 Request detail

- Header: description (full), "Received on {date}" / "Reçue le {date}", status chip.
- Summary sentence: "This request asks you to unlock {k} keys for {m} recordings." / "Cette demande vous demande de déverrouiller {k} clés pour {m} enregistrements." (k = symkey decryption requests, m = distinct cryptainers).
- Recordings list: one row per cryptainer: name, "…<uid tail>", number of keys. Each row expands to show the per-key details: concerned authenticator key, decryption status (translated, OI-51), and cryptainer metadata as a key/value list (not a raw dict).
- "Technical details" expander: request uid, requestor uid, response key (`format_keypair_label`), labelled "Requester's response key" / "Clé de réponse du demandeur" (the 1.5 label "Local key for response" was misleading, [02 §6.2](02-ux-and-screens.md#62-detail-screen--authorization-request-details-authenticator_revelation_request_detail)).
- Sticky bottom bar, only for PENDING requests: **Reject** (outlined) and **Accept** (filled, primary). If the request cannot be accepted (OI-03: unsupported algorithm, no key to decrypt), Accept is hidden, the reason is shown above the bar, and Reject stays available.

### 6.3 Accept sheet

- Title "Approve this request" / "Approuver cette demande". Text: "Your passphrase unlocks your keys on this device only; it is never sent." / "Votre phrase secrète déverrouille vos clés sur cet appareil uniquement ; elle n'est jamais envoyée."
- **Hint** shown above the field: "Hint: {hint}" / "Indice : {hint}" (omitted if empty).
- Masked passphrase field, **autofocused**, reveal toggle; Enter submits.
- Buttons **Accept** / `Accepter` (primary) and **Cancel** / `Annuler`.
- While processing: the sheet shows a progress indicator and "Unlocking keys…" / "Déverrouillage des clés…"; Back is ignored.
- Wrong passphrase (`KeyLoadingError`): the sheet **stays open**, the field is selected, and the error under it reads "Wrong passphrase, please try again" / "Phrase secrète incorrecte, veuillez réessayer". Nothing is sent ([03 §7.3](03-business-logic.md#73-accept-the-decryption-algorithm)).
- Success: sheet closes, toast "Request approved" / "Demande approuvée" (only one toast, OI-49), the request moves to History, the badge and the dashboard count update without a new gateway call (local update), then a background refresh confirms.
- Gateway error: snackbar with the human message and **Retry**; the sheet closes, the request stays pending.

### 6.4 Reject

Confirmation sheet/dialog: title "Reject this request?" / "Rejeter cette demande ?", text "The requester will not be able to decrypt these recordings with your keys. This cannot be undone." / "Le demandeur ne pourra pas déchiffrer ces enregistrements avec vos clés. Cette action est irréversible.", buttons **Reject** / `Rejeter` (error colour) and **Cancel** / `Annuler`. Runs on the worker; success toast "Request rejected" / "Demande rejetée", same local update as Accept.

---

## 7. Overflow menu (⋮) and secondary features

Menu items, in this order, with icons: **Check passphrase** / `Vérifier la phrase secrète` · **Back up** / `Sauvegarder` · **Technical details** / `Détails techniques` · divider · **Settings** / `Paramètres` · **Help** / `Aide` · **About** / `À propos` · divider · **Destroy authenticator…** / `Détruire l'authentifieur…` (error colour). **Restore from a backup** / `Restaurer depuis une sauvegarde` (the same text as the wizard card of §5.1) appears only when the current location is empty, which in practice means it is offered from the Switch sheet and the wizard.

| Feature | Behaviour |
|---|---|
| **Check passphrase** | Sheet like the Accept sheet (hint shown, masked autofocused field). Operation of [03 §5](03-business-logic.md#5-passphrase--integrity-check), on the worker. Result inline in the sheet: success "Passphrase correct, all {n} keys can be unlocked." / "Phrase secrète correcte, les {n} clés peuvent être déverrouillées."; failure with the 1.5 detail lines ([02 §3.7](02-ux-and-screens.md#37-check-passphrase--integrity-test)) and **Try again**. |
| **Back up** | Explanation: "The backup contains your keys (protected by your passphrase) and your gateway secret, which gives access to your requests. Keep it somewhere safe, for example on a USB key stored apart." / "La sauvegarde contient vos clés (protégées par votre phrase secrète) et votre secret de passerelle, qui donne accès à vos demandes. Conservez-la en lieu sûr, par exemple sur une clé USB rangée à part." (completes OI-21). Mobile: OS save/share sheet; desktop: save dialog starting in the exports folder. Archive format and name unchanged ([04 §2.4](04-data-and-protocols.md#24-zip-export-archive)). On success: toast "Backup saved" / "Sauvegarde enregistrée" and `last_backup` updated. |
| **Technical details** | Page with: full Authenticator ID (copyable), location type and full path, creation date with time, keypair list (`format_keypair_label`, with missing private keys flagged), gateway URL, remote state with the last check time and the inconsistency details, app version. Replaces the 1.5 information text and Publish report. |
| **Settings** | Full page: **Gateway URL** (https validation, OI-47) with **Test connection** / `Tester la connexion` (calls `get_public_authenticator` for the current uid and reports "Gateway reachable" / "Passerelle joignable" or the error); **Language** (English / Français, applied immediately and persisted); **Check status automatically** / `Vérifier le statut automatiquement` (`auto_status_check`). Changing the URL clears nothing from the cache (it is keyed by URL) and triggers a remote check. |
| **Help** | The help paragraphs of [02](02-ux-and-screens.md) (§3.5, §4.4, §5.4, §6.1), regrouped by topic in one scrollable page, plus a short glossary (Authenticator, Key Guardian, Gateway, Request). |
| **About** | `Authenticator v<version> by Witness Angel` (untranslated, as 1.5), licence, link to the project site. |
| **Destroy authenticator…** | Full page "Danger zone" / "Zone de danger". Text: the 1.5 warning ([02 §3.8](02-ux-and-screens.md#38-destroy)); if the remote state is `PUBLISHED`, an extra line "This authenticator is published: people who chose you as Key Guardian will no longer get your approval." / "Cet authentifieur est publié : les personnes qui vous ont choisi comme Gardien de Clés n'obtiendront plus votre accord."; if `last_backup` has no entry, a **Back up first** / `Sauvegarder d'abord` button. Confirmation field: "Type {owner} to confirm" / "Tapez {owner} pour confirmer" (exact owner name; if the owner is empty, the word `DELETE` / `SUPPRIMER`). Button **Destroy** / `Détruire` enabled only when it matches. Operation with the OI-19 guard, on the worker. Afterwards: config `current_*` keys cleared, detection (§2.2) runs again. |

---

## 8. Feedback, errors, accessibility

- **Toasts** for confirmations of user actions, **inline banners** for screen-level problems (offline, gateway error), **inline field errors** for validation, **dialogs** only for confirmations of irreversible actions (Publish, Reject, Destroy).
- **Unexpected errors:** snackbar "Something went wrong. Please try again." / "Une erreur est survenue. Veuillez réessayer." with a **Details** / `Détails` action that shows the exception class and message (and where the log file is, OI-58). The 1.5 text `Abnormal error caught: …` is no longer shown on its own.
- **Busy states:** crypto operations block input with the spinner overlay (as the reference reimplementation); gateway checks show progress inside the affected card or list only.
- **Accessibility:** contrast ≥ 4.5:1 for text in both themes; status is never conveyed by colour alone (chip text + icon); all inputs have labels; focus order follows reading order; desktop keyboard: Enter submits the focused sheet, Escape = Back (§4), Ctrl+R / F5 = refresh.

---

## 9. Optional features (not required for a first version)

| Feature | Notes |
|---|---|
| **Passphrase suggestion** | "Suggest a passphrase" fills both passphrase fields with 5 random words from a bundled EN or FR word list (≥ 7 776 words, diceware-style), drawn with a CSPRNG, and reveals the field. The user must still tick the step-4 checkbox. |
| **QR code of the Authenticator ID** | In the Share dialog and Technical details: QR code of the canonical UUID string, so that recorder users can scan it. |
| **Batch approval** | In the inbox, select several pending requests and approve them with one passphrase entry; each request is accepted with its own gateway call; a summary lists successes and failures. |
| **Desktop notifications** | When the automatic check finds new pending requests while the app is in the background. |

---

## 10. Changes to the dispositions of 05

| Item | 05 / §J choice | Redesign |
|---|---|---|
| OI-25 | Kept: location and language not persisted | **Persisted** (§2.1): current location + keystore uid, language. |
| OI-43, OI-44 | Back goes up one level; whole rows tappable | Unchanged, generalised to all new screens (§4, §6.1). |
| OI-13 | Masked fields with reveal toggle | Unchanged, plus a confirmation field at creation (§5.1). |
| OI-26, OI-28, OI-32 | Confirmation / refusal dialogs | Confirmation kept; the refusals become explanations on the publication card (§5.2) instead of a dialog after tapping. |
| OI-45 | Desktop-only refresh toast | Dropped: refresh feedback is the progress indicator in the cards on all platforms. |
| OI-47 | https validation at save | Unchanged, plus **Test connection** (§7). |
| OI-49 | One toast after Accept/Reject | Unchanged (§6.3). |
| OI-64 | Destroy disabled for a corrupted authenticator | Unchanged: the `CORRUPTED` state offers Switch, not Destroy. |

---

## 11. Mapping of the 1.5 features

| 1.5 element ([02](02-ux-and-screens.md)) | Redesign |
|---|---|
| Location list and banner (§3.2) | Startup detection (§2.2), location chip, Switch sheet (§5.3) |
| Status strip and information text (§3.3) | Dashboard cards (§5.2), Technical details (§7) |
| Initialize button, Create screen (§4) | Wizard create path (§5.1), "Create here" in the Switch sheet |
| Import (§3.6) | Wizard restore path, "Restore a backup here" |
| Export (§3.6) | ⋮ Back up |
| Check (§3.7) | ⋮ Check passphrase; also offered after a restore and on missing keys |
| Destroy (§3.8) | ⋮ Destroy authenticator… (danger zone) |
| Publish screen (§5) | Publication card + confirmation; report in Technical details |
| Authorizations button, three tabs (§6.1) | Requests tab with badge; Pending / History |
| Request detail, Accept/Reject (§6.2–6.4) | Request detail with sticky actions, Accept sheet with hint and inline errors |
| Refresh icon | Refresh action (dashboard, inbox); automatic checks (§2.3) |
| Globe icon (§8.2) | Settings → Language (persisted); also on wizard step 0 |
| Cog icon, settings panel (§8.1) | ⋮ Settings page |
| Help icons (§3.5, §4.4, §5.4, §6.1) | ⋮ Help page |

## 12. Implementation decisions (reference reimplementation)

The Flet reimplementation (November 2026) had to decide the points below, which the sections above leave open. Another implementation SHOULD follow them, unless the section concerned is amended. The details are in [`flet_reimplementation/SPEC_GAPS.md`](../flet_reimplementation/SPEC_GAPS.md#d-guardian-first-ux-06-openspec-change-guardian-first-ux-november-2026) (§D).

| Topic | Decision |
|---|---|
| Startup with 2 or more authenticators (§2.2) | The switch sheet opens over the splash and cannot be dismissed. If a folder picker replaces it, it is reopened. |
| Stored location now empty (§2.2) | Treated like "nothing stored": every candidate is probed. |
| Stored custom folder missing (§2.2) | Dashboard error "The folder of your authenticator was not found" / "Le dossier de votre authentifieur est introuvable", with **Retry** and **Switch authenticator**, like an unplugged USB key. |
| Last known state when Offline (§2.3, §3) | The state seen during this run if any, else the `status_cache` entry (`published_synced` true → Published, false → Not published, and its `pending_count`). With neither, Offline has no last known state. |
| Confirming refresh after Accept/Reject (§6) | Skipped when `auto_status_check = 0`: the local update stays until a manual refresh. |
| Test connection (§7) | Any gateway answer means "Gateway reachable", including `ExistenceError` (not published) and `AuthenticationError` (published with another secret). With no current authenticator, a random uuid0 is queried. Transport errors use the §8 messages. |
| Back up without a native save dialog (§7) | Web mode, and desktops without a native dialog: the archive goes to the exports folder, as in 1.5, with the toast "Backup saved" / "Sauvegarde enregistrée". |
| Pull-to-refresh (§6.1) | Not available in Flet 1.0. The Refresh action is shown on every platform, plus F5 / Ctrl+R on desktop and web. |
| Key generation progress (§5.1 step 5, §2.3) | Key generation is crypto, so it keeps the blocking overlay; the labelled progress stays visible under it. |
| Destroy confirmation word (§7) | When the authenticator has no owner name, the word to type is `DELETE` / `SUPPRIMER`. |

### 12.1 Texts added during implementation

Some labels have no wording above (validation messages, relative times, error and empty states, technical-details labels, help topics and glossary). The reimplementation wrote them in EN and FR. They are marked `# NEW` in the "guardian-first UX (06)" section of `flet_reimplementation/waflet_components/locale_fr.py`, and a translator should review them. Examples:

| EN | FR |
|---|---|
| Please enter your name | Veuillez saisir votre nom |
| 100 characters maximum | 100 caractères maximum |
| Please enter a passphrase hint | Veuillez saisir un indice de phrase secrète |
| {n} minutes ago · yesterday · on {date} | il y a {n} minutes · hier · le {date} |
| Authenticator destroyed | Authentifieur détruit |
| Select a request to see its details. | Sélectionnez une demande pour en voir le détail. |
| Request ID · Requester ID · Recordings | ID de la demande · ID du demandeur · Enregistrements |
| Gateway URL · Save · Gateway URL saved | URL de la passerelle · Enregistrer · URL de la passerelle enregistrée |
| Last check · Never | Dernière vérification · Jamais |
| Where to restore it · Choose a ZIP archive | Où la restaurer · Choisir une archive ZIP |
| Log file: {path} | Fichier de log : {path} |
