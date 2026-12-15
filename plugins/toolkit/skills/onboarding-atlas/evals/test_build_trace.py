"""build.py 추적 검사 회귀 테스트: python3 evals/test_build_trace.py

차트가 서비스 메서드부터 그려져 앞 단계(가드 401·403, 본문 검증 422, 404)가 빠지는 실수를 막는 검사들이다.
"""
import copy, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import build  # noqa: E402

BASE = json.load(open(os.path.join(HERE, "legacy", "example.atlas.json")))


def trace_errors(mutate, repo="/nonexistent"):
    d = copy.deepcopy(BASE)
    mutate(d)
    build.errors.clear(); build.warns.clear()
    build.validate(d, repo)
    return [e for e in build.errors if "process" in e and "not in repo" not in e]


def borrow(d):
    return next(p for p in d["process"]["items"] if p["id"] == "borrow")


assert trace_errors(lambda d: None) == []
# entry 없음: 어디서 실행이 시작되는지 모르면 실패
assert trace_errors(lambda d: borrow(d).pop("entry"))
# http 차트에 via 키가 없으면 실패: 앞 단계를 따져 보지 않은 것
assert trace_errors(lambda d: borrow(d).pop("via"))
# via: [] 는 "앞 단계 없음"을 명시한 것이라 통과하지만, 그러면 401·403이 그려진 곳이 없어 실패
assert any("'401'" in e for e in trace_errors(lambda d: borrow(d).update(via=[])))
# 이미 연결한 차트의 실패 종료점을 찾으면 필요한 열과 값을 알려 준다.
for tone in (None, "ok"):
    errors = trace_errors(lambda d: next(n for n in d["roles"]["gate"]["nodes"] if n["id"] == "e401").update(tone=tone))
    assert any("401" in e and "gate" in e and "tone=no" in e for e in errors), errors
# exits 없음
assert trace_errors(lambda d: borrow(d).pop("exits"))
# 추적에서 찾은 422가 차트에 없으면 실패
assert any("'422'" in e for e in trace_errors(
    lambda d: borrow(d)["exits"].append({"result": "422", "where": "ValidationPipe", "evidence": ["x.ts:1"]})))
# 모르는 via id
assert trace_errors(lambda d: borrow(d).update(via=["gate", "nope"]))
# http인데 메서드로 시작하지 않는 at
assert trace_errors(lambda d: borrow(d)["entry"].update(at="/loans"))
assert any("TRACE" in e and "OPTIONS" in e for e in trace_errors(
    lambda d: borrow(d)["entry"].update(at="TRACE /loans")))

# entry 근거가 라우트가 아니라 서비스 줄을 가리키면 실패
with tempfile.TemporaryDirectory() as repo:
    os.makedirs(os.path.join(repo, "src"))
    with open(os.path.join(repo, "src", "c.ts"), "w") as f:
        f.write("@Controller('loans')\nexport class C {\n  @Post()\n  create() {}\n}\n")
    with open(os.path.join(repo, "src", "s.ts"), "w") as f:
        f.write("export class S {\n  async create() {\n    return 1;\n  }\n}\n")

    def entry_at(ev):
        return lambda d: borrow(d)["entry"].update(evidence=[ev])

    def route_errs(ev):
        return [e for e in trace_errors(entry_at(ev), repo) if "route within" in e]

    assert route_errs("src/c.ts:3") == []
    assert route_errs("src/s.ts:2")
    for method, decorator in (("HEAD", "Head"), ("OPTIONS", "Options"), ("ALL", "All"), ("GET", "GetMapping")):
        with open(os.path.join(repo, "src", "route.ts"), "w") as f:
            f.write(f"@{decorator}('/loans')\n")
        assert not trace_errors(lambda d: borrow(d)["entry"].update(
            at=method + " /loans", evidence=["src/route.ts:1"]), repo), method
        assert route_errs("src/route.ts:1")  # POST 근거로는 사용할 수 없다.

# 레포에 없는 백틱 식별자는 경고
with tempfile.TemporaryDirectory() as repo:
    with open(os.path.join(repo, "a.ts"), "w") as f:
        f.write("const realName_one = 1;\n")
    d = {"x": "`realName_one` 그리고 `madeUpName` 과 `MADE_UP_CODE`"}
    build.warns.clear()
    build.check_identifiers(d, repo)
    w = " ".join(build.warns)
    assert "madeUpName" in w and "MADE_UP_CODE" in w and "realName_one" not in w, w
print("ok")

# 연결: parent, uses, see는 있는 차트를 가리켜야 한다
def overdue(d):
    return next(p for p in d["process"]["items"] if p["id"] == "overdue")


assert trace_errors(lambda d: overdue(d).update(parent="borrow")) == []
assert trace_errors(lambda d: overdue(d).update(parent="nope"))
assert trace_errors(lambda d: overdue(d).update(parent="overdue"))
assert trace_errors(lambda d: (overdue(d).update(parent="borrow"), borrow(d).update(parent="overdue")))
assert trace_errors(lambda d: borrow(d).update(uses=["overdue", "gate"])) == []
assert trace_errors(lambda d: borrow(d).update(uses=["nope"]))
assert trace_errors(lambda d: borrow(d)["nodes"][1].update(see="overdue")) == []
assert trace_errors(lambda d: borrow(d)["nodes"][1].update(see="nope"))
# 어떤 흐름도 가리키지 않는 메커니즘은 경고
d = copy.deepcopy(BASE); d["coverage"]["found"]["mechanisms"] = ["overdue"]
build.errors.clear(); build.warns.clear(); build.validate(d, "/nonexistent")
assert any("no flow links" in w for w in build.warns)
borrow(d)["uses"] = ["overdue"]
build.errors.clear(); build.warns.clear(); build.validate(d, "/nonexistent")
assert not any("no flow links" in w for w in build.warns)
print("links ok")

# 사이드 목록 그룹: 최상위 차트가 6개를 넘는데 group이 빠지면 경고, 6개 이하면 조용하다
def group_warns(n, group):
    d = copy.deepcopy(BASE)
    one = d["process"]["items"][0]
    d["process"]["items"] = [dict(copy.deepcopy(one), id=f"p{i}", **({"group": "대출"} if group else {})) for i in range(n)]
    build.errors.clear(); build.warns.clear()
    build.validate(d, "/nonexistent")
    return [w for w in build.warns if "without `group`" in w]


assert group_warns(7, False)
assert not group_warns(7, True)
assert not group_warns(6, False)
print("groups ok")
