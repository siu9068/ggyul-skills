# Full audit

The page ships with no claim the code contradicts, and with nothing that would send a newcomer the wrong
way. A sample cannot promise that: one WRONG in twenty claims, on a page of two thousand, is a hundred
wrong things a newcomer may repeat. So every claim is checked, by readers who did not write it, and the
page is written only when each part has passed at the content it ships with.

The author is the worst person to check the page. Having read the service method, they see the service
method; what ran before it, the look-alike exception class, the decorator that overrides another, the
second writer in another app, are invisible to them. So the author writes, and others audit.

## Units and the ledger

`scripts/audit.py` splits the atlas into units: each chart, state machine, flow, API row, table, relation,
term, pitfall, unknown, quiz question, takeaway, system node and edge, and each section's own sentences
(`key`, `points`, `lead`). Every claim on the page sits in exactly one unit. A unit is hashed over its
content; layout the build computes is left out.

When an independent auditor checks a unit and nothing blocking survives verification, the unit's hash goes
into `coverage.audit.ledger`. Any later edit changes the hash, and the unit is due again. `build.py --final`
refuses to write the page while any unit's current hash is not in the ledger. Nothing gets through by being
edited after it was checked, by being added late, or by being left out of a round.

## Blocking findings

An auditor grades each finding WRONG, PARTIAL, MISSING or BAD_EVIDENCE, and gives it a severity: high (a
newcomer would ship a bug, a security hole or a data error), medium (they would answer "what happens if"
wrongly) or low (wording, an evidence line off). The briefs define both. A finding **blocks** when it is
WRONG, whatever its severity, or when it is high or medium. Low findings are fixed when convenient and do
not hold the page.

The goal is a round in which no unit has a blocking finding. That is the gate, not a rate.

Expect a fresh full audit of a finished page to still find a few things: on a 1,500-unit atlas, a second
independent pass confirmed a blocking finding in about one unit in twenty, mostly a missing condition. A
second pass did not reliably do better than one, so one clean audit per unit is the rule, and checks the
build can do mechanically (sample values against column types, counts, identifiers) carry the rest.

## A round

Run from the scratch directory, never inside the repo. Each round gets its own directory.

```bash
python3 <skill>/scripts/audit.py slice  atlas.json audit-1 --repo <repo>      # units not yet passed, packed into slices
```

1. **Audit.** Give each `audit-1/slice-NN.json` to its own auditor with `audit-1/BRIEF.md`, all at once:
   as many parallel subagents as the session allows, or Codex CLI (`codex exec - -C <repo> -s read-only`,
   with the slice copied into a git-ignored folder in the repo, since its sandbox cannot read outside). A
   workflow that pipelines audit then verify per slice is the fastest shape. Each auditor writes
   `res-slice-NN.json`.
2. **Verify.** Auditors misread too: a route with the same name, a look-alike class. Every blocking
   finding goes to a second, fresh reader with `VERIFY.md`, per slice as soon as its audit is done
   (`ver-slice-NN.json`), or in batches from `audit.py blocking audit-1`. A rejected finding no longer
   blocks; a confirmed one may come back with a corrected fix or severity.
3. **Tally.**
   `python3 <skill>/scripts/audit.py tally atlas.json audit-1 --by "<who audited>" --repo <repo>` records every unit
   that passed in the ledger, appends the round to `coverage.audit.rounds`, and writes `fix-NN.json`: the
   confirmed blocking findings grouped by slice, with the current units and that slice's low findings.
   A slice with no result, and a unit an auditor listed as not checked, stay unpassed.
4. **Fix.** Give each `fix-NN.json` to a fixer with `FIX.md`, in parallel; each writes `patch-fix-NN.json`
   with whole units. Fixers read the code before they write, and may add units the atlas lacked
   (`"+pitfalls#1"`). Then:
   `python3 <skill>/scripts/audit.py apply atlas.json audit-1/patch-*.json`, then build without `--final`.
   A fixer can break a rule only the build sees (an exit no end box shows, a role id that is a sentence):
   fix those by hand; the units are due for the next round either way.
5. **Sweep for the cause.** A cause that recurs (three or more confirmed findings: a look-alike exception
   class, a decorator override, a layer drawn from a neighbour route, a missing stage limit) means the
   method slipped, and the auditors who passed other units missed the same thing there. `tally` writes
   `SWEEP.md` with each recurring cause and its examples. Split the atlas into scopes that share no unit
   (charts by group, API rows, everything else) and give each scope to a sweeper with `SWEEP.md`, in
   parallel; each writes `patch-sweep-<scope>.json`. Apply the sweeps after the fixes. Every unit a
   sweep changes becomes due, which is what you want.
6. **Next round.** `audit.py slice atlas.json audit-2` packs only the units that are due: the fixed ones,
   the ones edited for a cause, the ones no result covered. Repeat until `slice` reports 0 units, then
   build with `--final`.

A unit that keeps failing after two fixes is beyond what the code shows: write what is certain, mark the
rest `inferred: true` or move the question to `unknowns`, and audit it again.

## Recording

`coverage.audit.rounds` holds one line per round: units audited, findings by grade and severity, blocking
findings, how many verifiers rejected, how many were fixed, how many units passed. The page shows them, so
a reader can see the page was checked whole and how many rounds it took. `audit.py status atlas.json`
prints where the ledger stands.

## Cost

A full audit costs about one auditor per 30 units, plus a verifier per slice that has blocking findings,
in the first round, and a fraction of that in each later round. On a large repository that is dozens of
agents. Run them in parallel; do not shrink the audit to a sample to save them.
