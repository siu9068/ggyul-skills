"""build.py 차트 배치와 분기 검사 회귀 테스트: python3 evals/test_build_layout.py

배치는 build.py가 계산해 데이터에 `_at`으로 넣고 페이지는 그대로 그린다. 예전 페이지는 가로 위치를 CSS dense 자동 배치에
맡겨, 단계마다 상자가 나열 순서대로 왼쪽부터 채워졌다. 그래서 저장 경로의 결과가 미리보기 단계 밑에 놓이는 식으로 분기가 섞였다.
"""
import copy, json, os, re, sys, tempfile
from browser import dom as rendered_dom

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import build, templates  # noqa: E402

BASE = json.load(open(os.path.join(HERE, "legacy", "example.atlas.json")))


def node(i, kind="step", **k): return dict(id=i, kind=kind, label=i, **k)
def edge(a, b, label=None): return {"from": a, "to": b, **({"label": label} if label else {})}


# backend-a에서 문제가 된 차트: 저장과 미리보기 두 갈래가 한 차트에 있다
TWO = {"dir": "TD", "nodes": [node("s", "start"), node("k", "decision"), node("dto", "decision"), node("e422", "end"),
       node("rules", "decision"), node("erej", "end"), node("save"), node("ok", "end"), node("fmt", "decision"),
       node("pf", "end"), node("load", "decision"), node("r3"), node("pv", "end"), node("e2", "end"), node("e3", "end")],
       "edges": [edge("s", "k"), edge("k", "dto", "예"), edge("k", "fmt", "아니오"), edge("dto", "rules", "예"),
                 edge("dto", "e422", "아니오"), edge("rules", "save", "예"), edge("rules", "erej", "아니오"), edge("save", "ok"),
                 edge("fmt", "load", "예"), edge("fmt", "pf", "아니오"), edge("load", "r3", "예"), edge("load", "e3", "아니오"),
                 edge("r3", "pv"), edge("fmt", "e2", "경로 id 오류")]}

at = build.chart_layout(TWO)
lane = {i: c for i, (r, c) in at.items()}
# 각 갈래의 본선은 한 줄로 곧게 선다
assert len({lane[i] for i in ("s", "k", "dto", "rules", "save", "ok")}) == 1, at
assert len({lane[i] for i in ("fmt", "load", "r3", "pv")}) == 1, at
assert lane["save"] != lane["pv"], "미리보기 결과가 저장 단계 밑에 놓이면 안 된다"
# 한 칸에 상자 하나
assert len({tuple(v) for v in at.values()}) == len(at)
# 같은 입력이면 같은 배치
assert build.chart_layout(copy.deepcopy(TWO)) == at

# 합류(diamond): 합류 상자는 첫 부모의 줄에 놓이고 겹치지 않는다
DIA = {"nodes": [node("a", "start"), node("b", "decision"), node("c"), node("d"), node("j", "end")],
       "edges": [edge("a", "b"), edge("b", "c", "예"), edge("b", "d", "아니오"), edge("c", "j"), edge("d", "j")]}
at = build.chart_layout(DIA)
assert at["j"][1] == at["c"][1] == at["b"][1] and at["d"][1] != at["c"][1], at
assert at["j"][0] == 3

# 되돌아가는 간선(재시도 루프)은 단계를 늘리지 않는다
LOOP = {"nodes": [node("a", "start"), node("t"), node("q", "decision"), node("z", "end")],
        "edges": [edge("a", "t"), edge("t", "q"), edge("q", "t", "재시도"), edge("q", "z", "성공")]}
at = build.chart_layout(LOOP)
assert [at[i][0] for i in "atqz"] == [0, 1, 2, 3] and len({at[i][1] for i in "atqz"}) == 1, at

# 시작이 둘이면 각자 줄을 갖는다
MULTI = {"nodes": [node("a", "start"), node("b", "start"), node("x"), node("y")],
         "edges": [edge("a", "x"), edge("b", "y")]}
at = build.chart_layout(MULTI)
assert at["a"][1] == at["x"][1] != at["b"][1] == at["y"][1], at

# 상태 머신도 같은 규칙: 거리별 열, 갈래별 행
MC = {"initial": "A", "states": [{"id": s} for s in "ABCDE"],
      "transitions": [{"from": "A", "to": "B"}, {"from": "B", "to": "C"}, {"from": "A", "to": "D"}, {"from": "D", "to": "E"},
                      {"from": "C", "to": "A"}]}
at = build.machine_layout(MC)
assert at["A"][1] == at["B"][1] == at["C"][1] and at["D"][1] == at["E"][1] != at["B"][1], at
assert [at[s][0] for s in "ABCDE"] == [0, 1, 2, 1, 2]


# 여러 단계가 같은 종료 상자로 가면, 그림에서는 단계마다 그 옆에 같은 상자를 하나씩 그린다(데이터는 그대로)
HUB = {"dir": "TD", "nodes": [node("s", "start"), node("a", "decision"), node("b", "decision"), node("c", "decision"),
       node("ok", "end"), node("e5", "end")],
       "edges": [edge("s", "a"), edge("a", "b", "예"), edge("a", "e5", "아니오"), edge("b", "c", "예"), edge("b", "e5", "아니오"),
                 edge("c", "ok", "예"), edge("c", "e5", "아니오")]}
vn, ve = build.chart_view(HUB)
assert [n["id"] for n in vn].count("e5") == 1 and len([n for n in vn if n["label"] == "e5"]) == 3
assert sorted(e["to"] for e in ve if e["to"].startswith("e5")) == ["e5", "e5~2", "e5~3"]
at = build.chart_layout(HUB)
# 원본과 복사본 모두 자기를 부른 단계 바로 아래 줄에 놓인다
assert all(at[e["to"]][0] == at[e["from"]][0] + 1 for e in ve if e["to"].startswith("e5")), at
# 바로 위 단계에서 오는 짧은 선은 복사하지 않는다
CHAIN = {"nodes": [node("s", "start"), node("a", "decision"), node("x", "end"), node("y", "end")],
         "edges": [edge("s", "a"), edge("a", "x", "예"), edge("a", "y", "아니오")]}
assert len(build.chart_view(CHAIN)[0]) == 4
# 들어오는 선이 모두 길어도 원본은 선 하나를 지켜 맨 위로 뜨지 않는다
LONG2 = {"nodes": [node("s", "start"), node("a"), node("b"), node("c"), node("z", "end"), node("w", "end")],
         "edges": [edge("s", "a"), edge("a", "b"), edge("b", "c"), edge("c", "w"), edge("a", "z"), edge("b", "z"), edge("s", "z")]}
vn2, ve2 = build.chart_view(LONG2)
assert any(e["to"] == "z" for e in ve2) and build.chart_layout(LONG2)["z"][0] > 0
assert len(HUB["nodes"]) == 6  # 원본 데이터는 그대로


def chart_errors(g):
    build.errors.clear(); build.warns.clear()
    build.check_chart("t", g, "/nonexistent")
    return [e for e in build.errors if "evidence" not in e]


assert chart_errors(TWO) and any("yes/no" in e and "'fmt'" in e for e in chart_errors(TWO))
fixed = copy.deepcopy(TWO); fixed["edges"] = [e for e in fixed["edges"] if e["to"] != "e2"]; fixed["nodes"] = [n for n in fixed["nodes"] if n["id"] != "e2"]
assert chart_errors(fixed) == [], chart_errors(fixed)
# 예/아니오가 없는 다지 분기(역할별 갈림)는 괜찮다
ROLE = {"nodes": [node("s", "start"), node("r", "decision"), node("a", "end"), node("b", "end"), node("c", "end")],
        "edges": [edge("s", "r"), edge("r", "a", "ADMIN"), edge("r", "b", "USER"), edge("r", "c", "VIEWER")]}
assert chart_errors(ROLE) == []
# 같은 답이 두 번
dup_answer = copy.deepcopy(ROLE); dup_answer["edges"][3]["label"] = "ADMIN"
assert any("same answer" in e for e in chart_errors(dup_answer))
# 같은 두 상자를 잇는 간선이 둘이면 페이지에는 하나만 남는다
twice = copy.deepcopy(fixed); twice["edges"].append(edge("save", "ok", "다시"))
assert any("drawn twice" in e for e in chart_errors(twice))
# 끝 상자에서 나가는 간선
endout = copy.deepcopy(fixed); endout["edges"].append(edge("ok", "s"))
assert any("end box has no way out" in e for e in chart_errors(endout))
# TD에서 7줄 이상이면 실패
WIDE = {"dir": "TD", "nodes": [node("s", "start")] + [node(f"x{i}", "end") for i in range(7)],
        "edges": [edge("s", f"x{i}", f"경우{i}") for i in range(7)]}
assert any("lanes side by side" in e for e in chart_errors(WIDE))
# Markdown의 자동 세로 배치도 검토표를 만들기 전에 같은 폭을 검사한다.
auto = {"nodes": [node(str(i)) for i in range(5)] + WIDE["nodes"],
        "edges": [edge(str(i), str(i+1)) for i in range(4)] + [edge("4", "s")] + WIDE["edges"]}
assert any("lanes side by side" in e for e in chart_errors(auto))
assert "dir" not in auto and "_view" not in auto
assert not chart_errors({"nodes": WIDE["nodes"], "edges": WIDE["edges"]})
# 상자 21개면 실패, 15개면 경고만
LONG = {"nodes": [node(f"n{i}") for i in range(21)], "edges": [edge(f"n{i}", f"n{i+1}") for i in range(20)]}
assert any("21 boxes" in e for e in chart_errors(LONG))
LONG15 = {"nodes": LONG["nodes"][:15], "edges": LONG["edges"][:14]}
assert chart_errors(LONG15) == [] and any("15 boxes" in w for w in build.warns)


def page(d):
    """build.py main()이 쓰는 그대로 HTML을 만든다(근거 경로 검사는 건너뜀)."""
    d = copy.deepcopy(d)
    build.place(d)
    return templates.render(d), d


# 멱등: 같은 atlas는 같은 바이트, 배치를 넣은 데이터를 다시 빌드해도 같은 바이트
one, placed = page(BASE)
assert page(BASE)[0] == one
assert page(placed)[0] == one
assert all(len(v) == 4 for g in placed["process"]["items"] for v in g["_view"]["nodes"])
# 페이지에 박힌 데이터(_view, _at 포함)로 다시 빌드해도 검사가 보는 atlas는 원본과 같다
assert build.unplaced(placed) == build.unplaced(copy.deepcopy(BASE))
assert all("_at" in s for m in placed["states"]["items"] for s in m["states"])

# 표본: 시드가 같으면 같은 표본, 섹션마다 하나 이상, 추정은 빠진다
s1 = build.sample_claims(placed, 20, 1)
assert s1 == build.sample_claims(placed, 20, 1) and s1 != build.sample_claims(placed, 20, 2)
assert all(c["evidence"] for c in s1)
assert len({c["at"].split(".")[1].split("[")[0] for c in s1}) >= 5

# 예제에서 대출 직후의 저장 상태와 최초 상태, 명령의 실행 여부가 일치한다
saved = next(x["payload"] for x in BASE["flows"]["items"][0]["steps"]
             if isinstance(x.get("payload"), dict) and "status" in x["payload"])
assert saved["status"] == BASE["states"]["items"][0]["initial"]
assert all(c["status"] == "unverified" for c in BASE["runbook"]["local"] if "pnpm dev" in c["cmd"])
assert all(a.get("roles") or a.get("access") for a in BASE["api"]["items"])
assert all(x.get("roles") or x.get("public") for x in BASE["screens"]["items"])

# 페이지가 build.py의 배치를 그대로 그리는지 Chrome으로 확인한다
if os.environ.get("ATLAS_SPACE"):
    d = copy.deepcopy(BASE)
    d["process"]["items"][:0] = [dict(copy.deepcopy(fixed), id="two", title="두 갈래", evidence=["x:1"]),
                                 dict(copy.deepcopy(HUB), id="hub", title="공유 종료", evidence=["x:1"])]
    html, placed = page(d)
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, "p.html")
        open(p, "w", encoding="utf-8").write(html)
        for tab in (0, 1):
            dom = rendered_dom("file://" + p + f"?only=process&tab={tab}")
            g = placed["process"]["items"][tab]
            lab = {n["id"]: n["label"] for n in g["nodes"]}
            want = sorted((lab[of], r + 1, c + 1) for _, of, r, c in g["_view"]["nodes"])
            got = sorted((label, int(r), int(c)) for r, c, label in
                         re.findall(r'class="fc[^"]*"[^>]*style="grid-row: ?(\d+); ?grid-column: ?(\d+);?"[^>]*><b>([^<]*)</b>', dom))
            assert got == want, (tab, got, want)
        assert len(placed["process"]["items"][1]["_view"]["nodes"]) == 8  # e5 상자가 화면에 셋
        # 깊은 예외 경로에서도 첫 흐름과 공통 처리 사이를 오갈 수 있다.
        nested = copy.deepcopy(BASE)
        charts = nested["process"]["items"]
        root, shared = charts
        nested["coverage"]["found"]["mechanisms"] = [shared["id"]]
        parent = root["id"]
        for i in range(10):
            charts.append(dict(copy.deepcopy(fixed), id=f"branch{i}", title=f"예외 {i}", parent=parent))
            parent = charts[-1]["id"]
        charts[-1]["uses"] = [shared["id"]]
        open(p, "w", encoding="utf-8").write(page(nested)[0])
        dom = rendered_dom("file://" + p + f"?only=process&tab={len(charts)-1}")
        assert f'aria-pressed="true">{root["title"]}</button>' in dom
        assert dom.count('class="tab tab-s"') == 13  # 본 흐름과 예외 10개, 권한 검사와 공통 처리
        assert 'aria-pressed="true">예외 9</button>' in dom
        dom = rendered_dom("file://" + p + "?only=process&tab=1")
        assert f'class="tab tab-s" type="button">{root["title"]}</button>' in dom
        # 내용을 펼치기 전에 추정 표시를 보며, 누락된 접근 권한은 미확인으로 읽는다.
        d = copy.deepcopy(BASE)
        d["unknowns"] = []
        d["api"]["items"][0].pop("access")
        d["api"]["items"][0]["path"] = "/api/v1/books"
        d["api"]["items"][1]["path"] = "/v2/loans"
        d["screens"]["items"][0].pop("public")
        del d["roles"]["actions"][0]["allow"]["EMPLOYEE"]
        d["flows"]["items"][0]["steps"][-1]["inferred"] = True
        d["process"]["items"][0]["nodes"][1]["inferred"] = True
        d["states"]["items"][0]["transitions"][0]["inferred"] = True
        open(p, "w", encoding="utf-8").write(page(d)[0])
        dom = rendered_dom("file://" + p)
        def section(name):
            return dom.split('id="' + name + '"', 1)[1].split("</section>", 1)[0]
        assert "조사와 검증" in section("unknowns") and "개수를 센 방법" in section("unknowns")
        assert "<td>미확인</td>" in section("api")
        assert re.findall(r'<tr class="grp"><td colspan="4">([^<]+)', section("api")) == ["books", "loans"]
        assert ">미확인</span>" in section("screens")
        assert 'aria-label="미확인"' in section("roles")
        purpose = section("purpose")
        assert d["meta"]["project"] in purpose and purpose.count('class="panel user') == len(d["purpose"]["users"])
        assert re.findall(r'<li class="sp[^>]*>.*?<b>([^<]+?)\s*</b>', purpose) == [s["who"] for s in d["purpose"]["story"]]
        tables = re.findall(r'<table class="flow-steps">.*?<tbody>(.*?)</tbody>', section("flows"))
        assert len(tables) == len(d["flows"]["items"])
        names = {p["id"]: p["label"] for p in d["roles"]["roles"] + d["system"]["nodes"]}
        for body, flow in zip(tables, d["flows"]["items"]):
            rows = re.findall(r'<tr>(.*?)</tr>', body)
            assert len(rows) == len(flow["steps"])
            for i, (row, step) in enumerate(zip(rows, flow["steps"]), 1):
                assert f'{i}. {step["label"]}' in row
                assert re.findall(r'<td data-label="[^"]+">([^<]+)</td>', row) == [names[step[k]] for k in ("from", "to")]
                assert step["detail"].replace("`", "").replace("**", "") in re.sub(r"<[^>]+>", "", row)
                assert ('b-guess' in row) == bool(step.get("inferred"))
                if step.get("evidence"):
                    assert '<details class="evd"><summary>' in row
                for path in step.get("evidence", []):
                    assert path in row.replace("<wbr>", "")
        assert re.search(r'class="arr [^"]*guess reply"[^>]*><span>[^<]*<[^>]*b-guess[^>]*>추정', section("flows"))
        assert re.search(r'class="fc decision is-guess"[^>]*><b>[^<]*</b><span class="b b-guess">추정', section("process"))
        assert 'class="edge guess' in section("states") and '추정' in section("states").split("</svg>", 1)[0]
        assert '<i class="codes">401</i>' in section("process")
        # 원본 정답이 모두 두 번째여도 보기 수별로 정답 위치가 고르게 분산되고 재시도 때도 채점과 해설이 맞는다.
        probe = """<script>
        const items = JSON.parse(document.getElementById('atlas-data').textContent).quiz.items;
        const quiz = document.querySelector('.quiz');
        for (const wrong of [false, true]) {
          const counts = {};
          for (const q of items) {
            const buttons = [...quiz.querySelectorAll('.choice')];
            const right = buttons.findIndex(b => b.textContent === q.choices[q.answer]);
            (counts[buttons.length] ??= Array(buttons.length).fill(0))[right]++;
            buttons[wrong ? (right + 1) % buttons.length : right].click();
            if (!buttons[right].classList.contains('right') || quiz.querySelector('.why').textContent.trim() !== q.why) throw Error();
            quiz.querySelector('.ctl button').click();
          }
          if (Object.values(counts).some(a => Math.max(...a) - Math.min(...a) > 1)) throw Error();
          if (!quiz.querySelector('.score').textContent.startsWith((wrong ? 0 : items.length) + ' / ')) throw Error();
          quiz.querySelector('.ctl button').click();
        }
        document.body.dataset.quiz = 'ok';
        </script>"""
        for sizes in ([3], [3] * 12, [3, 4] * 5):
            d["quiz"]["items"] = [dict(q=f"문제{i}", choices=list("가나다라"[:n]), answer=1, why=f"해설{i}")
                                   for i, n in enumerate(sizes)]
            open(p, "w", encoding="utf-8").write(page(d)[0].replace("</body>", probe + "</body>"))
            dom = rendered_dom("file://" + p + "?only=quiz")
            assert 'data-quiz="ok"' in dom, sizes
    print("render ok")
else:
    print("render check skipped: set ATLAS_SPACE to the current ego-browser space id")
print("ok")
