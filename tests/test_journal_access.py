"""Contrôles des erreurs de lecture du journal, sans systemd réel."""

import json
import subprocess
import unittest
from unittest.mock import patch

import collector as c
from test_collector import INSTANCE, CONFIG, JOB, NOW


class JournalAccessTests(unittest.TestCase):
    def test_refuse_diagnostics_even_with_zero_exit(self):
        def run(*args, **kwargs):
            kwargs['stderr'].write(b'No journal files were opened due to insufficient permissions.')
            return subprocess.CompletedProcess(args[0], 0)

        with patch.object(c.subprocess, 'run', side_effect=run):
            with self.assertRaisesRegex(RuntimeError, 'Journal query reported diagnostics'):
                list(c.journal_events(CONFIG['unit'], INSTANCE, None, NOW // 1_000_000))

    def test_empty_success_is_valid(self):
        with patch.object(c.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0)):
            self.assertEqual(
                list(c.journal_events(CONFIG['unit'], INSTANCE, None, NOW // 1_000_000)), []
            )

    def test_normal_event(self):
        def run(*args, **kwargs):
            row = {
                'MESSAGE': f'[{INSTANCE}] Finished processing job of type vod-hls-transcoding: {JOB}',
                '__CURSOR': 'cursor',
                '__REALTIME_TIMESTAMP': str(NOW),
            }
            kwargs['stdout'].write(json.dumps(row).encode() + b'\n')
            return subprocess.CompletedProcess(args[0], 0)

        with patch.object(c.subprocess, 'run', side_effect=run):
            events = list(c.journal_events(CONFIG['unit'], INSTANCE, None, NOW // 1_000_000))
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]['job'], JOB)
