"""Exercise report-only capacity analysis with synthetic runner files, without network traffic."""
import json, subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import suite

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    folder = root / "docs/tests/load-stress"
    runs = folder / "runs"
    runs.mkdir(parents=True)
    (runs / "suite.xml").write_text('<testsuite><testcase name="search"/></testsuite>')
    limits = dict(target="isolated-staging", environment="stage A", workload="search", steps=[1, 2],
                  holdMs=10, maxRps=100, maxRequests=10, maxDurationMs=1000,
                  p95Ms=50, errorPct=0, abort="stop on readiness loss")
    row = dict(case="search", metric="search", environment="stage A", log="docs/tests/load-stress/runs/data.json")
    plan = dict(version=2, levels=["load-stress"], lang="ko", capacity={"search": limits}, measurements=[row],
                runs=[dict(stack="api", level="load-stress", log="docs/tests/load-stress/runs/suite.xml")])
    def stage(n, *times):
        return dict(concurrency=n, durationMs=max(50, *times), heldMs=10,
                    samples=[dict(elapsedMs=t, ok=True) for t in times])
    raw = dict(profile=limits, case="search", environment="stage A", stages=[stage(1, 10), stage(2, 20, 30, 40)], recoveryMs=80)
    def render(*expected, error=False):
        (runs / "data.json").write_text(json.dumps(raw))
        path = folder / "run.json"
        path.write_text(json.dumps(plan))
        assert suite.main(["report", "--root", tmp, "--plan", str(path)]) == int(error)
        if error: return
        for ext in ("html", "md"):
            text = (folder / ("report." + ext)).read_text()
            for value in expected: assert value in text, value

    render("성능 및 부하 측정 요약", "최대 동시 발송", "최대 동시 처리", "미기록", "응답 시간 (ms)",
           "최고 안정 단계", "승인 상한 2건까지 통과", "실제 상한 미확인", "80.00 ms")
    for ext in ("html", "md"):
        report = (folder / ("report." + ext)).read_text()
        assert report.index("성능 및 부하 측정 요약") < report.index("종류별 결과")
        assert "평균 25.00 ms, 최소" not in report
    assert "| 10.00 | 25.00 | 25.00 | 40.00 | 40.00 |" in report
    assert "| 20.00 | 30.00 | 30.00 | 40.00 | 40.00 |" in report
    assert "| 2건 | 미관측 | 60.00 | 80.00 ms |" in report
    raw.update(maxBatch=2, peakInFlight=2)
    render("2건", "25.00")
    raw["peakInFlight"] = 3
    render(error=True)
    raw.pop("peakInFlight")
    raw.pop("maxBatch")
    raw["stages"] = [stage(1, 10, 10, 10, 10), stage(2, 15, 20)]
    render("17.50")
    md = (folder / "report.md").read_text()
    assert "| 2건 | 미관측 | 80.00 |" in md and "| 40.00 |" in md
    before = (folder / "report.md").read_bytes()
    render()
    assert (folder / "report.md").read_bytes() == before
    raw.update(stages=[stage(1, 50), stage(2, 20, 70)], recoveryMs=None)
    render("미확인", "인접 단계", "p95 기준 초과", "45.00", "70.00")
    assert "| 1건 | 2건 |" in (folder / "report.md").read_text()
    limits["steps"] = [1, 3]
    raw["stages"][1] = stage(3, 20, 20, 70)
    render("미측정 2건")
    limits["steps"] = [1, 5]
    raw["stages"][1] = stage(5, 20, 20, 20, 20, 70)
    render("미측정 2~4건", "30.00")
    limits["steps"] = [1, 2]
    raw["stages"][1] = stage(2, 20, 70)
    raw["stages"][1]["heldMs"] = 5
    render("2건 측정 불완전", "실제 상한 미확인")
    render("불완전")
    raw["stages"] = [stage(1, 10)]
    raw["stages"][0]["samples"][0]["ok"] = False
    render("오류율 기준 초과", "100.00%")
    render("첫 단계부터 기준 초과", "100.00%")
    raw["stages"][0]["heldMs"] = 0
    render("실제 상한 미확인", "불완전")
    raw["stages"] = [stage(1, 10), stage(2, 2, 3)]
    render("불완전")
    raw["stages"][1].update(samples=[], durationMs=0, heldMs=0, stopReason="monitor lost")
    render("불완전", "monitor lost", "실제 상한 미확인")
    raw["stages"] = [stage(1, 70), stage(2, 10, 10)]
    render(error=True)
    raw["stages"] = [stage(2, 5)]
    render(error=True)
    raw["stages"] = [stage(1, -1)]
    render(error=True)
    raw["stages"] = [stage(1, 10)]
    render("다음 미측정 단계 2건")
    plan["lang"] = "en"
    render("Capacity bounds", "Next untested step 2", "10.00")
    plan["lang"] = "ko"
    limits["maxRequests"] = 0
    render(error=True)
    limits.update(maxRequests=10, maxDurationMs=5)
    render(error=True)
    limits["maxDurationMs"] = 1000
    limits["target"] = "production"
    render(error=True)
    limits["target"] = "local"
    raw["environment"] = "other"
    render(error=True)
    raw["environment"] = "stage A"
    raw["profile"] = dict(limits, steps=[1, 3])
    render(error=True)
    plan["measurements"] = []
    render(error=True)

    plan.update(capacity={}, measurements=[dict(row, format="latency", criterion="p95 ≤ 50 ms")], lang="en")
    raw = dict(case="search", environment="stage A", samples=stage(1, 1, 4, 10)["samples"])
    raw["maxBatch"] = 3
    render("Performance and load summary", "Largest batch", "Peak in-flight", "Not recorded")
    raw["maxBatch"] = -1
    render(error=True)
    raw["maxBatch"] = 3
    render("Response time (ms)", "Median")
    assert "| 1.00 | 5.00 | 4.00 | 10.00 | 10.00 |" in (folder / "report.md").read_text()
    plan.update(lang="ko", measurements=[dict(row, value="평균 5 ms", criterion="p95 ≤ 50 ms", maxBatch=3)])
    render("최대 동시 요청 수 (발송)", "미기록")
    assert "| 부하 및 스트레스 | search search | 3건 | 미기록 |" in (folder / "report.md").read_text()

    # Archived summaries use the same numeric columns without re-running or parsing prose.
    archived = dict(count=3, errors=1, minMs=1, meanMs=5, medianMs=4, p95Ms=10, maxMs=10, durationMs=1500)
    plan["measurements"][0]["value"] = archived
    render("최대 동시 발송", "응답 시간 (ms)", "33.33%", "미기록")
    md = (folder / "report.md").read_text()
    assert "| 3 | 3건 | 미기록 | 1.50 | 2.00 | 1 | 33.33% |" in md
    assert "| 1.00 | 5.00 | 4.00 | 10.00 | 10.00 |" in md
    assert "<summary>실행 기록 (1)</summary>" in md and "## 실패한 케이스" not in md
    archived["errors"] = 4
    render(error=True)
    archived.update(errors=0, p95Ms=11)
    render(error=True)

# Refuse invalid profiles before the helper starts even a harmless local command.
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    path = root / "docs/tests/load-stress/run.json"
    path.parent.mkdir(parents=True)
    plan.update(project={"stacks": [{"id": "api"}]}, runs=[], capacity={"search": limits})
    cmd = [sys.executable, "-B", str(Path(suite.__file__).with_name("capture.py")), "--plan", str(path),
           "--stack", "api", "--level", "load-stress", "--", sys.executable, "-c", "open('called', 'w').close()"]
    for target in ("production", "shared"):
        limits["target"] = target
        path.write_text(json.dumps(plan))
        assert subprocess.run(cmd, cwd=root, capture_output=True).returncode == 2
        assert not (root / "called").exists()
    limits["target"] = "local"
    del limits["maxRequests"]
    path.write_text(json.dumps(plan))
    assert subprocess.run(cmd, cwd=root, capture_output=True).returncode == 2
    assert not (root / "called").exists()
    limits["maxRequests"] = 10
    path.write_text(json.dumps(plan))
    assert subprocess.run(cmd, cwd=root, capture_output=True).returncode == 0
    assert (root / "called").exists()
    assert subprocess.run(cmd, cwd=root, capture_output=True).returncode == 2
    assert subprocess.run(cmd[:cmd.index("--")] + ["--slot", "2"] + cmd[cmd.index("--"):],
                          cwd=root, capture_output=True).returncode == 2
print("capacity ok")
