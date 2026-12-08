#!/usr/bin/env python3
"""Discover YunoHost runner units without reading registration tokens.

Run at installation/configuration time with permission to query YunoHost.
This command does not change any runner, configuration or systemd unit.
"""

import argparse
import json
import re
import socket
import subprocess
import sys

from collector import validate_config

UNIT = re.compile(r'peertube_remote_runner(?:__[0-9]{1,10})?\.service')


def discover():
    """Return validated configs for all recognized installed runner services."""
    result = subprocess.run(
        ['systemctl', 'list-unit-files', '--type=service', '--no-legend', '--no-pager'],
        check=True,
        capture_output=True,
        text=True,
        timeout=30,
    )
    units = sorted(
        {
            line.split()[0]
            for line in result.stdout.splitlines()
            if line.split() and UNIT.fullmatch(line.split()[0])
        }
    )
    configs = []
    for unit in units:
        app = unit.removesuffix('.service')
        result = subprocess.run(
            ['yunohost', 'app', 'setting', app, 'peertube_url'],
            check=True,
            capture_output=True,
            text=True,
            timeout=30,
        )
        configs.append(validate_config({'unit': unit, 'instance': result.stdout.strip()}))
    return configs


def manifest(configs):
    """Construire l’index public à partir des configurations validées."""
    runners = []
    seen = set()
    for config in configs:
        config = validate_config(config)
        runner_id = config['unit'].removesuffix('.service')
        if runner_id in seen:
            raise ValueError('Duplicate runner identifier')
        seen.add(runner_id)
        runners.append({'id': runner_id, 'instance': config['instance']})
    hostname = socket.gethostname()
    if not re.fullmatch(r'[A-Za-z0-9._-]{1,255}', hostname):
        raise ValueError('Invalid local hostname')
    return {
        'schema_version': 1,
        'hostname': hostname,
        'runners': sorted(runners, key=lambda r: r['id']),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', action='store_true', help='Print the public runner index')
    args = parser.parse_args()
    try:
        configs = discover()
        print(json.dumps(manifest(configs) if args.manifest else configs, indent=2))
    except (OSError, ValueError, subprocess.SubprocessError):
        # Do not expose subprocess stderr or possibly sensitive configuration.
        print(
            'Runner discovery failed; check YunoHost permissions and configuration.',
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
