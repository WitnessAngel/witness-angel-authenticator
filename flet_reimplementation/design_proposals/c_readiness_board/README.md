# Proposal C — Readiness board

A clickable Flet prototype (fake data only) of another way to design the Witness Angel Authenticator.

**The idea in one sentence:** a Key Guardian does not "manage an authenticator", they *stay ready*; so the app is a
board that says how ready they are (a ring, `3/4`), what is missing, and what needs them right now.

| Wide (1280) | Narrow (400) |
|---|---|
| ![Board, ready](screenshots/07_board_ready_1280.png) | ![Board, requests pending](screenshots/10_board_requests_pending_400.png) |

## Concept

- **Four steps make a guardian "ready":** 1. the authenticator is created, 2. the passphrase is *proven from memory*,
  3. the keys are backed up, 4. the authenticator is published. The ring has one arc per step; the score is the number
  of green arcs.
- **Then two duties keep them ready:** answer the requests, and prove the passphrase again every 3 months (a step that
  was green turns amber when it is due: readiness decays).
- **One hero card, one sentence, one button.** The navy card always states the single most useful thing to do now
  ("2 requests are waiting for you", "Almost ready: publish", "Your USB key is not connected", "You are ready").
- **Every tile opens in place** into its action. Publishing, backing up, checking the passphrase, sharing the ID: none
  of them changes page or opens a dialog.
- **Keyrings side by side.** Each authenticator (this device, each USB key) is a "keyring" with its own small ring,
  always visible as a lane at the top of the board. An unplugged USB key stays there, greyed, with its last known state.
- **Focus mode.** The hero button opens a full-screen walk through the queue of what needs the guardian, one task at a
  time (requests first, then the missing steps), ending on "All clear".

## Run it

```sh
cd flet_reimplementation/design_proposals/c_readiness_board
../../.venv/Scripts/python.exe app.py          # serves http://127.0.0.1:8603 and opens a browser tab
sh tools/server.sh start | stop                # same, in the background, without opening a tab
../../.venv/Scripts/python.exe tools/build_check.py   # builds the 60 routes at 3 widths, no server needed
../../.venv/Scripts/python.exe tools/shots.py         # retakes screenshots/ (server must run)
```

Nothing real is touched: no `wacryptolib`, no gateway, no file read or written. Passphrase prompts accept any text
except an empty one or the word `wrong`.

Every state has a URL: `[/fr|/en][/state/<scenario>]/<screen>[/…]`. Scenarios: `ready`, `not-published`, `requests`,
`recheck` (memory check due), `new` (just created, 1/4), `usb` (USB keyring current, 2/4), `usb-missing`, `offline`,
`empty` (first launch). Screens: `welcome`, `wizard/{where,name,passphrase[/errors],safety,generating,done}`,
`wizard/restore[/done]`, `wizard/existing`, `board[/<tile>[/<variant>]]` (tiles `created`, `passphrase`, `backup`,
`publish`), `focus[/<n>[/accept|/wrong|/reject]]`, `focus/done`, `requests`, `requests/history`,
`requests/<id>[/accept[/wrong]|/reject]`, `keyrings[/add]`, `settings[/tested]`, `more`, `danger[/armed]`, `help[/<n>]`.

## Navigation model

| Width | Navigation | Board layout |
|---|---|---|
| < 720 px (phone) | Bottom tab bar: **Board** (badge = steps to do), **Requests** (badge = pending), **Keyrings**, **More** | One column; the sections reorder by state (requests first when some wait, "Get ready" first while < 4/4, folded into one line once 4/4) |
| 720 – 1119 px (tablet) | Navy rail: Board, Requests, Keyrings; Settings and Help at the bottom; EN/FR | Two columns: hero + routine checks, then requests + steps |
| ≥ 1120 px (desktop) | Same rail | Three columns: hero, "Get ready", requests + routine checks |

Only three kinds of surface exist:

1. **The shell** (Board, Requests, Keyrings, Settings, Help): browsing, with the navigation visible.
2. **Tiles expanding in place**: every short task, inside the shell.
3. **Full-screen flows** on one shared split layout (navy context panel with the ring + one task): welcome, creation
   wizard, restore, focus mode. No navigation bar, a Back/Close only.

The requests screen is a three-lane board on desktop (Waiting for you / Approved / Rejected) and two tabs on a phone.
A request opens as a page on a phone, and next to the queue on desktop.

![Requests as lanes](screenshots/18_requests_board_1280.png)

## How actions are presented

- **In the tile that states the problem.** "Publish your authenticator · Nobody can choose you yet" opens to the
  explanation, what will be sent and where, the "cannot be undone" warning and the button
  `Publish on api.witnessangel.com`. On a phone the opened tile slides into view with the row above it.
- **One primary action per screen**, amber on navy, in the hero. Everything else is a quiet tile.
- **The decision bar replaces the accept sheet.** On a request, the docked bar `Reject | Approve…` grows into the
  passphrase prompt (with the hint above the field) or into the reject confirmation. A wrong passphrase leaves the bar
  open with the error under the field.
- **Nothing is greyed without a reason.** A disabled Next has its reasons under the fields; "Requests start once you
  are published" replaces an empty inbox; an unplugged keyring says what to do.
- **Dangerous things are far away.** Destroy is a separate page (More / Settings / a small bin icon on a keyring lane),
  lists what is lost in plain words, and needs the owner's name typed.

| Publish, in place | Approve, wrong passphrase | Focus mode |
|---|---|---|
| ![Publish in place](screenshots/09_board_publish_in_place_400.png) | ![Wrong passphrase](screenshots/20_request_accept_wrong_passphrase_400.png) | ![Focus](screenshots/15_focus_request_400.png) |

## How status is communicated

- **The ring**: four arcs, green = done, amber = next or due, grey = later, dim = not connected / last known state.
  Same ring at three sizes: hero, keyring lane, wizard header. The score is also written (`3/4`, "3/4 ready").
- **An amber dot on the ring** carries the number of pending requests: "ready" and "someone is waiting" are two
  separate facts and both stay visible.
- **Step tiles are worded as a duty while open and as a fact once done** ("Back up your keys · A lost device would mean
  lost keys" becomes "Backed up · Last backup on 2 Mar 2026"), with a glyph (number, check, clock) and a chip
  ("Next step", "Due"). Colour is never the only signal.
- **Badges** on the navigation, and a status line on each keyring lane ("4/4 ready · 2 requests", "Not connected").
- **Freshness**: "Checked 2 min ago" in the hero; offline switches the hero to "4/4 ready when last checked" with Retry
  and dims the ring, and the gateway tile turns red.
- **Time pressure on requests**: "Waiting 2 days" chips instead of a bare date.

## How it maps to `specifications/06-ux-redesign.md`

| Need in 06 | In this proposal |
|---|---|
| P1 home is a location picker; principle 1 "one current authenticator, always visible" | The board is the current keyring; the location is a line of its lane ("On this device", "USB key E:") |
| P2 location not persisted; §2.2 detection | Lanes are the remembered keyrings; a missing one stays as a greyed lane (state `UNAVAILABLE`: Retry, use another, restore) |
| P3 seven buttons, danger next to main actions; principle 3 | One hero button; steps as tiles; destroy on its own page |
| P4 publication invisible | Step 4 of the ring, hero sentence, lane status, "Requests start once you are published" |
| P5 requests two taps deep, no counter | Requests are on the board itself, with badges on tab, lane and ring, and "Answer now" |
| P6 no hint on accept, dialog closes on error; §6.3 | Decision bar with the hint; stays open with the error under the field |
| P7 no guidance at first launch or after creation; §5.1 | Welcome and wizard as in 06 (same steps, texts and validations); creation ends on "1/4 ready" and leads into focus mode |
| P8 technical data by default; principle 5 | Plain words first; "Technical details" expanders; recordings named "Hallway cam · 14 Nov 2026, 22:15" with the file name inside |
| P9 language not persisted; §7 settings | Language on the welcome screen, in Settings and on the rail |
| §3 state model | `READY`, `NONE`, `UNAVAILABLE`, `NOT_PUBLISHED`, `PUBLISHED`, `OFFLINE` are prototyped. Not drawn: `CHECKING` (arcs pulse), `OUT_OF_SYNC` / `FOREIGN_SECRET` / `NO_SECRET` (step 4 red, explanation in its tile), `KEYS_INCOMPLETE` / `CORRUPTED` (step 1 red; hero "This keyring is damaged") |
| §6.1 – 6.4 inbox, detail, accept, reject | Same content and texts; "Approve" used everywhere instead of mixing Accept / Approve |
| §7 back up, restore, technical details, settings, help, danger zone | Back up = step 3 tile (also in More and on each lane); restore = flow; details = expander of step 1; danger zone as in 06 |
| Principle 8 responsive | Three layouts instead of two (720 and 1120 px instead of 840) |

### Deliberate departures, and why

| 06 says | Here | Why |
|---|---|---|
| Check passphrase and Back up live in the ⋮ menu | They are steps 2 and 3 of readiness | A forgotten passphrase or a lost device silently breaks every recording that relies on the guardian. These are the two real failure modes, so they are measured, not hidden |
| After creation: "Publish it / Make a backup / Later" | Recommended order: prove passphrase, back up, publish | Publishing cannot be undone and makes people depend on you; do it once you are dependable. The order is a recommendation: any tile can be opened at any time |
| Nothing checks the passphrase after creation | A memory check every 3 months (setting) | Needs two keys with no secret: `[authenticator] last_passphrase_check` (JSON by `keystore_uid`) and `passphrase_check_days` |
| Bottom sheets / dialogs for short tasks; dialogs to confirm Publish and Reject (§8) | Tiles and the decision bar expand in place | The context stays in view, phone and desktop behave the same, no modal stack. The irreversibility warning sits right above the button, and the button names the gateway |
| "Switch authenticator" sheet, one authenticator shown | Keyring lanes, all visible, and a Keyrings screen comparing them | Guardians with a USB key and a phone see both at once, including a request count on the one they are not looking at. Needs a remembered list of keyrings instead of the single `current_location` |
| Two destinations and a ⋮ menu | Board, Requests, Keyrings, plus More / Settings / Help | No hidden menu; three badges tell where attention is needed |
| Two-pane inbox on wide screens | Three lanes (waiting / approved / rejected), two panes only once a request is open | The history is evidence of the guardian's decisions; a lane per outcome reads at a glance |
| Material 3, Blue 900 seed, light and dark | "Paper and ink": warm paper, navy, one amber signal colour | Amber means "needs you" everywhere and nothing else is amber. Only the light theme is drawn |
| Dashboard states as chips | A score | A number gives a goal and a sense of progress |

## Trade-offs and risks

- **A score can feel like a game or a judgement.** "2/4" on a perfectly safe, deliberately unpublished test keyring is
  noise. A keyring would need a "not meant to be published" option (3 arcs).
- **Readiness that decays may annoy.** An amber arc every 3 months is the point, but it must stay a nudge: the
  authenticator keeps working, and the interval is a setting.
- **In-place confirmation is lighter than a dialog** for irreversible actions (publish, reject). Two deliberate taps
  and a warning are there, but 06 §8 asks for dialogs; user testing should decide.
- **The board is dense on a phone** (hero + lanes + sections): the screen scrolls, and the order of sections changes
  with the state, which helps the task but costs spatial memory.
- **Several keyrings visible at once** helps the few who have them and adds a row for the many who have one
  (with one keyring the lane strip could collapse into the hero).
- **More to build**: a custom ring (canvas), three layouts, expanding tiles with scroll-into-view, a remembered list of
  keyrings, new config keys, and Back / Escape rules for opened tiles.
- **Prototype limits**: French covers the shell, the board, the welcome screen and the menus; flows, requests and
  settings are in English. No dark theme, no `CHECKING` animation, no real file pickers, no keyboard handling.

## Screenshots

400 px shots are 400x860, 1280 px shots are 1280x800, the tablet shot is 800x1000 (all at device scale 2).

| # | Screen / state | Route | Files |
|---|---|---|---|
| 01 | First launch, welcome | `/state/empty/welcome` | [400](screenshots/01_welcome_400.png) · [1280](screenshots/01_welcome_1280.png) |
| 02 | Wizard: where to keep it (taken and read-only places) | `/state/empty/wizard/where` | [400](screenshots/02_wizard_where_400.png) |
| 03 | Wizard: passphrase, validation errors | `/state/empty/wizard/passphrase/errors` | [400](screenshots/03_wizard_passphrase_errors_400.png) · [1280](screenshots/03_wizard_passphrase_errors_1280.png) |
| 04 | Wizard: before you continue | `/state/empty/wizard/safety` | [400](screenshots/04_wizard_safety_400.png) |
| 05 | Wizard: generating keys | `/state/empty/wizard/generating` | [400](screenshots/05_wizard_generating_400.png) |
| 06 | Wizard: created, 1/4 ready | `/wizard/done` | [400](screenshots/06_wizard_created_400.png) · [1280](screenshots/06_wizard_created_1280.png) |
| 07 | Board: healthy and published | `/state/ready/board` | [400](screenshots/07_board_ready_400.png) · [1280](screenshots/07_board_ready_1280.png) |
| 08 | Board: not yet published | `/state/not-published/board` | [400](screenshots/08_board_not_published_400.png) · [1280](screenshots/08_board_not_published_1280.png) |
| 09 | Board: publish, expanded in place | `/state/not-published/board/publish` | [400](screenshots/09_board_publish_in_place_400.png) · [1280](screenshots/09_board_publish_in_place_1280.png) |
| 10 | Board: requests pending | `/state/requests/board` | [400](screenshots/10_board_requests_pending_400.png) · [1280](screenshots/10_board_requests_pending_1280.png) |
| 11 | Board: USB key not connected | `/state/usb-missing/board` | [400](screenshots/11_board_usb_missing_400.png) · [1280](screenshots/11_board_usb_missing_1280.png) |
| 12 | Board: memory check due, wrong passphrase | `/state/recheck/board/passphrase/wrong` | [400](screenshots/12_board_passphrase_wrong_400.png) · [1280](screenshots/12_board_passphrase_wrong_1280.png) |
| 13 | Board: back up (export), expanded in place | `/state/usb/board/backup` | [400](screenshots/13_board_backup_in_place_400.png) |
| 14 | Board: identity, share with QR code | `/state/ready/board/created/share` | [400](screenshots/14_board_identity_share_400.png) |
| 15 | Focus mode: a request | `/state/requests/focus` | [400](screenshots/15_focus_request_400.png) · [1280](screenshots/15_focus_request_1280.png) |
| 16 | Focus mode: a readiness step | `/state/new/focus` | [400](screenshots/16_focus_step_400.png) · [1280](screenshots/16_focus_step_1280.png) |
| 17 | Focus mode: all clear | `/state/ready/focus/done` | [400](screenshots/17_focus_all_clear_400.png) |
| 18 | Requests: waiting (lanes on desktop) | `/state/requests/requests` | [400](screenshots/18_requests_board_400.png) · [1280](screenshots/18_requests_board_1280.png) |
| 19 | Request detail | `/state/requests/requests/1` | [400](screenshots/19_request_detail_400.png) · [1280](screenshots/19_request_detail_1280.png) |
| 20 | Request: approve, wrong passphrase | `/state/requests/requests/1/accept/wrong` | [400](screenshots/20_request_accept_wrong_passphrase_400.png) · [1280](screenshots/20_request_accept_wrong_passphrase_1280.png) |
| 21 | Request: reject confirmation | `/state/requests/requests/1/reject` | [400](screenshots/21_request_reject_400.png) |
| 22 | Requests: answered | `/state/requests/requests/history` | [400](screenshots/22_requests_answered_400.png) |
| 23 | Keyrings side by side (switch, add) | `/state/requests/keyrings` | [400](screenshots/23_keyrings_side_by_side_400.png) · [1280](screenshots/23_keyrings_side_by_side_1280.png) |
| 24 | Board of a USB keyring, 2/4 | `/state/usb/board` | [400](screenshots/24_board_usb_keyring_400.png) · [1280](screenshots/24_board_usb_keyring_1280.png) |
| 25 | Restore from a backup (import) | `/state/empty/wizard/restore` | [400](screenshots/25_restore_backup_400.png) · [1280](screenshots/25_restore_backup_1280.png) |
| 26 | Settings | `/settings` | [400](screenshots/26_settings_400.png) · [1280](screenshots/26_settings_1280.png) |
| 27 | More menu (phone) | `/more` | [400](screenshots/27_more_menu_400.png) |
| 28 | Danger zone (destroy) | `/state/requests/danger` | [400](screenshots/28_danger_zone_400.png) · [1280](screenshots/28_danger_zone_1280.png) |
| 29 | Help and glossary | `/help` | [400](screenshots/29_help_400.png) · [1280](screenshots/29_help_1280.png) |
| 30 | Board in French | `/fr/state/not-published/board` | [400](screenshots/30_board_fr_400.png) · [1280](screenshots/30_board_fr_1280.png) |
| 31 | Board: gateway offline | `/state/offline/board` | [400](screenshots/31_board_offline_400.png) |
| 32 | Board on a tablet (two columns) | `/state/requests/board` | [800](screenshots/32_board_tablet_800.png) |

| Keyrings side by side | First launch |
|---|---|
| ![Keyrings](screenshots/23_keyrings_side_by_side_1280.png) | ![Welcome](screenshots/01_welcome_1280.png) |

## Files

| File | Content |
|---|---|
| `app.py` | Entry point, router, layout breakpoints |
| `fake_data.py` | Fake keyrings and requests, scenarios, the readiness model (steps, score, focus queue), EN/FR helper |
| `ui_kit.py` | Palette, ring, chips, buttons, the expanding `Tile` |
| `shell.py` | Tab bar, rail, page scaffolding, keyring lanes |
| `screens_board.py` | The board: hero, step tiles and their in-place actions, routine checks |
| `screens_requests.py` | Requests lanes, detail, decision bar |
| `screens_flow.py` | Split layout, welcome, creation wizard, restore, focus mode |
| `screens_misc.py` | Keyrings, settings, More, danger zone, help |
| `tools/` | `shots.py` (screenshot list and runner), `cdp_shot.py` (headless Chrome), `build_check.py`, `server.sh` |
