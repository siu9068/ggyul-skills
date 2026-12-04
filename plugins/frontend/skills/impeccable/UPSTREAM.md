# Upstream

Vendored from https://github.com/pbakaus/impeccable (Apache-2.0).

- Commit: 9d715cc4f5564a990ca8345abfdd5df6dc9b41c8 (skill v4.4.0, engine 0.1.6)
- `plugin/skills/impeccable/` to here, `plugin/agents/*.md` to `plugins/frontend/agents/`
- Engine source (`crates/`, `browser-bundle/`, Cargo workspace, docs) to `engine/impeccable/`
- Not copied: `plugin/hooks/hooks.json`, `tests/oracle/` (Node-driven behavior gate)

Local changes:
- `scripts/impeccable` never downloads the engine; build it with `engine/impeccable/install.sh`.
- `SKILL.md` Setup says the same.
- `SKILL.md` description drops motion triggers; `reference/animate.md` routes to `motion-apply`.
- `reference/document.md` + `agents/impeccable-documenter.md`: Bridge mode derives DESIGN.md from `docs/design-system/`.
- `reference/extract.md`: treats `docs/design-system/` as the design system.
- `SKILL.md` Setup step 0: re-derives a stale bridge DESIGN.md before `context` (content fingerprint in the marker, not mtimes).
- `reference/audit.md`: explicit detect command, `extract` and `init` in the command lists, a "Design-system drift" subsection fed by the bridge.
- `reference/live.md` + `reference/generate.md`: "Project conventions" writes accepts and steers the way the project's generated `screen-creator` does, then checks them with detect, its visual-defect grep, and a closing `component-checker` report.
- `scripts/impeccable.cmd` (Windows) is unchanged and still downloads from upstream.

Per Apache-2.0 §4(b), modified files carry this notice. Details are in git history.
