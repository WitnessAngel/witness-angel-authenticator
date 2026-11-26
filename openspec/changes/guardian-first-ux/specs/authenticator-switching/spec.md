## Purpose

Provides one dedicated place to change which authenticator is current, for example from the one stored on this device to one on a USB key, showing what each location contains.

## ADDED Requirements

### Requirement: Switch interface listing locations with their content
The switch interface (a bottom sheet on narrow screens, a dialog on wide screens) SHALL list every candidate location in the fixed order internal storage, custom folder, USB partitions (desktop). Each row SHALL show the result of probing it: the authenticator ("{owner} — ID …{tail}"), "Empty", "Damaged data", or the invalid-location reason. The current authenticator SHALL be marked "Current". Probes SHALL run off the UI thread with a placeholder per row.

#### Scenario: Mixed locations
- **WHEN** the internal storage holds Alice's authenticator and a USB key is empty
- **THEN** the list shows "Alice — ID …c841" marked Current, and the USB key as "Empty"

### Requirement: Choose another folder and rescan
The switch interface SHALL offer "Choose another folder…", which opens the folder picker and makes the chosen folder the custom folder, and "Rescan". On desktop, USB drives SHALL be rescanned every 3 seconds while the interface is open.

#### Scenario: Hot-plugged USB key
- **WHEN** the switch interface is open on desktop and the user plugs in a USB key holding an authenticator
- **THEN** a row for that key appears within a few seconds without user action

### Requirement: Switching
Tapping a row holding a valid authenticator SHALL make it current, persist it, close the interface, reload the dashboard and run the remote check. Tapping a damaged or invalid row SHALL NOT switch, and SHALL show its reason.

#### Scenario: Switch to the USB key
- **WHEN** the user taps the USB key row holding Bob's authenticator
- **THEN** the dashboard shows Bob's authenticator with the chip "USB key {drive}", and the next launch opens it

### Requirement: Create or restore on an empty location
Tapping an empty, valid location SHALL show "No authenticator here." with "Create here" and "Restore a backup here", which open the wizard's create path at the name step or the restore path, with that location already chosen.

#### Scenario: Create on an empty USB key
- **WHEN** the user taps an empty USB key row and chooses Create here
- **THEN** the wizard opens at the name step with the USB key as location
