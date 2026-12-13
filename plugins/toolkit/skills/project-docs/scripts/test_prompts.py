"""역할별로 필요한 원문과 정확성 기준이 남는지 검사한다."""
import unittest
from pathlib import Path

import docs_state as ds
import prompt


class PromptTest(unittest.TestCase):
    def test_rules(self):
        docs = (Path(__file__).resolve().parents[1] / "references/docs.md").read_text()
        for key in ds.KEYS:
            spec = docs.split(f"## {key}\n", 1)[1].split("\n## ", 1)[0].strip()
            for mode in ("1차", "갱신", "2차"):
                for role in ("write", "review"):
                    body = prompt.render(role, key, mode)
                    self.assertIn("재위임하지 않는다", body)
                    self.assertIn(spec, body)
                    self.assertIn("실제 입력 비교", body)
                    self.assertEqual("### 다이어그램 규칙" in body, key in
                                     "00 01 06 07 15 16 17 18 19 20 23 24".split())
                    if role == "review":
                        self.assertIn("원기록", body)
                        self.assertIn("불일치", body)
                        self.assertIn("모든 보드", body)
                        self.assertIn("시험 계획", body)

    def test_short_reviews(self):
        for mode in ("링크", "재검토"):
            text = prompt.render("review", "V08", mode)
            self.assertIn("재위임하지 않는다", text)
            self.assertIn("검토", text)
            self.assertLess(len(text), len(prompt.render("review", "V08", "2차")) // 3)
        self.assertIn("REVIEW LINKS", prompt.render("review", "V08", "링크"))
        self.assertIn("영향", prompt.render("review", "V08", "재검토"))
        with self.assertRaises(ValueError):
            prompt.render("write", "V08", "링크")

    def test_selective(self):
        api = prompt.render("write", "08", "1차")
        self.assertIn("API-NNN", api)
        self.assertNotIn("IQ-DEV-NNN", api)
        self.assertNotIn("버전 시작", api)
        self.assertNotIn("버전 시작", prompt.render("write", "08", "갱신"))
        self.assertIn("바뀐 파일과 상관없이", prompt.render("write", "10", "갱신"))
        self.assertIn("작성 결과 절을 생략", prompt.render("write", "08", "갱신"))
        self.assertNotIn("git -C", api)
        self.assertIn("git -C", prompt.render("write", "08", "갱신"))
        self.assertIn("data-doc-base", prompt.render("write", "00", "1차"))
        self.assertIn("DR-NNN", prompt.render("write", "V05-DR", "1차"))
        self.assertIn("REV-연도", prompt.render("write", "V15-REV", "1차"))
        self.assertIn("### 다이어그램 규칙", prompt.render("review", "08", "갱신", diagram=True))
        self.assertIn("unchanged", prompt.render("review", "02", "갱신"))
        self.assertIn("data-unowned", prompt.render("review", "02", "2차"))


if __name__ == "__main__":
    unittest.main()
