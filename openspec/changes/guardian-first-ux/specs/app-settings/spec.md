## Purpose

Gathers the few application preferences (gateway URL, language, automatic status check) on one settings page and keeps them across launches.

## ADDED Requirements

### Requirement: Settings page
Settings SHALL be a full page reached from the overflow menu, containing: Gateway URL, Language (English / Français), and "Check status automatically", followed by the version line "Authenticator v{version} by Witness Angel".

#### Scenario: Open settings
- **WHEN** the user selects Settings in the overflow menu
- **THEN** the settings page shows the three preferences and the version line

### Requirement: Gateway URL validation and test
The gateway URL SHALL be accepted only if it starts with `https://` and has a host, otherwise "The gateway URL must start with https://" SHALL be shown inline and the value SHALL NOT be saved. A "Test connection" action SHALL query the gateway for the current authenticator and report "Gateway reachable" or the error message. Saving a new URL SHALL trigger a remote check.

#### Scenario: Plain http refused
- **WHEN** the user enters `http://example.com/gateway/jsonrpc/`
- **THEN** the inline error is shown and the previous URL stays in use

#### Scenario: Test connection
- **WHEN** the user taps Test connection with a reachable gateway
- **THEN** "Gateway reachable" is shown

### Requirement: Persisted language
Choosing a language SHALL apply it immediately to every visible screen and persist it. At startup, a persisted language SHALL take precedence over detection. Without a persisted language, the 1.5 detection rules SHALL apply.

#### Scenario: Language survives restart
- **WHEN** the user picks Français and restarts the app
- **THEN** the app starts in French regardless of the OS language

### Requirement: Automatic check toggle
"Check status automatically" SHALL default to on and be persisted. When off, the app SHALL make no gateway call except on manual refresh, Test connection, Publish, and request actions.

#### Scenario: Toggle off
- **WHEN** the toggle is off and the app returns to the foreground after an hour
- **THEN** no gateway call is made
