import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import collector as c
from test_collector import CONFIG, SERVICE, example_events


class PublishTests(unittest.TestCase):
    def test_only_snapshot_is_public(self):
        with tempfile.TemporaryDirectory() as root:
            base = Path(root)
            private, public = base / 'private', base / 'public'
            public.mkdir()
            config = base / 'config.json'
            config.write_text(json.dumps(CONFIG))
            with (
                patch.object(c, 'journal_events', return_value=example_events()),
                patch.object(c, 'service_status', return_value=SERVICE),
                patch(
                    'sys.argv',
                    [
                        'collector.py',
                        '--state-dir',
                        str(private),
                        '--config',
                        str(config),
                        '--publish-dir',
                        str(public),
                    ],
                ),
            ):
                c.main()
            self.assertEqual([p.name for p in public.iterdir()], ['monitor.json'])
            self.assertEqual((private / 'state.json').stat().st_mode & 0o777, 0o600)
            self.assertEqual((public / 'monitor.json').stat().st_mode & 0o777, 0o640)
            self.assertEqual(c.load_json(public / 'monitor.json')['totals']['finished_jobs'], 1)
            self.assertEqual(c.load_json(public / 'monitor.json')['unit'], CONFIG['unit'])

    def test_overlapping_dirs_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            private = Path(root)
            public = private / 'public'
            public.mkdir()
            with (
                patch(
                    'sys.argv',
                    ['collector.py', '--state-dir', str(private), '--publish-dir', str(public)],
                ),
                self.assertRaises(SystemExit),
            ):
                c.main()
