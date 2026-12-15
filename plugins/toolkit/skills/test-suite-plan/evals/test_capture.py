"""Run the actual capture and report commands on a disposable project."""
import json, subprocess, sys, tempfile
from pathlib import Path

scripts = Path(__file__).resolve().parents[1] / "scripts"
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    folder = root / "docs/tests/unit-smoke"
    folder.mkdir(parents=True)
    session = folder / "run.json"
    session.write_text(json.dumps(dict(version=2, levels=["unit", "smoke"], lang="ko",
                                       project={"name": "sample", "stacks": [{"id": "app", "path": "."}]})))
    def run(level, script, code=0):
        args = [sys.executable, "-B", str(scripts / "capture.py"), "--plan", str(session),
                "--stack", "app", "--level", level, "--", sys.executable, "-c", script]
        result = subprocess.run(args, cwd=root, capture_output=True, text=True)
        assert result.returncode == code, result
    run("api", "open('unexpected', 'w')", 2)
    assert not (root / "unexpected").exists()
    run("unit", "print('test test_unit ... ok')")
    run("smoke", "print('test test_start ... FAILED'); exit(1)", 1)
    report = [sys.executable, "-B", str(scripts / "suite.py"), "report", "--plan", str(session)]
    subprocess.run(report, cwd=root, check=True)
    page = (folder / "report.html").read_text()
    assert "test_start" in page and "test_unit" in page
    run("smoke", "print('test test_start ... ok')")
    rows = json.loads(session.read_text())["runs"]
    assert len(rows) == 2 and all(r["exit"] == 0 and (root / r["log"]).exists() for r in rows)
    subprocess.run(report, cwd=root, check=True)
    assert "실패한 케이스" not in (folder / "report.html").read_text()
print("ok")
