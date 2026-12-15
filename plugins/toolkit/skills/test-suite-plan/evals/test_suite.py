"""suite.py 회귀 테스트: python3 evals/test_suite.py

게이트가 잡아야 하는 누락과 우회를 하나씩 만들어 넣고, 그때마다 실패하는지 본다. 깨끗한 계획은 세 단계를 모두 통과해야 한다.
"""
import copy, itertools, json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import suite  # noqa: E402

TESTS = ["test_borrow_ok", "test_borrow_twice", "test_flow", "test_flow_denied", "test_fee", "test_version"]


def junit(states):  # {"test_borrow_ok": "pass" | "fail" | "skip"}
    body = {"pass": "", "fail": '<failure message="assert 500 == 409"/>', "skip": "<skipped/>"}
    return "<testsuites><testsuite>" + "".join(
        f'<testcase classname="tests.test_app" name="{n}">{body[s]}</testcase>' for n, s in states.items()) + "</testsuite></testsuites>"


def base(root):
    for d in ("src", "tests", "docs/tests/runs"): os.makedirs(os.path.join(root, d))
    for n in ("plan.md", "report.md", "report.html"): open(os.path.join(root, "docs/tests", n), "w").write("# x\n\n" + suite.BEGIN + "\n" + suite.END + "\n")
    open(os.path.join(root, "src/app.py"), "w").write("x = 1\n")
    open(os.path.join(root, "tests/test_app.py"), "w").write(
        "".join(f"def {n}():\n    assert call() == 409\n" for n in TESTS) + "# test_only_in_a_comment_x\n"
        "def test_empty(): pass\ndef test_trivial():\n    assert True\n    assert 1 == 1  # ok\ndef test_green():\n    assert call()\n")
    os.makedirs(os.path.join(root, "docs/tests/runs/red"))
    red = lambda name, states: open(os.path.join(root, "docs/tests/runs/red", name), "w").write(junit(states))
    red("api.xml", {**{n: "fail" for n in TESTS}, "test_green": "pass"})
    red("all.xml", {n: "fail" for n in TESTS})
    open(os.path.join(root, "docs/tests/runs/api.xml"), "w").write(junit({n: "pass" for n in TESTS}))
    survey = {k: {"count": 0, "how": "grep"} for k in suite.KINDS}
    survey.update(endpoint={"count": 3, "how": "grep @app"}, flow={"count": 1, "how": "traced"}, rule={"count": 1, "how": "read"})
    case = lambda i, lvl, intent, covers, name, **k: dict(
        id=i, level=lvl, intent=intent, title=i, covers=covers, stack="api", status="written", path="tests/test_app.py",
        test_name=name, result="pass", red={"log": "docs/tests/runs/red/api.xml", "break": "dropped the guard"}, **k)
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
        "runs": [{"stack": "api", "level": "integration", "command": "pytest", "exit": 0, "log": "docs/tests/runs/api.xml"}],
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
    # 선택한 레벨만 조사하고, 실행 기록과 보고서까지 같은 범위로 제한한다.
    for levels in (None, [], "unit", ["unit", "unit"], ["browser"], [[]]):
        broken(d, root, lambda x: x.update(levels=levels), "levels", "plan")
    expected = "unit api integration e2e regression acceptance security accessibility compatibility performance load-stress smoke recovery".split()
    assert suite.LEVELS == expected
    for n in range(1, len(expected) + 1):
        for levels in itertools.combinations(expected, n):
            names = list(levels)
            directory = "docs/tests" if n == 13 else "docs/tests/" + "-".join(names)
            assert suite.select(names[::-1]) == (names, directory)
    assert suite.select(["01,02", "08", "11", "13", "api"])[0] == ["unit", "api", "accessibility", "load-stress", "recovery"]
    assert suite.select(["A", "B", "C", "D"]) == suite.select(["all"]) == (expected, "docs/tests")
    for bad in ([], ["00"], ["14"], ["scenario"], ["api", "unknown"]):
        try: suite.select(bad); raise AssertionError(bad)
        except ValueError: pass

    for n in range(1, 5):
        for levels in itertools.combinations(["unit", "integration", "e2e", "scenario"], n):
            subset = copy.deepcopy(d)
            subset["levels"] = list(levels)
            subset["survey"] = {k: v for k, v in subset["survey"].items() if suite.NEEDS[k].intersection(levels)}
            subset["inventory"] = [x for x in subset["inventory"] if x["kind"] in subset["survey"]]
            if "flow" not in subset["survey"]:
                subset["scenarios"] = []
                if "endpoint" in subset["survey"]: item(subset, "EP-3").pop("standalone")
            kinds = {x["id"]: x["kind"] for x in subset["inventory"]}
            subset["cases"] = [c for c in subset["cases"] if c["covers"][0] in kinds]
            for c in subset["cases"]:
                if c["level"] not in levels:
                    c["level"] = next(l for l in levels if l in suite.NEEDS[kinds[c["covers"][0]]])
            stack = subset["project"]["stacks"][0]
            stack["commands"] = {l: "pytest tests/" + l for l in levels}
            subset["runs"] = []
            for level in levels:
                names = [suite.leaf(c["test_name"]) for c in subset["cases"] if c["level"] == level]
                if not names: continue
                log = f"docs/tests/runs/{level}.xml"
                open(os.path.join(root, log), "w").write(junit({name: "pass" for name in names}))
                subset["runs"].append(dict(stack="api", level=level, command=stack["commands"][level], exit=0, log=log))
            for stage in ("plan", "code", "results"):
                assert not errs(subset, root, stage), (levels, errs(subset, root, stage))
            if levels == ("unit",): unit = subset
            if levels == ("unit", "integration"): pair = subset
    # 각 유형을 단독으로 계획하고 실제 러너 형식의 결과로 검증한다.
    for level in expected:
        single = copy.deepcopy(unit)
        single.update(version=2, levels=[level])
        single["survey"] = {k: {"count": 0, "how": "checked"} for k in suite.KINDS if level in suite.NEEDS[k]}
        kind = {"accessibility": "screen", "api": "endpoint", "recovery": "data"}.get(level, "rule")
        single["inventory"][0].update(kind=kind, no_failure="only version info")
        single["survey"][kind]["count"] = 1
        single["cases"][0].update(level=level, intent="happy")
        single["project"]["stacks"][0]["commands"] = {level: "pytest tests/" + level}
        single["runs"][0].update(level=level, command="pytest tests/" + level)
        assert suite.ingest(single, [single["runs"][0]["log"]], root)[1] == 1
        if level in ("performance", "load-stress"):
            broken(single, root, lambda x: None, "measurement")
            evidence = f"docs/tests/runs/{level}.json"
            single["measurements"] = [dict(case="TC-5", metric="latency", value="mean 2 ms",
                                           criterion="budget 10 ms", environment="local", log=evidence)]
            broken(single, root, lambda x: None, evidence)
            open(os.path.join(root, evidence), "w").write('{"meanMs": 2}')
            broken(single, root, lambda x: x["measurements"][0].update(case="TC-404"), "TC-404")
            broken(single, root, lambda x: x["measurements"][0].pop("criterion"), "criterion")
            if level == "load-stress":
                profile = dict(target="local", environment="local", workload="query", steps=[1], holdMs=10,
                               maxRps=100, maxRequests=10, maxDurationMs=1000, p95Ms=50, errorPct=0, abort="stop on error")
                single["capacity"] = {"TC-5": profile}
                broken(single, root, lambda x: x["capacity"]["TC-5"].pop("maxRequests"), "maxRequests", "plan")
                broken(single, root, lambda x: None, "environment mismatch")
                stage = dict(concurrency=1, durationMs=50, heldMs=10, samples=[dict(elapsedMs=10, ok=True)])
                json.dump(dict(case="TC-5", environment="local", profile=profile, stages=[stage], recoveryMs=0),
                          open(os.path.join(root, evidence), "w"))
                single["measurements"] = [dict(case="TC-5", metric="query", environment="local", log=evidence)]
        assert not errs(single, root), (level, errs(single, root))
        assert f"| {level} | 1 | 1 |" in suite.report(single)[0]
    partial = copy.deepcopy(unit)
    partial.update(version=2, levels=["unit", "recovery"])
    partial["survey"].update({k: {"count": 0, "how": "checked"} for k in suite.KINDS if k not in partial["survey"]})
    broken(partial, root, lambda x: None, "recovery", "plan")
    partial["deferred"] = {"recovery": "복구 대상 없음"}
    assert not errs(partial, root), errs(partial, root)
    assert "복구 대상 없음" in suite.report(partial)[0]
    broken(partial, root, lambda x: x["deferred"].update(unit="also run"), "deferred", "plan")
    broken(partial, root, lambda x: x["deferred"].update(recovery=""), "deferred", "plan")
    broken(partial, root, lambda x: x["runs"][0].update(level="recovery"), "deferred")
    broken(partial, root, lambda x: x["project"]["stacks"][0]["commands"].update(recovery="restore"), "deferred", "plan")
    broken(partial, root, lambda x: x.pop("version"), "levels", "plan")
    broken(partial, root, lambda x: x.pop("levels"), "levels", "plan")
    broken(partial, root, lambda x: x.update(levels=["scenario"]), "levels", "plan")
    broken(unit, root, lambda x: x["survey"].pop("module"), "survey.module", "plan")
    broken(unit, root, lambda x: x["cases"][0].update(level="integration"), "outside", "plan")
    broken(unit, root, lambda x: x["project"]["stacks"][0]["commands"].update(e2e="playwright test"), "outside", "plan")
    broken(unit, root, lambda x: x["project"]["stacks"][0].update(tools={"e2e": {"install": True}}), "outside", "plan")
    broken(unit, root, lambda x: x["runs"][0].update(level="integration"), "outside")
    broken(unit, root, lambda x: (x["cases"].clear(), item(x, "RU-1").update(exclude="all excluded")), "no live case", "plan")
    broken(pair, root, lambda x: x["runs"][0].update(log=x["runs"][1]["log"]), "distinct log")
    broken(pair, root, lambda x: (x["runs"][0].update(exit=1),
           case(x, "TC-5").update(result="fail", failure={"class": "env", "note": "no service"})), "runner result")
    broken(pair, root, lambda x: x["runs"][0].update(level="integration"), "no result for")
    broken(pair, root, lambda x: case(x, "TC-5")["covers"].append("EP-1"), "cannot cover", "plan")
    # 다른 레벨의 동명 결과는 반영하지 않고, 수집되지 않은 과거 통과 결과도 지운다.
    mixed = copy.deepcopy(pair)
    alien = "docs/tests/runs/other.xml"
    open(os.path.join(root, alien), "w").write(junit({"test_fee": "fail"}))
    mixed["runs"].append(dict(mixed["runs"][1], log=alien))
    logs = [os.path.join(root, r["log"]) for r in mixed["runs"]]
    assert suite.ingest(mixed, logs, root)[1] == 4
    assert case(mixed, "TC-5")["result"] == "pass" and mixed["unmapped"]["count"] == 1
    mixed["runs"].pop(0)
    assert suite.ingest(mixed, logs[1:], root)[1] == 3
    assert "result" not in case(mixed, "TC-5")
    try: suite.ingest(mixed, logs, root); raise AssertionError("과거 실행 로그를 받아들였다")
    except ValueError as e: assert "runs" in str(e)
    block = suite.report(unit)[0]
    assert "unit" in block and all(l not in block for l in ("integration", "e2e", "scenario"))
    # --plan이 가리키는 폴더 안의 문서만 인정한다.
    folder = os.path.join(root, "docs/tests/unit")
    os.makedirs(folder)
    scoped = ["--root", root, "--plan", "docs/tests/unit/plan.json"]
    json.dump(unit, open(os.path.join(folder, "plan.json"), "w"))
    assert suite.main(["check", "--stage", "results", *scoped]) == 1
    open(os.path.join(folder, "plan.md"), "w").write("# unit")
    assert suite.main(["ingest", *scoped]) == 0
    assert suite.main(["report", *scoped]) == 0
    assert suite.main(["check", "--stage", "results", *scoped]) == 0
    assert os.path.isfile(os.path.join(folder, "report.md"))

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
    # 계획 단계: 낙관적인 계획
    broken(d, root, lambda x: case(x, "TC-5").update(characterization=True), "record current behaviour", "plan")  # 근거 없는 케이스뿐
    q = copy.deepcopy(d); case(q, "TC-5")["characterization"] = True; q["open_questions"] = ["RU-10은 다른 항목"]
    broken(q, root, lambda x: None, "record current behaviour", "plan")                             # 다른 id의 일부로는 안 된다
    q["open_questions"] = ["RU-1 연체료 기준이 문서에 없다"]; assert errs(q, root, "plan") == []
    broken(d, root, lambda x: case(x, "TC-5").update(intent="happy"), "refusing side", "plan")      # 규칙을 성공 경로로만
    broken(d, root, lambda x: (x["survey"]["external"].update(count=1), x["inventory"].append({"id": "EX-1", "kind": "external", "source": "src/app.py"}),
                               x["cases"].append(dict(case(x, "TC-5"), id="TC-7", covers=["EX-1"], intent="edge"))), "where it fails", "plan")
    broken(d, root, lambda x: (x["survey"]["role"].update(count=1), x["inventory"].append({"id": "RO-1", "kind": "role", "source": "src/app.py"}),
                               item(x, "EP-1").update(risk="high")), "high risk", "plan")           # 권한 케이스 없는 고위험 진입점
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
    # 코드 단계: 빈 껍데기 테스트
    broken(d, root, lambda x: case(x, "TC-1").update(test_name="test_empty"), "asserts nothing", "code")       # 본문이 비었다
    broken(d, root, lambda x: case(x, "TC-1").update(test_name="test_trivial"), "asserts nothing", "code")     # 실패할 수 없는 단언뿐
    broken(d, root, lambda x: case(x, "TC-1").pop("red"), "no red proof", "code")                              # 실패하는 것을 본 적이 없다
    broken(d, root, lambda x: case(x, "TC-1")["red"].update({"break": ""}), "no red proof", "code")
    broken(d, root, lambda x: case(x, "TC-1").update(test_name="test_green"), "did not fail", "code")          # 제품을 깨도 통과한다
    broken(d, root, lambda x: case(x, "TC-1")["red"].update(log="docs/tests/runs/red/all.xml"), "stopped the program", "code")  # 통째로 깨뜨렸다
    broken(d, root, lambda x: case(x, "TC-1")["red"].update(log="src/app.py"), "holds no test results", "code")
    # 결과 단계: 돌리지 않았거나, 손으로 적었거나, 분류하지 않았다
    broken(d, root, lambda x: case(x, "TC-1").pop("result"), "results are never typed in")
    broken(d, root, lambda x: case(x, "TC-1").update(result="fail", failure={"class": "product_bug", "note": "n"}), "never typed in")
    broken(d, root, lambda x: x.update(runs=[]), "runs is empty")
    broken(d, root, lambda x: x["runs"][0].update(log="src/app.py"), "holds no test results")                 # 아무 파일이나 로그로
    broken(d, root, lambda x: x["runs"][0].pop("exit"), "numeric exit")
    broken(d, root, lambda x: case(x, "TC-1").update(result="fail", failure={"class": "env", "note": "no docker"}), "exited non-zero")

    # 실제 실패가 있는 실행: 분류해야 통과한다
    log = os.path.join(root, "docs/tests/runs/api.xml")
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
    g = copy.deepcopy(f); green = os.path.join(root, "docs/tests/runs/green.xml")
    open(green, "w").write(junit({n: "pass" for n in TESTS})); g["runs"][0].update(exit=0, log="docs/tests/runs/green.xml")
    suite.ingest(g, [green]); assert case(g, "TC-2")["turned"] == "assert 500 == 409"
    broken(g, root, lambda x: None, "now passes")                                                             # 실패가 사라졌는데 설명이 없다
    broken(g, root, lambda x: case(x, "TC-2").update(fix={"what": "기대값을 500으로 바꿈"}), "now passes")     # 근거가 없다
    case(g, "TC-2")["fix"] = {"what": "요청 본문의 필드 이름을 고침", "source": "README.md 대출 절"}
    assert errs(g, root) == [], errs(g, root)
    env = copy.deepcopy(f); case(env, "TC-6").update(result="fail", failure={"class": "env", "note": "브라우저 없음"})
    assert errs(env, root) == [], errs(env, root)                                                             # 시작하지 못한 레벨
    open(os.path.join(root, "docs/tests/runs/e2e.log"), "w").write("Error: browser not installed\n")
    env["runs"].append({"stack": "api", "level": "e2e", "command": "playwright test", "exit": 1, "log": "docs/tests/runs/e2e.log"})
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
    plan = os.path.join(root, "docs/tests/plan.json")
    case(f, "TC-5")["characterization"] = True; f["open_questions"] = ["RU-1 연체료 기준이 문서에 없다"]
    json.dump(f, open(plan, "w"), ensure_ascii=False)
    assert suite.main(["report", "--root", root]) == 0
    page = os.path.join(root, "docs/tests/report.html")
    assert os.path.isfile(page)
    assert suite.run_date([], "ko") == ""
    assert suite.run_date([{"at": "2026-12-15T01:00+09:00"}, {"at": "2026-12-14T23:00Z"}, {}], "ko") == "2026년 12월 14일"
    f["project"]["name"] = "A & B <script>alert(1)</script>"
    f["summary"] = "3,466건 모두 통과했습니다."
    f["runs"][0]["at"] = "2026-12-15T00:30:00+09:00"
    json.dump(f, open(plan, "w"))
    rep = os.path.join(root, "docs/tests/report.md")
    open(rep, "a").write("\n## 분석\n손으로 쓴 글\n")
    assert suite.main(["--root", root, "report"]) == 0
    html = open(page).read()
    assert "A &amp; B &lt;script&gt;" in html and "<script>" not in html
    header = html.split("<header>")[1].split("</header>")[0]
    assert "2026년 12월 15일" in header and "unit, integration" not in header
    assert all(s not in html for s in (f["summary"], "손으로 쓴 글", "분석 및 재실행 안내"))
    assert all(s in html for s in ("종류별 결과", "409 대신 500", "<style", "<table", "test_app.py"))
    assert suite.main(["report", "--root", root]) == 0 and open(page).read() == html
    text = open(rep).read()
    assert all(s in text for s in ("손으로 쓴 글", "409 대신 500", "liveness only", "TC-5 TC-5")) and text.count(suite.BEGIN) == 1
    assert suite.main(["check", "--stage", "results", "--root", root]) == 0
    assert suite.main(["ingest", "--root", root, log]) == 0
    open(rep, "w").write(text.replace(suite.END, ""))
    assert suite.main(["report", "--root", root]) == 1 and "손으로 쓴 글" in open(rep).read()

    # 계획 없는 실행은 실제 러너 로그를 집계하고 다른 범위의 로그를 거절한다.
    runs = os.path.join(folder, "runs")
    os.makedirs(runs)
    runfile = os.path.join(folder, "run.json")
    raw = {"version": 2, "lang": "en", "levels": ["unit"], "project": {"name": "test"},
           "runs": [dict(unit["runs"][0], at="2026-12-15T10:00Z", log="docs/tests/unit/runs/example.xml")]}
    open(os.path.join(runs, "example.xml"), "w").write(junit({"test_ok": "pass", "test_problem": "fail", "test_off": "skip"}))
    json.dump(raw, open(runfile, "w"))
    command = ["report", "--root", root, "--plan", "docs/tests/unit/run.json"]
    assert suite.main(command) == 0
    html = open(os.path.join(folder, "report.html")).read()
    assert "2026-12-15" in html and "Analysis and rerun notes" not in html
    assert 'lang="en"' in html and "test_problem" in html and "test_off" in html and "test_ok" in html
    open(os.path.join(runs, "example.xml"), "w").write(junit({"test_off": "skip"}))
    assert suite.main(command) == 0
    assert "test_off" in open(os.path.join(folder, "report.html")).read()
    open(os.path.join(runs, "err.log"), "w").write("runtime unavailable")
    raw["runs"][0].update(log="docs/tests/unit/runs/err.log", exit=1, startup_failure=True)
    json.dump(raw, open(runfile, "w"))
    assert suite.main(command) == 0
    assert "Commands that could not start" in open(os.path.join(folder, "report.html")).read()
    raw["runs"][0].update(log="docs/tests/runs/api.xml")
    json.dump(raw, open(runfile, "w"))
    assert suite.main(command) == 1
    assert suite.main(["report", "--root", root, "--plan", "docs/test/plan.json"]) == 1

    # stamp, changed: 바뀐 파일에 걸린 케이스만 red를 잃는다
    assert suite.main(["changed", "--root", root]) == 1                                   # git 저장소가 아니다
    subprocess.run(["git", "init", "-q", root], check=True)
    assert suite.main(["changed", "--root", root]) == 1                                   # stamp가 없다
    open(os.path.join(root, "src/other.py"), "w").write("y = 1\n")
    f["inventory"].append({"id": "MOD-1", "kind": "module", "source": "src/other.py"}); case(f, "TC-5")["covers"] = ["MOD-1"]
    readme = os.path.join(root, "README.md"); open(readme, "w").write("# x\n연체료는 하루 100원\n배송비 3000원\n")
    item(f, "RU-1")["source"] = "README.md:2"; case(f, "TC-6")["covers"] = ["EP-3", "RU-1"]
    json.dump(f, open(plan, "w"), ensure_ascii=False)
    os.makedirs(os.path.join(root, "docs/test"))
    open(os.path.join(root, "docs/test/plan.json"), "w").write("legacy")
    assert not any(p.startswith(("docs/tests/", "docs/test/")) for p in suite.listing(root))
    assert suite.main(["stamp", "--root", root]) == 0
    old, c = json.load(open(os.path.join(root, "docs/tests/stamp.json"))), copy.deepcopy(f)
    assert old["lines"] == {"RU-1": "연체료는 하루 100원"}, old["lines"]
    now = lambda: suite.listing(root)
    assert suite.changed(c, old, now(), root) == [] and all(x.get("red") for x in c["cases"])
    open(os.path.join(root, "src/other.py"), "w").write("y = 2\n"); open(os.path.join(root, "src/new.py"), "w").write("z = 1\n")
    open(readme, "w").write("# x\n\n새 절\n연체료는 하루 100원\n배송비 2500원\n")                 # 다른 줄만 바뀌고 줄 번호가 밀렸다
    assert suite.changed(c, old, now(), root) == ["changed README.md  no item or case here: read what is new",
                                                  "added src/new.py  no item or case here: read what is new",
                                                  "changed src/other.py  items MOD-1  cases TC-5"]
    assert [x["id"] for x in c["cases"] if not x.get("red")] == ["TC-5"]
    broken(c, root, lambda x: None, "no red proof", "code")
    open(readme, "w").write("# x\n연체료는 하루 200원\n")                                         # 그 항목의 줄이 바뀌었다
    assert suite.changed(c, old, now(), root)[0] == "changed README.md  items RU-1  cases TC-6"

print("ok")
