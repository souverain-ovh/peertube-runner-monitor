import re
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class PackageCheckTests(unittest.TestCase):
    def test_test_manifest(self):
        tests = tomllib.loads((ROOT / 'tests.toml').read_text())
        self.assertEqual(tests['test_format'], 1.0)
        self.assertEqual(set(tests['default']['exclude']), {'install.root', 'change_url'})

    def test_web_app_detectable(self):
        install = (ROOT / 'scripts/install').read_text()
        self.assertIsNotNone(re.search(r'^ynh_config_add_nginx\b', install, re.MULTILINE))
