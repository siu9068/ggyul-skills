#!/usr/bin/env python3
"""sync_state.py, dc2md.py 자체 검사. python3 test_sync_state.py 로 돌린다."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SS = os.path.join(HERE, "sync_state.py")
DC = os.path.join(HERE, "dc2md.py")
URL = "https://claude.ai/artifact/AbC123"

CANVAS = {"v": 3, "title": "T", "pages": [{"id": "prd", "name": "PRD"}, {"id": "story", "name": "스토리보드"}],
          "boards": {"Main.dc.html": {"title": "PRD 1/1", "page": "prd"},
                     "story-01.dc.html": {"title": "스토리 1", "page": "story"}},
          "order": ["Main.dc.html", "story-01.dc.html"],
          "notes": {"n1": {"x": 0, "y": 0, "text": "메모 하나", "page": "story"},
                    "t": {"x": 0, "y": 0, "text": "제목", "kind": "title1"}}}
MAIN = "<!doctype html><html><head><script src=\"./support.js\"></script></head><body><x-dc><helmet><style>b{}</style></helmet>" \
       "<div><h1>제목</h1><p>첫 줄</p>\n<p>둘째 줄</p>\n<p>셋째 줄</p><table><tr><th>ID</th><th>이름</th></tr><tr><td>R-1</td><td>로그인</td></tr></table>" \
       "<ul><li>항목</li></ul></div></x-dc><script type=\"text/x-dc\" data-dc-script>class Component extends DCLogic{}</script></body></html>"
STORY = MAIN.replace("제목", "스토리").replace("첫 줄", "SCR-01")


def h(b):
    return hashlib.sha256(b).hexdigest()


class T(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.d = os.path.join(self.root, "docs", "artifacts", "x")
        self.files = {"project/canvas.json": json.dumps(CANVAS, ensure_ascii=False).encode(),
                      "project/Main.dc.html": MAIN.encode(), "project/story-01.dc.html": STORY.encode()}

    def tearDown(self):
        shutil.rmtree(self.root)

    def run_ss(self, *a):
        p = subprocess.run([sys.executable, SS, "--root", self.root, *a], capture_output=True, text=True)
        return p.returncode, p.stdout + p.stderr

    def write(self, base, files):
        for p, b in files.items():
            full = os.path.join(base, p)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "wb") as f:
                f.write(b)

    def manifest(self, arts=None):
        os.makedirs(os.path.join(self.root, ".artifact"), exist_ok=True)
        arts = arts if arts is not None else [{"id": "x", "url": URL, "title": "T", "dir": "docs/artifacts/x",
                                               "baseline": {"synced_at": None, "files": {}}}]
        with open(os.path.join(self.root, ".artifact", "manifest.json"), "w") as f:
            json.dump({"version": 1, "artifacts": arts}, f)

    def listing(self, files, name="listing.txt"):
        lines = [f'- "SKILL.md"  text/markdown  10 bytes  sha256 {"0" * 32}…']
        lines += [f'- "{p}"  text/html  {len(b)} bytes  sha256 {h(b)[:32]}…' for p, b in files.items()]
        path = os.path.join(self.root, name)
        with open(path, "w") as f:
            f.write("\n".join(lines))
        return path

    def synced(self):
        """원격 = 로컬 = files 인 동기화 직후 상태."""
        self.manifest()
        self.write(self.d, self.files)
        rc, out = self.run_ss("baseline", "--id", "x", "--listing", self.listing(self.files), "--source", self.d)
        self.assertEqual(rc, 0, out)

    def state(self, *a):
        rc, out = self.run_ss("status", *a)
        self.assertEqual(rc, 0, out)
        return [l for l in out.splitlines() if l.startswith("SYNC ")][-1].split()[2]

    def test_uninitialized(self):
        self.assertEqual(self.state(), "UNINITIALIZED")

    def test_check_lists_urls_and_status_ends_with_sync(self):
        self.synced()
        rc, out = self.run_ss("check")
        self.assertIn(f"ID x {URL} docs/artifacts/x", out)
        rc, out = self.run_ss("status")
        self.assertTrue(out.rstrip("\n").splitlines()[-1].startswith("SYNC "))
        self.assertFalse(out.endswith("\n\n"))

    def test_manifest_invalid(self):
        a = {"id": "x", "url": URL, "dir": "../outside", "baseline": {"files": {}}}
        self.manifest([a, dict(a)])
        rc, out = self.run_ss("check")
        self.assertEqual(rc, 2)
        self.assertIn("id 중복", out)
        self.assertIn("프로젝트 밖", out)

    def test_local_missing_and_unknown(self):
        self.manifest()
        self.assertEqual(self.state(), "UNKNOWN", "첫 pull 전은 canvas.json이 없어도 UNKNOWN")
        self.synced()
        os.remove(os.path.join(self.d, "project", "canvas.json"))
        self.assertEqual(self.state(), "LOCAL_MISSING")

    def test_local_states(self):
        self.synced()
        self.assertEqual(self.state(), "LOCAL_CLEAN")
        self.write(self.d, {"project/Main.dc.html": MAIN.replace("첫 줄", "바뀐 줄").encode()})
        self.assertEqual(self.state(), "LOCAL_DIRTY")
        self.assertEqual(self.state("--remote-error", "403"), "REMOTE_UNAVAILABLE")

    def test_remote_states(self):
        self.synced()
        self.assertEqual(self.state("--listing", self.listing(self.files)), "IN_SYNC")
        remote = dict(self.files, **{"project/story-01.dc.html": STORY.replace("SCR-01", "SCR-09").encode()})
        self.assertEqual(self.state("--listing", self.listing(remote)), "REMOTE_CHANGED")
        self.write(self.d, {"project/Main.dc.html": MAIN.replace("첫 줄", "바뀐 줄").encode()})
        self.assertEqual(self.state("--listing", self.listing(self.files)), "LOCAL_CHANGED")
        self.assertEqual(self.state("--listing", self.listing(remote)), "CONFLICT")

    def test_listing_without_canvas_rejected(self):
        self.synced()
        bad = os.path.join(self.root, "bad.txt")
        with open(bad, "w") as f:
            f.write("nothing here")
        rc, out = self.run_ss("status", "--listing", bad)
        self.assertEqual(rc, 2)
        self.assertIn("canvas.json", out)

    def pull(self, remote, *extra):
        rdir = os.path.join(self.root, "remote")
        shutil.rmtree(rdir, ignore_errors=True)
        self.write(rdir, remote)
        rc, out = self.run_ss("pull", "--id", "x", "--listing", self.listing(remote), "--remote-dir", rdir, *extra)
        self.assertEqual(rc, 0, out)
        return {x["path"]: x["action"] for x in json.loads(out)["plan"]}, rdir

    def test_initial_pull_takes_everything(self):
        self.manifest()
        plan, rdir = self.pull(self.files, "--apply")
        self.assertEqual(set(plan.values()), {"take-remote"})
        rc, out = self.run_ss("baseline", "--id", "x", "--listing", self.listing(self.files), "--source", rdir)
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.state("--listing", self.listing(self.files)), "IN_SYNC")

    def test_pull_merge_and_conflict(self):
        self.synced()
        lines = MAIN.split("\n")
        local_main = "\n".join([lines[0].replace("첫 줄", "로컬 첫 줄")] + lines[1:])
        remote_main = "\n".join(lines[:-1] + [lines[-1].replace("셋째 줄", "원격 셋째 줄")])
        self.write(self.d, {"project/Main.dc.html": local_main.encode(),
                            "project/story-01.dc.html": STORY.replace("SCR-01", "LOCAL").encode()})
        remote = dict(self.files, **{"project/Main.dc.html": remote_main.encode(),
                                     "project/story-01.dc.html": STORY.replace("SCR-01", "REMOTE").encode(),
                                     "project/story-02.dc.html": STORY.encode()})
        plan, rdir = self.pull(remote, "--apply")
        self.assertEqual(plan["project/Main.dc.html"], "merge-clean")
        self.assertEqual(plan["project/story-01.dc.html"], "conflict")
        self.assertEqual(plan["project/story-02.dc.html"], "take-remote")
        with open(os.path.join(self.d, "project/Main.dc.html")) as f:
            self.assertEqual(f.read(), local_main, "merge-clean은 승인 전에는 적용하지 않는다")
        self.assertTrue(os.path.exists(os.path.join(self.d, "project/story-02.dc.html")))
        plan, rdir = self.pull(remote, "--apply", "--accept-merge", "project/Main.dc.html")
        with open(os.path.join(self.d, "project/Main.dc.html")) as f:
            merged = f.read()
        self.assertIn("로컬 첫 줄", merged)
        self.assertIn("원격 셋째 줄", merged)
        rc, out = self.run_ss("pull", "--id", "x", "--listing", self.listing(remote), "--remote-dir", rdir,
                              "--accept-merge", "project/story-01.dc.html")
        self.assertEqual(rc, 2)
        plan, rdir = self.pull(remote, "--apply", "--take-remote", "project/story-01.dc.html")
        with open(os.path.join(self.d, "project/story-01.dc.html")) as f:
            self.assertIn("REMOTE", f.read())
        rc, out = self.run_ss("pull", "--id", "x", "--listing", self.listing(remote), "--remote-dir", rdir,
                              "--take-remote", "project/canvas.json")
        self.assertEqual(rc, 2, "변경 없는 파일은 --take-remote 대상이 아니다")

    def test_both_deleted_is_converged_and_manifest_error(self):
        self.synced()
        os.remove(os.path.join(self.d, "project/story-01.dc.html"))
        remote = {k: v for k, v in self.files.items() if k != "project/story-01.dc.html"}
        plan, _ = self.pull(remote)
        self.assertEqual(plan["project/story-01.dc.html"], "converged")
        with open(os.path.join(self.root, ".artifact", "manifest.json"), "w") as f:
            f.write("{broken")
        rc, out = self.run_ss("status")
        self.assertEqual(rc, 2)
        self.assertIn("SYNC - ERROR", out)

    def test_pull_rejects_stale_download(self):
        self.synced()
        remote = dict(self.files, **{"project/Main.dc.html": b"new"})
        rdir = os.path.join(self.root, "remote")
        self.write(rdir, {"project/Main.dc.html": b"other"})
        rc, out = self.run_ss("pull", "--id", "x", "--listing", self.listing(remote), "--remote-dir", rdir)
        self.assertEqual(rc, 2)
        self.assertIn("해시가 원격 목록과 다르다", out)

    def test_baseline_refuses_unpublished_local(self):
        self.synced()
        self.write(self.d, {"project/Main.dc.html": b"unpublished"})
        remote = dict(self.files, **{"project/Main.dc.html": b"published-by-someone-else"})
        rc, out = self.run_ss("baseline", "--id", "x", "--listing", self.listing(remote), "--source", self.d)
        self.assertEqual(rc, 3)
        self.assertIn("REFUSED", out)

    def test_lint(self):
        self.synced()
        rc, out = self.run_ss("lint", "--id", "x")
        self.assertEqual(rc, 0, out)
        self.write(self.d, {"project/story-01.dc.html": b"<html>broken</html>", "project/bad name.dc.html": MAIN.encode()})
        rc, out = self.run_ss("lint", "--id", "x")
        self.assertEqual(rc, 1)
        self.assertIn("support.js", out)
        self.assertIn("경로 규칙", out)
        self.assertIn("boards에 없는", out)

    def test_dc2md(self):
        self.write(self.d, self.files)
        p = subprocess.run([sys.executable, DC, self.d], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        with open(os.path.join(self.d, "md", "prd.md")) as f:
            prd = f.read()
        self.assertIn("### 제목", prd)
        self.assertIn("| R-1 | 로그인 |", prd)
        self.assertIn("- 항목", prd)
        self.assertNotIn("DCLogic", prd)
        self.assertNotIn("b{}", prd)
        with open(os.path.join(self.d, "md", "story.md")) as f:
            self.assertIn("- 메모 하나", f.read())
        with open(os.path.join(self.d, "INDEX.md")) as f:
            self.assertIn("`project/story-01.dc.html`", f.read())


if __name__ == "__main__":
    unittest.main(verbosity=1)
