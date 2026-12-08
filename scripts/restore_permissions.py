#!/usr/bin/env python3
"""Reapply the package's ownership policy after YunoHost restores files."""

import grp
import os
import pwd
import re
import stat
import sys
from pathlib import Path

APP = 'peertube_runner_monitor'
RUNNER = re.compile(r'peertube_remote_runner(?:__[0-9]{1,10})?')
SOURCES = ('collector.py', 'discover.py', 'provision_runners.py', 'LICENSE', 'LICENSE-ALF.md')
WEB = (
    'index.html',
    'runner.js',
    'i18n.js',
    'runner.css',
    'theme-fonts.css',
    'favicon.png',
    'peertube-logo.svg',
    'runners.json',
)
FONTS = ('LibreBaskerville', 'LibreCaslonDisplay', 'SourceSans3')


def fix(path, uid, gid, mode, *, directory=False, optional=False):
    """Change only an opened regular file or directory; never follow links."""
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    if directory:
        flags |= os.O_DIRECTORY
    try:
        fd = os.open(path, flags)
    except FileNotFoundError:
        if optional:
            return
        raise
    try:
        info = os.fstat(fd)
        if directory:
            if not stat.S_ISDIR(info.st_mode):
                raise ValueError(f'Unexpected directory: {path}')
        elif not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError(f'Unexpected file type: {path}')
        os.fchown(fd, uid, gid)
        os.fchmod(fd, mode)
    finally:
        os.close(fd)


def normalize(install, data, uid, gid, web_gid, *, root_uid=0, root_gid=0):
    """Restore known paths only, including dormant histories; do not rewrite data."""
    web = install / 'web'
    config = install / 'config'
    public = web / 'runners'
    # Lock down parents before traversing their children.
    fix(install, root_uid, gid, 0o750, directory=True)
    for path in (web, web / 'fonts', public):
        fix(path, root_uid, root_gid, 0o755, directory=True)
    for path in (config, data):
        fix(path, root_uid, gid, 0o750, directory=True)
    for name in SOURCES:
        if name.endswith('.py'):
            fix(install / name, root_uid, gid, 0o640)
        else:
            fix(install / name, root_uid, root_gid, 0o644)
    fix(install / 'NOTICE.md', root_uid, root_gid, 0o644, optional=True)
    for name in WEB:
        fix(web / name, root_uid, root_gid, 0o644)
    for name in FONTS:
        for suffix in ('.ttf', '-OFL.txt'):
            fix(web / 'fonts' / (name + suffix), root_uid, root_gid, 0o644)
    for path in config.iterdir():
        if path.suffix == '.json' and RUNNER.fullmatch(path.stem):
            fix(path, root_uid, gid, 0o640)
    for path in data.iterdir():
        if RUNNER.fullmatch(path.name):
            fix(path, uid, gid, 0o700, directory=True)
            for name in ('state.json', 'monitor.json', 'collector.lock'):
                fix(path / name, uid, gid, 0o600, optional=True)
    for path in public.iterdir():
        if RUNNER.fullmatch(path.name):
            # Keep all snapshots inaccessible until discovery reopens active runners.
            fix(path, root_uid, root_gid, 0o700, directory=True)
            fix(path / 'monitor.json', uid, web_gid, 0o640, optional=True)


if __name__ == '__main__':
    expected = [f'/var/www/{APP}', f'/var/lib/{APP}', APP]
    if os.geteuid() != 0 or sys.argv[1:] != expected:
        sys.exit('Run only from the privileged package lifecycle')
    normalize(
        Path(expected[0]),
        Path(expected[1]),
        pwd.getpwnam(APP).pw_uid,
        grp.getgrnam(APP).gr_gid,
        grp.getgrnam('www-data').gr_gid,
    )
