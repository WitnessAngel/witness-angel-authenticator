# 05 - Open issues and dispositions

Single list of the bugs, inconsistencies, risks and product questions found in the 1.5 code. It replaces the four separate lists that used to end files 01-04 (old numbers are kept in the "Formerly" column so older notes still resolve). Citation prefixes: see the [README](README.md#source-baseline-and-citation-prefixes).

## Dispositions

Each item has one disposition. It tells a reimplementer what to do.

| Disposition | Meaning for a reimplementation |
|---|---|
| **keep** | Wire or disk compatibility depends on it. Reproduce it exactly, even if it looks odd. |
| **fix** | A bug. Do not reproduce it. The "Recommendation" column gives the intended behaviour; it never changes what goes on the wire or on disk. |
| **decide** | A product or security choice. The 1.5 behaviour is given; the product owner must confirm or change it. Until then, the recommendation applies. |
| **info** | Repository hygiene or build detail of the Python app. No effect on a reimplementation. |

Severity: **high** (data loss, security, or a feature that cannot work), **medium** (wrong behaviour a user will hit), **low** (cosmetic or rare).

## A. Revelation requests (Accept / Reject)

| ID | Sev. | Issue (1.5 behaviour) | Disp. | Recommendation | Formerly | Evidence |
|---|---|---|---|---|---|---|
| OI-01 | high | **Accept with a missing private key.** On `KeyDoesNotExist` the loop still uses `key_struct_bytes`. For the first item it is unbound (`UnboundLocalError` snackbar, nothing sent). For a later item it holds the *previous* item's plaintext, which is re-encrypted for the claimant and sent with status `PRIVATE_KEY_MISSING`. The gateway then **rejects the whole call** (non-`DECRYPTED` status with non-empty data, rule 5 of [03 §7.3](03-business-logic.md#73-accept-the-decryption-algorithm)). This is a functional blocker, not a leak: nothing is stored, and the data was encrypted to the claimant's own response key anyway. Such a request can never be accepted from the app. | fix | For a missing private key send `PRIVATE_KEY_MISSING` with `symkey_decryption_response_data = b""` ([03 §7.4](03-business-logic.md#74-required-behaviour-vs-current-behaviour-for-missing-private-keys)). | 02 #1, 03 O-1 | `COMP/screens/authenticator_revelation_request_detail.py:209-238`, `SERVER/apps/wagateway/core.py:305-324` |
| OI-02 | low | The claimant's response public key is parsed with `key_algo=cipher_algo` (the authenticator key's algorithm) instead of `revelation_response_key_algo`. It works only while both are `RSA_OAEP`. | fix | Parse it with `revelation_response_key_algo`, after the check of OI-03. | 02 #2, 03 O-3 | `…_detail.py:228` |
| OI-03 | medium | **Unspecified inputs.** (a) `revelation_response_key_algo` other than `RSA_OAEP`: the gateway accepts any `SUPPORTED_CIPHER_ALGOS` value at submit; the app then fails inside `encrypt_bytestring` (generic snackbar). (b) A target key `key_algo` other than `RSA_OAEP`: the `assert` in `TrusteeApi` is stripped in release builds (OI-40), so the private-key lookup fails with `KeyDoesNotExist` and falls into OI-01. (c) An empty `symkey_decryption_requests` list: the gateway accepts it at submit but refuses `accept` with an empty results list (`And(len, …)`), so the app's Accept always ends in an error snackbar. (d) Duplicate `symkey_decryption_request_data`: refused by the gateway at submit, so it cannot occur with the real gateway. | fix | (a), (b): refuse before decrypting anything, with a dialog "Unsupported algorithm in this request" and no gateway call; the guardian can still Reject. (c): disable Accept and show "This request contains no key to decrypt"; Reject stays available. (d): process each distinct value once and send one result per distinct value. Also refuse Accept/Reject of a request that is not `PENDING` ("Only pending requests can be accepted or rejected"; defensive, the buttons are already disabled). Texts: §I. | new (review G-3) | `SERVER/apps/wagateway/core.py:139-145, 256-268, 355`; `CRYPTO/trustee.py:207` |
| OI-04 | medium | `DecryptionError` / `DecryptionIntegrityError` (corrupted request data) is not caught. Accept aborts with the generic snackbar. `CORRUPTED` and `METADATA_MISMATCH` are never produced ("FIXME"). | fix | Send `CORRUPTED` with empty response data for that item and continue with the others. `METADATA_MISMATCH` stays unused (the app never sees cryptainer metadata it could check). | 03 O-2 | `…_detail.py:222` |
| OI-05 | medium | An unknown `revelation_request_status` from the gateway raises `KeyError` while grouping. The tabs keep stale content and only the generic snackbar appears. The status lists are hand-copied from the server ("KEEP IN SYNC"). | fix | Ignore (and log) requests whose status is not `PENDING`/`ACCEPTED`/`REJECTED`; show the others. | 02 #20, 03 O-18 | `COMP/screens/authenticator_revelation_request_management.py:91-97`, `…_detail.py:36` |
| OI-06 | low | Reject logs "Accepting decryption request". The Accept/Reject enabling test compares the tab status with `SymkeyDecryptionStatus.PENDING` (same string `"PENDING"` as the request status). | info | Compare against the request status `PENDING`. | 03 O-14 | `…_detail.py:53, 259` |
| OI-07 | medium | Accept re-decrypts the private key (PBKDF2 + RSA) for every item; there is no caching. | fix | Load each private key once per Accept. | 03 O-15 (part) | `CRYPTO/trustee.py:219-223` |
| OI-08 | low | `TrusteeApi` tries each private key with *no passphrase* first. An unprotected private key dropped in the folder would be used silently. | keep | Readers MUST accept unencrypted keys ([04 §4.3](04-data-and-protocols.md#43-private-key-pem-passphrase-protected)). Writers MUST always encrypt. | 03 O-16 | `CRYPTO/trustee.py:94` |
| OI-09 | low | The app assumes all private keys share one passphrase (Accept aborts at the first `KeyLoadingError`). The format does not enforce it; Check reports per key. | keep | Same assumption is fine: the app always creates keys with one passphrase. | 03 O-17 | `…_detail.py:218-220`, `witness-angel-cryptolib/docs/cryptolib_concepts.rst:46` |

## B. Creation, Check, passphrase

| ID | Sev. | Issue (1.5 behaviour) | Disp. | Recommendation | Formerly | Evidence |
|---|---|---|---|---|---|---|
| OI-10 | high | **Test back door.** A passphrase starting with `¤` skips the 20-character minimum, in production builds. | fix | Remove it. | 02 #24, 03 O-6 | `COMP/screens/authenticator_creation_form.py:76-81` |
| OI-11 | medium | **No rollback on failed creation.** If key generation fails after the metadata was written, the folder stays "initialized" with 0-2 keypairs, and a retry fails with `KeystoreAlreadyExists`. The CLI deletes the folder on failure. | fix | Follow the CLI: on any failure delete the folder (or write into a temporary sibling folder and rename at the end). | 02 #6, 03 O-4 | `authenticator_creation_form.py:102-136` vs `CRYPTO/operations.py:84-89` |
| OI-12 | medium | **ESC/BACK during key generation** navigates to the main screen while the worker keeps running; the user may then act on a half-written folder. The on-screen Back arrow is disabled. | fix | Ignore ESC/BACK while generation runs. | 02 #5 | `AUTH/waauthenticator/waauthenticator_gui.py:92-105` |
| OI-13 | medium | **Passphrase fields are never masked** (create form, Check dialog, Accept dialog). Only the create field is overwritten with `***` after submit. | decide | Mask them, with an optional "show" toggle. | 02 #4 | `COMP/widgets/layout_components.kv:242-244`, `COMP/screens/authenticator_creation_form.kv:36-38` |
| OI-14 | medium | **Weak, unpinned KDF.** wacryptolib does not set `iteration_count`, so new private keys get the pycryptodome default: **1000** PBKDF2-HMAC-SHA1 iterations with the pinned 3.20 (and with 3.21-3.24), 600000 with 4.x. Upgrading the library silently changes the format of *new* keys. The 20-character minimum partly compensates. | decide | Readers MUST accept any iteration count ([04 §4.3](04-data-and-protocols.md#43-private-key-pem-passphrase-protected)). Writers SHOULD pin the count explicitly. 1000 keeps Check/Accept instant on the pure-Python backend; a higher count (for example 100000) is stronger but slower on old phones. Pick one and write it down. | 03 O-5, 04 P-1 | `CRYPTO/_crypto_backend/pycryptodome.py:365-369` |
| OI-15 | low | The Check result cannot tell a wrong passphrase from a corrupted PEM (both `KeyLoadingError`). Public keys are not checked against private keys. | decide | Acceptable. Optionally check that each public key matches its private key. | - | `CRYPTO/keygen.py:105-126` |

## C. Local storage, Import, Export, Destroy

| ID | Sev. | Issue (1.5 behaviour) | Disp. | Recommendation | Formerly | Evidence |
|---|---|---|---|---|---|---|
| OI-16 | high | **Custom folder not remembered on iOS** (empty TODO file). The absolute path stored in `custom_authenticator_dir` breaks when the app container path changes (reinstall, update, restore). On start the stale path is used, and the folder chooser silently falls back to `EXTERNAL_APP_ROOT`. | fix | Store the location as an OS access grant (security-scoped bookmark on iOS, persisted SAF tree URI on Android) or as a path relative to `Documents`, as described in [01 §4.4](01-architecture-and-platform.md#44-folder-access-requirement-level). | 01 #1, 02 #16 | `AUTH/waauthenticator/waauthenticator_gui.py:110-112`, `COMP/screens/authenticator_management.py:195-220` |
| OI-17 | medium | **Optional metadata fields crash the screens.** The schema makes `keystore_secret` and `keystore_passphrase_hint` optional (older or foreign keystores may lack them). The main screen reads `metadata["keystore_passphrase_hint"]` → `KeyError` → error snackbar; the new row is highlighted but status, info text and selected directory keep the previous row's values, so the buttons act on the previous folder ([02 §3.3](02-ux-and-screens.md#33-status-computation-ternary)). The Publish screen (status refresh *and* publication), the request list, Accept and Reject read `metadata["keystore_secret"]` → `KeyError`. No migration adds a secret. | fix | Show a missing hint as empty. Without a secret, show "This authenticator has no gateway secret and cannot be published or receive requests" and disable Publish/Authorizations. Never invent a secret for an already published authenticator. | 03 O-7, review G-8 | `COMP/screens/authenticator_management.py:335`, `COMP/screens/authenticator_publication_form.py:67`, `…_management.py:107`, `…_detail.py:244, 265` |
| OI-18 | medium | Metadata that is not valid JSON raises `JSONDecodeError`; a `$binary` with an unsupported subType raises `TypeError`. The main screen only catches `SchemaValidationError`, so the generic snackbar appears instead of "Invalid authenticator data", with the same stale state as OI-17. (POC branch only: on `wakeygen_stable`, invalid JSON raised `SchemaValidationError`.) | fix | Treat every parse or schema error as "Invalid authenticator data". | 03 O-13 | `AUTH/extjson.py:57-65`, `CRYPTO/keystore.py:89-109`, `authenticator_management.py:297-302` |
| OI-19 | high | **Destroy has no guard.** It runs `rmtree` on the selected folder without checking `is_authenticator_initialized()` (the CLI does). Only the button enabling rule protects arbitrary folders. Other `OSError`s than "not found" give the generic snackbar and may leave a partial deletion. | fix | Re-check "initialized" right before deleting. Report I/O errors with a clear message. | 02 #14, 03 O-8 | `authenticator_management.py:458-471` vs `CRYPTO/operations.py:126-130` |
| OI-20 | medium | **Import is unchecked.** The ZIP is extracted over the target folder, may overwrite files, and nothing is validated (the success dialog says so). Only the `.zip` extension is filtered. | decide | Extract to a temporary folder, validate the metadata and the key file names, then move into place; refuse if the target is not empty. An archive whose metadata is valid but which holds **zero keypairs** is invalid too. Texts: §I. | 02 #13, 03 O-9 | `authenticator_management.py:382-398` |
| OI-21 | medium | The ZIP export and the metadata file hold the gateway bearer secret and the hint in clear, with default file permissions. The export dialog says to keep the archive safe but not why. | decide | Keep the format (it is the backup format). Explain in the dialog that the archive gives gateway access to the requests. | 03 O-10, 04 P-12 | `authenticator_management.py:400-437` |
| OI-22 | low | Writes are not atomic (no temp file + rename, no fsync) for metadata and PEM files. An interrupted write leaves a truncated PEM that later reports as "wrong passphrase". | fix | Write atomically. The file content does not change. | 04 P-8 | `CRYPTO/keystore.py:532-542` |
| OI-23 | low | `free_keys/` pool, `keystore_pool/` and `cryptainers/` folders are created by shared code but unused by the authenticator. | info | Not needed. | [01 §4](01-architecture-and-platform.md#4-storage-locations-exact-per-os) | `COMP/default_settings.py:150-154` |
| OI-24 | medium | **No USB discovery on Android.** With Python 3.14 `sys.platform == "android"` falls into the macOS branch; `system_profiler` is missing, so the list is empty (with a warning). Users reach removable media only through the folder chooser. | decide | Offer removable media through the OS folder picker only (SAF). Listing USB volumes natively is optional. | 01 #16 | `CRYPTO/authdevice.py:34-43` |
| OI-25 | low | Selected location and language are not persisted; each launch starts on "User profile" with the detected language. | decide | Keep, or persist both. The redesign ([06](06-ux-redesign.md#10-changes-to-the-dispositions-of-05)) persists both. | 02 #17 | `COMP/screens/authenticator_management.py:222-247` |
| OI-64 | low | **A corrupted authenticator cannot be destroyed from the app.** Its status is `None` (schema-invalid metadata), and Destroy shares the button group enabled only for status `True` (`COMP/screens/authenticator_management.kv:89-104`). The former 03 state machine showed `Corrupted → Destroy`, which 1.5 cannot do. The user must delete the folder by hand. | decide | Keep Destroy disabled (the folder may not be an authenticator at all); the reference reimplementation does so. Enabling it would require the OI-19 guard to accept a folder whose metadata file exists but is invalid. | new (Flet SPEC_GAPS #7) | `COMP/screens/authenticator_management.py:297-302` |

## D. Publication

| ID | Sev. | Issue (1.5 behaviour) | Disp. | Recommendation | Formerly | Evidence |
|---|---|---|---|---|---|---|
| OI-26 | medium | **No confirmation before Publish**, although publication is irreversible (no update or delete API). | decide | Ask for confirmation, naming the gateway URL. | 02 #9 | `COMP/screens/authenticator_publication_form.py:221-252` |
| OI-27 | medium | The spinner does not block input: Publish can be tapped twice; the second `set_public_authenticator` fails with `KeystoreAlreadyExists` (snackbar). | fix | Disable the button while the call runs. | 02 #8 | `COMP/widgets/popups.py:132-136` |
| OI-28 | medium | Publication sends **every public key, including those whose private key is missing** (`list_keypair_identifiers()` returns them). Such keys can never decrypt anything. | decide | Refuse to publish while any private key is missing (tell the user to run Check). | new (review G-9) | `authenticator_publication_form.py:59, 231-240` |
| OI-29 | low | Publication status is checked without the secret, so a remote record with the same uid but another secret shows as "PUBLISHED". The key comparison ignores the key bytes. | decide | Pass `keystore_secret` to `get_public_authenticator`. Map `ExistenceError` → NOT PUBLISHED (as in 1.5) and `AuthenticationError` → error snackbar "This authenticator ID is already published with another secret". Compare `key_value` too: a key whose bytes differ is listed under both "Exceeding" and "Missing". The gateway's answer for a *valid* secret on an unpublished uid is `ExistenceError` (secret checked only after lookup, `SERVER/apps/wagateway/core.py:72-73`); there is no wire fixture for a call carrying the secret. | 03 O-11 | `authenticator_publication_form.py:40-99` |
| OI-30 | low | There is no API to update or unpublish a public authenticator; an inconsistent remote state cannot be repaired. Every status check bumps the gateway's retrieval counter. | keep | Gateway limitation. | 03 O-12 | `SERVER/apps/wagateway/core.py:75-76, 97-99` |
| OI-31 | low | `keystore_owner` longer than 100 characters: the gateway schema has no length check and Django does not enforce `max_length` on save; with the default SQLite backend the value is stored untruncated, with a strict SQL backend the call fails with HTTP 500 (`TransportError`). | keep | The client MUST enforce ≤100 code points (it already does at creation). | new (review G-10) | `SERVER/apps/wagateway/core.py:371`, `models.py:29`, `SERVER/settings.py:104-106` |
| OI-32 | low | The gateway refuses publication with zero public keys, while the local schema accepts an empty authenticator. | keep | Disable Publish for an authenticator with no keypair. | 04 P-13 | `SERVER/apps/wagateway/core.py:374-383` |
| OI-33 | low | The inconsistency details render as a Python tuple, for example `('…abc, …def',)` (stray trailing commas). | fix | Render the plain comma-separated list. | 02 #10 | `authenticator_publication_form.py:157-158` |

## E. Data formats and crypto

| ID | Sev. | Issue (1.5 behaviour) | Disp. | Recommendation | Formerly | Evidence |
|---|---|---|---|---|---|---|
| OI-34 | medium | Two Extended JSON writers coexist: the vendored `extjson.py` (canonical by default) in the 1.5 app, pymongo `bson.json_util` CANONICAL in older apps and in the gateway, and upstream ExtJson 0.2.0 (relaxed by default). The cryptolib micro-schema comment says "RELAXED is the default". | keep | Readers MUST accept canonical and relaxed forms; writers SHOULD emit canonical ([04 §3](04-data-and-protocols.md#3-serialization-extended-json-extjson)). | 04 P-2 | `AUTH/extjson.py:104-110`, `VENDORS/extjson.py:98`, `CRYPTO/utilities/validation_utils.py:29-61` |
| OI-35 | low | The JSON-RPC envelope `id` is Extended-JSON wrapped (`{"$numberLong": …}`). Non-standard, but the gateway decodes the whole body. | keep | Either form is accepted by the gateway; responses carry the wrapped form. | 04 P-4 | `CRYPTO/jsonrpc_client.py:63-66` |
| OI-36 | low | `$binary` subType `03` (legacy UUID) is allowed by the micro-schema but rejected by the vendored parser. pymongo decodes it to a `Binary` object, which the schemas then refuse. | keep | Never write subType 03. Rejecting it on read is acceptable. | 04 P-5 | `CRYPTO/utilities/validation_utils.py:51-54`, `AUTH/extjson.py:285-290` |
| OI-37 | low | RSA-OAEP over independent 60-byte chunks is non-standard; reordering or truncation of chunks is not detected at this layer. | keep | Wire format. | 04 P-6 | `CRYPTO/cipher.py:24, 211-248` |
| OI-38 | low | Datetimes are truncated to milliseconds. `KEYSTORE_TREE_SCHEMA` and the gateway check `key_algo` against `SUPPORTED_CIPHER_ALGOS` (symmetric algos included, signature algos excluded). The listing regex skips uppercase uids and leaves the `.` in `.pem` unescaped. The legacy `.keystore.json` is still read (and loses silently to `keystore_metadata.json`). `get_public_authenticator` may return a null creation date. | keep | All are format facts a reader or writer must follow ([04 §2](04-data-and-protocols.md#2-on-disk-layout-of-an-authenticator), §3, §7). | 04 P-7, P-9, P-10, P-11, P-14 | see 04 |
| OI-39 | low | `VENDORS/extjson.py:104` prints `CALLING JSON DUMPS …` on every dump. The shipped copy (`AUTH/extjson.py`) does not, but a reimplementation that reuses the cryptolib from source (as the Flet one does) gets the print on stdout. | info | Remove the print in the cryptolib. | 04 P-3 | `VENDORS/extjson.py:104` |
| OI-40 | medium | **Release builds strip `assert`s** (the 1.5 bytecode is compiled optimised: verified on `wacryptolib/authdevice.pyc` in the AAB). Checks that exist only as asserts are therefore debug-only: the version self-check, `assert not metadata_file.exists()` in `initialize_authenticator`, `assert cipher_algo == "RSA_OAEP"` in `TrusteeApi`, the platform assert in `list_available_authdevices`, `assert keys_dir.is_dir()`, the UTC assert in `format_utc_datetime_label`. | fix | Implement the meaningful ones as real checks with real errors (OI-03 covers the algorithm check). | new (review G-12) | `CRYPTO/authenticator.py:53-55`, `CRYPTO/trustee.py:207`, `CRYPTO/authdevice.py:41`, `CRYPTO/keystore.py:410`, `COMP/utilities/__init__.py:195-197` |
| OI-41 | low | The cryptolib docs give no SHA-512, chunking or PKCS#8 details; 04 is the reference. | info | - | 04 P-15 | `witness-angel-cryptolib/docs/selected_protocols.rst:28-32` |

## F. User interface

| ID | Sev. | Issue (1.5 behaviour) | Disp. | Recommendation | Formerly | Evidence |
|---|---|---|---|---|---|---|
| OI-42 | medium | **Long operations run on the UI thread with no spinner:** Check, Accept, Reject, Export, Import, Destroy. Only keygen, publication status, publish and request listing use the worker. | fix | Run all of them on the single worker with the spinner ([01 §2.3](01-architecture-and-platform.md#23-threading-model-requirement-no-blocking-of-the-ui-thread)). | 02 #7, 03 O-15 | `COMP/screens/authenticator_management.py:373-563`, `…_detail.py:192-271` |
| OI-43 | low | ESC/BACK from the request-detail screen goes to the main screen, while the on-screen Back arrow goes to the request list. | decide | Make BACK go to the list. | 02 #18 | `AUTH/waauthenticator/waauthenticator_gui.py:92-105` |
| OI-44 | low | Request rows and container-key rows react only to their right-hand icon, not to a tap on the row. | decide | Make the whole row tappable. | 02 #19 | `COMP/widgets/layout_components.kv:111-121` |
| OI-45 | low | Refreshing locations shows a toast on desktop only; mobile gets no feedback. | decide | Keep. | 02 #25 | `COMP/screens/authenticator_management.py:169-170` |
| OI-46 | low | Each location-list refresh binds a property to a new row widget and never unbinds the old ones (leak). | info | Kivy-specific. | 02 #15 | `authenticator_management.py:138` |
| OI-47 | low | The gateway URL is not validated (`check_witness_angel_gateway_url` exists but is never called). An invalid URL shows up only as a network-error snackbar; `http://` is accepted. | decide | Require an `https://` URL, or warn on `http://`. | 02 #23 ([01 §3](01-architecture-and-platform.md#3-configuration-framework-neutral) was wrong) | `COMP/application/_common_runtime_support.py:134-143` |
| OI-48 | low | The "Abnormal error caught" handler is named `…display_popup` but shows a snackbar. | info | - | review C-11 | `COMP/widgets/popups.py:46-58` |
| OI-49 | low | The Accept success toast is immediately replaced by the list's own "updated" toast (FIXME). | fix | Show only one. | [02 §6.3](02-ux-and-screens.md#63-accept-flow) | `COMP/screens/authenticator_revelation_request_management.py:113` |

## G. Internationalisation

| ID | Sev. | Issue (1.5 behaviour) | Disp. | Recommendation | Formerly | Evidence |
|---|---|---|---|---|---|---|
| OI-50 | medium | **The app catalog is never loaded (confirmed).** The app registers `waauthenticator/locale`, which does not exist; the catalog is at the repo root `locale/` (and at the AAB root). Its three translated strings are therefore shown in **English** to French users: "Authenticator settings", "Witness Angel Gateway URL", "Registry where authenticators can be published". | fix | Load the app catalog, so French users see "Paramètres de l'Authentifieur" (the 1.5 msgstr says "Paramètres Authentificator": fix that typo), "URL de la Passerelle Witness Angel", "Registre où les authentifieurs peuvent être publiés". | 01 #9 | `AUTH/waauthenticator/waauthenticator_gui.py:24-26`, `AUTH/locale/fr/LC_MESSAGES/witnessangel.po:22-31` |
| OI-51 | low | Hard-coded or untranslated strings: `"Inconnu"` (French) for a missing creation date, shown in the English UI too; raw status values and the raw `cryptainer_metadata` dict; FR typo "keystpre"; "authentifiant" vs "authentifieur"; EN typo "you connectivity"; the "Symkey decryption request" dialog title is translated in the plural. | fix | Use translated status labels (§I) and consistent "authentifieur". For a missing creation date use the same msgid as the owner fallback, `Unknown` → `Inconnu(e)`: one msgid cannot carry two French forms, so a distinct `Inconnu` would need its own msgid or a `msgctxt`. | 02 #11 | `authenticator_management.py:329`, `authenticator_publication_form.py:111` |
| OI-52 | low | Help popup titles and the `NO_DATA_MESSAGE` placeholder are passed through `tr._()` twice. Harmless unless a French string is itself a msgid. | info | - | 02 #12 | `COMP/widgets/popups.py:92` |

## H. Platform, build, release

| ID | Sev. | Issue (1.5 behaviour) | Disp. | Recommendation | Formerly | Evidence |
|---|---|---|---|---|---|---|
| OI-53 | medium | **Forced debug settings in `main.py`:** `WA_LOG_LEVEL=DEBUG` ("TEMPORARY") in release builds, and `FORCE_WACRYPTOLIB_FALLBACK_BACKEND=1` ("SAME BEHAVIOUR FOR ALL OSes"), which makes every OS use the pure-Python AES-CBC and OAEP decode. Likely cause of minutes-long keygen. | decide | Log at INFO in release. Use native crypto everywhere; the formats do not depend on the backend. | 01 #4, 02 #26 | `AUTH/main.py:2-3` |
| OI-54 | low | `window.addFlags(2)` is commented `LAYOUT_IN_DISPLAY_CUTOUT_MODE_NEVER`, but 2 is `FLAG_DIM_BEHIND`; the cutout mode is a `LayoutParams` attribute. Real safe-area handling is done by the insets listener. | fix | Do not set it. Handle cutouts through insets. | 01 #3, 02 #21 | `COMP/application/_app_presetup.py:77` |
| OI-55 | low | iOS applies `dp()` to the notch values while Android uses raw pixels. Both are right: `NotchDetector` returns `safeAreaInsets` in points (≈ dp), Android insets are pixels. | info | See [01 §5.2](01-architecture-and-platform.md#52-ios). | 02 #22 | `AUTH/waauthenticator/waauthenticator_gui.py:65-76` |
| OI-56 | medium | **Crash reports are sent without consent** (Android only; iOS is a FIXME). Tracebacks may contain paths. | decide | Ask once, or send only on opt-in. | 01 #10 (part), 2.5 | `COMP/launcher.py:61-76` |
| OI-57 | medium | `android.allow_backup = True` lets Android back up the app-private `authenticator.keystore` (passphrase-protected keys, clear secret) to the cloud. | decide | Disable backup, or exclude the authenticator folder. | 01 #10 (part) | `AUTH/buildozer.spec:275` |
| OI-58 | low | No log file handler: a `logs/` folder is created but stays empty, while the failure dialog says "check logs". | decide | Write a rotating log file in `logs/`, or change the text. | 01 #17 | `COMP/default_settings.py:139-140` |
| OI-59 | medium | **Baseline drift.** `AUTH/pyproject.toml` declares wacryptolib and wacomponents on branch `wakeygen_stable`, but the Android build vendors whatever is checked out in the sibling folders (`scripts/sync_android_subpackages.sh`). 1.5 shipped the cryptolib `poc/pure-python-crypto-utils` branch (116 commits ahead of `wakeygen_stable`). Sibling versions are not recorded in the build. | info | For the spec, the baseline is in the [README](README.md#source-baseline-and-citation-prefixes). | review C-1, 01 #8 | `AUTH/pyproject.toml:36-37` |
| OI-60 | high | **Hardcoded signing secrets** in the uncommitted `scripts/build_release_signed.sh` (lines 31-33) and in untracked `scripts/test1..3.sh`. Never commit them; rotate the password if it was shared. | info | Not reproduced here. | 01 #5 | - |
| OI-61 | low | Python version inconsistencies (pyproject `>=3.8,<3.13`; Android build on 3.14; cryptolib needs `>=3.10`) and dependency pins that differ between pyproject and buildozer. | info | - | 01 #7 | `AUTH/pyproject.toml:25` |
| OI-62 | low | Build pipeline assumes a Windows host (Podman path, `P:` drive, Git Bash). OpenSpec `tasks.md` item 5.4 is unchecked although done. `p4a_hacks.diff`, the layout screenshot and the 16 KB PDF are leftovers. | info | - | 01 #2, #6, #14, #15 | `scripts/` |
| OI-63 | low | Dead or obsolete code: `__OBSOLETE_request_external_storage_dirs_access`, `.pyo` files, `if False:` debug block, `wa_authenticator_bin.lnk`, broken Android notification helpers, stale `___*` folders, TODO/FIXMEs listed in the code. | info | - | 01 #11, #12, #13 | `COMP/system_permissions.py:53`, `COMP/application/android_helpers.py:7` |

## I. Texts for the resolutions

The *fix* and *decide* items above add user-visible texts that do not exist in 1.5, so they have no official translation. These are the texts used by the reference reimplementation (`flet_reimplementation/`, catalogs `waflet_components/locale_fr.py` and `waflet_authenticator/locale_fr.py`, entries marked `NEW`). The French is **proposed**: a translator should review it. Placeholders in braces are named (`{gateway}`).

| Item | Where | EN | FR (proposed) |
|---|---|---|---|
| OI-03 (a, b) | Accept, dialog | Unsupported algorithm in this request | Algorithme non supporté dans cette demande |
| OI-03 (c) | Detail screen, Accept disabled | This request contains no key to decrypt | Cette demande ne contient aucune clé à déchiffrer |
| OI-03 | Accept/Reject of a non-PENDING request (defensive) | Only pending requests can be accepted or rejected | Seules les demandes en cours peuvent être acceptées ou rejetées |
| OI-17 | Main screen info, Publish/Authorizations disabled | This authenticator has no gateway secret and cannot be published or receive requests | Cet authentifieur n'a pas de secret de passerelle et ne peut pas être publié ni recevoir de demandes |
| OI-19 | Destroy, target not initialized | No authenticator found in this folder | Aucun authentifieur trouvé dans ce dossier |
| OI-19 | Destroy, I/O error | Deletion failed: {error} | La suppression a échoué : {error} |
| OI-20 | Import, bad archive (not a ZIP, invalid metadata, or no keypair) | The archive does not contain a valid authenticator | L'archive ne contient pas d'authentifieur valide |
| OI-20 | Import, target folder not empty | The target folder is not empty | Le dossier cible n'est pas vide |
| OI-21 | Export dialog, line added after "The exported archive should be kept in a secure place." | It contains the gateway secret, which gives access to the authorization requests of this authenticator. | Elle contient le secret de passerelle, qui donne accès aux demandes d'autorisation de cet authentifieur. |
| OI-26 | Publish confirmation; title `Publish authenticator`, buttons Publish / Cancel | Publish the public keys of this authenticator to {gateway}? A published authenticator can't be modified or deleted. | Publier les clés publiques de cet authentifieur sur {gateway} ? Un authentifieur publié ne peut pas être modifié ou supprimé. |
| OI-28 | Publish refused (dialog titled `Publish authenticator`) | Some private keys are missing, publication is refused (run a Check first) | Des clés privées sont manquantes, la publication est refusée (lancez d'abord une Vérification) |
| OI-32 | Publish refused (same dialog) | This authenticator has no keypair and cannot be published | Cet authentifieur n'a aucune paire de clés et ne peut pas être publié |
| OI-29 | Publish screen / request list, error snackbar on `AuthenticationError` | This authenticator ID is already published with another secret | Cet ID d'authentifieur est déjà publié avec un autre secret |
| OI-47 | Settings, dialog titled `Validation error` / `Erreur de validation` | The gateway URL must start with https:// | L'URL de la passerelle doit commencer par https:// |
| OI-51 | Symkey decryption status (`DECRYPTED`, `PRIVATE_KEY_MISSING`, `CORRUPTED`, `METADATA_MISMATCH`; `PENDING` reuses `Pending`/`En cours`) | Decrypted · Private key missing · Corrupted · Metadata mismatch | Déchiffré · Clé privée manquante · Corrompu · Métadonnées incohérentes |
| 02 §8.1 | Settings edit popup buttons (1.5: untranslated Kivy `Ok`/`Cancel`) | OK · Cancel | OK · Annuler |
| 02 §7.2 | In-app folder/file browser (1.5 has no text labels) | Select a folder · Select a file · Select this folder | Sélectionner un dossier · Sélectionner un fichier · Sélectionner ce dossier |

## J. Choices made by the reference reimplementation

For each *decide* item, the option taken in `flet_reimplementation/` (see its README). Where it differs from the Recommendation column, the difference is stated.

| Item | Choice |
|---|---|
| OI-13 | Passphrase fields masked, with a reveal toggle. |
| OI-14 | Iteration count left to wacryptolib/pycryptodome (not pinned: **differs** from "writers SHOULD pin"). Readers accept any count. |
| OI-15 | Kept: wrong passphrase and corrupted PEM give the same Check result. |
| OI-20 | As recommended, plus refusal of an archive with zero keypairs. |
| OI-21 | Format unchanged; the dialog line of §I is added. |
| OI-24 | USB listing on desktop only; mobile users reach removable media through the OS folder picker. |
| OI-25 | Kept: location and language are not persisted. The UX redesign ([06 §2.1](06-ux-redesign.md#21-new-configuration-keys)) persists both. |
| OI-26, OI-28, OI-29, OI-32, OI-47 | As recommended (texts in §I). |
| OI-43 | Back/Escape goes up one level (detail → list), like the on-screen arrow. |
| OI-44 | Whole rows are tappable. |
| OI-45 | Kept: the "refreshed" toast shows on desktop only. |
| OI-53 | Logs at INFO; the fallback crypto backend is not forced. |
| OI-56 | No crash reporter at all. |
| OI-57 | Not applicable (no packaging done); disable Android backup when packaging. |
| OI-64 | Destroy stays disabled for a corrupted authenticator. |
| OI-16 (fix) | Partial: paths plus the 01 §4.4 migration rules at every startup, no native grants (Flet 1.0 has no grant API). |

## Withdrawn items

| Formerly | Why withdrawn |
|---|---|
| 02 #3 "inconsistent trimming of the passphrase" | Wrong. `keygen._encode_passphrase` applies `strip()` and NFKC on every generate and load path (`CRYPTO/keygen.py:16-18`), so Check and Accept behave like creation. |
| 02 #11 (part) "destroy/lose-passphrase help paragraph has no FR" | Wrong. The components catalog translates it (`COMP/locale/fr/LC_MESSAGES/witnessangel.po:541-548`). |
