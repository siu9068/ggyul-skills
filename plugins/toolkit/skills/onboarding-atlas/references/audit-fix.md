# Fixer brief

Read `fix-NN.json` in `{DIR}`. Check the cited code before correcting blocking claims. Leave
optional wording alone in passed units. Treat the repository as read-only.

- Check each DIRECT_FIX against the code before editing. For a dispute, request a verifier verdict
  on its key before accepting a fix. Every changed unit goes back to audit.
- For each corrected rule, search the atlas by both the code identifier and the reader's term
  or number. Test the same counterexample against matching labels, transition actors, definitions,
  failure branches and quiz explanations. Check synonyms such as “before” and “until”. Correct conflicting answers together. Leave consistent mentions alone.
  If you own only a slice, return any conflicting uids outside it to the coordinator.
- Keep the unit's shape: the same keys and kinds as in `references/schema.md`, the same ids unless an id
  is the error. Keep every claim the findings did not touch.
- A chart's missing exit becomes an end box with its edge from the box for the step that raises it, and
  an entry in `exits`. A layer that does not run on the route leaves `via`. A wrong status, role, actor or
  value is replaced everywhere it recurs, including the question, answer and rationale in a quiz.
- Write facts the code states as facts with `evidence` on the line that does the thing; anything you
  cannot confirm is `inferred: true` or goes out. Never write a claim you have not read in the code.
- A chart must still build: a yes/no decision has exactly two edges, each answering its question; every
  `exits` result is an end box of this chart or of a chart in its `via`; boxes stay in the order the code
  runs; node labels stay under 26 columns (a Korean character is 2). Ids of boxes others point at keep
  their names.
- Do not grow an API row, a column, a term or a pitfall into a list of outcomes. An API row says what the
  route does and who may call it; exits belong in a chart. When a finding says a row's list of outcomes
  is incomplete, take the list out of the row, and point at the chart when there is one.
- An API row's `roles` holds role ids only; any other condition (a membership, a stage, a token kind) goes
  in `access`, written out in full, since the page shows `access` in place of the roles. `points` keep 1 to
  4 bullets. An evidence range stays inside the file.
- Keep it readable for a newcomer. Say the corrected fact in plain words first and put the code name after
  it; a long condition goes into the box's or row's description, not its label. Fix the claim, do not
  turn it into an inventory: when a sentence cannot be both short and true, make it narrower and true.
- Write in the page's language and its style: no parentheses in labels, short labels, plain words first,
  code values verbatim.
- A fact that belongs in a unit the atlas lacks (a pitfall nobody listed, an unknown) goes under a key
  naming the list it joins: `"+pitfalls#1"`, `"+unknowns#1"`, `"+data/relations#1"`.

Write `{DIR}/patch-<your file>.json`, for example `patch-fix-02.json`:

```json
{"process/login": {"id": "login", "...": "the whole unit"}, "+pitfalls#1": {"title": "", "what": "", "evidence": []}}
```

A head unit (`<section>/head`, `data/cluster/...`) holds only its plain fields: write those back and
nothing else. Final message: units rewritten and anything you could not fix and why, under 80 words.
