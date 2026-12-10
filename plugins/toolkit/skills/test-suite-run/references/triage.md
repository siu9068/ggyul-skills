# Triage

For each failing case, answer in this order. The first yes decides.

0. On an update only: did the case pass in the last run, and does it fail now because the product
   was changed on purpose, with the new behaviour stated in the changed code or document? `stale`.
   Bring the expectation up to the new stated value and treat it like a fixed test: `fix.source` is
   the line that states the new value, and the red proof is repeated. When nothing states the new
   behaviour, the change may be the bug: go on to the questions below.

1. Did the test never reach the product? Import error, missing fixture, connection refused, missing
   browser or container, timeout while starting. `env` when the cause is outside the repository,
   `test_bug` when it is the test's own setup.
2. Does it pass alone and fail in the suite, or pass on rerun with no change? `flaky`. The usual
   causes are data left by another test, a fixed port or file name, real time, an unawaited
   promise, and reliance on row order.
3. Does the test assert something the product never promised? Check the assertion against the case
   title, the plan, the spec and the validation or error mapping in the code. A wrong expected
   value, a wrong selector, a wrong request shape: `test_bug`.
4. Otherwise the product does not do what it says: `product_bug`.

The hard call is between 3 and 4, and the two errors are not equal. Calling a product bug a test bug
and "fixing" the test to match hides a defect behind a green check. So before you change an
expected value, you need a source for the new value other than the product's current output: a
spec line, a schema, a constant, a comment that states the rule, or another caller that relies on
it. If the only evidence is "this is what it returns", the title of the case stands, and it is a
`product_bug` with a note that the intended behaviour should be confirmed. The exception is a title
the plan itself made up with no source at all: that case should describe the current behaviour
(schema.md, "How many cases"), so retitle it as current behaviour, set `characterization`, make it
pass, and put the question in `open_questions` with the item's id, because the gate does not count
a characterization case as cover for an item until its id is named there.

Whichever way a failing test comes to pass, write `fix` on the case (SKILL.md, step 4).

Signs of a product bug: a 500 where the code defines a specific error, a rule enforced in one entry
point and not another, a state transition accepted that the state machine forbids, a role allowed
through, a value off by one at the limit, data changed after a refused request, two concurrent
requests both succeeding against a uniqueness rule.

## The note

`failure.note` is what a developer needs to act without opening the test: what was done, what was
expected and why, what happened. For example: "이미 빌린 책에 POST /loans. loans.service.ts의 중복 대출
검사에 따라 409 LOAN_DUPLICATE를 기대했지만 500이 왔다. unique 제약 위반이 그대로 올라온다."

## Flaky tests

Fix the cause in the test: its data, its ordering, its clock. A retry setting in the runner is not
a fix. When the test is sound and the product itself behaves differently from run to run, that is a
`product_bug`. When the test cannot be made deterministic without a product change, such as a clock
that cannot be replaced, set the case `skipped` with that reason. It then appears in the report's
skipped table, and its item is covered by another case or carries `exclude` with the same reason,
so the gap is visible.
