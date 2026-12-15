"""기대값이 바뀌거나 삭제된 시험의 과거 증적 보존과 집계 분리."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import check_consistency
import docs_state as ds
import md_data
import md_render
import md_review
import pipeline


class ExecutionHistoryTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out = Path(folder.name)
        (self.out / "project").mkdir()

    def test_existing_evidence_cannot_be_removed_edited_or_reused(self):
        for key, ident in (("V07", "IQ-001"), ("V09", "OQ-001"), ("V11", "PQ-001")):
            with self.subTest(key=key):
                template = (md_data.TEMPLATES / "documents" / (key.lower() + ".md")).read_text()
                head = md_data.cells(template.splitlines()[6])
                past = ["당시 " + c if c in ("기대값", "기대 결과") else c for c in head]
                trial = [ident] + (["1"] if key == "V11" else [])
                old = trial + ["A", "A", "통과", "R1", "김", "2026-12-01"]
                source = self.out / "project/old.dc.html"
                source.write_text(md_render.table(head, [old]))
                legacy = {"boards": [{"file": source.name}],
                          "evidence": {source.name: {"digest": ds.board_digest(source.parent, source.name)}}}

                def records(current, archived, previous):
                    rows = [(head, current, "")] + [(past, row, "") for row in archived]
                    return md_data.execution_history(self.out, key, [md_data.Board(key, "실행", rows=rows)], previous)

                published = {"executions": records(old, [], legacy)}
                source.write_text("")
                with self.assertRaisesRegex(ValueError, "이전 수행 기록"):
                    records(old, [], legacy)
                source.write_text(md_render.table(head, [old]))
                for previous in (legacy, published):
                    empty = trial + ["삭제됨"] + [""] * 5
                    with self.assertRaisesRegex(ValueError, "과거 수행"):
                        records(empty, [], previous)
                    with self.assertRaisesRegex(ValueError, "과거 수행"):
                        records(trial + ["B", *old[-5:]], [], previous)
                    with self.assertRaisesRegex(ValueError, "증적"):
                        records(trial + ["B", *old[-5:]], [old], previous)
                    archived = {"executions": records(empty, [old], previous)}
                    with self.assertRaisesRegex(ValueError, "과거 수행"):
                        records(old, [], archived)
                    records(trial + ["B", "B", "통과", "R2", "김", "2026-12-02"], [old], archived)

    def test_history_excluded_from_expectation_and_result_counts(self):
        text = """# V09 운영 적격성 평가 보고
## 시험
### 실행 기록
| TC ID | 기대 결과 | 실제 결과 | 판정 | 증적 | 수행자 | 일자 |
|---|---|---|---|---|---|---|
| OQ-001 | 삭제됨 | | | | | |
| OQ-002 | B | | | | | |
### 과거 수행 기록
| TC ID | 당시 기대 결과 | 실제 결과 | 판정 | 증적 | 수행자 | 일자 |
|---|---|---|---|---|---|---|
| OQ-001 | A | A | 통과 | R1 | 김 | 2026-12-01 |
| OQ-002 | A | A | 통과 | R2 | 김 | 2026-12-01 |
### 결함과 처리
- 해당 없음
### 이탈
- 해당 없음
### 시험 집계
| 항목 | 수 |
|---|---|
| 통과 | 0 |
| 미수행 | 1 |
### 최종 검토
- 해당 없음
"""
        docs = {"V09": md_data.parse("V09", text), "V07": [], "V11": []}
        md_data.validate(docs, {}, "V09")
        totals, = md_render.rollups("V12", docs)
        self.assertEqual([r for r in totals.data if r[0] == "OQ TC"], [["OQ TC", "미수행", "1"]])
        board, = docs["V09"]
        path = self.out / "project" / board.name
        path.write_text("".join(md_render.table(t.head, t.data) for kind, t in board.parts if kind == "table"))
        state = {"docs": {"V09": {"boards": [{"file": board.name}]}}}
        self.assertEqual(check_consistency.problems(self.out, state), [])
        with self.assertRaisesRegex(ValueError, "수행근거"):
            md_data.validate({"V09": md_data.parse("V09", text.replace("R2", ""))}, {})
        with self.assertRaisesRegex(ValueError, "과거 수행 기록"):
            md_data.validate({"V09": md_data.parse("V09", text.replace("당시 기대 결과", "기대 결과"))}, {})

        # 변경 전 판정을 삭제하거나 현재 표에 복사하면 검토 양식 발급 전부터 차단한다.
        old = md_data.execution_history(self.out, "V09", [board], {})
        state["docs"]["V09"]["executions"] = old
        ds.save(self.out, state)
        for key in md_review.DEPS["V09"]:
            path = md_review.source(self.out, key)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"# {ds.page_name(key)}\n## 자료\n- 해당 없음\n")
        md_review.source(self.out, "V08").write_text(
            "# V08 운영 적격성 평가 계획\n## 시험\n| TC ID | 기대 결과 |\n|---|---|\n"
            "| OQ-001 | 삭제됨 |\n| OQ-002 | B |\n")
        source = md_review.source(self.out, "V09")
        source.write_text(text)
        pipeline.validate_input(self.out, "V09", self.out, ())
        source.write_text(text.replace("| OQ-002 | A | A | 통과 | R2 | 김 | 2026-12-01 |\n", ""))
        with self.assertRaisesRegex(ValueError, "과거 수행"):
            pipeline.validate_input(self.out, "V09", self.out, ())
        copied = text.replace("B | | | | | |", "B | A | 통과 | R2 | 김 | 2026-12-01 |")
        source.write_text(copied.replace("| 통과 | 0 |", "| 통과 | 1 |").replace("| 미수행 | 1 |", "| 미수행 | 0 |"))
        with self.assertRaisesRegex(ValueError, "증적 재사용"):
            pipeline.validate_input(self.out, "V09", self.out, ())


if __name__ == "__main__":
    unittest.main()
