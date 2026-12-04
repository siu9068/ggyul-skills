"""전수 감사 루프 회귀 테스트: python3 evals/test_audit.py

모든 주장이 단위 하나에 들어가는지, 감사 뒤 고친 단위는 다시 감사 대상이 되는지,
차단 지적(WRONG, high, medium)이 남은 단위는 통과하지 않는지, --final 빌드가 미감사 단위를 막는지 본다.
"""
import copy, json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "scripts")
sys.path.insert(0, SCRIPTS)
import audit, build  # noqa: E402

BASE = json.load(open(os.path.join(HERE, "..", "assets", "example.atlas.json")))


def run(*args):
    return subprocess.run([sys.executable, os.path.join(SCRIPTS, "audit.py"), *args], capture_output=True, text=True)


def claims(o, path="atlas"):
    """Every string leaf outside coverage: each must sit inside some unit."""
    if isinstance(o, dict):
        for k, v in o.items():
            if k != "coverage" and not k.startswith("_"): yield from claims(v, f"{path}.{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o): yield from claims(v, f"{path}[{i}]")
    elif isinstance(o, str):
        yield o


# 1. 모든 문자열 주장이 어떤 단위 안에 있다
us = audit.units(BASE)
blob = json.dumps([u["payload"] for u in us], ensure_ascii=False)
lost = [c for c in claims(BASE) if json.dumps(c, ensure_ascii=False)[1:-1] not in blob]
assert not lost, f"claims outside every unit: {lost[:3]}"
assert len({u["uid"] for u in us}) == len(us), "uids must be unique"
# 계산된 배치(_view, _at)는 해시에 들어가지 않는다
placed = copy.deepcopy(BASE); build.place(placed)
assert [u["hash"] for u in audit.units(placed)] == [u["hash"] for u in us]

with tempfile.TemporaryDirectory() as tmp:
    at = os.path.join(tmp, "atlas.json"); json.dump(BASE, open(at, "w"), ensure_ascii=False)
    r1 = os.path.join(tmp, "r1")
    out = run("slice", at, r1, "--repo", tmp)
    assert out.returncode == 0, out.stderr
    man = json.load(open(os.path.join(r1, "manifest.json")))
    assert len(man["units"]) == len(us)
    for b in ("BRIEF.md", "VERIFY.md", "FIX.md"): assert os.path.exists(os.path.join(r1, b)), b
    names = sorted(man["slices"])
    # 2. 첫 조각: 차단 지적 1건(확인됨), 낮은 지적 1건. 둘째 조각: 차단 지적 1건이지만 검증자가 기각. 셋째 조각: 결과 없음
    s1, s2 = names[0], names[1]
    bad_uid = man["slices"][s1][0]; low_uid = man["slices"][s1][1]; rej_uid = man["slices"][s2][0]
    json.dump({"findings": [{"uid": bad_uid, "grade": "WRONG", "severity": "medium", "claim": "x", "code": "y", "evidence": []},
                            {"uid": low_uid, "grade": "PARTIAL", "severity": "low"}]}, open(os.path.join(r1, f"res-{s1}.json"), "w"))
    down_uid = man["slices"][s2][1]
    json.dump({"findings": [{"uid": rej_uid, "grade": "PARTIAL", "severity": "high"},
                            {"uid": down_uid, "grade": "PARTIAL", "severity": "medium"}]}, open(os.path.join(r1, f"res-{s2}.json"), "w"))
    json.dump([{"key": f"{s1}#0", "verdict": "CONFIRMED"}], open(os.path.join(r1, f"ver-{s1}.json"), "w"))
    json.dump([{"key": f"{s2}#0", "verdict": "REJECTED"}, {"key": f"{s2}#1", "verdict": "CONFIRMED", "severity": "low"}],
              open(os.path.join(r1, f"ver-{s2}.json"), "w"))
    out = run("tally", at, r1, "--by", "test")
    assert out.returncode == 0, out.stderr
    d = json.load(open(at)); led = d["coverage"]["audit"]["ledger"]
    assert bad_uid not in led, "a unit with a confirmed blocking finding must not pass"
    assert low_uid in led and rej_uid in led, "low findings and rejected findings do not block"
    assert down_uid in led, "a finding the verifier downgraded to low does not block"
    assert len(led) == len(man["slices"][s1]) - 1 + len(man["slices"][s2]), "slices without a result stay unaudited"
    rnd = d["coverage"]["audit"]["rounds"][-1]
    assert rnd["blocking"] == 3 and rnd["rejected"] == 1 and rnd["to_fix"] == 1
    fix = json.load(open(os.path.join(r1, "fix-01.json")))
    assert bad_uid in fix["units"] and fix["low"]
    # 이미 통과한 단위도 다음 감사에서 확인된 차단 지적이 나오면 원장에서 빠진다
    rX = os.path.join(tmp, "rX"); dd = json.load(open(at))
    json.dump(dd, open(at + ".bak", "w"), ensure_ascii=False)
    assert run("slice", at, rX, "--all").returncode == 0
    manX = json.load(open(os.path.join(rX, "manifest.json"))); sX = sorted(manX["slices"])[0]
    json.dump({"findings": [{"uid": low_uid, "grade": "WRONG", "severity": "medium"}]}, open(os.path.join(rX, f"res-{sX}.json"), "w"))
    assert run("tally", at, rX, "--by", "test").returncode == 0
    assert low_uid not in json.load(open(at))["coverage"]["audit"]["ledger"]
    os.replace(at + ".bak", at)
    # 3. 수정 적용: 고친 단위는 다시 감사 대상이고, 통과했던 단위도 고치면 다시 대상이다
    unit = fix["units"][bad_uid]
    patched = dict(unit, desc=(unit.get("desc") or "") + " 고침") if isinstance(unit, dict) else unit
    low_now = next(u["payload"] for u in audit.units(d) if u["uid"] == low_uid)
    json.dump({bad_uid: patched, low_uid: dict(low_now, note="x")}, open(os.path.join(r1, "patch-fix-01.json"), "w"), ensure_ascii=False)
    assert run("apply", at, os.path.join(r1, "patch-fix-01.json")).returncode == 0
    d = json.load(open(at)); due = {u["uid"] for u in audit.stale(d)}
    assert bad_uid in due and low_uid in due and rej_uid not in due
    # 새 단위 추가: 다음 회차 대상이 된다
    json.dump({"+pitfalls#1": {"title": "새 함정", "what": "설명", "evidence": []}}, open(os.path.join(r1, "patch-new.json"), "w"), ensure_ascii=False)
    assert run("apply", at, os.path.join(r1, "patch-new.json")).returncode == 0
    d = json.load(open(at)); assert any("새 함정" in u["uid"] for u in audit.stale(d))
    # 4. --final: 남은 단위가 있으면 실패, 모두 통과하면 성공
    out = subprocess.run([sys.executable, os.path.join(SCRIPTS, "build.py"), at, "--repo", tmp, "--out", os.path.join(tmp, "p.html"), "--final"],
                         capture_output=True, text=True)
    assert out.returncode == 1 and "not passed the full audit" in out.stdout, out.stdout[-400:]
    d["coverage"]["audit"]["ledger"] = {u["uid"]: u["hash"] for u in audit.units(d)}
    build.errors.clear(); build.warns.clear(); build.FINAL = True
    build.check_audit(d)
    assert not build.errors, build.errors
    build.FINAL = False
    # 5. 다음 회차 slice는 남은 단위만 담는다
    json.dump(d, open(at, "w"), ensure_ascii=False)
    out = run("slice", at, os.path.join(tmp, "r3"))
    assert out.stdout.startswith("0 of"), out.stdout
print("audit ok")
