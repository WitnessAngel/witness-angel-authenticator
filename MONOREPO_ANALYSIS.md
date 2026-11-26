# Monorepo analysis for the Witness Angel apps

Date: 2026-11-18

## Question

The Kivy and Flet implementations of both the Recorder and the Authenticator are being kept for now, along with their support modules (`witness-angel-components`). Would a monorepo be better, and would it hinder publishing desktop/mobile apps or installing on Raspberry Pi OS?

## Conclusion

1. A monorepo would **not** hinder store publishing, desktop builds or Raspberry Pi installs.
2. It would fix less than it first appears, because most of the cross-repo pain comes from `wacryptolib`, which should stay in its own repo.
3. Recommended order: fix library versioning first, give the Flet code a proper project of its own, and defer the monorepo until it is clear whether Kivy stays.

This conclusion is the result of a first analysis followed by an adversarial review by a second agent. The review changed the recommendation from "go monorepo" to "fix versioning first, monorepo optional". The section "Confidence" at the end says what was checked and what was not.

## Current situation

Sibling repos under `P:\Workspace\WitnessAngel\`:

| Repo | Content |
|---|---|
| `witness-angel-authenticator` | Kivy authenticator (PyInstaller, buildozer for Android/iOS). Also holds `flet_reimplementation/` with `waflet_authenticator`, `waflet_components` and a `waflet_recorder` stub. |
| `witness-angel-recorder` | Kivy recorder, deployed to Raspberry Pi OS via `ansible/`, plus PyInstaller. |
| `witness-angel-components` | `wacomponents`, the shared Kivy support package. |
| `witness-angel-cryptolib` | `wacryptolib`, also consumed by `witness-angel-server`. |

The split currently costs three workarounds:

- **Branch pins.** Each app pins `wacryptolib` and `wacomponents` by git branch in `pyproject.toml` (`wakeygen_stable` for the authenticator, `warecorder_stable` for the recorder; the server uses `waserver_stable`).
- **Android vendoring.** `scripts/sync_android_subpackages.sh` copies both libraries from sibling checkouts into the authenticator repo, because buildozer packages only `source.dir = .` and the Podman build mounts only that directory.
- **Pi refresh hack.** `ansible/configure-raspberrypi-system.yml` pip-uninstalls `wacryptolib` and `wacomponents` and deletes `.venv/src`, so that Poetry re-fetches the branch-pinned git dependencies.

## Where the pain actually is

Measured on the local repos:

| Library | Branch | Commits behind |
|---|---|---|
| `wacomponents` | `wakeygen_stable` | 0 behind `dev` |
| `wacomponents` | `warecorder_stable` | 1 behind `dev` |
| `wacryptolib` | `wakeygen_stable` | 173 behind `main` |
| `wacryptolib` | `warecorder_stable` | 165 behind `main` |

- `wacomponents` barely drifts, so bringing it into a monorepo solves a problem that is nearly absent.
- `wacryptolib` is where the gap is. The reviewer also reports that its `dev` branch is 313 commits ahead of `main` and now requires Python >=3.11 and `pycryptodome ^4.2`, while `buildozer.spec` pins `pycryptodome==3.20.0`.
- Since `wacryptolib` stays outside any monorepo (see below), the Android copy script and the Pi uninstall hack would both survive a merge.

The Kivy and Flet stacks also share no code. The Flet code imports only `wacryptolib` and `waflet_*`, never `wacomponents`. Co-locating the two stacks gives no shared-code benefit. `waflet_components` is not really app-agnostic either: it contains `authenticator_services.py` and the authenticator screens.

## Effect of a monorepo on each target

| Target | Effect | Notes |
|---|---|---|
| Android / iOS (buildozer) | Slightly better | A copy step remains, since buildozer packages only `source.dir`. `wacomponents` would be copied from inside the same repo; `wacryptolib` still from a sibling checkout. |
| Desktop (PyInstaller) | Neutral | One spec per app directory, as now. Both specs use `collect_data_files("wacomponents")`. |
| Flet build | Neutral, untested | See "Flet packaging" below. |
| Play Store / App Store | None | Application ID, signing key and version code are per-app configuration. |
| Raspberry Pi OS | Works after a one-time playbook update | The clone URL and project path change, so the playbook's `chdir` and cron entry need updating. The size cost is small: the playbook already clones with `depth: 1`, and the authenticator plus `wacomponents` add about 7 MB. |

Deployed Pis are reported not to self-update (cron only launches `main.py`), so existing units are unaffected until the playbook is re-run.

## Why `wacryptolib` stays separate

- The server also consumes it.
- It has its own docs, audits, compatibility tests and reimplementations.
- It defines the data format contract that all apps must honour.

It already has release tags (`Release0.1` to `Release0.12`). The latest matches the current static version `0.12`, so pinning newer work requires cutting a new release.

## Recommendation

1. **Cut tagged releases of `wacryptolib` and `wacomponents`, and pin the apps to versions instead of branches.** With real version pins Poetry upgrades normally, so the Ansible uninstall hack can go. This needs no migration.
2. **Give the Flet code a proper project.** `flet_reimplementation/` has no `pyproject.toml` and nothing is packaged yet. The Flet recorder exists only on the `flet-version` branch of the authenticator repo.
3. **Defer the monorepo.** Its remaining benefit is atomic commits across an app and `wacomponents`, which matters little while `wacomponents` barely changes. Revisit once it is known whether Kivy stays.

Submodules, subtree or a meta-repo were considered and add ceremony without fixing the versioning problem.

## If the monorepo is done later

Suggested layout:

```
witness-angel-apps/
  libs/wacomponents/          # Kivy shared
  libs/waflet_components/     # Flet shared
  apps/authenticator-kivy/    # buildozer.spec, pyinstaller.spec, Containerfile
  apps/authenticator-flet/
  apps/recorder-kivy/         # ansible/
  apps/recorder-flet/
  specifications/{authenticator,recorder}/
  openspec/
```

Rules to follow:

- **One `pyproject.toml`, lock file and venv per app.** The Kivy authenticator requires Python <3.13, the recorder <3.14, and the Pi venv is 3.11. Use plain path dependencies, not a single-lockfile workspace.
- **Per-app release tags** (for example `recorder-kivy/1.0`), and have Ansible deploy a tag rather than `main`. A commit on `main` changes `wacomponents` for both apps at once.
- **Poetry path dependencies:** `develop` defaults to false. `wacomponents` has a static version `0.1`, so use `develop = true` on the Pi or bump the version, otherwise the uninstall hack may be needed again.

Migration hazards:

- The authenticator `.gitignore` has a `__*` rule (and `*.keystore`). It would silently ignore new `__init__.py` files in merged-in packages. A similar ignore rule already hid fixtures once (commit 342841a).
- `witness-angel-components-rtspfix`, `witness-angel-cryptolib-rtspfix` and `witness-angel-recorder-fakecam` are git worktrees of live branches and would need rebasing by hand.
- The recorder's local `origin` points at `witness-angel-nvr`; the working remote is `recorder-python`, and the playbook clones `witness-angel-recorder-python.git`.
- A separate private repo `witness-angel-authenticator-ios` exists and was not analysed.
- History can be preserved with `git filter-repo --to-subdirectory-filter` followed by a merge. Open branches (`flet-version`, `fix_rtsp_onvif_stall`, and others) should be merged first. The authenticator pack is 98 MiB; `old_main_heavy` is the presumed cause and should be excluded from the import.

## Flet packaging

From the Flet documentation (flet.dev/docs/publish and docs/extend/user-extensions):

- `flet build` reads `[tool.poetry].dependencies` first, otherwise `[project].dependencies`.
- A local package is declared either as `pkg @ file:///absolute/path` in the dependencies, or through `[tool.flet].dev_packages` (a name-to-path mapping).
- The `file:///` form is an absolute URL, so it is not portable between a workstation and a build container.
- Mobile builds install binary wheels by default; source distributions need `--source-packages`.

None of this has been tried on this project.

## Open decision, independent of repo layout

Whether the Flet and Kivy variants of an app share an application ID. Sharing means one store listing with an upgrade path, which requires the same signing key and increasing version codes. Separate IDs mean two listings.

## Confidence

Checked directly in this analysis:

- The three workarounds, in `pyproject.toml`, `scripts/sync_android_subpackages.sh` and the Ansible playbook.
- The branch drift figures in the table above.
- The existence of `Release0.x` tags in `wacryptolib`.
- That the Flet code does not import `wacomponents` (checked on the `dev` branch) and has no `pyproject.toml`.
- The Flet documentation points listed above.

Reported by the reviewing agent and not re-checked:

- `wacryptolib` `dev` being 313 commits ahead of `main` and requiring Python >=3.11 and `pycryptodome ^4.2`.
- The Flet recorder on `flet-version` not importing `wacomponents`.
- Repo and file sizes, and that Pis do not self-update.
- The `.gitignore` simulation, the worktree status of the `-rtspfix`/`-fakecam` directories, and the remote names.

Untested assumptions:

- That `flet build` handles a local path package for Android and iOS, and how it translates a Poetry `{path = …}` entry.
- That the Android copy script could be dropped by listing `wacryptolib` and `wacomponents` in buildozer `requirements` as pure-Python packages.
- That `poetry install` re-installs a non-editable path dependency whose version is unchanged.
- That `wacomponents` data files (`.kv`, `.mo`, fonts, images) are collected correctly under both editable and non-editable installs.
