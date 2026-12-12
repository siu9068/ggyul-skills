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
grep -qx 'name: ios-screen-creator' "$SK";    check $? "screen creator template is named ios-screen-creator"
grep -qx 'name: ios-component-checker' "$CC"; check $? "checker template is named ios-component-checker"
for f in "$SK" "$CC"; do
  awk '/^description:/{d=1} d&&/^---/{exit} d' "$f" | grep -q 'Do NOT'
  check $? "$(basename "$(dirname "$f")") description carries negative triggers"
done
has 'ios-component-checker' "$SK"; check $? "screen creator description routes audits to the sibling checker"
has 'ios-screen-creator' "$CC";    check $? "checker description routes new screens to the sibling screen creator"
if python3 -c 'import yaml' 2>/dev/null; then
  BV="$DIR/../../../toolkit/skills/skill-ops/scripts/validate_skill.py"
  [ -f "$BV" ] && { python3 "$BV" "$DIR/SKILL.md" >/dev/null; check $? "bootstrap SKILL.md frontmatter validates (validate_skill.py)"; }
fi
[ "$(wc -l < "$DIR/SKILL.md")" -lt 500 ]; check $? "bootstrap SKILL.md is under 500 lines"
# a filled install is the machine, about 20 lines of slot growth and about 140 lines of Appendix A
# (generation guide section 2): under check.sh's 600-line warning
M="$(awk '/APPENDIX-A:START/{print NR; exit}' "$SK")"
[ "${M:-999}" -le 410 ]; check $? "screen creator machine is at most 410 lines ($M), so a filled install stays under 600"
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
grep -m1 'Immediate action' "$SK" | grep -qF '`bash .claude/skills/ios-screen-creator/scripts/update-skill-context.sh`'
check $? "the first instruction runs the contract's snapshot command, in one code span"
grep -qF 'bash .claude/skills/ios-screen-creator/scripts/scan-drift.sh' "$SK"
check $? "Gate 4 runs the drift scan by its installed path"
grep -qF 'bash .claude/skills/ios-screen-creator/scripts/scan-drift.sh' "$CC"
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
         'ButtonStyle' 'ContentUnavailableView' 'Liquid Glass' 'GlassEffectContainer' '44x44pt' \
         '@ScaledMetric' 'CancellationError' '.onAppear { Task' 'Paired conventions' '#Preview' \
         'accessibility3' 'inventory.md' 'iOS column' 'what was NOT verified'; do
  has "$w" "$SK"; check $? "machine carries '$w'"
done
for w in 'This is the one promotion rule' 'third time inside one feature' 'creates the model in its own `@State`' \
         'a first load returns the state to `.idle`' 'a later load keeps the state it had before' \
         'draws in secondary style is yours' '`ProgressView("label")` label' \
         'inside the scrolling container that carries `.refreshable`' 'the `List`'"'"'s only row' \
         '.listRowBackground(Color.clear)' 'Never an `.overlay` on the `List`' \
         'keeps the loaded list and surfaces the error' 'a failed refresh keeping its content' \
         'Only the App'"'"'s root screen may keep its model' 'Client and DTO tests live in' \
         '44x44pt including its content shape' 'writing only its Role, Variants and iOS cells' 'carries the status only' \
         'whenever the client decodes a contract' 'Appendix A caught up' 'never append beside the old line' \
         'runs from the repo root' 'rewrite or remove each `TODO(ios)` line' 'never its `Executed N tests` line' \
         'never touch the Android or macOS column'; do
  has "$w" "$SK"; check $? "machine carries '$w'"
done
has '44x44pt including its content shape' "$T/assets/ui-defaults.md"; check $? "ui-defaults states the same 44pt rule as 5.2"
[ "$(grep -c 'Promote\*\* when' "$SK")" -eq 1 ] && ! grep -qiE '2\+ places|second use' "$SK" "$CC" "$DIR/SKILL.md" "$DIR/references/"*.md
check $? "one promotion rule, stated once (5.2), nowhere restated as a use count"
for r in R1 R2 R3 R4; do grep -qF "**$r" "$SK"; check $? "render ladder has rung $r"; done
has './assets/gate4-recipes.md' "$SK"; check $? "the render ladder points at assets/gate4-recipes.md"
has 'ImageRenderer' "$SK"; check $? "R2 offers an ImageRenderer render with no new dependency"
has 'counts XCTest only and reads 0 for Swift Testing' "$GR"; check $? "test counts never come from xcodebuild's Executed N tests line"
has '`dynamicTypeSize` is ignored' "$GR"; check $? "R2b records the measured host limit (no Dynamic Type under swift test)"
has 'come out as placeholders' "$GR"; check $? "R2b says ImageRenderer draws List / Form / ScrollView as placeholders"
has 'compiles no asset catalogs' "$GR"; check $? "R2b says a host render shows colorset colors missing"
has 'if #available(iOS 26, *)' "$SK"; check $? "Liquid Glass styles sit behind an availability check (they need iOS 26)"
has '#if os(iOS)' "$SK"; check $? "iOS-only API goes behind #if os(iOS) when the package also builds for macOS"
has '3.44:1' "$SK"; check $? "body text never takes .secondary (measured 3.44:1 on white)"
has '4.02:1' "$SK"; check $? "body text never takes the system blue tint (measured 4.02:1 on white)"
has 'never silently here' "$CC"; check $? "checker Step 0 proposes doc corrections instead of editing them"
for w in 'appearance dark' 'content_size accessibility-extra-extra-extra-large' 'io "$UDID" screenshot' \
         'simctl create' 'simctl delete' 'never boot, shut down or reconfigure a device this run did not create' \
         'SHOT=.build/render' 'sleep 30' 'a system banner or alert over the app voids that shot'; do
  has "$w" "$GR"; check $? "simulator recipe has '$w'"
done
R2C="$(awk '/^## R2c/{f=1} /^## R3/{f=0} f' "$GR")"
printf '%s' "$R2C" | grep -qF 'FLOW=$(mktemp -d)' && printf '%s' "$R2C" | grep -qF "trap 'rm -rf \"\$FLOW\"" \
  && printf '%s' "$R2C" | grep -qF 'SWIFT_DEFAULT_ACTOR_ISOLATION: nonisolated' && printf '%s' "$R2C" | grep -qF -- '-only-testing:' \
  && printf '%s' "$R2C" | grep -qF 'Local.xcconfig' && ! printf '%s' "$R2C" | grep -qF '.build/flow/'
check $? "R2c copies outside the repo, removes the copy, and carries the steps a flow copy needs"
# install only after a successful build: the build line exits on failure, and install chains into launch
grep -qE 'build > \.build/render-build\.log 2>&1 \|\| \{ echo "build failed' "$GR" && grep -qF '&& xcrun simctl launch' "$GR" \
  && ! grep -q 'WAS_BOOTED' "$GR" "$SK"
check $? "simulator recipe installs only after a successful build, on its own device"
VD="$T/assets/visual-defect-checklist.md"
has 'an `.overlay` on the `List` (an overlay does not scroll)' "$VD" && has '.listRowBackground(Color.clear)' "$VD" \
  && ! has '}.overlay { ContentUnavailableView' "$VD" && ! has '}.overlay { ContentUnavailableView' "$SK"
check $? "defect checklist has the overlay item (C6) and nothing prescribes the overlay"
has "a system component's body-size text left in its default gray" "$VD"; check $? "defect checklist E2 covers any system component's secondary text"
grep -qF 'gate4-recipes.md' "$DIR/references/discovery-checklist.md" && ! grep -qF '<an iPhone type>' "$DIR/references/discovery-checklist.md"
check $? "discovery picks the test simulator with the recipe's RUNTIME and TYPE, not a free-form iPhone type"
has '**declared** is where the project itself states the command' "$DIR/references/discovery-checklist.md" \
  && has 'no device model, runtime' "$DIR/references/discovery-checklist.md"
check $? "discovery defines the verify table's declared and observed columns (observed: pass/fail and counts only)"
! grep -qE 'house: `SKILL.md`|report shape' "$DIR/references/"*.md
check $? "references cite only ios-bootstrap/references (the behavior eval installs nothing else of it)"
has 'Lean already. Ship.' "$CC"; check $? "checker's empty report is one line"
has 'only what the user approved' "$CC"; check $? "checker Step 4 applies only approved fixes"
grep -qF 'docs/design-system/mobile/migration.md' "$CC"; check $? "checker token drift starts at the iOS backlog"
has 'Never edit the `## Android` section' "$CC"; check $? "checker never touches the Android backlog"
for w in 'migrate every call site, then delete' 'after all approved edits and deletions run the full chain once' 'applies only' 'promotion rule of the sibling' \
         'runs from the repo root' 'Role, Variants and iOS cells only' 'never the Android or macOS column'; do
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
! grep -nE 'Gate B[123]|GATE B[123]|\bB[123]\b|Discovery Profile|ios-baseline|house baseline|best-practice fill' "$SK" "$CC" >/dev/null
check $? "no bootstrap vocabulary in the templates (the generated pair cannot resolve it)"
# the characters are built from bytes so this file does not contain them itself
STYLE_RE="$(printf '\302\267|\342\206\222|\342\200\224|\343\205\241')"   # middot, arrow, em dash, horizontal bar
STYLE="$(grep -rlE "$STYLE_RE" "$DIR" --include='*.md' --include='*.tpl' --include='*.sh' --include='*.json' 2>/dev/null || true)"
[ -z "$STYLE" ]; check $? "no middot, arrow or em dash characters anywhere in the skill" "in: $(echo $STYLE)"

# --- smoke: build the fixture, install the scripts, run them -----------------------------------------
TMPD="$(mktemp -d)"; trap 'rm -rf "$TMPD"' EXIT
FX="$TMPD/fx"
if bash "$DIR/evals/fixtures/ios-sandbox.sh" "$FX" >/dev/null 2>&1; then
  ok "fixture builds"
  mkdir -p "$FX/.claude/skills/ios-screen-creator"
  cp -R "$T/." "$FX/.claude/skills/ios-screen-creator/"
  ( cd "$FX" && bash .claude/skills/ios-screen-creator/scripts/update-skill-context.sh >/dev/null 2>&1 )
  check $? "snapshot runs on the fixture"
  CTX="$FX/.claude/skills/ios-screen-creator/assets/codebase-context.md"
  [ -s "$CTX" ]; check $? "snapshot writes assets/codebase-context.md"
  for row in 'package targets (non-test) | 3' 'views (struct ...: View outside DesignSystem and tests) | 5' '@Observable models | 2'; do
    grep -qF "| $row |" "$CTX"; check $? "snapshot Scale row: $row"
  done
  grep -qF '`SummaryCard` in AppFeature, OrdersFeature' "$CTX"; check $? "snapshot lists the duplicated SummaryCard"
  grep -qF 'Not in any scheme test list:** `OrdersFeatureTests`' "$CTX"; check $? "snapshot catches the test target missing from the scheme"
  grep -qF '<!-- inventory: empty -->' "$CTX"; check $? "snapshot marks the empty DesignSystem inventory"
  grep -qF '| navigationDestination(for: |  |' "$CTX" && grep -qF '| Route enums | 0 |' "$CTX"
  check $? "snapshot counts no navigation that only a comment names"
  ! grep -qF "$FX" "$CTX"; check $? "snapshot writes no absolute path (same file on every machine)"
  mkdir -p "$TMPD/mac/apps/desktop/macos"
  printf 'targets:\n  Desk:\n    type: application\n    platform: macOS\n' > "$TMPD/mac/apps/desktop/macos/project.yml"
  PROJECT_ROOT="$TMPD/mac" SNAPSHOT_OUT="$TMPD/mac.md" bash "$T/scripts/update-skill-context.sh" >/dev/null 2>&1
  [ $? -eq 1 ]; check $? "a Mac app alone has no iOS snapshot"
  PROJECT_ROOT="$TMPD/mac" bash "$T/scripts/scan-drift.sh" >/dev/null 2>&1
  [ $? -eq 2 ]; check $? "a Mac app alone has no iOS drift scope"
  cp -R "$FX/apps/mobile" "$TMPD/mac/apps/"
  PROJECT_ROOT="$TMPD/mac" SNAPSHOT_OUT="$TMPD/mixed.md" bash "$T/scripts/update-skill-context.sh" >/dev/null 2>&1 \
    && grep -q 'iOS root: .*apps/mobile/ios' "$TMPD/mixed.md" && ! grep -q '2 iOS project roots' "$TMPD/mixed.md"
  check $? "a sibling Mac app does not count as a second iOS project"
  # a token declared in both branches of an #if is one inventory entry, on a copy with a DesignSystem
  cp -R "$FX" "$TMPD/fxds"; DSD="$TMPD/fxds/apps/mobile/ios/Packages/Sources/DesignSystem"; mkdir -p "$DSD"
  printf '%s\n' 'import SwiftUI' 'extension Color {' '    public static let dsPrimary = Color("Primary", bundle: .module)' \
    '    #if os(iOS)' '        public static let dsSurface = Color(uiColor: .systemBackground)' '    #else' \
    '        public static let dsSurface = Color(nsColor: .windowBackgroundColor)' '    #endif' '}' > "$DSD/Colors.swift"
  ( cd "$TMPD/fxds" && SNAPSHOT_OUT="$TMPD/ds.md" bash .claude/skills/ios-screen-creator/scripts/update-skill-context.sh >/dev/null 2>&1 )
  grep -qF '| shared UI entries (section 4 rows) | 2 |' "$TMPD/ds.md" && [ "$(grep -c '`\.dsSurface`' "$TMPD/ds.md")" -eq 1 ]
  check $? "snapshot lists a token declared in both branches of an #if once"

  OUT="$(cd "$FX" && bash .claude/skills/ios-screen-creator/scripts/scan-drift.sh)"; RC=$?
  [ "$RC" -eq 0 ]; check $? "drift scan exits 0 (a report, not a gate)"
  BADL="$(printf '%s\n' "$OUT" | grep -v '^# total ' | grep -vE '^[a-z-]+	[^	]+:[0-9]+	' || true)"
  [ -z "$BADL" ]; check $? "every finding is RULE<TAB>path:line<TAB>snippet" "bad: $(printf '%s' "$BADL" | head -2)"
  printf '%s\n' "$OUT" | tail -1 | grep -qE '^# total [1-9][0-9]*$'; check $? "drift scan ends with a non-zero '# total N'"
  for rule in raw-color raw-spacing font-size icon-button-unlabeled button-wrapper foreground-color no-preview; do
    printf '%s\n' "$OUT" | grep -q "^$rule	"; check $? "drift scan finds planted $rule"
  done
  [ "$(printf '%s\n' "$OUT" | grep -c '^raw-color	.*SummaryCard')" -eq 2 ]; check $? "raw-color found in both SummaryCard copies"
  ! printf '%s\n' "$OUT" | grep -q '^system-color'; check $? "no system-color findings while no DesignSystem colors exist"
  ( cd "$FX" && bash .claude/skills/ios-screen-creator/scripts/scan-drift.sh does-not-exist >/dev/null 2>&1 ); [ $? -eq 2 ]
  check $? "drift scan exits 2 on a usage error"
  # an exemption line drops only its rule on its glob, under the stock /bin/bash (3.2 on macOS)
  SDX="$FX/.claude/skills/ios-screen-creator/scripts/scan-drift-exempt.sh"
  awk '{print} /^EXEMPT="\$\(cat <<.EOF.$/{print "raw-color\t*SummaryCard*"}' \
    "$FX/.claude/skills/ios-screen-creator/scripts/scan-drift.sh" > "$SDX"
  EOUT="$(cd "$FX" && /bin/bash "$SDX" 2>"$TMPD/exempt.err")"; rm -f "$SDX"
  N="$(printf '%s\n' "$OUT" | tail -1 | grep -oE '[0-9]+$')"
  [ ! -s "$TMPD/exempt.err" ] && ! printf '%s\n' "$EOUT" | grep -q '^raw-color	.*SummaryCard' \
    && printf '%s\n' "$EOUT" | tail -1 | grep -qx "# total $((N - 2))"
  check $? "an EXEMPT line drops its rule on its glob only (/bin/bash)" "$(head -2 "$TMPD/exempt.err")"

  # check.sh's machine-body and verify-site items, on a synthetic fill (a multi-line verify sequence)
  # and on the same fill with one machine line deleted
  mkdir -p "$FX/.claude/skills/ios-component-checker"; cp "$CC" "$FX/.claude/skills/ios-component-checker/SKILL.md"
  mv "$FX/.claude/skills/ios-screen-creator/SKILL.md.tpl" "$FX/.claude/skills/ios-screen-creator/SKILL.md"
  sed -i '' 's|^IOS_ROOT_FIXED=""|IOS_ROOT_FIXED="apps/mobile/ios"|' "$FX/.claude/skills/ios-screen-creator/scripts/"*.sh
  perl -0pi -e 's/\{\{VERIFY_SEQUENCE\}\}/`(cd apps\/mobile\/ios && xcrun swift-format lint --strict -r App)` then\n      `(cd apps\/mobile\/ios\/Packages && swift test)`/g; s/\{\{[A-Z0-9_]+\}\}/filled/g' \
    "$FX/.claude/skills/ios-screen-creator/SKILL.md" "$FX/.claude/skills/ios-component-checker/SKILL.md"
  R="$(bash "$DIR/evals/check.sh" "$FX" 2>&1)"
  printf '%s\n' "$R" | grep -q 'PASS.*ios-screen-creator machine body matches' \
    && printf '%s\n' "$R" | grep -q 'PASS.*ios-component-checker machine body matches'
  check $? "check.sh: a fill that touches only slots passes the machine-body item"
  printf '%s\n' "$R" | grep -q 'PASS.*verify sequence has one source'
  check $? "check.sh: a multi-line verify sequence resolves in Gate 2"
  grep -v '^\*\*Prop explosion\.\*\*' "$FX/.claude/skills/ios-screen-creator/SKILL.md" > "$TMPD/sc" && cp "$TMPD/sc" "$FX/.claude/skills/ios-screen-creator/SKILL.md"
  R="$(bash "$DIR/evals/check.sh" "$FX" 2>&1)"
  printf '%s\n' "$R" | grep -q 'FAIL.*ios-screen-creator machine body matches' && printf '%s\n' "$R" | grep -qF 'port: **Prop explosion.**'
  check $? "check.sh: a machine line missing from an install FAILs and names the line to port"
  sed -i '' 's/-> `filled` (migration.md iOS row)/-> `filled` (proposed)/' "$FX/.claude/skills/ios-component-checker/SKILL.md"
  R="$(bash "$DIR/evals/check.sh" "$FX" 2>&1)"
  printf '%s\n' "$R" | grep -q 'FAIL.*ios-component-checker machine body matches' && printf '%s\n' "$R" | grep -qF 'edited next to a slot'
  check $? "check.sh: template text edited next to a slot FAILs (a fill replaces the slot only)"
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
