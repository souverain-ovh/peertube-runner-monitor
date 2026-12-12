# Validation — PeerTube Runner Monitor 2.1.0

## Tested application candidate

Commit: `3bc29ac0d092c59f94ff80071b77f52547da6264`

Testing completed on December 11 and 12, 2026.

## Standalone environments

| Environment | Architecture | Virtualization | Result |
| --- | --- | --- | --- |
| Debian 12 | AMD64 | Incus/LXC | Passed |
| Debian 13 | AMD64 | Incus/LXC | Passed |
| Debian 13 | ARM64 | QEMU VM | Passed |

## Application checks

- 35 Python unit tests.
- Ruff, ESLint and Prettier checks.
- Integrity checks for eight graphical resources and licenses.
- Chromium checks, including five languages and runner selection.
- Support for manually configured systemd service names.
- Rejection of invalid runner identifiers.
- Independent histories for two monitored runners.
- Historical data preserved when replacing the 2.0.0 collector.

## Standalone security checks

- Dedicated unprivileged collector account.
- Private historical state separated from published snapshots.
- Root-owned application files.
- Authenticated Nginx access.
- Rejection of unauthorized requests and access to private files.
- Rejection of tested directory traversal attempts and POST requests.
- Monitor HTTP listener restricted to the loopback interface.

## Runtime confinement

Runtime checks passed in the Debian 13 ARM64 virtual machine:

- Effective NoNewPrivileges.
- Empty effective and bounding capability sets.
- IPv4 and IPv6 socket creation denied.
- Unix sockets allowed.
- Read-only application and configuration directories.
- Read-only directories belonging to the other monitored runner.
- Write access to the configured collection and publication directories.

The original systemd units were not modified.

## YunoHost compatibility

The candidate collector was tested with the existing 2.0.0~ynh10
package on YunoHost 12 and YunoHost 13.

In both environments:

- 14 out of 14 historical events were preserved.
- Two completed jobs were preserved.
- Collection and snapshot publication succeeded.
- The monitored runner was not restarted.
- Original application files were restored after testing.

## Limitations

- Standalone tests used simulated PeerTube runner logs.
- LXC images override some systemd hardening options.
- Journal access is not restricted to a single service at the
  operating-system permission level.
- The collector account is shared between monitor instances.
- These checks are not a comprehensive security audit.
- A complete YunoHost package upgrade to application version 2.1.0
  has not been tested.
- Other Linux distributions have not been validated.
- An automated standalone installer is not provided.

No production runner was modified during this validation.
