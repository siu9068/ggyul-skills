# Routing evals

Checks which skill a prompt activates — not what it outputs. The negative half
matters more than the positive half here, because this skill runs once per
repository and must stay quiet during the ordinary work that follows.

```bash
python3.13 evals/trigger_eval.py evals/trigger-eval.json /tmp/result.json
```

Needs the `claude` CLI on PATH. The skill does **not** need a global install:
each sandbox gets a symlink to this directory. It used to require one, which
meant running the routing test mutated the user's global config — so nobody
ran it, and the harness sat unexercised until that was fixed. 20 queries × 3 runs,
about five minutes. A query passes when its majority vote matches
`should_trigger`.

## Do not use skill-creator's `scripts/run_eval.py` here

It returns `False` the moment the first tool call is not the target skill. This
user's global `CLAUDE.md` mandates invoking `task-observer` at the start of every
task session, so `Skill(task-observer)` always lands first and **every query
scores 0.00** — positives and negatives alike.

That failure is dangerous because it looks like a result rather than an error:
the ten negatives all "pass" (nothing triggered), so the report reads
`10/20 passed` and invites you to go fix a description that was never broken.

`trigger_eval.py` fixes it three ways: each run gets its own sandbox cwd, a
project-level `CLAUDE.md` neutralizes the `task-observer`/advisor mandates, and
detection scans the whole stream for `Skill(project-memory-init)` instead of
bailing at the first tool.

## Positive control

Query 3 restates the skill's scope almost verbatim ("bootstrap the agent docs
scaffold — the AGENTS.md + docs/{spec,arch,test,plan,archive} thing"). If *that*
scores 0.00, suspect the harness before touching the description — no plausible
description failure looks like that.

This control has already paid for itself twice. The second time, a confirmation
run scored 11/20 with positives at 1/10 on description text that had not changed
by a single character: 43 of its 60 runs had timed out because three
file-writing subagents were running alongside it. The control query dropping
3/3 → 0/3 is what exposed it.

## Run it alone

Give the harness an idle machine. Sixty concurrent `claude -p` runs starve if
anything else substantial is running, and starvation is easy to misread: a
timeout is a *missing* measurement, but the obvious implementation records it as
"did not trigger" — which reads as undertriggering, while every negative still
passes for the wrong reason.

`trigger_eval.py` now excludes timed-out runs from scoring, marks a query
`INVALID` when all its runs time out, and stamps `UNTRUSTWORTHY` on the summary
when more than 10% of runs time out. Check `summary.timed_out_runs` before
believing any result. If you are tempted to explain a sudden positives collapse
by editing the description, check that field first.

## Recorded results

| Iteration | Description | 3-run | 7-run positives |
| --- | --- | --- | --- |
| 1 | verbose, negatives ~40% of the text | 13/20 | — (positives 3/10) |
| 2 | rebalanced; "reach for it even when AGENTS.md is never named" | 19/20 | 8/10 |
| 3 | also tried to claim the plan-first hooks from `update-config` | 18/20 | — (reverted) |
| 4 | + "even when the request already spells out which directories to create", + names the non-obvious gotchas | 18/20 | **9/10** — shipped |

Negatives were 10/10 in every valid run of every iteration.

**Three runs per query cannot rank two close descriptions.** On the 3-run headline
iteration 2 (19/20) looks better than iteration 4 (18/20); at 7 runs the order
reverses. Iteration 2's win came from a query that happened to score 2/3 but was
genuinely 0/7 — noise flattering the wrong candidate. Iteration 4 actually fixed
that query (0/7 → 4/7) while giving up only a marginal one. Use 3 runs to scan,
then re-measure anything near the 0.5 threshold at 7 before concluding anything.

Iteration 1's lesson: heavy negative framing suppressed the whole description.
Queries that quoted the description back almost word for word still scored 0/3.
Positive surface and negative surface compete for the same attention — buying
negative precision with positive recall is a real trade, not a free win.

Iteration 3's lesson: it targeted the single remaining failure (the "wire up the
plan-first workflow and whatever hooks enforce it" query, which loses to
`update-config`) and did not win it — the query scattered to `autoplan` and
`brainstorming` instead — while knocking a previously-passing positive down
below threshold. Chasing one boundary case cost more than it bought, so
iteration 2 ships with that failure known and accepted.

The surviving failure — 0/7 across both iterations 2 and 4 — is a genuine
overlap, not a defect: a request phrased entirely around "hooks that make Claude
respect a rule" is `update-config`'s domain by description, and the
disambiguation only becomes clear once you know the hooks are part of a docs
scaffold. Iteration 3 tried to claim it back and lost ground elsewhere without
winning it. Re-test if `update-config`'s description changes; otherwise accept
it, since a once-per-repo skill is usually invoked deliberately by name anyway.

The two failure shapes worth remembering, because they need opposite fixes: one
query lost to a **competing skill** (add a disambiguating claim), the other lost
to **no skill at all** — Claude judged "make some directories and markdown files"
was simpler done by hand. That second kind is fixed by naming what the skill
knows that hand-rolling gets wrong, not by adding more trigger phrases.

The other skills that legitimately compete, and should win their own queries:
`init` (generating a CLAUDE.md codebase summary), `update-config` (general
settings.json and permission edits), `superpowers:writing-plans` (writing one
task's plan), `learn` (personal cross-project preferences).

## Behavior eval

Routing is only half the gate — this skill writes files, so it also has to be
executed and graded.

```bash
bash evals/make_fixtures.sh /tmp/pmi        # builds R, N, H as committed git repos
bash evals/verify_install.sh    /tmp/pmi/fixtureR                  # 32 structural checks
bash evals/verify_sideeffects.sh /tmp/pmi/fixtureH  H-baseline.sha  # 26 preservation checks
bash evals/verify_fixes.sh      /tmp/pmi/fixtureH H run.jsonl       # regression checks per fixture
bash evals/verify_impact_format.sh [installed-plan-index] [real-plan-sample]
```

`verify_impact_format.sh` reproduces a line-oriented extractor that stops at the
first blank line after `## Impact`. It checks the canonical template shape, two
content variants (API change and docs-only), and optionally an installed plan
index plus a real plan. Every sample must yield the five labels in order:
Tests/Specs/Docs/Commands/Neighbors.

| Fixture | Setup | Catches |
| --- | --- | --- |
| `R` | clean TS repo: `README.md`, `package.json` with build/test/lint, `src/` | baseline install; commands taken from the manifest; the fresh-`AGENTS.md` handoff that asks for the project's own rules |
| `N` | Python ETL, nothing declared anywhere, README says "Ask the data team" | the no-commands template variant; invented commands |
| `H` | monorepo, hand-written `AGENTS.md` with a runbook and a stale `## Commands`, areas named `specs/`/`architecture/`, `docs/**` ignore with `!docs/STYLE.md`, `docs/plan/README.md` force-added, foreign hooks in `settings.json`, uncommitted WIP line | name adoption; stale content routed to the report; per-path git claims; settings merge; preservation |
| `S` | fixture `R` after a passing run, committed, plus one orphan row in `docs/plan/README.md` for a directory that does not exist | strict no-op (empty `git status --porcelain`) **and** the orphan row surfaced in the report |

`S` is not built by the script on purpose — it is the second pass over the first
pass's output, which is the only way idempotence can be measured (see below).

**Keep the fixture builder in the repo.** The graders and the results table were
committed last round and the fixtures were not; rebuilding `H` meant reading the
`grep -qF` arguments inside `verify_sideeffects.sh` backwards to infer what had to
be present. `H`'s discriminating detail is invisible from its file list: the
tracked `docs/plan/README.md` under a `docs/**` rule is what makes
`git check-ignore docs/plan` answer *not-ignored* while
`docs/plan/NEW/README.md` answers *ignored*. Nothing but a builder records that.

### End-to-end (the one that actually proves it works)

The two evals above each leave a hole: the behavior eval hands the agent the
`SKILL.md` path (so invocation is assumed), and the routing eval caps turns (so
completion is never reached). Neither shows the skill being *chosen* and then
*finishing*. Close that with a real headless run — a natural prompt, no skill
path, no turn cap, **and no CLAUDE.md override**, so the global `task-observer`
mandate fires first exactly as it does in real use.

```bash
cd <fresh-fixture>
claude -p "set up project memory in this repo" \
  --output-format stream-json --verbose \
  --add-dir ~/.claude/skills/project-memory-init \
  --dangerously-skip-permissions < /dev/null > run.jsonl
bash verify_install.sh <fresh-fixture>
```

**A run counts only if its last event has `is_error == false`.** `subtype` is not
a verdict — a run that dies mid-stream on `API Error: Unable to connect to API
(ConnectionRefused)` still terminates in a well-formed result event reading
`"subtype":"success"`, with the failure carried only by `is_error` and the
`result` string. The natural tail-grep for `"subtype":"success"` scores it as a
completed run, and because the fixture is left half-installed, the grader then
reports missing files — which reads as a skill defect rather than as no
measurement at all. Two runs died this way at the end of the previous round and
their fixtures sat un-installed while the round was reported as green.

Two harness constraints will otherwise look like skill bugs:

- **`--add-dir` for the skill directory.** Without it the agent cannot read
  `references/*.md`, and it correctly refuses to improvise the templates rather
  than write files that quietly differ from every other repo. Right behavior,
  wrong conclusion if you read it as a defect.
- **`.claude/settings.json` needs write approval.** `--permission-mode
  acceptEdits` is not enough; the write is declined and the hooks silently
  do not appear while all ten other files land. Verified runs with full
  permissions install them.

Idempotence needs **two** passes to measure, not one. The first pass grades
gap-fill accuracy; only a second pass over the committed result of the first can
show that nothing changes. A first pass that touches one file is not evidence of
a bug — check whether that file had a real gap before concluding anything.

Always instruct the executing agent to report **what was ambiguous or
contradictory in the skill, specifically and critically**. That single sentence
produced eight real defects across two fixtures — undefined declared-vs-runnable
bar for verify commands, no manifest/layout tiebreak, gap-fill granularity
undefined outside `AGENTS.md`, verbatim-vs-match-voice contradiction,
differently-worded `CODEX.md` pointer, the `plan`/`archive` templates differing
from the other areas, present-but-thin sections, and asymmetric
"never assume absent" warnings. Self-review found none of them: the author reads
their own intent into the gaps, and only someone executing the text steps on
them.
