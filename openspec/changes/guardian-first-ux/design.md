## Context

See `proposal.md` for the motivation. The UI reference (screens, texts EN/FR, state tables, diagrams) is `specifications/06-ux-redesign.md`; the requirements are in `specs/`. This document only covers how to build it in `flet_reimplementation/` (Flet 1.0).

Current state of the Flet app that shapes the approach:
- `waflet_components/authenticator_services.py` holds **all** business logic, GUI-free and tested (`compute_authenticator_status`, `create_authenticator` with rollback, `check_authenticator_passphrase`, `export_authenticator`, `import_authenticator` with validation, `destroy_authenticator` with guard, `get_publication_status`, `check_publishable`, `publish_authenticator`, `list_revelation_requests`, `check_revelation_request_acceptable`, `accept_revelation_request`, `reject_revelation_request`).
- `storage.py` provides storage roots, folder probes, USB discovery (`list_usb_authdevices`), the candidate list (`list_authenticator_locations`) and the 01 §4.4 migration (`migrate_custom_dir`).
- `app_base.py` (`WaFletApp`) provides a single-thread worker with a **blocking** spinner overlay (`run_in_background`), a dialog registry, Back handling through a parent-screen chain (`go`, `handle_back`, `Screen.parent_screen`, `Screen.can_go_back`), and a settings dialog.
- `waflet_authenticator/app.py` registers 5 screens and holds the shared state (`selected_authenticator_dir`, `selected_revelation_request`, `custom_folder`, `gateway_url`).
- Tests: `tests/test_services.py` (service layer against the fixtures and a fake gateway) and `tests/test_smoke.py` (screens built on a stub page).

Constraints: on-disk and wire formats are untouched (04 §0); one background worker, never concurrent key operations (01 §2.3); config file name and existing keys unchanged.

## Goals / Non-Goals

**Goals:**
- Keep business logic in the service layer; new logic (detection, remote-check orchestration, cache, state mapping) is GUI-free and unit-tested with the existing fixtures and fake gateway.
- One navigation shell with two destinations, responsive (bar vs rail), plus pushed pages for detail, settings, technical details, danger zone, and a separate wizard flow.
- Non-blocking gateway checks; blocking overlay kept for crypto operations.

**Non-Goals:**
- Native SAF / security-scoped bookmark grants (still unavailable in Flet 1.0; OI-16 stays partially fixed).
- Packaging (`flet build`), icons, store metadata.
- The optional features of 06 §9 (passphrase suggestion, QR code, batch approval, notifications) beyond the tasks explicitly marked optional.
- Any change to the Kivy 1.5 app.

## Decisions

### D1. A GUI-free "session" model in a new `waflet_components/authenticator_session.py`
It holds the current authenticator and its derived states, and exposes pure functions:
- `detect_current_authenticator(roots, config_view, custom_folder, authdevices) -> DetectionResult` (selected location | several candidates | none | unavailable | corrupted), implementing 06 §2.2. It reuses `list_authenticator_locations` and `compute_authenticator_status`.
- `map_local_state(status_dict) -> LocalState` (`READY`, `READY_NO_SECRET`, `KEYS_INCOMPLETE`, `CORRUPTED`, `UNAVAILABLE`, `NONE`).
- `run_remote_check(authenticator_dir, gateway_proxy, cache_entry, manual) -> RemoteCheckResult` (remote state + grouped requests + new cache entry). It wraps `get_publication_status` and `list_revelation_requests` and applies the cache rule of 06 §2.3.
- `should_auto_check(last_checked_at, now, trigger, auto_enabled) -> bool` (5-minute throttle on resume).

*Why:* the screens stay thin and every scenario of `specs/authenticator-detection` becomes a unit test with the existing `fake_gateway` fixture. *Alternative:* put the logic in the dashboard screen, as 1.5 did. Rejected: it is untestable without a page, and it duplicates the logic between the dashboard and the switch sheet.

### D2. Persisted preferences through `AppConfig`, with JSON values for the maps
New keys (06 §2.1) are added to `waflet_authenticator/config_defaults.ini` and accessed through typed properties on `WaAuthenticatorApp` (`current_location`, `current_keystore_uid`, `language`, `auto_status_check`, `status_cache`, `last_backup`). `status_cache` and `last_backup` are JSON strings, so the INI format stays flat. The location is stored as a **type** plus the keystore uid, not as a path: the internal path comes from the roots, the custom path from the existing `custom_authenticator_dir`, and USB keys are found again by uid. *Alternative:* store the absolute path of the current folder. Rejected: drive letters and mount points change, and on iOS the container path changes (OI-16).

### D3. Two worker modes: blocking and quiet
`run_in_background` keeps its behaviour (overlay, used for keygen, Check, Accept, Reject, Export, Import, Destroy, Publish). A new `run_quiet(task, on_success, on_error)` uses the **same single executor** without the overlay; the caller shows its own progress indicator (card or list). Remote checks and location probes use it. *Why:* the specs require checks not to block input, and 01 §2.3 requires one worker. Queuing a check behind a keygen is acceptable: it only delays the check. *Alternative:* a second network-only executor. Rejected: an Accept and a background listing could then hit the gateway concurrently, and ordering between "request accepted" and "list refreshed" would no longer be guaranteed.

### D4. Navigation: a shell view plus pushed views, and a separate wizard view
- `ShellScreen` builds one `ft.View` holding a `NavigationBar` (width < 840) or a `NavigationRail` (≥ 840) and the content of the selected destination (`DashboardPane`, `InboxPane`). It reacts to `page.on_resize` to switch layout, and the views are rebuilt in place (same `ft.View` objects), because replacing a view while a sheet is open leaves a sheet that can no longer be closed.
- Pushed screens (`RequestDetailScreen`, `SettingsScreen`, `TechnicalDetailsScreen`, `DangerZoneScreen`) declare `parent_screen = "shell"`, so the existing `go`/`handle_back` chain gives "Back goes up one level". On wide screens the inbox embeds the detail as the right pane, and Back clears the selection.
- `WizardScreen` is a standalone view (no shell). Its steps are internal state, Back moves to the previous step, and `can_go_back()` returns False during generation (reuses the OI-12 mechanism).
- Short tasks (Switch, Accept, Check, Reject confirmation, Publish confirmation) are `ft.BottomSheet` on narrow screens and `ft.AlertDialog` on wide ones, through one helper `app.show_sheet(...)` that registers the sheet in the existing current-dialog registry, so Escape and Back close it.
- Startup: `home_screen` becomes a `SplashScreen` that starts detection with `run_quiet`, then calls `go("shell")`, `go("wizard")`, or opens the switch sheet over the shell.

*Alternative:* Flet routing (`page.route`) with URL-like routes. Rejected: the current app already has a working view-stack mechanism with tested Back semantics; routes add nothing for a non-web app.

### D5. Resume, refresh and hot-plug triggers
- Resume: `page.on_app_lifecycle_state_change`; on `ft.AppLifecycleState.RESUME`, call `should_auto_check(...)` and run a quiet remote check if needed.
- Manual refresh: Refresh action, F5 / Ctrl+R in `_on_keyboard_event`, pull-to-refresh on mobile where available (otherwise the Refresh action).
- USB hot-plug (desktop): while the switch sheet is open, a timer task re-runs `list_usb_authdevices` every 3 s with `run_quiet`; it stops when the sheet closes.

### D6. Local updates after Accept / Reject
After a successful Accept or Reject, the session moves the request from `PENDING` to its new group in the in-memory grouped list and updates `pending_count` and the cache entry immediately, then schedules a quiet refresh. *Why:* the badge and the dashboard react at once (spec), and only one toast is shown (OI-49).

### D7. Platform services
Clipboard: `await ft.Clipboard().set(full_uid)`. Share on mobile: the `ft.Share` service. Back up: `ft.FilePicker().save_file(...)` on desktop and mobile (with the exports folder as initial directory on desktop). The archive is still written by `export_authenticator` to a temporary path, then moved or copied to the chosen destination. Restore and folder choice keep the existing `pick_path` helper (OS picker on mobile, in-app browser on desktop/web).

### D8. Strings
All new EN strings are msgids in code; FR translations go into `waflet_components/locale_fr.py` (components) marked `NEW`, as for 05 §I. Plural forms use two msgids (`"1 pending request"` / `"{n} pending requests"`), chosen in code: the catalog is a dict without plural support.

### D9. Error presentation
`report_unexpected_error` becomes "Something went wrong. Please try again." with a snackbar action "Details", which opens a dialog showing `ExceptionClass: message` and the log file path. Known service errors (`ServiceError` subclasses, gateway errors) keep their specific messages, now shown inline by the calling sheet or banner.

## Risks / Trade-offs

- [Automatic gateway calls at every launch leak usage timing to the gateway and bump `retrieval_count`] → cache (D1) skips the publication lookup once published; setting to disable automatic checks.
- [Queued quiet checks behind a long keygen look stale] → cards show "Checking…" until the result arrives; no timeout needed since the worker always completes.
- [Cache says "published" but the gateway was reset or is a different server behind the same URL] → the request listing raises `KeystoreDoesNotExist`, which drops the entry and re-runs the lookup; a manual refresh always does a full check.
- [Persisting the current location changes the OI-25 behaviour users of 1.5 know] → detection falls back to probing, so a stale or removed location never blocks startup; documented in 05 and 06 §10.
- [Bottom sheets with text fields on mobile can be hidden by the virtual keyboard] → sheets are scrollable and use `use_safe_area`; to be checked on a real device (task 8.x).
- [Flet `NavigationRail` and `NavigationBar` cannot be swapped inside one view without rebuilding it] → the shell rebuilds its view on breakpoint crossings only, keeping pane state in the session model.
- [Hot-plug polling uses WMI or udev every 3 s] → only while the switch sheet is open.

## Migration Plan

- Config: new keys get defaults; existing `custom_authenticator_dir` and `wagateway_url` are read as before. On the first launch of the new UI, `current_location` is empty, so detection probes all locations (same result as 1.5's default when only the internal authenticator exists).
- Code: the old screens are removed in the same change. There is no feature flag: the Flet app is a reference implementation, not a shipped product, and `git` history keeps the 1:1 version of the 1.5 UI.
- Rollback: revert the change; the new config keys are ignored by the old screens.

## Open Questions

- Exact visual assets (illustrations for empty and error states, app logo on the splash): placeholders (Material icons) are acceptable until a designer provides them.
- Whether the "History" view should page or cap the number of requests: the gateway returns all requests in one call, so not needed until volumes grow.
