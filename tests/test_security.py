"""Regression tests for the security review; no live runner or network."""

import fcntl
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import collector as c
from test_collector import CONFIG, SERVICE, example_events


class SecurityTests(unittest.TestCase):
    def test_invalid_origins(self):
        for origin in (
            'https://example.org\\evil.example',
            '\nhttps://example.org',
            'https://example.org?',
            'https://example.org#',
            'https://%65xample.org',
            'https://@example.org',
            'https://example.org\x7f',
        ):
            with self.subTest(origin=origin), self.assertRaises(ValueError):
                c.validate_config({**CONFIG, 'instance': origin})

    def test_reject_non_ascii_or_long_unit_suffix(self):
        for unit in (
            'peertube_remote_runner__١.service',
            'peertube_remote_runner__12345678901.service',
        ):
            with self.subTest(unit=unit), self.assertRaises(ValueError):
                c.validate_config({**CONFIG, 'unit': unit})

    def test_publication_holds_collection_lock(self):
        with tempfile.TemporaryDirectory() as root:
            private = Path(root) / 'private'
            public = Path(root) / 'public'
            public.mkdir()
            real_write = c.atomic_json
            checked = []

            def verify_lock(path, data, mode=0o600):
                if path == public / 'monitor.json':
                    with (private / 'collector.lock').open('a') as lock:
                        with self.assertRaises(BlockingIOError):
                            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    checked.append(path)
                real_write(path, data, mode)

            with (
                patch.object(c, 'journal_events', return_value=example_events()),
                patch.object(c, 'service_status', return_value=SERVICE),
                patch.object(c, 'atomic_json', side_effect=verify_lock),
            ):
                c.collect(private, CONFIG, public=public)
            self.assertEqual(checked, [public / 'monitor.json'])

    def test_spool_limit_configured(self):
        unit = Path(__file__).resolve().parents[1] / 'systemd/peertube-runner-monitor@.service'
        self.assertIn('LimitFSIZE=64M', unit.read_text().splitlines())
