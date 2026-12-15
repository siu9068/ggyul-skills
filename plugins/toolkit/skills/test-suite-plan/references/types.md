# What qualifies for each test type

Use the selected rows to survey, implement, filter existing tests and report evidence. A runner or
directory name alone does not establish a type. Inspect the assertion. Give a case one primary
`level` even when it serves multiple goals. Reuse its evidence by reference without double counting.
For each selected type record a live case or a concrete reason in `deferred`.

| Type | What to exercise and verify |
|---|---|
| unit | Isolate a module from I/O. Check branches, error values and boundaries. |
| api | Send requests through real routing. Check status, headers, schema, validation and role restrictions against the published contract. |
| integration | Exercise real component wiring across a boundary, such as a service writing to a disposable database. Assert the stored effect. |
| e2e | Start the built app or binary. Drive a user journey and verify visible outcomes across steps. |
| regression | Link a changed path or previous bug to its expected behaviour. Replay the reproducer or baseline fixture and check the affected boundary. |
| acceptance | Cite a requirement and check its observable acceptance criteria with given inputs, actions and outcomes. Record multi-step journeys as scenarios. |
| security | Check documented access policy and safe defaults with local fixtures and synthetic roles. Verify permitted and denied outcomes. Keep secrets out of evidence. No active probing of external targets. |
| accessibility | Check the relevant screen's accessible names, keyboard traversal, focus and error announcements. Record which automated checks ran and which manual checks remain. |
| compatibility | List supported environments from project policy. Run the same contract on each available target and name untested versions, devices or browsers. |
| performance | Measure a defined operation on fixed data after warmup. Record environment, sample count, metric, units and comparison with a documented budget or approved baseline. |
| load-stress | Use bounded local checks by default. For an explicit capacity request follow [capacity.md](capacity.md) for targets, limits and evidence. Record concurrency, duration, throughput, latency, errors and return to baseline. |
| smoke | Start a fresh build, check readiness and a minimal critical operation. Stop the instance afterwards. |
| recovery | On a disposable copy, record initial state, apply the change and exercise the documented rollback or restore. Check data integrity, readiness and any stated recovery objective. |

## Execution limits

Apply [environment selection and access questions](environments.md) for performance and
load-stress. Production observation is a separate planning task. Only approved, isolated
staging may host remote performance or capacity measurements. For either, verify the exact
target, bounds, abort conditions and one-run approval before execution.

Before any command, including write-stage trials, red proofs, reruns and coverage, verify isolation.
For load-stress require an approved target, concurrency/rate cap, duration and abort criteria.
For recovery require an approved disposable target, known restore point, rollback procedure and
cleanup. Show these in the plan. Never touch shared environments, production or real backups.
If those bounds are missing, defer that type. Never infer consent from "전체". Do not repeat a
bounded operation beyond approval for coverage or red proofs. Use a local fixture with a known
bad outcome for the proof.

For performance and load-stress keep sample counts, mean, minimum, median, p95, maximum
and units for request latencies. Exclude warmup. Use the pooled observations for the overall mean.
Keep different operations, environments and runs separate. Record missing statistics as unavailable.
Mark other quantitative cases `measured: true` and preserve their actual values and units.

For focused checks survey only applicable properties. A smoke check need not test every validation
branch. Cite the expected value or criteria in plan.md. Never invent a threshold. If a target,
baseline, criterion or tool is missing, record the gap and continue independent selected checks.
With no runnable type, explain the blockers and stop before setup. Report no pass for missing,
manual-only or unmeasured checks.

For planned checks use the project's test runner. If a tool emits only raw measurements, keep the
raw output in `<dir>/runs/` and assert the observed value against its criterion in a named runner
test that emits JUnit XML or cargo test output. Never handwrite runner results. In report.md
link each measurement to its case, environment, raw file, observed value and criterion.
