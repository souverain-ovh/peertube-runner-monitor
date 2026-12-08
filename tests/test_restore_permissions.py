import os
import stat
import tempfile
import unittest
from pathlib import Path

from scripts.restore_permissions import FONTS, SOURCES, WEB, fix, normalize


class RestorePermissionTests(unittest.TestCase):
    def test_generic_restore_modes_are_repaired_without_changing_history(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            install, data = root / 'install', root / 'data'
            web = install / 'web'
            runner = 'peertube_remote_runner__2'
            for folder in (
                web / 'fonts',
                install / 'config',
                web / 'runners' / runner,
                data / runner,
            ):
                folder.mkdir(parents=True)
            paths = [install / name for name in (*SOURCES, 'NOTICE.md')]
            paths += [web / name for name in WEB]
            paths += [
                web / 'fonts' / (font + suffix) for font in FONTS for suffix in ('.ttf', '-OFL.txt')
            ]
            paths += [
                install / 'config' / (runner + '.json'),
                data / runner / 'state.json',
                web / 'runners' / runner / 'monitor.json',
            ]
            for path in paths:
                path.write_bytes(b'original bytes')
                path.chmod(0o640)
            install.chmod(0o750)
            web.chmod(0o750)
            uid, gid = os.getuid(), os.getgid()
            normalize(install, data, uid, gid, gid, root_uid=uid, root_gid=gid)

            def mode(path):
                return stat.S_IMODE(path.stat().st_mode)

            self.assertEqual(mode(install), 0o750)
            self.assertEqual(mode(web), 0o755)
            self.assertEqual(mode(web / 'index.html'), 0o644)
            self.assertEqual(mode(install / 'collector.py'), 0o640)
            self.assertEqual(mode(install / 'config'), 0o750)
            self.assertEqual(mode(data / runner), 0o700)
            self.assertEqual(mode(data / runner / 'state.json'), 0o600)
            self.assertEqual(mode(web / 'runners' / runner), 0o700)
            self.assertEqual(mode(web / 'runners' / runner / 'monitor.json'), 0o640)
            for path in paths:
                self.assertEqual(path.read_bytes(), b'original bytes')

    def test_symlink_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            target = root / 'target'
            target.write_text('safe')
            target.chmod(0o600)
            link = root / 'link'
            link.symlink_to(target)
            with self.assertRaises(OSError):
                fix(link, os.getuid(), os.getgid(), 0o644)
            self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o600)

    def test_hardlink_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            target = root / 'target'
            target.write_text('safe')
            target.chmod(0o600)
            link = root / 'link'
            os.link(target, link)
            with self.assertRaises(ValueError):
                fix(link, os.getuid(), os.getgid(), 0o644)
            self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o600)

    def test_restore_repairs_before_configuration(self):
        script = (Path(__file__).resolve().parents[1] / 'scripts/restore').read_text()
        self.assertLess(
            script.index('ynh_restore_everything'), script.index('restore_permissions.py')
        )
        self.assertLess(script.index('restore_permissions.py'), script.index('prm_configure'))
