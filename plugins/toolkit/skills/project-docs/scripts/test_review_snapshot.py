"""같은 실행의 독립 검토 근거만 다시 쓰는지 검사한다."""
import contextlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

import board_refs
import docs_state as ds
import review_snapshot as snap


class SnapshotTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.out = self.root / "docs"
        self.project = self.out / "project"
        self.project.mkdir(parents=True)
        self.src = self.root / "src"
        self.src.mkdir()
        for file in ("main", "helper", "extra"):
            (self.src / file).write_text("a")
        self.git("init", "-q")
        self.git("add", "src")
        self.git("commit", "-qm", "base")
        self.git("tag", "v1")
        self.board = self.project / "03.dc.html"
        self.board.write_text('<span data-unowned="02" data-ref="FN-001">취소</span>')
        (self.project / "02.dc.html").write_text('<h1 id="FN-001">취소</h1>')
        docs = {k: {"page": "d" + k, "status": "자체 승인", "boards": [{"file": k + ".dc.html", "title": k}]}
                for k in ("02", "03")}
        docs["03"]["sources"] = ["src/m*", "src/e*"]
        self.state = {"docs": docs, "run": {"id": "one"}}
        ds.save(self.out, self.state)
        self.entry = {"source": "src/main:1", "inputs": ["src/helper", "git:v1"],
                      "checked": "취소 처리", "result": "일치"}
        self.proof = self.root / "review.json"
        self.proof.write_text(json.dumps({self.board.name: self.entry}, ensure_ascii=False))

    def git(self, *args):
        subprocess.run(["git", "-C", self.root, "-c", "user.name=t", "-c", "user.email=t@example.com",
                        *args], check=True, capture_output=True)

    def command(self, mode, ok=True):
        log = io.StringIO()
        with contextlib.redirect_stdout(log):
            rc = snap.main([mode, "--root", str(self.root), "--out", str(self.out), "--doc", "03",
                            "--evidence", str(self.proof), "--snapshot", str(self.root / "snapshot.json")])
        self.assertEqual(rc, 0 if ok else 1, log.getvalue())
        if not ok:
            self.assertIn("REVIEW FULL", log.getvalue())

    def test_exact_link_only(self):
        self.command("save")
        self.command("check")
        self.assertIn("data-unowned", self.board.read_text())
        board_refs.run(self.out, "03")
        self.command("check")
        self.board.write_text(self.board.read_text().replace("취소", "승인"))
        self.command("check", False)

    def test_drift(self):
        self.command("save")
        for path in [self.src / "main", self.src / "helper", self.src / "extra",
                     self.project / "02.dc.html", self.proof]:
            content = path.read_text()
            path.write_text(content.replace("취소", "등록") if path == self.proof else "b")
            self.command("check", False)
            path.write_text(content)
        (self.src / "more").write_text("new")
        self.command("check", False)
        (self.src / "more").unlink()
        self.command("check")
        (self.src / "extra").unlink()
        self.command("check", False)
        (self.src / "extra").write_text("a")
        self.state["run"]["id"] = "next"
        ds.save(self.out, self.state)
        self.command("check", False)

    def test_head_and_tag(self):
        self.command("save")
        self.git("commit", "--allow-empty", "-qm", "new")
        self.command("check", False)
        self.git("tag", "-f", "v1")
        self.git("checkout", "-q", "HEAD~")
        self.command("check", False)

    def test_unlisted_and_incomplete(self):
        self.command("check", False)
        entry = self.entry.copy()
        entry.pop("inputs")
        self.proof.write_text(json.dumps({self.board.name: entry}))
        self.command("save", False)

        for update in ({"inputs": None}, {"inputs": ["기록:QA"]}, {"source": "기록:QA"}, {"result": "불일치"}):
            self.proof.write_text(json.dumps({self.board.name: dict(self.entry, **update)}))
            self.command("save", False)
        self.proof.write_text("{}")
        self.command("save", False)


if __name__ == "__main__":
    unittest.main()
