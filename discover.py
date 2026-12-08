#!/usr/bin/env python3
"""Discover YunoHost runner units without reading registration tokens.

Run at installation/configuration time with permission to query YunoHost.
This command does not change any runner, configuration or systemd unit.
"""
import json
import re
import subprocess
import sys

from collector import validate_config

UNIT = re.compile(r'peertube_remote_runner(?:__\d+)?\.service')


def discover():
    """Return validated configs for all recognized installed runner services."""
    result = subprocess.run(
        ['systemctl', 'list-unit-files', '--type=service', '--no-legend', '--no-pager'],
        check=True, capture_output=True, text=True, timeout=30,
    )
    units = sorted({line.split()[0] for line in result.stdout.splitlines()
                    if line.split() and UNIT.fullmatch(line.split()[0])})
    configs = []
    for unit in units:
        app = unit.removesuffix('.service')
        result = subprocess.run(
            ['yunohost', 'app', 'setting', app, 'peertube_url'],
            check=True, capture_output=True, text=True, timeout=30,
        )
        configs.append(validate_config({'unit': unit, 'instance': result.stdout.strip()}))
    return configs


def main():
    try:
        print(json.dumps(discover(), indent=2))
    except (OSError, ValueError, subprocess.SubprocessError):
        # Do not expose subprocess stderr or possibly sensitive configuration.
        print('Runner discovery failed; check YunoHost permissions and configuration.', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
