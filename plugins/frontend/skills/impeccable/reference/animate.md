<!-- ggyul-skills: motion is owned by the frontend motion set. This file only routes there. -->

Motion work in this plugin belongs to the `frontend:motion-*` set: it owns the technique catalog, the per-technique "do not use here" rules, the motion tokens, and the performance and reduced-motion gates. Do not design or implement motion from this skill.

## Route

- **Native (`ios` / `android` / `adaptive`):** the motion set is web-only. Follow the Motion section of [ios.md](ios.md) or [android.md](android.md), including the platform's Reduce Motion behavior.
- **Web, no `docs/design-system/motion.md` yet:** invoke `frontend:motion-apply`. Tokens must exist before any motion is applied, and it installs them first (`motion-tokens`) before routing on.
- **Web, `motion.md` exists:** route by motion-apply's own scope table. One named screen or path goes straight to `frontend:motion-screen`; the whole repo to `frontend:motion-sweep`; diagnosis only to `frontend:motion-audit`; anything unclear to `frontend:motion-apply`.

While the motion skills run, their rules win over this skill's [craft-floor.md](craft-floor.md) on motion (which properties to animate, durations, easing). The rest of craft-floor still applies to any non-motion edit.

Pass along what this skill already knows: the visitor mode (Persuade, Operate, Read, Experience) and any focal moment the direction contract names. Operate and Read surfaces want motion for feedback and continuity only.

When the motion work returns, resume the flow that called `animate`. For a standalone request, suggest `/impeccable polish` as the next step; do not run it.
