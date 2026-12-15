"""Environment discovery and exact names in manually cited evidence."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import inventory


class Inventory(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)

    def check_env(self, *names):
        data = {key: {} for key in ("api", "screens", "runbook", "data", "coverage", "states", "process", "roles", "quiz")}
        data["runbook"]["env"] = [{"name": name, "evidence": [ref]} for name, ref in names]
        inventory.check(data, self.repo)

    def test_manual_env_evidence(self):
        path = self.repo / "settings.conf"
        path.write_text("PREFIX_SETTING\nSETTING_EXTRA\nSETTING=value\nEXTRA=value\n")
        with self.assertRaisesRegex(ValueError, "missing name"):
            self.check_env(("SETTING", "settings.conf:1-2"))
        with patch.object(Path, "read_text", autospec=True, side_effect=Path.read_text) as read:
            self.check_env(("SETTING", "settings.conf:1-3"), ("EXTRA", "settings.conf:4"))
            self.assertEqual(read.call_count, 1)
        path.write_text("PREFIX_SETTING\nSETTING_EXTRA\nEXTRA=value\n")
        with self.assertRaisesRegex(ValueError, "missing name"):
            self.check_env(("SETTING", "settings.conf:1-3"))

    def test_python_comments_and_invalid_source(self):
        path = self.repo / "config.py"
        path.write_text('marker = "#"; value = os.getenv("REAL")  # os.getenv("FAKE")\n'
                        'if True:\n    pass\n  pass\nother = os.environ["OTHER"]\n')
        self.assertEqual(inventory.collect(self.repo)[0]["env"], {
            "REAL": ["config.py:1"], "OTHER": ["config.py:5"]})
        path.write_text('value = os.getenv("REAL") # os.getenv("FAKE")\nunfinished = (\n')
        self.assertEqual(inventory.collect(self.repo)[0]["env"], {"REAL": ["config.py:1"]})
        with self.assertRaisesRegex(ValueError, "missing name"):
            self.check_env(("REAL", "config.py:1"), ("FAKE", "config.py:1"))


if __name__ == "__main__":
    unittest.main()
