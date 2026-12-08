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

    def test_install_directory_and_auth_policy(self):
        manifest = tomllib.loads((ROOT / 'manifest.toml').read_text())
        self.assertEqual(manifest['integration']['sso'], 'not_relevant')
        resources = manifest['resources']
        self.assertEqual(resources['install_dir']['group'], '__APP__:rx')
        self.assertIn('acl', resources['apt']['packages'].split(', '))
        self.assertEqual(resources['permissions']['main']['allowed'], 'admins')
        self.assertTrue(resources['permissions']['main']['protected'])
        common = (ROOT / 'scripts/_common.sh').read_text()
        self.assertIn('chmod 0750 "$install_dir"', common)
        self.assertIn('setfacl -m u:www-data:--x "$install_dir"', common)
        self.assertIn('    prm_restrict_install_dir || return 1\n    python3 -B', common)
        self.assertIn('"$source_dir/NOTICE.md"', common)

    def test_nginx_security_headers(self):
        nginx = (ROOT / 'conf/nginx.conf').read_text()
        self.assertNotIn('add_header ', nginx)
        for header in (
            'Cache-Control',
            'X-Content-Type-Options',
            'Referrer-Policy',
            'Content-Security-Policy',
        ):
            self.assertIn(f'more_set_headers "{header}: ', nginx)
