#!/usr/bin/env python3
"""실제 Git 이력에서 갱신 전파와 체크포인트를 검증한다. python3 -B test_versions.py"""
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
from unittest.mock import patch

import docs_state as ds
from test_accuracy import evidence


def run(*args, fail=False):
    log = io.StringIO()
    with contextlib.redirect_stdout(log):
        rc = ds.main(["--root", str(root), *args])
    assert rc == (2 if fail else 0), (args, rc, log.getvalue())
    return log.getvalue()


def plan(*args):
    return set(json.loads(run("plan", *args).rsplit("PLAN ", 1)[0])["why"])


def git(*args):
    return subprocess.check_output(["git", "-C", root, *args], text=True).strip()


def commit(msg):
    git("add", "api.py", "docs/history")
    git("-c", "user.name=qa", "-c", "user.email=qa@example.com", "commit", "-qm", msg)
    return git("rev-parse", "HEAD")


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    out = root / "docs/project-docs"
    history = root / ds.HISTORY
    history.parent.mkdir(parents=True)
    history.write_text("기록")
    api = root / "api.py"
    api.write_text("limit = 2")
    git("init", "-q")
    old = commit("initial")
    for name in ("../out", ".", "v1/tmp"):
        run("init", "--scope", "all", "--version", name, fail=True)
    assert not out.exists()
    run("init", "--scope", "all", "--version", "v1")
    for key in ds.KEYS:
        filename = ds.page_id(key) + "-01.dc.html"
        (out / "project" / filename).write_text("<x-dc></x-dc>")
        run("record", "--doc", key, "--status", "자체 승인", "--commit", old,
            "--reviewed", "--evidence", evidence(filename),
            "--sources", '["api.py"]' if key == "08" else "[]",
            "--boards", json.dumps([{"file": filename, "title": key, "h": 640}]))
    assert not plan()
    history.unlink()
    assert {"10", "25"} <= plan()
    history.write_text("기록")
    api.write_text("limit = 3")
    assert {"08", "V04", "V08", "V09", "V12"} <= plan() == plan("--since", old)
    api.write_text("limit = 2")
    git("tag", "r1")
    assert "09" in plan()  # 기록 이후 같은 커밋에 태그를 붙인 경우
    run("record", "--doc", "09", "--status", "자체 승인", "--commit", old,
        "--reviewed", "--evidence", evidence("d09-01.dc.html"))
    assert not plan()
    api.write_text("limit = 4")
    new = commit("api")
    git("tag", "r2")
    assert {"09", "V06", "V07", "V14"} <= plan("--since", old)
    run("checkpoint", "--version", "../unsafe", fail=True)
    assert not (out / "versions").exists()
    original = (out / "docs-state.json").read_bytes()
    with patch("docs_state.shutil.copytree", side_effect=OSError("disk full")):
        assert "disk full" in run("checkpoint", "--at", "r1", fail=True)
    assert (out / "docs-state.json").read_bytes() == original and not (out / "versions/v1").exists()
    replace = os.replace

    def fail_state(src, dest):
        if Path(dest) == out / "docs-state.json":
            raise OSError("state error")
        replace(src, dest)

    with patch("os.replace", side_effect=fail_state):
        assert "state error" in run("checkpoint", "--at", "r1", fail=True)
    assert (out / "docs-state.json").read_bytes() == original and not (out / "versions/v1").exists()
    run("checkpoint", "--at", "r1")
    assert {"00", "08", "09", "10", "11", "25", "V04", "V06", "V07", "V08", "V14"} <= plan()
    frozen = out / "versions/v1"
    before = (frozen / "docs-state.json").read_bytes()
    run("--out", str(frozen), "config")
    for cmd in ("config", "init"):
        run("--out", str(frozen), cmd, "--scope", "dev", fail=True)
        assert (frozen / "docs-state.json").read_bytes() == before
    run("record", "--doc", "08", "--status", "자체 승인", "--commit", new,
        "--boards", '[{"file":"d08-01.dc.html","title":"08","h":640}]')
    current = (out / "docs-state.json").read_bytes()
    assert "08" in run("checkpoint", "--at", "r1", fail=True)
    assert (out / "docs-state.json").read_bytes() == current and not (out / "versions/v2").exists()

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    out = root / "docs/project-docs"
    git("init", "-q")
    for msg in ("first", "next"):
        git("-c", "user.name=qa", "-c", "user.email=qa@example.com", "commit", "--allow-empty", "-qm", msg)
    run("init", "--scope", "dev")
    f = "d02-01.dc.html"
    (out / "project" / f).write_text("<x-dc></x-dc>")
    run("record", "--doc", "02", "--status", "자체 승인", "--commit", git("rev-parse", "HEAD^"),
        "--reviewed", "--evidence", evidence(f), "--boards", json.dumps([{"file": f, "title": "02", "h": 640}]))
    run("checkpoint")
    assert "버전 시작" in run("checkpoint", "--at", "HEAD^", fail=True)
    assert ds.load(out)["version"] == "v2" and not (out / "versions/v2").exists()

print("ok")
