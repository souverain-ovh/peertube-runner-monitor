#!/usr/bin/env python3
"""Collect normalized runner events from a local systemd journal (schema 1)."""

import argparse
import datetime as dt
import fcntl
import json
import os
import re
import socket
import subprocess
import tempfile
import time
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

CONFIG = Path('/etc/peertube-runner-monitor/collector.json')
STATE_DIR = Path('/var/lib/peertube-runner-monitor')
MAX_BYTES = 64 * 1024 * 1024
MAX_EVENTS = 100_000
OVERLAP_SECONDS = 300
UUID = r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}'
ANSI = re.compile(r'\x1b\[[0-?]*[ -/]*[@-~]')
CONNECTIONS = {'connected', 'connect_error', 'disconnected', 'exit'}


def iso(us):
    return dt.datetime.fromtimestamp(us / 1_000_000, dt.timezone.utc).isoformat(
        timespec='milliseconds'
    )


def load_json(path):
    with path.open('rb') as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError(f'File exceeds safety limit: {path.name}')
    return json.loads(raw)


def validate_config(config):
    unit = config['unit']
    raw = config['instance']
    if (
        not isinstance(raw, str)
        or len(raw) > 2048
        or any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in raw)
        or any(c in raw for c in ('\\', '?', '#', '%', '@'))
    ):
        raise ValueError('Invalid instance origin')
    instance = raw.rstrip('/')
    url = urlsplit(instance)
    if not isinstance(unit, str) or not re.fullmatch(
        r'[A-Za-z0-9][A-Za-z0-9_-]{0,127}\.service', unit
    ):
        raise ValueError('Unsupported systemd unit')
    if unit.startswith('peertube_remote_runner__') and not re.fullmatch(
        r'peertube_remote_runner__[0-9]{1,10}\.service', unit
    ):
        raise ValueError('Unsupported YunoHost runner unit')
    if (
        url.scheme not in ('http', 'https')
        or not url.hostname
        or url.username
        or url.password
        or url.path
        or url.query
        or url.fragment
        or any(c.isspace() or ord(c) < 32 for c in instance)
    ):
        raise ValueError('Expected an instance origin without credentials or path')
    # Reject malformed ports as well.
    _ = url.port
    return {'unit': unit, 'instance': instance}


def parse(row, instance):
    msg = row.get('MESSAGE', '')
    if not isinstance(msg, str):
        return None
    msg = ANSI.sub('', msg)
    prefix = re.escape(instance)
    job = re.search(
        r'\[' + prefix + r'\] (Processing|Finished processing) job of type '
        r'([a-z0-9-]{1,80}): (' + UUID + r')\b',
        msg,
        re.I,
    )
    video = re.search(
        r'Downloading input file '
        + prefix
        + r'/api/v1/runners/jobs/('
        + UUID
        + r')/files/videos/('
        + UUID
        + r')\b',
        msg,
        re.I,
    )
    if job:
        kind = 'finished' if job[1].lower().startswith('finished') else 'started'
        data = {'kind': kind, 'type': job[2].lower(), 'job': job[3].lower()}
    elif video:
        data = {'kind': 'video', 'job': video[1].lower(), 'video': video[2].lower()}
    elif f'Cannot connect to {instance}/runners socket' in msg:
        data = {'kind': 'connect_error'}
    elif f'Connected to {instance}/runners socket' in msg:
        data = {'kind': 'connected'}
    elif f'Disconnected from {instance}/runners socket' in msg:
        data = {'kind': 'disconnected'}
    elif 'Cleaning up after program exit' in msg:
        data = {'kind': 'exit'}
    else:
        return None
    return {
        'cursor': row['__CURSOR'],
        'us': int(row['__REALTIME_TIMESTAMP']),
        'invocation': row.get('_SYSTEMD_INVOCATION_ID', ''),
        'process': f"{row.get('_BOOT_ID', '')}:{row.get('_PID', '')}",
        **data,
    }


def atomic_json(path, data, mode=0o600):
    fd, name = tempfile.mkstemp(prefix='.' + path.name + '.', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as out:
            os.fchmod(out.fileno(), mode)
            json.dump(data, out, ensure_ascii=False, indent=2, allow_nan=False)
            out.write('\n')
            out.flush()
            if out.tell() > MAX_BYTES:
                raise ValueError('JSON safety limit exceeded; previous file retained')
            os.fsync(out.fileno())
        os.replace(name, path)
        fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def service_status(unit):
    raw = subprocess.run(
        [
            'systemctl',
            'show',
            unit,
            '--no-pager',
            '--property=LoadState,ActiveState,SubState,MainPID,InvocationID',
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=15,
    ).stdout
    result = dict(line.split('=', 1) for line in raw.splitlines() if '=' in line)
    required = {'LoadState', 'ActiveState', 'SubState', 'MainPID', 'InvocationID'}
    if not required <= result.keys():
        raise RuntimeError('Runner unit status incomplete')
    if result['LoadState'] == 'not-found':
        if (
            result['ActiveState'],
            result['SubState'],
            result['MainPID'],
            result['InvocationID'],
        ) != ('inactive', 'dead', '0', ''):
            raise RuntimeError('Inconsistent missing runner status')
    elif result['LoadState'] != 'loaded':
        raise RuntimeError('Runner unit not loaded')
    return result


def snapshot(events, service, now_us, instance, history_since):
    starts, videos, done = {}, {}, {}
    connections = []
    for event in events:
        kind = event['kind']
        if kind in CONNECTIONS:
            connections.append(event)
            continue
        job = event['job']
        key = (job, event['invocation'] or event['process'])
        if kind == 'started':
            starts[key] = event['us']
        elif kind == 'video':
            videos[job] = event['video']
        elif kind == 'finished' and job not in done:
            start = starts.get(key)
            elapsed = event['us'] - start if start is not None else -1
            done[job] = {
                'id': job,
                'type': event['type'],
                'started_at': iso(start) if elapsed >= 0 else None,
                'finished_at': iso(event['us']),
                'duration_seconds': round(elapsed / 1_000_000, 3) if elapsed >= 0 else None,
            }
    jobs = list(done.values())
    for job in jobs:
        job['video_id'] = videos.get(job['id'])
    durations = [j['duration_seconds'] for j in jobs if j['duration_seconds'] is not None]
    inv = service['InvocationID']
    active = (
        service['ActiveState'] == 'active'
        and service['SubState'] == 'running'
        and service['MainPID'] != '0'
    )
    current = [e for e in connections if inv and e['invocation'] == inv]
    latest = current[-1] if current else None
    success = next((e for e in reversed(connections) if e['kind'] == 'connected'), None)
    return {
        'schema_version': 1,
        'collected_at': iso(now_us),
        'instance': instance,
        'hostname': socket.gethostname(),
        'history_since': history_since,
        'service': {
            'load_state': service.get('LoadState', 'loaded'),
            'active_state': service['ActiveState'],
            'sub_state': service['SubState'],
            'running': active,
            'last_connection_event': latest['kind'] if latest and active else None,
            'last_connection_event_at': iso(latest['us']) if latest and active else None,
            'last_successful_connection_at': iso(success['us']) if success else None,
        },
        'totals': {
            'finished_jobs': len(jobs),
            'by_type': dict(Counter(j['type'] for j in jobs)),
            'duration_seconds': round(sum(durations), 3) if durations else None,
            'jobs_with_duration': len(durations),
            'distinct_video_ids_observed': len({j['video_id'] for j in jobs if j['video_id']}),
            'jobs_with_video_id': sum(j['video_id'] is not None for j in jobs),
        },
        'jobs': sorted(jobs, key=lambda j: j['finished_at'], reverse=True),
    }


def journal_events(unit, instance, since, until):
    args = [
        'journalctl',
        '-u',
        unit,
        '--no-pager',
        '--output=json',
        '--output-fields=MESSAGE,_BOOT_ID,_PID,_SYSTEMD_INVOCATION_ID',
        f'--until=@{until}',
    ]
    if since is not None:
        args.append(f'--since=@{since}')
    # Spool to a temporary file rather than retaining raw logs in Python memory.
    # The service timeout and bounded read below fail without deleting history.
    with tempfile.TemporaryFile() as output, tempfile.TemporaryFile() as diagnostics:
        subprocess.run(
            args,
            check=True,
            stdout=output,
            stderr=diagnostics,
            timeout=80,
            env={**os.environ, 'LC_ALL': 'C'},
        )
        # journalctl may exit successfully even if the caller cannot read the
        # system journal. Fail closed on diagnostics, without exposing raw logs.
        if diagnostics.tell():
            raise RuntimeError('Journal query reported diagnostics; check journal access')
        if output.tell() > MAX_BYTES:
            raise ValueError('Journal query exceeds safety limit; narrow initial history')
        output.seek(0)
        for line in output:
            event = parse(json.loads(line), instance)
            if event is not None:
                yield event


def collect(directory, config, public=None):
    config = validate_config(config)
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (directory / 'collector.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        state_path = directory / 'state.json'
        output = directory / 'monitor.json'
        state = (
            load_json(state_path)
            if state_path.exists()
            else {
                'schema_version': 1,
                'events': [],
                'last_scan_us': 0,
            }
        )
        if state['schema_version'] != 1 or not isinstance(state['events'], list):
            raise ValueError('Unsupported state schema')
        if state.get('source') not in (None, config):
            raise ValueError('Runner changed; refusing to merge unrelated history')
        old = load_json(output) if output.exists() else None
        if old and old['instance'].rstrip('/') != config['instance']:
            raise ValueError('Instance differs from existing history')
        now = time.time_ns() // 1000
        last = state['last_scan_us']
        if type(last) is not int or last < 0 or last > now:
            raise ValueError('Invalid scan timestamp or clock moved backwards')
        since = max(0, last // 1_000_000 - OVERLAP_SECONDS) if last else None
        # Query through a fixed cutoff, so concurrent new entries are picked up next time.
        cutoff = now // 1_000_000
        events = {e['cursor']: e for e in state['events']}
        if len(events) > MAX_EVENTS:
            raise ValueError('Event limit exceeded; history retained')
        for event in journal_events(config['unit'], config['instance'], since, cutoff):
            events[event['cursor']] = event
            if len(events) > MAX_EVENTS:
                raise ValueError('Event limit exceeded; history retained')
        ordered = sorted(events.values(), key=lambda event: event['us'])
        history_since = state.get('history_since') or (old or {}).get('history_since')
        if not history_since and ordered:
            history_since = iso(ordered[0]['us'])
        data = snapshot(
            ordered, service_status(config['unit']), now, config['instance'], history_since
        )
        data['unit'] = config['unit']
        if old and not {j['id'] for j in old['jobs']} <= {j['id'] for j in data['jobs']}:
            raise ValueError('Previously observed jobs missing; refusing to replace history')
        atomic_json(
            state_path,
            {
                'schema_version': 1,
                'source': config,
                'history_since': history_since,
                'last_scan_us': cutoff * 1_000_000,
                'events': ordered,
            },
        )
        atomic_json(output, data)
        if public is not None:
            atomic_json(public / 'monitor.json', data, mode=0o640)
        return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state-dir', type=Path, default=STATE_DIR)
    parser.add_argument('--config', type=Path, default=CONFIG)
    parser.add_argument('--publish-dir', type=Path, help='Existing dedicated public data directory')
    args = parser.parse_args()
    if args.publish_dir is not None:
        private = args.state_dir.resolve()
        public = args.publish_dir.resolve(strict=True)
        if (
            not public.is_dir()
            or private == public
            or private in public.parents
            or public in private.parents
        ):
            parser.error('Public and private data directories must be separate')
    data = collect(
        args.state_dir,
        load_json(args.config),
        public=public if args.publish_dir is not None else None,
    )
    print(json.dumps({'running': data['service']['running'], **data['totals']}, indent=2))


if __name__ == '__main__':
    main()
