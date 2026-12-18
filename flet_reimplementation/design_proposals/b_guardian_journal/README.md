# Design proposal B: the guardian's journal

A clickable Flet prototype of the Witness Angel Authenticator, with fake data. It imports nothing from `wacryptolib`
or from the app, calls no gateway, and reads or writes no user data (in particular nothing under `~/.witnessangel`).

![Home with two requests waiting, wide layout](screenshots/10_home_requests_pending_1280.png)

## 1. The concept

A Key Guardian does few things, rarely, and each of them matters: create an authenticator, publish it, answer a
request from time to time, check that the passphrase is still remembered, keep a backup. This proposal does not
spread these over tabs and a menu. It shows **one chronological journal**, written by the app in the first person
("I cannot reach the gateway", "I have written the first entry of your journal") and answered by the guardian.

- Everything that happens is an **entry on a timeline**: authenticator created, published, passphrase checked, backup
  saved, request received, request approved or rejected.
- What needs the guardian is **pinned at the top**, under "Waiting for you", as cards that carry their own actions
  (Accept / Reject / Read, Publish now, Make a backup, Retry).
- A **status strip** of four vital signs sums the story up: publication, requests, passphrase, backup.
- There is **no menu, no tab bar, no rail**. One command bar asks "What do you want to do?" and opens a searchable
  palette of everything the app can do. Filter chips narrow the journal.
- Setting up is a **conversation**: the journal asks one question at a time and the guardian answers.
- The look is paper and ink: a cream page, navy ink, a serif face (Spectral) for titles and days, a monospaced face
  (IBM Plex Mono) for identifiers. A night theme is included.

| Journal, requests waiting | Command palette | Answering in place | Conversational wizard |
|---|---|---|---|
| <img src="screenshots/10_home_requests_pending_400.png" width="210"> | <img src="screenshots/16_command_palette_400.png" width="210"> | <img src="screenshots/21_request_accept_wrong_passphrase_400.png" width="210"> | <img src="screenshots/04_wizard_passphrase_errors_400.png" width="210"> |

## 2. Run it

```sh
cd flet_reimplementation/design_proposals/b_guardian_journal
../../.venv/Scripts/python.exe app.py        # serves http://127.0.0.1:8602 and opens it in the browser
```

Set `FLET_FORCE_WEB_SERVER=1` to serve without opening a browser tab. Resize the window: below 900 px the app has one
pane, at or above it has three columns.

**Prototype rule:** any passphrase of 20 characters or more is "correct", a shorter one is "wrong".

Every screen and state has a URL, and everything is also clickable. Optional prefixes: `/fr` (French) and `/night`
(dark theme), for example `/fr/night/requests/1`.

| Route | Screen |
|---|---|
| `/splash`, `/welcome` | Detection splash, first launch |
| `/wizard/location`, `name`, `passphrase`, `passphrase-errors`, `hint`, `safety`, `generating`, `ready` | Creation, one question per step |
| `/wizard/restore`, `/wizard/existing` | The two other answers of the welcome question |
| `/state/<scenario>` | Home in a given state: `pending`, `healthy`, `not-published`, `usb`, `usb-missing`, `offline`. Any other route can follow, e.g. `/state/not-published/publish` |
| `/`, `/requests`, `/filter/security`, `/filter/publication` | The journal, and its filters |
| `/requests/<1..4>`, then `/accept`, `/accept-wrong`, `/reject` | Request thread; 1 and 2 are pending, 3 is accepted, 4 is rejected |
| `/palette`, `/palette/<text>` | Command palette, optionally with a search |
| `/switch`, `/card`, `/publish`, `/check`, `/check/ok`, `/backup`, `/technical` | Authenticators, guardian card, publication, passphrase check, backup and restore, technical details |
| `/settings`, `/help`, `/danger`, `/danger/armed` | Settings, help, danger zone |

Tools (all in `tools/`): `smoke.py` builds every route at both widths without a browser, `take_screenshots.py
[name-filter ...]` regenerates the PNGs from `shots.py` (server running), `stop_server.sh` stops the process that
listens on port 8602.

## 3. Navigation model

There are three things on screen, and nothing else to learn.

1. **The journal** (the home). A vertical timeline: a "now" node with the time of the last check and a Refresh link,
   then the pinned entries, then the past, grouped by day. Tapping an entry opens it.
2. **The sheet** of the entry that is open: a request, the guardian card, the publication, a passphrase check, the
   backups, the settings. On a phone the sheet is pushed over the journal, with a back arrow and the command bolt in
   its top bar. On a wide screen it is the right-hand pane and the journal stays visible, with the open entry
   highlighted.
3. **The command bar.** Docked at the bottom on a phone (thumb reach), at the top of the journal on a wide screen
   (`Ctrl K`). It opens the palette: "Suggested now" first (computed from the state: answer the requests, publish,
   make a backup), then Guardian duties, Keep it safe, Journal, App, and the Danger zone last, in red. Each command
   shows a hint of the current state on its right ("last checked 30 Nov", "2 waiting"). Typing filters the list,
   Enter runs the first match, Escape closes.

Filters replace tabs: **All / Requests / Security / Publication**. The request inbox of
[06 §6.1](../../../specifications/06-ux-redesign.md#61-requests-inbox-tab-2) is the journal filtered on Requests,
with the pending count on the chip.

Wide layout (≥ 900 px): a left column holds the guardian, the four vital signs in full sentences and the shelf of
authenticators (one coloured spine per authenticator, a bookmark on the open one); the middle column is the journal;
the right column is the sheet. With nothing selected, the right column shows the most useful sheet for the state:
the list of authenticators when the current one is not reachable, the first pending request, the publication when
it is not published, otherwise the guardian card.

Back and Escape go up one level: palette, then composer, then sheet, then journal. The URL is the source of truth
for the screen, the language and the theme.

## 4. How actions are presented

- **On the entry that calls for them.** A pinned card carries at most three chips, the first one filled:
  `Accept` `Reject` `Read` on a request, `Publish now` `What does it do?` on a new authenticator, `Retry` `Switch
  authenticator` when the USB key is unplugged. Past entries may carry quiet chips too ("Copy my ID" under
  "Published on the gateway").
- **As a reply, in place.** Accept and Reject do not open a bottom sheet or a dialog. A *composer* docks under the
  request, like the reply box of a conversation. Accept shows the sentence "Your passphrase unlocks your keys on
  this device only; it is never sent.", the **hint**, a masked field with a reveal button, and `Unlock and approve`.
  A wrong passphrase writes the error under the field and the composer stays open. Reject shows "Reject this
  request?" with its consequence and a red `Reject`. The request stays readable above the composer the whole time.
  The same docked area carries Check my passphrase, Publish (`Not now` / `Publish`) and the two buttons of Destroy
  (`Keep my authenticator`, the wide one, and `Destroy`).
- **As an answer written back.** Once decided, a request thread ends with the guardian's own bubble ("You approved
  this request: 2 keys were unlocked on this device, re-encrypted for the requester and sent to the gateway"), and
  a new entry appears at the top of the journal. Confirmation is something that stays, not a toast that goes.
- **Never greyed.** A command that makes no sense in the current state is not in the palette ("Publish my
  authenticator" disappears once published and "See my publication" replaces it). The only disabled control is a
  submit button whose form is not valid yet, with the reason written next to it (the character counter, the name
  to type).
- **Dangerous actions are far away and slow.** Destroy is the last palette group, in red. Its sheet states what is
  lost, warns about the publication, the pending requests and the age of the last backup, offers `Back up first`,
  and arms the red button only when the guardian's name has been typed.

## 5. How status is communicated

- **The strip** (phone) or the Status block (wide): four vital signs, each an icon, two words and a date:
  `Published 19 Nov` · `2 requests to answer` · `Passphrase OK 30 Nov` · `Backed up 21 Nov`. Each is a door to its
  sheet. Colour is never alone: the icon and the words change with the state (`Not published publish it`,
  `No backup make one`, `Offline was published`).
- **The top of the journal.** The "now" node says when the gateway was last checked and turns grey or red when it
  could not be. Under it, either the pinned cards with a counter, or one calm green entry: "Nothing is waiting for
  you".
- **The story itself.** "Am I published?" has an answer with a date in the journal, and so do "when did I last
  check my passphrase?" and "do I have a backup?".
- **Problems are entries too**, written in plain words with what was last known: "Your USB key is not connected:
  plug in the key that holds this authenticator (last seen as E:, KINGSTON)". The remembered journal stays readable
  below, greyed, and nothing in it can be acted on. Offline: "I cannot reach the gateway. At the last check (today
  at 07:10) you were published and 2 requests were waiting."
- **Per authenticator.** The Authenticators sheet lists every place with its own chips: Current, Published, 2
  requests, Not connected, Empty (with `Create here` / `Restore a backup here`), Damaged data.

| Healthy | Not published | USB key unplugged | Gateway offline |
|---|---|---|---|
| <img src="screenshots/11_home_healthy_published_400.png" width="210"> | <img src="screenshots/12_home_not_published_400.png" width="210"> | <img src="screenshots/13_home_usb_not_connected_400.png" width="210"> | <img src="screenshots/14_home_gateway_offline_400.png" width="210"> |

## 6. Mapping to `06-ux-redesign.md`

Reference: [specifications/06-ux-redesign.md](../../../specifications/06-ux-redesign.md).

| Need in 06 | Answer in the journal |
|---|---|
| P1, principle 1: one current authenticator, always visible; the location is an attribute | The header names the guardian whose journal is open, with a location pill ("This device", "USB key E:"). Changing location is "opening another journal" (§5.3): one card per place. |
| P2: the selection is remembered | Unchanged: the journal of the last authenticator reopens. When it is not reachable, its remembered journal is shown with Retry and Switch (state `UNAVAILABLE`). |
| P3, principle 3: main tasks up front, rare ones away | Main tasks are chips on pinned entries. Rare ones are palette commands, grouped, with Destroy last and alone. |
| P4: publication state visible | First vital sign, a pinned "Publish your authenticator" card until it is done, then a dated entry with "Copy my ID". |
| P5: requests up front, with a counter | Pending requests are the first thing in the journal, with Accept and Reject on the card itself. The count is on the strip, on the Requests chip and next to "Waiting for you". |
| P6: hint shown on Accept; a wrong passphrase keeps the prompt open | The accept composer (§4 above), with the copy of 06 §6.3. |
| P7: guided creation, passphrase confirmed and explained, next steps suggested | Five questions (where, name, passphrase with confirmation and live counter, hint, safety recap with acknowledgement), key generation shown inside the conversation, then "Publish it (Recommended) / Make a backup / Later". Whatever is skipped waits at the top of the journal. |
| P8, principle 5: plain language first | Entries are sentences. Identifiers are shortened and monospaced. Full IDs, key lists and paths are in "Technical details" (an expander in a request, a sheet for the authenticator). |
| P9: language persisted, settings in one place | Settings sheet (language, appearance, gateway URL with Test connection, automatic check, journal, about). Language is also in the wizard header, in the palette and in the wide column. |
| Principle 2: state detected, not asked; one next step per state | Splash "Looking for your authenticator…", the "now" node, and one pinned entry per thing to do, each with one filled chip. |
| Principle 4: guided flows, no unexplained greyed control | See "Never greyed" in §4. |
| Principle 6: errors where the user acted | Under the field, in the composer or in the conversation. Background problems are pinned entries, not snackbars. |
| Principle 8: responsive | One pane below 900 px, three columns at or above. |
| §3 local states | `READY`: the journal. `NONE`: the conversation. `UNAVAILABLE`: pinned alert, greyed memory, Retry and Switch. `CORRUPTED`: "Damaged data" card in Authenticators, not selectable. |
| §3 remote states | `PUBLISHED`, `NOT_PUBLISHED`, `OFFLINE` are prototyped (strip, pinned entry, last known state greyed). `OUT_OF_SYNC`, `FOREIGN_SECRET`, `NO_SECRET`, `DISABLED` are not; each would be one pinned entry with its explanation and one chip ("Show details", "Check now"). |
| §5.1 wizard: create / restore / use an existing one | The three answers of the first question; restore and existing each have their own short conversation. |
| §6 inbox, detail, accept, reject | Journal filtered on Requests; request thread (requester's message, a one-line summary by the journal, recordings with expanders, technical details); composers. |
| §7 menu features | All are palette commands and sheets: Check my passphrase, Make a backup / Restore, Technical details, Settings, Help, About (in Settings), Destroy. The backup explanation and the "Type {owner} to confirm" rule of 06 are kept. |
| §9 optional features | "Suggest one" in the passphrase composer (5 random words, shown in clear). QR code on the guardian card. Batch approval and notifications are not prototyped. |

### Where it departs from 06, and why

1. **No bottom navigation bar, no rail, no ⋮ menu** (06 §4, principle 8). The app has two destinations and the second
   one (Requests) is a subset of the first one's story, so a filter does the job of the tab. The ⋮ menu of 06 holds
   seven items of unequal weight; the palette holds the same items with search, state-aware suggestions and a hint
   of the current value next to each. The command bar is always visible and worded as a question, which also
   answers the "what can I do here?" of a first-time user.
2. **Composers instead of bottom sheets and dialogs** (06 §6.3, §6.4, §8), including for the confirmations of
   irreversible actions. A modal hides the request the guardian is deciding on. The composer keeps it in view, and
   it is the same component on a phone and on a desktop, where 06 needs a sheet and a dialog. Irreversible actions
   still take two deliberate steps, the second one on a button that states the action; Destroy also needs the
   typed name.
3. **A local journal log, which 06 does not have.** 06 derives the whole screen from the keystore and the gateway.
   The journal also remembers local events (passphrase checked, backup saved, published) and the last known state
   of an authenticator that is unplugged or offline. It holds no passphrase, no key and no gateway secret; it can
   be erased from Settings without harming the authenticator; request history is rebuilt from the gateway.
   This is new data to specify: content, location, retention.
4. **Two new vital signs: passphrase last checked, last backup.** 06 has a health line about keys. Forgetting the
   passphrase and losing the device are the two ways a guardian silently stops being one, so they are on the home
   with dates, and "Suggested now" proposes them when they are old. They depend on the log of point 3.
5. **Confirmations become journal entries instead of toasts** (06 §8). A toast is missed if the guardian looks
   away; an entry is still there next month. Only "Authenticator ID copied" stays a toast.
6. **A conversation instead of a stepper form** (06 §5.1). Same steps, same rules and same texts. One question at
   a time puts the explanation next to the field it explains, earlier answers stay visible with an "Edit" link,
   and the last message hands over to the journal the guardian will live in afterwards.
7. **Not the stock Material 3 look** (06 principle 7). The controls are still Flet's Material controls; the
   palette, the typefaces and the shapes are specific. The purpose is to look like a record one can trust and read,
   and to be told apart from the reference reimplementation at a glance.
8. **Breakpoint at 900 px instead of 840 dp**, because three columns need the room.

## 7. Trade-offs and risks

- **A command palette is unusual for non-technical users.** It is mitigated by the wording of the bar, the
  "Suggested now" group and the fact that the vital signs lead to the same sheets. It should be tested with real
  guardians before anything else; the fallback is to keep the journal and add a plain "More" list.
- **The journal is often almost empty.** Most guardians receive few requests. The calm entry and the strip then
  carry the screen, and the proposal looks less rich than in these screenshots.
- **The journal can also grow long.** A busy guardian needs paging or folding by month, and a search in the journal
  itself; neither is prototyped.
- **The log is one more thing to store, migrate and explain.** For a USB authenticator there is a real choice:
  keep the log on the computer (the story does not follow the key) or on the key next to the keystore (the story
  follows, at the price of more writes to the key). Without the log, the design degrades to what the gateway and
  the keystore can tell: creation, publication state, requests.
- **The first-person voice** must stay sober. It doubles the translation effort for tone, and some users of a
  security tool may find it out of place. The French strings in the prototype are partial.
- **Inline confirmation is lighter than a modal dialog.** A hurried guardian meets less friction before Reject or
  Publish than with the dialogs of 06.
- **More custom code than the stock navigation bar, app bar and bottom sheet:** the timeline, the palette, the
  composers and the keyboard handling (`Ctrl K`, Escape) are hand-built and have to be maintained and made
  accessible (reading order of the timeline, contrast of the muted text on cream, to be measured against 4.5:1).
- **Fonts:** Spectral and IBM Plex Mono add about 1 MB to the package (SIL Open Font License, texts in
  `assets/fonts/`).
- **Limits of the prototype:** the QR code is a drawn placeholder and cannot be scanned; file pickers and "Erase
  the journal history" are not wired; Share only copies the ID; the states listed as not prototyped in §6 are
  missing.

## 8. Screenshots

All are in `screenshots/`, named `NN_<screen>_<width>.png`: 400 x 860 for the phone, 1280 x 800 for the desktop.

| # | Screen or state | 400 | 1280 |
|---|---|---|---|
| 01 | First launch: the journal introduces itself | [400](screenshots/01_welcome_400.png) | [1280](screenshots/01_welcome_1280.png) |
| 02 | Wizard: where to keep it (read-only key explained) | [400](screenshots/02_wizard_location_400.png) | |
| 03 | Wizard: name | [400](screenshots/03_wizard_name_400.png) | |
| 04 | Wizard: passphrase, with validation errors | [400](screenshots/04_wizard_passphrase_errors_400.png) | [1280](screenshots/04_wizard_passphrase_errors_1280.png) |
| 05 | The same in French | [400](screenshots/05_wizard_passphrase_errors_fr_400.png) | |
| 06 | Wizard: hint | [400](screenshots/06_wizard_hint_400.png) | |
| 07 | Wizard: recap and safety acknowledgement | [400](screenshots/07_wizard_safety_400.png) | [1280](screenshots/07_wizard_safety_1280.png) |
| 08 | Wizard: keys being generated | [400](screenshots/08_wizard_generating_400.png) | |
| 09 | Wizard: ready, next steps | [400](screenshots/09_wizard_ready_400.png) | |
| 10 | Home: requests pending | [400](screenshots/10_home_requests_pending_400.png) | [1280](screenshots/10_home_requests_pending_1280.png) |
| 11 | Home: healthy and published | [400](screenshots/11_home_healthy_published_400.png) | [1280](screenshots/11_home_healthy_published_1280.png) |
| 12 | Home: not published yet, no backup | [400](screenshots/12_home_not_published_400.png) | [1280](screenshots/12_home_not_published_1280.png) |
| 13 | Home: USB key not connected | [400](screenshots/13_home_usb_not_connected_400.png) | [1280](screenshots/13_home_usb_not_connected_1280.png) |
| 14 | Home: gateway unreachable | [400](screenshots/14_home_gateway_offline_400.png) | |
| 15 | Home in French | [400](screenshots/15_home_fr_400.png) | [1280](screenshots/15_home_fr_1280.png) |
| 16 | Command palette | [400](screenshots/16_command_palette_400.png) | [1280](screenshots/16_command_palette_1280.png) |
| 17 | Command palette, searching "pass" | [400](screenshots/17_command_palette_search_400.png) | |
| 18 | Request inbox (journal filtered on Requests) | [400](screenshots/18_requests_inbox_400.png) | [1280](screenshots/18_requests_inbox_1280.png) |
| 19 | Request detail | [400](screenshots/19_request_detail_400.png) | [1280](screenshots/19_request_detail_1280.png) |
| 20 | Accept: passphrase prompt with the hint | [400](screenshots/20_request_accept_passphrase_400.png) | [1280](screenshots/20_request_accept_passphrase_1280.png) |
| 21 | Accept: wrong passphrase, the prompt stays open | [400](screenshots/21_request_accept_wrong_passphrase_400.png) | [1280](screenshots/21_request_accept_wrong_passphrase_1280.png) |
| 22 | Reject: confirmation in place | [400](screenshots/22_request_reject_400.png) | [1280](screenshots/22_request_reject_1280.png) |
| 23 | An accepted request | [400](screenshots/23_request_accepted_400.png) | |
| 24 | A rejected request | | [1280](screenshots/24_request_rejected_1280.png) |
| 25 | Accept in French | [400](screenshots/25_request_detail_fr_400.png) | |
| 26 | Switching between authenticators | [400](screenshots/26_switch_authenticator_400.png) | [1280](screenshots/26_switch_authenticator_1280.png) |
| 27 | Home of the USB-key authenticator | [400](screenshots/27_home_usb_authenticator_400.png) | |
| 28 | Guardian card: ID, QR code, Copy, Share | [400](screenshots/28_guardian_card_400.png) | [1280](screenshots/28_guardian_card_1280.png) |
| 29 | Publish confirmation | [400](screenshots/29_publish_confirmation_400.png) | [1280](screenshots/29_publish_confirmation_1280.png) |
| 30 | Check my passphrase | [400](screenshots/30_check_passphrase_400.png) | |
| 31 | Check my passphrase: result | [400](screenshots/31_check_passphrase_ok_400.png) | |
| 32 | Backups: export and import | [400](screenshots/32_backup_export_import_400.png) | [1280](screenshots/32_backup_export_import_1280.png) |
| 33 | Restore from a backup (conversation) | [400](screenshots/33_restore_wizard_400.png) | |
| 34 | "I already have one" (conversation) | [400](screenshots/34_existing_wizard_400.png) | |
| 35 | Settings | [400](screenshots/35_settings_400.png) | [1280](screenshots/35_settings_1280.png) |
| 36 | Help | [400](screenshots/36_help_400.png) | [1280](screenshots/36_help_1280.png) |
| 37 | Danger zone | [400](screenshots/37_danger_zone_400.png) | [1280](screenshots/37_danger_zone_1280.png) |
| 38 | Danger zone, name typed, button armed | [400](screenshots/38_danger_zone_armed_400.png) | |
| 39 | Technical details | [400](screenshots/39_technical_details_400.png) | |
| 40 | Night theme: home | [400](screenshots/40_night_home_400.png) | [1280](screenshots/40_night_home_1280.png) |
| 41 | Night theme: accepting a request | [400](screenshots/41_night_request_400.png) | |
| 42 | Splash: detection at launch | [400](screenshots/42_splash_400.png) | |

### A few more, at full size

Request thread with the accept composer, the journal still in view:

![Accepting a request on a wide screen](screenshots/20_request_accept_passphrase_1280.png)

The palette over the journal:

![Command palette on a wide screen](screenshots/16_command_palette_1280.png)

The first launch, with the cover of the journal and its chapters:

![First launch on a wide screen](screenshots/01_welcome_1280.png)

A USB authenticator that is not plugged in: its remembered journal, and the list of places:

![USB key not connected, wide screen](screenshots/13_home_usb_not_connected_1280.png)

| Switching | Guardian card | Danger zone | Night theme |
|---|---|---|---|
| <img src="screenshots/26_switch_authenticator_400.png" width="210"> | <img src="screenshots/28_guardian_card_400.png" width="210"> | <img src="screenshots/37_danger_zone_400.png" width="210"> | <img src="screenshots/40_night_home_400.png" width="210"> |
