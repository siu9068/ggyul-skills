"""MD 문서 44종의 서식과 배정별 근거 범위를 검사한다."""
import re
import unittest

import check_coverage
import docs_state as ds
import md_data
import md_prompt


class MarkdownPromptTest(unittest.TestCase):
    def test_all_templates(self):
        folder = md_data.TEMPLATES / "documents"
        self.assertEqual({p.stem for p in folder.glob("*.md")}, {ds.page_id(k) for k in ds.ORDER})
        kinds = set()
        for key in ds.ORDER:
            with self.subTest(key=key):
                source = (folder / (ds.page_id(key) + ".md")).read_text()
                # 빈 서식의 표마다 임시 행을 삽입해 실제 생성기의 입력 문법과 대조한다.
                filled = re.sub(r"^\|(?:---\|)+$", lambda m: m[0] + "\n|" + "값|" * m[0].count("---"),
                                source, flags=re.M)
                if key == "08":
                    filled = filled.replace("|값|값|값|값|값|", "|API-001|GET|/items|목록|회원|", 1)
                boards = md_data.parse(key, filled)
                for board in boards:
                    for part, table in board.parts:
                        if part == "table":
                            self.assertFalse(set(table.head) & ds.REF_LABELS)
                            if table.kind:
                                kinds.add(table.kind)
                if key in check_coverage.COLUMNS:
                    expected = set(check_coverage.COLUMNS[key][1:])
                    self.assertTrue(any(expected <= set(h) for b in boards for h, _, _ in b.rows))
                for role in ("write", "review"):
                    prompt = md_prompt.render(role, key)
                    self.assertIn(source.strip(), prompt)
                    self.assertNotIn(".dc.html", prompt)
                    if role == "review":
                        self.assertIn("- 대조:", prompt)
                        self.assertIn("- 보류:", prompt)
                    if key.startswith("V"):
                        self.assertIn("소스 코드와 Git 직접 조회 금지", prompt)
                        self.assertNotIn("src/", prompt)
                        self.assertNotIn("git:", prompt)
                        self.assertNotIn("source_index", prompt)
                        for ref in next(row[3] for row in ds.DOCS if row[0] == key):
                            self.assertIn(ds.page_id(ref) + ".md", prompt)
        self.assertEqual(kinds, md_data.KINDS)

    def test_local_rules(self):
        api = md_prompt.render("write", "08")
        self.assertIn("API-NNN", api)
        self.assertIn("ERR-NNN", api)
        self.assertNotIn("IQ-DEV-NNN", api)
        self.assertIn("```json", api)
        self.assertIn("V02", md_prompt.render("review", "V04"))
        self.assertIn("실제 수행", md_prompt.render("write", "V09"))
        with self.assertRaises(ValueError):
            md_prompt.render("write", "../00")

    def test_execution_templates_match_plans(self):
        for key, report, fields in (("V06", "V07", ["점검 ID", "기대값"]),
                                    ("V08", "V09", ["TC ID", "기대 결과"]),
                                    ("V10", "V11", ["시나리오 ID", "단계", "기대 결과"])):
            prompt = md_prompt.render("write", key)
            headings = [md_data.cells(s) for s in prompt.splitlines() if s.startswith("|")]
            self.assertTrue(any(h[0] == fields[0] and set(fields) <= set(h) for h in headings))
            match = next(h for h in headings if set(fields) <= set(h))
            row = ["값"] * len(match)
            row[0] = {"V06": "IQ", "V08": "OQ", "V10": "PQ"}[key] + "-001"
            plan = md_data.Board("plan", "시험", rows=[(match, row, "")])
            head = md_data.execution_rows(report, [plan]).splitlines()[0]
            self.assertIn(head, md_prompt.render("write", report))


if __name__ == "__main__":
    unittest.main()
