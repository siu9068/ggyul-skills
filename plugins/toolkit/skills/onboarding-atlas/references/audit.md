# Full audit

Have an independent reader check every unit once against the code. Resolve blocking findings and
recheck edited units. A clean pass can still miss facts, so preserve evidence and uncertainty.

## Units and the ledger

The ledger stores a hash for each checked unit, including the survey identities, method and omissions.
Layout and audit records stay outside unit hashes. Changing a claim makes its unit due again.

`slice` fingerprints the survey commit and repository files. With Git, this covers tracked files and
non-ignored local edits and additions. Outside Git, it reads the tree except dependency and cache
directories listed in `source_id`. The scanner skips local `.env` contents and generated atlas pages.
Keep scratch files outside the repository. If the source changes,
`tally` and `build.py --final` stop. Refresh the survey and start a new round to check the updated source.
A passing ledger records that readers checked the current content. They can still miss a mistake.

## Blocking findings

An auditor grades each finding WRONG, PARTIAL, MISSING or BAD_EVIDENCE, and gives it a severity: high (a
newcomer would ship a bug, a security hole or a data error), medium (they would answer "what happens if"
wrongly) or low (wording, an evidence line off). The briefs define both. A finding **blocks** when it is
WRONG, whatever its severity, or when it is high or medium. Leave low-only wording changes for the next substantive edit.
Never start another round for cosmetic changes. A factual contradiction is WRONG even in a caption.

## A round

Use a scratch directory outside the repository. Give each round a new or empty directory.
`slice` refuses to overwrite an earlier round.

```bash
python3 <skill>/scripts/audit.py slice  atlas.json audit-1 --repo <repo>      # units not yet passed, packed into slices
```

1. **Audit.** Give independent readers `BRIEF.md` and the slices. Group related slices for one
   reader when they rely on the same small set of files. Run independent groups in parallel and
   start the HTML-only cold read alongside the first round. Save one `res-slice-NN.json` per slice.
   Reuse source traces within a group. Never delegate a check back to its author.
2. **Verify.** If a low finding gives a counterexample that contradicts the text, have its reader
   correct the grade before tallying. Run `python3 <skill>/scripts/audit.py blocking audit-1`. Send each generated
   `verify-NN.json` with `VERIFY.md` to a fresh reader. All high findings and other
   disputed findings marked `needs_review` need verdicts. Remaining blocking findings go directly
   to the fixer for a code check. They still block until resolved.
3. **Tally.**
   `python3 <skill>/scripts/audit.py tally atlas.json audit-1 --by "<who audited>" --repo <repo>` records every unit
   that passed in the ledger, appends the round to `coverage.audit.rounds`, and writes `fix-NN.json`: the
   remaining blocking findings grouped by slice, with the current units and that slice's low findings.
   Missing results and units in `not_checked_uids` stay due. Each result must account for every uid in
   the slice exactly once. An invalid result stops the tally before any ledger update. Have the auditor
   correct that file, then rerun the tally.
4. **Fix together.** Read `FIX.md` and check each blocking finding and cold-read correction against
   code. Search the atlas by identifier and plain-language term as described in `FIX.md`. Include
   any conflicting mentions outside a fixer's slice in the same correction.
   Use `SWEEP.md` to search for the same error only where that rule applies. A repeated category
   alone does not warrant another full review. For delegated edits use whole units in
   `patch-fix-NN.json` and run `python3 <skill>/scripts/audit.py apply atlas.json audit-1/patch-*.json`.
   Rebuild the preview after edits.
5. **Recheck.** Run `python3 <skill>/scripts/audit.py slice atlas.json audit-2 --repo <repo>` for
   changed, failed or unchecked units. Give a small batch to one independent reader. Trace each unit
   from its relevant source files. Avoid repeating unrelated tests. When no units are due and all
   blocking findings are resolved, build with `--final` and stop.

For a recurring disagreement, settle it with a specific input or trace. Narrow a claim that goes
beyond the evidence. Keep unresolved behaviour in `unknowns` and recheck the edit. Never downgrade
a known error to end a round.

## Recording

`coverage.audit.rounds` holds one line per round: units audited, findings by grade and severity, blocking
findings, how many verifiers rejected, how many still needed fixes, how many units passed. The page shows them, so
a reader can see the page was checked whole and how many rounds it took. `audit.py status atlas.json --repo <repo>`
prints where the ledger stands.

## Cost

The default slice holds up to 25 units or about 40 KB. Batch independent verification only for
findings that require it. For a clear correction the author may read the code and fix it directly.
Use the next round for edited units. Keep one independent audit of every unit.
