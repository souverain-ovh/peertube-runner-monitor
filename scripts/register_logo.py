#!/usr/bin/env python3
"""Register the default logo without replacing an administrator's choice."""

import hashlib
from pathlib import Path

PERMISSION = 'peertube_runner_monitor.main'
LOGO = Path('/var/www/peertube_runner_monitor/web/favicon.png')


def register_default_logo(path, permission_info, update):
    with path.open('rb') as logo:
        content = logo.read()
        if not content.startswith(b'\x89PNG\r\n\x1a\n'):
            raise ValueError('The packaged logo must be a PNG')
        digest = hashlib.sha256(content).hexdigest()
        current = permission_info(PERMISSION).get('logo_hash')
        if current and current != digest:
            return False
        # Re-register our own logo after restoration, in case the cached PNG
        # is missing on the destination. Never replace a different logo hash.
        logo.seek(0)
        update(PERMISSION, logo=logo)
        return True


if __name__ == '__main__':
    # Use YunoHost's own permission settings implementation. This internal
    # function is version-dependent; the caller treats failure as non-fatal.
    from yunohost.permission import _update_app_permission_setting, user_permission_info

    register_default_logo(LOGO, user_permission_info, _update_app_permission_setting)
