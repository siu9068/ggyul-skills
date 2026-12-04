"""build.py coverage 검사 회귀 테스트: python3 evals/test_build_coverage.py"""
import copy, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import build  # noqa: E402

BASE = json.load(open(os.path.join(HERE, "..", "assets", "example.atlas.json")))


def coverage_errors(mutate):
    d = copy.deepcopy(BASE)
    mutate(d)
    build.errors.clear(); build.warns.clear()
    build.validate(d, "/nonexistent")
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
# omitted 한 줄은 1개로만 센다. count로 여러 개를 대신한다
assert coverage_errors(lambda d: (found(tables=6)(d),
                                  d["coverage"]["omitted"].append({"kind": "tables", "what": "a", "why": "b"})))
assert coverage_errors(lambda d: (found(tables=6)(d),
                                  d["coverage"]["omitted"].append({"kind": "tables", "what": "a", "why": "b", "count": 3}))) == []
print("ok")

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
