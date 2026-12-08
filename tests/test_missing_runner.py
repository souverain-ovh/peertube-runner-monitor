"""Distinguish a missing runner from errors, and preserve its history."""

import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import collector as c
from test_collector import CONFIG, SERVICE, example_events

MISSING = {
    'LoadState': 'not-found',
    'ActiveState': 'inactive',
    'SubState': 'dead',
    'MainPID': '0',
    'InvocationID': '',
}
LOADED = {**SERVICE, 'LoadState': 'loaded'}


def response(properties):
    return subprocess.CompletedProcess(
        [], 0, stdout='\n'.join(f'{key}={value}' for key, value in properties.items())
    )


class MissingRunnerTests(unittest.TestCase):
    def test_missing_unit(self):
        with patch.object(c.subprocess, 'run', return_value=response(MISSING)):
            self.assertEqual(c.service_status(CONFIG['unit']), MISSING)

    def test_incomplete_or_inconsistent(self):
        invalid = [
            {k: v for k, v in MISSING.items() if k != 'MainPID'},
            {**MISSING, 'ActiveState': 'active'},
            {**MISSING, 'LoadState': 'masked'},
            {**MISSING, 'LoadState': 'error'},
        ]
        for value in invalid:
            with (
                self.subTest(value=value),
                patch.object(c.subprocess, 'run', return_value=response(value)),
                self.assertRaises(RuntimeError),
            ):
                c.service_status(CONFIG['unit'])

    def test_systemctl_error_not_hidden(self):
        with (
            patch.object(
                c.subprocess, 'run', side_effect=subprocess.CalledProcessError(1, 'systemctl')
            ),
            self.assertRaises(subprocess.CalledProcessError),
        ):
            c.service_status(CONFIG['unit'])

    def test_history_publication_and_recovery(self):
        with tempfile.TemporaryDirectory() as temp:
            private = Path(temp) / 'private'
            public = Path(temp) / 'public'
            public.mkdir()
            with (
                patch.object(c, 'journal_events', return_value=example_events()),
                patch.object(c, 'service_status', return_value=LOADED),
            ):
                before = c.collect(private, CONFIG, public=public)
            original_events = c.load_json(private / 'state.json')['events']
            with (
                patch.object(c, 'journal_events', return_value=[]),
                patch.object(c, 'service_status', return_value=MISSING),
            ):
                absent = c.collect(private, CONFIG, public=public)
            self.assertFalse(absent['service']['running'])
            self.assertEqual(absent['service']['load_state'], 'not-found')
            self.assertEqual(absent['totals'], before['totals'])
            self.assertEqual(absent['jobs'], before['jobs'])
            self.assertEqual(c.load_json(private / 'state.json')['events'], original_events)
            self.assertEqual(c.load_json(public / 'monitor.json'), absent)
            with (
                patch.object(c, 'journal_events', return_value=example_events()),
                patch.object(c, 'service_status', return_value=LOADED),
            ):
                recovered = c.collect(private, CONFIG, public=public)
            self.assertTrue(recovered['service']['running'])
            self.assertEqual(recovered['totals'], before['totals'])

    def test_journal_error_retains_files(self):
        with tempfile.TemporaryDirectory() as temp:
            private = Path(temp)
            with (
                patch.object(c, 'journal_events', return_value=example_events()),
                patch.object(c, 'service_status', return_value=LOADED),
            ):
                c.collect(private, CONFIG)
            paths = [private / name for name in ('state.json', 'monitor.json')]
            original = [path.read_bytes() for path in paths]
            with (
                patch.object(c, 'journal_events', side_effect=RuntimeError('journal error')),
                patch.object(c, 'service_status', return_value=MISSING),
                self.assertRaises(RuntimeError),
            ):
                c.collect(private, CONFIG)
            self.assertEqual([path.read_bytes() for path in paths], original)
