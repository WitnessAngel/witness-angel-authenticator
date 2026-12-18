# Proposal D — One thumb

A clickable Flet prototype (fake data only) of another way to design the Witness Angel Authenticator, drawn for
**phones held in one hand, in portrait**.

**The idea in one sentence:** everything you *do* lives in the bottom third of the screen, under the thumb, and
everything you need to *know* is said once, at the top, by a single "status island"; the middle of the screen is
for reading.

| Requests pending | Approving, keyboard open | Left-handed |
|---|---|---|
| ![Home, requests pending](screenshots/16_home_requests_pending_390.png) | ![Approve with the keyboard open](screenshots/29_request_accept_keyboard_390.png) | ![Left-handed request detail](screenshots/46_left_handed_request_detail_390.png) |

## Concept

- **Three bands.** Top: the status island (one sentence, one colour, one icon). Middle: content you read (the pass
  card of the current authenticator, the request, the explanation). Bottom: what you can do (one big primary button,
  the thumb bar, the dock). Nothing you have to tap sits in the top half, except the island itself and the
  deliberately out-of-reach "Destroy" link.
- **The authenticator is a pass.** Each authenticator (this phone, each USB key) is a card in a wallet you swipe
  through, like boarding passes. The card says where it lives, who owns it, its ID and its keys; an unplugged USB key
  is a greyed pass with "Not connected".
- **One island says everything about the status.** "Published · no request waiting", "2 requests are waiting",
  "USB key not connected", "Offline · checked 2 hours ago", "Checking the gateway…". Tap it and it grows into the full
  health report (keys, publication, requests, backup, gateway, last check) with **Check now** under the thumb.
  Feedback after an action ("Request approved", "Authenticator ID copied") also appears *in* the island for a few
  seconds, instead of a snackbar that would cover the buttons.
- **Everything else is a bottom sheet** that rises from the thumb: publish, switch, share/QR, More, back up, check
  passphrase, accept, reject, settings, danger zone. Sheets stack (request detail → accept), and the sheet under the
  current one stays visible and dimmed, so the user always sees where they are.
- **Typing is designed, not suffered.** The prototype draws the soft keyboard; every sheet with a field shows where its
  button goes when the keyboard is open (right above it, still under the thumb).
- **Built for interruptions.** A phone call or an app switch must not lose work or leave a passphrase lying around: the
  wizard resumes at the step it was left at (passphrase cleared), and the accept sheet comes back with an explicit
  "the passphrase was cleared" note.

## Run it

```sh
cd flet_reimplementation/design_proposals/d_mobile_one_thumb
../../.venv/Scripts/python.exe app.py          # serves http://127.0.0.1:8604 (PORT=... to change)
bash tools/restart.sh                          # same, in the background (log in $TMPDIR/one_thumb_server.log)
bash tools/restart.sh stop                     # stops it
../../.venv/Scripts/python.exe tools/shots.py              # retakes screenshots/ (server must run)
../../.venv/Scripts/python.exe tools/shots.py 360 780 13_  # one width, only names containing "13_"
```

Open it in a narrow window (or the browser's device mode at 390x844); in a wide window the app draws a phone-width
column in the middle. Every screen has a URL (table below); prefix any route with `/fr` for French and/or `/left` for
the left-handed layout, for example `/fr/left/requests/1`.

Nothing real is touched: no `wacryptolib`, no app service, no gateway, no file of the user read or written. Passphrase
prompts accept any text of 8 characters or more, except the demo wrong passphrase `sunny lighthouse`. File pickers are
simulated.

## Navigation model

- **A dock with three places**: **Home**, **Requests** (with the pending count) and **More**. More is not a page but a
  bottom sheet of six large tiles, so it can be opened and closed without losing the place underneath.
- **The thumb bar.** Every sheet and sub-screen ends with the same bar: a round **Back** button in the bottom corner
  and the primary action next to it, wide. Back is always at the same spot, so leaving is a reflex; the left-handed
  setting mirrors the bar (Back on the right, primary on the left).
- **Stacked sheets instead of pages.** Request detail is a tall sheet over Requests; Approve and Reject are shorter
  sheets over the detail. Back pops one sheet. Top-level destinations (dock, end of a flow) clear the history, so Back
  never goes "back into" a finished flow.
- **Switching authenticator**: swipe the pass sideways (pager dots show "1 of 3"), or use the **Switch** link next to
  the dots, which opens the Switch sheet (§5.3 of 06: current, other authenticators, empty folder with Create / Restore
  here, Choose another folder, Rescan).
- **First launch** has no dock: Welcome → wizard (Where, Name, Passphrase, Hint, Safety → Generating → Ready). "I
  already have one" opens the Switch sheet, which lists the authenticators found on plugged USB keys and offers **Use**.
- **Wide windows** (>520 px) show the same phone layout in a centred column; this proposal does not design a desktop
  layout.

## How actions are presented

- **One primary per screen, at the bottom, full width.** Home's primary depends on the state: **Review 2 requests**,
  **Publish**, **Try again** (USB key missing), **Retry** (offline), **Check for requests** (all is well).
- **Quick actions** sit as a row of round buttons right above it: Copy ID, Show QR, Back up (with a dot while no backup
  exists), Check passphrase.
- **Irreversible actions are never one gesture.** Approve needs the passphrase (the button reads **Unlock and
  approve**); Reject has its own confirmation sheet; Publish opens a sheet that names the gateway and says it cannot be
  undone; Destroy needs the owner's name typed and is reached from a red link placed top-right in the More sheet,
  *outside* the thumb arc, on purpose. The help page says it plainly: "Accepting, rejecting and destroying never work
  with a swipe."
- **Gestures always have a visible twin:** swipe the pass ↔ **Switch**; pull down to refresh ↔ **Check for
  requests** (and **Check now** in the island); long-press the pass for its QR ↔ the QR button on the pass.

| Publish | Wrong passphrase | Destroy, armed |
|---|---|---|
| ![Publish sheet](screenshots/21_publish_sheet_390.png) | ![Wrong passphrase](screenshots/30_request_accept_wrong_passphrase_390.png) | ![Danger zone armed](screenshots/43_danger_zone_armed_390.png) |

## How status is communicated

- **The island** carries the remote and local state in a sentence with a colour **and** an icon (never colour alone):
  green check "Published · no request waiting", amber bell "2 requests are waiting", amber cloud "Not published yet",
  red USB "USB key not connected", grey "Offline · checked 2 hours ago", spinner "Checking the gateway…".
- **The pass** carries the identity and location, greys out when the USB key is away, and shows the key count.
- **The section under the pass** turns the state into a sentence and a reason, with an eyebrow ("YOUR DECISION IS
  NEEDED", "NEXT STEP", "PROBLEM", "OFFLINE", "NOTHING TO DO"): "2 requests need your decision" with the two requests listed,
  "Your USB key is not connected — plug SANDISK into this phone (USB-C or OTG adapter)".
- **Badges**: pending count on the Requests dock item; a dot on Back up while no backup exists; "Not backed up yet" in
  the More tile.
- **Expanded island** = the health report, one line per fact, each with its own tick or warning.

| Healthy | Island expanded | Feedback in the island |
|---|---|---|
| ![Healthy](screenshots/13_home_healthy_390.png) | ![Island expanded](screenshots/14_home_island_expanded_390.png) | ![Feedback](screenshots/20_home_feedback_in_island_390.png) |

## Mobile choices

- **Thumb zone.** Primary actions, Back, the dock and the quick actions sit in the lower third of the screen; sheet
  fields sit just above their button. Touch targets are at least 48 px, 56 px for the thumb bar and round buttons. Lists that are
  short are bottom-anchored (Requests), so the rows are where the thumb is.
- **Keyboard.** When a field has focus, the sheet rises above the keyboard and its action follows: the button that
  validates the field is right above the keyboard, the hint is above the field, the error under it. Enter submits
  (the drawn keyboard itself is a picture, not clickable). Nothing important is hidden behind the keyboard (see shots 05, 07, 29, 43).
- **Safe areas.** The status bar (40 px) and the home indicator (24 px) are drawn and reserved: the island sits under
  the status bar, the dock and the thumb bar above the home indicator; the keyboard replaces the home indicator.
- **Gestures plus visible alternatives** (see above); a sheet closes with Back or a tap on the dimmed area above it.
- **Interruptions.** The wizard keeps a draft (name, location, step) but never the passphrase: coming back shows "Pick up
  where you left off" (shot 02). An accept sheet interrupted by an app switch comes back with the field cleared and a
  note saying why (shot 31). On a real device this needs the app-lifecycle events (`resume`, `inactive`).
- **One hand, either hand.** Settings → Thumb side mirrors the thumb bar and moves the primary under the other thumb.

## How it maps to `specifications/06-ux-redesign.md`

| Need in 06 | In this proposal |
|---|---|
| Principle "one current authenticator, always visible" | The pass at the top of Home; the island names its state |
| §3 state model | `READY` (13), `NOT_PUBLISHED` (15), `UNAVAILABLE` (17), `OFFLINE` (18), `CHECKING` (19), `NONE` (01) drawn. Not drawn: `OUT_OF_SYNC`, `FOREIGN_SECRET`, `NO_SECRET`, `KEYS_INCOMPLETE`, `CORRUPTED` (would be a red or grey island with the 06 text and a "Show details" sheet) |
| §4 two destinations + ⋮ menu | Dock Home / Requests / More; More is a sheet |
| §4 Back / Escape goes up one level | Round Back in the thumb bar, pops one sheet at a time |
| §5.1 welcome wizard | Same steps, texts and validations, one step per screen, "Step 3 of 5" in place of the island |
| §5.3 Switch sheet | Same rows (current, others, empty folder with Create / Restore here, Choose another folder, Rescan) + swipe on the pass |
| §6.1 inbox, segmented Pending / History, pull-to-refresh, empty states | Same, with the segmented control and refresh button at the bottom |
| §6.2 detail with summary sentence, expandable recordings, sticky Reject / Accept bar | Same, in a tall sheet; bar = Back · Reject · Accept |
| §6.3 accept sheet: hint above, masked field, stays open on error | Same, plus the drawn keyboard and the interruption note |
| §6.4 reject confirmation | Same text, sheet over the detail |
| §7 menu items | Check passphrase, Back up, Technical details, Add or restore, Settings, Help as tiles; Destroy as a red link; About as the footer line |
| §7 danger zone (published warning, Back up first, type the owner) | Same, as a sheet |
| §8 contrast, never colour alone | Island = text + icon + colour; status chips with text |

### Deliberate departures, and why

| 06 says | Here | Why |
|---|---|---|
| Toasts / snackbars for confirmations | Feedback inside the status island | A snackbar lands exactly where the thumb is and covers the next action; the island is already where status is read |
| Location chip on the dashboard opens Switch | Swipe through passes, plus a **Switch** link | Switching between a phone and a USB key is frequent for some guardians; a wallet metaphor makes the others visible |
| Dialogs to confirm Publish / Reject / Destroy | Bottom sheets | On a phone a dialog's buttons sit mid-screen, out of reach; sheets keep them under the thumb |
| Danger zone is a full page, Destroy last in the menu | Destroy is a red link at the top-right of the More sheet | Placed outside the thumb arc so it is never hit by accident while reaching for a tile |
| Settings: language, gateway, automatic check | Plus **Thumb side** (left / right) | One-handed use is the premise; it needs one config key (`[authenticator] thumb_side`) |
| Accept sheet: Accept / Cancel | Back · **Unlock and approve** | Back is at the same spot as everywhere else; the button says what the passphrase does |
| Responsive two-pane layout on wide screens | Phone column only | This proposal explores the phone; desktop would reuse another proposal |
| Material 3 look | Custom: navy island, blue pass, Barlow, round pills | Strong shapes make the three bands readable at a glance |

## Trade-offs and risks

- **The island is a single point of truth.** If its sentence is wrong or stale, everything is; it needs the
  "last check" time and must never lie while offline (it says "Offline · checked 2 hours ago").
- **Hidden gestures.** Swipe, pull and long-press are not discoverable; every one has a visible twin, but the pass
  carousel (with the edge of the next pass peeking) is the only hint that there is more than one authenticator.
- **Bottom-anchored lists** put a large empty area at the top on tall phones (shot 24); it is the point, but it can
  look unfinished.
- **Stacked sheets** are cheap to read but deep stacks (detail → accept → keyboard) leave little space on 360x780
  phones; the recap card in the accept sheet is cut to one line, request titles on Home to two lines, long backup and
  recording file names are cut with an ellipsis.
- **A drawn keyboard is a promise.** Real OS keyboards vary in height; the real app must use the view insets, not a
  fixed size.
- **Destroy out of reach** is intentional friction; some users may not find it at first.
- **No desktop design**: a wide window only centres the phone column.
- **Prototype limits:** French covers all screens shown in the FR shots and most texts, but not every help paragraph;
  no dark theme; file pickers, QR scanning, copy to clipboard and network are simulated; the lifecycle (interruption)
  cases are reached by URL, not by real app-switch events.

## Screenshots

390 px shots are 390x844, 360 px shots are 360x780 (main screens only), the wide one is 1100x900, all at device
scale 2.

| # | Screen / state | Route | Files |
|---|---|---|---|
| 01 | Welcome, first launch | `/welcome` | [390](screenshots/01_welcome_390.png) · [360](screenshots/01_welcome_360.png) |
| 02 | Welcome, resume after an interruption | `/welcome/resume` | [390](screenshots/02_welcome_resume_after_interruption_390.png) |
| 03 | "I already have one": authenticators found | `/state/first/sheet/switch` | [390](screenshots/03_existing_authenticator_found_390.png) |
| 04 | Wizard 1/5: where | `/wizard/where` | [390](screenshots/04_wizard_where_390.png) |
| 05 | Wizard 2/5: name, keyboard open | `/wizard/name/keyboard` | [390](screenshots/05_wizard_name_keyboard_390.png) |
| 06 | Wizard 3/5: passphrase | `/wizard/passphrase` | [390](screenshots/06_wizard_passphrase_390.png) |
| 07 | Wizard: passphrase, keyboard open | `/wizard/passphrase/keyboard` | [390](screenshots/07_wizard_passphrase_keyboard_390.png) · [360](screenshots/07_wizard_passphrase_keyboard_360.png) |
| 08 | Wizard: passphrase validation errors | `/wizard/passphrase/errors` | [390](screenshots/08_wizard_passphrase_errors_390.png) · [360](screenshots/08_wizard_passphrase_errors_360.png) |
| 09 | Wizard 4/5: public hint | `/wizard/hint` | [390](screenshots/09_wizard_hint_390.png) |
| 10 | Wizard 5/5: before you continue | `/wizard/safety` | [390](screenshots/10_wizard_safety_390.png) |
| 11 | Wizard: generating keys | `/wizard/generating` | [390](screenshots/11_wizard_generating_390.png) |
| 12 | Wizard: ready, next steps | `/wizard/ready` | [390](screenshots/12_wizard_ready_390.png) |
| 13 | Home: healthy, published | `/state/healthy` | [390](screenshots/13_home_healthy_390.png) · [360](screenshots/13_home_healthy_360.png) |
| 14 | Home: island expanded (health report) | `/state/healthy/island` | [390](screenshots/14_home_island_expanded_390.png) · [360](screenshots/14_home_island_expanded_360.png) |
| 15 | Home: not published | `/state/not-published` | [390](screenshots/15_home_not_published_390.png) · [360](screenshots/15_home_not_published_360.png) |
| 16 | Home: requests pending | `/state/pending` | [390](screenshots/16_home_requests_pending_390.png) · [360](screenshots/16_home_requests_pending_360.png) |
| 17 | Home: USB key missing (OTG) | `/state/usb-missing` | [390](screenshots/17_home_usb_key_missing_390.png) · [360](screenshots/17_home_usb_key_missing_360.png) |
| 18 | Home: offline | `/state/offline` | [390](screenshots/18_home_offline_390.png) |
| 19 | Home: checking the gateway | `/state/checking` | [390](screenshots/19_home_checking_390.png) |
| 20 | Home: feedback in the island (ID copied) | `/flash/copied` | [390](screenshots/20_home_feedback_in_island_390.png) |
| 21 | Publish sheet | `/sheet/publish` | [390](screenshots/21_publish_sheet_390.png) |
| 22 | Switch authenticator | `/sheet/switch` | [390](screenshots/22_switch_authenticator_390.png) · [360](screenshots/22_switch_authenticator_360.png) |
| 23 | Authenticator ID and QR code | `/sheet/share` | [390](screenshots/23_authenticator_id_qr_390.png) |
| 24 | Requests: pending | `/requests` | [390](screenshots/24_requests_pending_390.png) · [360](screenshots/24_requests_pending_360.png) |
| 25 | Requests: history | `/requests/history` | [390](screenshots/25_requests_history_390.png) |
| 26 | Requests: empty | `/requests/empty` | [390](screenshots/26_requests_empty_390.png) |
| 27 | Request detail | `/requests/1` | [390](screenshots/27_request_detail_390.png) · [360](screenshots/27_request_detail_360.png) |
| 28 | Approve sheet | `/requests/1/accept` | [390](screenshots/28_request_accept_390.png) |
| 29 | Approve sheet, keyboard open | `/requests/1/accept/keyboard` | [390](screenshots/29_request_accept_keyboard_390.png) · [360](screenshots/29_request_accept_keyboard_360.png) |
| 30 | Approve: wrong passphrase | `/requests/1/accept/wrong` | [390](screenshots/30_request_accept_wrong_passphrase_390.png) |
| 31 | Approve: back after an interruption | `/requests/1/accept/resumed` | [390](screenshots/31_request_accept_after_interruption_390.png) |
| 32 | Reject confirmation | `/requests/1/reject` | [390](screenshots/32_request_reject_390.png) |
| 33 | Requests after an approval (feedback) | `/requests/flash/approved` | [390](screenshots/33_requests_after_approval_390.png) |
| 34 | More sheet | `/sheet/menu` | [390](screenshots/34_more_menu_390.png) · [360](screenshots/34_more_menu_360.png) |
| 35 | Back up (export) | `/sheet/backup` | [390](screenshots/35_backup_export_390.png) |
| 36 | Check passphrase | `/sheet/check` | [390](screenshots/36_check_passphrase_390.png) |
| 37 | Check passphrase: correct | `/sheet/check/ok` | [390](screenshots/37_check_passphrase_ok_390.png) |
| 38 | Add an authenticator | `/add` | [390](screenshots/38_add_authenticator_390.png) |
| 39 | Restore a backup (import) | `/restore` | [390](screenshots/39_restore_import_390.png) |
| 40 | Restore: done | `/restore/done` | [390](screenshots/40_restore_done_390.png) |
| 41 | Settings (language, thumb side, gateway) | `/settings` | [390](screenshots/41_settings_390.png) · [360](screenshots/41_settings_360.png) |
| 42 | Danger zone | `/danger` | [390](screenshots/42_danger_zone_390.png) |
| 43 | Danger zone, owner typed (armed) | `/danger/armed` | [390](screenshots/43_danger_zone_armed_390.png) · [360](screenshots/43_danger_zone_armed_360.png) |
| 44 | Technical details | `/details` | [390](screenshots/44_technical_details_390.png) |
| 45 | Help | `/help` | [390](screenshots/45_help_390.png) |
| 46 | Left-handed: request detail | `/left/requests/1` | [390](screenshots/46_left_handed_request_detail_390.png) |
| 47 | French: home, requests pending | `/fr/state/pending` | [390](screenshots/47_fr_home_requests_pending_390.png) |
| 48 | French: passphrase errors | `/fr/wizard/passphrase/errors` | [390](screenshots/48_fr_wizard_passphrase_errors_390.png) |
| 49 | French: approve, keyboard open | `/fr/requests/1/accept/keyboard` | [390](screenshots/49_fr_request_accept_keyboard_390.png) |
| 50 | French: More sheet | `/fr/sheet/menu` | [390](screenshots/50_fr_more_menu_390.png) |
| 51 | Wide window: phone column | `/state/pending` | [1100](screenshots/51_wide_window_phone_column_1100.png) |

Other routes: `/state/<scenario>` with `healthy`, `not-published`, `pending`, `usb-missing`, `offline`, `checking`,
`first`, `resume`, `new`, `backed-up`, followed by any route (e.g. `/state/usb-missing/sheet/switch`); the variants
`keyboard`, `errors`, `wrong`, `armed`, `resumed` at the end of a route open the drawn keyboard.

| Welcome | Passphrase errors | More | French |
|---|---|---|---|
| ![Welcome](screenshots/01_welcome_390.png) | ![Errors](screenshots/08_wizard_passphrase_errors_390.png) | ![More](screenshots/34_more_menu_390.png) | ![French](screenshots/47_fr_home_requests_pending_390.png) |

## Files

| File | Content |
|---|---|
| `app.py` | Router, render loop, the island, Home, requests, sheets, wizard, settings, danger zone, help |
| `data.py` | Fake authenticators, requests and backups, scenarios, French texts |
| `kit.py` | Palette, fonts, pills, fields, chips, the drawn status bar, home indicator and keyboard |
| `assets/` | Barlow fonts |
| `tools/` | `shots.py` (screenshot list and runner), `cdp_shot.py` (headless Chrome), `restart.sh` (background server) |
