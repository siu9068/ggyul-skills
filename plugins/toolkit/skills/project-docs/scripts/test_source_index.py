"""탐색 위치만 저장하고 변경된 파일의 줄 번호는 재사용하지 않는다."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class SourceIndexTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name)
        self.root = self.tmp / "repo"
        self.root.mkdir()
        self.src = self.root / "api.py"
        self.src.write_text("def save():\n    return 123456\n")

    def invoke(self, key, *args, ok=True):
        result = subprocess.run([sys.executable, "-B", Path(__file__).with_name("source_index.py"),
                                 "--root", self.root, "--tmp", self.tmp, "--doc", key, *args],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        return result.stdout

    def test_locations(self):
        row = ["--add", "API-001", "api.py", "1"]
        self.invoke("08", *row, "--add", "API-001", "./api.py", "1")
        self.invoke("08", *row, "--add", "save", "api.py", "2")
        expected = [["08", "API-001", "api.py", 1], ["08", "save", "api.py", 2]]
        self.assertEqual(json.loads(self.invoke("08")), expected)
        self.assertEqual(json.loads(self.invoke("18")), expected)
        self.assertEqual(json.loads(self.invoke("01")), [])
        self.assertNotIn("123456", (self.tmp / "sources-08.json").read_text())
        self.src.write_text("def save():\n    return 654321\n")
        self.assertEqual(json.loads(self.invoke("18")), [])
        self.invoke("08", *row)
        self.src.unlink()
        self.assertEqual(json.loads(self.invoke("18")), [])

    def test_unsafe(self):
        self.invoke("V04", ok=False)
        self.assertEqual(json.loads(self.invoke("08")), [])
        (self.tmp / "other.py").write_text("outside")
        (self.root / "link.py").symlink_to(self.tmp / "other.py")
        for path in (".env.dev", "secrets.json", "credentials.yml", "client.key"):
            (self.root / path).write_text("private")
            self.invoke("08", "--add", "x", path, "1", ok=False)
        for path in ("link.py", "../other.py", str(self.src)):
            self.invoke("08", "--add", "x", path, "1", ok=False)
        for label, line in (("def save():", "1"), ("sk-" + "x" * 30, "1"), ("save", "0"), ("save", "3")):
            self.invoke("08", "--add", label, "api.py", line, ok=False)
        self.assertFalse((self.tmp / "sources-08.json").exists())


if __name__ == "__main__":
    unittest.main()
