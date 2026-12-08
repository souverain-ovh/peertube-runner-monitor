"""Tests sans accès réseau, sans systemd et sans données personnelles."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import collector as c

INSTANCE = 'https://video.example.org'
CONFIG = {'instance': INSTANCE, 'unit': 'peertube_remote_runner.service'}
JOB = '00000000-0000-4000-8000-000000000001'
VIDEO = '00000000-0000-4000-8000-000000000002'
SERVICE = {'ActiveState': 'active', 'SubState': 'running', 'MainPID': '42', 'InvocationID': 'test'}
NOW = 1_800_000_000_000_000


def event(message, seq):
    return c.parse(
        {
            'MESSAGE': message,
            '__CURSOR': str(seq),
            '__REALTIME_TIMESTAMP': str(NOW + seq * 1_000_000),
            '_SYSTEMD_INVOCATION_ID': 'test',
        },
        INSTANCE,
    )


def example_events():
    return [
        event(f'Connected to {INSTANCE}/runners socket', 1),
        event(f'[{INSTANCE}] Processing job of type vod-hls-transcoding: {JOB}', 2),
        event(
            f'Downloading input file {INSTANCE}/api/v1/runners/jobs/{JOB}/files/videos/{VIDEO}?secret=hidden',
            3,
        ),
        event(f'[{INSTANCE}] Finished processing job of type vod-hls-transcoding: {JOB}', 5),
    ]


class CollectorTests(unittest.TestCase):
    def test_config(self):
        self.assertEqual(c.validate_config(CONFIG), CONFIG)
        for url in ('file:///tmp/x', 'https://a:b@host', 'https://host/path', 'https://host?key=x'):
            with self.subTest(url=url), self.assertRaises(ValueError):
                c.validate_config({**CONFIG, 'instance': url})

    def test_filter(self):
        self.assertIsNone(
            event(
                f'[https://other.example] Finished processing job of type vod-hls-transcoding: {JOB}',
                1,
            )
        )
        self.assertNotIn('secret', json.dumps(example_events()))

    def test_snapshot(self):
        events = example_events()
        d = c.snapshot(events + events[-1:], SERVICE, NOW, INSTANCE, None)
        self.assertEqual(d['totals']['finished_jobs'], 1)
        self.assertEqual(d['jobs'][0]['duration_seconds'], 3)
        self.assertEqual(d['jobs'][0]['video_id'], VIDEO)
        self.assertEqual(d['service']['last_connection_event'], 'connected')

    def test_missing_start(self):
        d = c.snapshot(example_events()[-1:], SERVICE, NOW, INSTANCE, None)
        self.assertIsNone(d['jobs'][0]['duration_seconds'])

    def test_atomic(self):
        with tempfile.TemporaryDirectory() as root:
            p = Path(root) / 'data.json'
            c.atomic_json(p, {'value': 1})
            with self.assertRaises(ValueError):
                c.atomic_json(p, {'value': float('nan')})
            self.assertEqual(c.load_json(p), {'value': 1})
            self.assertEqual(p.stat().st_mode & 0o777, 0o600)

    def test_migration_and_repeat(self):
        with tempfile.TemporaryDirectory() as root:
            p = Path(root)
            c.atomic_json(
                p / 'state.json',
                {'schema_version': 1, 'last_scan_us': 0, 'events': example_events()},
            )
            with (
                patch.object(c, 'journal_events', return_value=example_events()),
                patch.object(c, 'service_status', return_value=SERVICE),
            ):
                c.collect(p, CONFIG)
                c.collect(p, CONFIG)
            self.assertEqual(c.load_json(p / 'monitor.json')['totals']['finished_jobs'], 1)
            self.assertEqual(c.load_json(p / 'state.json')['source'], CONFIG)
            with self.assertRaises(ValueError):
                c.collect(p, {**CONFIG, 'instance': 'https://other.example'})

    def test_fail_without_losing_state(self):
        with tempfile.TemporaryDirectory() as root:
            p = Path(root)
            c.atomic_json(p / 'state.json', {'schema_version': 1, 'last_scan_us': 0, 'events': []})
            old = (p / 'state.json').read_bytes()
            with patch.object(c, 'journal_events', side_effect=RuntimeError('test')):
                with self.assertRaises(RuntimeError):
                    c.collect(p, CONFIG)
            self.assertEqual((p / 'state.json').read_bytes(), old)


if __name__ == '__main__':
    unittest.main()
