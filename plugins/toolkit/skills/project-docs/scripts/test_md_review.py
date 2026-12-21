"""Markdown 독립 검토, 변경 전파, CSV 입력 제한. python3 -B test_md_review.py"""
import json
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import design_capture
import docs_state as ds
import md_review as md
from test_design_capture import png


class ReviewTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.out = self.root / "out"
        self.out.mkdir()
        self.proof = self.out / "draft.md"
        self.code = self.root / "booking.py"
        self.code.write_text("def cancel(): pass")
        for args in (["init", "-q"], ["add", "booking.py"],
                     ["-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "base"]):
            subprocess.run(["git", *args], cwd=self.root, check=True)

    def draft(self, key, ref="booking.py:1", title="계정"):
        path = md.source(self.out, key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"# {ds.page_name(key)}\n\n## {title}\n\n요청 취소 FN-001\n")
        return md.form(self.root, self.out, key, reuse=False).replace("- 근거:", "- 근거: " + ref).replace(
            "- 판정:", "- 판정: 일치").replace("- 대조:", "- 대조: 취소 조건과 반환값 확인")

    def save(self, key, proof):
        self.proof.write_text(proof)
        md.approve(self.root, self.out, key, self.proof)

    def accept(self, key, ref="booking.py:1"):
        self.save(key, self.draft(key, ref))

    def check(self, key):
        md.check(self.root, self.out, key)

    def test_source_and_record(self):
        proof = self.draft("02", "booking.py:1\n- 근거: git:HEAD")
        self.save("02", proof + "\n- 제외: 선택 문구 미확인\n")
        self.check("02")
        boards = [{"file": "d02-01.dc.html"}]
        sources, evidence = md.record(self.root, self.out, "02", boards)
        self.assertEqual(sources, ["booking.py"])
        self.assertEqual(evidence["d02-01.dc.html"]["inputs"], ["git:HEAD"])
        self.assertIn("선택 문구", evidence["d02-01.dc.html"]["checked"])
        (self.out / boards[0]["file"]).write_text("<h1>기능</h1>")
        ds.review_record(self.root, self.out, boards, json.dumps(evidence))
        with self.assertRaises(ValueError):
            md.record(self.root, self.out, "02", boards * 2)

    def test_block_bad_evidence(self):
        proof = self.draft("02")
        for bad in (proof.replace("계정", "계좌"), proof + "\n## 누락\n", proof + "\n- 보류: 권한 미확인",
                    proof.replace("일치", "불일치"), proof.replace("booking.py:1", "missing.py:1"),
                    proof.replace("booking.py:1", "기록:"), proof.replace("booking.py:1", "../x:1"),
                    proof.replace("취소 조건과 반환값 확인", "미확인")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.save("02", bad)

    def test_checkpoint_needs_new_review(self):
        self.accept("10")
        self.accept("02")
        path = self.out / "docs-state.json"
        path.write_text('{"version":"v2", "since":"abc"}')
        self.check("02")
        with self.assertRaises(ValueError):
            self.check("10")
        self.accept("10")
        self.check("10")

    def test_generated_evidence(self):
        for name in ("docs-state.json", "INDEX.md", "project/canvas.json", "project/d01.dc.html",
                     "html/index.html", "pdf/d01.pdf"):
            path = self.out / name
            path.parent.mkdir(exist_ok=True)
            path.write_text("{}")
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "산출물"):
                self.accept("02", f"booking.py:1\n- 근거: out/{name}:1")
        (self.root / "alias").symlink_to(self.out / "docs-state.json")
        with self.assertRaisesRegex(ValueError, "산출물"):
            self.accept("02", "alias:1")
        (self.root / "INDEX.md").write_text("자료")
        self.accept("02", "INDEX.md:1")
        self.check("02")

    def test_review_cannot_cite_itself_or_missing_lines(self):
        self.accept("02")
        for ref in ("out/md/dev/d02.md:1", "out/md/reviews/d02.md:1", "booking.py:0",
                    "booking.py:999999", "booking.py:999:4", "booking.py:L1-L2", "booking.py:2-1"):
            with self.subTest(ref=ref), self.assertRaises(ValueError):
                self.accept("02", ref)
        self.accept("02", "booking.py:L1-L1")
        self.check("02")

    def test_history_needs_source_check_before_reusing_consumers(self):
        self.accept("10")
        self.accept("25")
        history = self.root / ds.HISTORY
        history.parent.mkdir(parents=True)
        history.write_text("변경 기록")
        self.assertEqual(set(md.check_many(self.root, self.out, ["10", "25"])), {"10", "25"})
        self.accept("10")
        with self.assertRaises(ValueError):
            self.check("25")
        self.accept("25")
        self.check("25")

    def test_review_note_and_python_comment_do_not_change_dependencies(self):
        self.accept("01")
        self.accept("02", "01:FN-001")
        self.save("01", self.draft("01").replace("반환값 확인", "반환값 확인."))
        self.check("02")
        self.code.write_text("def cancel(): pass\n# unrelated comment\n")
        with self.assertRaises(ValueError):
            self.check("01")
        self.accept("01")
        self.check("02")
        self.save("01", self.draft("01").replace("일치", "미확인 명시"))
        with self.assertRaises(ValueError):
            self.check("02")

    def test_cited_python_comment_and_string_are_evidence(self):
        for before, after in (("# cited", "# changed"), ("x = '''\n# text\n'''", "x = '''\n# changed\n'''")):
            self.code.write_text(before)
            self.accept("01")
            self.accept("02", "01:FN-001")
            self.code.write_text(after)
            self.accept("01")
            with self.assertRaises(ValueError):
                self.check("02")

    def test_old_parent_stamp_survives_upgrade(self):
        self.accept("01")
        proof = self.draft("02", "01:FN-001")
        old_parent = (self.out / "md/reviews/d01.md").read_text().splitlines()[0].split()[-1]
        stamp = md._digest(md.source(self.out, "02").read_text(), {"01": old_parent}, proof, {})
        (self.out / "md/reviews/d02.md").write_text(f"# 승인 {stamp}\n" + proof)
        self.check("02")
        upgrades = {}
        md.records(self.root, self.out, {"02": [{"file": "d02.dc.html"}]}, upgrades)
        self.assertEqual(upgrades["02"].split("\n", 1)[1], proof)
        (self.out / "md/reviews/d02.md").write_text(upgrades["02"])
        self.save("01", self.draft("01").replace("반환값 확인", "반환값 확인."))
        self.check("02")

    def test_old_full_parent_facts_survive_upgrade(self):
        self.accept("01")
        proof = self.draft("02")
        review = md._Review(self.root, self.out)
        review.verify("01")
        origins = {"booking.py": ds.source_digest(self.root, "booking.py")}
        old = md._digest(md.source(self.out, "02").read_text(), {"01": review.full_facts["01"]}, proof, origins)
        (self.out / "md/reviews/d02.md").write_text(f"# 승인 {old}\n" + proof)
        self.check("02")
        upgrades = {}
        md.records(self.root, self.out, {"02": [{"file": "d02.dc.html"}]}, upgrades)
        (self.out / "md/reviews/d02.md").write_text(upgrades["02"])
        self.check("02")

    def test_js_comment_only_change_keeps_approval(self):
        view = self.root / "view.tsx"
        view.write_text("export function View() {\n  return 1;\n}\n")
        self.accept("01", "view.tsx:View")
        self.accept("15", "01:FN-001")
        # 줄 끝 주석은 문자열 안의 // 와 구분하지 않아 지문에 남는다. 한 줄 주석과 빈 줄만 무시한다
        view.write_text("// 화면\nexport function View() {\n\n  // 값\n  return 1;\n}\n")
        self.check("01")
        self.check("15")
        view.write_text("export function View() {\n  return 2;\n}\n")
        with self.assertRaises(ValueError):
            self.check("01")
        with self.assertRaisesRegex(ValueError, "근거 심볼 없음"):
            self.accept("01", "view.tsx:Missing")
        with self.assertRaisesRegex(ValueError, "근거 심볼 없음"):
            self.accept("01", "view.tsx:Vie")
        # 줄 번호로 인용하면 주석 한 줄로 줄이 밀려도 근거 변경이다
        self.accept("01", "view.tsx:2")
        view.write_text("// 화면\nexport function View() {\n  return 2;\n}\n")
        with self.assertRaises(ValueError):
            self.check("01")

    def test_form_reuses_only_unchanged_boards(self):
        (self.root / "pay.py").write_text("def pay(): pass")
        self.accept("01")
        path = md.source(self.out, "03")
        path.parent.mkdir(parents=True, exist_ok=True)
        boards = {"계정": "요청 취소 FN-001", "결제": "결제 승인", "정책": "취소 정책"}
        path.write_text("# 03\n" + "".join(f"\n## {t}\n\n{b}\n" for t, b in boards.items()))
        refs = {"계정": "booking.py:1", "결제": "pay.py:1", "정책": "01:FN-001"}
        proof = md.form(self.root, self.out, "03")
        for title, ref in refs.items():
            proof = proof.replace(f"## {title}\n- 근거:\n- 대조:\n- 판정:",
                                  f"## {title}\n- 근거: {ref}\n- 대조: {title} 확인\n- 판정: 일치")
        self.save("03", proof)
        reused = md.form(self.root, self.out, "03")
        self.assertEqual(reused.count("- 판정: 일치"), 3)
        self.save("03", reused)
        (self.root / "pay.py").write_text("def pay(): return 1")
        path.write_text(path.read_text().replace("요청 취소", "요청 취소 변경"))
        self.save("01", self.draft("01") + "- 제외: 미확인 항목\n")
        fresh = md.form(self.root, self.out, "03")
        self.assertEqual(fresh.count("- 판정: 일치"), 0, fresh)
        path.write_text(path.read_text().replace("요청 취소 변경", "요청 취소"))
        partial = md.form(self.root, self.out, "03")
        self.assertIn("## 계정\n- 근거: booking.py:1", partial)
        self.assertIn("## 결제\n- 근거:\n", partial)
        self.assertIn("## 정책\n- 근거:\n", partial)

    def test_capture_hash_once_per_file_and_board_specific_evidence(self):
        path = md.source(self.out, "05")
        path.parent.mkdir(parents=True)
        text = "# 05 UI 디자인 시안\n"
        for i in (1, 2):
            image = f"out/{i}.png"
            (self.root / image).write_bytes(png(bytes([0] + [i] * 6)))
            row = design_capture.capture_row(self.root, f"SCR-00{i}", "기본", "회원", "실행 화면", image)
            text += f"## SCR-00{i}\n### 시안 원본\n| " + " | ".join(md.design_boards.COLUMNS) + " |\n"
            text += "|---|---|---|---|---|---|---|\n| " + " | ".join(row) + " |\n"
        path.write_text(text)
        proof = md.form(self.root, self.out, "05").replace("- 대조:", "- 대조: 화면 대조").replace(
            "- 판정:", "- 판정: 일치").replace("- 근거:", "- 근거: out/1.png:1", 1)
        proof = proof.replace("- 근거:\n", "- 근거: out/2.png:1\n")
        with self.assertRaisesRegex(ValueError, "원본 PNG"):
            self.save("05", proof.replace("out/1.png:1", "기록:목록") + "- 근거: out/1.png:1\n")
        with patch.object(ds, "source_digest", wraps=ds.source_digest) as digest:
            self.save("05", proof)
            self.assertEqual(digest.call_count, 2)
        self.check("05")

    def test_reapprove_after_unrelated_change(self):
        proof = self.draft("01")
        self.save("01", proof)
        self.accept("02", "01:FN-001")
        path = self.out / "md/reviews/d01.md"
        old = path.read_bytes()
        (self.root / "unrelated").write_text("new")
        with self.assertRaisesRegex(ValueError, "발행 후 입력 변경"):
            self.save("01", proof)
        self.accept("01")
        self.assertEqual(path.read_bytes(), old)
        self.check("02")
        self.code.write_text("def cancel(): return False")
        self.accept("01")
        self.assertNotEqual(path.read_bytes(), old)
        self.check("01")
        with self.assertRaises(ValueError):
            self.check("02")

    def test_drift_during_review(self):
        proof = self.draft("02")
        self.code.write_text("new")
        with self.assertRaises(ValueError):
            self.save("02", proof)
        proof = self.draft("02")
        self.code.write_text("changed again")
        with self.assertRaises(ValueError):
            self.save("02", proof)
        proof = self.draft("02")
        md.source(self.out, "02").write_text("# 02\n## 계정\n변경")
        with self.assertRaises(ValueError):
            self.save("02", proof)

    def test_failed_recheck_blocks_consumers(self):
        proof = self.draft("01")
        self.save("01", proof)
        self.accept("02")
        self.assertEqual(md.check_many(self.root, self.out, ["01", "02"]), {})
        with self.assertRaises(ValueError):
            self.save("01", proof.replace("일치", "불일치"))
        self.assertEqual(set(md.check_many(self.root, self.out, ["01", "02"])), {"01", "02"})
        self.assertIn("취소 조건", (self.out / "md/reviews/d01.md").read_text())
        self.save("01", proof)
        self.check("01")
        self.save("01", proof.replace("조건과", "조건 및"))
        self.check("01")
        self.check("02")
        self.accept("03", "01:FN-001")
        self.save("01", proof + "- 제외: 미확인 항목\n")
        # 상위 사실이 바뀌면 그 상위를 인용한 사용처만 다시 검토한다
        self.check("02")
        with self.assertRaises(ValueError):
            self.check("03")

    def test_history_changes_require_owner_before_reusing_consumers(self):
        path = self.root / ds.HISTORY
        path.parent.mkdir(parents=True)
        path.write_text("주문 취소")
        self.accept("10", ds.HISTORY + ":1")
        self.accept("25", "10:FN-001")
        self.accept("01")
        self.accept("11")
        self.accept("V01", "10:FN-001")
        path.write_text("주문 취소\n미배포")
        with self.assertRaises(ValueError):
            self.check("V01")
        self.accept("10", ds.HISTORY + ":1")
        self.check("V01")
        self.accept("25", "10:FN-001")
        self.check("25")
        self.accept("10", ds.HISTORY + ":2")
        with self.assertRaises(ValueError):
            self.check("25")

    def test_parent_id_index_is_local_and_exact(self):
        review = md._Review(self.root, self.out)
        review.valid["02"] = ("stamp", "기능 FN-001, FN-002-AC01 _FN-003 FN-004a FN-005_ 한글FN-006행")
        for ref in ("FN-001", "FN-006", "FN-002-AC01", "기능 FN-001"):
            self.assertTrue(review.has_reference("02", ref))
        for ref in ("FN-00", "FN-002", "FN-003", "FN-004", "FN-005", "없는 문구"):
            self.assertFalse(review.has_reference("02", ref))
        other = md._Review(self.root, self.out)
        other.valid["02"] = ("changed", "FN-002")
        self.assertFalse(other.has_reference("02", "FN-001"))

    def test_packet_and_drift(self):
        for key in ("01", "02", "03", "06"):
            self.accept(key)
        dest = self.out / "delivery"
        md.packet(self.root, self.out, "V02", dest)
        self.assertEqual(sorted(p.name for p in dest.iterdir()), ["d01.md", "d02.md", "d03.md"])
        md.packet(self.root, self.out, "V02", dest)
        extra = dest / "기타.md"
        extra.write_text("미승인")
        with self.assertRaises(ValueError):
            md.packet(self.root, self.out, "V02", dest)
        extra.unlink()
        entry = dest / "d01.md"
        entry.write_text("오래된 사본")
        with self.assertRaises(ValueError):
            md.packet(self.root, self.out, "V02", dest)
        entry.unlink()
        entry.symlink_to(md.source(self.out, "01"))
        with self.assertRaises(ValueError):
            md.packet(self.root, self.out, "V02", dest)
        for ref in ("git:HEAD", "booking.py:1", "02:FN-999", "02:FN-00", "기록:QA", "06:FN-001",
                    "02:FN-001\n- 근거: booking.py:1"):
            with self.subTest(ref=ref), self.assertRaises(ValueError):
                self.accept("V02", ref)
        self.accept("V02", "02:FN-001\n- 근거: 기록:QA-17")
        self.accept("V03", "V02:FN-001")
        self.check("V03")
        self.code.write_text("def changed(): pass")
        with self.assertRaises(ValueError):
            self.check("V03")
        with self.assertRaises(ValueError):
            md.packet(self.root, self.out, "V03", self.out / "blocked")
        self.assertFalse((self.out / "blocked").exists())
        for key in ("01", "02", "03"):
            self.accept(key)
        with self.assertRaises(ValueError):
            self.check("V02")

    def test_execution_needs_independent_record(self):
        for key in ("01", "09", "10", "11", "12", "13"):
            self.accept(key)
        self.accept("V01", "01:계정")
        self.accept("V06", "09:계정")
        md.source(self.out, "V07").write_text(
            "# V07 설치 적격성 평가 보고\n## 실행\n"
            "| 점검 ID | 기대값 | 실측값 | 판정 | 증적 | 수행자 | 일자 |\n"
            "|---|---|---|---|---|---|---|\n| IQ-001 | 1 | 1 | 적합 | QA-17 | 시험팀 | 2026-12-01 |\n")
        form = md.form(self.root, self.out, "V07").replace("- 근거:", "- 근거: V06:계정").replace(
            "- 판정:", "- 판정: 일치").replace("- 대조:", "- 대조: 합성 실행값 비교")
        for invalid in (form, form + "- 근거: 기록:QA-18\n"):
            with self.assertRaisesRegex(ValueError, "수행 증적"):
                self.save("V07", invalid)
        self.save("V07", form + "- 근거: 기록:QA-17\n")
        self.check("V07")

    def test_tamper_and_frozen(self):
        self.accept("00", "기록:MAP-1")
        log = self.out / "md/reviews/d00.md"
        log.write_text(log.read_text().replace("취소", "승인"))
        with self.assertRaises(ValueError):
            self.check("00")
        proof = self.draft("needs", "기록:QA-1")
        (self.out / "docs-state.json").write_text('{"frozen":true}')
        with self.assertRaises(ValueError):
            self.save("needs", proof)

    def test_missing_parents_and_symlink(self):
        self.accept("02")
        with self.assertRaises(ValueError):
            md.packet(self.root, self.out, "V02", self.out / "delivery")
        path = md.source(self.out, "02")
        path.unlink()
        path.symlink_to(self.code)
        with self.assertRaises(ValueError):
            self.check("02")


if __name__ == "__main__":
    unittest.main()
