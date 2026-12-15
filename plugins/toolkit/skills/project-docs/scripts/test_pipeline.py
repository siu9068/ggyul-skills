"""Markdown 원본, 검토 차단, 발행과 동결의 회귀 검사."""
import contextlib
import io
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import design_capture
import docs_state as ds
import md_data
import md_review
import pipeline
from test_design_capture import png
from test_planning import PLAN


FUNCTION = """# 02 기능 정의서

## 조회

### 기능 목록

| 기능 ID | 기능명 | 기능 설명 |
|---|---|---|
| FN-001 | 주문 조회 | 주문 내역 <조회> |

### 인수 조건

| AC ID | 조건 | 기대 결과 |
|---|---|---|
| FN-001-AC01 | 주문 없음 | 빈 목록 |
"""


class PipelineTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.out = self.root / "docs/project-docs"
        self.args = ["--root", str(self.root)]
        (self.root / "orders.py").write_text("items = []")
        for args in (["init", "-q"], ["add", "orders.py"],
                     ["-c", "user.email=t@example.org", "-c", "user.name=t", "commit", "-qm", "init"]):
            subprocess.run(["git", *args], cwd=self.root, check=True)
        self.assertEqual(ds.main(self.args + ["init", "--scope", "dev"]), 0)
        self.doc = md_review.source(self.out, "02")
        self.doc.parent.mkdir(parents=True)
        self.doc.write_text(FUNCTION)
        self.survey = self.out / "md/inventory.md"
        self.survey.write_text("## 02\n- 주문 조회\n")
        self.html = self.out / "html/d02-기능-정의서.html"

    def call(self, *args, ok=True):
        log = io.StringIO()
        with contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
            rc = pipeline.main(self.args + list(args))
        self.assertEqual(rc == 0, ok, log.getvalue())
        return log.getvalue()

    def approve(self):
        proof = self.root.parent / (self.root.name + "-review.md")
        self.addCleanup(proof.unlink, missing_ok=True)
        self.call("form", "02", str(proof))
        proof.write_text(proof.read_text().replace("- 근거:", "- 근거: orders.py:1").replace(
            "- 대조:", "- 대조: 주문이 없는 경우").replace("- 판정:", "- 판정: 일치"))
        self.call("approve", "02", str(proof))
        proof.unlink()

    def test_invalid_markdown(self):
        for text in (FUNCTION.replace("빈 목록", "빈 | 목록"), FUNCTION.replace("조회", "조회한다. 반환한다."),
                     FUNCTION.replace("### 기능 목록", "### 다른 절"), FUNCTION.replace("FN-001-AC01", "FN-002-AC01"),
                     FUNCTION + "\n```json\n[NaN]\n```\n", FUNCTION.replace("기능명", "이름")):
            self.doc.write_text(text)
            self.call("check", "02", ok=False)
        self.doc.write_text(FUNCTION)
        self.survey.write_text("## 02\n- 주문 취소\n")
        self.assertIn("문서누락", self.call("check", "02", ok=False))
        self.survey.unlink()
        self.assertIn("조사 목록", self.call("check", "02", ok=False))
        self.assertFalse(self.html.exists())
        self.assertEqual(md_data.cells(r"| a\|b | c |"), ["a|b", "c"])

    def test_check_rendered_rules_before_review(self):
        self.doc.write_text(FUNCTION.replace("빈 목록", "확인 필요") +
                            "\n## 추가\n| 요청자 | 설명 |\n|---|---|\n| src/orders.py | 경로 |\n")
        log = self.call("check", "02", ok=False)
        for rule in ("공식문서", "가독성", "코드위치"):
            self.assertIn(rule, log)
        self.assertIn("d02-02", log)
        proof = self.out / "proof.md"
        self.call("form", "02", str(proof), ok=False)
        self.assertFalse(proof.exists())
        self.assertFalse(self.html.exists())

    def test_check_env_value_hidden_even_in_diagnostics(self):
        secret = "private&fixture"
        (self.root / ".env").write_text(f"VALUE={secret}\n")
        for text in (f"`{secret}`", f"확인 필요 {secret}", f"{secret}입니다. 노출됩니다."):
            self.doc.write_text(FUNCTION.replace("빈 목록", text))
            log = self.call("check", "02", ok=False)
            self.assertIn("시크릿", log)
            self.assertNotIn(secret, log)
        raw = "<p>확인 필요 private&amp;fixture</p>"
        sc = ds.Scan()
        sc.feed(raw)
        errors = str(ds.board_problems("02", "d02", sc, raw, {secret}))
        self.assertIn("시크릿", errors)
        self.assertNotIn(secret, errors)

    def test_check_diagram_before_review(self):
        doc = md_review.source(self.out, "01")
        rows = [f"| 시작 | 단계{i} | 조건{i} |" for i in range(12)]
        doc.write_text(PLAN.replace("| 로그인 | 주문 목록 | 성공 |", "\n".join(rows)))
        self.assertIn("12개", self.call("check", "01", ok=False))
        doc.write_text(PLAN.replace("| 로그인 | 주문 목록 | 성공 |", "\n".join(rows[:-1])))
        self.call("check", "01")

    def test_check_ui_literals_and_author_notes(self):
        doc = md_review.source(self.out, "04")
        self.survey.write_text("## 04\n- 주문\n")
        story = """# 04 스토리보드
## 주문
### 화면 목록
| 화면 ID | 화면 이름 | 업무 흐름 ID | 메뉴 노드 ID | 기능 ID | 시안 |
|---|---|---|---|---|---|
| SCR-001 | 주문 | | | FN-001 | |
### 와이어프레임 [screen]
| 화면 ID | 영역 | 유형 | 레이블 | 값 |
|---|---|---|---|---|
| SCR-001 | 상태 | 필터 | 요청자 | 확인 필요 |
### 화면 설명
| 번호 | 영역 | 설명 | 보이는 역할 | 이동 대상 | 기능 ID |
|---|---|---|---|---|---|
| 1 | 상태 | 상태 선택 | 회원 | | FN-001 |
### 기능 상세
- 해당 없음
### 입력 항목
- 해당 없음
"""
        doc.write_text(story)
        self.call("check", "04")
        doc.write_text(story.replace("상태 선택", "확인 필요"))
        self.assertIn("공식문서", self.call("check", "04", ok=False))
        doc.write_text(story.replace("확인 필요", "src/orders.py"))
        self.assertIn("코드위치", self.call("check", "04", ok=False))

    def test_check_during_repairs(self):
        self.assertEqual(ds.main(self.args + ["begin"]), 0)
        self.assertEqual(ds.main(self.args + ["record", "--doc", "02", "--status", "수정 중", "--note", "조회"]), 0)
        self.call("check", "02")

    def test_check_reads_and_validates_each_png_once(self):
        md_review.source(self.out, "04").write_text(
            "# 04 스토리보드\n## 주문\n| 화면 ID | 화면 이름 |\n|---|---|\n| SCR-001 | 주문 |\n")
        image = self.root / "orders.png"
        image.write_bytes(png())
        row = design_capture.capture_row(self.root, "SCR-001", "기본", "회원", "실행 화면", image.name)
        template = (md_data.TEMPLATES / "documents/d05.md").read_text()
        doc = template.replace("## 화면별 시안", "## SCR-001 주문").replace(
            "|---|---|---|---|---|---|---|", "|---|---|---|---|---|---|---|\n| " + " | ".join(row) + " |")
        sep = "|---|---|---|---|---|\n\n"
        md_review.source(self.out, "05").write_text(doc.replace(sep, sep.rstrip() + "\n| 값 | 값 | 값 | 값 | 값 |\n\n"))
        with patch.object(design_capture, "_capture", wraps=design_capture._capture) as capture:
            self.call("check", "05")
            self.assertEqual(capture.call_count, 1)
        image.write_bytes(png(b"\0" * 7))
        self.assertIn("SHA256", self.call("check", "05", ok=False))

    @patch("pipeline.shutil.which", return_value="ego-browser")
    @patch("measure_heights.main", return_value=1)
    def test_check_layout_is_isolated(self, measure, which):
        state = (self.out / "docs-state.json").read_bytes()
        self.call("check", "02")
        measure.assert_not_called()
        self.call("check", "02", "--layout", ok=False)
        args = measure.call_args.args[0]
        self.assertIn("d02-01.dc.html", args)
        self.assertFalse(Path(args[args.index("--out")+1]).exists())
        self.assertEqual((self.out / "docs-state.json").read_bytes(), state)
        self.assertFalse(self.html.exists())

    def test_build_rejects_git_drift(self):
        self.approve()
        for command in (["tag", "v1"], ["commit", "--allow-empty", "-qm", "next"]):
            def move_ref(*args):
                subprocess.run(["git", "-c", "user.email=t@example.org", "-c", "user.name=t", *command],
                               cwd=self.root, check=True)
            with self.subTest(command=command), patch("pipeline.measure", side_effect=move_ref):
                self.assertIn("빌드 도중", self.call("build", ok=False))
                self.assertFalse(self.html.exists())

    @patch("pipeline.shutil.which", return_value="ego-browser")
    @patch("measure_heights.main", return_value=0)
    def test_publish_and_drift(self, measure, which):
        self.call("build", ok=False)
        self.approve()
        self.call("build", "--complete", ok=False)
        self.call("build")
        self.assertIn("&lt;조회&gt;", self.html.read_text())
        self.assertIn('id="FN-001-AC01"', self.html.read_text())
        previous = self.html.read_bytes()
        measure.reset_mock()
        self.call("build")
        measure.assert_not_called()
        self.assertEqual(self.html.read_bytes(), previous)
        self.assertEqual(self.doc.read_text(), FUNCTION)
        self.doc.write_text(FUNCTION.replace("빈 목록", "목록 없음"))
        self.call("build", ok=False)
        self.approve()
        self.assertNotEqual(ds.main(self.args + ["checkpoint"]), 0)
        measure.return_value = 1
        self.call("build", ok=False)
        self.assertEqual(previous, self.html.read_bytes())
        measure.return_value = 0
        self.call("build")
        self.assertNotEqual(previous, self.html.read_bytes())
        self.assertEqual(ds.main(self.args + ["checkpoint"]), 0)
        saved = self.out / "versions/v1"
        self.assertTrue((saved / "md/dev/d02.md").is_file())
        self.call("--out", str(saved), "build", ok=False)
        (self.root / "orders.py").write_text("items = [1]")
        self.call("build", ok=False)

    def test_rollback_on_conflict(self):
        stage = self.out / "test-stage"
        for folder in (self.out / "html", stage / "project", stage / "html"):
            folder.mkdir(parents=True)
        self.html.write_text("이전 문서")
        (stage / "html" / self.html.name).write_text("교체")
        (self.out / "INDEX.md").mkdir()
        with self.assertRaises(ValueError):
            pipeline.publish(stage, self.out, ds.load(self.out))
        self.assertEqual(self.html.read_text(), "이전 문서")

    def test_no_fabricated_approval(self):
        template = (md_data.TEMPLATES / "documents/v14.md").read_text()
        doc = template.replace(
            "|---|---|---|---|---|", "|---|---|---|---|---|\n| Shop | v1 | 42 | 조회 | SHOP-V13 |")
        md_data.check_template("V14", md_data.parse("V14", doc))
        with self.assertRaisesRegex(ValueError, "승인"):
            md_data.check_template("V14", md_data.parse("V14", doc.replace("승인 결론 | |", "승인 결론 | 승인 |")))

    def test_interrupt_rolls_back_state(self):
        stage = self.out / "test-stage"
        for folder in (stage / "project", stage / "html"):
            folder.mkdir(parents=True)
        (stage / "INDEX.md").write_text("새 인덱스")
        path = self.out / "docs-state.json"
        previous = path.read_bytes()
        (stage / path.name).write_text("새 상태")
        replace = Path.replace

        def interrupt(src, dest):
            replace(src, dest)
            if src == stage / path.name:
                raise KeyboardInterrupt

        with patch.object(Path, "replace", interrupt), self.assertRaises(KeyboardInterrupt):
            pipeline.publish(stage, self.out, ds.load(self.out))
        self.assertFalse((self.out / "INDEX.md").exists())
        self.assertEqual(path.read_bytes(), previous)

    def test_old_output_preserved(self):
        self.assertEqual(ds.main(self.args + ["record", "--doc", "02", "--boards",
            '[{"file":"old.dc.html"}]', "--status", "기존"]), 0)
        self.assertIn("이전 보드 원본", self.call("build", ok=False))
        self.assertEqual(self.doc.read_text(), FUNCTION)


if __name__ == "__main__":
    unittest.main()
