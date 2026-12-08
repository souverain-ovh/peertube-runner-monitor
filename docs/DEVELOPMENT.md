# Développement / development

## Scope

First local development snapshot extracted from the tested 1.1.0 core.
No two-server migration scripts, personal hostnames, tokens, private keys or
production data are included. The existing production installation is unchanged.

- `collector.py`: a single configured unit and instance; private state plus an
  optional public output directory. Directory ownership must be provisioned by
  the future installer. The published file is 0640 inside a dedicated directory;
  the web server must only serve it behind the intended access control.
- `discover.py`: read-only YunoHost discovery by installed service name and
  the `peertube_url` setting. It lists multiple candidates. The `--manifest` option emits the filtered
  runner index used by the dashboard. Run only on a test YunoHost machine
  with appropriate permissions. Never run as a web request handler.
- `web/`: dashboard source, CSS and Souverain favicon. Optional local font files
  and the official PeerTube SVG are provisioned once during development,
  checksum-locked and versioned with their license notices. See [assets](ASSETS.md).
  Browser checks deliberately use no external assets.

## Tests

```sh
python3 -m unittest discover -s tests -p 'test_*.py'
node --check web/i18n.js
node --check web/runner.js
```

For browser tests, use a separate virtual environment:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install playwright
.venv/bin/python -m playwright install chromium
.venv/bin/python tests/browser_check.py
```

`CHROMIUM_PATH` may point to an existing compatible Chromium executable.
The tests use synthetic journal events and mocked systemd/YunoHost commands.
They do not demonstrate real systemd permissions, installation or restoration.

## Remaining release gates

- Validate the dedicated collector account and systemd sandbox on Debian/YunoHost;
  see [security design](SECURITY-DESIGN.md) for journal access limitations.
- Provision the per-runner directories and timers and test the multi-runner
  interface with actual systemd services.
- Handle journal rotation and long-running history with a documented policy.
- Import and verify the checksum-locked graphical assets (see [assets](ASSETS.md));
  confirm the favicon redistribution terms and test the release offline.
- Run the prepared CI on Codeberg, complete the [accessibility audit](ACCESSIBILITY.md)
  and full packaging lifecycle tests.
- No production migration or public release until these gates are addressed.

## Multi-runner interface

The installer must generate `runners.json` using `discover.py --manifest`
with appropriate privileges and publish it atomically, owned by root and
readable by Nginx. Each entry contains only the validated local service
identifier (without `.service`) and instance origin. No tokens or raw logs.
The web application reads `runners.json` and `runners/<id>/monitor.json` from
the same origin. Nginx must map those paths to the dedicated public directory
behind the YunoHost permission, without exposing other files. The index is not
a live discovery service; the future installer must refresh it when runners
are added, removed or reconfigured.

Only the selected runner's snapshot is fetched. One runner requires no user
selection; zero runners displays a clear message. Switching clears the previous
dashboard and checks that the snapshot belongs to the selected unit and origin.
Counters, filters and CSV exports are per runner, never aggregated. Data from
a different unit or origin is rejected. Each systemd timer uses its own state
and public directory. The dedicated service account is shared, not a security
boundary between runners.
