"""Isolated CLI regressions. Synthetic approvals here never count as a content audit."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from fixtures import LEDGER

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "scripts" / "atlas.py"
sys.path.insert(0, str(SCRIPT.parent))
EXAMPLE = (HERE / "ledger-cli.md").read_text(encoding="utf-8")


class Pipeline(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        folder = Path(tmp.name)
        self.repo = folder / "repo"
        for name, text in LEDGER.items():
            file = self.repo / name
            file.parent.mkdir(exist_ok=True, parents=True)
            file.write_text(text, encoding="utf-8")
        self.draft = folder / "draft.md"
        self.draft.write_text(EXAMPLE, encoding="utf-8")
        self.review = folder / "review.md"
        self.final = self.repo / "onboarding.md"
        self.page = self.repo / "onboarding.html"

    def cli(self, action, fails=False):
        source = self.final if action == "render" else self.draft
        dest = dict(check=self.review, confirm=self.final, render=self.page)[action]
        args = [sys.executable, "-B", SCRIPT, action, source, "--repo", self.repo, "--out", dest]
        if action == "confirm":
            args.extend(["--review", self.review])
        r = subprocess.run(args, text=True, capture_output=True)
        self.assertEqual(r.returncode, int(fails), r.stdout + r.stderr)
        return r.stdout + r.stderr

    def mock_review(self):
        self.cli("check")
        self.review.write_text(self.review.read_text().replace(
            "pending |  |  |", "pass | unit-test | simulated |"), encoding="utf-8")

    def test_omit_and_round_trip(self):
        bad = EXAMPLE.replace("| term | aka | meaning | evidence |\n|---|---|---|---|",
                              "| term | aka | meaning | evidence | omit |\n|---|---|---|---|---|\n"
                              "| phantom | | WRONG_VALUE | missing.py:900 | no source |")
        bad = re.sub(r"(?m)^(\| (?:거래 지문|재분류) \|.*)$", r"\1 |", bad)
        self.draft.write_text(bad)
        self.mock_review()
        self.assertFalse(self.page.exists())
        self.draft.write_text(bad.replace("no source", "unsupported"))
        self.assertIn("coverage", self.cli("confirm", fails=True))
        self.assertIn("REVIEW coverage\n", self.cli("check"))
        self.draft.write_text(bad)
        self.mock_review()
        self.assertIn("OMIT", self.cli("confirm"))
        self.assertFalse(self.page.exists())
        self.cli("render")
        html = self.page.read_text()
        for value in ("WRONG_VALUE", "missing.py", "no source", "phantom", "simulated"):
            self.assertNotIn(value, self.final.read_text() + html)
        self.assertNotRegex(html, r'__ATLAS_(CSS|JS|DATA|TITLE|LANG)__|<(link|script) [^>]*(src|href)=')
        data = json.loads(re.search(r'id="atlas-data"[^>]*>(.*?)</script>', html, re.S)[1])
        self.assertEqual(len(data["screens"]["items"]), 6)
        self.assertEqual(len(data["data"]["clusters"][0]["tables"]), 4)
        self.assertEqual(data["extra"][0]["rows"][-1]["cells"], ["100원", "121원", "!! over"])
        self.assertEqual(len(data["flows"]["items"][0]["steps"]), 8)
        self.assertEqual(len(data["process"]["items"][0]["_view"]["nodes"]), 5)
        self.assertNotIn("_view", self.final.read_text())
        self.cli("render")
        self.assertEqual(self.page.read_text(), html)

    def test_stale_review_and_atomic_output(self):
        self.cli("check")
        self.assertIn("review", self.cli("confirm", fails=True))
        self.mock_review()
        self.cli("confirm")
        self.cli("render")
        original = self.page.read_bytes()
        frozen = self.final.read_text()
        self.draft.write_text(EXAMPLE.replace("전월 100원", "전월 999원"))
        self.assertIn("stale", self.cli("confirm", fails=True))
        self.assertEqual(self.final.read_text(), frozen)
        self.cli("check")
        pending = [line.split("|")[1].strip() for line in self.review.read_text().splitlines() if "pending" in line]
        self.assertEqual(pending, ["takeaways", "quiz"])
        for altered in (EXAMPLE, frozen.replace("전월 100원", "전월 999원")):
            self.final.write_text(altered)
            self.cli("render", fails=True)
        self.final.write_text(frozen)
        with (self.repo / "ledger/db.py").open("a") as f:
            f.write("\n# another revision\n")
        self.assertIn("changed", self.cli("render", fails=True))
        self.assertEqual(self.page.read_bytes(), original)

    def test_review_cannot_skip_a_block_or_a_section(self):
        self.mock_review()
        text = self.review.read_text()
        self.assertIn("REVIEW none\n", self.cli("check"))
        self.review.write_text(text.replace("| pass |", "| block |", 1))
        self.assertIn("REVIEW meta\n", self.cli("check"))
        for invalid in (text.replace("| pass |", "| block |", 1),
                        text.replace("| simulated |", "| |", 1),
                        text + text.splitlines()[-1] + "\n",
                        "\n".join(text.splitlines()[:-1])):
            self.review.write_text(invalid)
            self.cli("confirm", fails=True)
            self.assertFalse(self.final.exists())

    def test_class_relationships(self):
        classes = r"""
# extra

- id: classmap
- title: 클래스
- evidence: ledger/db.py:1

## classes

| name | fields | methods |
|---|---|---|
| Reader | book | choose(a\, b), borrow() |
| Book | title | |

## relations

| from | to | label |
|---|---|---|
| Reader | Book | 참조 |
"""
        self.draft.write_text(EXAMPLE + classes.replace("| Reader | Book |", "| Reader | Missing |"))
        self.assertIn("relation", self.cli("check", fails=True))
        self.draft.write_text(EXAMPLE + classes)
        self.mock_review()
        self.cli("confirm")
        self.cli("render")
        self.assertIn('"methods":["choose(a, b)","borrow()"]', self.page.read_text())

    def test_independent_inventory(self):
        # Dropping the same command on both sides used to pass the internal comparison.
        removed = re.sub(r"(?m)^\| doctor \| 장부 진단 .*?\n", "", EXAMPLE.replace(", ledger doctor,", ","))
        self.draft.write_text(removed)
        self.assertIn("missing from code survey", self.cli("check", fails=True))
        for old, new, error in [
            ("ledger/cli.py:33-36, ledger/db.py:54-58 |\n| add", "ledger/cli.py:21-24 |\n| add", "declaration evidence"),
            ("| alias | text |", "| alias | integer |", "expected type"),
            ("| account_id | integer | | accounts.id", "| account_id | integer | | runs.id", "expected pk"),
            ("| txns | accounts | N:1", "| txns | accounts | BAD", "kind"),
            ("| bank | text |", "| bank | text | | 같은 열 |\n| bank | text |", "duplicate"),
            ("| LEDGER_DB | SQLite 파일 경로 | false | ledger/db.py:47", "| LEDGER_DB | 경로 | false | ledger/db.py:8", "declaration evidence"),
            ("- initial: STARTED", "- initial: STARTED\n- enum: Phantom", "states must match"),
            ("- project: ledger-cli", "- project: ledger-cli\n- commit: 0000000", "commit"),
        ]:
            with self.subTest(new=new):
                self.assertIn(old, EXAMPLE)
                self.draft.write_text(EXAMPLE.replace(old, new, 1))
                self.assertIn(error, self.cli("check", fails=True))

    def test_review_dependencies(self):
        self.mock_review()
        self.cli("confirm")
        (self.repo / "NOTES.md").write_text("unrelated")
        self.cli("render")
        self.cli("check")
        self.assertNotIn("pending", self.review.read_text())
        self.draft.write_text(EXAMPLE.replace("| cli | 입력 | 명령행 |", "| cli | 입력 | 입력 창 |"))
        self.cli("check")
        pending = {line.split("|")[1].strip() for line in self.review.read_text().splitlines() if "pending" in line}
        self.assertTrue({"system", "flows", "takeaways"}.issubset(pending))
        self.assertFalse({"data", "states", "coverage"} & pending)
        self.draft.write_text(EXAMPLE)
        self.mock_review()
        with (self.repo / "ledger/db.py").open("a") as f:
            f.write("\nconn.cache_clear()\n")
        self.cli("check")
        pending = {line.split("|")[1].strip() for line in self.review.read_text().splitlines() if "pending" in line}
        self.assertTrue({"coverage", "data", "states"}.issubset(pending))
        self.assertNotIn("roles", pending)

    def test_review_isolates_unchanged_skips_and_extra_links(self):
        self.mock_review()
        baseline = self.review.read_text()
        for old, new, pending in (
            ("권한 검사를 찾지 못했습니다", "권한 검사를 발견하지 못했습니다", "roles"),
            ("별도 HTTP 라우트가 없습니다", "HTTP 경로가 없습니다", "api"),
            ("SQLite 연결 재사용", "SQLite 연결의 재사용", "extra"),
            ("월별 지출 경고 기준", "월별 지출 경고 조건", "takeaways, quiz, extra"),
        ):
            with self.subTest(field=old):
                self.review.write_text(baseline)
                self.draft.write_text(EXAMPLE.replace(old, new))
                self.assertIn(f"REVIEW {pending}\n", self.cli("check"))

    def test_comment_outside_evidence_only_reopens_coverage(self):
        self.mock_review()
        self.cli("confirm")
        with (self.repo / "ledger/cli.py").open("a") as f:
            f.write("\n# note for maintainers\n")
        self.assertIn("changed", self.cli("render", fails=True))
        self.assertIn("coverage", self.cli("confirm", fails=True))
        self.assertIn("REVIEW coverage\n", self.cli("check"))
        self.assertIn("REVIEW coverage\n", self.cli("check"))
        p = self.repo / "ledger/importer.py"
        p.write_text(p.read_text().replace("Same bank line", "Identical bank line"))
        self.cli("check")
        from review import read_review
        self.assertEqual(read_review(self.review)["flows"][1], "pending")

    def test_review_keeps_python_strings_and_line_positions(self):
        from review import python_digest
        def digest(text):
            return python_digest(Path("repo.py"), ("#!/usr/bin/python\r\n\r\n" + text).encode())
        self.assertEqual(digest("x = 1\r\n"), digest("x = 1  # note\r\n    # trailing\r\n"))
        self.assertNotEqual(digest("x = 1"), digest("# inserted\nx = 1"))
        self.assertNotEqual(digest('x = "# a"'), digest('x = "# b"'))
        self.assertNotEqual(digest('x = "\u2028"'), digest('x = "\u2029"'))

    def test_duplicate_extra_is_rejected(self):
        self.draft.write_text(EXAMPLE.replace("- id: connection", "- id: budget"))
        self.assertIn("duplicate id", self.cli("check", fails=True))

    def test_gate_links_to_process(self):
        from review import review_rows
        data = {"roles": {"gate": {"nodes": [{"see": "match"}]}}, "process": {"items": [{"id": "match"}]},
                "screens": {"items": []}, "api": {"skip": "none"}, "takeaways": [], "quiz": {}}
        source = {name: {} for name in data}
        old = dict(review_rows(data, source))
        data["process"]["items"][0]["title"] = "changed"
        self.assertNotEqual(old["roles"], dict(review_rows(data, source))["roles"])

    def test_generated_survey_is_not_evidence(self):
        target = self.repo / "inventory.md"
        subprocess.run([sys.executable, "-B", SCRIPT, "survey", "--repo", self.repo, "--out", target],
                       capture_output=True, check=True)
        self.draft.write_text(EXAMPLE.replace("pyproject.toml:1-8", "inventory.md:1", 1))
        self.assertIn("generated Atlas", self.cli("check", fails=True))

    def test_staging_and_bytecode_are_not_source_changes(self):
        from review import source_id
        subprocess.run(["git", "init", "-q", self.repo], check=True)
        before = source_id({}, self.repo)
        subprocess.run(["git", "add", "."], cwd=self.repo, check=True)
        self.assertEqual(before, source_id({}, self.repo))
        cache = self.repo / "ledger/__pycache__"
        cache.mkdir()
        (cache / "db.pyc").write_bytes(b"cache")
        self.assertEqual(before, source_id({}, self.repo))
        (self.repo / "ledger/db.py").write_text("changed")
        changed = source_id({}, self.repo)
        self.assertNotEqual(before, changed)
        subprocess.run(["git", "add", "ledger/db.py"], cwd=self.repo, check=True)
        self.assertEqual(changed, source_id({}, self.repo))

    def test_evidence_count_once_per_validation(self):
        import build
        from markdown_data import parse
        data = parse(EXAMPLE)[0]
        with patch("build.open", wraps=open) as read:
            build.validate(data, str(self.repo), strict=True)
            files = [c.args[0] for c in read.call_args_list if c.args[1:] == ("rb",)]
            self.assertEqual(len(files), len(set(files)))
        (self.repo / "ledger/db.py").write_text("short\n")
        build.errors.clear()
        build.validate(data, str(self.repo), strict=True)
        self.assertTrue(any("db.py has 1 lines" in e for e in build.errors))

    def test_identifier_in_new_code(self):
        import build
        subprocess.run(["git", "init", "-q", self.repo], check=True)
        subprocess.run(["git", "add", "ledger/db.py"], cwd=self.repo, check=True)
        (self.repo / "새 파일.py").write_text("new_function = True")
        build.warns.clear()
        build.check_identifiers({"label": "`new_function`"}, str(self.repo))
        self.assertFalse(build.warns)

    def test_survey_and_ignored_source(self):
        subprocess.run(["git", "init", "-q", self.repo], check=True)
        (self.repo / ".gitignore").write_text("local/\n.env\n")
        (self.repo / ".env").write_text("NOT_FOR_PUBLICATION=secret")
        target = self.draft.with_name("inventory.md")
        subprocess.run([sys.executable, "-B", SCRIPT, "survey", "--repo", self.repo, "--out", target],
                       capture_output=True, check=True)
        inventory = target.read_text()
        self.assertNotIn("NOT_FOR_PUBLICATION", inventory)
        self.assertIn("accounts.id | integer | true", inventory)
        self.assertEqual(inventory.count("| columns |"), 25)
        self.assertEqual(inventory.count("| env |"), 6)
        self.mock_review()
        self.cli("confirm")
        local = self.repo / "local"
        local.mkdir()
        (local / "main.ts").write_text("@Controller() class Local { @Get() index() {} }")
        self.assertIn("changed", self.cli("render", fails=True))
        self.assertIn("GET /", self.cli("check", fails=True))

    def test_multi_server_and_entry_evidence(self):
        for name in ("one", "two"):
            folder = self.repo / name
            folder.mkdir()
            (folder / "main.ts").write_text(
                "@Controller() class Live {\n@Get('health') health() {}\n@Get('more') more() {}\n}\n")
        from inventory import check
        from markdown_data import parse
        data = parse(EXAMPLE)[0]
        data["api"] = {"items": [
            {"server": name, "method": "GET", "path": path, "evidence": [f"{name}/main.ts:{line}"]}
            for name in ("one", "two") for path, line in (("/health", 2), ("/more", 3))]}
        entry = data["process"]["items"][0]["entry"]
        entry.update(kind="http", at="GET /health", evidence=["one/main.ts:2"])
        check(data, self.repo)
        entry["evidence"] = ["one/main.ts:3"]
        with self.assertRaisesRegex(ValueError, "entry evidence"):
            check(data, self.repo)
        entry.update(kind="cli", at="ledger doctor", evidence=["ledger/cli.py:13"])
        with self.assertRaisesRegex(ValueError, "entry evidence"):
            check(data, self.repo)

    def test_sqlite_inline_fk_and_named_environment(self):
        from inventory import collect
        (self.repo / "more.py").write_text(
            'DDL = """\ncreate table more (id INTEGER PRIMARY KEY, ref INTEGER REFERENCES runs(id));\n"""')
        (self.repo / "config.ts").write_text(
            "const present = (key: string) => { return process.env[key]; };\n"
            "const keyName = 'EXTRA_KEY';\nconst host = present('OPTIONAL_HOST');\n"
            "const name = process.env[keyName];\n// process.env.PHANTOM\n")
        index, columns = collect(self.repo)
        self.assertEqual(columns["more.id"].fk, "")
        self.assertEqual(columns["more.ref"].fk, "runs.id")
        self.assertEqual(index["env"]["OPTIONAL_HOST"], ["config.ts:3"])
        self.assertEqual(index["env"]["EXTRA_KEY"], ["config.ts:4"])
        self.assertNotIn("PHANTOM", index["env"])

    def test_reject_bad_inputs(self):
        for old, new in (
            ("pyproject.toml:1-8", "pyproject.toml:999"),
            ("pyproject.toml:1-8", "../draft.md:1"),
            ("- project: ledger-cli", "- project: <script>alert(1)</script>"),
            ("- project: ledger-cli", "- project: ledger-cli\n- inferred: true"),
            ("- project: ledger-cli", "- project: ledger-cli\n- project: duplicate"),
            ("| pattern | write | 예 |", "| pattern | missing | 예 |"),
            ("| term | aka | meaning | evidence |", "| term | term | meaning | evidence |"),
            ("- tables: accounts,", "- tables: missing,"),
            ("| ran |", "| unverified |"),
            ("- headers: 전월 지출", "- headers: extra, 전월 지출"),
            ("- lanes: 입력", "- grid: x\n- lanes: 입력"),
        ):
            with self.subTest(new=new):
                self.assertIn(old, EXAMPLE)
                self.draft.write_text(EXAMPLE.replace(old, new, 1))
                self.assertIn("ERROR", self.cli("check", fails=True))
        self.assertFalse(self.review.exists())


if __name__ == "__main__":
    unittest.main()
