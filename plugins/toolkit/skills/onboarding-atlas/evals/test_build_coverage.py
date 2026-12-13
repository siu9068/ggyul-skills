"""build.py coverage 검사 회귀 테스트: python3 evals/test_build_coverage.py"""
import copy, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import build  # noqa: E402

BASE = json.load(open(os.path.join(HERE, "..", "assets", "example.atlas.json")))


def coverage_errors(mutate, final=False):
    d = copy.deepcopy(BASE)
    mutate(d)
    build.errors.clear(); build.warns.clear()
    build.FINAL = final
    try:
        build.validate(d, "/nonexistent")
    finally:
        build.FINAL = False
    return [e for e in build.errors if "coverage" in e or "extra" in e]


def found(**kw):
    return lambda d: d["coverage"]["found"].update(kw)


assert coverage_errors(lambda d: None) == []
# mechanisms 키가 없으면 실패: 조사 자체를 빠뜨린 경우
assert coverage_errors(lambda d: d["coverage"]["found"].pop("mechanisms"))
# 이름만 있고 설명 차트가 없으면 실패
assert coverage_errors(found(mechanisms=["validation"]))
# 같은 id의 process 항목이 있으면 통과
assert coverage_errors(found(mechanisms=["borrow"])) == []


def via_extra(evidence):
    def m(d):
        d["coverage"]["found"]["mechanisms"] = ["validation"]
        d["extra"] = [{"id": "validation", "title": "검증", "html": "<p></p>", "evidence": evidence}]
    return m


# extra로 설명하면 evidence가 필요하다
assert coverage_errors(via_extra([]))
# id를 명시한 omitted는 그 메커니즘만 면제
assert coverage_errors(lambda d: (found(mechanisms=["i18n"])(d),
                                  d["coverage"]["omitted"].append({"kind": "mechanisms", "what": "i18n", "why": "없음"}))) == []
# 이전 형식의 초안에서는 count로 여러 개를 대신할 수 있다.
assert coverage_errors(lambda d: (found(tables=6)(d),
                                  d["coverage"]["omitted"].append({"kind": "tables", "what": "a", "why": "b"})))
assert coverage_errors(lambda d: (found(tables=6)(d),
                                  d["coverage"]["omitted"].append({"kind": "tables", "what": "a", "why": "b", "count": 3}))) == []
# 개수가 같아도 다른 항목이 들어가거나 한 항목이 두 번 들어가면 실패한다.
assert coverage_errors(lambda d: d["api"]["items"][1].update(method="GET", path="/books"))
assert coverage_errors(lambda d: d["api"]["items"][1].update(method="DELETE"))
assert coverage_errors(lambda d: d["screens"]["items"][0].update(path="/unknown"))
assert coverage_errors(lambda d: d["states"]["items"][0].update(entity="other.status"))
assert coverage_errors(found(roles=["UNKNOWN", "LIBRARIAN"]))
assert coverage_errors(found(tables=["books", "loans", "loans"]))
assert coverage_errors(found(endpoints=3), final=True)
assert coverage_errors(lambda d: d["coverage"]["found"].pop("screens"), final=True)
assert coverage_errors(lambda d: d["coverage"].pop("how"), final=True)
assert not coverage_errors(lambda d: None, final=True)


def two_servers(d):
    api = d["api"]["items"]
    api[0]["server"] = "app"
    api.append(dict(api[0], server="admin"))
    found(endpoints=["app GET /books", "admin GET /books", "POST /loans", "PATCH /loans/:id/return"])(d)


assert not coverage_errors(two_servers, final=True)
assert coverage_errors(lambda d: (two_servers(d), d["api"]["items"][-1].update(server="app")), final=True)


def omit_one(d, name="migrations"):
    found(tables=["books", "loans", "members", "migrations"])(d)
    d["coverage"]["omitted"].append({"kind": "tables", "what": name, "why": "framework"})


assert not coverage_errors(omit_one, final=True)
assert coverage_errors(lambda d: omit_one(d, "books"))
assert coverage_errors(lambda d: omit_one(d, "wrong"))
assert coverage_errors(lambda d: (omit_one(d), omit_one(d)))
assert coverage_errors(lambda d: (omit_one(d), d["coverage"]["omitted"][0].update(count=2)))


def cli(d):
    d["api"] = {"skip": "다른 프로그램이 호출하는 API가 없다."}
    d["screens"] = {"frame": "terminal", "items": [
        {"id": "tool", "group": True}, {"id": "apply", "path": "tool apply"}, {"id": "rollback"}
    ]}
    found(endpoints=[], screens=["tool apply", "rollback"])(d)


assert not coverage_errors(cli, final=True)
assert coverage_errors(lambda d: (cli(d), d["screens"]["items"].pop()), final=True)
print("coverage ok")

# 예시 행 값이 컬럼 타입과 맞지 않으면 실패: text 컬럼의 숫자, 숫자 컬럼의 글자
def sample_errors(col_type, value):
    w = "data table 't'"
    build.errors.clear()
    build.check_sample(w, {"columns": [{"name": "c", "type": col_type}], "sample": {"c": value}})
    return list(build.errors)


assert sample_errors("text", 1)
assert not sample_errors("text", "1")
assert sample_errors("bigint", "abc")
assert not sample_errors("bigint", 12)
assert not sample_errors("varchar(10)", None)
assert sample_errors("boolean", "yes")
print("sample types ok")
