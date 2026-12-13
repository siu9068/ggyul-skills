"""중단 복구와 부분 문서 세트. python3 -B test_resume.py"""
import contextlib
import io
import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import board_refs
import docs_state as ds
from test_accuracy import evidence


def run(*args, ok=True):
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        code = ds.main(["--root", root, *args])
    assert (code == 0) == ok, (args, code, output.getvalue())
    return output.getvalue()


def plan(*args):
    return json.loads(run("plan", *args).rsplit("PLAN", 1)[0])


def approve(key):
    run("record", "--doc", key, "--status", "자체 승인", "--reviewed",
        "--evidence", evidence(ds.page_id(key) + "-01.dc.html"))


def record(key, content):
    file = ds.page_id(key) + "-01.dc.html"
    (project / file).write_text(content, encoding="utf-8")
    run("record", "--doc", key, "--commit", head, "--status", "자체 승인",
        "--boards", json.dumps([{"file": file, "title": key, "h": 500}]))


with TemporaryDirectory() as root:
    subprocess.run(["git", "init", "-q", root], check=True)
    subprocess.run(["git", "-C", root, "-c", "user.name=t", "-c", "user.email=t@example.com",
                    "commit", "--allow-empty", "-qm", "test"], check=True)
    head = ds.git(root, "rev-parse", "HEAD")
    run("init", "--scope", "dev")
    project = Path(root) / "docs/project-docs/project"
    record("02", '<h1 id="FN-001">예약</h1>')
    assert plan("--existing")["pass2"] == [[4, ["02"]]]
    assert "SKIP" in run("stamp")
    assert "02" in run("verify", ok=False)
    approve("02")
    assert not plan("--existing")["pass1"] and not plan("--existing")["needs"]
    run("verify")

    assert "범위 누락" in run("verify", "--complete", ok=False)
    run("canvas")
    assert json.loads((project / "canvas.json").read_text())["launch"]["page"] == "d02"
    record("08", '<span data-unowned="02">FN-001</span>')
    approve("08")
    assert "FN-001" in run("verify", ok=False)
    assert board_refs.run(project.parent, "08")["changed"] == ["d08-01.dc.html"]
    assert (project / "d08-01.dc.html").read_text() == '<a href="#artboard-d02-01">FN-001</a>'
    assert "검토 후 보드 변경" in run("verify", ok=False)
    proof = Path(root) / "review.json"
    proof.write_text(evidence("d08-01.dc.html"))
    run("record", "--doc", "08", "--status", "자체 승인", "--boards", "current", "--commit", head,
        "--reviewed", "--evidence-file", str(proof))
    assert not board_refs.run(project.parent, "08")["changed"]
    assert not plan("--existing")["pass2"]
    run("verify")

    source = Path(root) / "예약.py"
    source.write_text("rooms = 'ABC'")
    run("record", "--doc", "02", "--commit", head, "--status", "자체 승인", "--sources", '["예약.py"]')
    assert not plan("--existing")["why"]
    assert "02" in plan("--existing", "--since", head)["why"]
    assert "02" in run("checkpoint", ok=False)
    source.write_text("rooms = 'ABCD'")
    assert "02" in plan("--existing")["why"]
    source.unlink()
    reverted = plan("--existing")
    assert "02" in reverted["why"] and source.name in reverted["changed_files"]
    run("record", "--doc", "02", "--commit", head, "--status", "자체 승인")
    assert not plan("--existing")["why"]

    record("00", '<td data-doc-status="02"></td><a href="#page-needs">필요한 정보</a>')
    for k in ds.KEYS:
        if not k.startswith("V") and k not in ("00", "02"):
            record(k, "<h1>예약</h1>")
    resume = plan()
    assert not resume["pass1"] and resume["needs"]
    assert len([k for _, keys in resume["pass2"] for k in keys]) == 26
    for _, keys in resume["pass2"]:
        for k in keys:
            approve(k)
    assert not plan()["pass2"] and plan()["needs"]
    assert "needs" in run("verify", ok=False)
    (project / "needs-01.dc.html").write_text("<h1>필요한 정보</h1>")
    result = Path(root) / "needs.json"
    result.write_text(json.dumps({"doc": "needs", "boards": [{"file": "needs-01.dc.html", "title": "needs"}]}))
    proof.write_text(evidence("needs-01.dc.html"))
    run("record", "--doc", "needs", "--status", "자체 승인", "--writer-result", str(result),
        "--commit", head, "--reviewed", "--evidence-file", str(proof))
    assert "관계표" in run("verify", "--complete", ok=False)
    lines = run("deps").splitlines()
    assert len(lines) == 28 and "V01" not in "".join(lines)
    def row(line, tag):
        return "<tr>" + "".join(f"<{tag}>{c}</{tag}>" for c in line.strip("| ").split(" | ")) + "</tr>"
    markup = "<table>" + row(lines[0], "th") + "".join(row(line, "td") for line in lines[2:]) + "</table>"
    path = project / "d00-01.dc.html"
    original = path.read_text()
    path.write_text(original + markup.replace("01 서비스 기획서", "없는 문서", 1))
    assert "관계표" in run("verify", "--complete", ok=False)
    path.write_text(original + markup)
    approve("00")
    assert "--inventory" in run("verify", "--complete", ok=False)
    inventory = Path(root) / "inventory.json"
    inventory.write_text(json.dumps({k: [] for k in ds.check_coverage.COLUMNS}))
    run("verify", "--complete", "--inventory", str(inventory))
    assert not plan()["pass2"] and not plan()["needs"]
    run("record", "--doc", "02", "--status", "자체 승인", "--commit", head)
    assert not plan()["pass2"] and not plan()["needs"]
    record("02", '<h1 id="FN-001">예약 취소</h1>')
    assert plan()["needs"] and plan()["pass2"]
    run("record", "--doc", "02", "--status", "검토 실패", "--note", "오류")
    assert "02" in run("verify", ok=False)
    (project / "needs-01.dc.html").unlink()
    assert plan()["needs"]

print("ok")
