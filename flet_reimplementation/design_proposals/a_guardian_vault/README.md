# Proposal A: "The guardian's vault"

A clickable Flet prototype of the Witness Angel Authenticator, with fake in-memory data. It imports neither
`wacryptolib` nor the app services, and reads or writes no user file.

## The concept in a few lines

The app is **one place**: your vault. Its door is a **dial**, and the dial is the whole status report.

- The ring of the dial is cut into four **wards**, one for each thing that makes an authenticator sound:
  **Keys** (top left), **Passphrase** (top right), **Publication** (bottom left), **Backup** (bottom right).
  A closed ward is a solid arc. An open ward is a row of amber stitches. An unknown ward is an empty track.
- The **heart** of the dial says what the whole thing means for you right now: a green key (all is well), an amber
  key (one step left), an indigo number (that many requests are waiting), a grey unplugged USB sign (the key is not
  connected), a red broken sign (damaged data).
- Under the dial, **one sentence** says the same thing in words ("All is well.", "One step left: publish.",
  "2 requests are waiting for you.").
- Below, **cards that exist only while they are relevant** ("Needs you"). When nothing needs you, there is no card.
- Everything rare (backup, restore, passphrase check, ID, technical details, switch, settings, help, destroy) is
  **inside the vault**: a drawer on a phone, a quiet grid on a wide screen.

| All is well | One step left | Someone is waiting | USB key unplugged |
|---|---|---|---|
| <img src="screenshots/10_home_healthy_400.png" width="200"> | <img src="screenshots/11_home_not_published_400.png" width="200"> | <img src="screenshots/12_home_requests_400.png" width="200"> | <img src="screenshots/13_home_usb_missing_400.png" width="200"> |

![Home on a wide screen, two requests waiting](screenshots/12_home_requests_1280.png)

## Run it

```sh
cd flet_reimplementation/design_proposals/a_guardian_vault
../../.venv/Scripts/python.exe app.py        # serves http://127.0.0.1:8601/  (PORT=8650 to change the port)
```

Open any route of the list below. Resize the window: below 900 px the layout is the phone one, above it is the wide
one. Every passphrase prompt accepts any text of 8 characters or more; anything shorter is "wrong".

Files: `app.py` (screens and routing), `kit.py` (the design kit, with the dial drawn on a canvas), `fake_data.py`
(scenarios), `assets/fonts/` (DM Serif Display, SIL Open Font License, bundled), `tools/` (screenshot scripts).

## Navigation model

There is **no tab bar, no navigation rail, no ⋮ menu**. There are three kinds of surface:

1. **The vault (home).** The dial, the sentence, the four ward chips, then the contextual cards.
2. **Sheets** for short tasks, opened over the place you are in: keyring, publish, back up, check passphrase,
   approve, reject, Authenticator ID. A sheet is a bottom sheet on a phone and a centred dialog on a wide screen.
3. **Rooms** for things you read or fill at length: requests, one request, settings, technical details, help,
   restore, danger zone. A room has a back arrow, and on a phone a **miniature of the dial** in its top right corner:
   it shows the live status and is the way back to the vault.

How you get around:

| From | Gesture | To |
|---|---|---|
| The pill at the top of the vault (name + place) | tap | **Keyring**: every place an authenticator can live |
| A ward chip (Keys, Passphrase, Publication, Backup) | tap | The task that closes this ward (details, check, publish or ID, backup) |
| A "Needs you" card | its button | The task itself (review, publish, back up, check, retry, use the other authenticator) |
| "Inside the vault" (handle at the bottom on a phone, grid on a wide screen) | tap | Rare actions, grouped: Safekeeping, Identity & keyring, App, and the danger zone last |
| Mini dial, back arrow, or the close button of a sheet | tap | Back to the vault |

On a wide screen the vault never leaves: it stays as a slab on the left and the rooms open on the right.

![Request detail on a wide screen](screenshots/21_request_detail_1280.png)

## How actions are presented

- **By relevance, not by inventory.** A card appears when its subject needs you and disappears once handled:
  a waiting request (indigo), "Publish your authenticator" (amber, filled), "Never backed up" and "Still remember
  your passphrase?" (quiet reminders with a "Not now"), "Another authenticator is available" when the USB key is
  missing. There is never a greyed button on the home.
- **One primary action per state**, coloured like the heart of the dial, so the eye goes from the dial to the button.
- **Rare actions are stored, not hidden.** "Inside the vault" always shows its content summary ("Backup, passphrase,
  ID, settings, help") and every tile carries its own status line ("Last one: 19 Nov 2026", "Not checked for
  7 months"), so the drawer is also a second, textual reading of the status.
- **Destroy is last, alone, red-outlined, and a full room**: what is lost, a "Back up first" card when no backup
  exists, and the owner name to type before the button wakes up.
- **The wizard closes wards.** Each step of the creation wizard lights one ward of a small dial in the header. The
  wizard does not end on a "done" page: it ends **in the vault itself**, greeting the new guardian with the two wards
  still open (publish, back up) as the next two cards.

| Wizard, passphrase errors | Approve, with the hint | Keyring | Inside the vault | Danger zone |
|---|---|---|---|---|
| <img src="screenshots/05_wizard_passphrase_errors_400.png" width="160"> | <img src="screenshots/22_request_accept_400.png" width="160"> | <img src="screenshots/19_keyring_empty_place_400.png" width="160"> | <img src="screenshots/17_inside_the_vault_400.png" width="160"> | <img src="screenshots/41_danger_zone_400.png" width="160"> |

## How status is communicated

| Channel | What it carries |
|---|---|
| **Shape** of each ward | solid arc = closed, five stitches = open (to do), empty track = unknown (USB absent, offline) |
| **Heart** of the dial | icon or number: key, request count, USB-off, broken |
| **Colour** | green = sound, amber = a step is left, indigo = somebody waits, grey = cannot know, red = damaged or destructive |
| **Motion** | the halo breathes slowly when calm and "knocks" faster when a request waits |
| **One sentence** | the plain-language verdict, with one line of explanation |
| **Ward chips** | label + value + icon, for whoever does not read shapes: "Passphrase, checked 12 days ago" |
| **Mini dial** | the same dial at 38 px in every room, and one per row in the keyring: you compare authenticators at a glance |

Colour is never alone: every colour has a shape (solid or stitched), an icon (check or warning) and a text.

## Mapping to the needs of `specifications/06-ux-redesign.md`

| Need of 06 | Answer here |
|---|---|
| P1, principle 1: one current authenticator, the location is an attribute | The pill at the top: "Alice Martin, on this device". Locations live in the keyring only. |
| P2: remembered location; USB absent at launch | "Your USB key is not connected. Nothing is lost." with Retry, Switch, and a card for the other authenticator. |
| P3, principle 3: primary up front, rare and dangerous apart | Cards for what matters now; the vault drawer for the rest; destroy last and in its own room. |
| P4: publication state always visible | It is a quarter of the dial, a chip, the headline and a card until done. |
| P5: requests up front with a count | The count is the heart of the dial; the first card is a waiting request with "Review" and "See all". |
| P6: hint in the accept sheet, sheet stays open on a wrong passphrase | Same: hint above the field, error under it, sheet stays. |
| P7: guided creation, confirmation field, next steps | Four steps (where, name, passphrase with all inline errors and "Suggest one", promise), forging, then the home with its two open wards. |
| P8, principle 5: plain language first | Technical data only in "Technical details" (room) and in the expanders of a request. |
| P9: language and settings | Language toggle on the welcome screen and in Settings; `/fr` prefix in the prototype. |
| §3 state model | READY, NOT_PUBLISHED, PUBLISHED, OFFLINE, UNAVAILABLE, CORRUPTED are prototyped as dial states. |
| §5.3 switch, with probe results | The keyring: each place with its own mini dial; an empty place offers "Create here" / "Restore a backup here". |
| §6 requests | Waiting requests as cards, answered ones as a history list; detail with summary sentence, recordings, expanders, sticky Reject / Approve. |
| §7 secondary features | Check passphrase, back up, restore, technical details, settings (gateway + test, language, automatic checks), help with a glossary, about, danger zone. |
| §8 accessibility | Text + icon behind every colour, tooltips on icon-only controls, large touch targets (icon buttons are 44 px here; 48 in a real build), texts of the spec reused where they exist. |
| §9 options | Passphrase suggestion and QR code of the ID are in. |

### Deliberate departures, and why

| 06 says | Here | Why |
|---|---|---|
| Two tabs (My authenticator, Requests) with a bottom bar or rail | No navigation bar at all | A guardian has one object and, most days, nothing to do. A bar gives permanent weight to a mostly empty inbox; here the requests come to the home when they exist. |
| A dashboard of four cards read top to bottom | One hero that is read in a second, cards only for exceptions | "Is everything OK?" is the question of 95 % of the launches; it deserves a glance, not a reading. |
| ⋮ overflow menu | A named place, "Inside the vault", with status lines | A menu hides and has no memory; a drawer with a name and a summary is learnt once and found again. |
| Material 3, seed Blue 900, light and dark themes | A warm paper background, a dark slab for the vault, a serif for the verdicts | Calm and trust rather than "admin tool"; the dark slab makes the dial glow in both ambiances. A full dark theme is still to do. |
| No notion of "passphrase checked recently" | A fourth ward and a gentle reminder after months | The worst failure of a guardian is a forgotten passphrase discovered on the day of a request. Rehearsing it is cheap. This needs one new stored date. |
| Wizard step 6 "Ready" with three cards | The wizard lands on the home | One screen less, and the user learns the home at the moment it has the most to say. |
| Backup "not backed up yet" on a small health line | Backup is a ward of the dial | Losing the device without a backup is as fatal as losing the passphrase; it gets the same rank. |
| Inbox with Pending / History segments, two panes when wide | One room: waiting requests as cards, answered ones as a quiet list (below on a phone, beside when wide); the vault slab is the left pane | With a handful of requests in a lifetime, a segmented control is one more thing to understand. |

## Trade-offs and risks

- **A vocabulary to learn** (dial, wards, vault, keyring). Mitigations: the sentence and the chips always say it in
  plain words, the help room opens on "How to read the dial", and the app works for somebody who never decodes the ring.
- **The hero is tall.** On a 400 x 860 phone it takes about 60 % of the screen; with two or more cards the second one
  is under the fold (see `11_home_not_published_400.png`). The most important card is always first.
- **Rare actions are one tap deeper on a phone** (drawer, then tile) than with a ⋮ menu of the same depth but smaller
  targets; on a wide screen they are on the home.
- **Custom drawing and custom overlays.** The dial is a canvas and the sheets are in-page layers (so that each has a
  URL and both layouts share one code path), not stock Material bottom sheets. Screen-reader semantics, focus
  trapping, Escape and the Android back button must be added by hand in a real implementation.
- **The motion is light** (a breathing halo). It must follow the OS "reduce motion" setting; the prototype does not.
- **Four wards is a fixed budget.** Out-of-sync keys, a foreign gateway secret or missing private keys must be mapped
  onto the Publication and Keys wards (red arc + card); these states are designed in principle but not prototyped.
- **French is longer.** In the wide grid, tile texts are kept on one line with an ellipsis and shorter captions.
- **The "passphrase checked" ward** needs a new stored date and a threshold to agree on (the prototype says 6 months).

Not prototyped: the "checking…" transient state, OUT_OF_SYNC / FOREIGN_SECRET / NO_SECRET / KEYS_INCOMPLETE, batch
approval, desktop notifications, real file and folder pickers, the failure branches of creation and restore, a dark theme.

## Routes

Prefix any route with `/fr` for French (for example `/fr/state/requests`).

| Route | Screen |
|---|---|
| `/` | Home, healthy and published |
| `/state/<name>` | Home in a given scenario: `healthy`, `not-published`, `requests`, `one-request`, `usb-missing`, `offline`, `reminders`, `damaged` |
| `/welcome`, `/welcome/existing` | First launch; "I already have one" |
| `/wizard/where`, `/wizard/name`, `/wizard/passphrase`, `/wizard/passphrase-errors`, `/wizard/promise`, `/wizard/forging`, `/wizard/ready` | Creation wizard |
| `/vault` | "Inside the vault" drawer (phone); on a wide screen the tiles are on the home |
| `/keyring`, `/keyring/usb_f` | Switch authenticator; an empty place expanded |
| `/requests`, `/requests/<id>` | Requests; one request (1 and 2 are waiting, 3 and 5 approved, 4 rejected) |
| `/requests/<id>/accept`, `/requests/<id>/accept-wrong`, `/requests/<id>/reject` | Approve sheet, wrong passphrase, reject confirmation |
| `/check`, `/check/ok`, `/check/wrong` | Check my passphrase |
| `/publish`, `/backup`, `/share` | Publish confirmation, make a backup, my Authenticator ID |
| `/restore`, `/restore/done` | Restore a backup |
| `/details`, `/settings`, `/help`, `/danger` | Technical details, settings, help and glossary, danger zone |

## Screenshots

Taken with `tools/take_screenshots.py` (headless Chrome through `tools/cdp_shot.py`), at 400 x 860 and 1280 x 800,
device scale 2. To retake them: `sh tools/restart_server.sh`, then
`../../.venv/Scripts/python.exe tools/take_screenshots.py [name-filter ...]`.

| Screen or state | Route | 400 | 1280 |
|---|---|---|---|
| Welcome (first launch) | `/welcome` | [01_welcome_400.png](screenshots/01_welcome_400.png) | [01_welcome_1280.png](screenshots/01_welcome_1280.png) |
| Wizard 1: where to keep it | `/wizard/where` | [02_wizard_where_400.png](screenshots/02_wizard_where_400.png) | |
| Wizard 2: your name | `/wizard/name` | [03_wizard_name_400.png](screenshots/03_wizard_name_400.png) | |
| Wizard 3: passphrase | `/wizard/passphrase` | [04_wizard_passphrase_400.png](screenshots/04_wizard_passphrase_400.png) | |
| Wizard 3: validation errors | `/wizard/passphrase-errors` | [05_wizard_passphrase_errors_400.png](screenshots/05_wizard_passphrase_errors_400.png) | [05_wizard_passphrase_errors_1280.png](screenshots/05_wizard_passphrase_errors_1280.png) |
| Wizard 4: the promise | `/wizard/promise` | [06_wizard_promise_400.png](screenshots/06_wizard_promise_400.png) | |
| Wizard: forging the keys | `/wizard/forging` | [07_wizard_forging_400.png](screenshots/07_wizard_forging_400.png) | |
| Wizard end: the home greets you | `/wizard/ready` | [08_wizard_ready_400.png](screenshots/08_wizard_ready_400.png) | [08_wizard_ready_1280.png](screenshots/08_wizard_ready_1280.png) |
| Home: healthy and published | `/` | [10_home_healthy_400.png](screenshots/10_home_healthy_400.png) | [10_home_healthy_1280.png](screenshots/10_home_healthy_1280.png) |
| Home: not yet published | `/state/not-published` | [11_home_not_published_400.png](screenshots/11_home_not_published_400.png) | [11_home_not_published_1280.png](screenshots/11_home_not_published_1280.png) |
| Home: requests waiting | `/state/requests` | [12_home_requests_400.png](screenshots/12_home_requests_400.png) | [12_home_requests_1280.png](screenshots/12_home_requests_1280.png) |
| Home: USB key not connected | `/state/usb-missing` | [13_home_usb_missing_400.png](screenshots/13_home_usb_missing_400.png) | [13_home_usb_missing_1280.png](screenshots/13_home_usb_missing_1280.png) |
| Home: gateway unreachable | `/state/offline` | [14_home_offline_400.png](screenshots/14_home_offline_400.png) | |
| Home: reminders (backup, passphrase) | `/state/reminders` | [15_home_reminders_400.png](screenshots/15_home_reminders_400.png) | [15_home_reminders_1280.png](screenshots/15_home_reminders_1280.png) |
| Home: damaged data | `/state/damaged` | [16_home_damaged_400.png](screenshots/16_home_damaged_400.png) | |
| Inside the vault (rare actions) | `/vault` | [17_inside_the_vault_400.png](screenshots/17_inside_the_vault_400.png) | |
| Keyring: switch authenticator | `/keyring` | [18_keyring_400.png](screenshots/18_keyring_400.png) | [18_keyring_1280.png](screenshots/18_keyring_1280.png) |
| Keyring: an empty USB key | `/keyring/usb_f` | [19_keyring_empty_place_400.png](screenshots/19_keyring_empty_place_400.png) | |
| Requests | `/requests` | [20_requests_400.png](screenshots/20_requests_400.png) | [20_requests_1280.png](screenshots/20_requests_1280.png) |
| Request detail | `/requests/1` | [21_request_detail_400.png](screenshots/21_request_detail_400.png) | [21_request_detail_1280.png](screenshots/21_request_detail_1280.png) |
| Approve: passphrase prompt | `/requests/1/accept` | [22_request_accept_400.png](screenshots/22_request_accept_400.png) | |
| Approve: wrong passphrase | `/requests/1/accept-wrong` | [23_request_accept_wrong_400.png](screenshots/23_request_accept_wrong_400.png) | [23_request_accept_wrong_1280.png](screenshots/23_request_accept_wrong_1280.png) |
| Reject confirmation | `/requests/1/reject` | [24_request_reject_400.png](screenshots/24_request_reject_400.png) | |
| A request already answered | `/requests/3` | [25_request_answered_400.png](screenshots/25_request_answered_400.png) | |
| Check my passphrase | `/check` | [30_check_passphrase_400.png](screenshots/30_check_passphrase_400.png) | |
| Check my passphrase: correct | `/check/ok` | [31_check_passphrase_ok_400.png](screenshots/31_check_passphrase_ok_400.png) | |
| Publish confirmation | `/publish` | [32_publish_confirmation_400.png](screenshots/32_publish_confirmation_400.png) | [32_publish_confirmation_1280.png](screenshots/32_publish_confirmation_1280.png) |
| Make a backup (export) | `/backup` | [33_backup_export_400.png](screenshots/33_backup_export_400.png) | [33_backup_export_1280.png](screenshots/33_backup_export_1280.png) |
| Restore a backup (import) | `/restore` | [34_restore_import_400.png](screenshots/34_restore_import_400.png) | |
| My Authenticator ID (copy, share, QR) | `/share` | [35_authenticator_id_400.png](screenshots/35_authenticator_id_400.png) | |
| Technical details | `/details` | [36_technical_details_400.png](screenshots/36_technical_details_400.png) | |
| Settings | `/settings` | [40_settings_400.png](screenshots/40_settings_400.png) | [40_settings_1280.png](screenshots/40_settings_1280.png) |
| Danger zone (destroy) | `/danger` | [41_danger_zone_400.png](screenshots/41_danger_zone_400.png) | [41_danger_zone_1280.png](screenshots/41_danger_zone_1280.png) |
| Help and glossary | `/help` | [42_help_400.png](screenshots/42_help_400.png) | [42_help_1280.png](screenshots/42_help_1280.png) |
| French: home with requests | `/fr/state/requests` | [50_home_requests_fr_400.png](screenshots/50_home_requests_fr_400.png) | [50_home_requests_fr_1280.png](screenshots/50_home_requests_fr_1280.png) |
| French: wizard errors | `/fr/wizard/passphrase-errors` | [51_wizard_passphrase_errors_fr_400.png](screenshots/51_wizard_passphrase_errors_fr_400.png) | |
| French: welcome | `/fr/welcome` | [52_welcome_fr_400.png](screenshots/52_welcome_fr_400.png) | |

![Home with reminders, wide](screenshots/15_home_reminders_1280.png)

![French home with requests, wide](screenshots/50_home_requests_fr_1280.png)
