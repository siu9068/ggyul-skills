"""디자인 원본과 화면 목록, 검토 근거가 함께 유지되는지 확인한다."""
from pathlib import Path
import tempfile
import unittest

import design_boards
import design_capture
import md_data
import md_review
from test_design_capture import png


class BoardTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.out = self.root / "out"
        self.path = self.root / "list.png"
        self.path.write_bytes(png())
        self.row = design_capture.capture_row(self.root, "SCR-001", "기본", "회원", "실행 화면", "list.png")
        self.story = md_data.parse("04", """# 04 스토리보드
## 목록
| 화면 ID | 화면 이름 |
|---|---|
| SCR-001 | 목록 |
| SCR-002 | 이동 |
## SCR-002
### 와이어프레임 [screen]
| 화면 ID | 영역 | 유형 | 레이블 | 값 |
|---|---|---|---|---|
| SCR-002 | 이동 | 본문 | 별도 화면 없음 | |
""")
        self.source = """# 05 UI 디자인 시안
## SCR-001 목록
### 시안 원본
| 화면 ID | 상태 | 역할 | 화면 크기 | 원본 유형 | 이미지 | SHA256 |
|---|---|---|---|---|---|---|
| """ + " | ".join(self.row) + " |\n"

    def check(self, source):
        return design_boards.check({"04": self.story, "05": md_data.parse("05", source)}, self.root)

    def test_only_visible_screens(self):
        _, redirects, images = self.check(self.source)
        self.assertEqual(redirects, {"SCR-002"})
        self.assertEqual(set(images), {"SCR-001"})
        for source in [self.source.replace("기본", "오류"), self.source.replace("SCR-001", "SCR-002"),
                       self.source.replace("2x1", "8x9"), self.source.replace("## SCR-001", "## SCR-003"),
                       self.source + self.source[self.source.index("## "):]]:
            with self.subTest(source=source), self.assertRaises(ValueError):
                self.check(source)
        self.path.unlink()
        with self.assertRaisesRegex(ValueError, "원본 없음"):
            self.check(self.source)

    def test_review_bound_to_png(self):
        path = md_review.source(self.out, "05")
        path.parent.mkdir(parents=True)
        path.write_text(self.source)
        proof = self.out / "proof.md"
        form = md_review.form(self.root, self.out, "05")
        proof.write_text(form.replace("- 대조:", "- 대조: 목록 화면 대조").replace(
            "- 판정:", "- 판정: 일치").replace("- 근거:", "- 근거: 기록:화면"))
        with self.assertRaisesRegex(ValueError, "원본 PNG"):
            md_review.approve(self.root, self.out, "05", proof)
        proof.write_text(proof.read_text().replace("기록:화면", "list.png:SCR-001"))
        md_review.approve(self.root, self.out, "05", proof)
        md_review.check(self.root, self.out, "05")
        self.path.write_bytes(png(b"\0" * 7))
        with self.assertRaisesRegex(ValueError, "원본 PNG"):
            md_review.check(self.root, self.out, "05")


if __name__ == "__main__":
    unittest.main()
