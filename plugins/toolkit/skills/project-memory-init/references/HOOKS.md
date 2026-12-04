# Reminder hooks (.claude/settings.json)

Claude Code only. Codex and other runtimes have no equivalent mechanism — do not
write runtime config for a runtime that cannot read it. `AGENTS.md` is the
portable contract; these hooks reinforce it for one runtime.

`.claude/settings.json` is project-scoped and committed, so the hooks cover every
teammate's sessions rather than only the machine that ran the bootstrap.

## Why two events

| Layer | Fires | Cost |
| --- | --- | --- |
| `CLAUDE.md` → `@AGENTS.md` | session start, once | in context all session |
| `SessionStart` hook (reminder) | session start, once | one injection per session |
| `SessionStart` hook (drift check) | session start, once | ~55 ms; injects nothing when clean |
| `UserPromptSubmit` hook | every request | pays tokens every single turn |

The first layer degrades on its own: it loads once, and in a long session that
early context gets buried under everything since. `SessionStart` re-states the
rules at each session boundary. `UserPromptSubmit` is the only layer that
survives arbitrary intervening context — which is why it exists, and also why it
must stay tiny.

## The drift check — install the script INTO the repo

`AGENTS.md` records the project's verify commands and its index rows. Both go
stale the moment someone adds a `package.json` script or finishes a task, and the
maintenance rule in Working Rules is prose that degrades exactly like the
plan-first rule does. So a second `SessionStart` hook runs a mechanical check.

Copy the script the skill ships — do not retype it, and do not write your own:

```bash
cd "$(git rev-parse --show-toplevel)"    # anchor cwd FIRST — it persists across tool calls,
                                         # and a leftover `cd docs` installs into docs/.claude/
mkdir -p .claude/hooks
cp ~/.claude/skills/project-memory-init/scripts/drift-check.sh .claude/hooks/drift-check.sh
chmod +x .claude/hooks/drift-check.sh
ls -l .claude/hooks/drift-check.sh       # verify by ARTIFACT, not by running it — see below
```

Verify the install by that `ls`, never by "the script ran and printed nothing":
the script exits 0 silently when it finds no `AGENTS.md` in its cwd, so a copy
that landed in the wrong directory is indistinguishable from a clean run.

If you cannot read that file, stop and say so rather than improvising one — an
improvised check that emits a false warning sends every future agent to fix
something that is already correct.

**On a re-run, diff the installed copy against the shipped one.** This script is
vendored: a repo bootstrapped six months ago runs whatever revision shipped then,
forever, and nothing else in the scaffold notices. So compare them:

```bash
diff -q .claude/skills/project-memory-init/scripts/drift-check.sh .claude/hooks/drift-check.sh \
  || echo "installed drift check is a different revision"
```

If they differ, **report it as a finding with the `cp` line to fix it, and do not
overwrite the file.** Detection is automatic, fixing is not — and the installed
copy may have been edited on purpose. Say concretely what the newer revision adds,
so "it is older" carries a consequence rather than a version number. Measured on a
real re-run: this comparison is not something an agent reliably thinks to do. One
did it unprompted and reported the missing checks correctly; without this
instruction the next one silently reports a clean scaffold running a stale
checker.

**Measure before wiring.** Run the copied script once against the real repo and
size its output *before* adding its hook entry:

```bash
out=$(CLAUDE_PROJECT_DIR="$(pwd)" bash .claude/hooks/drift-check.sh)
printf '%s' "$out" | wc -c
```

If the output exceeds roughly **1 KB or 15 findings**, do not wire the drift
hook: leave the script installed for manual runs, wire only the reminder hook,
and raise the noise as a finding with the measured numbers. A repo whose
manifest declares a hundred scripts will "drift" on every one its `## Commands`
section deliberately omits, and a 7 KB warning injected every session buries
the one real drift line it exists to surface. Wiring an unmeasured checker
hands every teammate a noise generator on a committed file.

**The script must live in the repo, not in the skill directory.**
`.claude/settings.json` is committed and project-scoped, so a hook command
pointing at `~/.claude/skills/...` works only on the machine that ran the
bootstrap and silently does nothing for every teammate. The hook command is
therefore `"$CLAUDE_PROJECT_DIR"/.claude/hooks/drift-check.sh`.

What it compares, all mechanical, no judgment:

- `package.json` scripts against the commands `AGENTS.md` records, both directions
  (past 15 unrecorded scripts the forward check goes silent — an entry-point
  subset of a large manifest is what Step 2 prescribes, so it is conformant
  state, not drift; only a missing `## Commands` section is flagged then)
- `docs/plan/README.md` rows against the directories that exist, both directions
- `docs/arch/IMPACT_MAP.md` file references against the files that exist
  (file-extension tokens only — API paths and globs are deliberately exempt, and
  a token is checked only when its **parent directory exists here**. Without that
  gate the check cannot separate a claim about this repo from an illustration or a
  path belonging to another repo, and it flags both — measured: one coupling row
  citing another repo's files produced five findings, and the sentence warning
  about it produced a sixth off its own example path)
- every plan's `## Impact` block against the five-item shape, active and archived
  (`project-memory-findings` exempt — it is a findings table, not a plan). This is
  the shape's only automatic reader: before it, nothing checked a real plan, so an
  agent could drop an item or lead with a sentence and the rule caught nothing.
  Measured on a cold agent's real task — excellent content, unreadable layout,
  every other check green
- `docs/archive/README.md` rows against the archived task directories, both
  directions. The mirror of the plan-index check, and it earns its place because
  the failure is asymmetric: a half-finished archive removes the plan row and
  never adds the archive row, so the plan-index check sees a clean state
- documents in `docs/{spec,arch,test}/` against the rows in that area's
  `README.md` — forward only, and the same 15-item cap applies. The reverse
  direction is deliberately absent: the shipped `docs/arch/README.md` names
  `CODE_CONVENTIONS.md` as a *prose example* of promotion, so checking
  index-names-a-missing-file fires on a clean install of this scaffold. Rows are
  prose, filenames on disk are facts, and only facts get compared
- the "ignored by git" claim and the committed-area indexes against `git` probes

Three properties that make it safe to run unattended: it **never edits anything**,
it **always exits 0** (a failing hook must not break the session), and it
**prints nothing when clean**, so a healthy repo costs zero tokens. When a check
cannot run — `jq` absent — it reports the check as *skipped* rather than reporting
drift, because a warning that overstates what was verified is worse than a missing
one. Same reason a `grep` error is distinguished from a genuine no-match: an
unreadable index must not read as "every directory is unindexed."

`SessionStart` only. Never wire it to `UserPromptSubmit` — drift does not change
mid-session, and per-turn cost is what the one-line cap exists to control.

**Detection is automatic; fixing is not.** The hook surfaces drift and stops
there, matching the skill's own rule that findings are reported and never fixed.
Re-running the bootstrap is what produces the full report.

## JSON shape

Two details here are silent-failure traps:

**Neither event takes a `matcher`.** That field is for tool events only. Omitting
it means the hook fires on every occurrence, which is what you want. Adding one
does not narrow the hook usefully — it just adds a field the event ignores.

**`hookEventName` must match the event that fired.** A hook injects context by
writing JSON to stdout; if the name does not match its event, the output is
discarded without an error. Copy-pasting the `SessionStart` command into the
`UserPromptSubmit` array and forgetting to change the name is the most common way
to end up with a hook that runs correctly and does nothing.

```json
{
  "hooks": {
    "SessionStart": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "echo '{\"hookSpecificOutput\":{\"hookEventName\":\"SessionStart\",\"additionalContext\":\"Project memory: AGENTS.md is the canonical rules file. Workflow is plan-first — write docs/plan/<task-slug>/README.md before mutating source, run the Change Impact checklist (AGENTS.md) before calling a change done, mark steps [DONE:n], archive to docs/archive/plan/<task-slug>/ when finished.\"}}'"
          },
          {
            "type": "command",
            "command": "bash \"$CLAUDE_PROJECT_DIR\"/.claude/hooks/drift-check.sh 2>/dev/null || true"
          }
        ]
      }
    ],
    "UserPromptSubmit": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "echo '{\"hookSpecificOutput\":{\"hookEventName\":\"UserPromptSubmit\",\"additionalContext\":\"plan-first & impact: plan in docs/plan/<task-slug>/README.md before editing source; check tests/specs/docs/commands/neighbors (AGENTS.md Change Impact) before done\"}}'"
          }
        ]
      }
    ]
  }
}
```

## The one-line cap on UserPromptSubmit

`UserPromptSubmit` pays its tokens on every turn, forever, in every session, for
every teammate. Its `additionalContext` is therefore capped at **one line: the
plan-first + impact rule, nothing else.**

Everything explanatory belongs in `AGENTS.md`, which is already in context — it
does not need to be re-sent per turn. If that line ever grows into a rules dump,
delete the hook rather than pay for the dump on every turn. A per-turn reminder
earns its cost only while it stays cheap.

## Merge, never replace

If `.claude/settings.json` already exists, append into the existing
`hooks.<event>` array. Never overwrite the file.

The reason to be careful: **a malformed settings file silently disables every
setting in it** — permissions, env vars, other hooks, things you never looked at.
There is no parse error to alert you. So the procedure below normalizes the file
first, merges via `jq` rather than string editing, and validates afterward.

The merge is also idempotent: it skips any event that already carries a
`plan-first` hook, which is what makes re-running the bootstrap a no-op.

```bash
mkdir -p .claude
[ -s .claude/settings.json ] || echo '{}' > .claude/settings.json

# Hook payload in a heredoc — quoted delimiter means no shell escaping to get wrong.
cat > .claude/settings.hooks.tmp.json <<'JSON'
{
  "SessionStart": [
    { "hooks": [ { "type": "command", "command": "echo '{\"hookSpecificOutput\":{\"hookEventName\":\"SessionStart\",\"additionalContext\":\"Project memory: AGENTS.md is the canonical rules file. Workflow is plan-first — write docs/plan/<task-slug>/README.md before mutating source, run the Change Impact checklist (AGENTS.md) before calling a change done, mark steps [DONE:n], archive to docs/archive/plan/<task-slug>/ when finished.\"}}'" } ] }
  ],
  "UserPromptSubmit": [
    { "hooks": [ { "type": "command", "command": "echo '{\"hookSpecificOutput\":{\"hookEventName\":\"UserPromptSubmit\",\"additionalContext\":\"plan-first & impact: plan in docs/plan/<task-slug>/README.md before editing source; check tests/specs/docs/commands/neighbors (AGENTS.md Change Impact) before done\"}}'" } ] }
  ]
}
JSON

jq --slurpfile new .claude/settings.hooks.tmp.json '
  reduce ($new[0] | to_entries[]) as $e (.;
    if (.hooks[$e.key]? // [] | any(.hooks[]?.command? // "" | contains("plan-first")))
    then .
    else .hooks[$e.key] = ((.hooks[$e.key]? // []) + $e.value)
    end)
' .claude/settings.json > .claude/settings.merged.tmp.json \
  && mv .claude/settings.merged.tmp.json .claude/settings.json \
  && rm -f .claude/settings.hooks.tmp.json
```

If the `jq` pipeline fails, the `&&` chain leaves the original
`.claude/settings.json` untouched. Clean up the `.tmp.json` files and report the
failure rather than falling back to hand-editing the file.

## The merge reformats the whole file — prove it changed nothing else

`jq` re-serializes the document in its own style, so `settings.json` comes back
reindented end to end. Every setting survives semantically, but the diff spends
dozens of lines re-indenting `permissions` and `env` — settings this run has no
business appearing to touch. This is the **only** wholesale rewrite the skill
performs, and it lands on a committed, project-scoped file, while every other write
is fastidiously additive. Do not try to preserve the formatting; that costs more
than it buys. Do stop it from reading as an unexplained rewrite.

Copy the file before merging, then assert in the Step 5 report that nothing outside
`hooks` changed:

```bash
cp .claude/settings.json /tmp/settings.before.json     # before the merge
# ...after the merge:
diff <(jq -S 'del(.hooks)' /tmp/settings.before.json) \
     <(jq -S 'del(.hooks)' .claude/settings.json) && echo "only .hooks changed"
```

Report that result next to the `jq -e` validation, and say plainly that the file was
reindented by the merge. A checked fact beats leaving a 50-line diff to inspection.

If you edit that pipeline, run the merge test (requires `jq`). Use the skill's own
path — your cwd is the target repo, which may have a `scripts/` directory of its
own, so a relative path resolves into someone else's project:

```bash
bash ~/.claude/skills/project-memory-init/scripts/verify_hook_merge.sh
```

It exercises the fresh, re-run, and pre-existing-settings cases against a
throwaway directory and asserts that unrelated settings survive.

## Validate after writing

```bash
jq -e '.hooks.SessionStart[].hooks[].command' .claude/settings.json
jq -e '.hooks.UserPromptSubmit[].hooks[].command' .claude/settings.json
```

`jq -e` exits non-zero if the path is missing or null, so this catches both a
broken merge and a structurally-wrong result. Report the outcome — a bootstrap
that says "hooks installed" without having checked is a claim, not a fact.

## Handoff: newly created settings files start dormant

Claude Code watches `.claude/` for settings changes only if a settings file was
present when the session started. **When the bootstrap creates the file for the
first time, the hooks are written correctly but are not yet live.**

So if you created `.claude/settings.json` fresh, the report must include:

> The hooks are installed but dormant for this session. Open `/hooks` once, or
> restart the session, before they take effect.

Skipping that sentence is the difference between a correct install and one the
user reasonably concludes is broken. If the file already existed, the hooks are
picked up without further action and no note is needed.

## If the settings write is refused

`.claude/settings.json` is a protected path, so the write can be declined even
when every other file in the install succeeded — this is common and is not a
failure of the rest of the scaffold. When it happens, do not leave the user with
"tell me and I'll retry." Print the complete settings JSON from the top of this
file so they can paste it themselves, add the `/hooks`-or-restart note, and say
plainly that `AGENTS.md` is the portable contract and already works without the
hooks. The hooks are a reinforcement layer; a refused write costs some
long-session durability, not the install.
