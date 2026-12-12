#!/usr/bin/env bash
#
# Machine-layer checker: grades assets/template/ and assets/template-component-checker/ with NO
# target repo, plus a smoke run of both scripts against the bundled fixture (built in a temp dir).
#
#   check-template.sh   the machine: do the templates say the right thing and do the scripts work?
#   check.sh <target>   the recipe: did a generated pair get it, and does it fit that repo?
#
# Usage:  bash evals/check-template.sh
# Exit 0 if every check passes, 1 otherwise.

set -uo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
T="$DIR/assets/template"
SK="$T/SKILL.md.tpl"
CC="$DIR/assets/template-component-checker/SKILL.md.tpl"
GG="$DIR/references/generation-guide.md"
GR="$T/assets/gate4-recipes.md"
FAILED=0

ok()   { printf '  \033[32mPASS\033[0m  %s\n' "$1"; }
bad()  { printf '  \033[31mFAIL\033[0m  %s\n' "$1"; FAILED=1; }
note() { printf '        %s\n' "$1"; }
check(){ if [ "$1" -eq 0 ]; then ok "$2"; else bad "$2"; [ -n "${3:-}" ] && note "$3"; fi; }
# whitespace-normalised, case-insensitive phrase search: a phrase across a line wrap still matches
has()  { tr '\n' ' ' < "$2" | tr -s ' ' | grep -qiF -- "$1"; }

echo "== machine checks against $DIR =="

# --- files ---------------------------------------------------------------------------------------
for f in "$SK" "$CC" "$T/scripts/update-skill-context.sh" "$T/scripts/scan-drift.sh" "$GR" \
         "$T/assets/plan-format.md" "$T/assets/ui-defaults.md" "$T/assets/visual-defect-checklist.md"; do
  [ -f "$f" ]; check $? "ships ${f#$DIR/}"
done
for s in "$T/scripts/"*.sh "$DIR/evals/"*.sh "$DIR/evals/fixtures/"*.sh; do
  bash -n "$s" 2>/dev/null; check $? "bash -n ${s#$DIR/}"
  [ -x "$s" ]; check $? "${s#$DIR/} is executable"
done
[ -z "$(find "$DIR/assets/template" "$DIR/assets/template-component-checker" -name 'SKILL.md' 2>/dev/null)" ]
check $? "templates ship as SKILL.md.tpl only (an unfilled machine is never discovered as a live skill)"

# --- frontmatter -----------------------------------------------------------------------------------
grep -qx 'name: macos-screen-creator' "$SK";    check $? "screen creator template is named macos-screen-creator"
grep -qx 'name: macos-component-checker' "$CC"; check $? "checker template is named macos-component-checker"
for f in "$SK" "$CC"; do
  awk '/^description:/{d=1} d&&/^---/{exit} d' "$f" | grep -q 'Do NOT'
  check $? "$(basename "$(dirname "$f")") description carries negative triggers"
done
has 'macos-component-checker' "$SK"; check $? "screen creator description routes audits to the sibling checker"
has 'macos-screen-creator' "$CC";    check $? "checker description routes new screens to the sibling screen creator"
if python3 -c 'import yaml' 2>/dev/null; then
  BV="$DIR/../../../toolkit/skills/skill-ops/scripts/validate_skill.py"
  [ -f "$BV" ] && { python3 "$BV" "$DIR/SKILL.md" >/dev/null; check $? "bootstrap SKILL.md frontmatter validates (validate_skill.py)"; }
fi
[ "$(wc -l < "$DIR/SKILL.md")" -lt 500 ]; check $? "bootstrap SKILL.md is under 500 lines"
# a filled install is the machine, about 20 lines of slot growth and about 140 lines of Appendix A
# (generation guide section 2): under check.sh's 600-line warning
M="$(awk '/APPENDIX-A:START/{print NR; exit}' "$SK")"
[ "${M:-999}" -le 436 ]; check $? "screen creator machine is at most 436 lines ($M), so a filled install stays under 600"
grep -qF 'warns past 600 lines and fails past 700' "$GG" && grep -qE '\[ "\$N" -le 600 \]' "$DIR/evals/check.sh" \
  && grep -qE '\[ "\$N" -le 700 \]' "$DIR/evals/check.sh"
check $? "the size budget reads the same in the generation guide and check.sh (warn past 600, fail past 700)"
grep -qF 'SNAPSHOT_OUT="$tmp" bash ' "$SK"
check $? "pre-approval snapshot command passes the temporary output to the child process"
# Appendix A budget = the template's lines around the slots + the per-slot caps, under check.sh's warning
AT="$(sed -n 's/.*\*\*Budget: about \([0-9]*\) lines of Appendix A\*\*.*/\1/p' "$GG")"
AF="$(awk '/APPENDIX-A:START/{f=1} f{n++; if ($0 ~ /^\{\{[A-Z0-9_]+\}\}$/) s++} /APPENDIX-A:END/{f=0} END{print n-s}' "$SK")"
AC="$(awk -F'|' '/^\| `\{\{/ && $3 ~ /^ *[0-9]+ *$/ {t+=$3} END{print t+0}' "$GG")"
has "the template's $AF lines around the slots" "$GG" && [ $((AF + AC)) -eq "${AT:-0}" ] \
  && has 'warns when Appendix A passes 150' "$GG" && grep -qF '[ "$NA" -le 150 ]' "$DIR/evals/check.sh" \
  && grep -qF "about $AT lines" "$DIR/evals/check.sh" && [ "${AT:-999}" -lt 150 ]
check $? "Appendix A budget adds up: $AF template lines + $AC in slot caps = ${AT:-?}, under check.sh's 150 warning"

# --- install path and commands of the generated pair ----------------------------------------------
grep -m1 'Immediate action' "$SK" | grep -qF '`bash .claude/skills/macos-screen-creator/scripts/update-skill-context.sh`'
check $? "the first instruction runs the contract's snapshot command, in one code span"
grep -qF 'bash .claude/skills/macos-screen-creator/scripts/scan-drift.sh' "$SK"
check $? "Gate 4 runs the drift scan by its installed path"
grep -qF 'bash .claude/skills/macos-screen-creator/scripts/scan-drift.sh' "$CC"
check $? "checker Step 2 runs the sibling's drift scan (it ships none of its own)"
grep -qF 'update-skill-context.sh' "$CC"; check $? "checker Step 0 runs the sibling's snapshot"

# --- orchestrator-facing behaviour (feature-builder, spec-implementer) -------------------------------
for g in 'GATE 1' 'GATE 2' 'GATE 3' 'GATE 4'; do grep -qF "$g" "$SK"; check $? "machine names $g"; done
has 'Before GATE 2 is approved' "$SK"; check $? "no writes, builds or tests before Gate 2 approval"
has 'the record lives in the report' "$SK"; check $? "a non-interactive run keeps its gate record in the report, not in prints"
has '**Decisions** and **Plan**, two headed sections' "$SK"; check $? "the Gate 4 report carries Decisions and Plan sections"
has 'never manufacture inputs' "$SK"; check $? "non-interactive runs never manufacture missing inputs"
has 'blocked question' "$SK";         check $? "a missing contract comes back as a blocked question"
for w in interactive non-interactive pre-approved; do has "**$w**" "$SK"; check $? "run-mode table has the $w row"; done
has 'GATE 1-2 only' "$SK";       check $? "plan round: stops after a detailed Gate 2"
has 'GATE 1-2 are done' "$SK";   check $? "build round: starts at Gate 3 from the given plan"
has 'METHOD path' "$SK";         check $? "accepts the API contract from a preceding task"
has 'apps/api' "$SK";            check $? "falls back to reading the backend code when no contract is passed"
for w in 'files created' 'verify commands run' 'done criterion' 'deviations from the plan' 'NOT verified'; do
  has "$w" "$SK"; check $? "orchestrator report includes '$w'"
done
has 'run the reuse scan against it' "$SK"; check $? "a build round still runs the reuse scan"
has './assets/plan-format.md' "$SK"; check $? "a plan round writes the detailed Gate 2 from assets/plan-format.md"
for w in 'Decisions' 'Signatures' 'Verify plan' 'Blocked questions'; do
  has "**$w**" "$T/assets/plan-format.md"; check $? "plan-format.md has '$w'"
done

# --- contract and decision rules ---------------------------------------------------------------------
for w in 'never defaulted' 'where the link that opens it lives' 'auth and permission rules' 'a schema shape' \
         'integer or decimal' 'Registration is never blocked' 'registered, not reachable: <question>' \
         '**Registration (always)**' '**Entry point (never defaulted)**' 'the path verbatim, prefix included' \
         'expected state' 'reach the generic failed state' '`unknown` case' 'init(from:)' \
         'a response-only DTO is `Decodable`' 'is an input, not a default' 'accepting one the caller decided'; do
  has "$w" "$SK"; check $? "contract rules carry '$w'"
done
! has 'provisional DTO' "$SK"; check $? "no provisional-DTO allowance (a missing contract is always blocked)"
! grep -qiE 'not registered' "$SK" "$CC"; check $? "no 'not registered' outcome (registration is never blocked)"

# --- the portable machine --------------------------------------------------------------------------
for w in 'reuse scan' 'leaf-first' 'scope ledger' 'ponytail:' 'prop explosion' 'styles over wrappers' \
         'ButtonStyle' 'ContentUnavailableView' 'NavigationSplitView' 'Window chrome' 'CancellationError' \
         '.onAppear { Task' 'Paired conventions' 'PreviewProvider' 'what was NOT verified' 'Table'; do
  has "$w" "$SK"; check $? "machine carries '$w'"
done
for w in 'This is the one promotion rule' 'third time inside one feature' 'creates its model in its own `@State`' \
         'a first load returns the state to `.idle`' 'a later load keeps the state it had before' \
         'draws in secondary style is yours' '`ProgressView("label")` label' \
         'never gains a `default:`' 'never a bare `NavigationStack`' 'a case of the sidebar enum plus its branch' \
         '`.keyboardShortcut("r")`' 'never alone (a Mac has no pull to refresh)' 'attached outside the state `switch`' \
         'Never an `.overlay` on the `List`' 'keeps the loaded list and surfaces the error' 'a failed refresh keeping its content' \
         'Only the App'"'"'s root screen may keep its model' 'Client and DTO tests live in' \
         '`.help("...")`' 'never taking over a standard shortcut' '`.windowResizability(.contentMinSize)`' \
         'adds its entitlement to the entitlements file' '`swift test` runs unsandboxed' 'Never turn the sandbox off' \
         'The signed macOS build and the entitlement check' 'suspect the sandbox first' \
         'whenever the client decodes a contract' 'Appendix A caught up' 'never append beside the old line' \
         'runs from the repo root' 'never its `Executed N tests` line' 'minimum size and a wide one'; do
  has "$w" "$SK"; check $? "machine carries '$w'"
done
# the iPhone rules a Mac does not have, and the docs parts the pair never writes (iOS markers, migration.md)
! grep -nE '44x44|44pt|safe area|Dynamic Type|accessibility3|sensoryFeedback|presentationDetents|Liquid Glass|#if os\(iOS\)|simctl|TODO\(ios\)|migration\.md' "$SK" "$CC" >/dev/null
check $? "no iPhone-only rule (touch targets, safe area, Dynamic Type, haptics, detents, simulator), no iOS marker and no migration.md in the templates"
grep -qF 'if #available(macOS 26, *)' "$SK" && has 'it fails to typecheck at a macOS 15 target' "$SK"
check $? "glass styles sit behind an availability check (glassEffect needs macOS 26, measured)"
[ "$(grep -c 'Promote\*\* when' "$SK")" -eq 1 ] && ! grep -qiE '2\+ places|second use' "$SK" "$CC" "$DIR/SKILL.md" "$DIR/references/"*.md
check $? "one promotion rule, stated once (5.2), nowhere restated as a use count"
for r in R1 R2 R3 R4; do grep -qF "**$r" "$SK"; check $? "render ladder has rung $r"; done
has './assets/gate4-recipes.md' "$SK"; check $? "the render ladder points at assets/gate4-recipes.md"
has 'ImageRenderer' "$SK"; check $? "R2 offers an ImageRenderer render with no new dependency"
has '3.95:1' "$SK" && has '3.57:1' "$SK" && has '4.02:1' "$SK"
check $? "body text never takes .secondary, system red or the accent (measured 3.95:1, 3.57:1, 4.02:1 on white)"
for w in 'counts XCTest only and reads 0 for Swift Testing' 'platform=macOS,arch=$(uname -m)' \
         'Signed, never `CODE_SIGNING_ALLOWED=NO`' 'codesign -d --entitlements -' 'The entitlement check reads the signature' \
         "rm -rf .build/test.xcresult && xcodebuild" 'plutil -extract totalTestCount raw' \
         "plugin for module 'PreviewsMacros' not found" 'A `PreviewProvider` struct compiles' \
         '-Xlinker -rpath -Xlinker $CLT/usr/lib' '-default-isolation MainActor' \
         '`List` comes out as a placeholder' 'dark mode renders' 'A colorset color renders nothing under `swift test`' \
         'Screen Recording permission' 'pkill -f "$BIN/Contents/MacOS/"' 'never another running instance' \
         'FLOW=$(mktemp -d)' 'SWIFT_DEFAULT_ACTOR_ISOLATION: nonisolated' '-only-testing:' 'platform: macOS'; do
  has "$w" "$GR"; check $? "gate4 recipes carry '$w'"
done
! grep -qE 'simctl|CODE_SIGNING_ALLOWED=NO (build|test)|-destination "id=|iphonesimulator' "$GR"
check $? "gate4 recipes use no simulator and never build unsigned"
VD="$T/assets/visual-defect-checklist.md"
for w in 'stack-window-root' 'refreshable-only' 'icon-button-no-help' 'an `.overlay` on the `List` (an overlay does not scroll)' \
         "a system component's body-size text left in its default gray" 'the entitlement it needs is not granted'; do
  has "$w" "$VD"; check $? "defect checklist carries '$w'"
done
UD="$T/assets/ui-defaults.md"
for w in '`NSFont.preferredFont(forTextStyle:)`' '`#808080` on `#FFFFFF` = 3.95:1' '`.keyboardShortcut("r")`' \
         'A Mac has no touch-target floor' 'minimum size'; do
  has "$w" "$UD"; check $? "ui-defaults carries '$w'"
done
grep -qF 'gate4-recipes.md' "$DIR/references/discovery-checklist.md" && has 'never `apps/mobile/ios`' "$DIR/references/discovery-checklist.md"
check $? "discovery points at the recipes and never takes the iOS app as the macOS root"
has '**declared** is where the project itself states the command' "$DIR/references/discovery-checklist.md" \
  && has 'no Mac model, macOS or Xcode version' "$DIR/references/discovery-checklist.md"
check $? "discovery defines the verify table's declared and observed columns (observed: pass/fail and counts only)"
! grep -qE 'house: `SKILL.md`|report shape' "$DIR/references/"*.md
check $? "references cite only macos-bootstrap/references (the behavior eval installs nothing else of it)"
# the raw-value harvest stays in the pair; the docs get only their macOS coverage parts
has '{{DESIGN_BACKLOG}}' "$GG" && has 'all of `tokens.md`' "$DIR/references/design-harvest.md" \
  && has 'Never written: `tokens.md`' "$GG" && has '`migration.md`' "$GG"
check $? "the raw-value harvest stays in the pair's Appendix A; tokens.md and migration.md are never written"
for w in 'Writing `docs/design-system/mobile/` (macOS parts only)' 'seeded before the macOS column' \
         'copy `../native-design-system-import/assets/template-design-system/`' 'filled only while its `TODO(macos)` line is there' \
         'Only `TODO(macos)` parts of the docs changed'; do
  has "$w" "$GG"; check $? "generation guide's docs section carries '$w'"
done
for w in 'Seeding the coverage inventory (macOS column)' 'right after the iOS column' 'never overwrite it, propose a diff'; do
  has "$w" "$DIR/references/design-harvest.md"; check $? "design-harvest carries '$w'"
done
[ -d "$DIR/../native-design-system-import/assets/template-design-system" ] \
  && grep -q '^TODO(macos)' "$DIR/../native-design-system-import/assets/template-design-system/inventory.md"
check $? "the template folder the docs are seeded from exists and carries TODO(macos) markers"
for w in '**Coverage map.**' 'writing only its Role, Variants and macOS cells' 'never touch the Android or iOS column' 'add an inventory row' \
         'rewrite or remove each `TODO(macos)` line this screen answered' 'components.md` component roles with their macOS paths' \
         '`inventory.md` macOS cells and `patterns.md` `TODO(macos)` lines answered'; do
  has "$w" "$SK"; check $? "screen creator's coverage map carries '$w'"
done
has 'Lean already. Ship.' "$CC"; check $? "checker's empty report is one line"
has 'only what the user approved' "$CC"; check $? "checker Step 4 applies only approved fixes"
has 'start at the design backlog in Appendix A below' "$CC" && grep -qF '{{DESIGN_BACKLOG}}' "$CC"
check $? "checker token drift starts at its own design backlog"
for w in 'Snapshot vs `docs/design-system/mobile/`' 'Only macOS cells; never the Android or iOS column' \
         'Role, Variants and macOS cells only' 'only the macOS cells of item 7 are written' '## Docs'; do
  has "$w" "$CC"; check $? "checker's docs rules carry '$w'"
done
for w in 'migrate every call site, then delete' 'after all approved edits and deletions run the full chain once' 'applies only' 'promotion rule of the sibling' \
         'runs from the repo root' 'icon-button-no-help' 'refreshable-only' 'stack-window-root' 'sidebar case with no detail branch'; do
  has "$w" "$CC"; check $? "checker carries '$w'"
done
SEC="$(sed -n 's/.*section "\(5\.2 Quality rules\)".*/\1/p' "$CC" | head -1)"
[ -n "$SEC" ] && grep -qF "### $SEC" "$SK"
check $? "checker's quality-rules pointer names a heading that exists in the screen creator" "pointer: '${SEC:-none}'"

for doc in "$SK" "$CC"; do
  grep -q 'SNAPSHOT_OUT=' "$doc"
  check $? "pre-approval snapshot uses a temporary output in $(basename "$(dirname "$doc")")"
done
[ "$(cat "$SK" "$CC" | grep -oF '{{VERIFY_SEQUENCE}}' | wc -l)" -eq 1 ] && grep -q 'Gate 2 item 7' "$CC"
check $? "one verification sequence shared by the creator and checker"
has 'return proposed edits' "$SK" && has 'appearance or interaction' "$SK"
check $? "parallel workers return doc changes and render only affected callers"

# --- slots: every slot in a template is documented in the generation guide, and the reverse ----------
SLOTS="$(cat "$SK" "$CC" | grep -oE '\{\{[A-Z0-9_]+\}\}' | sort -u)"
MISSING="$(for s in $SLOTS; do grep -qF "$s" "$GG" || echo "$s"; done)"
[ -z "$MISSING" ]; check $? "every template slot has a fill rule in generation-guide.md" "undocumented: $(echo $MISSING)"
STALE="$(grep -oE '\{\{[A-Z0-9_]+\}\}' "$GG" | sort -u | while read -r s; do printf '%s\n' "$SLOTS" | grep -qxF "$s" || echo "$s"; done)"
[ -z "$STALE" ]; check $? "generation-guide.md documents no slot the templates lack" "stale: $(echo $STALE)"
# every tailoring variable of both scripts is named in the generation guide, and no stale name is
TV="$(for f in "$T/scripts/"*.sh; do awk '/tailored at generation/{s=1; next} /end of tailoring/{s=0} s && /^[A-Z_]+=/{sub(/=.*/, ""); print}' "$f"; done | sort -u)"
MISSV="$(for v in $TV; do grep -qF "\`$v\`" "$GG" || echo "$v"; done)"
[ -n "$TV" ] && [ -z "$MISSV" ] && ! grep -qE 'DS_DIRS_GLOB|DS_GLOBS' "$GG" "$DIR/SKILL.md"
check $? "generation guide names every tailoring variable as the scripts spell it ($(echo $TV))" "missing: $(echo $MISSV)"
grep -q 'APPENDIX-A:START' "$SK" && grep -q 'APPENDIX-A:END' "$SK"; check $? "screen creator Appendix A is delimited"
grep -q 'APPENDIX-A:START' "$CC" && grep -q 'APPENDIX-A:END' "$CC"; check $? "checker Appendix A is delimited"

# --- vocabulary and house style ----------------------------------------------------------------------
! grep -nE 'Gate B[123]|GATE B[123]|\bB[123]\b|Discovery Profile|macos-baseline|house baseline|best-practice fill|measured here' "$SK" "$CC" >/dev/null
check $? "no bootstrap vocabulary in the templates (the generated pair cannot resolve it)"
# the characters are built from bytes so this file does not contain them itself
STYLE_RE="$(printf '\302\267|\342\206\222|\342\200\224|\343\205\241')"   # middot, arrow, em dash, horizontal bar
STYLE="$(grep -rlE "$STYLE_RE" "$DIR" --include='*.md' --include='*.tpl' --include='*.sh' --include='*.json' 2>/dev/null || true)"
[ -z "$STYLE" ]; check $? "no middot, arrow or em dash characters anywhere in the skill" "in: $(echo $STYLE)"

# --- smoke: build the fixture, install the scripts, run them -----------------------------------------
TMPD="$(mktemp -d)"; trap 'rm -rf "$TMPD"' EXIT
FX="$TMPD/fx"
if bash "$DIR/evals/fixtures/macos-sandbox.sh" "$FX" >/dev/null 2>&1; then
  ok "fixture builds"
  mkdir -p "$FX/.claude/skills/macos-screen-creator"
  cp -R "$T/." "$FX/.claude/skills/macos-screen-creator/"
  ( cd "$FX" && bash .claude/skills/macos-screen-creator/scripts/update-skill-context.sh >/dev/null 2>&1 )
  check $? "snapshot runs on the fixture"
  CTX="$FX/.claude/skills/macos-screen-creator/assets/codebase-context.md"
  [ -s "$CTX" ]; check $? "snapshot writes assets/codebase-context.md"
  grep -qF '> macOS root: `apps/desktop/macos`' "$CTX"; check $? "snapshot detects apps/desktop/macos as the macOS root"
  for row in 'package targets (non-test) | 3' 'views (struct ...: View outside DesignSystem and tests) | 6' '@Observable models | 2' \
             'sidebar enums | 1' 'Route enums | 0'; do
    grep -qF "| $row |" "$CTX"; check $? "snapshot Scale row: $row"
  done
  grep -qF '| deployment target | 15.0 |' "$CTX"; check $? "snapshot reads the macOS deployment target"
  grep -qF '`SummaryCard` in AppFeature, OrdersFeature' "$CTX"; check $? "snapshot lists the duplicated SummaryCard"
  grep -qF 'Not in any scheme test list:** `OrdersFeatureTests`' "$CTX"; check $? "snapshot catches the test target missing from the scheme"
  grep -qF '<!-- inventory: empty -->' "$CTX"; check $? "snapshot marks the empty DesignSystem inventory"
  grep -qF '`SidebarItem` (apps/desktop/macos/Packages/Sources/AppFeature/SidebarItem.swift): serverStatus, orders, reports' "$CTX"
  check $? "snapshot lists the sidebar enum's cases"
  grep -qF 'RootView.swift`: serverStatus, orders (ends in `default:`' "$CTX"; check $? "snapshot reads the detail switch's branches and its default:"
  [ "$(grep -c 'Sidebar case with no detail branch' "$CTX")" -eq 1 ] && grep -qF '`SidebarItem.reports`' "$CTX"
  check $? "snapshot flags exactly the sidebar case with no detail branch (reports)"
  grep -qF 'Window whose root is a NavigationStack:** `apps/desktop/macos/App/AcmeDeskApp.swift`' "$CTX"
  check $? "snapshot flags the window whose root is a NavigationStack"
  grep -qF 'Window ids (`openWindow(id:)` targets): orders' "$CTX"; check $? "snapshot lists the window ids"
  grep -qE '^\| Settings scene \| apps/desktop/macos/App/AcmeDeskApp\.swift \|' "$CTX" && grep -qE '^\| \.commands \| apps/' "$CTX" \
    && grep -qE '^\| NavigationSplitView \| apps/' "$CTX" && grep -qE '^\| MenuBarExtra \|  \|' "$CTX"
  check $? "snapshot recognises the split view, the Settings scene and .commands (and no MenuBarExtra)"
  grep -qF '| navigationDestination(for: |  |' "$CTX"; check $? "snapshot counts no navigation that only a comment names"
  grep -qF '| granted (true) | app-sandbox network.client |' "$CTX" && grep -qF '| CODE_SIGN_ENTITLEMENTS | Config/AcmeDesk.entitlements |' "$CTX"
  check $? "snapshot reads the entitlements file and what it grants"
  grep -qF 'Entitlement missing:** save panel, fileExporter in `apps/desktop/macos/Packages/Sources/OrdersFeature/OrdersView.swift` needs `com.apple.security.files.user-selected.read-write`' "$CTX" \
    && [ "$(grep -c 'Entitlement missing' "$CTX")" -eq 1 ]
  check $? "snapshot flags exactly the missing entitlement (the save panel), not the granted network"
  ! grep -qF "$FX" "$CTX"; check $? "snapshot writes no absolute path (same file on every machine)"
  # root detection: never the iOS app, apps/desktop/macos first, a standalone macOS root
  mkdir -p "$TMPD/ios/apps/mobile/ios" && printf 'name: Acme\ntargets:\n  Acme:\n    type: application\n    platform: iOS\n' > "$TMPD/ios/apps/mobile/ios/project.yml"
  ( cd "$TMPD/ios" && git init -q && PROJECT_ROOT="$TMPD/ios" SNAPSHOT_OUT="$TMPD/ios.md" bash "$T/scripts/update-skill-context.sh" >/dev/null 2>&1 ); [ $? -eq 1 ]
  check $? "snapshot refuses a repo whose only app is apps/mobile/ios (exit 1)"
  cp -R "$FX" "$TMPD/both"; cp -R "$TMPD/ios/apps/mobile" "$TMPD/both/apps/"
  ( PROJECT_ROOT="$TMPD/both" SNAPSHOT_OUT="$TMPD/both.md" bash "$T/scripts/update-skill-context.sh" >/dev/null 2>&1 )
  grep -qF '> macOS root: `apps/desktop/macos`' "$TMPD/both.md"; check $? "with an iOS app beside it, the snapshot still picks apps/desktop/macos"
  mkdir -p "$TMPD/stand" && cp -R "$FX/apps/desktop/macos/." "$TMPD/stand/" && ( cd "$TMPD/stand" && git init -q )
  ( PROJECT_ROOT="$TMPD/stand" SNAPSHOT_OUT="$TMPD/stand.md" bash "$T/scripts/update-skill-context.sh" >/dev/null 2>&1 )
  grep -qF '> macOS root: `.`' "$TMPD/stand.md"; check $? "a standalone macOS project at the repo root is detected as ."
  # a token declared in both branches of an #if is one inventory entry, on a copy with a DesignSystem
  cp -R "$FX" "$TMPD/fxds"; DSD="$TMPD/fxds/apps/desktop/macos/Packages/Sources/DesignSystem"; mkdir -p "$DSD"
  printf '%s\n' 'import SwiftUI' 'extension Color {' '    public static let dsPrimary = Color("Primary", bundle: .module)' \
    '    #if os(macOS)' '        public static let dsSurface = Color(nsColor: .windowBackgroundColor)' '    #else' \
    '        public static let dsSurface = Color(uiColor: .systemBackground)' '    #endif' '}' > "$DSD/Colors.swift"
  ( cd "$TMPD/fxds" && SNAPSHOT_OUT="$TMPD/ds.md" bash .claude/skills/macos-screen-creator/scripts/update-skill-context.sh >/dev/null 2>&1 )
  grep -qF '| shared UI entries (section 4 rows) | 2 |' "$TMPD/ds.md" && [ "$(grep -c '`\.dsSurface`' "$TMPD/ds.md")" -eq 1 ]
  check $? "snapshot lists a token declared in both branches of an #if once"

  OUT="$(cd "$FX" && bash .claude/skills/macos-screen-creator/scripts/scan-drift.sh)"; RC=$?
  [ "$RC" -eq 0 ]; check $? "drift scan exits 0 (a report, not a gate)"
  BADL="$(printf '%s\n' "$OUT" | grep -v '^# total ' | grep -vE '^[a-z-]+	[^	]+:[0-9]+	' || true)"
  [ -z "$BADL" ]; check $? "every finding is RULE<TAB>path:line<TAB>snippet" "bad: $(printf '%s' "$BADL" | head -2)"
  printf '%s\n' "$OUT" | tail -1 | grep -qE '^# total [1-9][0-9]*$'; check $? "drift scan ends with a non-zero '# total N'"
  for rule in raw-color raw-spacing font-size icon-button-unlabeled icon-button-no-help button-wrapper foreground-color \
              no-preview refreshable-only stack-window-root; do
    printf '%s\n' "$OUT" | grep -q "^$rule	"; check $? "drift scan finds planted $rule"
  done
  [ "$(printf '%s\n' "$OUT" | grep -c '^raw-color	.*SummaryCard')" -eq 2 ]; check $? "raw-color found in both SummaryCard copies"
  ! printf '%s\n' "$OUT" | grep -q '^system-color'; check $? "no system-color findings while no DesignSystem colors exist"
  ! printf '%s\n' "$OUT" | grep -q '^cross-feature-import'; check $? "no cross-feature-import for the root target that composes the sidebar"
  ! printf '%s\n' "$OUT" | grep -qE '^(icon-button|refreshable-only)[a-z-]*	.*ServerStatusView'
  check $? "the seed's labelled Command-R refresh is not reported"
  printf '%s\n' "$OUT" | grep -q '^icon-button-no-help	.*OrdersView.*systemImage:'
  check $? "icon-button-no-help catches a toolbar Button(\"Filter\", systemImage:) with no .help"
  ! printf '%s\n' "$OUT" | grep -q 'OrdersView_Previews\|^no-preview	.*OrdersView'; check $? "a PreviewProvider counts as a preview"
  ( cd "$FX" && bash .claude/skills/macos-screen-creator/scripts/scan-drift.sh does-not-exist >/dev/null 2>&1 ); [ $? -eq 2 ]
  check $? "drift scan exits 2 on a usage error"
  # an exemption line drops only its rule on its glob, under the stock /bin/bash (3.2 on macOS)
  SDX="$FX/.claude/skills/macos-screen-creator/scripts/scan-drift-exempt.sh"
  awk '{print} /^EXEMPT="\$\(cat <<.EOF.$/{print "raw-color\t*SummaryCard*"}' \
    "$FX/.claude/skills/macos-screen-creator/scripts/scan-drift.sh" > "$SDX"
  EOUT="$(cd "$FX" && /bin/bash "$SDX" 2>"$TMPD/exempt.err")"; rm -f "$SDX"
  N="$(printf '%s\n' "$OUT" | tail -1 | grep -oE '[0-9]+$')"
  [ ! -s "$TMPD/exempt.err" ] && ! printf '%s\n' "$EOUT" | grep -q '^raw-color	.*SummaryCard' \
    && printf '%s\n' "$EOUT" | tail -1 | grep -qx "# total $((N - 2))"
  check $? "an EXEMPT line drops its rule on its glob only (/bin/bash)" "$(head -2 "$TMPD/exempt.err")"

  # check.sh's machine-body and verify-site items, on a synthetic fill (a multi-line verify sequence)
  # and on the same fill with one machine line deleted
  mkdir -p "$FX/.claude/skills/macos-component-checker"; cp "$CC" "$FX/.claude/skills/macos-component-checker/SKILL.md"
  mv "$FX/.claude/skills/macos-screen-creator/SKILL.md.tpl" "$FX/.claude/skills/macos-screen-creator/SKILL.md"
  sed -i '' 's|^MACOS_ROOT_FIXED=""|MACOS_ROOT_FIXED="apps/desktop/macos"|' "$FX/.claude/skills/macos-screen-creator/scripts/"*.sh
  perl -0pi -e 's/\{\{VERIFY_SEQUENCE\}\}/`(cd apps\/desktop\/macos && xcrun swift-format lint --strict -r App)` then\n      `(cd apps\/desktop\/macos\/Packages && swift test)`/g; s/\{\{DESIGN_BACKLOG\}\}/No raw values found (2026-10-19, design-harvest scans)./; s/\{\{[A-Z0-9_]+\}\}/filled/g' \
    "$FX/.claude/skills/macos-screen-creator/SKILL.md" "$FX/.claude/skills/macos-component-checker/SKILL.md"
  R="$(bash "$DIR/evals/check.sh" "$FX" 2>&1)"
  printf '%s\n' "$R" | grep -q 'PASS.*macos-screen-creator machine body matches' \
    && printf '%s\n' "$R" | grep -q 'PASS.*macos-component-checker machine body matches'
  check $? "check.sh: a fill that touches only slots passes the machine-body item"
  printf '%s\n' "$R" | grep -q 'PASS.*verify sequence has one source'
  check $? "check.sh: a multi-line verify sequence resolves in Gate 2"
  printf '%s\n' "$R" | grep -q 'PASS.*design backlog is filled'
  check $? "check.sh: a filled design backlog passes"
  grep -v '^\*\*Prop explosion\.\*\*' "$FX/.claude/skills/macos-screen-creator/SKILL.md" > "$TMPD/sc" && cp "$TMPD/sc" "$FX/.claude/skills/macos-screen-creator/SKILL.md"
  R="$(bash "$DIR/evals/check.sh" "$FX" 2>&1)"
  printf '%s\n' "$R" | grep -q 'FAIL.*macos-screen-creator machine body matches' && printf '%s\n' "$R" | grep -qF 'port: **Prop explosion.**'
  check $? "check.sh: a machine line missing from an install FAILs and names the line to port"
  sed -i '' 's/-> `filled` (design backlog row)/-> `filled` (proposed)/' "$FX/.claude/skills/macos-component-checker/SKILL.md"
  R="$(bash "$DIR/evals/check.sh" "$FX" 2>&1)"
  printf '%s\n' "$R" | grep -q 'FAIL.*macos-component-checker machine body matches' && printf '%s\n' "$R" | grep -qF 'edited next to a slot'
  check $? "check.sh: template text edited next to a slot FAILs (a fill replaces the slot only)"
  perl -0pi -e 's/swift test\)`/swift test)` then `xcodebuild -scheme AcmeDesk CODE_SIGNING_ALLOWED=NO build`/g' \
    "$FX/.claude/skills/macos-screen-creator/SKILL.md" "$FX/.claude/skills/macos-component-checker/SKILL.md"
  R="$(bash "$DIR/evals/check.sh" "$FX" 2>&1)"
  printf '%s\n' "$R" | grep -q 'FAIL.*never builds unsigned'
  check $? "check.sh: an unsigned build in the verify sequence FAILs"
  # the docs: a committed seed, then a macOS-cell change passes and a change to another owner's part FAILs
  DSX="$FX/docs/design-system/mobile"; mkdir -p "$DSX" && cp -R "$DIR/../native-design-system-import/assets/template-design-system/." "$DSX/" \
    && ( cd "$FX" && git add docs && git -c user.email=f@e -c user.name=f commit -qm docs )
  DOCOK='PASS.*docs: no Android, iOS or shared marker removed'; DOCBAD='FAIL.*docs: no Android, iOS or shared marker removed'
  R="$(bash "$DIR/evals/check.sh" "$FX" 2>&1)"
  printf '%s\n' "$R" | grep -q 'FAIL.*inventory.md macOS statuses set from evidence'
  check $? "check.sh: docs whose macOS inventory marker is still there FAIL"
  perl -0pi -e 's/^TODO\(macos\): initial macOS.*\n//m; s/^(\| Card \| missing \| missing \| )missing/$1partial/m' "$DSX/inventory.md"
  perl -0pi -e 's/^TODO\(macos\): macOS column.*\n//m; s/^\| \| \| \| \| \| \|$/| Primary button | | | `DSPrimaryButtonStyle` | macOS: default action | |/m' "$DSX/components.md"
  R="$(bash "$DIR/evals/check.sh" "$FX" 2>&1)"
  printf '%s\n' "$R" | grep -q "$DOCOK" && printf '%s\n' "$R" | grep -q 'PASS.*inventory.md macOS statuses set from evidence'
  check $? "check.sh: a change to macOS cells and macOS markers only passes"
  cp "$DSX/components.md" "$TMPD/comp" && sed -i '' 's/^| Primary button | | |/| Primary button | | `.borderedProminent` |/' "$DSX/components.md"
  R="$(bash "$DIR/evals/check.sh" "$FX" 2>&1)"
  printf '%s\n' "$R" | grep -q "$DOCBAD" && printf '%s\n' "$R" | grep -q 'components.md: Primary button / iOS cell changed'
  check $? "check.sh: an iOS cell written next to the macOS one FAILs and names it"
  cp "$TMPD/comp" "$DSX/components.md" && sed -i '' '/^TODO(ios): iOS column, same\./d' "$DSX/patterns.md"
  R="$(bash "$DIR/evals/check.sh" "$FX" 2>&1)"
  printf '%s\n' "$R" | grep -q "$DOCBAD" && printf '%s\n' "$R" | grep -qF 'patterns.md: TODO(ios) 3 of 4'
  check $? "check.sh: a removed TODO(ios) line FAILs"
  ( cd "$FX" && git checkout -q -- docs ) && awk -F'|' -v OFS='|' '/^\|/ { $5 = ""; sub(/\|\|/, "|") } 1' \
    "$DSX/components.md" > "$TMPD/old" && cp "$TMPD/old" "$DSX/components.md" && grep -v '^TODO(macos)' "$DSX/components.md" > "$TMPD/old" \
    && cp "$TMPD/old" "$DSX/components.md" && ( cd "$FX" && git -c user.email=f@e -c user.name=f commit -qam old-docs )
  R="$(bash "$DIR/evals/check.sh" "$FX" 2>&1)"
  printf '%s\n' "$R" | grep -q 'FAIL.*components.md has a macOS column'
  check $? "check.sh: docs seeded before the macOS column FAIL until the column is added"
  printf 'stale\n' > "$CTX"
  R="$(bash "$DIR/evals/check.sh" "$FX" 2>&1)"
  [ "$(cat "$CTX")" = stale ] && printf '%s\n' "$R" | grep -q 'WARN.*installed snapshot differs from a fresh run'
  check $? "check.sh writes nothing into the target (it snapshots into a temp file and compares)"
else
  bad "fixture builds"
fi

echo
[ "$FAILED" -eq 0 ] && echo "all machine checks passed" || echo "machine checks FAILED"
exit "$FAILED"
