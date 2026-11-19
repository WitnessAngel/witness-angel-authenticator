## Purpose

Guides a guardian who has no authenticator yet: create one safely, restore one from a backup, or point the app at one that already exists on a USB key or in a folder.

## ADDED Requirements

### Requirement: Welcome step
The wizard SHALL open on a welcome step that explains the Key Guardian role in one or two sentences and offers three choices: "Create a new authenticator" (marked recommended), "Restore from a backup", and "I already have one". The language selector SHALL be available on this step.

#### Scenario: Wizard entry
- **WHEN** startup detection finds no authenticator
- **THEN** the welcome step shows the three choices and a language selector

### Requirement: Location step with live validation
The create path SHALL start by choosing where to keep the authenticator: "On this device" (recommended), each detected USB key (desktop only), or "Other folder…". Each location SHALL be probed, and a location that cannot hold an authenticator SHALL show its reason under the card and SHALL NOT be selectable. A location that already holds an authenticator SHALL offer "Use this one" instead of continuing the creation.

#### Scenario: Read-only folder
- **WHEN** the user picks a folder whose parent is not writable
- **THEN** the card shows "Beware, parent folder is NOT writable!" and Next stays disabled

#### Scenario: Location already used
- **WHEN** the chosen location already holds a valid authenticator
- **THEN** the wizard offers "Use this one", which makes it current and opens its dashboard

### Requirement: Identity and passphrase steps
The create path SHALL ask for the owner name, then the passphrase in a masked field with a reveal toggle, a confirmation field, and a passphrase hint. Validation SHALL be shown inline and live, and Next SHALL stay disabled until valid: owner and hint non-empty and at most 100 characters after trimming; passphrase at least 20 and at most 100 characters after trimming, with no bypass; confirmation equal to the passphrase; hint not containing the passphrase (case-insensitive, after Unicode NFKC normalisation). A live counter SHALL show the passphrase length against the 20-character minimum.

#### Scenario: Short passphrase
- **WHEN** the user types a 12-character passphrase
- **THEN** the counter shows "12 / 20 characters minimum" and Next is disabled

#### Scenario: Confirmation mismatch
- **WHEN** the confirmation differs from the passphrase
- **THEN** the confirmation field shows "The passphrases do not match" and Next is disabled

#### Scenario: Hint reveals the passphrase
- **WHEN** the hint contains the passphrase
- **THEN** the hint field shows "The hint must not contain the passphrase" and Next is disabled

#### Scenario: No test back door
- **WHEN** the passphrase starts with "¤" and is shorter than 20 characters
- **THEN** it is refused like any other short passphrase

### Requirement: Safety acknowledgement
Before generation, the wizard SHALL show a summary (name, location, hint), a warning that a forgotten passphrase cannot be recovered, and a mandatory checkbox "I have stored my passphrase somewhere safe". The "Create my authenticator" button SHALL be enabled only when the checkbox is ticked.

#### Scenario: Checkbox not ticked
- **WHEN** the user reaches the safety step without ticking the checkbox
- **THEN** "Create my authenticator" is disabled

### Requirement: Generation step
Generation SHALL run off the UI thread and show labelled progress ("Preparing…", "Generating key 1 of 3", "… 2 of 3", "… 3 of 3"). Back and Escape SHALL be ignored during generation. On failure everything created SHALL be removed. The wizard SHALL then show "Creation failed. Nothing was kept, you can try again." with Try again, which returns to the passphrase step (the safety step has no passphrase field, so creation could not go on from there), keeps the name, location and hint, clears the passphrase fields and unticks the safety checkbox. The passphrase fields SHALL be cleared when generation starts.

#### Scenario: Back during generation
- **WHEN** the user presses Back or Escape while keys are generated
- **THEN** nothing happens and generation continues

#### Scenario: Failure rollback
- **WHEN** key generation fails after the metadata was written
- **THEN** the authenticator folder created by this attempt no longer exists and the failure message with Try again is shown

### Requirement: Next steps after creation
After a successful creation the wizard SHALL make the new authenticator current and show "Your authenticator is ready" with three actions: "Publish it" (opens the publish confirmation naming the gateway URL), "Make a backup" (opens the back-up flow), and "Later" (opens the dashboard).

#### Scenario: Publish right away
- **WHEN** the user taps "Publish it" and confirms
- **THEN** the authenticator is published and the dashboard shows the "Published" chip

### Requirement: Restore path
The restore path SHALL let the user pick a ZIP archive, then an empty target location, then restore it with validation: the archive is unpacked into a temporary folder, must contain valid metadata and at least one keypair, and the target must be empty. On success the restored authenticator SHALL become current, and the wizard SHALL offer "Check my passphrase" and "Continue".

#### Scenario: Invalid archive
- **WHEN** the chosen ZIP has no valid authenticator metadata
- **THEN** the wizard shows "The archive does not contain a valid authenticator" and nothing is written to the target location

#### Scenario: Successful restore
- **WHEN** a valid archive is restored into the internal storage
- **THEN** the restored authenticator is current and "Check my passphrase" is offered

### Requirement: Existing authenticator path
The "I already have one" path SHALL list the candidate locations with what each contains and a "Choose another folder…" entry. Choosing a location with an authenticator SHALL make it current. Choosing an empty location SHALL ask "No authenticator here. Create one here?" with Create here and Cancel.

#### Scenario: Point at a USB key
- **WHEN** the user chooses a USB key that holds an authenticator
- **THEN** it becomes current and its dashboard opens
