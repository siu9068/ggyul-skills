#!/usr/bin/env bash
#
# Machine-layer grader: checks assets/template/ and the checker template directly, with NO target
# repo. check.sh <target> grades a generated install (the recipe layer); this one grades what every
# install inherits, so a machine defect is caught once here instead of in each install.
#
# The scripts are executed, not just parsed: the snapshot against evals/fixtures/android-sandbox.sh,
# the drift scan against a line-per-rule fixture. Both run under /bin/bash with PATH limited to the
# system tools, because the generated scripts must work on a stock macOS (bash 3.2, BSD userland).
#
# Usage:  bash evals/check-template.sh          Exit 0 if every check passes, 1 otherwise.

set -uo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
T="$DIR/assets/template"
SK="$T/SKILL.md.tpl"
CC="$DIR/assets/template-component-checker/SKILL.md.tpl"
GG="$DIR/references/generation-guide.md"
FAILED=0
# run a script the way a stock macOS would: bash 3.2, BSD userland, nothing from the caller's env
sys() { env -i HOME="$HOME" PATH=/usr/bin:/bin "$@"; }

ok()   { printf '  \033[32mPASS\033[0m  %s\n' "$1"; }
bad()  { printf '  \033[31mFAIL\033[0m  %s\n' "$1"; FAILED=1; }
note() { printf '        %s\n' "$1"; }
check(){ if [ "$1" -eq 0 ]; then ok "$2"; else bad "$2"; [ -n "${3:-}" ] && note "$3"; fi; }
has()  { tr '\n' ' ' < "$2" | tr -s ' ' | grep -qiF -- "$1"; }

echo "== machine checks against $DIR =="

# --- files ------------------------------------------------------------------------------
for f in "$DIR/SKILL.md" "$SK" "$CC" "$T/scripts/config.sh" "$T/scripts/update-skill-context.sh" \
         "$T/scripts/scan-drift.sh" "$T/assets/ui-defaults.md" "$T/assets/visual-defect-checklist.md" \
         "$T/assets/compose-rules.md" "$T/assets/gate2-plan.md" "$T/assets/gate4-checks.md" \
         "$DIR/references/discovery-checklist.md" "$DIR/references/android-baseline.md" "$GG" \
         "$DIR/references/design-harvest.md" "$DIR/evals/fixtures/android-sandbox.sh" "$DIR/evals/check.sh" \
         "$DIR/evals/trigger-eval.json"; do
  [ -f "$f" ]; check $? "ships ${f#"$DIR"/}"
done
[ -z "$(find "$DIR/assets/template-component-checker" -name '*.sh')" ]
check $? "the checker template ships no script (it runs the sibling's)"

# --- frontmatter, size, house style -------------------------------------------------------
python3 - "$DIR/SKILL.md" "$SK" "$CC" <<'PY'
import re, sys, yaml
bad = 0
for i, p in enumerate(sys.argv[1:]):
    t = open(p).read()
    if i:  # templates: fill every slot with a dummy so the YAML is what an install would carry
        t = re.sub(r"\{\{[A-Z0-9_]+\}\}", "x", t)
    m = re.match(r"^---\n(.*?)\n---\n", t, re.S)
    d = yaml.safe_load(m.group(1)) if m else None
    desc = str((d or {}).get("description", ""))
    if not d or not d.get("name") or not desc or "<" in desc or ">" in desc or len(desc) > 1024 or "Do NOT" not in desc:
        print("      bad frontmatter: " + p); bad = 1
sys.exit(bad)
PY
check $? "the bootstrap and both templates have valid frontmatter (name, description under 1024, no angle brackets, a Do NOT clause)"
LEAD="$(awk '/^description: >-/{getline; sub(/^ +/, ""); print length($0); exit}' "$DIR/SKILL.md")"
[ "${LEAD:-999}" -le 138 ]
check $? "the description's first line (the lead) is at most 138 characters ($LEAD)"
N="$(wc -l < "$DIR/SKILL.md" | tr -d ' ')"; [ "$N" -lt 500 ]
check $? "SKILL.md is under 500 lines ($N)"
N="$(wc -l < "$SK" | tr -d ' ')"; [ "$N" -le 450 ]
check $? "the creator template is at most 450 lines, so a filled install lands near 500 ($N)"
python3 - "$DIR" <<'PY'
import pathlib, sys
bad = {chr(0xB7): "middot", chr(0x2192): "arrow", chr(0x2014): "em dash", chr(0x2015): "horizontal bar"}
hits = [f"{p}:{i} {n}" for p in pathlib.Path(sys.argv[1]).rglob("*") if p.is_file()
        for i, l in enumerate(p.read_text(errors="replace").splitlines(), 1) for c, n in bad.items() if c in l]
print("\n".join("      " + h for h in hits[:10])); sys.exit(1 if hits else 0)
PY
check $? "no middot, arrow or em dash anywhere in the skill (house style)"

for doc in "$SK" "$CC"; do
  grep -q 'SNAPSHOT_OUT=' "$doc"
  check $? "pre-approval snapshot uses a temporary output in $(basename "$(dirname "$doc")")"
done
[ "$(cat "$SK" "$CC" | grep -oF '{{VERIFY_SEQUENCE}}' | wc -l)" -eq 1 ] && grep -q 'Gate 2 item 7' "$CC"
check $? "one verification sequence shared by the creator and checker"
has 'return proposed edits' "$SK" && has 'appearance or interaction' "$SK"
check $? "parallel workers return doc changes and render only affected callers"

# --- slots and vocabulary -----------------------------------------------------------------
python3 - "$SK" "$CC" "$GG" <<'PY'
import re, sys
text = open(sys.argv[1]).read() + open(sys.argv[2]).read()
guide = open(sys.argv[3]).read()
unknown = sorted({s for s in re.findall(r"\{\{[A-Z0-9_]+\}\}", text) if s not in guide})
print("      undocumented: " + ", ".join(unknown)) if unknown else None
sys.exit(1 if unknown else 0)
PY
check $? "every {{SLOT}} in the templates is named in the generation guide"
! grep -nE 'Gate B[123]|\bB[123]\b|Discovery Profile|discovery-checklist|android-baseline|house-verified|best-practice fill|generation-guide|design-harvest|screen-creator-bootstrap|the recipe' \
    "$SK" "$CC" "$T"/assets/*.md "$T"/scripts/*.sh
check $? "the templates carry no bootstrap vocabulary (they ship verbatim into every install)"
! grep -niw 'baseline' "$SK" "$CC" "$T"/assets/*.md "$T"/scripts/*.sh
check $? "the templates never say 'baseline' (the word the generator forbids; the snapshot's lists are inventories)"
! grep -n 'gradlew --stop' "$SK" "$CC" "$T"/assets/*.md "$DIR"/references/*.md | grep -viE 'never|not run'
check $? "nothing tells a generated skill or discovery to run ./gradlew --stop (it kills parallel builds sharing GRADLE_USER_HOME)"
! grep -nE '> *build/[a-z0-9-]+\.log' "$SK" "$CC" "$T"/assets/*.md "$DIR"/references/*.md | grep -v 'mkdir -p build'
check $? "every > build/<x>.log redirect is preceded by mkdir -p build (a fresh clone has no build/)"
! grep -qE '\{\{' "$T"/scripts/*.sh "$T"/assets/*.md
check $? "scripts and assets carry no {{slots}} (they are tailored through TAILOR lines instead)"

# --- the orchestrator contract (contract section 4) -------------------------------------------
for needle in 'GATE 1 (decide)' 'GATE 2 (plan)' 'GATE 3 (build)' 'GATE 4 (report)' \
              'No file created or edited' 'Plan round' 'Build round' 'GATE 1-2 only' \
              'API contract input' 'exactly that contract' 'blocked question' 'never manufacture inputs' \
              'apps/api' 'Detailed Gate 2' 'Verify plan, Blocked' 'Files changed' 'Verify commands run' \
              'done criterion passed' 'Deviations from the plan' 'What was NOT verified' 'assumed' \
              'External decisions are never defaulted' 'registered, not reachable: <question>' \
              'which existing screen, tab or deep link opens it' 'Registration is never blocked' \
              'Registration (always)' 'Entry point (never defaulted)' 'the record lives in the report' \
              "gate record is the Gate 4 report's" '**Decisions** and **Plan**, two headed sections' \
              'is an input, not a default' 'does not forbid accepting one the caller decided'; do
  has "$needle" "$SK"; check $? "creator carries the orchestrator contract: '$needle'"
done
for needle in '## Decisions' '## Files' '## Signatures' '## Verify plan' '## Blocked' 'lsof -nP -iTCP:5037 -sTCP:LISTEN'; do
  has "$needle" "$T/assets/gate2-plan.md"; check $? "gate2-plan.md (detailed Gate 2, render probe) carries '$needle'"
done

# --- machine content -----------------------------------------------------------------------
grep -qF 'run `bash .claude/skills/android-screen-creator/scripts/update-skill-context.sh` from the repo root' "$SK"
check $? "the Immediate action line names the exact snapshot command, one code span"
grep -q '^### 5.4 Quality rules' "$SK" && grep -qF '.claude/skills/android-screen-creator/SKILL.md' "$CC" && grep -qF '(§5.4)' "$CC"
check $? "the checker points at the creator's '### 5.4 Quality rules', and that heading exists"
for needle in 'Scope ledger' 'clean `git diff`' 'leaf-first' 'The ladder before anything new' 'ponytail:' \
              'skipped: X, add when Y' 'No unrequested structure' 'Prop explosion' 'Design-system bypass' \
              'collectAsStateWithLifecycle' 'stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000)' \
              'never a `Channel` or `SharedFlow`' 'hiltViewModel<VM, VM.Factory>' 'SavedStateHandle' \
              'rememberSaveable' 'insets' '48dp' 'never `""`' 'heading()' 'heightIn' \
              'stringResource' '@PreviewLightDark' '@PreviewFontScale' 'Paired conventions' \
              'Root cause before any fix' 'No output, no claim' 'scan-drift.sh' 'inventory.md' 'full pill' \
              'only when Appendix A says the theme defines extra roles' 'mkdir -p build' 'Never run' \
              'temporary snapshot from step 0' 'Every error code the contract lists is an expected state' \
              'carries the code (`Error(code: Int?)`)' 'only for a decoding failure (`SerializationException`)' \
              'unknown fallback' 'JSON example' 'as `Double`' 'nullability `assumed` non-null' \
              'list each ambiguity as blocked' 'on Navigation 3' 'on Navigation 2' \
              'The map covers `patterns.md` too' 'Appendix A caught up' 'never append parallel text' \
              '@StringRes val userMessage: Int?' 'only if this screen actually needs it' 'Promotion is a move' \
              'add or update its `components.md` row' 'the cell carries the status only' 'internal` or public' \
              'verified, never written' 'compose-rules.md' 'gate2-plan.md' 'gate4-checks.md' \
              '**R1**' '**R2**' '**R3**' '**R4**' 'mock data' 'no dark scheme (token source absent)' \
              'opens no row' 'edited to host the entry point' 'only followed §5.4 adds nothing' "moved to that line's new number"; do
  has "$needle" "$SK"; check $? "creator machine names '$needle'"
done
for needle in 'imePadding' 'never `""`' 'heading()' 'heightIn' 'internal` or public' 'always `private`' \
              'Clip before `clickable`' 'LaunchedEffect'; do
  has "$needle" "$T/assets/compose-rules.md"; check $? "compose-rules.md carries '$needle'"
done
for needle in 'mkdir -p build' 'Never `./gradlew --stop`' '--no-daemon' 'Root cause before any fix' \
              'adb exec-out screencap -p' 'cmd uimode night yes' 'font_scale 2.0' 'font_scale 1.0' \
              'never commit that' 'no dark scheme (token source absent)' 'R2 (mock data)' \
              'enableAccessibilityChecks()' 'uiautomator dump' 'cannot prove' 'checked in code, not at runtime' \
              'lsof -nP -iTCP:5037 -sTCP:LISTEN' 'build/render/'; do
  has "$needle" "$T/assets/gate4-checks.md"; check $? "gate4-checks.md (Gradle, render ladder, a11y) carries '$needle'"
done
has "platform component's own defaults" "$T/assets/ui-defaults.md"
check $? "ui-defaults.md says a platform component's own defaults beat a sibling screen's value"
! grep -rn "pgrep -f 'adb" "$DIR" --include='*.md' --include='*.tpl' --include='*.sh' | grep -v 'evals/check-template.sh'
check $? "no adb probe by pgrep -f (it matches its own command line); lsof on port 5037 instead"
! grep -nE '> */tmp/' "$SK" "$CC" "$T"/assets/*.md
check $? "no generated-skill recipe writes a screenshot or log to /tmp (\$TMPDIR or <ANDROID_ROOT>/build/render)"
for needle in 'IOException to the offline variant' 'the fake is written in step 4 instead' 'no convention document' \
              'no device, no cache, no timing' 'only when its result or counts differ' 'about 130 lines' \
              'per-subsection budgets' 'A B2 decision is never dropped' 'pointer line to that backlog' \
              'warns above 600' 'at most 150' 'never as the language of new copy' 'describes, never schedules'; do
  grep -qF -- "$needle" "$GG"; check $? "the generation guide says '$needle'"
done
grep -qF 'the scan needs no body suffix' "$DIR/SKILL.md" && grep -q 'elif \[ "$NL" -le 700 \]; then warn' "$DIR/evals/check.sh" \
  && grep -qF '[ "$NA" -le 150 ]' "$DIR/evals/check.sh" && grep -qF 'still holds what its sentence names' "$DIR/evals/check.sh"
check $? "the B2 recap matches config.sh (entry suffix only); check.sh warns above 600 or an Appendix A above 150, fails above 700, and warns on a drifted citation"
grep -qE 'leaf composables, stateless, each with previews, and the strings they read' "$GG" \
  && grep -q -- '--rerun-tasks' "$DIR/references/discovery-checklist.md" && grep -q -- '--rerun-tasks' "$GG"
check $? "the guide builds strings with the leaves, and B1 and Refresh measure with --rerun-tasks"
ROWS="$(awk '/^## Step 2/{f=1} /^## Step 3/{f=0} f && /^\| [0-9]+ \|/' "$CC" | wc -l | tr -d ' ')"
[ "$ROWS" -eq 13 ]; check $? "the checker's detector table has the 13 contract rows ($ROWS)"
for needle in '## Consolidate' '## Promote' '## Split' '## Token drift' '## A11y' '## Edges & states' \
              '## Partial registration' '## Stale docs' '## Cut' '## Deferred' 'Lean already. Ship.' \
              'docs/design-system/mobile/migration.md' 'Never edit the iOS section' 'a marker with **no trigger**' \
              'A promotion is a move' 'Edit nothing here' 'to `applied`' '`components.md` row' \
              'assets/compose-rules.md' 'mkdir -p build'; do
  grep -qF -- "$needle" "$CC"; check $? "checker carries '$needle'"
done
! grep -qE '\{\{(DESIGN_TOKEN_RULES|TEST_CONVENTION_RULES|COMPONENT_LOCATION_RULES|FORBIDDEN_PATTERNS)\}\}' "$CC"
check $? "the checker copies no project fact (no token, test, location or house-rule slot)"
PB=""; for h in 'Component structure & commonization' 'Design system & tokens' 'Test convention' 'Forbidden patterns / house rules'; do
  grep -qF "\"$h\"" "$CC" && grep -qxF "### $h" "$SK" || PB="$PB $h"; done
[ -z "$PB" ]; check $? "every creator Appendix A heading the checker points at exists in the creator template" "$PB"

# --- the scripts run, on a stock macOS userland --------------------------------------------
for s in "$T"/scripts/*.sh "$DIR"/evals/*.sh "$DIR"/evals/fixtures/*.sh; do
  /bin/bash -n "$s"; check $? "bash -n ${s#"$DIR"/}"
done
SBX="$(mktemp -d)"
bash "$DIR/evals/fixtures/android-sandbox.sh" "$SBX/repo" >/dev/null
R="$SBX/repo"; S="$R/.claude/skills/android-screen-creator"
mkdir -p "$S" && cp -R "$T/scripts" "$S/"

# dry run: reads the target, writes only where SNAPSHOT_OUT says
( cd "$SBX" && sys SNAPSHOT_ROOT="$R" SNAPSHOT_OUT="$SBX/dry.md" /bin/bash "$T/scripts/update-skill-context.sh" ) >/dev/null 2>&1
[ -s "$SBX/dry.md" ] && [ -z "$(cd "$R" && git status --porcelain --untracked-files=all | grep -v '^?? .claude/')" ] \
  && [ -z "$(find "$T" -name codebase-context.md)" ]
check $? "SNAPSHOT_ROOT dry run writes its output outside the target and outside this skill"

OUT="$(cd "$R" && sys /bin/bash .claude/skills/android-screen-creator/scripts/update-skill-context.sh 2>&1)"; RC=$?
CTX="$S/assets/codebase-context.md"
[ "$RC" -eq 0 ] && [ -s "$CTX" ]; check $? "the snapshot runs clean under /bin/bash + BSD tools on the fixture" "$OUT"
! grep -qF "$(cd "$R" && pwd -P)" "$CTX" && ! grep -qF "$SBX" "$CTX"
check $? "the snapshot names no absolute path (it is tracked; a path would differ per checkout)"
for sec in '## 1. Stack' '## 2. Modules' '## 3. Navigation' '## 4. Shared composables' '## 5. Feature-local' \
           '## 6. ViewModels' '## 7. Data layer' '## 8. Theme' '## 9. Strings and tests' '## 10. Scale'; do
  grep -qF "$sec" "$CTX"; check $? "snapshot writes '$sec'"
done
row() { awk -F'|' -v k="$1" 'index($2, k) { gsub(/ /, "", $3); print $3 }' "$CTX" | head -1; }
[ "$(row 'kotlin source files')" = 15 ] && [ "$(row 'public composables')" = 6 ] && [ "$(row 'navigation keys')" = 2 ] \
  && [ "$(row 'ViewModels')" = 2 ] && [ "$(row 'files with raw color')" = 2 ] && [ "$(row 'test files')" = 2 ]
check $? "snapshot §10 counts match the fixture (15 files, 6 composables, 2 keys, 2 ViewModels, 2 color files, 2 tests)" \
        "$(sed -n '/^## 10/,$p' "$CTX" | head -14 | tr '\n' ' ')"
[ "$(row 'minSdk')" = 24 ] && [ "$(row 'core library desugaring')" = off ]
check $? "snapshot §1 records minSdk (24) and core library desugaring (off), which §5.4 gates java.time on"
grep -q '<!-- inventory: empty -->' "$CTX"; check $? "an empty design-system folder is marked, not shown as zeros"
grep -qE '^ +2  #1E88E5$' "$CTX" && grep -qE '^ +2  #9E9E9E$' "$CTX" && grep -qE '^ +2  shape:12dp$' "$CTX"
check $? "snapshot §8 counts applied values per file, normalised (#1E88E5, #9E9E9E, shape:12dp in 2 files)"
grep -q 'Same name defined in more than one file.*InfoCard' "$CTX"; check $? "snapshot flags the duplicated InfoCard"
grep -q 'missing in .*values-ko/strings.xml.*orders_empty' "$CTX"; check $? "snapshot flags the string missing from values-ko"
grep -q 'GET api/v1/orders' "$CTX" && grep -q 'OrdersViewModel.*OrdersUiState' "$CTX"
check $? "snapshot lists endpoints and ViewModel state types"
! grep -q '| `OrdersScreen` .* | 1 |' "$CTX"
check $? "the nav host registering an entry does not count as a second feature using it"
printf '@Serializable\ndata class Detail(\n    val id: String,\n) : NavKey\nsealed interface Tab : NavKey {\n    data object Home : Tab\n}\nclass Holder(val key: NavKey)\n' \
  >> "$R/apps/mobile/android/app/src/main/kotlin/com/acme/app/orders/OrdersApi.kt"
( cd "$R" && sys /bin/bash .claude/skills/android-screen-creator/scripts/update-skill-context.sh ) >/dev/null 2>&1
grep -q 'Keys with no registration.*Detail, Home' "$CTX" && ! grep -qE 'Keys with no registration.*(Tab|Holder)' "$CTX"
check $? "snapshot flags unregistered keys, a multi-line data class and a sealed subtype included, never their parent or a NavKey parameter"

# drift scan: one line per rule, plus idioms it must spare
K="$R/apps/mobile/android/app/src/main/kotlin/com/acme/app"
mkdir -p "$K/ui/component" "$K/ui/theme" "$K/probe"
cat > "$K/ui/component/AppButton.kt" <<'KT'
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Text
@Composable
fun AppPrimaryButton(onClick: () -> Unit) { Button(onClick = onClick) { } }
@Composable
fun AppUnpreviewed() { }
@PreviewLightDark
@Composable
private fun AppPrimaryButtonPreview() { AppPrimaryButton(onClick = {}) }
KT
printf 'val Brand = Color(0xFF123456)\nval Corner = RoundedCornerShape(16.dp)\n' > "$K/ui/theme/Color.kt"
printf '@Composable\nfun AppTheme(content: @Composable () -> Unit) {\n    MaterialTheme(content = content)\n}\n' > "$K/ui/theme/Theme.kt"
cat > "$K/probe/Probe.kt" <<'KT'
import androidx.compose.material3.Button
import androidx.compose.material3.Text
import androidx.compose.material.Divider
import androidx.compose.material.icons.Icons
@Composable
fun ProbeContent(viewModel: ProbeViewModel = hiltViewModel()) {
    Text("Hello")
    Icon(Icons.Default.Add, contentDescription = "")
    Box(Modifier.padding(13.dp).background(Color.Red).size(1.dp).padding(16.dp))
    Text(stringResource(R.string.x), fontSize = 15.sp, color = Color(0xFF1E88E5))
    Surface(shape = RoundedCornerShape(10.dp), color = Color.Transparent) { }
    val s by flow.collectAsState()
    val ok by flow.collectAsStateWithLifecycle()
    Icon(painter, contentDescription = null)
    Text(text = "$count")
}
@Composable
fun ProbeScreen(viewModel: ProbeViewModel = hiltViewModel()) { }
@Preview
@Composable
private fun ProbeContentPreview() { Text("preview literal is fine") }
fun probeGrid() = Modifier.height(2.dp).width(28.dp).padding(72.dp)
fun probeOff() = Modifier.padding(6.dp)
KT
mkdir -p "$K/ui/common"
printf '@Composable\nfun OrderBadge(text: String) { }\n' > "$K/ui/common/OrderBadge.kt"
printf 'class ProbeViewModel : ViewModel() {\n    private val events = Channel<String>()\n}\n' > "$K/probe/ProbeViewModel.kt"
DR="$(cd "$R" && sys /bin/bash .claude/skills/android-screen-creator/scripts/scan-drift.sh 2>&1)"; DRC=$?
[ "$DRC" -eq 0 ]; check $? "scan-drift exits 0 after a scan with findings"
[ "$(printf '%s\n' "$DR" | tail -1 | grep -cE '^# total [0-9]+$')" -eq 1 ]
check $? "scan-drift ends with '# total N'"
printf '%s\n' "$DR" | { grep -v '^# ' || true; } | awk -F'\t' 'NF != 3 || $2 !~ /:[0-9]+$/ { bad = 1 } END { exit bad }'
check $? "every finding is RULE<TAB>path:line<TAB>snippet"
P="apps/mobile/android/app/src/main/kotlin/com/acme/app/probe/Probe.kt"
for exp in "text-literal:$P:7" "icons-artifact:$P:8" "empty-content-description:$P:8" "raw-dp:$P:9" \
           "color-named:$P:9" "raw-sp:$P:10" "color-literal:$P:10" "raw-shape:$P:11" \
           "collect-no-lifecycle:$P:12" "m2-import:$P:3" "m3-bypass:$P:1" "vm-outside-entry:$P:6" \
           "ui-event-stream:${P%Probe.kt}ProbeViewModel.kt:2" \
           "ds-no-preview:apps/mobile/android/app/src/main/kotlin/com/acme/app/ui/component/AppButton.kt:7" \
           "ds-no-preview:apps/mobile/android/app/src/main/kotlin/com/acme/app/ui/common/OrderBadge.kt:2" \
           "raw-dp:$P:23"; do
  rule="${exp%%:*}"; loc="${exp#*:}"
  printf '%s\n' "$DR" | grep -qF "$rule	$loc	"; check $? "scan-drift rule '$rule' fires at ${loc##*/}"
done
for spared in "$P:13" "$P:14" "$P:15" "$P:18" "$P:21" "$P:22" "$P:2	" "ui/theme/Color.kt" "AppButton.kt:5" "m2-import	$P:4"; do
  ! printf '%s\n' "$DR" | grep -qF -- "$spared"; check $? "scan-drift spares '${spared##*/}' (idiom, entry composable, preview, theme, previewed wrapper, 4dp grid and 2dp hairline)"
done
[ "$(printf '%s\n' "$DR" | grep -cF "raw-dp	$P:9")" -eq 1 ]; check $? "one raw-dp finding per line, not per value"
ONE="$(cd "$R" && sys /bin/bash .claude/skills/android-screen-creator/scripts/scan-drift.sh no/such/path "$P" 2>/dev/null)"
( cd "$R" && sys /bin/bash .claude/skills/android-screen-creator/scripts/scan-drift.sh no/such/path ) >/dev/null 2>&1; [ $? -eq 2 ] \
  && printf '%s\n' "$ONE" | grep -q '^# scanned 1 files$'
check $? "scan-drift exits 2 when no given path exists, and skips a missing one among others"
DOT="$(cd "$K/ui" && sys /bin/bash "$S/scripts/scan-drift.sh" . 2>&1)"
! printf '%s\n' "$DOT" | grep -qE 'ui/theme|/\./' && printf '%s\n' "$DOT" | grep -qF 'ui/component/AppButton.kt:7'
check $? "scan-drift . from a subfolder skips the theme folder and prints clean repo-relative paths"
( cd "$R" && sys /bin/bash .claude/skills/android-screen-creator/scripts/scan-drift.sh --bogus ) >/dev/null 2>&1; [ $? -eq 2 ]
check $? "scan-drift exits 2 on an unknown flag"
SUB="$(cd "$R/apps/mobile/android" && sys /bin/bash ../../../.claude/skills/android-screen-creator/scripts/scan-drift.sh app/src/main/kotlin/com/acme/app/orders 2>&1)"
printf '%s\n' "$SUB" | grep -q '^# scanned 6 files$' && printf '%s\n' "$SUB" | grep -qF 'apps/mobile/android/app/src/main/kotlin/com/acme/app/orders/InfoCard.kt:25'
check $? "scan-drift takes a folder relative to the current directory and prints repo-relative paths"
( cd "$R" && sys /bin/bash .claude/skills/android-screen-creator/scripts/update-skill-context.sh ) >/dev/null 2>&1
sed -n '/^## 4\./,/^## 5\./p' "$CTX" | grep -q '| `OrderBadge` | .*ui/common/OrderBadge.kt' \
  && ! sed -n '/^## 5\./,/^## 6\./p' "$CTX" | grep -q 'OrderBadge' && grep -q '^Domain-aware shared UI folders: .*ui/common' "$CTX"
check $? "a ui/common/ folder created after generation is shared (snapshot §4, not §5) with no config edit"
grep -qE '^Wrapped material3 names .*: Button *$' "$CTX"; check $? "snapshot §4 lists the wrapped names the scan uses (Button, not Text or ButtonDefaults)"
grep -q '^Bare `MaterialTheme`.*MainActivity.kt:' "$CTX" && ! grep -q '^Bare `MaterialTheme`.*ui/theme/' "$CTX"
check $? "snapshot §8 flags a bare MaterialTheme in a feature, never the theme file's own MaterialTheme(...) call"
printf 'data class Spacing(val md: Dp = 12.dp)\n' > "$K/ui/theme/Spacing.kt"
sed -i.bak "s|^EXEMPT=.\$|EXEMPT='color-named */probe/*|" "$S/scripts/scan-drift.sh"
DR2="$(cd "$R" && sys /bin/bash .claude/skills/android-screen-creator/scripts/scan-drift.sh 2>&1)"
printf '%s\n' "$DR2" | grep -qF "raw-dp	apps/mobile/android/app/src/main/kotlin/com/acme/app/status/StatusScreen.kt" \
  && printf '%s\n' "$DR2" | grep -qF "raw-dp	$P:22" && ! printf '%s\n' "$DR2" | grep -qF "color-named	$P"
check $? "a Spacing class in the theme folder makes on-grid dp drift with no config edit, and an EXEMPT line silences its rule for its glob"

# the checklist's extra greps run under BSD grep
VDC="$T/assets/visual-defect-checklist.md"
printf 'items(list) { x ->\nitems(list, key = { it.id }) { y ->\n.height(40.dp)\n' > "$SBX/l.kt"
( cd "$SBX" && env -i PATH=/usr/bin:/bin /bin/bash -c "$(awk '/^   ```bash$/{f=1;next} /^   ```$/{f=0} f' "$VDC" | sed 's/<files>/l.kt/g; s/^   //')" ) > "$SBX/g.out" 2>&1
grep -q '^1:items(list)' "$SBX/g.out" && grep -q '^3:.height(40.dp)' "$SBX/g.out" && ! grep -q 'key =' "$SBX/g.out"
check $? "the visual-defect checklist's greps find an unkeyed items() and a fixed height, and spare a keyed one"
rm -rf "$SBX"

echo
[ "$FAILED" -eq 0 ] && echo "machine: all pass" || echo "machine: FAILURES above"
exit "$FAILED"
