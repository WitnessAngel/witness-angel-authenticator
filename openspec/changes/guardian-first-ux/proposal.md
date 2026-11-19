## Why

The 1.5 interface is built around **storage locations** rather than around **the guardian's authenticator**. Its home screen is a location picker with a raw status text and seven buttons that grey out. Publication status is visible only on a dedicated screen. Pending decryption requests, the guardian's main duty, are two taps deep and have no counter. The selected location is forgotten at every launch, and first-time users get no guidance. The full analysis is in `specifications/06-ux-redesign.md` §0. Now that the Flet reimplementation (`flet_reimplementation/`) has fixed the 1.5 business-logic bugs, the UI can be redesigned on top of a clean service layer, without touching disk or wire formats.

## What Changes

- **First-run wizard**: when no authenticator is found, a guided flow offers to create one (location → name → passphrase with confirmation → safety acknowledgement → generation → next steps), to restore a ZIP backup, or to use an existing USB key/folder.
- **Startup detection**: the app remembers the current authenticator (location type + keystore uid) and finds it again at launch. If none is remembered, it probes all locations and selects the only authenticator found, asks when several are found, or starts the wizard when none is found.
- **Automatic remote status**: at launch, on authenticator switch, on manual refresh and on resume (throttled to 5 minutes), the app checks whether the authenticator is published and counts its pending requests. A local cache avoids re-querying publication once it is known to be published and in sync.
- **Dashboard focused on the current authenticator**: identity card (owner, ID with copy/share), publication card (status chip + one next-step action, e.g. Publish), requests card (pending count + Review), key health line, error states for damaged or unplugged authenticators.
- **Separate "Switch authenticator" sheet**: lists every location with what it contains, supports hot-plugged USB keys on desktop, and offers "Create here" / "Restore a backup here" for empty locations.
- **Requests up front**: a top-level "Requests" destination with a pending badge; Pending / History views; a request detail with sticky Accept/Reject; an Accept sheet that shows the passphrase hint and keeps the sheet open on a wrong passphrase.
- **Low-use features in an overflow menu**: Check passphrase, Back up (export), Technical details, Settings, Help, About, Destroy (danger zone with typed confirmation). Restore is offered only for empty locations.
- **Settings page**: gateway URL with validation and "Test connection", persisted language, automatic-check toggle.
- **BREAKING (UX only)**: the 1.5 screen layout, labels and navigation are replaced; the location list is no longer the home screen. On-disk authenticator folders, ZIP archives, config keys already in use and gateway calls are unchanged; new config keys are added.

## Capabilities

### New Capabilities
- `authenticator-detection`: finding the current authenticator at startup, persisting it, and the automatic, throttled, cached remote check (publication state + pending request count).
- `onboarding-wizard`: the first-run guided flow (create, restore, use existing) including passphrase confirmation and safety acknowledgement.
- `authenticator-dashboard`: the home view of the current authenticator (identity, publication, requests, health, error states) and the overflow-menu features (check, back up, technical details, destroy, help, about).
- `authenticator-switching`: the dedicated interface to change the current authenticator between internal storage, custom folders and USB keys.
- `revelation-request-inbox`: the Requests destination, request detail, Accept and Reject flows.
- `app-settings`: the settings page (gateway URL, language, automatic check) and persisted preferences.

### Modified Capabilities
<!-- None: openspec/specs/ is empty; the 1.5 behaviour is documented in specifications/02, not as OpenSpec capabilities. -->

## Impact

- **Code**: `flet_reimplementation/` only. New screens replace `waflet_components/screens/authenticator_management.py`, `authenticator_creation_form.py` and `authenticator_publication_form.py`; `authenticator_revelation_requests.py` is refactored. `app_base.py` gains the navigation shell, responsive layout and non-blocking progress. `config.py`, `i18n.py`/`locale_fr.py` and `storage.py` gain small additions. `authenticator_services.py` keeps its business logic and gets a few read-only helpers.
- **Config**: new keys in `wakeygen_config.ini` (`current_location`, `current_keystore_uid`, `language`, `auto_status_check`, `status_cache`, `last_backup`); no secret is ever written there.
- **Gateway**: same JSON-RPC methods; calls happen automatically at launch and resume (throttled, cached), so `get_public_authenticator` retrieval counts grow less than with a check on every launch.
- **Specs**: `specifications/06-ux-redesign.md` (new, the UI reference for this change), README and 05 (OI-25 now persisted). 03 and 04 are unchanged.
- **Tests**: `flet_reimplementation/tests/` smoke tests are rewritten for the new screens; service tests stay.
