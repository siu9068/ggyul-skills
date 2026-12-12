#!/usr/bin/env bash
#
# Machine-layer checker — grades `assets/template/` and `assets/template-test-checker/` directly,
# with NO target repo.
#
# Split of duty (same as the frontend bootstrap's evals):
#   check-template.sh   the machine: does the template say the right thing?            (no repo)
#   check.sh <target>   the recipe:  did a generated pair get it, and does it fit?      (needs a repo)
#
# Usage:  bash evals/check-template.sh
# Exit 0 if every check passes, 1 otherwise.

set -uo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
T="$DIR/assets/template"
SK="$T/SKILL.md.tpl"
TC="$DIR/assets/template-test-checker/SKILL.md.tpl"
G2="$T/assets/gate2-plan-template.md"
FR="$T/assets/final-report-template.md"
SS="$T/scripts/update-skill-context.sh"
FAILED=0

ok()   { printf '  \033[32mPASS\033[0m  %s\n' "$1"; }
bad()  { printf '  \033[31mFAIL\033[0m  %s\n' "$1"; FAILED=1; }
note() { printf '        %s\n' "$1"; }
check(){ if [ "$1" -eq 0 ]; then ok "$2"; else bad "$2"; [ -n "${3:-}" ] && note "$3"; fi; }
# whitespace-normalised grep: a phrase that lands on a wrap boundary is still the same phrase
has()  { tr '\n' ' ' < "$2" | tr -s ' ' | grep -qiF -- "$1"; }

echo "== machine checks against $T =="

for f in "$SK" "$TC" "$G2" "$FR" "$T/assets/gate1-decisions-template.md" "$SS"; do
  [ -f "$f" ]; check $? "template ships $(basename "$(dirname "$f")")/$(basename "$f")"
done

# --- the reuse scan's behaviour half -------------------------------------------------
# L1 used to be "1–2 similar endpoints". A guard, a pagination clamp, a shared exception are not
# endpoints, so a new feature could not see them and re-implemented them — usually minus the edge case.
has 'two halves, both required' "$SK"
check $? "§1.1's reuse scan has an endpoints half AND a behaviour half" \
        "a scan that only looks at similar endpoints cannot see the guard it should reuse"
has 'zero uses is a candidate, not dead code' "$SK"
check $? "§1.1 says a 0-use primitive is a candidate, not dead code"

# --- edit mode ---------------------------------------------------------------------
has 'does this endpoint already exist' "$SK"
check $? "Gate 1 asks whether the endpoint already exists before deciding anything" \
        "without an edit mode every request is a rebuild, and the fixes not in the plan are lost"
for needle in 'What must NOT change' 'Blast radius' 'fixed at its root, once'; do
  has "$needle" "$SK"
  check $? "edit mode carries '$needle'"
done

# --- the lazy ladder ------------------------------------------------------------------
has 'The ladder before anything new' "$SK"
check $? "§5.4 carries the ladder (purpose → house primitive → framework/DB → installed dep → new)"
for needle in 'database constraints, not application' 'the way the existing list endpoints already get them' 'Only below the house primitives' \
              'Declared dependencies' 'approved by name' 'No unrequested structure' 'below the house convention' \
              'transaction boundaries'; do
  has "$needle" "$SK"
  check $? "the ladder names '$needle'"
done
# The machine text is copied verbatim into every stack's pair, so a NestJS-only word in it reaches an axum,
# Go or FastAPI reader as an instruction (measured 2026-11-30: a generated axum api-creator told its reader
# to scan guards, pipes, interceptors and decorators, and to count rows through `findAndCount`).
# Appendix A slots are excluded: they are filled per project. `decorator` is left out (FastAPI has them).
LEAK="$(cat "$SK" "$TC" "$T"/assets/*.md | sed 's/{{[A-Z0-9_]*}}//g' | grep -noiE 'pipes?\b|interceptors?|findAndCount|TypeORM|NestJS|@Injectable|exception filter|\bDTOs?\b' | head -5 | tr '\n' ' ')"
[ -z "$LEAK" ]
check $? "the machine text names no NestJS-only concept (pipes, interceptors, findAndCount, DTO …)" "found: $LEAK"
has 'cannot fail when the logic breaks' "$SK"
check $? "§5.4 says a test that cannot fail on broken logic is deleted, not kept for coverage"
has 'named with the ladder rung it failed' "$SK"
check $? "Gate 2 requires any new dependency to be named with the rung it failed"
has 'If the request asks for more than its purpose needs' "$SK"
check $? "Gate 1 names the lazier version in one line as an option the user picks"
grep -qF '{{SHARED_PRIMITIVES_INVENTORY}}' "$SK"
check $? "Appendix A has the {{SHARED_PRIMITIVES_INVENTORY}} slot" \
        "rung 2 of the ladder has nothing to read without it"
grep -qF '{{MIGRATION_POLICY}}' "$SK" && grep -qF '{{VERIFY_SEQUENCE}}' "$SK" &&
  ! grep -qE '\{\{(MIGRATION_POLICY|VERIFY_SEQUENCE|LAYER_TDD_SEQUENCE)\}\}' "$G2"
check $? "the plan references the API skill for schema and verification policy"
has 'is an input, not a default' "$SK"
check $? "§2.3 takes a caller-passed decision (user answer, assumed (orchestrator)) as input, not an invented fact"
has 'stays exempt only while it holds no logic of its own' "$SK"
check $? "Appendix A's Test convention keeps an exempted layer with logic (a transforming DTO) under test"

# --- the snapshot -----------------------------------------------------------------------
grep -qF 'Shared primitives' "$SS" && grep -qF 'Declared dependencies' "$SS"
check $? "the snapshot script prints §8 shared primitives (with uses) and §9 declared dependencies"
bash -n "$SS"
check $? "the snapshot script parses"
# Run it against a throwaway repo shaped like the fixture: one primitive with a call site, one without.
SBX="$(mktemp -d)"
mkdir -p "$SBX/.claude/skills/api-creator/scripts" "$SBX/src/common/guards" "$SBX/src/orders"
cp "$SS" "$SBX/.claude/skills/api-creator/scripts/"
cat > "$SBX/package.json" <<'JSON'
{ "name": "x", "scripts": { "test": "jest" }, "dependencies": { "@nestjs/core": "1" }, "devDependencies": { "jest": "1" } }
JSON
printf '%s\n' 'export class AuthGuard {}' 'export function unusedHelper() {}' > "$SBX/src/common/guards/auth.guard.ts"
printf '%s\n' "import { AuthGuard } from '../common/guards/auth.guard';" 'export class OrdersController { g = AuthGuard; }' > "$SBX/src/orders/orders.controller.ts"
OUT="$(cd "$SBX" && bash .claude/skills/api-creator/scripts/update-skill-context.sh 2>&1)"; RC=$?
CTX="$SBX/.claude/skills/api-creator/assets/codebase-context.md"
[ "$RC" -eq 0 ] && [ -f "$CTX" ]
check $? "the snapshot runs clean on a minimal repo" "$OUT"
grep -qE '`AuthGuard` \(1\)' "$CTX" && grep -qE '`unusedHelper` \(0\)' "$CTX"
check $? "§8 counts a used primitive as 1 and an unused one as 0 (own file excluded)" \
        "$(grep -A4 '^## 8' "$CTX" 2>/dev/null | tail -3)"
grep -qE 'dependencies: @nestjs/core' "$CTX" && grep -qE 'devDependencies: jest' "$CTX"
check $? "§9 lists dependencies and devDependencies"
! grep -qF -e "$SBX" -e "$(cd "$SBX" && pwd -P)" "$CTX"
check $? "the snapshot names no absolute path (it is committed; a checkout path differs per machine)"
rm -rf "$SBX"
# The same script on a Rust api root (Cargo workspace + SeaORM): no package.json anywhere in the tree.
SBX="$(mktemp -d)"
mkdir -p "$SBX/.claude/skills/api-creator/scripts" "$SBX/src/domains/orders" "$SBX/migration"
cp "$SS" "$SBX/.claude/skills/api-creator/scripts/"
printf '%s\n' '[package]' 'name = "api"' '[workspace]' 'members = [".", "migration"]' '[dependencies]' \
  'axum = { version = "0.8", features = ["macros"] }' 'sea-orm = "2.0.0"' > "$SBX/Cargo.toml"
printf '%s\n' '[dependencies]' 'sea-orm-migration = "2.0.0"' > "$SBX/migration/Cargo.toml"
printf '%s\n' 'pub enum AppError {}' 'pub fn unused_helper() {}' > "$SBX/src/error.rs"
printf '%s\n' '#[derive(DeriveEntityModel)]' 'pub struct Model {}' 'use crate::error::AppError;' > "$SBX/src/domains/orders/entity.rs"
(cd "$SBX" && bash .claude/skills/api-creator/scripts/update-skill-context.sh >/dev/null 2>&1)
CTX="$SBX/.claude/skills/api-creator/assets/codebase-context.md"
grep -qF '| framework | Axum 0.8 |' "$CTX" && grep -qF '| orm | SeaORM 2 |' "$CTX" \
  && grep -qF 'src/domains/orders/entity.rs' "$CTX" && grep -qE '`AppError` \(1\)' "$CTX" \
  && grep -qE '`unused_helper` \(0\)' "$CTX" && grep -qF 'cargo run -p migration -- up' "$CTX" \
  && grep -qF '`migration/Cargo.toml` dependencies: sea-orm-migration' "$CTX"
check $? "the snapshot reads a Rust api root: Axum/SeaORM majors, entities by derive, pub symbols with uses, cargo commands, member-crate deps" \
        "$(sed -n '/^## 1/,/^## 2/p;/^## 5/,$p' "$CTX" 2>/dev/null | head -40)"
rm -rf "$SBX"

# Root JS tooling must not hide a Python/Rust backend.
SBX="$(mktemp -d)"
mkdir -p "$SBX/.claude/skills/api-creator/scripts" "$SBX/apps/api" "$SBX/apps/web"
cp "$SS" "$SBX/.claude/skills/api-creator/scripts/"
echo '{"dependencies":{"root-tool":"1"}}' > "$SBX/package.json"
echo '[project]
dependencies = ["fastapi>=0.115"]' > "$SBX/apps/api/pyproject.toml"
touch "$SBX/apps/api/uv.lock"
S="$SBX/.claude/skills/api-creator/scripts/update-skill-context.sh"
CTX="$SBX/.claude/skills/api-creator/assets/codebase-context.md"
bash "$S" --stdout > "$SBX/out" && [ ! -e "$CTX" ] &&
  grep -q 'framework | FastAPI' "$SBX/out" && grep -q 'package manager | uv' "$SBX/out" &&
  grep -q 'fastapi>=' "$SBX/out" && grep -q 'dependencies: root-tool' "$SBX/out"
check $? "FastAPI monorepo snapshot reads Python and JS manifests without writing to the skill"
bash "$S" >/dev/null
cp "$CTX" "$SBX/before"
rm "$SBX/apps/api/pyproject.toml"
printf '[dependencies]\naxum = "0.8"\n' > "$SBX/apps/api/Cargo.toml"
bash "$S" --stdout > "$SBX/out" && cmp -s "$CTX" "$SBX/before" &&
  grep -q 'framework | Axum 0.8' "$SBX/out" && grep -q 'dependencies: root-tool' "$SBX/out" &&
  grep -q 'Cargo.toml` dependencies: axum' "$SBX/out"
check $? "read-only Rust monorepo scan preserves an existing snapshot and lists Cargo and JS dependencies"
rm -rf "$SBX"

# --- migration sibling sync (generation-guide §2b) ----------------------------------------
# The marker is what lets a Refresh replace an untouched copy with a fixed plugin source, and never a copy
# the team edited. Walk every branch on a throwaway pair of files.
SY="$DIR/scripts/sync-migration-sibling.sh"
SBX="$(mktemp -d)"; S="$SBX/src.md"; D="$SBX/skills/axum-migration/SKILL.md"
printf '%s\n' '---' 'name: axum-migration' 'description: x (axum-domain-module)' '---' 'body' > "$S"
R1="$(bash "$SY" "$S" "$D")"; R2="$(bash "$SY" "$S" "$D")"
echo 'fix' >> "$S"; R3="$(bash "$SY" "$S" "$D")"; GOT_FIX="$(grep -c '^fix$' "$D")"
echo 'team edit' >> "$D"; echo 'fix 2' >> "$S"; R4="$(bash "$SY" "$S" "$D")"; KEPT="$(grep -c '^team edit$' "$D")"
sed -E 's/axum-domain-module/api-creator/' "$S" > "$D"; R5="$(bash "$SY" "$S" "$D")"; R6="$(bash "$SY" "$S" "$D")"
case "$R1|$R2|$R3|$GOT_FIX|$R4|$KEPT|$R5|$R6" in
  installed\ *\|current\|updated\ *\|1\|differs\ plugin-changed\|1\|adopted\ *\|current) RC=0 ;; *) RC=1 ;;
esac
grep -q '(api-creator)' "$D" && ! grep -q 'domain-module' "$D" || RC=1
# a repo-local install resolves the source to the copy itself: refuse, never truncate it
cp "$D" "$SBX/before"; ! bash "$SY" "$D" "$D" 2>/dev/null && cmp -s "$D" "$SBX/before" || RC=1
check $RC "sync-migration-sibling: installs, no-ops, re-copies an untouched copy, never overwrites an edited one, adopts an unmarked equal one, refuses source = destination" \
        "got: $R1 | $R2 | $R3 (fix landed: $GOT_FIX) | $R4 (edit kept: $KEPT) | $R5 | $R6"
# a marker-less copy of an earlier release (the pre-marker era) is recognised and refreshed
cp "$SY" "$SBX/"
printf 'old release\n' > "$D"
if command -v sha256sum >/dev/null; then HASH=$(sha256sum < "$D"); else HASH=$(shasum -a 256 < "$D"); fi
printf '%s axum-migration fixture\n' "${HASH%% *}" > "$SBX/released-sibling-sha256.txt"
R7="$(bash "$SBX/sync-migration-sibling.sh" "$S" "$D")"
case "$R7" in "updated released "*) RC7=0 ;; *) RC7=1 ;; esac
check $RC7 "sync-migration-sibling: recognizes an unmarked released copy without git history" "got: $R7"
rm -rf "$SBX"

# --- gate templates ------------------------------------------------------------------
! grep -qiF 'Minimum 2' "$G2"
check $? "the gate2 template no longer sets a per-layer scenario quota" \
        "a quota contradicts SKILL.md's 'never exceed the project's real bar'"
has 'this project tests' "$G2"
check $? "the gate2 template's test matrix defers to the project's test bar"
grep -qF 'New dependency' "$G2"
check $? "the gate2 decisions recap has a New dependency row"
has 'Ladder rule' "$FR"
check $? "the final report's architecture checks include the ladder rule"

# --- test-checker ---------------------------------------------------------------------
! grep -qE 'ponytail:|comment out the branch|flip the condition' "$TC" "$FR" "$SK"
check $? "the pair requires neither product mutations nor a dedicated shortcut ledger"
grep -q -- '--stdout' "$SK"
check $? "the API skill documents the read-only snapshot"

# The pair's headline promise is one source of truth for the quality rules. Two ways it breaks:
# the pointer lists what lives over there (an inventory of a file the generator is about to tailor —
# "transaction/async mocking" survived into a project whose service is synchronous), or a Rule quietly
# forks the mock strategy back ("Mock external dependencies by default" beside an Appendix A that says
# this project mocks nothing). Both are unfalsifiable by any grep once shipped, so grade them here.
QR="$(awk '/^## Quality rules/{f=1;next} /^## /{f=0} f' "$TC")"
QSEC="$(printf '%s\n' "$QR" | grep -o '"[^"]*" section' | head -1 | sed 's/" section$//; s/^"//')"
[ -n "$QSEC" ] && grep -qE "^#{2,4} .*${QSEC}" "$SK"
check $? "test-checker's pointer quotes a section heading that exists in api-creator's template" \
        "quoted: '${QSEC:-<none found>}' — a pointer to a heading nobody wrote is a dead end for the reader"
! printf '%s\n' "$QR" | grep -q '('
check $? "the quality-rules pointer names the section, never its contents" \
        "a parenthetical rule list is a claim about a file the next step tailors — delete it, don't maintain it"
! awk '/^## Rules/{f=1} /^<!-- APPENDIX-A:START/{f=0} f' "$TC" | grep -qi 'mock'
check $? "no numbered Rule in test-checker states mock policy (it lives in api-creator §5.4)" \
        "$(awk '/^## Rules/{f=1} /^<!-- APPENDIX-A:START/{f=0} f' "$TC" | grep -in 'mock' | head -2)"

# --- self-contained procedure --------------------------------------------------------
# The debugging branch and the completion check used to defer to superpowers:* skills "if available".
# The target repo has none of our plugins, so the procedure is inline or it is nothing.
! grep -rqiE 'gstack|superpowers:' "$T" "$DIR/assets/template-test-checker" "$DIR/references"
check $? "the template names no external skill as a prerequisite (superpowers, gstack)" \
        "inline the procedure — a skill the target machine lacks is an instruction that silently never runs"
has 'Root cause before any fix' "$SK" && has 'No output, no claim' "$SK" && has 'No output, no claim' "$TC"
check $? "debugging (root cause first) and completion verification (no output, no claim) are spelled out inline"

# --- framework major ---------------------------------------------------------------------
# {{FRAMEWORK}} carries the installed major (one slot, no {{FRAMEWORK_VERSION}}); the pair must follow
# that major's idioms and no other, and the guide must say so or the generator fills it version-blind.
grep -qF '{{FRAMEWORK}}' "$SK" && grep -qF '{{FRAMEWORK}}' "$TC"
check $? "both templates render {{FRAMEWORK}} (framework + installed major)"
grep -qF '### Framework version + version-locked idioms' "$SK" && has 'never suggest an API from a newer major' "$SK"
check $? "Appendix A opens with the version-locked idioms entry and its installed-major rule"
has 'installed major' "$TC"
check $? "test-checker points at the installed-major rule rather than restating it"
has 'framework + installed major' "$DIR/references/generation-guide.md" && has 'installed major governs' "$DIR/references/generation-guide.md"
check $? "the generation guide fills {{FRAMEWORK}} as framework + major and states that the installed major governs"

# --- placeholders --------------------------------------------------------------------
# The template SHOULD contain {{SLOTS}}. What it must not contain is a slot the generation guide
# never tells anyone to fill.
python3 - "$SK" "$TC" "$DIR/references/generation-guide.md" "$T/assets" <<'PY'
import pathlib, re, sys
skill, tc, guide, assets = sys.argv[1], sys.argv[2], sys.argv[3], pathlib.Path(sys.argv[4])
text = open(skill).read() + open(tc).read() + "".join(p.read_text() for p in assets.glob("*.md"))
guide_text = open(guide).read()
unknown = sorted({m for m in re.findall(r"\{\{[A-Z0-9_]+\}\}", text) if m not in guide_text})
print("      undocumented slots: " + ", ".join(unknown)) if unknown else None
sys.exit(1 if unknown else 0)
PY
check $? "every {{SLOT}} in the templates is named in the generation guide" \
        "an undocumented slot is one the generator has no instruction to fill, so it ships as literal {{ }}"

echo
[ "$FAILED" -eq 0 ] && echo "machine: all pass" || echo "machine: FAILURES above"
exit "$FAILED"
