#!/usr/bin/env python3
"""docs_state.py와 build_html.py 자체 검사. python3 test_docs_state.py"""
import contextlib
import io
import json
import os
import re
import subprocess
import tempfile

import build_html
import docs_state as ds
from test_accuracy import evidence

V = [k for k in ds.KEYS if k.startswith("V")]
DEV = [k for k in ds.KEYS if not k.startswith("V")]
assert len(ds.KEYS) == 43 and len(DEV) == 26
assert ds.ORDER[:26] == sorted(DEV) and sorted(ds.ORDER[26:-1]) == sorted(V) and ds.ORDER[-1] == "needs"


def run(root, *argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = ds.main(["--root", root, *argv])
    return rc, buf.getvalue()


def plan(root, *argv):
    rc, out = run(root, "plan", *argv)
    assert rc == 0, out
    return json.loads(out[:out.rindex("PLAN")]), out.strip().splitlines()[-1]


def sh(root, *cmd):
    return subprocess.run(cmd, cwd=root, check=True, capture_output=True, text=True).stdout.strip()


def commit(root, msg):
    sh(root, "git", "add", "-A")
    sh(root, "git", "-c", "user.email=e@x", "-c", "user.name=t", "commit", "-qm", msg)
    return sh(root, "git", "rev-parse", "HEAD")


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def git_repo(root):
    write(os.path.join(root, "src/api.ts"), "a")
    write(os.path.join(root, "src/job.ts"), "a")
    write(os.path.join(root, ds.HISTORY), "# 변경 기록\n")
    sh(root, "git", "init", "-q")
    return commit(root, "seed")


with tempfile.TemporaryDirectory() as root:
    out_dir = os.path.join(root, "docs/project-docs")
    proj = os.path.join(out_dir, "project")
    state_file = os.path.join(out_dir, "docs-state.json")
    seed = git_repo(root)
    assert run(root, "plan")[0] == 2  # 상태 파일 없음
    rc, out = run(root, "init", "--scope", "all")
    assert rc == 0 and "INIT OK" in out and os.path.isdir(proj), out
    st = json.load(open(state_file))
    assert st == {"version": None, "since": None, "since_tag": None, "dir": "docs/project-docs", "scope": "all",
                  "screen_base": seed, "screen_dirty": {},
                  "auto_update": False, "versions": [], "docs": {}}, st
    assert not os.path.exists(os.path.join(root, ".artifact"))

    # 처음: 43개 전부, 1차와 2차가 같다
    p, last = plan(root)
    assert last == "PLAN 43 pass2=43", last
    assert p["pass1"][0] == [1, ["00"]] and p["pass1"][-1] == [13, ["V14", "V15-REV"]]
    assert p["base_commit"] is None and p["changed_files"] == []
    assert p["version"] is None and p["since"] is None and p["since_tag"] is None
    w = dict((x[0], x[1]) for x in p["pass1"])
    assert "01" in w[2] and "02" in w[4] and {"02", "04", "05", "21"} <= ds.affected(["15"])
    assert w[3][-1] == "15" and w[5] == ["03", "16", "22"] and w[6][:4] == ["04", "14", "17", "19"], w

    # scope dev: V 문서가 계획에서 빠진다
    for cmd in ("init", "config"):
        rc, out = run(root, cmd, "--scope", "dev", "--auto-update", "yes")
        assert rc == 2 and "발행" in out and ds.load(out_dir) == st, out
    rc, out = run(root, "config", "--scope", "dev", "--auto-update", "no")
    assert rc == 0 and out.strip().endswith("CONFIG dir=docs/project-docs scope=dev auto_update=no"), out
    p, last = plan(root)
    assert last == "PLAN 26 pass2=26" and not any(k.startswith("V") for k in p["why"]), last
    assert p["pass1"][-1] == [7, ["05"]], p["pass1"][-1]
    assert run(root, "plan", "--only", "V01")[0] == 2
    run(root, "init", "--scope", "all")  # 있으면 설정만 바꾼다
    assert json.load(open(state_file))["auto_update"] is False

    # 2차 검토를 완료한 문서만 대기 목록에서 빠진다
    head = p["head"]
    for k in ds.KEYS:
        f = f"{ds.page_id(k)}-01.dc.html"
        cell = '<td data-doc-status="08">미작성</td><td data-doc-version>초안</td>' if k == "00" else "기록 없음 소유 문서 미작성 미정"
        write(os.path.join(proj, f), cell)
        rc, out = run(root, "record", "--doc", k, "--status", "자체 승인", "--commit", head,
                      "--sources", {"08": "src/api.ts", "23": "src/job.ts"}.get(k, ""),
                      "--boards", json.dumps([{"file": f, "title": k, "h": 900}]))
        assert rc == 0, out
    assert plan(root)[1] == "PLAN 0 pass2=43"
    for k in ds.KEYS:
        run(root, "record", "--doc", k, "--status", "자체 승인", "--reviewed",
            "--evidence", evidence(ds.page_id(k) + "-01.dc.html"))
    assert plan(root)[1] == "PLAN 0 pass2=0" and plan(root)[0]["needs"]
    assert run(root, "config", "--auto-update", "yes")[0] == 0
    assert run(root, "config")[1].strip().endswith("auto_update=yes")
    assert not any("version" in d for d in json.load(open(state_file))["docs"].values())  # 버전 없이 기록하면 버전 칸이 없다

    # 08의 근거 경로가 바뀌면 08과 그 사용처만 다시 쓴다. 2차에는 00이 들어간다
    write(os.path.join(root, "src/api.ts"), "b")
    c1 = commit(root, "api")
    p, _ = plan(root)
    # 태그가 없으면 09의 대상 커밋은 릴리스 갱신(--release)에서만 HEAD로 옮긴다. 평소에는 09와 그 사용처가 번지지 않는다
    dev_why = {"08", "18", "22"}
    assert set(p["why"]) == dev_why | {"V04", "V08", "V05-DS", "V05-DR", "V09", "V12", "V13",
                                       "V15-CHG", "V14", "V15-REV"}, sorted(p["why"])
    release = set(plan(root, "--release")[0]["why"])
    assert release == set(p["why"]) | {"09", "10", "11", "25", "V01", "V06", "V07", "V11"}, sorted(release)
    assert any("00" in w[1] for w in p["pass2"]) and "00" not in p["why"]
    assert p["base_commit"] == head and p["changed_files"] == ["src/api.ts"], p
    run(root, "config", "--scope", "dev")
    assert set(plan(root)[0]["why"]) == dev_why  # 근거 연쇄에도 V가 들어가지 않는다
    run(root, "config", "--scope", "all")
    assert plan(root, "--only", "04")[0]["why"] == {"04": "지정"}
    assert run(root, "plan", "--only", "99")[0] == 2

    # --since도 직접 바뀐 문서와 그 사용처까지 전파한다. 변경 기록은 10과 25의 기본 근거다
    p, last = plan(root, "--since", head)
    assert set(p["why"]) == {"08", "18", "22", "V04", "V05-DS", "V05-DR", "V08", "V09", "V12", "V13",
                             "V15-CHG", "V14", "V15-REV"} and last == "PLAN 13 pass2=14", (p["why"], last)
    write(os.path.join(root, ds.HISTORY), "# 변경 기록\n- 결함 수정\n")
    c2 = commit(root, "history")
    p, _ = plan(root, "--since", c1)
    assert set(p["why"]) == {"10", "25", "V01", "V05-DR", "V07", "V09", "V11", "V12", "V13", "V15-CHG", "V14", "V15-REV"} and p["changed_files"] == [ds.HISTORY], p
    # 커밋하지 않은 변경과 새 파일도 잡는다. 산출물 폴더는 changed_files에서 뺀다
    write(os.path.join(root, "src/job.ts"), "b")
    write(os.path.join(root, "src/new.ts"), "n")
    p, _ = plan(root, "--since", c2)
    assert set(p["why"]) == {"23"} and p["changed_files"] == ["src/job.ts", "src/new.ts"], p
    run(root, "record", "--doc", "23", "--status", "자체 승인", "--commit", c2, "--sources", "src/new.ts")
    assert set(plan(root, "--since", c2)[0]["why"]) == {"23"}  # untracked 파일이 근거
    assert run(root, "plan", "--since", "deadbeef")[0] == 2

    # 캔버스: 페이지 44개면 경고만 하고 쓴다, 보드가 줄면 파일과 항목이 함께 빠진다
    rc, out = run(root, "canvas", "--title", "T")
    assert rc == 0 and "WARN" in out and out.strip().endswith("CANVAS OK boards=43 pages=43"), out
    two = [{"file": "d04-01.dc.html", "title": "a", "h": 900}, {"file": "d04-02.dc.html", "title": "b", "h": 500}]
    run(root, "record", "--doc", "04", "--status", "자체 승인", "--boards", json.dumps(two))
    run(root, "canvas")
    c = json.load(open(os.path.join(proj, "canvas.json")))
    assert c["boards"]["d04-02.dc.html"]["x"] == 1360 and c["boards"]["d04-02.dc.html"]["page"] == "d04"
    assert [p_["id"] for p_ in c["pages"]][:3] == ["d00", "d01", "d02"] and c["pages"][25]["id"] == "d25"
    run(root, "record", "--doc", "04", "--status", "자체 승인", "--boards", json.dumps(two[1:]))
    run(root, "canvas")
    c = json.load(open(os.path.join(proj, "canvas.json")))
    assert "d04-01.dc.html" not in c["boards"] and "d04-01.dc.html" not in c["order"]
    assert not os.path.exists(os.path.join(proj, "d04-01.dc.html"))
    assert c["boards"]["d04-02.dc.html"]["x"] == 0

    # 작성 상태 칸과 집계. scope dev면 V 문서가 집계에서 빠진다
    run(root, "record", "--doc", "08", "--status", "검토 실패", "--note", "링크 2건")
    assert run(root, "stamp")[1].strip() == "STAMP OK cells=1"
    assert "검토 실패: 링크 2건</td><td data-doc-version>초안</td>" in open(os.path.join(proj, "d00-01.dc.html")).read()  # 버전 칸은 그대로
    out = run(root, "report")[1]
    assert out.startswith("| 문서 |") and "| 08 API 명세서 | 검토 실패 | 2 | 1 | 링크 2건 |" in out, out
    assert "| V05 설계 검토 기록 |" in out and "| 25 릴리스 노트 |" in out
    run(root, "config", "--scope", "dev")
    out = run(root, "report")[1]
    assert "| V0" not in out and "| 25 릴리스 노트 |" in out, out

    # lint: 보드 형식과 canvas.json
    rc, out = run(root, "lint")
    assert rc == 1 and "support.js 줄 없음" in out and "LINT FAIL" in out, out
with tempfile.TemporaryDirectory() as root:
    proj = os.path.join(root, "docs/project-docs/project")
    git_repo(root)
    run(root, "init", "--scope", "dev")
    ok = '<script src="./support.js"></script><x-dc><h1>a</h1></x-dc><script type="text/x-dc" data-dc-script></script>'
    write(os.path.join(proj, "d00-01.dc.html"), ok)
    write(os.path.join(proj, "canvas.json"), json.dumps({"boards": {"d00-01.dc.html": {}}, "order": ["d00-01.dc.html"]}))
    assert run(root, "lint")[1].strip() == "LINT OK problems=0"
    write(os.path.join(proj, "d00-01.dc.html"), ok.replace(" data-dc-script", ""))
    write(os.path.join(proj, "a b.dc.html"), ok)
    write(os.path.join(proj, "canvas.json"), json.dumps({"boards": {"d00-01.dc.html": {}, "gone.dc.html": {}}, "order": ["d00-01.dc.html"]}))
    rc, out = run(root, "lint")
    assert rc == 1 and out.strip().endswith("LINT FAIL problems=5"), out  # 스크립트 없음, 이름 규칙, 위치 없음, 파일 없음, order 불일치
    write(os.path.join(proj, "canvas.json"), "{")
    assert run(root, "lint")[0] == 1


# 버전 체크포인트: init --version, 동결, 새 버전 계획, 버전 칸, 동결본 거부, 인덱스 링크
with tempfile.TemporaryDirectory() as root:
    out_dir = os.path.join(root, "docs/project-docs")
    proj = os.path.join(out_dir, "project")
    state_file = os.path.join(out_dir, "docs-state.json")
    head = git_repo(root)
    rc, out = run(root, "init", "--scope", "dev", "--version", "v1")
    assert rc == 0 and out.strip().endswith("version=v1"), out
    st = json.load(open(state_file))
    assert st["version"] == "v1" and st["since"] == head and st["versions"] == [], st
    for k in DEV:
        f = f"{ds.page_id(k)}-01.dc.html"
        cell = '<td data-doc-status="08">미작성</td>' if k == "00" else ""
        body = cell + '<table><tr><td data-doc-version>v1</td></tr></table>'
        if k == "09":
            body = '<tr id="123abc"></tr><td data-doc-version>v1</td>'
        write(os.path.join(proj, f), body)
        run(root, "record", "--doc", k, "--status", "자체 승인", "--reviewed", "--evidence", evidence(f),
            "--commit", head, "--boards", json.dumps([{"file": f, "title": k, "h": 900}]))
    assert json.load(open(state_file))["docs"]["08"]["version"] == "v1"
    p, last = plan(root)
    assert last == "PLAN 0 pass2=0" and p["version"] == "v1" and p["since"] == head, (last, p)
    run(root, "canvas")
    with contextlib.redirect_stdout(io.StringIO()):
        assert build_html.main(["--out", out_dir]) == 0
    rc, out = run(root, "checkpoint")
    assert rc == 0 and out.strip() == f"CHECKPOINT OK frozen=v1 dir=versions/v1 current=v2 since={head[:7]}", out
    v1 = os.path.join(out_dir, "versions/v1")
    assert os.path.isfile(os.path.join(v1, "project/d08-01.dc.html")) and os.path.isfile(os.path.join(v1, "html/index.html"))
    fz = json.load(open(os.path.join(v1, "docs-state.json")))
    assert fz["frozen"] is True and fz["version"] == "v1" and "versions" in fz and not fz["versions"], fz
    st = json.load(open(state_file))
    assert st["version"] == "v2" and st["since"] == head and st["since_tag"] is None and "frozen" not in st, st
    assert st["versions"] == [{"version": "v1", "since": head, "until": head, "until_tag": None,
                               "date": st["versions"][0]["date"], "dir": "versions/v1"}], st["versions"]
    # 같은 이름으로 다시 하거나 동결 폴더가 이미 있으면 실패하고 아무것도 바꾸지 않는다
    before = open(state_file).read()
    assert run(root, "checkpoint", "--version", "v2")[0] == 2
    assert run(root, "checkpoint", "--version", "v1")[0] == 2
    os.makedirs(os.path.join(out_dir, "versions/v2"))
    rc, out = run(root, "checkpoint")
    assert rc == 2 and "덮어쓰지 않는다" in out and os.listdir(os.path.join(out_dir, "versions/v2")) == [], out
    os.rmdir(os.path.join(out_dir, "versions/v2"))
    assert open(state_file).read() == before
    assert run(root, "config")[1].strip().endswith("version=v2")
    # 새 버전 계획: 00, 09, 10, 11, 25만 "버전 시작", 사용처로 번지지 않는다
    p, last = plan(root)
    assert p["why"] == {k: "버전 시작" for k in ("00", "09", "10", "11", "25")} and last == "PLAN 5 pass2=5", (p["why"], last)
    assert p["version"] == "v2" and p["since"] == head
    # 이전 릴리스의 커밋은 동결본에 남는다. 같은 버전 안의 기록은 지울 수 없다.
    prev = os.path.join(root, "prev.txt")
    write(os.path.join(proj, "d09-01.dc.html"), '<td data-doc-version>v1</td>')
    write(prev, 'id="123abc"')
    assert run(root, "check", "--doc", "09", "--prev", prev)[0] == 0
    write(prev, 'id="456def"')
    assert run(root, "check", "--doc", "09", "--prev", prev)[0] == 1
    # stamp: 버전 칸은 그 문서를 마지막으로 쓴 버전이다. 다시 쓰지 않은 문서는 v1으로 남는다
    rc, out = run(root, "stamp")
    assert rc == 0 and out.strip() == f"STAMP OK cells=1 versions={len(DEV)}", out
    assert "<td data-doc-version>v1</td>" in open(os.path.join(proj, "d08-01.dc.html")).read()
    # 영향 없음으로 기준 커밋만 올린 기록은 버전을 올리지 않는다
    run(root, "record", "--doc", "08", "--status", "자체 승인", "--commit", head)
    assert json.load(open(state_file))["docs"]["08"]["version"] == "v1"
    for k in ("00", "09", "10", "11", "25"):
        f = f"{ds.page_id(k)}-01.dc.html"
        run(root, "record", "--doc", k, "--status", "자체 승인", "--reviewed", "--evidence", evidence(f),
            "--commit", head, "--boards", json.dumps([{"file": f, "title": k, "h": 900}]))
    run(root, "stamp")
    assert "<td data-doc-version>v2</td>" in open(os.path.join(proj, "d10-01.dc.html")).read()
    assert "<td data-doc-version>v1</td>" in open(os.path.join(proj, "d08-01.dc.html")).read()
    assert "<td data-doc-version>v1</td>" in open(os.path.join(v1, "project/d10-01.dc.html")).read()  # 동결본은 그대로
    # 11의 내용이 바뀐 뒤에는 개발 테스트 기준도 다시 검토해야 한다.
    assert plan(root)[0]["pass2"] == [[5, ["22"]]], plan(root)
    run(root, "record", "--doc", "22", "--status", "자체 승인", "--reviewed", "--evidence", evidence("d22-01.dc.html"))
    assert plan(root)[1] == "PLAN 0 pass2=0"
    assert run(root, "report")[1].splitlines()[0] == f"버전: v2 (since {head[:7]}, 이전: v1)"
    # 동결본은 고치지 않는다
    for argv in (["record", "--doc", "08", "--status", "자체 승인"], ["plan"], ["stamp"], ["canvas"], ["check", "--doc", "08"], ["checkpoint"]):
        rc, out = run(root, "--out", "docs/project-docs/versions/v1", *argv)
        assert rc == 2 and "동결된 버전은 고치지 않는다" in out, (argv, out)
    with contextlib.redirect_stdout(io.StringIO()):
        assert build_html.main(["--out", v1]) == 2
        assert build_html.main(["--out", out_dir]) == 0
    idx = open(os.path.join(out_dir, "html/index.html"), encoding="utf-8").read()
    assert '현재 버전 v2, 이전 버전: <a href="../versions/v1/html/index.html">v1</a>' in idx, idx
    idx1 = open(os.path.join(v1, "html/index.html"), encoding="utf-8").read()
    assert '<p class="pd-ver">현재 버전 v1</p>' in idx1 and "versions/" not in idx1, idx1  # 동결 때 복사한 그대로

# 버전 없는 세트에 checkpoint: v1으로 동결하고 v2로 잇는다. --at 태그는 since_tag와 until_tag가 된다
with tempfile.TemporaryDirectory() as root:
    out_dir = os.path.join(root, "docs/project-docs")
    head = git_repo(root)
    sh(root, "git", "tag", "r1")
    write(os.path.join(root, "src/api.ts"), "b")
    next_head = commit(root, "api")
    run(root, "init", "--scope", "dev")
    proj = os.path.join(out_dir, "project")
    header = "<table><thead><tr><th>항목</th><th>값</th></tr></thead><tbody>" + "".join(f"<tr><th>{name}</th><td>값</td></tr>" for name in
                                        ("문서 번호", "기준 릴리스 태그", "기준 커밋", "근거 문서", "사용처")) + "</tbody></table>"
    for k, text in [("00", '<td data-doc-status="08"></td><td data-doc-base="08"></td>'), ("08", header),
                    ("09", "<table><tr><th>문서 번호</th><td>LN-09</td></tr></table>")]:
        f = f"d{k}-01.dc.html"
        write(os.path.join(proj, f), text)
        run(root, "record", "--doc", k, "--status", "자체 승인", "--reviewed", "--evidence", evidence(f),
            "--commit", head, "--boards", json.dumps([{"file": f, "title": k, "h": 900}]))
    # written이 없던 상태 파일에서도 영향 없음 기록은 마지막 작성 기준을 보존한다
    st = ds.load(out_dir)
    del st["docs"]["08"]["written"]
    st["docs"]["08"]["version"] = None
    ds.save(out_dir, st)
    run(root, "record", "--doc", "08", "--status", "자체 승인", "--commit", next_head,
        "--reviewed", "--evidence", evidence("d08-01.dc.html"))
    assert run(root, "stamp")[0] == 0
    assert '<td data-doc-base="08">r1</td>' in open(os.path.join(proj, "d00-01.dc.html")).read()
    assert '<td data-doc-status="08">자동 검토 통과</td>' in open(os.path.join(proj, "d00-01.dc.html")).read()
    assert run(root, "checkpoint", "--at", "nope")[0] == 2
    rc, out = run(root, "checkpoint", "--at", "r1")
    assert rc == 0 and out.strip() == f"CHECKPOINT OK frozen=v1 dir=versions/v1 current=v2 since={head[:7]}", out
    st = json.load(open(os.path.join(out_dir, "docs-state.json")))
    assert st["version"] == "v2" and st["since_tag"] == "r1" and st["versions"][0]["until_tag"] == "r1" and st["versions"][0]["since"] is None, st
    assert os.path.isdir(os.path.join(out_dir, "versions/v1/project")) and not os.path.exists(os.path.join(out_dir, "versions/v1/html"))
    assert st["docs"]["08"]["version"] == "v1"
    assert run(root, "stamp")[0] == 0 and run(root, "stamp")[0] == 0
    current = open(os.path.join(proj, "d08-01.dc.html")).read()
    assert current.count("data-doc-version") == 1 and '<td data-doc-version>v1</td></tr><tr><th>기준 릴리스 태그' in current
    assert '<td data-doc-version>v1</td>' in open(os.path.join(proj, "d09-01.dc.html")).read()
    assert open(os.path.join(out_dir, "versions/v1/project/d08-01.dc.html")).read() == header
    assert run(root, "report")[1].splitlines()[0] == f"버전: v2 (since {head[:7]}, 이전: v1)"

# ID 형식: 명세 표의 새 ID가 그 소유 문서의 형식에만 맞는다
for ex, owner in {"GOAL-001": "15", "KPI-001": "15", "NAV-001": "16", "UF-001": "17", "SEQ-001": "18", "STM-001": "19",
                  "IF-001": "20", "NFR-001": "21", "DT-001": "22", "JOB-001": "23", "MIG-001": "24", "LN-25": "00"}.items():
    assert ds.id_owner(ex) == owner, (ex, ds.id_owner(ex))
assert set(ds.ID_FMT) == set(ds.KEYS) and "25" in ds.RAW
# references/docs.md가 있으면 그 표의 예시도 맞춘다
md_path = os.path.join(os.path.dirname(os.path.abspath(ds.__file__)), "..", "references", "docs.md")
if os.path.isfile(md_path):
    md = open(md_path, encoding="utf-8").read()
    names = {ds.page_name(k): k for k in ds.KEYS}
    rows = [r for r in md[md.index("## ID 소유 규칙"):md.index("## 00\n")].splitlines() if r.startswith("| ") and "`" in r]
    assert len(rows) >= 41, len(rows)
    for r in rows:
        owner = names[r.split("|")[2].strip()]
        for ex in re.findall(r"`([^`]+)`", r.split("|")[4]):
            assert ds.id_owner(ex) == owner, (ex, owner, ds.id_owner(ex))

# check: 기계 검토 기준
with tempfile.TemporaryDirectory() as root:
    proj = os.path.join(root, "docs/project-docs/project")
    git_repo(root)
    write(os.path.join(root, ".env"), "JWT_SECRET=supersecretvalue123\n")
    run(root, "init", "--scope", "all")
    head = '<script src="./support.js"></script><x-dc>'
    write(os.path.join(proj, "d02-01.dc.html"), head + '<tr id="FN-001"><td>로그인</td></tr></x-dc>')
    run(root, "record", "--doc", "02", "--status", "자체 승인", "--boards", '[{"file":"d02-01.dc.html","title":"a","h":1}]')
    good = head + ('<div data-screen="SCR-001"><h2 id="SCR-001">SCR-001</h2><span data-n="1">1</span><li data-desc="1">로그인 폼</li>'
                   '<a href="#artboard-d02-01">FN-001</a><td><code>제목 (80자 이하)</code></td><a href="#page-needs">정보</a>'
                   '<a href="https://example.com/guide">안내</a></div></x-dc>')
    write(os.path.join(proj, "d04-01.dc.html"), good)
    rc, out = run(root, "check", "--doc", "04", "--files", "d04-01.dc.html")
    assert rc == 0 and out.strip().endswith("CHECK PASS 04 problems=0"), out
    bad = head + ('<h2 id="FN-002">x</h2><h2 id="S-1">x</h2><span data-n="1"></span><span data-n="2"></span><li data-desc="1"></li>'
                  '<a href="#artboard-d02-01">FN-009</a><a href="#artboard-nope">FN-001</a><a href="#page-d08">08</a>'
                  '<td>입력 (필수)</td><p>로그인한다. 목록으로 간다.</p><td>supersecretvalue123</td>'
                  '<th>참조됨</th><td><code>apps/web/src/app/login/page.tsx</code></td><th>요청자</th><th>관련 이슈와 PR</th><td>리뷰 기록을 조회하지 못함</td></x-dc>')
    write(os.path.join(proj, "d04-01.dc.html"), bad)
    write(os.path.join(root, "prev.txt"), 'id="SCR-001"\nid="S-OLD"\n')
    rc, out = run(root, "check", "--doc", "04", "--files", "d04-01.dc.html", "--prev", os.path.join(root, "prev.txt"))
    rules = [l.split()[1] for l in out.splitlines() if l.startswith("FAIL ")]
    assert rc == 1 and sorted(set(rules)) == sorted(["ID변경", "ID형식", "괄호", "남의ID", "링크", "번호짝", "가독성", "서술형", "시크릿", "코드위치", "공식문서"]), out
    assert rules.count("링크") == 3 and rules.count("ID변경") == 2, out  # 대상 id 없음, 보드 없음, 페이지 없음 / SCR-001, S-OLD
    # 조각 링크만 쓴다. 캔버스 URL, 상대 경로, 다른 조각은 막는다. 외부 http 링크는 통과
    links = ('<a href="https://claude.ai/x#artboard-d02-01">FN-001</a><a href="u#artboard-d02-01">FN-001</a>'
             '<a href="d02.html">02</a><a href="#top">위로</a><a href="https://example.com">외부</a><a href="#artboard-d02-01">FN-001</a>')
    write(os.path.join(proj, "d04-01.dc.html"), head + links + "</x-dc>")
    rc, out = run(root, "check", "--doc", "04", "--files", "d04-01.dc.html")
    fails = [l for l in out.splitlines() if l.startswith("FAIL ")]
    assert rc == 1 and len(fails) == 3 and all(l.split()[1] == "링크" and "조각 링크" in l for l in fails), out
    # 부제와 그림 설명 단락. data-note 각주는 허용
    sub = head + ('<h1>주문</h1><p>주문 화면을 설명한다</p><section><h2>결제</h2>\n<p>결제 흐름</p></section>'
                  '<h2>회원</h2><table><tr><td>a</td></tr></table><p data-note>표 각주</p>'
                  '<p>흐름도 설명</p><svg><path d="M0 0"/></svg><figure><svg></svg></figure><p>그림 아래 설명</p>'
                  '<h2>게시판</h2><p data-note>각주</p></x-dc>')
    write(os.path.join(proj, "d04-01.dc.html"), sub)
    rc, out = run(root, "check", "--doc", "04", "--files", "d04-01.dc.html")
    rules = [l.split()[1] for l in out.splitlines() if l.startswith("FAIL ")]
    assert rc == 1 and rules.count("부제") == 2 and rules.count("그림설명") == 2 and len(rules) == 4, out
    # 수행자 칸: 시험 실행 기록(V07, V09, V11)만 빈 칸으로 허용
    write(os.path.join(proj, "v09-01.dc.html"), head + '<table><tr><th>TC ID</th><th>수행자</th><th>일자</th></tr></table></x-dc>')
    rc, out = run(root, "check", "--doc", "V09", "--files", "v09-01.dc.html")
    assert "가독성" not in out, out
    write(os.path.join(proj, "d04-01.dc.html"), head + '<table><tr><th>수행자</th></tr></table></x-dc>')
    rc, out = run(root, "check", "--doc", "04", "--files", "d04-01.dc.html")
    assert rc == 1 and "FAIL 가독성" in out, out
    # 아직 없는 소유 문서: "미작성" 글자는 FAIL, data-unowned span은 통과
    write(os.path.join(proj, "d04-01.dc.html"), head + '<table><tr><td>결제 소유 문서 미작성</td><td><span data-unowned="02">주문 취소</span></td></tr></table></x-dc>')
    rc, out = run(root, "check", "--doc", "04", "--files", "d04-01.dc.html")
    rules = [l.split()[1] for l in out.splitlines() if l.startswith("FAIL ")]
    assert rc == 1 and rules == ["공식문서"], out
    # 05: 04의 화면마다 시안 보드
    write(os.path.join(proj, "d04-01.dc.html"), good.replace("</div>", '</div><h2 id="SCR-002">b</h2>'))
    run(root, "record", "--doc", "04", "--status", "자체 승인", "--boards", '[{"file":"d04-01.dc.html","title":"a","h":1}]')
    write(os.path.join(proj, "d05-01.dc.html"), head + '<div data-screen="SCR-001"><h2 id="CMP-001">버튼</h2></div></x-dc>')
    rc, out = run(root, "check", "--doc", "05", "--files", "d05-01.dc.html")
    assert rc == 1 and "시안 0/2" in out and "SCR-001" in out and "SCR-002" in out, out
    # 보조 앵커가 남의 ID를 대신하면 잡는다. RAW ID(커밋) 링크도 대상 보드에 그 id가 있어야 한다
    write(os.path.join(proj, "d09-01.dc.html"), head + '<h2>a</h2></x-dc>')
    write(os.path.join(proj, "d09-02.dc.html"), head + '<tr id="89a4237"><td>c</td></tr></x-dc>')
    run(root, "record", "--doc", "09", "--status", "자체 승인", "--boards",
        '[{"file":"d09-01.dc.html","title":"a","h":1},{"file":"d09-02.dc.html","title":"b","h":1}]')
    write(os.path.join(proj, "d04-01.dc.html"), head + '<h2 id="fn-login">x</h2><a href="#artboard-d09-01">89a4237</a></x-dc>')
    rc, out = run(root, "check", "--doc", "04", "--files", "d04-01.dc.html")
    assert rc == 1 and "fn-login" in out and "89a4237 링크" in out, out
    # --note 없이 기록해도 남은 지적이 지워지지 않는다
    run(root, "record", "--doc", "04", "--status", "검토 실패", "--note", "지적 2건")
    run(root, "record", "--doc", "04", "--status", "검토 실패", "--boards", '[{"file":"d04-01.dc.html","title":"a","h":1}]')
    assert json.load(open(os.path.join(root, "docs/project-docs/docs-state.json")))["docs"]["04"]["note"] == "지적 2건"
    run(root, "config", "--scope", "all")
    out = run(root, "deps")[1]
    assert "| 15 PRD | 01 서비스 기획서 |" in out
    assert "| 02 기능 정의서 | 01 서비스 기획서, 15 PRD |" in out and out.count("\n| ") == 43, out
    assert "| 04 스토리보드 | 01 서비스 기획서, 02 기능 정의서, 03 정책 정의서, 16 IA 정보구조도 |" in out, out

# build_html: 페이지마다 html, 보드 카드, 링크 바꾸기, 스크립트 제거
with tempfile.TemporaryDirectory() as out_dir:
    proj = os.path.join(out_dir, "project")
    board = ('<!doctype html><html><head><script src="./support.js"></script></head><body><x-dc>'
             '<helmet><style>.t{color:red}</style></helmet><main>{}</main></x-dc>'
             '<script type="text/x-dc" data-dc-script>class Component extends DCLogic {{}}</script></body></html>')
    write(os.path.join(proj, "d00-01.dc.html"), board.replace("{}", '<a href="#artboard-d02-01">FN-001</a><a href="#page-d02">02</a>'
                                                              '<a href="#artboard-d00-02">아래</a><a href="#page-needs">정보</a>'))
    write(os.path.join(proj, "d00-02.dc.html"), board.replace("{}", "<h1>둘째</h1>"))
    write(os.path.join(proj, "d02-01.dc.html"), board.replace("{}", '<a href="#artboard-d00-02">맵</a>'))
    write(os.path.join(proj, "canvas.json"), json.dumps({"title": "T", "pages": [{"id": "d00", "name": "00 문서 맵"}, {"id": "d02", "name": "02 기능 정의서"}],
        "boards": {"d00-02.dc.html": {"page": "d00", "x": 1360, "y": 0}, "d00-01.dc.html": {"page": "d00", "x": 0, "y": 0},
                   "d02-01.dc.html": {"page": "d02", "x": 0, "y": 0}}, "order": []}))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        assert build_html.main(["--out", out_dir]) == 1
    assert "BUILD FAIL 링크 d00-01.dc.html #page-needs" in buf.getvalue()
    first = os.path.join(proj, "d00-01.dc.html")
    write(first, open(first).read().replace('<a href="#page-needs">정보</a>', '정보'))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        assert build_html.main(["--out", out_dir]) == 0
    assert buf.getvalue().strip() == "BUILD OK pages=2 boards=3", buf.getvalue()
    assert not os.path.exists(os.path.join(out_dir, "html/d00.html"))
    h0 = open(os.path.join(out_dir, "html/d00-문서-맵.html"), encoding="utf-8").read()
    assert 'href="d02-기능-정의서.html#artboard-d02-01"' in h0 and 'href="d02-기능-정의서.html"' in h0 and 'href="#artboard-d00-02"' in h0, h0
    assert 'href="#page-needs"' not in h0
    assert h0.index('id="artboard-d00-01"') < h0.index('id="artboard-d00-02"') and ".t{color:red}" in h0
    assert "<script" not in h0 and "support.js" not in h0 and "DCLogic" not in h0
    assert 'href="index.html"' in h0 and "margin:40px auto" in h0 and "width:1280px" in h0
    assert 'href="d00-문서-맵.html#artboard-d00-02"' in open(os.path.join(out_dir, "html/d02-기능-정의서.html"), encoding="utf-8").read()
    idx = open(os.path.join(out_dir, "html/index.html"), encoding="utf-8").read()
    assert idx.index('href="d00-문서-맵.html"') < idx.index('href="d02-기능-정의서.html"') and "00 문서 맵" in idx
# sources: 쉼표가 든 근거는 JSON 배열로 받고, 괄호 안 쉼표가 든 쉼표 목록은 거부한다. 00의 기준 칸은 쓴 커밋의 태그다
with tempfile.TemporaryDirectory() as root:
    proj = os.path.join(root, "docs/project-docs/project")
    state_file = os.path.join(root, "docs/project-docs/docs-state.json")
    head = git_repo(root)
    subprocess.run(["git", "-C", root, "tag", "v9.0.0"], check=True)
    run(root, "init", "--scope", "dev")
    src = ["git log (a..b, v1.2.0)", "src/x.ts"]
    rc, out = run(root, "record", "--doc", "09", "--status", "검토 중", "--commit", head, "--sources", json.dumps(src),
                  "--boards", json.dumps([{"file": "d09-01.dc.html", "title": "09", "h": 900}]))
    assert rc == 0 and json.load(open(state_file))["docs"]["09"]["sources"] == src, out
    rc, out = run(root, "record", "--doc", "09", "--status", "검토 중", "--sources", "git log (a..b, v1.2.0),src/x.ts")
    assert rc == 2 and "JSON 배열" in out, out
    assert run(root, "record", "--doc", "08", "--status", "검토 중", "--sources", '["src/a.ts",]')[0] == 2
    assert run(root, "record", "--doc", "08", "--status", "검토 중", "--sources", "src/a.ts, src/b.ts")[0] == 0
    assert json.load(open(state_file))["docs"]["08"]["sources"] == ["src/a.ts", "src/b.ts"]
    write(os.path.join(proj, "Main.dc.html"), '<td data-doc-status="09">x</td><td data-doc-base="09">x</td><td data-doc-base="08">x</td>')
    run(root, "record", "--doc", "00", "--status", "검토 중", "--boards", json.dumps([{"file": "Main.dc.html", "title": "00", "h": 900}]))
    run(root, "stamp")
    m = open(os.path.join(proj, "Main.dc.html")).read()
    assert '<td data-doc-base="09">v9.0.0</td>' in m and '<td data-doc-base="08">기록 없음</td>' in m, m
# 이슈 번호는 문서 번호와 모양이 같아도 문서 맵의 실제 ID와 구별한다.
with tempfile.TemporaryDirectory() as root:
    proj = os.path.join(root, "docs/project-docs/project")
    run(root, "init", "--scope", "dev")
    write(os.path.join(proj, "Main.dc.html"), '<tr id="SHD-12"></tr>')
    run(root, "record", "--doc", "00", "--status", "검토 중", "--boards", '[{"file":"Main.dc.html"}]')
    for issue, expected in (("SHOP-12", 0), ("SHD-12", 1)):
        write(os.path.join(proj, "d10-01.dc.html"), f'<tr id="{issue}"></tr>')
        rc, out = run(root, "check", "--doc", "10", "--files", "d10-01.dc.html")
        assert rc == expected, out
assert ds.id_owner("DEP-V01") == "13" and ds.id_owner("SHOP-V01") == "00"
print("ok")
