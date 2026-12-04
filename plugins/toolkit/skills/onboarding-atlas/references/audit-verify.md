# Verifier brief

Auditors are wrong too, most often by reading a different code path with the same name, or a
look-alike class, or a route next to the one in question. Your batch holds the findings that would block
an onboarding page: every WRONG, and every high or medium finding. It is either a `verify-NN.json` in
`{DIR}` (each finding carries its `key`), or the blocking findings of one auditor's `res-slice-NN.json`,
whose keys are `slice-NN#<0-based index in its findings array>`. Decide each
one from the code alone. Read only; change no file in the repository.

For each finding, open the lines it cites and trace as far as the claim reaches: the entry point, the
guards and filters, the callers, every writer. Then answer:

- **CONFIRMED**: the code shows what the finding says, and the page's claim is wrong or incomplete in the
  way it says. Correct the `fix` if it is itself wrong or incomplete.
- **REJECTED**: the page's claim holds, or the finding misreads the code. Say which line shows it.

Also correct the severity when it is plainly off by the auditor brief's scale (high: a newcomer would ship
a bug or a security or data error; medium: a wrong answer to "what happens if"; low: wording).

Write `{DIR}/ver-<batch>.json` (`ver-verify-02.json`, or `ver-slice-03.json` for a slice's findings) as a list:

```json
[{"key": "slice-03#4", "verdict": "CONFIRMED", "severity": "high", "note": "why, in one or two sentences",
  "evidence": ["path:line"], "fix": "the corrected text, when you changed it"}]
```

One entry per finding in your batch, keyed by its `key`. Final message: counts confirmed and rejected,
under 60 words.
