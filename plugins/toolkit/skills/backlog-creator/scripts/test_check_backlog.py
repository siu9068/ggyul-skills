#!/usr/bin/env python3
"""check_backlog.py 자체 검사. python3 test_check_backlog.py"""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
EPIC = "---\nid: E01\ntitle: 업로드\nstatus: todo\njira: null\n---\n# E01 업로드\n\n## 목적\n올린다.\n\n## 종료 조건\n- 스토리 전부 done\n\n## 스토리\n- US-01 올리기\n"
STORY = ("---\nid: US-01\nepic: E01\ntitle: 올리기\nstatus: todo\njira: null\nsources: [docs/artifacts/a/project/story-05.dc.html]\n---\n"
         "# US-01 올리기\n\n## 사용자 스토리\nQC 담당자로서 ...\n\n## 목적\n시간을 줄인다.\n\n## 인수조건\n"
         "- AC1 (정상) Given 로그인 When 업로드 Then 목록에 보인다\n- AC2 (예외) Given 0바이트 When 업로드 Then 오류 문구\n\n"
         "## DoD\n- 확인했다\n\n## 출처\n- `story-05`\n")


class T(unittest.TestCase):
    def run_check(self, root):
        p = subprocess.run([sys.executable, os.path.join(HERE, "check_backlog.py"), root], capture_output=True, text=True)
        return p.returncode, p.stdout

    def build(self, story=STORY, index="다음 번호: E02, US-02\n| E01 | US-01 | 올리기 | todo |"):
        root = tempfile.mkdtemp()
        for path, text in {"docs/backlog/INDEX.md": index, "docs/backlog/E01-upload/epic.md": EPIC,
                           "docs/backlog/E01-upload/US-01-upload-file.md": story,
                           "docs/artifacts/a/project/story-05.dc.html": "<x-dc></x-dc>"}.items():
            full = os.path.join(root, path)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf-8") as f:
                f.write(text)
        return root

    def test_ok(self):
        rc, out = self.run_check(self.build())
        self.assertEqual(rc, 0, out)
        self.assertIn("BACKLOG CHECK OK epics=1 stories=1", out)

    def test_index_status_and_sources(self):
        root = self.build(index="다음 번호: E02, US-02\n| E01 | US-01 | 올리기 | in-progress |")
        rc, out = self.run_check(root)
        self.assertIn("상태가 파일(todo)과 다르다", out)
        p = subprocess.run([sys.executable, os.path.join(HERE, "check_backlog.py"), root, "--write-sources"], capture_output=True, text=True)
        self.assertIn("SOURCES WRITTEN files=1", p.stdout)
        p = subprocess.run([sys.executable, os.path.join(HERE, "check_backlog.py"), root, "--sources"], capture_output=True, text=True)
        self.assertIn("SOURCES SAME", p.stdout)
        with open(os.path.join(root, "docs/artifacts/a/project/story-05.dc.html"), "a") as f:
            f.write("changed")
        p = subprocess.run([sys.executable, os.path.join(HERE, "check_backlog.py"), root, "--sources"], capture_output=True, text=True)
        self.assertIn("SOURCES CHANGED", p.stdout)
        self.assertIn("US-01", p.stdout)
        src = "docs/artifacts/a/project/story-05.dc.html"
        subprocess.run([sys.executable, os.path.join(HERE, "check_backlog.py"), root, "--write-sources", "--keep", src], capture_output=True)
        p = subprocess.run([sys.executable, os.path.join(HERE, "check_backlog.py"), root, "--sources"], capture_output=True, text=True)
        self.assertIn("SOURCES CHANGED", p.stdout, "--keep한 근거는 다음 보강에도 변경으로 남는다")

    def test_failures(self):
        bad = STORY.replace("## DoD\n- 확인했다\n", "").replace("- AC2 (예외) Given 0바이트 When 업로드 Then 오류 문구\n", "") \
                   .replace("Then 목록에 보인다", "잘 된다").replace("story-05", "story-99")
        rc, out = self.run_check(self.build(bad, index="nothing"))
        self.assertEqual(rc, 1)
        for needle in ("DoD", "Given/When/Then", "예외나 경계", "sources 경로 없음", "INDEX.md에 US-01", "다음 번호"):
            self.assertIn(needle, out)


if __name__ == "__main__":
    unittest.main(verbosity=1)
