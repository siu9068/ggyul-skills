# Stable request concurrency

Resolve [environment and access](environments.md) first. For production plan observation only.
Use this option of `load-stress` only for an explicit capacity request. Keep ordinary bounded
checks local. A report-only request reads saved evidence and sends no traffic.

## Agree on one measurement

Identify the specific operation or fixed workload mix, data volume, request timeouts, version,
instance sizes and counts, DB and cache settings, and differences from production. Name the
environment in the report. A health check describes only that route. Concurrent requests,
connected users and requests per second measure different things.

Use a disposable local instance or a dedicated, disposable staging replica owned by the project.
Verify the actual destination and every downstream dependency, including redirects, data stores,
queues and external integrations. Use synthetic data and isolated dependencies. Reject production,
public targets, shared infrastructure and unclear ownership or routing. A profile label cannot
prove isolation.

Record the exact target, workload, source of the acceptance criteria, approved window, hard
time and request limits including warmup and recovery, and cleanup in plan.md or the
standalone run record. Obtain explicit
approval for that scope and one run before sending traffic. If inputs are missing, ask for them
together or defer the capacity case with a reason. Never turn an ordinary run into a capacity run.

In plan.json put a profile in `capacity` keyed by the load-stress case id. For a standalone
run use the unique full runner test name in run.json. The numbers below are fixture data only.

```json
{"capacity":{"TC-1":{"target":"isolated-staging","environment":"catalog-test","workload":"catalog search",
  "steps":[1,2],"holdMs":10,"maxRps":100,"maxRequests":10,"maxDurationMs":1000,
  "p95Ms":50,"errorPct":0,
  "abort":"Stop on readiness loss or telemetry loss"}}}
```

Use `local` or `isolated-staging` and a verified environment identifier. Enforce `maxRequests`
and `maxDurationMs` across the entire run including probes. The report can only cross-check
the recorded stages. List increasing concurrency steps with a fixed hold time.
The last step is the approved ceiling. Set p95 latency and error percentage budgets from
documented or explicitly approved criteria. Keep hard safety limits independent of these budgets.

## Write and run

Use the project's reviewed runner. Keep the capacity command separate and opt-in. It must enforce
the exact destination, concurrency, rate, request and time bounds itself, with a stop control.
Verify this offline during writing with local fixtures, including a known failing response.
Never send staging traffic during discovery, proofs, trial runs, coverage or automatic retries.
If the tool cannot enforce limits or measure actual in-flight concurrency, defer.

Verify readiness and measure a baseline. Exclude warmup, transitions and recovery probes from
the stage samples. Observe the approved steps in order. Stop immediately on an abort condition,
unexpected side effects, lost monitoring or an exhausted budget. End the series at the first
incomplete or over-budget step. Never extend the ceiling to find a failure. Stop new work,
drain outstanding requests safely, check restoration against the agreed baseline within the
approved window, and clean up. Save partial evidence even on abort.

Use the named runner assertion for the agreed service requirement. A discovery boundary alone
does not establish a product defect. Keep the runner verdict independent of the observed bound.

## Evidence and interpretation

Save JSON under the selected runs/ directory with `case`, `environment`, an exact copy of the
approved `profile`, an ordered `stages` array and `recoveryMs` from load removal to verified
restoration. Use null when unconfirmed and explain why in report.md. Keep native logs too.
In the raw JSON and in each nonempty stage record `maxBatch` (largest group actually sent together) and `peakInFlight`
(highest number of simultaneously outstanding requests observed during measurement).
Use null for unavailable values. Neither the planned ceiling nor the stable step is a peak
measurement. Each stage has this shape.

```json
{"concurrency":1,"durationMs":50,"heldMs":10,"maxBatch":1,"peakInFlight":1,
 "samples":[{"elapsedMs":10,"ok":true}]}
```

Record `heldMs` from in-flight observations as the time actually spent at the requested
concurrency within `durationMs`. A configured client count or brief peak is insufficient.
Include a nonempty `stopReason` on interruption or generator saturation. The last stage can
have zero samples with zero held time and a stop reason. Include each attempt once, including failures and timeouts
with observed elapsed time and `ok:false`. Keep the stop reason and supporting observations.
If no samples exist, report the interruption and no stable step. Never claim a pass from absent evidence.

Add one `measurements` row with `case`, `metric` naming the workload, `environment` and `log`.
The report derives latency statistics, request counts, errors and throughput from the samples.
It uses nearest-rank p95, pools requests for means and divides total attempts by total measured
stage time with samples for RPS. Overall figures include partial stages. Peak stable RPS excludes them.

Report the highest sustained step meeting both budgets and the first complete breach, including
which budget was exceeded. If all pass, state the tested lower bound and that the limit is
unknown. If the first fails, no stable step was established. A truncated stage gives no upper
bound. Never interpolate between steps or extrapolate to production.

## Planning from the observed bounds

Lead with the report's side-by-side comparison for each workload and environment. Quote the
concurrency, mean, p95, observed maximum, RPS and error rate at the highest stable step and
first complete breach. Keep the response-time budget separate from the slowest observed request.
An error-only breach gives no latency ceiling. Peak stable RPS can occur at a lower step.

Use the unmeasured interval for follow-up planning. With adjacent steps report the observed
transition under these conditions. With a single passing bound, state the approved ceiling and
the missing upper bound. Resolve incomplete measurements before drawing conclusions. Any new
live run needs its own approved scope. Never treat these observations as a guaranteed limit.
