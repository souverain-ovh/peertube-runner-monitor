"""Discovery tests using fictitious systemd and YunoHost results."""

import subprocess
import unittest
from unittest.mock import patch

import discover


class DiscoveryTests(unittest.TestCase):
    def test_multiple_units(self):
        units = (
            'peertube_remote_runner.service enabled enabled\n'
            'peertube_remote_runner__2.service disabled enabled\n'
            'unrelated.service enabled enabled\n'
        )
        with patch.object(
            discover.subprocess,
            'run',
            side_effect=[
                subprocess.CompletedProcess([], 0, stdout=units),
                subprocess.CompletedProcess([], 0, stdout='https://video.example.org\n'),
                subprocess.CompletedProcess([], 0, stdout='https://video.example.net\n'),
            ],
        ) as run:
            configs = discover.discover()
        self.assertEqual(len(configs), 2)
        self.assertEqual(configs[1]['unit'], 'peertube_remote_runner__2.service')
        self.assertEqual(configs[0]['instance'], 'https://video.example.org')
        self.assertTrue(all(call.args[0][-1] == 'peertube_url' for call in run.call_args_list[1:]))

    def test_no_runner(self):
        with patch.object(
            discover.subprocess,
            'run',
            return_value=subprocess.CompletedProcess(
                [], 0, stdout='other.service enabled enabled\n'
            ),
        ):
            self.assertEqual(discover.discover(), [])

    def test_reject_invalid_url(self):
        with patch.object(
            discover.subprocess,
            'run',
            side_effect=[
                subprocess.CompletedProcess(
                    [], 0, stdout='peertube_remote_runner.service enabled enabled\n'
                ),
                subprocess.CompletedProcess([], 0, stdout='https://user:secret@example.org'),
            ],
        ):
            with self.assertRaises(ValueError):
                discover.discover()

    @patch.object(discover.socket, 'gethostname', return_value='test.home.arpa')
    def test_manifest(self, hostname):
        configs = [
            {'unit': 'peertube_remote_runner__2.service', 'instance': 'https://video.example.net'},
            {'unit': 'peertube_remote_runner.service', 'instance': 'https://video.example.org'},
        ]
        self.assertEqual(
            discover.manifest(configs),
            {
                'schema_version': 1,
                'hostname': 'test.home.arpa',
                'runners': [
                    {'id': 'peertube_remote_runner', 'instance': 'https://video.example.org'},
                    {'id': 'peertube_remote_runner__2', 'instance': 'https://video.example.net'},
                ],
            },
        )
        self.assertEqual(
            discover.manifest([]),
            {'schema_version': 1, 'hostname': 'test.home.arpa', 'runners': []},
        )

    def test_manifest_invalid_hostname(self):
        with patch.object(discover.socket, 'gethostname', return_value='bad\nname'):
            with self.assertRaises(ValueError):
                discover.manifest([])

    def test_manifest_rejects_duplicate(self):
        config = {'unit': 'peertube_remote_runner.service', 'instance': 'https://video.example.org'}
        with self.assertRaises(ValueError):
            discover.manifest([config, config])

    def test_manifest_rejects_invalid_id(self):
        with self.assertRaises(ValueError):
            discover.manifest(
                [{'unit': '../other.service', 'instance': 'https://video.example.org'}]
            )
