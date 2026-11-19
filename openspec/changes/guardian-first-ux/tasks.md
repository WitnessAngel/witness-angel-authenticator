All paths are relative to `flet_reimplementation/`. Run the tests with `.venv/bin/python -m pytest -q` (Windows: `.venv/Scripts/python -m pytest -q`).

## 1. Preferences and session model (GUI-free)

- [ ] 1.1 Add the new keys of 06 §2.1 to `waflet_authenticator/config_defaults.ini` and typed accessors on `WaAuthenticatorApp` (`current_location`, `current_keystore_uid`, `language`, `auto_status_check`, `status_cache`, `last_backup`, JSON for the two maps); verify with a test that values round-trip through `wakeygen_config.ini` and that no secret, hint or passphrase is ever written there.
- [ ] 1.2 Create `waflet_components/authenticator_session.py` with `map_local_state` (READY, READY_NO_SECRET, KEYS_INCOMPLETE, CORRUPTED, UNAVAILABLE, NONE) on top of `compute_authenticator_status`; verify with tests on the fixture authenticator, the edge-case keystore, a folder without secret, invalid JSON metadata and a missing folder.
- [ ] 1.3 Implement `detect_current_authenticator` (06 §2.2: remembered location, USB match by keystore uid, probe of all candidates, 1 / several / none / corrupted / unplugged outcomes, other-uid-at-location); verify with one test per scenario of `specs/authenticator-detection` "Startup detection", using temporary folders and fake authdevice lists.
- [ ] 1.4 Implement `run_remote_check` (publication lookup with secret, request listing, remote-state mapping incl. OFFLINE and FOREIGN_SECRET, cache read/write keyed by `gateway_url|keystore_uid`, `KeystoreDoesNotExist` invalidation, manual bypass); verify with tests against the existing `fake_gateway` that count the gateway calls per scenario of "Publication status cache".
- [ ] 1.5 Implement `should_auto_check` (launch, switch, URL change, resume with 5-minute throttle, disabled setting) and the local update after accept/reject (move request, decrement count, update cache); verify with unit tests using an injected clock.

## 2. App shell

- [ ] 2.1 Add `run_quiet` to `WaFletApp` (same single executor, no overlay) and make `report_unexpected_error` show "Something went wrong. Please try again." with a Details action; verify with a smoke test that a quiet task leaves the overlay hidden and that the Details dialog shows the exception class and message.
- [ ] 2.2 Add `show_sheet` (BottomSheet below 840 dp, AlertDialog above, registered as current dialog so Escape/Back closes it); verify with a smoke test on a stub page at both widths.
- [ ] 2.3 Switch the theme to Material 3 with seed Blue 900 and `ThemeMode.SYSTEM`, and persist/apply the language from the config before detection (`detect_language` only when unset); verify with a test that a persisted `fr` wins over `LANG=en`.
- [ ] 2.4 Create `SplashScreen` as `home_screen`: runs detection with `run_quiet` and routes to shell, wizard, or shell + switch sheet; verify with smoke tests for the three outcomes.
- [ ] 2.5 Create `ShellScreen` with "My authenticator" and "Requests" destinations (NavigationBar < 840 dp, NavigationRail ≥ 840 dp, pending badge), rebuilt on breakpoint crossing via `page.on_resized`; verify with a smoke test that the badge shows the session's pending count and that both layouts build.
- [ ] 2.6 Wire triggers: `page.on_app_lifecycle_state_change` RESUME → `should_auto_check`; F5 / Ctrl+R → manual refresh; verify with a smoke test that simulates a RESUME event before and after 5 minutes and counts gateway calls.

## 3. Welcome wizard

- [ ] 3.1 Create `WizardScreen` with the welcome step (three choice cards, language selector) and the step machine (Back = previous step, Next enabled only when valid); verify with a smoke test that walks the steps.
- [ ] 3.2 Location step: cards for internal storage, USB keys (desktop), "Other folder…", live probe messages, "Use this one" for an occupied location; verify with tests on a read-only parent and an initialized folder.
- [ ] 3.3 Identity and passphrase steps: masked fields with reveal toggle, confirmation, live counter, hint-contains-passphrase check after NFKC, 100-character limits, no `¤` bypass; verify with a test per validation scenario of `specs/onboarding-wizard`.
- [ ] 3.4 Safety step and generation step: mandatory checkbox, labelled progress per key, `can_go_back()` False during generation, rollback message with Try again (passphrase fields cleared); verify with a smoke test that injects a failing keygen and checks the folder is gone.
- [ ] 3.5 Ready step: Publish it (confirmation naming the gateway) / Make a backup / Later; the new authenticator is remembered; verify with a smoke test using the fake gateway that ends on the shell with the "Published" chip.
- [ ] 3.6 Restore path (ZIP pick → empty target → `import_authenticator` → offer Check) and existing path (candidate list, "Create one here?"); verify with tests using the fixture authenticator zipped on the fly and an invalid archive.

## 4. Dashboard and overflow features

- [ ] 4.1 `DashboardPane`: top bar with owner title, location chip, Refresh, ⋮ menu; identity card with Copy (`ft.Clipboard`) and Share (`ft.Share` on mobile, dialog on desktop); verify with a smoke test that Copy puts the full keystore uid in a mocked clipboard.
- [ ] 4.2 Publication card per remote state (06 §3 table) with Publish confirmation, refusal explanations for missing keys / no keypair, Out of sync details; verify with smoke tests per remote state using session fakes.
- [ ] 4.3 Requests card (first when pending > 0, singular/plural texts, relative "Checked …", not-published explanation) and health line (missing keys, "Not backed up yet"); verify with smoke tests for 0, 1 and 3 pending requests.
- [ ] 4.4 Error states CORRUPTED and UNAVAILABLE with Retry and Switch authenticator, no Destroy; verify with smoke tests on invalid JSON metadata and an unplugged remembered USB key.
- [ ] 4.5 Check passphrase sheet (hint shown, autofocus, inline result, Try again) on the blocking worker; verify with the fixture passphrase (success) and a wrong one (sheet stays open).
- [ ] 4.6 Back up: explanation text, `FilePicker.save_file`, export to temp then move, `last_backup` recorded, toast; verify with a test that the saved ZIP matches the 04 §2.4 name pattern and that the health line no longer nags.
- [ ] 4.7 `TechnicalDetailsScreen` (full ID, path, keypairs, gateway, remote state with last check, version); verify with a smoke test on the fixture authenticator.
- [ ] 4.8 `DangerZoneScreen` (published warning, Back up first, typed owner confirmation, case-sensitive, `DELETE`/`SUPPRIMER` fallback, OI-19 guard, then forget current + re-run detection); verify with tests for the typed-confirmation and after-destruction scenarios.

## 5. Switch authenticator

- [ ] 5.1 Switch sheet listing candidates with quiet probes and per-row placeholders, "Current" marker, "Choose another folder…", Rescan; verify with a smoke test on a mixed set (authenticator, empty, damaged).
- [ ] 5.2 Switching persists the location and uid, reloads the dashboard and triggers a remote check; damaged/invalid rows do not switch; verify with a test that the next detection returns the switched authenticator.
- [ ] 5.3 Empty-location actions "Create here" / "Restore a backup here" opening the wizard at the right step with the location preset; verify with a smoke test.
- [ ] 5.4 Desktop hot-plug: 3-second rescan timer while the sheet is open, stopped on close; verify with a test that injects a changing authdevice list and checks the timer stops.

## 6. Requests inbox

- [ ] 6.1 Refactor `screens/authenticator_revelation_requests.py` into `InboxPane` (Pending (n) / History with status chips, whole-row tap, container count, relative dates, empty states, reuse of the session's fetched list); verify with smoke tests on `list_authenticator_revelation_requests.response.json`.
- [ ] 6.2 Inline error banner with Retry keeping the greyed previous list, and the not-published explanation with Publish; verify with fake-gateway errors (network, `KeystoreDoesNotExist`, `AuthenticationError`).
- [ ] 6.3 `RequestDetailScreen` / right pane (summary sentence, containers with expandable per-key details and key/value metadata, Technical details with "Requester's response key", Back to inbox); verify with a smoke test on the fixture request.
- [ ] 6.4 Sticky Accept/Reject bar for PENDING only; hide Accept with the reason for OI-03 cases; verify with fixture variants (non-RSA_OAEP key, empty request list).
- [ ] 6.5 Accept sheet (no-send explanation, hint, autofocus, Enter submits, "Unlocking keys…", Back ignored, inline wrong-passphrase error without gateway call, single toast, local update of badge and dashboard); verify with a test that accepts the fixture request with a wrong then correct passphrase, decrypts the results with `claimant_response_private_key.pem` back to `expected_plaintexts.json`, and asserts exactly one accept call.
- [ ] 6.6 Reject confirmation (texts of 06 §6.4, error-coloured button, local update); verify with a test that Cancel makes no gateway call.

## 7. Settings, help, strings

- [ ] 7.1 `SettingsScreen` replacing the settings dialog: gateway URL with inline https validation and Test connection, language (immediate + persisted), automatic check toggle, version line; verify with tests for `http://` refusal, a reachable fake gateway, and the toggle suppressing resume checks.
- [ ] 7.2 Help page regrouping the 02 help paragraphs by topic plus the glossary; About dialog; verify with a smoke test in EN and FR.
- [ ] 7.3 Add every new msgid of 06 to `waflet_components/locale_fr.py` (marked `NEW`) and remove the catalogue entries used only by the deleted screens; verify with a test that walks all screens in French and finds no msgid without a translation (helper that records misses in `tr._`).
- [ ] 7.4 Remove `screens/authenticator_management.py`, `authenticator_creation_form.py`, `authenticator_publication_form.py` and their registrations; verify that `python -m pytest -q` passes and `test_import_every_module` lists only the new screens.

## 8. Integration and documentation

- [ ] 8.1 Rewrite `tests/test_smoke.py` for the new screens and keep `tests/test_services.py` green; verify the full suite passes.
- [ ] 8.2 Run the app in web mode (`main(view=ft.AppView.WEB_BROWSER, port=8550)`) and walk through: first launch → wizard create → publish (fake or test gateway) → dashboard; switch to a custom folder; inbox accept/reject with a test gateway; settings language switch; verify there is no server traceback and capture screenshots of each screen at 400 dp and 1200 dp widths.
- [ ] 8.3 Update `flet_reimplementation/README.md` (structure, new screens, OI-25 now persisted, verification done) and `SPEC_GAPS.md` with anything 06 did not specify; fold those gaps back into `specifications/06-ux-redesign.md`; verify the anchor-link check over `specifications/*.md` reports no broken link.

## 9. Optional (06 §9)

- [ ] 9.1 (optional) Passphrase suggestion: 5 words from bundled EN/FR diceware lists with `secrets.choice`; verify entropy ≥ 64 bits by list size and that the safety checkbox is still required.
- [ ] 9.2 (optional) QR code of the full Authenticator ID in Share and Technical details; verify by decoding the generated image in a test.
- [ ] 9.3 (optional) Batch approval of several pending requests with one passphrase entry and a result summary; verify with two fixture requests accepted in one go.
