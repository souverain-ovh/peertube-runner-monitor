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
  the `peertube_url` setting. It lists multiple candidates but does not yet
  collect or display them simultaneously. Run only on a test YunoHost machine
  with appropriate permissions. Never run as a web request handler.
- `web/`: dashboard source, CSS and Souverain favicon. Optional local font files
  and the official PeerTube SVG are not included. They must be provisioned with
  verified upstream versions, checksums and licensing before release. Browser
  checks deliberately use no external assets.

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
- Add isolated state and a dashboard selection mechanism for multiple runners.
- Handle journal rotation and long-running history with a documented policy.
- Pin and audit graphical assets, including third-party license notices.
- Add linting, CI, accessibility checks and full packaging lifecycle tests.
- No production migration or public release until these gates are addressed.
