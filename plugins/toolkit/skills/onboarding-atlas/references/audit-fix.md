# Fixer brief

Your file (a `fix-NN.json` in `{DIR}`) holds confirmed findings against units of an onboarding atlas, the
current `units` they are about, and `low` findings from the same slice. Rewrite each unit so that no
finding holds, and write the units back. Read the code at the cited lines before you write: the finding
tells you where to look, the code tells you what to write. Read only in the repository.

- Fix every confirmed finding, and the low ones in the same units while you are there: an edited unit is
  audited again anyway.
- Keep the unit's shape: the same keys and kinds as in `references/schema.md`, the same ids unless an id
  is the error. Keep every claim the findings did not touch.
- A chart's missing exit becomes an end box with its edge from the box for the step that raises it, and
  an entry in `exits`. A layer that does not run on the route leaves `via`. A wrong status, role, actor or
  value is replaced everywhere in the unit.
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
