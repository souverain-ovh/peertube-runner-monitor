import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from scripts.register_logo import PERMISSION, register_default_logo

ROOT = Path(__file__).resolve().parents[1]
PNG = b'\x89PNG\r\n\x1a\nfixture'


class LogoTests(unittest.TestCase):
    def test_new_and_existing_default_logo(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'logo.png'
            path.write_bytes(PNG)
            digest = hashlib.sha256(PNG).hexdigest()
            for previous in ({}, {'logo_hash': digest}):
                with self.subTest(previous=previous):
                    info = Mock(return_value=previous)
                    update = Mock(
                        side_effect=lambda permission, logo: self.assertEqual(logo.read(), PNG)
                    )
                    self.assertTrue(register_default_logo(path, info, update))
                    info.assert_called_once_with(PERMISSION)
                    self.assertEqual(update.call_args.args, (PERMISSION,))
                    update.assert_called_once()

    def test_custom_logo_is_preserved(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'logo.png'
            path.write_bytes(PNG)
            update = Mock()
            self.assertFalse(
                register_default_logo(path, Mock(return_value={'logo_hash': 'a' * 64}), update)
            )
            update.assert_not_called()

    def test_invalid_png_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'logo.png'
            path.write_bytes(b'not a PNG')
            update = Mock()
            with self.assertRaises(ValueError):
                register_default_logo(path, Mock(), update)
            update.assert_not_called()

    def test_logo_is_registered_on_all_three_lifecycle_paths(self):
        common = (ROOT / 'scripts/_common.sh').read_text()
        configure = common.split('prm_configure() {', 1)[1].split('\n}', 1)[0]
        self.assertIn('prm_register_logo', configure)
        for name in ('install', 'upgrade', 'restore'):
            with self.subTest(script=name):
                self.assertIn('\nprm_configure\n', (ROOT / 'scripts' / name).read_text())
