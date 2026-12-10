"""suite.py 회귀 테스트: python3 evals/test_suite.py

게이트가 잡아야 하는 누락과 우회를 하나씩 만들어 넣고, 그때마다 실패하는지 본다. 깨끗한 계획은 세 단계를 모두 통과해야 한다.
"""
import copy, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import suite  # noqa: E402

TESTS = ["test_borrow_ok", "test_borrow_twice", "test_flow", "test_flow_denied", "test_fee", "test_version"]


def junit(states):  # {"test_borrow_ok": "pass" | "fail" | "skip"}
    body = {"pass": "", "fail": '<failure message="assert 500 == 409"/>', "skip": "<skipped/>"}
    return "<testsuites><testsuite>" + "".join(
        f'<testcase classname="tests.test_app" name="{n}">{body[s]}</testcase>' for n, s in states.items()) + "</testsuite></testsuites>"


def base(root):
    for d in ("src", "tests", "docs/test/runs"): os.makedirs(os.path.join(root, d))
    for n in ("plan.md", "report.md"): open(os.path.join(root, "docs/test", n), "w").write("# x\n\n" + suite.BEGIN + "\n" + suite.END + "\n")
    open(os.path.join(root, "src/app.py"), "w").write("x = 1\n")
    open(os.path.join(root, "tests/test_app.py"), "w").write("".join(f"def {n}(): pass\n" for n in TESTS) + "# test_only_in_a_comment_x\n")
    open(os.path.join(root, "docs/test/runs/api.xml"), "w").write(junit({n: "pass" for n in TESTS}))
    survey = {k: {"count": 0, "how": "grep"} for k in suite.KINDS}
    survey.update(endpoint={"count": 3, "how": "grep @app"}, flow={"count": 1, "how": "traced"}, rule={"count": 1, "how": "read"})
    case = lambda i, lvl, intent, covers, name, **k: dict(
        id=i, level=lvl, intent=intent, title=i, covers=covers, stack="api", status="written", path="tests/test_app.py",
        test_name=name, result="pass", **k)
    return {
        "lang": "ko", "project": {"stacks": [{"id": "api", "language": "python", "path": ".",
                                              "commands": {"unit": "pytest", "integration": "pytest", "scenario": "pytest"}}]}, "survey": survey,
        "inventory": [
            {"id": "EP-1", "kind": "endpoint", "name": "POST /loans", "source": "src/app.py:1"},
            {"id": "EP-2", "kind": "endpoint", "name": "GET /health", "source": "src/app.py", "exclude": "liveness only"},
            {"id": "EP-3", "kind": "endpoint", "name": "GET /version", "source": "src/app.py", "no_failure": "no input", "standalone": "no flow uses it"},
            {"id": "FL-1", "kind": "flow", "name": "borrow and return", "source": "src/app.py"},
            {"id": "RU-1", "kind": "rule", "name": "late fee", "source": "src/app.py"},
        ],
        "scenarios": [{"id": "SC-1", "title": "borrow", "steps": ["borrow", "return"], "covers": ["FL-1", "EP-1"]}],
        "cases": [
            case("TC-1", "integration", "happy", ["EP-1"], "test_borrow_ok"),
            case("TC-2", "integration", "failure", ["EP-1"], "tests/test_app.py::test_borrow_twice"),
            case("TC-3", "scenario", "happy", ["FL-1"], "test_flow", scenario="SC-1"),
            case("TC-4", "scenario", "permission", ["FL-1"], "test_flow_denied", scenario="SC-1"),
            case("TC-5", "unit", "edge", ["RU-1"], "test_fee"),
            case("TC-6", "integration", "happy", ["EP-3"], "test_version"),
        ],
        "runs": [{"stack": "api", "level": "integration", "command": "pytest", "exit": 0, "log": "docs/test/runs/api.xml"}],
    }


def errs(d, root, stage="results"): return suite.check(d, stage, root)


def broken(d, root, edit, needle, stage="results"):
    x = copy.deepcopy(d); edit(x)
    got = errs(x, root, stage)
    assert any(needle in e for e in got), (needle, got)


with tempfile.TemporaryDirectory() as root:
    d = base(root)
    for stage in ("plan", "code", "results"): assert errs(d, root, stage) == [], errs(d, root, stage)

    def case(x, i): return next(c for c in x["cases"] if c["id"] == i)
    def item(x, i): return next(c for c in x["inventory"] if c["id"] == i)
    # 계획 단계: 빠진 항목
    broken(d, root, lambda x: x["inventory"].pop(), "survey.rule", "plan")                          # 센 것과 적은 것이 다르다
    broken(d, root, lambda x: item(x, "EP-3").pop("no_failure"), "only happy", "plan")              # 사유 없이 성공 경로만
    broken(d, root, lambda x: item(x, "EP-3").pop("standalone"), "in no scenario", "plan")          # 어느 흐름에도 없는 진입점
    broken(d, root, lambda x: x["cases"].pop(4), "RU-1", "plan")                                    # 테스트가 없는 항목
    broken(d, root, lambda x: case(x, "TC-2").update(intent="happy"), "only happy", "plan")         # 실패 경로가 없다
    broken(d, root, lambda x: case(x, "TC-1").update(level="unit"), "no happy", "plan")             # 엔드포인트를 단위 테스트로만
    broken(d, root, lambda x: x["scenarios"][0].update(covers=["EP-1"]), "flow is in no scenario", "plan")
    broken(d, root, lambda x: case(x, "TC-4").update(scenario=None), "goes wrong partway", "plan")  # 시나리오에 실패 케이스가 없다
    broken(d, root, lambda x: x["scenarios"][0].update(steps=["", ""]), "each in words", "plan")
    broken(d, root, lambda x: (x["survey"]["flow"].update(count=0), x["inventory"].pop(3), x["scenarios"].clear(),
                               x["cases"].__delitem__(slice(2, 4)), x["survey"]["endpoint"].update(count=4),
                               x["inventory"].append({"id": "EP-4", "kind": "endpoint", "source": "src/app.py", "exclude": "generated"}),
                               item(x, "EP-2").pop("exclude")), "no flow", "plan")
    broken(d, root, lambda x: case(x, "TC-5").update(status="skipped"), "skipped without skip_reason", "plan")
    broken(d, root, lambda x: case(x, "TC-5").update(status="skipped", skip_reason="needs a clock seam"), "RU-1", "plan")
    # 계획 단계: 게이트만 통과시키는 우회
    broken(d, root, lambda x: item(x, "EP-1").update(source="src/none.py"), "not a file", "plan")
    broken(d, root, lambda x: item(x, "EP-1").update(source="."), "not a file", "plan")
    broken(d, root, lambda x: item(x, "EP-1").update(source="../" + os.path.basename(root) + "/src/app.py"), "not a file", "plan")
    broken(d, root, lambda x: item(x, "EP-2").update(exclude=True), "must be the reason", "plan")
    broken(d, root, lambda x: x["project"]["stacks"][0].pop("language"), "no language", "plan")
    broken(d, root, lambda x: x.update(inventory=[], cases=[], scenarios=[], survey={k: {"count": 0, "how": "none"} for k in suite.KINDS}),
           "inventory is empty", "plan")
    # 코드 단계: 계획만 있고 코드가 없다
    broken(d, root, lambda x: case(x, "TC-1").update(status="planned"), "write it", "code")
    broken(d, root, lambda x: case(x, "TC-1").update(test_name="test_missing"), "is not in", "code")
    broken(d, root, lambda x: case(x, "TC-1").update(test_name="fake::"), "is not in", "code")               # 빈 이름은 어디에나 맞는다
    broken(d, root, lambda x: case(x, "TC-1").update(test_name="test_only_in_a_comment"), "is not in", "code")  # 더 긴 이름의 일부
    broken(d, root, lambda x: case(x, "TC-1").update(test_name="test_fee"), "also the test of", "code")       # 테스트 하나를 두 케이스에
    broken(d, root, lambda x: x["project"]["stacks"][0]["commands"].pop("scenario"), "no command recorded", "code")
    # 결과 단계: 돌리지 않았거나, 손으로 적었거나, 분류하지 않았다
    broken(d, root, lambda x: case(x, "TC-1").pop("result"), "results are never typed in")
    broken(d, root, lambda x: case(x, "TC-1").update(result="fail", failure={"class": "product_bug", "note": "n"}), "never typed in")
    broken(d, root, lambda x: x.update(runs=[]), "runs is empty")
    broken(d, root, lambda x: x["runs"][0].update(log="src/app.py"), "holds no test results")                 # 아무 파일이나 로그로
    broken(d, root, lambda x: x["runs"][0].pop("exit"), "numeric exit")
    broken(d, root, lambda x: case(x, "TC-1").update(result="fail", failure={"class": "env", "note": "no docker"}), "exited non-zero")

    # 실제 실패가 있는 실행: 분류해야 통과한다
    log = os.path.join(root, "docs/test/runs/api.xml")
    open(log, "w").write(junit({**{n: "pass" for n in TESTS}, "test_borrow_twice": "fail"}))
    f = copy.deepcopy(d); f["runs"][0]["exit"] = 1
    for c in f["cases"]: c.pop("result")
    assert suite.ingest(f, [log]) == (6, 6, [])
    assert case(f, "TC-2")["result"] == "fail" and case(f, "TC-2")["failure"]["message"] == "assert 500 == 409"
    broken(f, root, lambda x: None, "only product_bug")
    broken(f, root, lambda x: case(x, "TC-2")["failure"].update({"class": "test_bug", "note": "n"}), "only product_bug")
    broken(f, root, lambda x: case(x, "TC-2")["failure"].update({"class": "product_bug"}), "failure.note")
    case(f, "TC-2")["failure"].update({"class": "product_bug", "note": "409 대신 500"})
    assert errs(f, root) == [], errs(f, root)
    suite.ingest(f, [log]); assert case(f, "TC-2")["failure"]["class"] == "product_bug"                      # 분류는 다시 읽어도 남는다
    env = copy.deepcopy(f); case(env, "TC-6").update(result="fail", failure={"class": "env", "note": "브라우저 없음"})
    assert errs(env, root) == [], errs(env, root)                                                             # 시작하지 못한 레벨
    open(os.path.join(root, "docs/test/runs/e2e.log"), "w").write("Error: browser not installed\n")
    env["runs"].append({"stack": "api", "level": "e2e", "command": "playwright test", "exit": 1, "log": "docs/test/runs/e2e.log"})
    assert errs(env, root) == [], errs(env, root)                                                             # 그 레벨의 로그는 콘솔 출력이다

    # ingest: 이름은 통째로 맞추고, 같은 이름이 두 곳에 있으면 거부한다
    cargo = os.path.join(root, "cargo.txt")
    open(cargo, "w").write("running 4 tests\ntest fees::tests::test_fee ... ok\ntest fees::tests::test_fee_cap ... FAILED\n"
                           "test flows::test_flow_denied ... FAILED\ntest src/lib.rs - fee (line 3) ... ok\ntest odd ... okays\n\nfailures:\n\n"
                           "---- flows::test_flow_denied stdout ----\nthread 'flows::test_flow_denied' (4711) panicked at tests/flows.rs:9:5:\nassertion failed\n\n"
                           "---- fees::tests::test_fee_cap stdout ----\nboom\n\n\nfailures:\n    flows::test_flow_denied\n")
    got = suite.read_results(cargo)
    assert got[2][3].startswith("panicked at tests/flows.rs"), got[2]                    # 실행마다 바뀌는 스레드 번호는 뺀다
    assert [(r[0], r[2]) for r in got] == [("fees::tests::test_fee", "pass"), ("fees::tests::test_fee_cap", "fail"),
                                           ("flows::test_flow_denied", "fail"), ("src/lib.rs - fee (line 3)", "pass")], got
    x = copy.deepcopy(d)
    n, m, problems = suite.ingest(x, [cargo])
    assert (n, m, problems) == (4, 2, []) and case(x, "TC-5")["result"] == "pass"        # test_fee는 test_fee_cap의 실패에 끌려가지 않는다
    assert "assertion failed" in case(x, "TC-4")["failure"]["message"]
    assert x["unmapped"] == {"count": 2, "failing": ["fees::tests fees::tests::test_fee_cap"]}, x["unmapped"]
    twin = os.path.join(root, "twin.xml")
    open(twin, "w").write('<testsuite xmlns="urn:x"><testcase classname="a.Other" name="test_fee"/>'
                          '<testcase classname="b.Other" name="test_fee"><failure xmlns="urn:x" message="m"/></testcase></testsuite>')
    assert [r[2] for r in suite.read_results(twin)] == ["pass", "fail"]                   # 네임스페이스가 붙어도 실패를 읽는다
    assert suite.ingest(copy.deepcopy(d), [twin])[2] and "2 places" in suite.ingest(copy.deepcopy(d), [twin])[2][0]
    bad = os.path.join(root, "bad.xml"); open(bad, "w").write("<testsuite><testcase")
    try: suite.read_results(bad); raise SystemExit("깨진 XML을 받아들였다")
    except ValueError as e: assert "bad.xml" in str(e)

    # report: 표를 다시 써도 표시 밖의 글은 남고, 표시가 깨졌으면 손대지 않는다
    plan = os.path.join(root, "docs/test/plan.json")
    case(f, "TC-5")["characterization"] = True
    json.dump(f, open(plan, "w"), ensure_ascii=False)
    assert suite.main(["report", "--root", root]) == 0
    rep = os.path.join(root, "docs/test/report.md")
    open(rep, "a").write("\n## 분석\n손으로 쓴 글\n")
    assert suite.main(["--root", root, "report"]) == 0
    text = open(rep).read()
    assert all(s in text for s in ("손으로 쓴 글", "409 대신 500", "liveness only", "TC-5 TC-5")) and text.count(suite.BEGIN) == 1
    assert suite.main(["check", "--stage", "results", "--root", root]) == 0
    assert suite.main(["ingest", "--root", root, log]) == 0
    open(rep, "w").write(text.replace(suite.END, ""))
    assert suite.main(["report", "--root", root]) == 1 and "손으로 쓴 글" in open(rep).read()

print("ok")
