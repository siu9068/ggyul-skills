"""수정 상한, 하위 대기, 같은 내용의 재검토 전파."""
import contextlib
import io
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest

import board_refs
import review_snapshot
import docs_state as ds


class ReviewRun(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.out = self.root / "docs/project-docs"
        subprocess.run(["git", "init", "-q", tmp.name], check=True)
        (self.root / "src.py").write_text("a")
        (self.root / "extra.py").write_text("a")
        self.cli("init", "--scope", "all")
        for key in ("V04", "V08", "V09", "15"):
            name = f"{key}.dc.html"
            (self.out / "project" / name).write_text("<h1>예약</h1>")
            self.approve(key, "--boards", json.dumps([{"file": name, "title": key}]))

    def cli(self, *args, ok=True):
        log = io.StringIO()
        with contextlib.redirect_stdout(log):
            rc = ds.main(["--root", str(self.root), *args])
        self.assertEqual(rc == 0, ok, log.getvalue())
        return log.getvalue()

    def approve(self, key, *args, checked="예약 확인", result="일치", ok=True):
        row = {"source": "src.py", "checked": checked, "inputs": ["extra.py"], "result": result}
        self.cli("record", "--doc", key, "--status", "자체 승인", "--reviewed",
                 "--evidence", json.dumps({f"{key}.dc.html": row}), *args, ok=ok)

    def plan(self, *args):
        return json.loads(self.cli("plan", "--existing", *args).rsplit("PLAN ", 1)[0])

    def test_stop_and_resume(self):
        self.cli("begin")
        fix = ("record", "--doc", "V04", "--status", "수정 중", "--note", "시험 조건 누락")
        self.cli(*fix)
        self.cli("record", "--doc", "V04", "--status", "검토 중")
        self.cli("begin")
        self.cli(*fix)
        self.cli(*fix, ok=False)
        state = ds.load(self.out)
        self.assertEqual(state["docs"]["V04"]["status"], "검토 실패")
        self.assertIn("시험 조건", state["docs"]["V04"]["note"])
        for args in ([], ["--only", "V08"], ["--all"]):
            plan = self.plan(*args)
            self.assertTrue({"V04", "V08", "V09"} <= set(plan["blocked"]))
            for phase in ("pass1", "pass2"):
                self.assertFalse(set(plan["blocked"]).intersection(k for _, keys in plan[phase] for k in keys))
        self.approve("V04", ok=False)
        self.cli("record", "--doc", "V08", "--status", "검토 중", ok=False)
        self.approve("15")
        self.cli("verify", ok=False)
        self.cli("begin", "--new")
        self.assertIn("V04", self.plan()["why"])
        self.assertFalse(self.plan()["blocked"])

    def test_closed_without_retries(self):
        self.cli("begin")
        self.cli("record", "--doc", "V04", "--status", "검토 실패", "--note", "원본 누락")
        self.cli("record", "--doc", "V04", "--status", "수정 중", "--note", "재시도", ok=False)
        self.assertEqual(ds.load(self.out)["docs"]["V04"]["note"], "원본 누락")

    def test_reserve_before_resubmission(self):
        self.cli("begin")
        args = ("record", "--doc", "V04", "--status", "검토 중", "--boards",
                json.dumps([{"file": "V04.dc.html", "title": "V04"}]))
        self.cli(*args)
        self.cli(*args, ok=False)
        for _ in range(2):
            self.cli("record", "--doc", "V04", "--status", "수정 중", "--note", "조건 누락")
            self.cli(*args)
            self.cli(*args, ok=False)
        self.approve("V04")

    def test_resume_and_guard(self):
        self.cli("begin")
        board = self.out / "project/V08.dc.html"
        board.write_text('<span data-unowned="V04" data-ref="page">기능 명세</span>')
        self.cli("record", "--doc", "V08", "--status", "검토 중",
                 "--boards", json.dumps([{"file": board.name, "title": "V08"}]))
        plan = self.plan()
        self.assertNotIn("V08", plan["why"])
        self.assertIn("V08", plan["resume"])
        self.assertTrue(board_refs.run(self.out, "V08")["changed"])
        self.approve("V08", "--boards", "current")
        for turn in (1, 2):
            self.cli("record", "--doc", "V08", "--status", "수정 중", "--note", "누락")
            board.write_text(str(turn))
            self.approve("V08", "--boards", "current")
        board.write_text("third edit")
        self.approve("V08", "--boards", "current", ok=False)
        self.approve("V08", ok=False)
        self.cli("verify", ok=False)

    def test_link_review_pipeline(self):
        subprocess.run(["git", "-C", self.root, "-c", "user.name=t", "-c", "user.email=t@example.com",
                        "commit", "--allow-empty", "-qm", "start"], check=True)
        self.cli("begin")
        board = self.out / "project/V08.dc.html"
        board.write_text('<span data-unowned="V04" data-ref="page">기능 명세</span>')
        self.cli("record", "--doc", "V08", "--status", "검토 중", "--boards", "current")
        self.cli("check", "--doc", "V08")
        self.cli("record", "--doc", "V08", "--status", "자체 승인")
        proof = self.root / "proof.json"
        proof.write_text(json.dumps({board.name: {"source": "src.py", "inputs": ["extra.py"],
                                                  "checked": "시험 조건", "result": "일치"}}))
        options = ["--root", str(self.root), "--out", str(self.out), "--doc", "V08",
                   "--evidence", str(proof), "--snapshot", str(self.root / "snapshot.json")]
        self.assertEqual(review_snapshot.main(["save", *options]), 0)
        self.assertTrue(board_refs.run(self.out, "V08")["changed"])
        self.assertEqual(review_snapshot.main(["check", *options]), 0)
        self.cli("record", "--doc", "V08", "--status", "자체 승인", "--reviewed",
                 "--evidence-file", str(proof), "--boards", "current")
        self.approve("V09")
        self.cli("verify")
        self.assertFalse(self.plan()["pass2"])
        (self.root / "extra.py").write_text("new rules")
        self.assertEqual(review_snapshot.main(["check", *options]), 1)
        self.cli("verify", ok=False)

    def test_compact_plan(self):
        path = self.root / "paths.json"
        plan = self.plan("--files-out", str(path))
        self.assertNotIn("changed_files", plan)
        self.assertEqual(len(json.loads(path.read_text())), plan["changed_count"])

    def test_stable_review(self):
        self.approve("V04", "--boards", "current")
        self.assertFalse(self.plan()["pass2"])
        self.approve("V04", "--same-facts", checked="예약 대조")
        self.assertFalse(self.plan()["pass2"])
        self.approve("V04", "--same-facts", result="미확인 명시")
        self.assertTrue(self.plan()["pass2"])

    def test_input_changed(self):
        (self.root / "extra.py").write_text("b")
        self.assertTrue(self.plan()["pass2"])
        self.cli("verify", ok=False)

    def test_new_text_reopens(self):
        (self.out / "project/V04.dc.html").write_text("<h1>예약 변경</h1>")
        self.approve("V04", "--same-facts")
        self.assertIn("V08", [k for _, keys in self.plan()["pass2"] for k in keys])


if __name__ == "__main__":
    unittest.main()
