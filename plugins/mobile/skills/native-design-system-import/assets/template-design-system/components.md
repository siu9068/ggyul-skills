# Shared component roles

<!-- Template from mobile:native-design-system-import. Marker protocol as in tokens.md: fill your
     platform's part, delete your marker, never write the other platform's column. Delete this
     comment once no TODO( marker is left. -->

TODO(android): Android column, from `ui/component/` (or `core/designsystem/component/`).
TODO(ios): iOS column, from `Packages/Sources/DesignSystem/{Components,Styles}/`.
TODO(macos): macOS column, from the Mac app's `Packages/Sources/DesignSystem/{Components,Styles}/`.

> **What exists is not recorded here.** The component list lives in each platform's snapshot,
> `.claude/skills/<android|ios|macos>-screen-creator/assets/codebase-context.md`, regenerated on every run.
> This file holds what a script cannot derive: the **role** each shared component plays on every
> platform, so a screen on one platform finds the twin another already has.

One row per role. A role can be answered by a project component on one platform and a stock control
on the other (`AppPrimaryButton` on Android, `.buttonStyle(.dsPrimary)` on iOS); say which in the
cell, with its path on that platform. `<platform>-screen-creator` and
`<platform>-screen-creator-bootstrap` add or update a row, writing only their platform's cell, when
they promote or build a shared component or name a stock control as the answer for a role. Variants
and Notes are shared: add your platform's variants, prefixed with the platform when they differ
(`Android: tonal`), and never remove another platform's. That row
is what lets `inventory.md` flip the platform's component cell to `filled`; inventory cells carry the
status only. Rows are never added ahead of use, and `native-design-system-import` adds none: an
import brings values, not components.

| Role | Android | iOS | macOS | Variants | Notes |
|------|---------|-----|-------|----------|-------|
| | | | | | |

## Promotion candidates

Route-local components used by a second feature, which should move to the design system.

| Component | Platform | Current path | Used by |
|-----------|----------|--------------|---------|

## Known duplicates

Two components playing one role under different names. Consolidating them is the
`<platform>-component-checker`'s job; record them as they are found.

| Components | Platform | Role | Plan |
|------------|----------|------|------|
