import os
import subprocess
import tempfile
import tomllib
import unittest
from pathlib import Path

from scripts.provision_runners import directory

ROOT = Path(__file__).resolve().parents[1]


class PackagingTests(unittest.TestCase):
    def test_manifest_permissions(self):
        manifest = tomllib.loads((ROOT / 'manifest.toml').read_text())
        self.assertEqual(manifest['packaging_format'], 2)
        self.assertFalse(manifest['integration']['multi_instance'])
        main = manifest['resources']['permissions']['main']
        self.assertEqual(main['allowed'], 'admins')
        self.assertTrue(main['protected'])
        self.assertFalse(main['auth_header'])

    def test_shell_syntax(self):
        for name in ('_common.sh', 'install', 'upgrade', 'remove', 'backup', 'restore'):
            with self.subTest(name=name):
                subprocess.run(['bash', '-n', str(ROOT / 'scripts' / name)], check=True)

    def test_directory_rejects_symlink(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'target').mkdir()
            (root / 'link').symlink_to(root / 'target', target_is_directory=True)
            with self.assertRaises(ValueError):
                directory(root / 'link', os.getuid(), os.getgid(), 0o700)

    def test_service_restrictions(self):
        unit = (ROOT / 'conf/collector.service').read_text()
        for setting in (
            'User=__APP__',
            'SupplementaryGroups=systemd-journal',
            'RestrictAddressFamilies=AF_UNIX',
            'NoNewPrivileges=yes',
            'ProtectSystem=strict',
            'LimitFSIZE=64M',
        ):
            self.assertIn(setting, unit)
        self.assertNotIn('/opt/peertube-runner-monitor/', unit)
