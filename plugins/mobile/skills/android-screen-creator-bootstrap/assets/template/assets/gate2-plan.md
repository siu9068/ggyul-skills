# Gate 2 recipes

Read at Gate 2. SKILL.md §4 lists what every plan carries; this file holds the long forms.

## Detailed Gate 2 (plan rounds, or on request)

The plan another agent builds from without asking, so it carries everything. Print exactly these sections:

```
## Decisions        each Gate 1 decision with its source (file:line, the caller's prompt, or `assumed: <why>`)
## Composable tree  as Gate 2 item 1, every node tagged [reuse] / [promote] / [new]
## Files            create / modify, full paths, one-line purpose each
## Signatures       every public declaration from Gate 2 item 3, as Kotlin
## Build order      numbered, with the test written at each tested level
## Verify plan      exact commands, the done criterion and how it is checked, the render rung
## Blocked          questions that block a decision (the external decisions of §2.3), or "none"
```

A section with nothing in it says "none"; an absent section reads as forgotten.

## Render plan probe (Gate 2 item 8)

Appendix A's render-reachability line was measured under a condition that lives outside the repo, so it
goes stale first. Re-check that condition, read-only, before planning a rung:

- `emulator -list-avds` (`$ANDROID_HOME/emulator/emulator` when not on PATH): an AVD means R2 is reachable.
- The screenshot task in context §1 (Roborazzi, Paparazzi): R1 exists.
- `adb devices` only when `lsof -nP -iTCP:5037 -sTCP:LISTEN >/dev/null 2>&1` succeeds (a server already listens on 5037): it starts one otherwise.

If the condition cleared, the recorded rung is void: plan the better rung and say the Appendix A line is
stale. If the screen sits behind a login with no test account, or its entry point is blocked, plan how it
will be reached (a temporary initial key, never committed) or plan R3 and say why.
