#!/usr/bin/env python3
"""docs_state.py 자체 검사. python3 test_docs_state.py"""
import contextlib
import io
import json
import os
import subprocess
import tempfile

import docs_state as ds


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
    subprocess.run(cmd, cwd=root, check=True, capture_output=True)


with tempfile.TemporaryDirectory() as root:
    proj = os.path.join(root, "docs/artifacts/x/project")
    os.makedirs(proj)
    os.makedirs(os.path.join(root, ".artifact"))
    os.makedirs(os.path.join(root, "src"))
    with open(os.path.join(root, ".artifact/manifest.json"), "w") as f:
        json.dump({"version": 1, "artifacts": [{"id": "x", "url": "u", "title": "t", "dir": "docs/artifacts/x",
                                                "baseline": {"synced_at": None, "files": {}}}]}, f)
    open(os.path.join(root, "src/api.ts"), "w").write("a")
    sh(root, "git", "init", "-q")
    sh(root, "git", "-c", "user.email=e@x", "-c", "user.name=t", "commit", "-qm", "seed", "--allow-empty")
    assert run(root, "plan")[0] == 2  # 상태 파일 없음
    assert run(root, "init", "--id", "x")[0] == 0

    # 처음: 32개 전부, 1차와 2차가 같다
    p, last = plan(root)
    assert last == "PLAN 32 pass2=32", last
    assert p["pass1"][0] == [1, ["00"]] and p["pass1"][-1] == [13, ["V14", "V15-REV"]]

    # 전부 기록하면 할 일이 없다
    head = p["head"]
    for k in ds.KEYS:
        f = f"{ds.page_id(k)}-01.dc.html"
        cell = '<td data-doc-status="08">미작성</td>' if k == "00" else "기록 없음 소유 문서 미작성 미정"
        open(os.path.join(proj, f), "w").write(cell)
        rc, out = run(root, "record", "--doc", k, "--status", "자체 승인", "--commit", head,
                      "--sources", "src/api.ts" if k == "08" else "",
                      "--boards", json.dumps([{"file": f, "title": k, "h": 900}]))
        assert rc == 0, out
    assert plan(root)[1] == "PLAN 0 pass2=0"

    # 08의 근거 경로가 바뀌면 08과 그 사용처만 다시 쓴다. 2차에는 00이 들어간다
    open(os.path.join(root, "src/api.ts"), "w").write("b")
    sh(root, "git", "add", "-A")
    sh(root, "git", "-c", "user.email=e@x", "-c", "user.name=t", "commit", "-qm", "api")
    p, _ = plan(root)
    assert set(p["why"]) == {"09", "10", "11", "08", "V01", "V11", "V05-DS", "V05-DR", "V06", "V07", "V09", "V12", "V13",
                             "V15-CHG", "V14", "V15-REV"}, sorted(p["why"])  # 태그가 없어 09도 대상 커밋이 바뀐다
    assert any("00" in w[1] for w in p["pass2"]) and "00" not in p["why"]
    assert plan(root, "--only", "04")[0]["why"] == {"04": "지정"}
    assert run(root, "plan", "--only", "99")[0] == 2

    # 캔버스: 페이지 32개, 보드가 줄면 파일과 항목이 함께 빠진다
    assert run(root, "canvas", "--title", "T")[1].strip() == "CANVAS OK boards=32 pages=32"
    two = [{"file": "d04-01.dc.html", "title": "a", "h": 900}, {"file": "d04-02.dc.html", "title": "b", "h": 500}]
    run(root, "record", "--doc", "04", "--status", "자체 승인", "--boards", json.dumps(two))
    run(root, "canvas")
    c = json.load(open(os.path.join(proj, "canvas.json")))
    assert c["boards"]["d04-02.dc.html"]["x"] == 1360 and c["boards"]["d04-02.dc.html"]["page"] == "d04"
    run(root, "record", "--doc", "04", "--status", "자체 승인", "--boards", json.dumps(two[1:]))
    run(root, "canvas")
    c = json.load(open(os.path.join(proj, "canvas.json")))
    assert "d04-01.dc.html" not in c["boards"] and "d04-01.dc.html" not in c["order"]
    assert not os.path.exists(os.path.join(proj, "d04-01.dc.html"))
    assert c["boards"]["d04-02.dc.html"]["x"] == 0

    # 작성 상태 칸과 집계
    run(root, "record", "--doc", "08", "--status", "검토 실패", "--note", "링크 2건")
    assert run(root, "stamp")[1].strip() == "STAMP OK cells=1"
    assert "검토 실패: 링크 2건</td>" in open(os.path.join(proj, "d00-01.dc.html")).read()
    out = run(root, "report")[1]
    assert "| 08 API 명세서 | 검토 실패 | 2 | 1 | 링크 2건 |" in out, out
    assert "| V05 설계 검토 기록 |" in out


# ID 형식: docs.md 표의 예시가 그 소유 문서의 형식에만 맞는다
md = open(os.path.join(os.path.dirname(os.path.abspath(ds.__file__)), "..", "references", "docs.md"), encoding="utf-8").read()
names = {ds.page_name(k): k for k in ds.KEYS}
rows = [r for r in md[md.index("## ID 소유 규칙"):md.index("## 00\n")].splitlines() if r.startswith("| ") and "`" in r]
assert len(rows) >= 30, len(rows)
for r in rows:
    owner = names[r.split("|")[2].strip()]
    for ex in __import__("re").findall(r"`([^`]+)`", r.split("|")[4]):
        assert ds.id_owner(ex) == owner, (ex, owner, ds.id_owner(ex))
assert set(ds.ID_FMT) == set(ds.KEYS)

# check: 기계 검토 기준
with tempfile.TemporaryDirectory() as root:
    proj = os.path.join(root, "docs/artifacts/x/project")
    os.makedirs(proj)
    os.makedirs(os.path.join(root, ".artifact"))
    with open(os.path.join(root, ".artifact/manifest.json"), "w") as f:
        json.dump({"version": 1, "artifacts": [{"id": "x", "url": "u", "title": "t", "dir": "docs/artifacts/x"}]}, f)
    open(os.path.join(root, ".env"), "w").write("JWT_SECRET=supersecretvalue123\n")
    run(root, "init", "--id", "x")
    head = '<script src="./support.js"></script><x-dc>'
    open(os.path.join(proj, "d02-01.dc.html"), "w").write(head + '<tr id="FN-001"><td>로그인</td></tr></x-dc>')
    run(root, "record", "--doc", "02", "--status", "자체 승인", "--boards", '[{"file":"d02-01.dc.html","title":"a","h":1}]')
    good = head + ('<div data-screen="SCR-001"><h2 id="SCR-001">SCR-001</h2><span data-n="1">1</span><li data-desc="1">로그인 폼</li>'
                   '<a href="u#artboard-d02-01">FN-001</a><td><code>제목 (80자 이하)</code></td><a href="u#page-needs">정보</a></div></x-dc>')
    open(os.path.join(proj, "d04-01.dc.html"), "w").write(good)
    rc, out = run(root, "check", "--doc", "04", "--files", "d04-01.dc.html")
    assert rc == 0 and out.strip().endswith("CHECK PASS 04 problems=0"), out
    bad = head + ('<h2 id="FN-002">x</h2><h2 id="S-1">x</h2><span data-n="1"></span><span data-n="2"></span><li data-desc="1"></li>'
                  '<a href="u#artboard-d02-01">FN-009</a><a href="u#artboard-nope">FN-001</a><a href="u#page-d08">08</a>'
                  '<td>입력 (필수)</td><p>로그인한다. 목록으로 간다.</p><td>supersecretvalue123</td>'
                  '<th>참조됨</th><td><code>apps/web/src/app/login/page.tsx</code></td><th>요청자</th><th>관련 이슈와 PR</th><td>리뷰 기록을 조회하지 못함</td></x-dc>')
    open(os.path.join(proj, "d04-01.dc.html"), "w").write(bad)
    open(os.path.join(root, "prev.txt"), "w").write('id="SCR-001"\nid="S-OLD"\n')
    rc, out = run(root, "check", "--doc", "04", "--files", "d04-01.dc.html", "--prev", os.path.join(root, "prev.txt"))
    rules = [l.split()[1] for l in out.splitlines() if l.startswith("FAIL ")]
    assert rc == 1 and sorted(set(rules)) == sorted(["ID변경", "ID형식", "괄호", "남의ID", "링크", "번호짝", "가독성", "서술형", "시크릿", "코드위치", "공식문서"]), out
    assert rules.count("링크") == 3 and rules.count("ID변경") == 2, out  # 대상 id 없음, 보드 없음, 페이지 없음 / SCR-001, S-OLD
    # 05: 04의 화면마다 시안 보드
    open(os.path.join(proj, "d04-01.dc.html"), "w").write(good.replace("</div>", '</div><h2 id="SCR-002">b</h2>'))
    run(root, "record", "--doc", "04", "--status", "자체 승인", "--boards", '[{"file":"d04-01.dc.html","title":"a","h":1}]')
    open(os.path.join(proj, "d05-01.dc.html"), "w").write(head + '<div data-screen="SCR-001"><h2 id="CMP-001">버튼</h2></div></x-dc>')
    rc, out = run(root, "check", "--doc", "05", "--files", "d05-01.dc.html")
    assert rc == 1 and "시안 1/2" in out and "SCR-002" in out, out
    # 보조 앵커가 남의 ID를 대신하면 잡는다. RAW ID(커밋) 링크도 대상 보드에 그 id가 있어야 한다
    open(os.path.join(proj, "d09-01.dc.html"), "w").write(head + '<h2>a</h2></x-dc>')
    open(os.path.join(proj, "d09-02.dc.html"), "w").write(head + '<tr id="89a4237"><td>c</td></tr></x-dc>')
    run(root, "record", "--doc", "09", "--status", "자체 승인", "--boards",
        '[{"file":"d09-01.dc.html","title":"a","h":1},{"file":"d09-02.dc.html","title":"b","h":1}]')
    open(os.path.join(proj, "d04-01.dc.html"), "w").write(head + '<h2 id="fn-login">x</h2><a href="u#artboard-d09-01">89a4237</a></x-dc>')
    rc, out = run(root, "check", "--doc", "04", "--files", "d04-01.dc.html")
    assert rc == 1 and "fn-login" in out and "89a4237 링크" in out, out
    # --note 없이 기록해도 남은 지적이 지워지지 않는다
    run(root, "record", "--doc", "04", "--status", "검토 실패", "--note", "지적 2건")
    run(root, "record", "--doc", "04", "--status", "검토 실패", "--boards", '[{"file":"d04-01.dc.html","title":"a","h":1}]')
    assert json.load(open(os.path.join(root, ".artifact/docs-state.json")))["docs"]["04"]["note"] == "지적 2건"
    out = run(root, "deps")[1]
    assert "| 02 기능 정의서 | 01 서비스 기획서 |" in out and out.count("\n| ") == 32, out
print("ok")
