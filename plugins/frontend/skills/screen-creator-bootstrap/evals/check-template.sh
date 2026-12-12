#!/usr/bin/env bash
#
# Machine-layer checker — grades `assets/template/` directly, with NO target repo.
#
# Why this exists separately from check.sh: check.sh reads a repo the bootstrap has already
# generated into, so verifying a change to the portable machine used to mean grabbing somebody's
# real project (the only two on a given laptop with a generated pair) and reading the fix back out
# of it. That is the wrong instrument — a real repo can pass for reasons that have nothing to do
# with the template, and it drags an unrelated codebase into a template edit.
#
# Split of duty:
#   check-template.sh   the machine: does assets/template/ say the right thing?     (no repo)
#   check.sh <target>   the recipe:  did a generated pair get it, and does it fit   (needs a repo)
#                       that project? Still the only thing that catches a STALE install.
#
# Usage:  bash evals/check-template.sh [--skip-browser]
# Exit 0 if every check passes, 1 otherwise.

set -uo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
T="$DIR/assets/template"
SK="$T/SKILL.md.tpl"
WF="$T/assets/wireframe.html"
G2="$T/assets/gate2-plan-template.md"
FAILED=0

ok()   { printf '  \033[32mPASS\033[0m  %s\n' "$1"; }
bad()  { printf '  \033[31mFAIL\033[0m  %s\n' "$1"; FAILED=1; }
note() { printf '        %s\n' "$1"; }
check(){ if [ "$1" -eq 0 ]; then ok "$2"; else bad "$2"; [ -n "${3:-}" ] && note "$3"; fi; }
# whitespace-normalised grep: a phrase that lands on a wrap boundary is still the same phrase
has()  { tr '\n' ' ' < "$2" | tr -s ' ' | grep -qiF -- "$1"; }

echo "== machine checks against $T =="

for f in "$SK" "$WF" "$G2" "$T/assets/gate1-decisions-template.md" \
         "$T/assets/final-report-template.md" "$T/assets/visual-defect-checklist.md" \
         "$T/assets/ui-defaults.md" "$T/assets/measure-alignment.js" "$T/assets/render-check.mjs" "$T/scripts/update-skill-context.sh"; do
  [ -f "$f" ]; check $? "template ships $(basename "$(dirname "$f")")/$(basename "$f")"
done

# --- the Gate 2 layout sketch -------------------------------------------------
has 'Optional sketch' "$SK" && has 'Skip the sketch when the layout is settled' "$SK"
check $? "a settled layout can skip the sketch"
has 'Layout sketch:' "$SK" && has 'STOP and wait' "$SK"
check $? "users who request a sketch can return the layout"
grep -qF 'wireframe.html' "$SK"
check $? "Gate 2 points at assets/wireframe.html"

# --- the editor itself --------------------------------------------------------
# Opened from file:// with no server: one external fetch and it is a blank page, which at Gate 2
# reads as "the sketch step does not work here" rather than as a broken asset.
! grep -qiE '(src|href)=["'"'"']?https?:|@import|fetch\(|cdn\.' "$WF"
check $? "wireframe.html makes no external request (opened from file://)"
grep -q 'wf-boxes' "$WF"
check $? "wireframe.html keeps the wf-boxes JSON slot the skill rewrites per screen"
python3 - "$WF" <<'PY'
import json, re, sys
s = open(sys.argv[1]).read()
m = re.search(r'<script id="wf-boxes" type="application/json">\n(.*?)\n</script>', s, re.S)
sys.exit(0 if m and isinstance(json.loads(m.group(1)).get("boxes"), list) else 1)
PY
check $? "the wf-boxes slot holds parseable JSON with a boxes array" \
        "the skill rewrites this block per screen; if the shipped one does not parse, neither will the rewrite"

# What the sketch is allowed to record. Pixels are the line: the spec feeds flex/grid built from the
# project's tokens, and a sketch that emits px invites absolute positioning into every new screen.
# Each string below exists in the editor only if that capability does — `height` alone would match
# the stylesheet's min-height and pass on a file with no such feature at all.
while IFS='|' read -r needle what; do
  grep -qF "$needle" "$WF"
  check $? "the editor records $what"
done <<'CAPS'
spanSm|a second breakpoint width (mobile span, out of 12)
"fill"|row height intent (auto / fill / fixed)
toggleNest|nesting — a box that holds its own rows
hiddenIn|per-screen-state presence (Gate 1 decision #6)
it.role|a semantic landmark role per box
o.content|what goes inside each box (columns, fields, labels) — the non-frontend approver's field
editContent|click-to-edit on the content slot, rather than a seventh button in the control row
function load|reading a saved spec back in, so a revision is not a redraw
function undo|undo, so one misdrop does not cost the whole sketch
CAPS

# The editor and the prose have to agree on what a sketch is allowed to say, or the agent reads one
# contract and pastes back another.
for word in breakpoint 'row height' 'nested rows' landmark 'screen states' re-editable '`content`'; do
  has "$word" "$SK"
  check $? "SKILL.md's sketch contract names '$word'" \
          "a capability the editor emits and the gate text never mentions gets dropped on paste-back"
done
has 'seed, not a label' "$SK"
check $? "SKILL.md tells the skill to seed \`note\` with real content, not restate the box name" \
        "an empty-ish seed makes the one field a non-frontend approver can fill precisely look optional"
has 'no pixels' "$SK" || has 'has no pixels' "$SK"
check $? "SKILL.md still forbids pixels in the sketch spec" \
        "the sketch feeds flex/grid from tokens; px in the spec is how absolute positioning gets in"
for f in spanSm height role hiddenIn states content; do grep -qF "\"$f\"" "$G2" || break; done
check $? "the Gate 2 plan template's example spec matches what the editor now emits" \
        "a template example that lags the editor teaches the agent to drop fields on paste-back"

# --- the visual-defect checklist ----------------------------------------------
# §6.0 used to say "check the screenshot against what you intended" and stop there. `gap: 0` shipped
# through it: two buttons flush against each other are still two buttons in the picture. The eye needs
# a list of symptoms, and the mechanical half needs a grep that runs before any render.
VDC="$T/assets/visual-defect-checklist.md"
grep -qF 'visual-defect-checklist.md' "$SK"
check $? "SKILL.md §6.0 walks the render against the checklist" \
        "an asset no gate references is dead weight nobody opens"
grep -qF 'visual-defect-checklist.md' "$T/assets/final-report-template.md"
check $? "the detailed report has a row for the visual pass" \
        "a check with no row in the report is a check nobody has to have run"
has 'narrow width' "$SK"
check $? "SKILL.md requires a second width, not one screenshot" \
        "overflow, wrap and stretch defects are invisible at the width you happened to render"
grep -qE 'violet\|purple' "$VDC"
check $? "the checklist greps Tailwind palette classes, which impeccable detect does not resolve" \
        "bg-violet-600 passes detect and every command; only this grep sees a class that bypasses the tokens"

# --- impeccable detector ------------------------------------------------------
# DESIGN.md is derived from docs/design-system by impeccable's bridge mode, and detect judges drift
# against it. A token added after the last derivation makes detect judge against the old system.
has 'impeccable detect' "$SK"
check $? "SKILL.md §6.0 runs impeccable detect once over the touched files"
has 'scripts/design-freshness.sh' "$SK"
check $? "SKILL.md §6.0 re-derives a stale DESIGN.md before detect reads it" \
        "without it, a screen that adds a token is judged against the tokens before it"
[ "$(tr '\n' ' ' < "$SK" | tr -s ' ' | grep -oF 'this change did not edit is named, not fixed, unless Gate 1 put it in scope' | wc -l | tr -d ' ')" -ge 2 ]
check $? "§6.0's visual-defect grep and impeccable detect both name, not fix, hits on lines the change did not edit" \
        "fixing a pre-existing defect in a touched file breaks Gate 1's 'What must NOT change'"
has 'default numeric scale (`py-2`, `gap-4`) is the project' "$SK"
check $? "the token rule counts the framework's default spacing scale as the project's unless it defines its own" \
        "otherwise the kit's own py-2 is drift in a project whose only spacing token is one named gap"
has "the snapshot's §5 regenerates it" "$SK"
check $? "Appendix A's token list carries its invalidation rule (the snapshot's §5 wins)" \
        "a token list with no expiry goes stale silently, like an inventory table would"
grep -qE '\(white\|black\)' "$VDC"
check $? "the checklist's palette pattern also catches text-white / bg-black"
has 'belongs to the change even in an unedited file' "$SK"
check $? "a defect the change created, or its new element sits on, is fixed even in a file it did not otherwise edit"
has 'state for this control kind' "$SK"
check $? "the interaction pass accounts for controls without a disabled state"
has 'source files of the Gate 2 file list' "$SK"
check $? "detect and the grep block run over the Gate 2 list's source files, never its docs"
has 'user path the change adds' "$SK"
check $? "a defect on a user path the change adds (a state its new control produces) belongs to the change"
has 'That convention decides which levels get a test' "$SK"
check $? "Appendix A's test convention decides which levels get a test, not §4 item 6's scenarios"
has 'it exits 2 when it reports findings' "$SK"
check $? "the detect item says exit 2 means findings, not a failure"
has 'Leave staging and commits to the caller' "$SK" && has 'SNAPSHOT_CMD}} --stdout' "$SK"
check $? "the snapshot command is read-only during planning"
has 'approved browser first' "$SK" && has 'Redact cookie values' "$SK"
check $? "project browser policy and credential redaction apply to render plans"
has 'for new or changed controls' "$SK" && has 'layout changes or visible alignment risks' "$SK"
check $? "interaction checks and measurements follow the impact of an edit"
has 'in the Gate 2 composition' "$SK"
check $? "a page rendered outside the container is recorded in the Gate 2 composition line and §6.1"
has '`.next/types` after it is deleted' "$SK"
check $? "the R2 rung says a deleted temporary route leaves .next/types behind for typecheck to trip on"

# --- alignment by measurement -------------------------------------------------
# A header date "looked higher than the logo". Measured, the date and logo were level and the whole
# left group sat 6.5px above the right icons — the eye finds the row, never the element or the amount.
# So §6.0 measures midY / left / gaps with a script and the Brief carries the numbers.
MA="$T/assets/measure-alignment.js"
grep -qF 'measure-alignment.js' "$SK"
check $? "SKILL.md §6.0 runs measure-alignment.js, not a by-eye alignment pass" \
        "a screenshot says 'something is off'; only getBoundingClientRect says which element and by how much"
grep -qF 'measure-alignment.js' "$T/assets/final-report-template.md" && \
  grep -qF 'measure-alignment.js' "$T/assets/visual-defect-checklist.md"
check $? "the report template and the checklist both point at the measurement script"
has 'midY' "$SK" && has '0.5px' "$SK"
check $? "SKILL.md states the thresholds (1px on a row, 0.5px on a column / gap)" \
        "without a number the check degrades back to 'looks aligned'"
has 'items-end' "$T/assets/visual-defect-checklist.md"
check $? "the checklist names edge-alignment with unequal padding as the usual cause"
if [ -f "$MA" ] && command -v node >/dev/null; then
  node --check "$MA" 2>/dev/null
  check $? "measure-alignment.js parses"
  grep -qF 'getBoundingClientRect' "$MA" && grep -qF 'createRange' "$MA"
  check $? "measure-alignment.js measures glyph boxes with a Range, not the inherited line box"
fi
# --- the render tool is the skill's own --------------------------------------
# The ladder used to say "screenshot it" and the measurement step named an external browse skill as
# the way to run the probe. A generated skill that depends on a tool the target machine may not have
# stops at R4 on every screen and never says why. So the harness ships with the skill: system Chrome
# the DevTools pipe, nothing to install, and a --selftest that proves it.
RC="$T/assets/render-check.mjs"
grep -qF 'render-check.mjs' "$SK" && has 'How to render' "$SK"
check $? "SKILL.md §6.0 tells the agent how to render with assets/render-check.mjs (screenshot, states, eval)" \
        "'screenshot it' with no tool named is where the ladder silently stops at R4"
for needle in '--hover' '--press' '--focus' '--disable' '--eval' '--cookie' '--scale 3'; do
  grep -qF -- "$needle" "$SK"
  check $? "§6.0 shows the harness flag $needle" "a state or width the agent is never shown a command for is one it never renders"
done
# Every state/measure run needs the same --wait-for as the first line, or the check is taken against the
# skeleton: a state forced on a control that has not rendered yet, or a probe that returns "missing".
STATE_LINES="$(grep -cE 'render-check\.mjs .*--wait-for.*--(hover|press|focus|disable|eval)|render-check\.mjs .*--(hover|press|focus|disable|eval).*--wait-for' "$SK")"
[ "${STATE_LINES:-0}" -ge 5 ]
check $? "§6.0's state and --eval lines carry --wait-for, not just the first R1 line" \
        "a hover forced on a skeleton, or a probe that returns 'missing', is a check that passed against nothing"
VDC_WAIT="$(tr '\n' ' ' < "$VDC" | tr -s ' ' | grep -oE 'render-check\.mjs [^`]*' | grep -c -- '--wait-for')"
[ "${VDC_WAIT:-0}" -ge 2 ]
check $? "the visual-defect checklist's own render commands carry --wait-for (both of them), not just a mention in prose" \
        "the checklist is the file the agent copies the command from — §6.0's rule does not travel on its own"
! grep -qE 'scale 3 .*--eval' "$SK"
check $? "the 3× re-check is a screenshot, not a re-measurement" \
        "getBoundingClientRect is CSS px — --scale 3 returns byte-identical numbers, so the re-check proves nothing"
# A rung is a measurement, and its condition usually lives outside the repo — an install, a browser, a
# stylesheet that exists only after a build. Written flat into the section labelled "source of truth",
# an R4 recorded on an uninstalled checkout outlives the install and turns half of §6.0 off: every
# interaction state "not exercised (R4)", every scope-ledger out row "unverified", on a screen that
# renders fine. So Gate 2 re-checks the condition before trusting the line — with reads, which §2.1
# allows, and never by starting the dev server, which it still forbids until Gate 3.
has 'void, not authoritative' "$SK"
check $? "Gate 2 voids a recorded rung whose condition has cleared, rather than reading it as settled" \
        "a rung frozen into Appendix A outlives the install that made it wrong, and Gate 2 has no way to notice"
has 'Reads are allowed here; starting the dev server is not, until Gate 3' "$SK"
check $? "the rung re-check is reads only — the dev-server ban survives it" \
        "resolving the staleness by letting Gate 2 start a server trades one defect for the one §2.1 exists to stop"

has 'Render plan' "$G2"
check $? "the detailed Gate 2 plan template has a render-plan slot (rung, invocation, selftest)" \
        "the detailed plan is the Brief's replacement on the largest screens — a missing slot drops the rung from the approver's view"
grep -qF 'render-check.mjs' "$T/assets/visual-defect-checklist.md" && \
  grep -qF 'render-check.mjs' "$T/assets/final-report-template.md" && \
  grep -qF 'render-check.mjs' "$T/assets/measure-alignment.js"
check $? "the checklist, the report template and the probe all point at render-check.mjs, not at an external tool"
! cat "$T"/SKILL.md.tpl "$T"/assets/*.md "$T"/assets/*.js "$T"/assets/*.mjs "$DIR"/assets/template-component-checker/SKILL.md.tpl "$DIR"/references/*.md \
    | tr '\n' ' ' | tr -s ' ' | grep -qiE 'gstack|superpowers:|playwright `page\.evaluate`'
check $? "the template names no external skill or browser library as a prerequisite (gstack, superpowers, Playwright eval)" \
        "a generated skill must carry its own render, debugging and verification procedure — the target has none of ours"
# The templates are copied verbatim, so a bootstrap-only term here ships into every install and fails
# check.sh's leak check there. Appendix A's marker comment once said "Discovery Profile" — that is this
# skill's vocabulary, and the generated pair's reader has never heard it.
! grep -nE 'Gate B[123]\b|Discovery Profile|discovery §|baseline §|house baseline|nextjs-baseline|convention-guide|house-verified' \
    "$SK" "$DIR/assets/template-component-checker/SKILL.md.tpl" "$T"/assets/*.md "$DIR"/assets/template-design-system/*.md \
    "$T"/scripts/update-skill-context.sh
check $? "the templates carry no bootstrap vocabulary or bootstrap-document citation (they ship verbatim)" \
        "a term the generated pair's reader cannot resolve, copied into every install"
has 'Root cause before any fix' "$SK" && has 'No output, no claim' "$SK"
check $? "debugging (root cause first) and completion verification (no output, no claim) are spelled out inline" \
        "a negative grep alone passes a template that says 'just fix it'"
if [ -f "$RC" ] && command -v node >/dev/null; then
  node --check "$RC" 2>/dev/null
  check $? "render-check.mjs parses"
  grep -qF 'remote-debugging-pipe' "$RC" && ! grep -qE "from '(playwright|puppeteer)" "$RC"
  check $? "render-check.mjs drives the system browser over the DevTools pipe — no browser library import, no port, no size cap"
  grep -qF 'focus-visible' "$RC" && grep -qF 'mousePressed' "$RC" && grep -qF 'captureScreenshot' "$RC" && grep -qF 'Runtime.evaluate' "$RC" && grep -qF 'Log.enable' "$RC" && grep -qF 'wait-for' "$RC"
  check $? "render-check.mjs covers what the ladder needs: screenshot, pressed state, keyboard focus, in-page eval, resource-load errors, a loaded-state wait"
fi
if [ "${1:-}" = --skip-browser ]; then
  note "SKIP  render-check.mjs --selftest (browser policy)"
elif [ -f "$RC" ] && command -v node >/dev/null; then
  ST="$(node "$RC" --selftest 2>&1)"; RCST=$?
  if [ "$RCST" -eq 0 ]; then
    ok "render-check.mjs --selftest passes on this machine ($ST)"
  elif printf '%s' "$ST" | grep -q 'no browser found'; then
    note "SKIP  render-check.mjs --selftest — no Chrome/Chromium/Edge on this machine (the harness reports this, as designed)"
  else
    bad "render-check.mjs --selftest passes on this machine"; note "$ST"
  fi
fi

if [ -f "$VDC" ]; then
  for needle in 'gap: 0' 'min-w-0' 'overflow-hidden' 'length &&' 'focus-visible'; do
    grep -qF "$needle" "$VDC"
    check $? "the checklist covers '$needle'"
  done
  # Family I — composition & density. Broken is not the only way a legal render fails: a screen that is
  # merely present but unreadable (uncontained width, a header off its column's axis, every API field on
  # screen) passes a defect-only pass exactly the way gap:0 did. These needles exist only if the family does.
  for needle in 'Composition & density' 'alignment axis per column' 'tabular-nums' 'earns its place'; do
    grep -qiF "$needle" "$VDC"
    check $? "the checklist's composition family covers '$needle'"
  done
  # The grep block is the half that runs without a render. If it does not execute, the only surviving
  # instruction is "look harder", which is what failed in the first place. Run it against a fixture
  # carrying one defect it must find and one it must not flag.
  SBX="$(mktemp -d)"
  awk '/^```bash$/{f=1;next} /^```$/{if(f)exit} f' "$VDC" \
    | sed "s|^FILES=.*|FILES=s.tsx|" > "$SBX/block.sh"
  printf '%s\n' '<div className="flex gap-0">' '{items.length && <List/>}' '<b className="flex gap-2"/>' \
    > "$SBX/s.tsx"
  OUT="$(cd "$SBX" && bash block.sh 2>&1)"; BLOCK_RC=$?
  case "$OUT" in
    *gap-0*) case "$OUT" in *"length &&"*) case "$OUT" in *gap-2*) false;; *) true;; esac;; *) false;; esac;;
    *) false;;
  esac
  check $? "the checklist's grep block runs and finds gap-0 / the numeric && leak (and nothing else)" \
          "a paste-in command that errors leaves 'look harder' as the only instruction"
  [ "$BLOCK_RC" -eq 0 ]
  check $? "the grep block exits 0 when it scanned and found hits (its failure signal is the !! line)" \
          "a non-zero status on a run with hits reads as a failed run"
  # Family J's mechanical half. Each line below carries exactly one defect the block must name and one
  # idiom it must leave alone; the pattern that regressed first was the inset-outline one — a regex
  # beginning with '-' is read by grep as an option and matches nothing, silently.
  printf '%s\n' '<button className="rounded-md active:scale-95">' \
                 '<a className="focus:ring-2 focus-visible:ring-2">' \
                 '<i className="-outline-offset-2 outline-offset-2">' \
                 '<u className="hover:border hover:border-primary">' \
                 '<s className="rounded-[7px] rounded-md">' > "$SBX/s.tsx"
  OUT="$(cd "$SBX" && bash block.sh 2>&1)"
  J_OK=0
  for must in 'active:scale-95' 'focus:ring-2' '-outline-offset-2' 'hover:border ' 'rounded-\[7px\]'; do
    printf '%s' "$OUT" | grep -qE -- "$must" || J_OK=1
  done
  # each idiom line must appear at most once among the HIT lines (as its defect's hit), never as a
  # hit of its own — count only `<n>:` lines, since a pattern's label may name the idiom it spares
  HITS="$(printf '%s' "$OUT" | grep -E '^[0-9]+:')"
  [ "$(printf '%s' "$HITS" | grep -c 'focus-visible:ring-2')" -le 1 ] || J_OK=1
  [ "$(printf '%s' "$HITS" | grep -c 'hover:border-primary')" -le 1 ] || J_OK=1
  check $J_OK "the grep block finds family J's mechanical half (press scale, focus:, inset outline, hover-only border, arbitrary radius) and spares the idioms beside them" \
          "a family with a symptom table and no working grep is 'look harder' again"
  # A grep that fails (a path that does not exist, a bad pattern) used to print nothing under
  # 2>/dev/null — indistinguishable from "no hits". An executor's first run was exactly that clean.
  OUT="$(cd "$SBX" && sed "s|^FILES=.*|FILES='s.tsx missing.tsx'|" block.sh > block2.sh && bash block2.sh 2>&1)"
  printf '%s' "$OUT" | grep -q '!! grep failed' && printf '%s' "$OUT" | grep -q 'active:scale-95'
  check $? "the grep block reports a grep failure (missing file) out loud instead of printing a clean scan" \
          "'no hits' and 'did not run' must not look alike"
  if command -v zsh >/dev/null; then
    cp "$SBX/s.tsx" "$SBX/t.tsx"
    OUT="$(cd "$SBX" && sed "s|^FILES=.*|FILES='s.tsx t.tsx'|" block.sh > block3.sh && zsh block3.sh 2>&1)"
    ! printf '%s' "$OUT" | grep -q '!! grep failed' && printf '%s' "$OUT" | grep -q 't.tsx:.*active:scale-95'
    check $? "the grep block splits a multi-file list under zsh too (Claude Code's shell on macOS)" \
            "zsh does not word-split \$FILES, so every pattern would report a grep failure"
  fi
  # With no GATE2_FILES, the fallback must list a new untracked file beside a modified tracked one,
  # or a new screen's new component drops out of a scan whose `scanned:` line still looks complete.
  GR="$SBX/gitfb"; mkdir -p "$GR/src"
  ( cd "$GR" && git init -q && printf '%s\n' '<a className="gap-2"/>' > src/old.tsx && git add . \
    && git -c user.email=x@x -c user.name=x commit -qm init && printf '%s\n' '<a className="gap-0"/>' > src/old.tsx \
    && printf '%s\n' '<b className="active:scale-95"/>' > src/new.tsx ) >/dev/null 2>&1
  awk '/^```bash$/{f=1;next} /^```$/{if(f)exit} f' "$VDC" > "$SBX/fb.sh"
  OUT="$(cd "$GR" && bash "$SBX/fb.sh" 2>&1)"
  printf '%s' "$OUT" | grep -q '^scanned:.*src/new.tsx' && printf '%s' "$OUT" | grep -q 'src/old.tsx:1'
  check $? "the grep block's git fallback scans untracked new files as well as modified tracked ones" \
          "git diff alone never lists a file that is not tracked yet, so a new component silently drops out"
  rm -rf "$SBX"
fi

# --- family J: edges, corners & interaction states ---------------------------------
# The complaint that produced this family: generated screens pass every check and still miss a
# border, or a button's corner turns square for the instant it is pressed. Nothing in A–I could see
# it — a resting-state screenshot has no pressed state in it, and no rule named the border token.
grep -qiF 'Edges, corners & interaction states' "$VDC"
check $? "the checklist carries family J (edges, corners & interaction states)" \
        "a missing border and a corner that breaks on press are what users notice first"
for needle in 'press and hold' 'same element' 'focus-visible' 'overflow-hidden'; do
  grep -qiF "$needle" "$VDC"
  check $? "family J / the run step covers '$needle'"
done
has 'Edges & interaction states' "$SK"
check $? "SKILL.md §5.4 carries the Edges & interaction states rule" \
        "without it the border token and the state recipe are taste, and taste loses to the diff"
grep -qF '{{EDGE_STATE_RULES}}' "$SK"
check $? "Appendix A has the {{EDGE_STATE_RULES}} slot" \
        "a rule with no project strings behind it cannot say which border class was forgotten"
# The recipe §5.4 tells you to paste onto every control (`outline-2`, `outline-offset-2`, `opacity-50`)
# is default-SCALE utilities, and a token rule written as "the framework's default classes are drift"
# flags the exact string the same file says to paste. The rule keeps its teeth by naming the families
# it covers; the recipe is convention, not a candidate for it.
has 'covers the value families this project tokenizes, and stops there' "$SK"
check $? "the token rule states which value families it covers" \
        "unscoped, it flags every utility from a family the project has no tokens for — and inventing one to satisfy it is designing"
has 'recipe is never drift' "$SK"
check $? "a class pasted from Appendix A's interaction-state recipe is not drift" \
        "the guide tells the reader to paste that recipe verbatim; a rule that flags it contradicts the same file"

has 'never geometry' "$SK"
check $? "the rule forbids state changes that move the control (border-on-hover, active:scale)"
has 'pressed and held' "$SK"
check $? "§6.0 requires the render to be exercised through its interaction states, not only looked at" \
        "a resting-state screenshot cannot show a pressed corner or a click-flash ring"
has 'interaction states' "$T/assets/final-report-template.md"
check $? "the detailed report's visual row names the interaction states looked at"

# --- the lazy ladder (ponytail) -----------------------------------------------------
# Reuse-first already covered 'already in this codebase'. What was missing: the platform before a new
# component, an installed dependency before a new one, no unrequested structure, and a marker for the
# shortcuts that get taken on purpose so they can be tracked instead of rediscovered as bugs.
has 'The ladder before anything new' "$SK"
check $? "SKILL.md §5.4 carries the ladder (purpose → inventory → platform → installed dep → new)"
for needle in 'showModal' 'Declared dependencies' 'No unrequested structure' 'ponytail:' 'skipped: X, add when Y'; do
  has "$needle" "$SK"
  check $? "the ladder names '$needle'"
done
has 'itself a Finding is still the reuse target' "$SK" && has 'by fixing it there, once' "$SK"
check $? "§5.4 says a defective kit component is reused by fixing it at the root, not shadowed by a local control" \
        "two eval runs hit a kit Button with inline hex + contradicting classes: one wrote a parallel control, one rewrote the kit — neither path was named"
has 'first-run side effect' "$SK" && has 'silent install' "$SK"
check $? "§6.0 names the framework's first-run side effect (tsconfig rewrite, @types install) as something the plan and Brief report" \
        "both executors flagged next dev's auto-install as a violation of 'no silent install' with nowhere to record it"
has 'Only below the inventory' "$SK"
check $? "native platform features rank below the house inventory, never above it" \
        "a native <dialog> in a repo with a house Dialog is the wrong kind of lazy"
# The snapshot must actually RUN, not merely parse. An undefined variable under `set -euo pipefail`
# aborts it mid-write, the EXIT trap removes the temp file, and the script still exits 0 — so a
# grep-only check passes while every install silently produces no codebase-context.md. (Observed.)
SBX="$(mktemp -d)"
mkdir -p "$SBX/.claude/skills/screen-creator/scripts" "$SBX/src/app/(app)/orders" "$SBX/src/components/ui" "$SBX/src/styles"
cp "$T/scripts/update-skill-context.sh" "$SBX/.claude/skills/screen-creator/scripts/"
cat > "$SBX/package.json" <<'JSON'
{ "name": "x", "packageManager": "pnpm@9.0.0", "scripts": { "lint": "next lint" },
  "dependencies": { "next": "15.0.0", "react": "19.0.0", "tailwindcss": "4" } }
JSON
printf '%s
' 'export const Button = () => null' > "$SBX/src/components/ui/Button.tsx"
printf '%s
' "import { Button } from '@/components/ui/Button';" 'export default function Page() { return Button }' > "$SBX/src/app/(app)/orders/page.tsx"
printf '%s
' '@theme { --color-brand: #2563eb; }' > "$SBX/src/styles/globals.css"
# A kebab-case kit file (shadcn's `input.tsx`) beside a screen that renders only the native <input>,
# and one that renders <Input />: the inventory must count 1, not 2. Plus the api/ and helper/ folders
# nextjs-bootstrap scaffolds, whose exports the §6 behaviour baseline must list.
mkdir -p "$SBX/src/api" "$SBX/src/helper"
printf '%s\n' 'export function Input() { return null }' > "$SBX/src/components/ui/input.tsx"
printf '%s\n' 'export function Filter() { return <input name="q" /> }' > "$SBX/src/app/(app)/orders/filter.tsx"
printf '%s\n' "import { Input } from '@/components/ui/input';" 'export function Search() { return <Input /> }' \
  > "$SBX/src/app/(app)/orders/search.tsx"
printf '%s\n' 'export const apiClient = {}' > "$SBX/src/api/api-client.ts"
printf '%s\n' 'export function formatWon() {}' > "$SBX/src/helper/format.ts"
SNAP="$SBX/.claude/skills/screen-creator/scripts/update-skill-context.sh"
touch "$SBX/vitest.config.mts"
PRINTED="$(bash "$SNAP" --stdout)" && [ ! -e "$SBX/.claude/skills/screen-creator/assets" ] &&
  [[ "$PRINTED" != *"$SBX"* && "$PRINTED" == *vitest.config.mts* ]]
check $? "read-only snapshot detects vitest.config.mts without writing local paths or files"
SNAPOUT="$(cd "$SBX" && bash .claude/skills/screen-creator/scripts/update-skill-context.sh 2>&1)"; SRC_RC=$?
SCTX="$SBX/.claude/skills/screen-creator/assets/codebase-context.md"
[ "$SRC_RC" -eq 0 ] && [ -s "$SCTX" ]
check $? "the snapshot runs clean on a minimal repo AND writes a non-empty codebase-context.md" "$SNAPOUT"
if [ -s "$SCTX" ]; then
  grep -q '^## 9\.' "$SCTX" || grep -q 'Declared dependencies' "$SCTX"
  check $? "the snapshot reaches its last section (an abort mid-write leaves the file truncated)" \
          "$(tail -3 "$SCTX" 2>/dev/null)"
  grep -qi 'pnpm' "$SCTX"
  check $? "the snapshot names the package manager from packageManager when there is no lockfile"
  ! awk '/^### Applied color values/{f=1} f&&/^```$/{c++; if(c==2) exit} f' "$SCTX" | grep -q '#2563eb'
  check $? "the snapshot's applied colors leave out token declarations (@theme --color-brand: #2563eb)" \
          "counted, every declared color reads as a use, and a value used raw in one screen clears the two-file bar"
  grep -qE '^\| `input` \| [^|]*input\.tsx \| 1 \|$' "$SCTX"
  check $? "the inventory counts a kebab-case kit file by its <Pascal> tag, not the native lowercase element" \
          "got: $(grep -E '^\| `input`' "$SCTX") — shadcn's button.tsx counted every native <button> as a call site"
  grep -qF 'api/api-client.ts — apiClient' "$SCTX" && grep -qF 'helper/format.ts — formatWon' "$SCTX"
  check $? "the snapshot's §6 lists exports under src/api/ and src/helper/ (nextjs-bootstrap's API client and utils)" \
          "without them the behaviour baseline never shows apiClient, and a screen writes a second fetch wrapper"
fi
mkdir -p "$SBX/apps/web" "$SBX/docs/design-system"
mv "$SBX/package.json" "$SBX/src" "$SBX/apps/web/"
touch "$SBX/.env.example"
for n in {1..79}; do touch "$SBX/apps/web/src/components/ui/Item$n.tsx"; done
for n in {1..6}; do echo "@theme { --example$n: blue; }" > "$SBX/apps/web/src/styles/token $n.css"; done
PRINTED="$(bash "$SNAP" --stdout)" &&
  [[ "$PRINTED" == *'| shared components | 81 |'* && "$PRINTED" == *'1 more (cap 6'* && "$PRINTED" == *'`.env.example`'* ]]
check $? "monorepo counts include omitted components, and token truncation and root env are visible"

FRESH="$DIR/../impeccable/scripts/design-freshness.sh"
(
  cd "$SBX" || exit 1
  echo tokens > docs/design-system/tokens.md
  sha=$(bash "$FRESH" --hash 'docs/design-system/*.md') || exit 1
  echo "<!-- Derived from docs/design-system/ sources: docs/design-system/*.md sha: $sha -->" > DESIGN.md
  [ -z "$(bash "$FRESH")" ] || exit 1
  echo changed >> docs/design-system/tokens.md
  [ "$(bash "$FRESH")" = stale ] || exit 1
  echo '<!-- Derived from docs/design-system/ sources: bad; touch unexpected sha: aa -->' > DESIGN.md
  [ "$(bash "$FRESH")" = stale ] && [ ! -e unexpected ]
)
check $? "freshness detects changes without executing marker contents"
rm -rf "$SBX"

grep -qF 'Declared dependencies' "$T/scripts/update-skill-context.sh"
check $? "the snapshot prints the declared dependencies (the ladder's installed-dep rung reads it)" \
        "a rung that says 'check what is installed' with nothing to read installs a second date library"
has 'ponytail:' "$T/assets/final-report-template.md"
check $? "the detailed report has a section for deferred shortcuts (ponytail: markers)"
CC="$DIR/assets/template-component-checker/SKILL.md.tpl"
for needle in 'Over-engineering' 'Deferred shortcuts' 'Edge & state drift' 'Lean already. Ship.' 'no-trigger' 'net −'; do
  has "$needle" "$CC"
  check $? "component-checker's template carries '$needle'"
done


# --- ui defaults: every value has a source ------------------------------------------
# The case: an input and its submit button rendered touching. Nothing in the diff was wrong — `gap`
# was never set, so it was 0. The defect families catch that AFTER a render; nothing told the build
# which gap, inset, target size or timing to reach for BEFORE one, so every screen re-improvised
# them. ui-defaults.md is the fallback (project value first, default second, deviation with a reason).
UD="$T/assets/ui-defaults.md"
grep -qF 'ui-defaults.md' "$SK"
check $? "SKILL.md §5.4 points at assets/ui-defaults.md" \
        "an asset no gate references is dead weight nobody opens"
has 'a value nobody chose is still a value' "$SK"
check $? "§5.4 states the rule — an unset gap is a chosen 0, and reads as one" \
        "without the why, the file reads as a style guide and gets skipped"
has 'the project first' "$SK" && has 'only where the project has nothing' "$SK"
check $? "§5.4 states the priority: project token / kit class / Appendix A recipe first, ui-defaults second" \
        "defaults that outrank the project's own scale make every new screen look foreign"
has 'reason goes in one line' "$SK"
check $? "§5.4 requires a one-line reason for leaving a project value or a default" \
        "a deviation with no line is indistinguishable from an accident and gets fixed back"
has 'ui-defaults.md' "$T/assets/final-report-template.md" && has 'defaults deviated from' "$SK"
check $? "§6.1 and the detailed report carry the deviations line" \
        "a check with no row in the report is a check nobody has to have run"
tr '\n' ' ' < "$SK" | tr -s ' ' | grep -qF 'ui-defaults.md` §18'
check $? "§6.0 walks ui-defaults.md §18 before the report" \
        "the final list exists so the build re-checks the values it picked; unreferenced it never runs"
if [ -f "$UD" ]; then
  has 'in this order' "$UD" && has "This project's code" "$UD"
  check $? "ui-defaults.md puts the project's code before its own defaults" \
          "the file is a fallback; as a first source it forks the project's tokens"
  for needle in 'space.inline-min' 'touch.min' 'space.scale' 'timing.toast' 'layer.order' 'i18n.expansion'; do
    grep -qF "$needle" "$UD"
    check $? "ui-defaults.md carries the '$needle' default"
  done
  has 'explicit `gap`' "$UD" && has 'gap-0` is a decision' "$UD"
  check $? "ui-defaults.md §1 requires an explicit gap on every flex/grid container" \
          "the input+button case: an unset gap is 0 and reads as a merged control"
  grep -qF '[fixed]' "$UD" && has 'iOS zooms' "$UD" && has '4.5:1' "$UD" && has '320px' "$UD"
  check $? "ui-defaults.md marks the accessibility / browser-behaviour floors [fixed] (contrast, 320px, iOS input zoom)" \
          "a floor that reads as a convention gets matched to broken existing code"
  has 'Leave it when' "$UD" && has 'share a border' "$UD"
  check $? "ui-defaults.md gives the deviation case for each default (the search-bar zero gap), not a ban list" \
          "a ban list is argued with; a default with its exceptions is followed"
  has 'Before calling it done' "$UD" && grep -qE '^7\. ' "$UD" && grep -qE '^15\. ' "$UD"
  check $? "ui-defaults.md ends with the §18 final list (7 always, 8–15 where applicable)"
  grep -qF 'ui-defaults.md' "$VDC"
  check $? "the visual-defect checklist points back at ui-defaults.md (symptom → the default it broke)" \
          "two files about the same values with no link between them get read as two rules"
  for needle in '44px' 'scroll-margin-top' 'spinner-delay' 'only exists on hover'; do
    grep -qF "$needle" "$VDC"
    check $? "the checklist has the render symptom for '$needle' (touch target, sticky anchor, spinner flash, hover-only action)"
  done
  grep -qF 'ui-defaults.md' "$DIR/assets/template-component-checker/SKILL.md.tpl"
  check $? "component-checker audits unchosen values against the sibling's ui-defaults.md"
  grep -qF 'ui-defaults.md' "$DIR/references/generation-guide.md"
  check $? "the generation guide's manifest lists ui-defaults.md as copy-verbatim"
fi

# --- composition rules ----------------------------------------------------------
# The defect families catch broken; nothing used to catch cluttered. The machine must carry the
# invariants (container, axis, density, hierarchy) and the recipe slot that makes them project-specific.
has 'Layout & composition' "$SK"
check $? "SKILL.md §5.4 carries the Layout & composition rules" \
        "without them the only visual bar is 'not broken', and a cluttered screen clears it"
grep -qF '{{LAYOUT_COMPOSITION_RULES}}' "$SK"
check $? "Appendix A has the {{LAYOUT_COMPOSITION_RULES}} slot" \
        "invariants with no project specifics behind them read as taste and get ignored"
has 'Composition line' "$SK"
check $? "Gate 2 requires the composition line (container + column set)" \
        "a density decision first visible at Gate 4 is one the approver never got to push back on"
for needle in 'earn' 'one axis per column' 'container'; do
  has "$needle" "$SK"
  check $? "SKILL.md's composition rules name '$needle'"
done

# --- paired conventions ---------------------------------------------------------
# The one defect class where typecheck, lint, contract tests, git diff and grep all pass at once:
# a convention registered in N places, filled in one. Absence has no string to match, so the machine
# has to carry the register, the gate check, and a measurement that can see a boundary gap of 0.
grep -qF '{{PAIRED_CONVENTIONS}}' "$SK"
check $? "Appendix A has the {{PAIRED_CONVENTIONS}} slot" \
        "without the project's own registration rows, 'fill every place' is advice with no places in it"
has 'Paired registration' "$SK"
check $? "Gate 1 edit mode asks D5 (paired registration)" \
        "an edit that touches one of three rules looks complete in the diff; only a named check catches it"
has 'paired convention' "$SK"
check $? "Gate 4 verification requires every paired convention filled on all sides" \
        "a green verify chain is this defect's normal state, so the checklist is the only gate left"
has 'paired conventions touched' "$SK"
check $? "§6.1 Brief reports the paired-convention rows touched" \
        "a half-filled row nobody named is one the next reader inherits as a bug"
has 'K. Partial registration' "$T/assets/visual-defect-checklist.md"
check $? "the visual-defect checklist has family K (partial registration)" \
        "families A-J are values that are wrong; nothing covered a value that is absent"
has "'stack'" "$T/assets/measure-alignment.js"
check $? "measure-alignment.js has the stack mode (container's own children)" \
        "series only compares siblings sharing one selector, so it never sees a header/tabs/panel boundary at 0"
has 'zeroGaps' "$T/assets/measure-alignment.js"
check $? "measure-alignment.js reports zeroGaps separately" \
        "the symptom of an unset gap is a 0 in a list of numbers nobody scans"
has '15. Paired conventions' "$DIR/references/discovery-checklist.md"
check $? "the discovery checklist has §15 (paired conventions)" \
        "the generator cannot write registration rows it was never told to look for"

# --- contrast.js (copied into docs/design-system/) ------------------------------
# Docs cite a hex beside each oklch value so every ratio stays recomputable; --hex is where that hex
# comes from, composited over its background when the color is translucent.
CJS="$DIR/assets/template-design-system/contrast.js"
node "$CJS" --selftest >/dev/null 2>&1 && [ "$(node "$CJS" --hex 'oklch(1 0 0 / 50%)' '#000000' 2>/dev/null)" = '#808080' ]
check $? "contrast.js passes its selftest and --hex prints a composited #rrggbb" \
        "without it an oklch doc has no hex to cite, and check-contrast.sh cannot pair the ratio"
bash "$DIR/evals/check-contrast.sh" --selftest >/dev/null 2>&1
check $? "check-contrast.sh grades oklch pairs and each ratio on a line against its own pair"

# --- native mobile boundary ------------------------------------------------------
# In a monorepo with web + Android + iOS apps, a generated web screen-creator whose description is
# silent about platforms competes with android-/ios-screen-creator for "add an Android screen".
grep -m1 '^description:' "$SK" | grep -q 'android-screen-creator'
check $? "screen-creator description sends native Android/iOS screens to the mobile creators"
grep -m1 '^description:' "$CC" | grep -q 'android-component-checker'
check $? "component-checker description sends native Android/iOS code to the mobile checkers"

# --- placeholders --------------------------------------------------------------
# The template SHOULD contain {{SLOTS}} — that is the recipe layer. What it must not contain is a
# slot the generation guide never tells anyone to fill.
python3 - "$SK" "$DIR/references/generation-guide.md" "$T/assets" <<'PY'
import pathlib, re, sys
skill, guide, assets = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3])
text = open(skill).read() + "".join(p.read_text() for p in assets.glob("*.md"))
guide_text = open(guide).read()
unknown = sorted({m for m in re.findall(r"\{\{[A-Z][A-Z0-9_]*\}\}", text) if m not in guide_text})
print("      undocumented slots: " + ", ".join(unknown)) if unknown else None
sys.exit(1 if unknown else 0)
PY
check $? "every {{SLOT}} in the template is named in the generation guide" \
        "an undocumented slot is one the generator has no instruction to fill, so it ships as literal {{ }}"

echo
[ "$FAILED" -eq 0 ] && echo "machine: all pass" || echo "machine: FAILURES above"
exit "$FAILED"
