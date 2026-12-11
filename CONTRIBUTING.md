# Contributing to PeerTube Runner Monitor

Thank you for your interest in contributing!

## Project scope

This repository contains the application source code.
YunoHost packaging is maintained separately:

https://codeberg.org/souverain/peertube_runner_monitor_ynh

## Development guidelines

- Keep the application lightweight and independent.
- Preserve historical data and existing security mechanisms.
- Never modify or restart PeerTube Remote Runner services.
- Avoid unnecessary dependencies and external browser requests.
- Maintain compatibility with Python 3.11 and later.
- Preserve support for all existing interface languages.
- Respect third-party asset licenses.

## Testing

Follow the development and quality procedures documented in:

- [DEVELOPMENT.md](docs/DEVELOPMENT.md)
- [QUALITY.md](docs/QUALITY.md)
- [VALIDATION.md](docs/VALIDATION.md)

Run the local quality checks before submitting changes:

    PYTHON=.venv/bin/python bash scripts/check_quality.sh

Test changes in an isolated environment before production use.

## Submitting changes

- Keep changes focused and explain their purpose.
- Include relevant tests and documentation.
- Ensure continuous integration checks pass.
- Submit contributions to the canonical Codeberg repository:

https://codeberg.org/souverain/peertube-runner-monitor

Contributions must comply with the project licenses.
