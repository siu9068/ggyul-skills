"""Validate saved measurement evidence and compute report rows offline."""
import json, math, statistics
from pathlib import Path


def require(condition, message):
    if not condition: raise ValueError(message)


def number(x):
    return type(x) in (float, int) and math.isfinite(x) and x >= 0


def validate_profile(p):
    require(isinstance(p, dict) and p.get("target") in ("local", "isolated-staging"),
            "capacity target must be local or isolated-staging")
    steps = p.get("steps")
    require(isinstance(steps, list) and steps and all(type(n) is int and n > 0 for n in steps)
            and steps == sorted(set(steps)), "capacity steps must be increasing positive integers")
    for key in ("holdMs", "maxRps", "p95Ms"):
        require(number(p.get(key)) and p[key] > 0, f"capacity needs positive {key}")
    require(number(p.get("errorPct")) and p["errorPct"] < 100, "capacity needs errorPct in [0,100)")
    require(type(p.get("maxRequests")) is int and p["maxRequests"] >= sum(steps),
            "capacity maxRequests must cover the planned steps")
    require(number(p.get("maxDurationMs")) and p["maxDurationMs"] >= len(steps) * p["holdMs"],
            "capacity maxDurationMs must cover the planned holds")
    for key in ("environment", "workload", "abort"):
        require(isinstance(p.get(key), str) and p[key].strip(), f"capacity needs {key}")


def latency(samples, duration=None):
    require(isinstance(samples, list) and samples and all(isinstance(s, dict) and number(s.get("elapsedMs"))
            and type(s.get("ok")) is bool for s in samples), "expected elapsedMs and ok for each request")
    times = sorted(s["elapsedMs"] for s in samples)
    n = len(times)
    errors = sum(not s["ok"] for s in samples)
    stats = dict(count=n, errors=errors, minMs=times[0], meanMs=statistics.mean(times),
                 medianMs=statistics.median(times), p95Ms=times[math.ceil(n * .95) - 1], maxMs=times[-1])
    if duration is not None:
        require(number(duration) and duration > 0, "nonempty stage needs positive durationMs")
        stats["durationMs"] = duration
    return stats


def validate_stats(stats):
    count, errors = stats.get("count"), stats.get("errors")
    require(type(count) is int and count > 0 and type(errors) is int and 0 <= errors <= count,
            "invalid request count or errors")
    times = [stats.get(k) for k in ("minMs", "medianMs", "p95Ms", "maxMs")]
    require(all(map(number, times)) and times == sorted(times) and number(stats.get("meanMs"))
            and times[0] <= stats["meanMs"] <= times[-1], "invalid latency statistics")
    if "durationMs" in stats:
        require(number(stats["durationMs"]) and stats["durationMs"] > 0, "invalid durationMs")


def concurrency_counts(data, upper=None):
    counts = {k: data.get(k) for k in ("maxBatch", "peakInFlight")}
    for key, value in counts.items():
        if value is not None:
            require(type(value) is int and value > 0 and (upper is None or value <= upper),
                    f"invalid {key} for the measured requests")
    return counts


def capacity_rows(row, profile, data, ko):
    def tr(korean, english): return korean if ko else english
    steps = profile["steps"]
    stages = data.get("stages")
    require(row["environment"] == profile["environment"] and data.get("profile") == profile, "capacity profile differs from the plan")
    require(isinstance(stages, list) and 0 < len(stages) <= len(steps), "missing or excess stages")
    criterion = f"p95 ≤ {profile['p95Ms']} ms, {tr('오류율', 'errors')} ≤ {profile['errorPct']}%, {profile['holdMs']} ms"
    def result(label, value):
        return dict(row, metric=f"{row['metric']} / {label}", value=value, criterion=criterion)

    stable, breach, peak = None, None, 0
    samples, duration = [], 0
    for i, stage in enumerate(stages):
        n = steps[i]
        require(isinstance(stage, dict) and type(stage.get("concurrency")) is int and stage["concurrency"] == n,
                "capacity stages must follow the approved steps")
        ms, held = stage.get("durationMs"), stage.get("heldMs")
        require(number(ms) and number(held) and held <= ms, "invalid durationMs or heldMs")
        batch, reason = stage.get("samples"), stage.get("stopReason")
        if batch == []:
            require(i == len(stages) - 1 and not held and isinstance(reason, str) and reason.strip(),
                    "empty final stage needs a stopReason")
            verdict = "incomplete"
            yield result(tr(f"동시 요청 {n}", f"concurrency {n}"), tr("불완전", "incomplete") + f", n=0, {reason}")
            break
        stats = latency(batch, ms)
        counts = concurrency_counts(stage, min(n, len(batch)))
        p95, rate = stats["p95Ms"], 100 * stats["errors"] / len(batch)
        rps = len(batch) * 1000 / ms
        require(rps <= profile["maxRps"], "stage exceeds approved maxRps")
        samples.extend(batch)
        duration += ms
        require(len(samples) <= profile["maxRequests"] and duration <= profile["maxDurationMs"],
                "measurements exceed the approved request count or duration")
        work = math.fsum(s["elapsedMs"] for s in batch)
        if (reason or held < profile["holdMs"] or len(batch) < n or work < n * held or work > n * ms
                or counts["peakInFlight"] not in (None, n)):
            verdict = "fail" if rate > profile["errorPct"] else "incomplete"
            state = tr("불완전", "incomplete") + (f", {reason}" if reason else "")
        elif p95 > profile["p95Ms"] or rate > profile["errorPct"]:
            exceeded = []
            if p95 > profile["p95Ms"]: exceeded.append("p95")
            if rate > profile["errorPct"]: exceeded.append(tr("오류율", "errors"))
            state = ", ".join(exceeded) + tr(" 기준 초과", " over budget")
            breach, verdict = n, "fail"
        else:
            state, verdict = tr("안정", "stable"), "pass"
            stable, peak = n, max(peak, rps)
        require(stable == n or i == len(stages) - 1, "unexpected stage after stop condition")
        label = tr(f"동시 요청 {n}", f"concurrency {n}")
        yield dict(result(label, stats), state=state, heldMs=held, verdict=verdict, **counts)

    if samples:
        overall = result(tr("전체 요청", "all requests"), latency(samples, duration))
        highest = max(s["concurrency"] for s in stages if s["samples"])
        overall.update(concurrency_counts(data, min(highest, len(samples))))
        if overall["peakInFlight"] is not None:
            require(overall["peakInFlight"] >= (breach or stable or 0), "peakInFlight below a sustained step")
        overall["verdict"] = verdict
        yield overall
    require("recoveryMs" in data, "record recoveryMs or null")
    recovery = data["recoveryMs"]
    require(recovery is None or number(recovery), "invalid recoveryMs")
    if breach:
        if not stable:
            gap = tr("첫 단계부터 기준 초과", "First step over budget")
        elif breach == stable + 1:
            gap = tr("인접 단계에서 기준 초과", "Adjacent steps bracket the breach")
        else:
            first, last = stable + 1, breach - 1
            interval = str(first) if first == last else f"{first}~{last}"
            gap = tr(f"미측정 {interval}건", f"Untested concurrency {interval}")
    else:
        if stable != n:
            gap = tr(f"{n}건 측정 불완전", f"Incomplete step {n}")
        elif len(stages) < len(steps):
            next_step = steps[len(stages)]
            gap = tr(f"다음 미측정 단계 {next_step}건", f"Next untested step {next_step}")
        else:
            gap = tr(f"승인 상한 {n}건까지 통과", f"Passed through approved ceiling {n}")
        gap += tr(". 실제 상한 미확인", ". Actual limit unknown")
    summary = result(tr("수용량", "capacity"), gap)
    no_breach = tr("완료 단계 모두 통과", "All completed steps passed") if stable else tr("완료 단계 없음", "No completed steps")
    summary["comparison"] = [f"{row['case']} {profile['workload']}", row["environment"],
                             tr(f"{stable}건", str(stable)) if stable else tr("미확인", "Unconfirmed"),
                             tr(f"{breach}건", str(breach)) if breach else no_breach,
                             f"{peak:.2f}" if stable else tr("미확인", "Unconfirmed"),
                             tr("미확인", "Unconfirmed") if recovery is None else f"{recovery:.2f} ms", gap]
    yield summary


def measurement_rows(d, root, folder):
    """Resolve raw logs once for both HTML and Markdown. Never rewrite runner verdicts."""
    ko = d.get("lang") == "ko"
    cases = {}
    for case in d.get("cases", []):
        if case.get("status") == "skipped" or (case.get("failure") or {}).get("class") == "env": continue
        key = case.get("id")
        if key in cases and (case.get("level") in ("performance", "load-stress")
                             or cases[key].get("level") in ("performance", "load-stress")):
            raise ValueError(f"{key}: use unique names for measured cases")
        cases[key] = case
    profiles = d.get("capacity", {})
    seen = set()
    for row in d.get("measurements", []):
        key = row.get("case")
        require(key in cases and cases[key].get("result") in ("pass", "fail"), f"{key}: measurement needs an executed case")
        for field in ("metric", "environment", "log"):
            require(isinstance(row.get(field), str) and row[field].strip(), f"{key}: missing measurement {field}")
        path = (Path(root) / row["log"]).resolve()
        require(Path(folder).resolve() / "runs" in path.parents and path.is_file() and path.stat().st_size,
                f"{key}: missing measurement log in runs/: {row['log']}")
        if key in profiles or row.get("format") == "latency":
            data = json.loads(path.read_text(encoding="utf-8"))
            require(isinstance(data, dict) and data.get("case") == key and data.get("environment") == row["environment"],
                    f"{key}: measurement case or environment mismatch")
            if key in profiles:
                require(key not in seen, f"{key}: duplicate capacity measurement")
                yield from capacity_rows(row, profiles[key], data, ko)
                seen.add(key)
                continue
            row = dict(row, value=latency(data.get("samples"), data.get("durationMs")),
                       **concurrency_counts(data, len(data.get("samples", []))))
        elif isinstance(row.get("value"), dict):
            validate_stats(row["value"])
            if "heldMs" in row:
                require(number(row["heldMs"]) and row["heldMs"] <= row["value"].get("durationMs", -1)
                        and isinstance(row.get("state"), str) and row["state"].strip(), "invalid stage evidence")
                require(row.get("verdict", "pass") in ("pass", "fail", "incomplete"), "invalid stage verdict")
            concurrency_counts(row, row["value"]["count"])
        else:
            concurrency_counts(row)
            require(isinstance(row.get("value"), str) and row["value"].strip(), f"{key}: missing measurement value")
        require(isinstance(row.get("criterion"), str) and row["criterion"].strip(), f"{key}: missing measurement criterion")
        seen.add(key)
        yield row
    for key, case in cases.items():
        if case.get("level") in ("performance", "load-stress") or case.get("measured"):
            require(key in seen, f"{key}: missing measurement")
