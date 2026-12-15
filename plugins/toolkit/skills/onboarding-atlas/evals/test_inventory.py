"""Environment discovery and exact names in manually cited evidence."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import inventory
from markdown_data import record


class Inventory(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        self.data = {key: {} for key in ("api", "screens", "runbook", "data", "coverage", "states", "process", "roles", "quiz")}

    def check_env(self, *names):
        self.data["runbook"]["env"] = [{"name": name, "evidence": [ref]} for name, ref in names]
        inventory.check(self.data, self.repo)

    def test_dynamic_command_alongside_discovered_command(self):
        (self.repo / "pyproject.toml").write_text('[project.scripts]\nledger = "cli:app"\n')
        (self.repo / "cli.py").write_text(
            'app = typer.Typer()\n@app.command()\ndef report(): pass\n'
            'DOCTOR = "doctor"  # bogus\n@app.command(name=DOCTOR)\ndef check(): pass\n')
        known = {"id": "report", "path": "ledger report", "evidence": ["cli.py:2"]}
        dynamic = {"id": "check", "path": "ledger doctor", "evidence": ["cli.py:4-5"]}
        self.data["screens"]["items"] = [known, dynamic]
        with self.assertRaisesRegex(ValueError, "unknown declaration"):
            inventory.check(self.data, self.repo)
        with self.assertRaisesRegex(ValueError, "reason"):
            record("screens.items", dict(id="check", label="check", manual="true", evidence="cli.py:4-5"))
        dynamic.update(record("screens.items", dict(id="check", label="check", path="ledger doctor",
                              manual="Command name comes from DOCTOR", evidence="cli.py:4-5")))
        inventory.check(self.data, self.repo)
        for name in ("ledger doct", "ledger bogus"):
            dynamic["path"] = name
            with self.assertRaisesRegex(ValueError, "missing name"):
                inventory.check(self.data, self.repo)
        dynamic["path"] = "ledger doctor"
        known.update(manual="manual claim", evidence=["cli.py:4-5"])
        with self.assertRaisesRegex(ValueError, "needs declaration evidence"):
            inventory.check(self.data, self.repo)
        self.data["screens"]["items"] = [dynamic]
        with self.assertRaisesRegex(ValueError, "missing from code survey"):
            inventory.check(self.data, self.repo)

    def test_mixed_endpoints_tables_and_columns(self):
        (self.repo / "main.ts").write_text("@Controller() class Live {\n@Get('health') health() {}\n}\n")
        (self.repo / "db.py").write_text('"""\ncreate table jobs (id integer);\n"""')
        (self.repo / "legacy.py").write_text('@app.get("/history")\ndef history(): pass\n')
        (self.repo / "legacy.sql").write_text("CREATE TABLE logs (message TEXT);\n")
        route = record("api.items", dict(method="GET", path="/history", desc="activity",
                       manual="FastAPI decorator", evidence="legacy.py:1"))
        self.data["api"]["items"] = [{"method": "GET", "path": "/health", "evidence": ["main.ts:2"]}, route]
        table = record("data.clusters.tables", dict(name="logs", label="logs", desc="events",
                       manual="SQL migration", evidence="legacy.sql:1"))
        table["columns"] = [{"name": "message"}]
        self.data["data"]["clusters"] = [{"tables": [
            {"name": "jobs", "evidence": ["db.py:2"], "columns": [{"name": "id", "type": "integer"}]}, table]}]
        inventory.check(self.data, self.repo)
        route["method"] = "DELETE"
        with self.assertRaisesRegex(ValueError, "missing method"):
            inventory.check(self.data, self.repo)
        route["method"] = "GET"
        route["path"] = "/history_v2"
        with self.assertRaisesRegex(ValueError, "missing name"):
            inventory.check(self.data, self.repo)
        route["path"] = "/history"
        table["columns"][0]["name"] = "message_id"
        with self.assertRaisesRegex(ValueError, "missing name"):
            inventory.check(self.data, self.repo)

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
