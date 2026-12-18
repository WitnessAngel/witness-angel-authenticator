# Proposal E: "Wallet pass"

A clickable Flet prototype of the Witness Angel Authenticator for **phones in portrait** (360 to 430 px wide), with
fake in-memory data. It imports neither `wacryptolib` nor the app services, and reads or writes no user file
(nothing under `~/.witnessangel`).

## The concept in a few lines

The app is a **wallet**, and each authenticator is a **pass** in it, like a bank card or a boarding pass in a phone
wallet app.

- **A card per authenticator.** The phone storage, each USB key, a folder: each is a coloured plastic card with the
  owner's name, where it lives, a status chip (Published / Not published / Not connected / Offline), when the
  passphrase was last checked, its key count and the tail of its ID printed like a card number.
- **The stack is the home screen.** Cards overlap; each tucked card still shows its 64 px header (owner, place,
  status), the front card shows everything. A red badge on a card counts its pending requests.
- **Tap a card to bring it forward**: it opens on its own screen with its one next step and its few actions; the
  other cards stay tucked at the bottom edge, so switching is one tap away.
- **Flip it** (tap the card, swipe it, or the visible "Flip card" button) to see the technical side: magnetic
  stripe, the passphrase hint on the signature strip, the full authenticator ID, gateway state, then the key pairs
  and the storage path.
- **A USB key that is not plugged in is a ghost card**: dashed outline, no colour, "Not connected", "Last seen 3 days
  ago". The wallet remembers its name and ID only, never a secret.
- **Requests are paper tickets, not plastic.** A revelation request arrives as a cream paper slip *above* the
  wallet, with the colour of the card it is addressed to on its edge. Opening it starts a deliberate, full-screen
  three-step flow: **Review → Unlock (passphrase) → Confirm**, then a stamped receipt.
- **The empty wallet invites the first card**: a dashed slot "Your first Guardian card · Tap to create it". The
  creation wizard then *prints* the card: a blank card at the top of every step fills in as the user answers
  (name, place, passphrase set), and the final card gets its colour.

| Requests pending | Healthy | Not published | USB key missing |
|---|---|---|---|
| <img src="screenshots/11_wallet_requests_pending_390.png" width="190"> | <img src="screenshots/12_wallet_healthy_390.png" width="190"> | <img src="screenshots/13_wallet_not_published_390.png" width="190"> | <img src="screenshots/14_wallet_usb_missing_390.png" width="190"> |

| Card brought forward | Its back | A request, step 1 | Empty wallet |
|---|---|---|---|
| <img src="screenshots/16_card_front_390.png" width="190"> | <img src="screenshots/17_card_back_390.png" width="190"> | <img src="screenshots/33_request_review_390.png" width="190"> | <img src="screenshots/01_welcome_empty_wallet_390.png" width="190"> |

## Run it

```sh
cd flet_reimplementation/design_proposals/e_mobile_wallet
../../.venv/Scripts/python.exe app.py            # serves http://127.0.0.1:8605/ and opens a browser tab
sh tools/restart.sh                              # same, in the background, no tab; stops itself after 30 min
../../.venv/Scripts/python.exe tools/take_screenshots.py [OUT_DIR] [WAIT] [NAME_FILTER]   # server must run
```

Open it in a phone-sized window (or the browser's device toolbar). A wider window gets a centred 430 px column.
`PORT=8650` changes the port. **Prototype rule for passphrase prompts:** any text of 4 characters or more is
"correct", except the word `wrong`.

Every screen and state has a URL: `[/en|/fr][/state/<scenario>]/<screen>[/…]`.

- Scenarios: `full` (default: phone card + USB card + ghost USB card, 3 requests), `empty` (first launch),
  `healthy`, `not-published`, `usb-missing`, `offline`.
- Screens: `/` (wallet), `welcome`, `wizard/{where,name,passphrase[/errors|/keyboard],hint,promise,printing,ready}`,
  `card/<id>[/back|/present|/check[/ok|/wrong|/keyboard]|/publish|/backup[/done]|/destroy[/armed]]` with ids
  `phone`, `usb-a`, `usb-b` (ghost), `new` (just created), `requests[/history]`,
  `requests/<id>[/passphrase[/wrong|/keyboard]|/confirm|/done|/reject|/rejected]` with ids `1`, `2`, `3` (pending)
  and `8`, `9` (answered), `add`, `restore[/where|/done]`, `settings`, `help`.
- A URL typed in the address bar is a *deep link*: earlier answers are pre-filled so the screen is shown in a
  meaningful state (for example `wizard/hint` arrives with a name and a valid passphrase). Taps inside the app keep
  what was really typed.

## Navigation model

There is **no tab bar and no menu**. The wallet is the only "home"; everything else is a full-screen page that
returns to it.

```
Empty wallet ──► Creation wizard (5 steps) ──► Printing ──► Card ready ──► Wallet
                └► Restore (choose ZIP ► where) ──────────────────────────► Wallet
Wallet ─┬─ request ticket ──► Review ──► Unlock ──► Confirm ──► Receipt (Next request / Back to wallet)
        │                       └──► Reject? ──► Receipt
        ├─ "See all" ──► Requests (Waiting · n | Answered · n) ──► Review / stamped ticket
        ├─ a card ──► Card brought forward ─┬─ flip ──► Card back (technical side)
        │                                    ├─ next step (Review / Publish / Back up / Retry)
        │                                    ├─ Show my Guardian ID · Check my passphrase · Back up this card
        │                                    ├─ Destroy this card… (danger zone)
        │                                    └─ the other cards, tucked at the bottom ──► that card
        ├─ (+) ──► Add a card: create · restore · found nearby · another folder · rescan
        ├─ (⚙) ──► Settings ──► Help
        └─ "How Key Guardian cards work" ──► Help
```

- **Two depths only.** Wallet → card or request list → a full-screen task. Every task screen has Back (←, top left)
  and/or Close (✕, top right) as 48 px targets; flows show "Step n of 3 · Unlock" under segments.
- **"Current authenticator" is the front card.** Tapping a card brings it to the front of the wallet and keeps it
  there (06's persisted current location). The other cards remain visible, so the "switch authenticator" sheet of
  06 §5.3 is not needed: the stack *is* the switcher, and a request count on a back card is never hidden.
- **The wizard and the decision flow hide everything else** (no Back while the keys are "printed").

## How actions are presented

- **One next step per card, as a slip under the card**, by priority: requests waiting (a paper slip with Review),
  USB key not connected (Retry), offline (Retry), not published (Publish), not backed up (Back up), else "All good,
  nothing to do". Above the stack, the wallet shows the most urgent of them: the request tickets, else the front
  card's USB or publication slip, else "Nothing is waiting for you".
- **Three quiet rows** for the regular actions of a card: Show my Guardian ID (QR code, copy, share), Check my
  passphrase (with the date of the last check), Back up this card (with the date of the last backup).
- **Destroy is a red text link** below the rows, not a button, and opens a separate danger-zone page: what will be
  lost in red bullets, "Back up first" if there is no backup, the owner name to type, a disabled button with its
  reason ("Type the name exactly to enable the button"), and "Keep my card" as the large alternative.
- **The decision flow is one task per screen.** Review shows the whole ticket (what, from whom, which card, which
  recordings, technical details folded) with `Reject` (outlined, red) and `Continue` (filled). Unlock keeps the card
  and a one-line summary of the request in sight, shows the hint above the field, and says "it is never sent".
  Confirm repeats *who gets access to what with which card*, says "This cannot be undone", and only then offers a
  green "Approve request" next to "Cancel, send nothing". Reject needs no passphrase but has its own confirmation.
- **Receipts are stamped.** An approved or rejected ticket gets an APPROVED / REJECTED rubber stamp, and the receipt
  offers "Next request (n)" when more are waiting.
- **The pass becomes a scanner pass**: "Show my Guardian ID" displays a white ticket with a QR code and the full ID,
  with Copy and Share (the system sheet), as a boarding pass would.

## How status is communicated

- **On the card itself**, always in the visible header strip: a chip with icon + word (✓ Published, ! Not
  published, ⟂ Not connected, Offline), never colour alone. The footer of the card says "Passphrase checked 12 days
  ago" (or "Last seen 3 days ago" on a ghost card).
- **Badges**: a red count on the corner of a card (pending requests for that card), the count next to "Waiting for
  your decision", the counts in the request tabs. Requests of an unplugged card are not counted (they cannot be
  answered) and the ghost card says how many were waiting when it was last seen.
- **Material metaphors**: plastic = what you own (cards), paper = what others ask of you (tickets), dashed outline
  = absent (ghost card, empty slot), stamp = decided. Each card's colour is derived from its ID, so it is the same on
  every device and recognisable on the ticket edge and in "for ▬ Alice Martin".
- **Freshness**: "Checked just now · api.witnessangel.com" under the stack, with a Refresh button; offline switches
  it to "Showing what was known 2 hours ago" and a grey "Can't reach the gateway · Retry" slip.

## Mobile-specific choices

- **Touch targets**: every button, row and icon button is ≥ 48 px (primary buttons 54 px, rows ≥ 62 px); a tucked
  card strip is 64 px tall, a card at the bottom pile 48 px. Primary actions sit in a bar pinned at the bottom,
  within thumb reach; Back/Close stay at the top as on Android and iOS.
- **Keyboard during passphrase entry**: the bottom bar is pinned to the bottom of the *visible* area, so when the
  keyboard opens the button rides on top of it and the body (card, summary, hint, field) scrolls above. The `…/keyboard`
  routes draw a simulated keyboard to prove the layout at 360 × 780 (shots 06 and 36). Fields are autofocused when
  reached by a tap, Enter submits, a wrong passphrase keeps the screen, puts the error under the field and refocuses
  it; the hint stays in view.
- **Safe areas**: every screen is wrapped in `SafeArea`; nothing is drawn under the status bar or the gesture bar,
  and the bottom bar has 16 px of extra padding.
- **Gestures always have a visible twin**: flip = tap or horizontal swipe on the card *and* a "Flip card" button;
  switching cards = tap a tucked card *and* tap a strip of the bottom pile; Back = the system back gesture *and* the
  ← button. No long-press, no swipe-to-dismiss on tickets (a decision must be deliberate).
- **Portrait only, one column**: wider windows get a centred 430 px column on black, nothing re-flows.
- **Long strings**: owner names, places and file names are single-line with ellipsis on cards; the French wording was
  checked at 360 px (shots 50 to 57).

## How it maps to `specifications/06-ux-redesign.md`

| Need in 06 | In this proposal |
|---|---|
| P1 home is a location picker; principle 1 "one current authenticator, always visible" | The home is the wallet; the current authenticator is the front card, its location printed on it ("On this phone", "USB key · KINGSTON") |
| P2 location not persisted; §2.2 detection | Tapping a card brings it forward and keeps it there; known USB keys stay as ghost cards (`UNAVAILABLE`) |
| P3 seven buttons, danger next to main actions; principle 3 | One next-step slip, three quiet rows, Destroy as a red link opening its own page |
| P4 publication invisible | "Published / Not published" chip on every card header, an amber slip with Publish |
| P5 requests two taps deep, no counter | Requests are the first thing on the wallet, as tickets, with badges on the cards; one tap to Review |
| P6 no hint on accept, dialog closes on error; §6.3 | Unlock is a full screen with the hint above the field; a wrong passphrase stays, with the error under the field |
| P7 no guidance at first launch or after creation; §5.1 | Empty wallet with a "first card" slot; 5-step wizard with confirmation field, live counter, hint, promise; "Card ready" offers Publish it / Make a backup / Later |
| P8 technical data by default; principle 5 | Technical data lives on the **back of the card** and in "Technical details" folds on tickets |
| P9 language not persisted; §7 settings | EN/FR switch on the welcome screen and in Settings |
| §3 state model | Drawn: `NONE`, `READY`, `UNAVAILABLE`, `NOT_PUBLISHED`, `PUBLISHED`, `OFFLINE`, plus "being created". Not drawn: `CHECKING` (the chip would show a spinner and "Checking…"), `OUT_OF_SYNC` / `FOREIGN_SECRET` / `NO_SECRET` (red chip + explanation slip), `KEYS_INCOMPLETE` / `CORRUPTED` (a "cracked" card with a red slip) |
| §5.1 wizard texts and validations | Same texts and rules (name ≤ 100, passphrase 20–100 and confirmed, hint required and not containing the passphrase), errors under the fields, disabled Continue with its reason |
| §5.3 switch authenticator, "Choose another folder…", "Rescan", empty location → create / restore here | The stack and the bottom pile switch; "Add a card" lists what was found nearby, Choose another folder…, Rescan, and an empty USB key → create here |
| §6.1 – 6.4 inbox, detail, accept, reject | Requests page (Waiting · n / Answered · n), ticket = detail, Unlock + Confirm = accept, Reject confirmation; same texts |
| §7 check passphrase, back up, restore, technical details, settings, help, danger zone | Card rows, restore from the empty wallet or "Add a card", back of the card, Settings, Help + glossary, danger zone as in 06 |

### Deliberate departures, and why

| 06 says | Here | Why |
|---|---|---|
| Two tabs (My authenticator, Requests) and a ⋮ menu | No tab bar, no menu: a wallet, cards and tickets | Fewer places to look: requests are *on* the home screen, rare actions are *on* the card they concern |
| One current authenticator, a "Switch authenticator" sheet | All authenticators visible as a stack, the current one in front | A guardian with a phone card and a USB card sees both, and a request waiting on the other one |
| Accept is a bottom sheet (passphrase + Accept) | Three full screens: Review → Unlock → Confirm | Approving gives away keys and cannot be undone: a second look *after* unlocking ("Nothing has left this phone yet") costs one tap and prevents mistakes; on a phone a sheet over a long ticket fights with the keyboard |
| Check passphrase and Back up in the ⋮ menu | Rows on the card, with "last checked" / "last backup" dates; "Passphrase checked 12 days ago" printed on the card face | The two real failure modes (forgotten passphrase, lost device) deserve to be seen |
| Technical details is a page from the menu | It is the back of the card | The metaphor explains why it is there and keeps it one gesture away |
| Material 3, Blue 900 seed, light and dark | Dark wallet, coloured passes, cream paper tickets; Barlow + IBM Plex Mono | The physical-wallet look carries the meaning (plastic / paper / ghost / stamp); only the dark theme is drawn |
| Wide screens: navigation rail, two panes | Portrait phone only, a centred column on wide windows | This proposal is deliberately mobile-first; a desktop layout would put the stack on the left and the card or ticket on the right |

## Trade-offs and risks

- **The metaphor must be learned once.** "Card" means authenticator here; people who never used a phone wallet may
  not guess that a tucked card is tappable. The header strips are large and labelled, and the help explains it.
- **Many cards make a tall stack.** 64 px per tucked card works up to 4–5 cards; beyond that the stack would need a
  "fanned" mode or a list. Most guardians have one or two.
- **Colour from the ID** is pleasant but not chosen by the user, and two cards can get similar colours; the owner
  name and place are always printed, so colour is never the only way to tell them apart.
- **Three screens to approve** is slower than a sheet for a guardian who answers many requests a day; "Next
  request (n)" on the receipt limits the cost.
- **A ghost card needs a remembered list of authenticators** (owner + uid per USB key, no secret), a new config key
  that 06 does not have; it can be switched off in Settings.
- **To build**: a card widget (gradient, art, header strip), the overlapping stack with hit testing on 64 px strips,
  a flip animation, the paper ticket and its tear line, the pinned bottom bar that follows the keyboard.
- **Prototype limits**: no real gesture physics (the flip is a scale animation; no swipe on the stack), no light
  theme, no `CHECKING` animation, no real file pickers or share sheet, dates are fixed, the keyboard is drawn.

## Screenshots

All at device scale 2. 390 px shots are 390 × 844; the main screens are also at 360 × 780.

| # | Screen / state | Route | Files (390 · 360) |
|---|---|---|---|
| 01 | welcome empty wallet | `/welcome` | [390](screenshots/01_welcome_empty_wallet_390.png) · [360](screenshots/01_welcome_empty_wallet_360.png) |
| 02 | wizard where | `/state/empty/wizard/where` | [390](screenshots/02_wizard_where_390.png) |
| 03 | wizard name | `/state/empty/wizard/name` | [390](screenshots/03_wizard_name_390.png) |
| 04 | wizard passphrase | `/state/empty/wizard/passphrase` | [390](screenshots/04_wizard_passphrase_390.png) |
| 05 | wizard passphrase errors | `/state/empty/wizard/passphrase/errors` | [390](screenshots/05_wizard_passphrase_errors_390.png) · [360](screenshots/05_wizard_passphrase_errors_360.png) |
| 06 | wizard passphrase keyboard | `/state/empty/wizard/passphrase/keyboard` | [390](screenshots/06_wizard_passphrase_keyboard_390.png) · [360](screenshots/06_wizard_passphrase_keyboard_360.png) |
| 07 | wizard hint | `/state/empty/wizard/hint` | [390](screenshots/07_wizard_hint_390.png) |
| 08 | wizard promise | `/state/empty/wizard/promise` | [390](screenshots/08_wizard_promise_390.png) |
| 09 | wizard printing | `/state/empty/wizard/printing` | [390](screenshots/09_wizard_printing_390.png) |
| 10 | wizard ready | `/state/empty/wizard/ready` | [390](screenshots/10_wizard_ready_390.png) |
| 11 | wallet requests pending | `/` | [390](screenshots/11_wallet_requests_pending_390.png) · [360](screenshots/11_wallet_requests_pending_360.png) |
| 12 | wallet healthy | `/state/healthy` | [390](screenshots/12_wallet_healthy_390.png) · [360](screenshots/12_wallet_healthy_360.png) |
| 13 | wallet not published | `/state/not-published` | [390](screenshots/13_wallet_not_published_390.png) · [360](screenshots/13_wallet_not_published_360.png) |
| 14 | wallet usb missing | `/state/usb-missing` | [390](screenshots/14_wallet_usb_missing_390.png) · [360](screenshots/14_wallet_usb_missing_360.png) |
| 15 | wallet offline | `/state/offline` | [390](screenshots/15_wallet_offline_390.png) |
| 16 | card front | `/card/phone` | [390](screenshots/16_card_front_390.png) · [360](screenshots/16_card_front_360.png) |
| 17 | card back | `/card/phone/back` | [390](screenshots/17_card_back_390.png) · [360](screenshots/17_card_back_360.png) |
| 18 | card switch to usb | `/card/usb-a` | [390](screenshots/18_card_switch_to_usb_390.png) |
| 19 | card ghost usb | `/card/usb-b` | [390](screenshots/19_card_ghost_usb_390.png) |
| 20 | card not published | `/state/not-published/card/phone` | [390](screenshots/20_card_not_published_390.png) |
| 21 | present id | `/card/phone/present` | [390](screenshots/21_present_id_390.png) · [360](screenshots/21_present_id_360.png) |
| 22 | check passphrase | `/card/phone/check` | [390](screenshots/22_check_passphrase_390.png) |
| 23 | check passphrase ok | `/card/phone/check/ok` | [390](screenshots/23_check_passphrase_ok_390.png) |
| 24 | publish confirmation | `/state/not-published/card/phone/publish` | [390](screenshots/24_publish_confirmation_390.png) |
| 25 | backup export | `/card/usb-a/backup` | [390](screenshots/25_backup_export_390.png) |
| 26 | backup saved | `/card/usb-a/backup/done` | [390](screenshots/26_backup_saved_390.png) |
| 27 | restore import | `/restore` | [390](screenshots/27_restore_import_390.png) |
| 28 | restore where | `/restore/where` | [390](screenshots/28_restore_where_390.png) |
| 29 | danger zone | `/card/phone/destroy` | [390](screenshots/29_danger_zone_390.png) · [360](screenshots/29_danger_zone_360.png) |
| 30 | danger zone armed | `/card/phone/destroy/armed` | [390](screenshots/30_danger_zone_armed_390.png) |
| 31 | requests waiting | `/requests` | [390](screenshots/31_requests_waiting_390.png) |
| 32 | requests answered | `/requests/history` | [390](screenshots/32_requests_answered_390.png) |
| 33 | request review | `/requests/1` | [390](screenshots/33_request_review_390.png) · [360](screenshots/33_request_review_360.png) |
| 34 | request unlock | `/requests/1/passphrase` | [390](screenshots/34_request_unlock_390.png) |
| 35 | request unlock wrong | `/requests/1/passphrase/wrong` | [390](screenshots/35_request_unlock_wrong_390.png) |
| 36 | request unlock keyboard | `/requests/1/passphrase/keyboard` | [390](screenshots/36_request_unlock_keyboard_390.png) · [360](screenshots/36_request_unlock_keyboard_360.png) |
| 37 | request confirm | `/requests/1/confirm` | [390](screenshots/37_request_confirm_390.png) · [360](screenshots/37_request_confirm_360.png) |
| 38 | request approved | `/requests/1/done` | [390](screenshots/38_request_approved_390.png) |
| 39 | request reject | `/requests/1/reject` | [390](screenshots/39_request_reject_390.png) |
| 40 | request rejected | `/requests/1/rejected` | [390](screenshots/40_request_rejected_390.png) |
| 41 | settings | `/settings` | [390](screenshots/41_settings_390.png) |
| 42 | help | `/help` | [390](screenshots/42_help_390.png) |
| 43 | add card | `/add` | [390](screenshots/43_add_card_390.png) |
| 44 | restore done | `/restore/done` | [390](screenshots/44_restore_done_390.png) |
| 50 | wallet fr | `/fr/` | [390](screenshots/50_wallet_fr_390.png) · [360](screenshots/50_wallet_fr_360.png) |
| 51 | request review fr | `/fr/requests/1` | [390](screenshots/51_request_review_fr_390.png) · [360](screenshots/51_request_review_fr_360.png) |
| 52 | wizard passphrase errors fr | `/fr/state/empty/wizard/passphrase/errors` | [390](screenshots/52_wizard_passphrase_errors_fr_390.png) · [360](screenshots/52_wizard_passphrase_errors_fr_360.png) |
| 53 | card front fr | `/fr/card/usb-a` | [390](screenshots/53_card_front_fr_390.png) |
| 54 | request unlock wrong fr | `/fr/requests/1/passphrase/wrong` | [390](screenshots/54_request_unlock_wrong_fr_390.png) |
| 55 | welcome fr | `/fr/welcome` | [390](screenshots/55_welcome_fr_390.png) |
| 56 | wallet usb missing fr | `/fr/state/usb-missing` | [390](screenshots/56_wallet_usb_missing_fr_390.png) · [360](screenshots/56_wallet_usb_missing_fr_360.png) |
| 57 | help fr | `/fr/help` | [390](screenshots/57_help_fr_390.png) |

## Files

| File | Content |
|---|---|
| `app.py` | Entry point, router (`[/lang][/state/<scenario>]/<screen>/…`), toasts |
| `shell.py` | Phone column, top bar, step indicator, pinned bottom bar, safe area |
| `kit.py` | Palette, type, pass card (front, back, ghost, mini, pile strip), paper ticket, stamp, QR, fields, buttons, simulated keyboard |
| `fake.py` | Fake cards and requests, scenarios, per-tab session, EN → FR catalogue |
| `screens_wallet.py` | Wallet, empty wallet, add a card, restore, settings, help |
| `screens_card.py` | Card brought forward (front/back, flip), present ID, check passphrase, publish, back up, danger zone |
| `screens_requests.py` | Request list, ticket, Review → Unlock → Confirm, reject, receipts |
| `screens_wizard.py` | Creation wizard: where, name, passphrase, hint, promise, printing, ready |
| `assets/fonts/` | Barlow, Barlow Semi Condensed, IBM Plex Mono (SIL Open Font License, bundled) |
| `tools/` | `take_screenshots.py` (the list below and its runner), `cdp_shot.py` (headless Chrome), `restart.sh` |
