# Detailed Gate 2 (plan rounds, or when the plan is asked for in full)

The Gate 2 Brief (SKILL.md section 4) gives the shape; a plan round or a request for the detail writes
every field below. An orchestrator hands this text back in the build round as the approved plan, so write
it to be executed by someone who never saw Gate 1.

1. **Decisions**, every Gate 1 decision with its tag: `detected` (with `file:line`), `assumed` (with its
   one-line reason), or blocked (with what it blocks). The never-defaulted list (SKILL.md 2.1) is either
   answered by an input or appears here as blocked.
2. **Files**, create / modify / delete, each a full path from the repo root with one line on why. Files
   outside the feature target (`Package.swift`, `project.yml`, the App entry, the entitlements file, an
   asset catalog, a String Catalog, this skill's Appendix A) are listed with their reason.
3. **Signatures**:
   - the model: `@Observable` class, its initializer, public methods, and the state enum with every case,
     one per contract error code included;
   - each view's initializer, and for a sidebar or pushed screen the destination view that owns the model
     in `@State`;
   - the client protocol methods and the `Live*` type;
   - DTOs (`Decodable` when response-only): each field with its JSON key, Swift type and optionality;
     each union as an enum with its `unknown` case and custom `init(from:)`;
   - the sidebar case (title, SF Symbol) and its detail branch, or for drill-down the Route case and its
     associated values; each keyboard shortcut and menu command, with the shortcut's key;
   - each entitlement the feature needs, or "none beyond what is granted".
4. **View tree** with `[reuse]` / `[promote]` / `[new]` tags, and the commonization line for each
   `[promote]` and `[new]`.
5. **Build order**: the levels in order, each file under its level.
6. **Tests**, every case by name: the model's state sequence (initial, success, empty, each contract
   error, other failure, a cancelled first load back at `.idle`, a cancelled refresh keeping its content,
   a failed refresh keeping its content with the error shown)
   and, when the client decodes a contract, the decoding cases against the contract's JSON (every field,
   an unknown union value, a missing optional).
7. **Verify plan**: the commands in order, each runnable from the repo root, and which one proves the
   task's done criterion.
8. **Render plan**: the rung, the condition behind it, the read-only check run just now with its result,
   and what will be looked at (which states, light and dark, the minimum and a wide window size).
9. **Scope ledger**: each row with its `in` / `out` choice.
10. **Skill updates**: each `assumed` Appendix A line this screen makes real, to be replaced in place by
    its citation, and the Appendix A design line a new shared component or token changes.
11. **Blocked questions**, each with what it blocks and what gets built without it (a blocked entry point
    still registers: `registered, not reachable: <question>`), or "none".
