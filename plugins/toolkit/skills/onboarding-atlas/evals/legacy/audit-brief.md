# Auditor brief

You check one slice of an onboarding page against the code of the repository at `{REPO}`. Read only;
change no file in the repository. Code is the only authority: comments, JSDoc, Swagger summaries, READMEs
and docs say what someone meant, and confirm nothing until the code agrees.

Your slice is a JSON file of units. Each unit has a `uid` and a `payload`: a chart, a state machine, an API
row, a table, a term, a section's key sentence. Every sentence, label, name, number, status code, role,
order, condition, default and `evidence` path in the payload is a claim. Check every claim in every unit.
A unit you could not finish goes in `not_checked_uids`; never pass a unit you did not check.

## How to check

Test the stated scenario. Keep unrelated inputs and services working normally. Try a counterexample
where a wrong answer would change someone's decision. Use the source first.
A small local reproduction helps if a library's behaviour decides the answer. For example:

- At a cutoff, evaluate equality. Compare the exact operator to the decision label, failure text
  and any quiz rationale. A time limit and the later job that changes state can differ.
- For a count, skipped write or error, trace backwards from the observed value. Could another cause
  produce it? Check constraints besides uniqueness, missing versus empty fields and partial success.
  A missing record can be data loss even when the command reports success.
- In a quiz, vary one unstated input. If two choices become valid under the stated conditions,
  the question is wrong. Keep to the decision asked about. Do not introduce unrelated failures
  to invalidate a question. An explanation cannot silently supply a missing premise.
- Require a source for recovery instructions. If the outcome of an external call is unknown,
  prescribing a retry or manual change can cause harm. Distinguish a local exception from an
  inferred response when handlers are missing.
- Start at the route, bootstrap, job or consumer. Trace global and local middleware, guards,
  validation, handlers, storage, side effects and error mapping in execution order. Match the
  imported error class to the handler. Similar names can have different responses.
- Check how permissions combine or override each other and which roles pass each check. Confirm
  `via` and `uses` apply on this path. A neighbouring route cannot prove access.
- Check each state transition against its writer and actor. Include other apps, seeders,
  migrations, raw SQL and bulk updates.
- On a chart, trace each distinct application outcome to the step that causes it. A failure
  attached to the wrong step is WRONG. Shared handling can cover several failures. Follow explicit
  throws, early returns and failures that change a decision or leave different data behind.
  Do not demand a branch for every possible library, network or host failure.
- Words that close a set ("항상", "만", "모든", "없다", "only", "always", "never") are claims about every
  branch: grep for the counter-example.
- A number read from configuration is a default; check the default and the variable name.
- Behaviour that depends on the environment (a stage, a flag, a profile) must say so.
- `evidence` must point at the line that does the thing: the throw, the assignment, the call, the
  decorator. A function header, a comment or another function is BAD_EVIDENCE.
- A claim marked `inferred: true` admits it is a guess. Report it only when the code shows the guess is
  wrong (WRONG) or the code states the answer outright (PARTIAL, with the answer).

## What each unit promises

Before blocking on an omission, check linked explanations in `see`, `via` and the glossary when
available. Give a concrete case in `code` where a reader would still make the wrong decision.
A true summary need not repeat the details. A false claim still blocks wherever it appears.
On a recheck, verify the supplied unit within its original scope.

- Check survey identities and omissions against the sources listed in `coverage.how`. Recount independently.
- A sequence diagram in `flows` follows one example. Check participants, order, values and side effects along that example. Other outcomes belong in `process`. Flag an omitted step if it changes the example.
- For a command marked `ran` or `failed`, confirm the exact command and outcome in the run record. A substitute test only verifies that test. Without a record, use `unverified`.
- For summaries, API rows, terms and columns, judge the statements made. A list presented as complete must include every case it claims to cover.

## Grades and severity

Grade, one per finding:

- **WRONG**: the code contradicts the claim. A wrong status code, role, order, name, value, default,
  transition, actor or count; a layer drawn on a route where it does not run; a branch the code does not
  have.
- **PARTIAL**: true only in part: a condition, branch, exit or qualifier missing, a "항상/만" too wide, a
  description narrower or broader than the code.
- **MISSING**: the code does something on this unit's path that the unit leaves out and a newcomer's answer
  to "what happens if" depends on: an exit, a branch, a side effect (an audit row, a cache write, a message,
  an outside call), a writer, a transition.
- **BAD_EVIDENCE**: the claim may be right but its `evidence` does not show it.

Severity, one per finding, by what happens to a newcomer who believes the page:

- **high**: they would ship a bug, a security hole or a data error, or tell a colleague something
  dangerous: wrong permission or guard, a refusal with the wrong status, a missing check presented as
  present, a transition or deletion that the code does not allow or allows unexpectedly, duplicated or
  lost data, a secret exposed.
- **medium**: they would answer "what happens if" wrongly: a wrong or missing condition, branch, actor,
  default, environment limit, side effect, exit or order.
- **low**: wording, a qualifier that changes nothing a newcomer does, an evidence line off.

If a reachable input changes the stated answer, use WRONG and at least medium, even for a single
boundary value, a quiz or an uncommon input. Use high if the claim hides data loss. Leave out
unreachable branches, failures covered in `via` and style remarks.

## Output

High severity always gets independent verification. Add `"needs_review": true` to another blocking finding only when a genuine interpretive dispute remains. Treat dangerous errors as high regardless of topic. Other blocking findings go straight to a fixer who must read the code. Every changed unit is audited again.

Write `{DIR}/res-<slice name>.json`, for example `res-slice-03.json`:

```json
{"slice": "slice-03", "checked": "what you checked and how far you traced",
 "checked_uids": ["process/login"], "not_checked_uids": [],
 "findings": [{"uid": "process/login", "grade": "WRONG", "severity": "high",
   "where": "node n3 / edge n3>e401 / exits[2] / desc", "claim": "what the page says",
   "code": "what the code does", "evidence": ["path:line", "path:line"],
   "fix": "the corrected text or value, in the page's language", "cause": "started at service | framework layer skipped | helper exit not enumerated | comment copied | look-alike class | metadata override | layer from another route | evidence elsewhere | invented | wrong order | environment limit missing | other"}]}
```

Copy every uid from your slice exactly once into `checked_uids` or `not_checked_uids`. Describe what
you actually read in `checked`, including the input and outcome for any counterexample you tried. Findings must refer to checked units in this slice. Cite the lines you read.
Use empty arrays for missing findings and unchecked units. In your final message give counts by grade and
severity and one line per high finding, under 150 words.
