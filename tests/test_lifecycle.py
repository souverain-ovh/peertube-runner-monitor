import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ('install', 'upgrade', 'backup', 'restore', 'remove')


class LifecycleTests(unittest.TestCase):
    def test_common_loader_from_other_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            scripts = base / 'package scripts'
            scripts.mkdir()
            shutil.copyfile(ROOT / 'scripts' / '_common.sh', scripts / '_common.sh')
            for name in SCRIPTS:
                with self.subTest(script=name):
                    loader = (ROOT / 'scripts' / name).read_text().splitlines()[1]
                    probe = scripts / name
                    probe.write_text(loader + '\ndeclare -F prm_assert_paths >/dev/null\n')
                    subprocess.run(['bash', str(probe)], cwd=base, check=True)

    def test_missing_common_stops_script(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            for name in SCRIPTS:
                with self.subTest(script=name):
                    loader = (ROOT / 'scripts' / name).read_text().splitlines()[1]
                    probe = base / name
                    probe.write_text(loader + '\nexit 0\n')
                    result = subprocess.run(
                        ['bash', str(probe)], cwd=base, capture_output=True, check=False
                    )
                    self.assertNotEqual(result.returncode, 0)
