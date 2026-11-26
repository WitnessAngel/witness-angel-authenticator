## Purpose

Shows the guardian's current authenticator at a glance, with its identity, publication state, pending requests and key health, one clear next step, and the less frequent actions grouped in an overflow menu.

## ADDED Requirements

### Requirement: Top bar with location chip
The dashboard top bar SHALL show the owner name as title ("My authenticator" when the owner is empty), a location chip describing where the authenticator is ("On this device", "USB key {drive}", "Folder {shortened path}") that opens the switch interface, a Refresh action, and an overflow menu.

#### Scenario: Location chip opens the switch interface
- **WHEN** the user taps the location chip
- **THEN** the switch-authenticator interface opens

### Requirement: Identity card
The dashboard SHALL show an identity card with the owner's initials avatar, owner name, the shortened Authenticator ID (`…` + last uid group), and the creation date ("Unknown" when absent). "Copy" SHALL copy the full keystore uid to the clipboard with the toast "Authenticator ID copied". "Share" SHALL open the OS share sheet on mobile, or on desktop a dialog showing the full ID.

#### Scenario: Copy the ID
- **WHEN** the user taps Copy on the identity card
- **THEN** the clipboard holds the full keystore uid and the toast "Authenticator ID copied" appears

### Requirement: Publication card
The dashboard SHALL show a publication card with the current remote-state chip and one sentence explaining it. When not published, it SHALL offer "Publish", which asks for confirmation naming the gateway URL and stating that publication cannot be undone, then publishes and runs a full remote check. When the authenticator has missing private keys or no keypair, Publish SHALL be replaced by the corresponding explanation and a "Check passphrase" link.

#### Scenario: Unpublished authenticator
- **WHEN** the remote state is "Not published"
- **THEN** the card says "Publish your authenticator so that people can choose you as Key Guardian." and shows a Publish button

#### Scenario: Publish requires confirmation
- **WHEN** the user taps Publish
- **THEN** a confirmation naming the gateway URL appears, and nothing is sent until the user confirms

#### Scenario: Missing private key
- **WHEN** one private key file is missing
- **THEN** no Publish button is shown and the card explains that publication is refused while private keys are missing

### Requirement: Requests card
The dashboard SHALL show a requests card. When published, it shows "{n} pending requests" (singular form for 1) with a "Review" action opening the requests destination, or "No pending request" with the relative time of the last check. When there are pending requests, it SHALL be the first card. When not published, it SHALL explain that requests will appear once published.

#### Scenario: Pending requests up front
- **WHEN** the authenticator is published and has 3 pending requests
- **THEN** the first card reads "3 pending requests" with a Review button

#### Scenario: Not yet published
- **WHEN** the authenticator is not published
- **THEN** the requests card explains that requests will appear once it is published

### Requirement: Health line
The dashboard SHALL show the key health ("{n} keys, all usable" or "{m} of {n} private keys are missing") and, when this app has never exported this authenticator, "Not backed up yet" with a "Back up" action.

#### Scenario: Never backed up
- **WHEN** no backup of the current keystore uid was recorded
- **THEN** the health line shows "Not backed up yet" with Back up

### Requirement: Error states
When the current location holds damaged authenticator data, or the remembered authenticator is unavailable (unplugged USB key, missing or unreadable folder), the dashboard SHALL replace its cards with an explanation and the actions Retry and "Switch authenticator". Destroy SHALL NOT be offered for damaged data.

#### Scenario: Damaged metadata
- **WHEN** the metadata file of the current authenticator is not valid JSON
- **THEN** the dashboard says "The authenticator data in this location is damaged" with Retry and Switch authenticator, and no snackbar with an exception class name appears

### Requirement: Overflow menu
The overflow menu SHALL contain, in order: Check passphrase, Back up, Technical details, Settings, Help, About, and, separated and in the error colour, "Destroy authenticator…". Restore SHALL NOT appear for an initialized location.

#### Scenario: Menu content
- **WHEN** the user opens the overflow menu on a valid authenticator
- **THEN** the items above are listed and no Restore or Import item appears

### Requirement: Check passphrase sheet
"Check passphrase" SHALL open a sheet showing the passphrase hint, a masked autofocused field with reveal toggle, and run the integrity check off the UI thread. The result SHALL be shown inside the sheet: success with the number of keys, or failure listing missing and undecryptable keys, with "Try again".

#### Scenario: Wrong passphrase in check
- **WHEN** the user enters a wrong passphrase
- **THEN** the sheet stays open and shows the failure details with Try again

### Requirement: Back up
"Back up" SHALL explain that the archive holds the passphrase-protected keys and the gateway secret, then save the unchanged ZIP export format via the OS save/share sheet on mobile or a save dialog starting in the exports folder on desktop. On success it SHALL show "Backup saved" and record the date for this keystore uid.

#### Scenario: Backup recorded
- **WHEN** a backup succeeds
- **THEN** the toast "Backup saved" appears and the dashboard no longer shows "Not backed up yet"

### Requirement: Technical details
"Technical details" SHALL show the full Authenticator ID (copyable), location type and full path, creation date and time, the keypair list with missing private keys flagged, the gateway URL, the remote state with the last check time and any inconsistency details, and the app version.

#### Scenario: Full ID available
- **WHEN** the user opens Technical details
- **THEN** the full keystore uid and the full folder path are displayed

### Requirement: Destroy in a danger zone
"Destroy authenticator…" SHALL open a page that repeats the data-loss warning, adds a warning when the authenticator is published, offers "Back up first" when no backup was recorded, and enables "Destroy" only after the user types the exact owner name (or "DELETE" / "SUPPRIMER" when the owner is empty). Before deleting, the app SHALL re-check that the folder is an initialized authenticator. Afterwards it SHALL forget the current authenticator and run startup detection again.

#### Scenario: Typed confirmation
- **WHEN** the owner is "Alice" and the user typed "alice"
- **THEN** the Destroy button stays disabled

#### Scenario: After destruction
- **WHEN** the only authenticator is destroyed
- **THEN** the remembered location is cleared and the welcome wizard appears

### Requirement: Human error messages
Unexpected errors SHALL be shown as "Something went wrong. Please try again." with a "Details" action revealing the technical message. A message made only of an exception class name SHALL NOT be shown.

#### Scenario: Unexpected exception
- **WHEN** an unexpected exception occurs during an action
- **THEN** the snackbar reads "Something went wrong. Please try again." and Details shows the exception class and message
