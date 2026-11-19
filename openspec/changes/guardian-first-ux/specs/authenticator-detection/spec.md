## Purpose

Finds the guardian's current authenticator automatically at startup, remembers it across launches, and keeps its publication state and pending-request count up to date without user action.

## ADDED Requirements

### Requirement: Remember the current authenticator
The app SHALL persist, in its configuration file, the type of the current location (`user_profile`, `custom` or `usb`) and the `keystore_uid` of the current authenticator whenever an authenticator becomes current (selection, creation, restore). It MUST NOT persist the passphrase, the passphrase hint or the keystore secret in the configuration file.

#### Scenario: Selection survives a restart
- **WHEN** the user selects the authenticator stored in a custom folder and restarts the app
- **THEN** the app opens on the dashboard of that same authenticator without asking

#### Scenario: No secret in the configuration
- **WHEN** an authenticator becomes current
- **THEN** the configuration file contains its location type and keystore uid, and contains neither its keystore secret nor its passphrase hint

### Requirement: Startup detection
At startup, the app SHALL determine the current authenticator off the UI thread while showing a "Looking for your authenticator…" splash, in this order: (1) the remembered location if it still holds a valid initialized authenticator; (2) if no location is remembered, a probe of every candidate location (internal storage, custom folder, each USB partition on desktop). With exactly one valid authenticator found it SHALL select it and remember it; with two or more it SHALL ask the user to choose; with none it SHALL start the welcome wizard; with only damaged ones it SHALL show the dashboard error state.

#### Scenario: Single authenticator found on first launch
- **WHEN** no location is remembered and only the internal storage holds a valid authenticator
- **THEN** the app selects it, remembers it and shows its dashboard

#### Scenario: Several authenticators found
- **WHEN** no location is remembered and both the internal storage and a USB key hold valid authenticators
- **THEN** the app shows the switch sheet titled "Which authenticator do you use?" listing both

#### Scenario: Nothing found
- **WHEN** no location holds an initialized authenticator
- **THEN** the welcome wizard is shown

#### Scenario: Remembered USB key unplugged
- **WHEN** the remembered location is a USB key whose keystore uid is not found on any connected drive
- **THEN** the dashboard shows "Your USB key is not connected" with Retry and Switch authenticator actions, and the app does not silently switch to another authenticator

#### Scenario: USB key on another mount point
- **WHEN** the remembered USB authenticator is plugged in under a different drive letter or mount point
- **THEN** the app finds it by its keystore uid and selects it

#### Scenario: Other authenticator at the remembered location
- **WHEN** the remembered location now holds an authenticator with a different keystore uid
- **THEN** the app selects it, updates the remembered keystore uid, and shows the toast "Another authenticator was found at this location"

### Requirement: Automatic remote check
When automatic checks are enabled (the default), the app SHALL query the gateway for the current authenticator's publication state and pending-request count: after an authenticator becomes current, after the gateway URL changes, and when the app returns to the foreground if the last check is older than 5 minutes. A manual refresh SHALL always run a full check, even when automatic checks are disabled. No check SHALL run for an authenticator without a keystore secret.

#### Scenario: Check at launch
- **WHEN** the app starts and selects a published authenticator with 2 pending requests
- **THEN** the dashboard shows the "Published" chip and "2 pending requests" without any user action

#### Scenario: Throttled resume
- **WHEN** the app returns to the foreground 2 minutes after the last check
- **THEN** no gateway call is made

#### Scenario: Resume after a long pause
- **WHEN** the app returns to the foreground 10 minutes after the last check
- **THEN** a new check runs and updates the dashboard

#### Scenario: Automatic checks disabled
- **WHEN** automatic checks are turned off in the settings and the app starts
- **THEN** no gateway call is made, and the publication card shows "Automatic check off" with a "Check now" action

### Requirement: Publication status cache
The app SHALL cache, per gateway URL and keystore uid, whether the authenticator was seen published with remote keys matching the local keys, together with the pending count and the check time. When the cache says "published and in sync" and the check is not a manual refresh, the app SHALL skip the publication lookup and only list the requests. If that listing reports that the authenticator does not exist on the gateway, the app SHALL drop the cache entry and run the publication lookup. Deleting the cache SHALL never change behaviour beyond causing a full check.

#### Scenario: Cached published authenticator
- **WHEN** the cache says the authenticator is published and in sync on the configured gateway, and the app starts
- **THEN** the app lists the requests and does not call the publication lookup

#### Scenario: Gateway URL changed
- **WHEN** the user changes the gateway URL to a server where this authenticator was never checked
- **THEN** the app runs a full check (publication lookup, then requests if published)

#### Scenario: Manual refresh bypasses the cache
- **WHEN** the user taps Refresh on the dashboard
- **THEN** the publication lookup runs even if the cache says "published and in sync"

### Requirement: Remote states
The app SHALL map each check outcome to exactly one remote state shown on the dashboard: Checking, Not published, Published, Out of sync, Published with another secret, Cannot be published (no secret), Offline, or Automatic check off. A transport or protocol error SHALL show "Offline" with a Retry action while keeping the last known state visible but greyed. Remote checks MUST NOT block user input.

#### Scenario: Gateway unreachable
- **WHEN** the gateway cannot be reached during a check and the last known state was "Published"
- **THEN** the chip shows "Offline" with Retry, the greyed last known state is still visible, and the rest of the dashboard stays usable

#### Scenario: Same ID published with another secret
- **WHEN** the gateway answers the publication lookup with an authentication error
- **THEN** the chip shows "Published with another secret"

#### Scenario: Key mismatch
- **WHEN** the gateway's public keys differ from the local public keys (identifiers or bytes)
- **THEN** the chip shows "Out of sync" and a details action lists the exceeding and missing keys as plain comma-separated lists
