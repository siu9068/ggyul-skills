"""퀴즈 검사 회귀 테스트: python3 evals/test_build_quiz.py

퀴즈는 도메인 이해를 묻는다. 문제와 보기에 코드 이름이 나오면 경고하고, 20문항을 넘으면 실패한다.
"""
import copy, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import build  # noqa: E402

BASE = json.load(open(os.path.join(HERE, "..", "assets", "example.atlas.json")))


def run(mutate):
    d = copy.deepcopy(BASE)
    mutate(d)
    build.errors.clear(); build.warns.clear()
    build.validate(d, "/nonexistent")
    return [e for e in build.errors if e.startswith("quiz")], [w for w in build.warns if w.startswith("quiz")]


def first(q=None, choices=None):
    def m(d):
        if q is not None: d["quiz"]["items"][0]["q"] = q
        if choices is not None: d["quiz"]["items"][0]["choices"] = choices
    return m


assert run(lambda d: None) == ([], []), run(lambda d: None)
# 스크린샷에 나온 보기: 컬럼, 클래스, enum 값, HTTP 상태가 모두 걸린다
_, w = run(first(choices=["recruitment_metric.screened가 17로 바뀐다", "ChangeRequest가 PENDING으로 생긴다", "403이 나고 문구가 뜬다"]))
assert len(w) == 1 and all(x in w[0] for x in ("recruitment_metric", "ChangeRequest", "PENDING", "403")), w
# 도메인 말로 쓰면 통과하고, 숫자와 용어 사전 용어(사서, DM, ISBN)는 코드로 보지 않는다
assert run(first(q="사서가 14일 뒤 반납일을 400명에게 DM으로 알린다. ISBN은?", choices=["승인될 때까지 그대로다", "바로 바뀐다", "막힌다"])) == ([], [])
assert run(first(q="`due_at`은?"))[1]
assert run(first(q="/api/loans 를 부르면?"))[1]
# 20문항까지, 넘으면 실패
assert run(lambda d: d["quiz"]["items"].extend(copy.deepcopy(d["quiz"]["items"][:1]) * (20 - len(d["quiz"]["items"]))))[0] == []
assert run(lambda d: d["quiz"]["items"].extend(copy.deepcopy(d["quiz"]["items"][:1]) * (21 - len(d["quiz"]["items"]))))[0]
print("ok")
