## Purpose

Puts the guardian's main duty up front: see the decryption (authorization) requests addressed to their authenticator, understand them, and approve or reject them with as little friction as possible.

## ADDED Requirements

### Requirement: Top-level Requests destination with badge
When a usable authenticator is current, the app SHALL offer two top-level destinations, "My authenticator" and "Requests". Requests SHALL show the pending count as a badge. On narrow screens they SHALL be a bottom navigation bar, on wide screens (≥ 840 dp) a navigation rail.

#### Scenario: Badge after startup
- **WHEN** the automatic check finds 2 pending requests
- **THEN** the Requests destination shows a badge "2"

### Requirement: Pending and History views
The inbox SHALL have a "Pending ({n})" view and a "History" view merging accepted and rejected requests, newest first, each history row with an "Accepted" or "Rejected" chip. Each row SHALL be tappable as a whole and show the description (2 lines), the number of distinct containers, and the relative received date. Requests with an unknown status SHALL be skipped. The request list fetched by the automatic check SHALL be reused when the inbox opens, with no second gateway call.

#### Scenario: Whole row tappable
- **WHEN** the user taps anywhere on a pending request row
- **THEN** the request detail opens

#### Scenario: Empty pending view
- **WHEN** there is no pending request
- **THEN** the Pending view explains that requests will appear here when someone needs the guardian's approval

### Requirement: Inline errors and unpublished state
Listing errors SHALL be shown as an inline banner above the list, with Retry, keeping the last list visible but greyed. When the authenticator is not published, the inbox SHALL explain it and offer Publish instead of showing a gateway error.

#### Scenario: Gateway error while listing
- **WHEN** refreshing the inbox fails with a network error
- **THEN** a banner with the connectivity message and Retry appears and the previous rows remain visible

### Requirement: Request detail
The detail SHALL show the full description, received date, status chip, a summary "This request asks you to unlock {k} keys for {m} recordings.", and one row per container (name, short uid, key count), each expandable to per-key details: concerned key, translated decryption status, and container metadata as a key/value list. A "Technical details" expander SHALL show the request uid, the requestor uid and the "Requester's response key". Back SHALL return to the inbox.

#### Scenario: Back from detail
- **WHEN** the user presses Back or Escape on the request detail
- **THEN** the inbox is shown

### Requirement: Sticky Accept and Reject
For a pending request, the detail SHALL show a sticky bottom bar with Reject (outlined) and Accept (filled). For a request that cannot be accepted (unsupported algorithm, no key to decrypt), Accept SHALL be hidden and the reason shown, while Reject stays available. Non-pending requests SHALL have no action bar.

#### Scenario: Unsupported algorithm
- **WHEN** a pending request targets a non-RSA_OAEP key
- **THEN** the detail shows "Unsupported algorithm in this request", no Accept button, and a Reject button

### Requirement: Accept sheet
Accept SHALL open a sheet with the explanation that the passphrase never leaves the device, the passphrase hint ("Hint: {hint}"), and a masked, autofocused passphrase field with reveal toggle that submits on Enter. Processing SHALL run off the UI thread, show "Unlocking keys…", and ignore Back. On a wrong passphrase the sheet SHALL stay open with "Wrong passphrase, please try again" under the selected field, and nothing SHALL be sent. On success the sheet SHALL close with the single toast "Request approved", the request SHALL move to History, and the badge and dashboard count SHALL update immediately.

#### Scenario: Wrong passphrase then retry
- **WHEN** the user submits a wrong passphrase, then the correct one
- **THEN** the first attempt shows the inline error without closing the sheet and without any gateway call, and the second approves the request

#### Scenario: Counters update
- **WHEN** a request is approved while 3 were pending
- **THEN** the badge and the dashboard requests card show 2 without waiting for a new check

### Requirement: Reject confirmation
Reject SHALL ask "Reject this request?" explaining that the requester will not be able to decrypt these recordings with the guardian's keys and that this cannot be undone. On confirmation, it SHALL reject off the UI thread, show the toast "Request rejected", and update counts as for Accept.

#### Scenario: Reject cancelled
- **WHEN** the user taps Cancel in the reject confirmation
- **THEN** no gateway call is made and the request stays pending
