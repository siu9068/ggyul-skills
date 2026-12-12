#!/usr/bin/env bash
#
# Codebase context snapshot for the api-creator skill.
# Ecosystem-agnostic: detects the project manifest, prints structure, source stats,
# apps/libs, model-like files, run scripts, the SHARED PRIMITIVES WITH USAGE COUNTS
# (the reuse baseline), and the declared dependencies — so api-creator works without
# re-exploring the whole tree. Idempotent; safe to re-run.
#
# Usage: bash .claude/skills/api-creator/scripts/update-skill-context.sh [--stdout]

set -euo pipefail
export LC_ALL=C

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# scripts/ -> api-creator/ -> skills/ -> .claude/ -> project root
# The snapshot is committed, so it names no absolute path: a checkout path would make it differ per
# machine. Every path below is relative to PROJECT_ROOT.
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../../../.." && pwd -P)"
OUTPUT="$SCRIPT_DIR/../assets/codebase-context.md"

cd "$PROJECT_ROOT"
case "$#" in
  0) mkdir -p "$(dirname "$OUTPUT")" ;;
  1) [ "$1" = --stdout ] || exit 2 ;;
  *) exit 2 ;;
esac

# Source scope: the whole repo, or in a monorepo with an `apps/api` the api plus the shared `packages/`,
# so another app's code (mobile, web) stays out of the counts and the reuse baseline. Tailor it when the
# api lives elsewhere.
SRC_ROOTS="."; API_ROOT="."
if [ -d apps/api ]; then API_ROOT="apps/api"; SRC_ROOTS="apps/api"; if [ -d packages ]; then SRC_ROOTS="apps/api packages"; fi; fi
# A Cargo workspace keeps its manifest at the api root, not the repo root, in a monorepo.
CARGO="$API_ROOT/Cargo.toml"; [ -f "$CARGO" ] || CARGO=""
# declared version of crate $1 in $CARGO, reduced to the major (major.minor on 0.x, where the minor is the
# breaking digit): `axum = "0.8"` -> 0.8, `sea-orm = { version = "2.0.0-rc.5" }` -> 2
cargo_ver() { sed -n "s/^$1[[:space:]]*=[^0-9]*\([0-9][0-9.]*\).*/\1/p" "$CARGO" | head -1 \
  | awk -F. '{ print ($1 == "0" && $2 != "") ? $1 "." $2 : $1 }'; }

TMP="$(mktemp)"
trap 'rm -f "$TMP"' EXIT

# find helper that skips the usual noise (.claude/ holds this skill, not the project's source)
# shellcheck disable=SC2086
scan() { find $SRC_ROOTS \( -type d \( -name node_modules -o -name .git -o -name .claude \
  -o -name .codex -o -name dist -o -name build -o -name .venv -o -name venv -o -name __pycache__ \
  -o -name target -o -name vendor -o -name .mypy_cache -o -name .ruff_cache -o -name .pytest_cache \
  -o -name .tox -o -name coverage \) \) -prune -o -type f "$@" -print; }

# ---- header ---------------------------------------------------------------
{
  echo "# Codebase context (auto-generated — do not edit by hand)"
  echo
  echo "> This context replaces L0 (module inventory), so no full-repo exploration is needed."
  echo
  echo "---"
  echo
} > "$TMP"

# ---- 1. stack detection ---------------------------------------------------
LANG="unknown"; MANAGER="unknown"; FRAMEWORK="unknown"
{
  echo "## 1. Stack"
  echo
  echo "| item | value |"
  echo "|------|-------|"
  ORM=""
  # Checked first: a Rust api root beside a JS root manifest (monorepo tooling) is still a Rust api.
  if [ -n "$CARGO" ]; then
    LANG="Rust"; MANAGER="cargo"
    grep -q '^actix-web[[:space:]]*[=.]' "$CARGO" && FRAMEWORK="Actix"
    if grep -q '^axum[[:space:]]*[=.]' "$CARGO"; then AXUM_V="$(cargo_ver axum)"; FRAMEWORK="Axum${AXUM_V:+ $AXUM_V}"; fi
    if grep -q '^sea-orm[[:space:]]*[=.]' "$CARGO"; then SEA_V="$(cargo_ver sea-orm)"; ORM="SeaORM${SEA_V:+ $SEA_V}"; fi
  elif [ -f "$API_ROOT/pyproject.toml" ] || [ -f "$API_ROOT/requirements.txt" ]; then
    LANG="Python"
    [ -f "$API_ROOT/poetry.lock" ] && MANAGER="poetry"
    # lockfile absent? read the manifest tables directly (a fresh scaffold has no lock)
    if [ "$MANAGER" = unknown ] && [ -f "$API_ROOT/pyproject.toml" ]; then
      grep -q '\[tool.poetry\]' "$API_ROOT/pyproject.toml" 2>/dev/null && MANAGER="poetry"
      [ "$MANAGER" = unknown ] && grep -q '\[tool.pdm\]' "$API_ROOT/pyproject.toml" 2>/dev/null && MANAGER="pdm"
      [ "$MANAGER" = unknown ] && [ -f "$API_ROOT/uv.lock" ] && MANAGER="uv"
      [ "$MANAGER" = unknown ] && grep -q '\[tool.uv\]' "$API_ROOT/pyproject.toml" 2>/dev/null && MANAGER="uv"
      [ "$MANAGER" = unknown ] && grep -q '^\[project\]' "$API_ROOT/pyproject.toml" 2>/dev/null && MANAGER="pip (PEP 621)"
    fi
    [ "$MANAGER" = unknown ] && [ -f "$API_ROOT/requirements.txt" ] && MANAGER="pip"
    { grep -qi 'fastapi' "$API_ROOT/pyproject.toml" "$API_ROOT/requirements.txt" 2>/dev/null && FRAMEWORK="FastAPI"; } || true
    { [ "$FRAMEWORK" = unknown ] && grep -qi 'django' "$API_ROOT/pyproject.toml" "$API_ROOT/requirements.txt" 2>/dev/null && FRAMEWORK="Django"; } || true
    { [ "$FRAMEWORK" = unknown ] && grep -qi 'flask' "$API_ROOT/pyproject.toml" "$API_ROOT/requirements.txt" 2>/dev/null && FRAMEWORK="Flask"; } || true
  elif [ -f package.json ]; then
    LANG="TypeScript/JavaScript"
    [ -f pnpm-lock.yaml ] && MANAGER="pnpm"; [ -f yarn.lock ] && MANAGER="yarn"
    [ -f package-lock.json ] && MANAGER="npm"; [ -f bun.lockb ] && MANAGER="bun"
    # no lockfile? fall back to the packageManager field, else assume npm
    if [ "$MANAGER" = unknown ]; then
      if grep -q '"packageManager"' package.json 2>/dev/null; then
        MANAGER="$(sed -n 's/.*"packageManager"[^"]*"\([^@"]*\).*/\1/p' package.json | head -1)"
      else
        MANAGER="npm (assumed)"
      fi
    fi
    # Monorepo-aware: in a pnpm/yarn/npm workspace the framework deps live in a
    # workspace child (e.g. apps/api/package.json), not the root manifest — scan both.
    # || true: on a single-app repo the ls fails, and a failed command substitution
    # in an assignment is fatal under set -e
    PKG_MANIFESTS="package.json $(ls apps/*/package.json packages/*/package.json 2>/dev/null || true)"
    # framework + installed major ("NestJS 12"): the generated skill is locked to the major the
    # manifest declares, so the snapshot has to say which one that is
    if grep -qs '"@nestjs/core"' $PKG_MANIFESTS; then
      NEST_MAJOR="$(grep -h '"@nestjs/core"' $PKG_MANIFESTS | sed -n 's/.*"@nestjs\/core"[^0-9]*\([0-9]\{1,\}\).*/\1/p' | head -1)"
      FRAMEWORK="NestJS${NEST_MAJOR:+ $NEST_MAJOR}"
    fi
    grep -qs '"express"' $PKG_MANIFESTS && [ "$FRAMEWORK" = unknown ] && FRAMEWORK="Express"
    grep -qs '"fastify"' $PKG_MANIFESTS && [ "$FRAMEWORK" = unknown ] && FRAMEWORK="Fastify"
  elif [ -f go.mod ]; then
    LANG="Go"; MANAGER="go modules"
    grep -q 'gin-gonic/gin' go.mod && FRAMEWORK="Gin"
    grep -q 'labstack/echo' go.mod && FRAMEWORK="Echo"
    grep -q 'go-chi/chi' go.mod && FRAMEWORK="chi"
  elif [ -f pom.xml ] || [ -f build.gradle ] || [ -f build.gradle.kts ]; then
    LANG="Java/Kotlin"
    if [ -f pom.xml ]; then MANAGER="maven"; else MANAGER="gradle"; fi
    grep -rqi 'spring-boot' pom.xml build.gradle build.gradle.kts 2>/dev/null && FRAMEWORK="Spring Boot"
  fi
  echo "| language | $LANG |"
  echo "| framework | $FRAMEWORK |"
  [ -n "$ORM" ] && echo "| orm | $ORM |"
  echo "| package manager | $MANAGER |"
  # monorepo hint
  MONO="none"
  [ -f nx.json ] && MONO="Nx"; [ -f turbo.json ] && MONO="Turborepo"
  [ -f lerna.json ] && MONO="Lerna"; [ -f go.work ] && MONO="go workspaces"
  # pnpm/yarn/npm workspaces ship no nx/turbo/lerna — detect the workspace manifest
  [ -f pnpm-workspace.yaml ] && [ "$MONO" = none ] && MONO="pnpm workspaces"
  [ -n "$CARGO" ] && [ "$MONO" = none ] && grep -q '^\[workspace\]' "$CARGO" && MONO="Cargo workspace (${CARGO#./})"
  echo "| monorepo tool | $MONO |"
  echo
} >> "$TMP"

# ---- 2. directory tree (depth 3) -----------------------------------------
{
  echo "## 2. Directory structure (depth 3)"
  echo
  echo '```'
  # hidden dirs (.claude/ — this skill itself —, .git, .github, tool caches) are not project structure
  # shellcheck disable=SC2086
  find $SRC_ROOTS -maxdepth 3 -type d \
    -not -path '*/.*' \
    -not -path '*/node_modules*' -not -path '*/dist*' \
    -not -path '*/build*' -not -path '*/.venv*' -not -path '*/venv*' \
    -not -path '*/__pycache__*' -not -path '*/target*' -not -path '*/vendor*' \
    -not -path '*/.mypy_cache*' -not -path '*/.ruff_cache*' \
    -not -path '*/.pytest_cache*' -not -path '*/.tox*' \
    2>/dev/null | sort | sed 's|^\./||; s|[^/]*/|  |g' | head -100 || true
  # || true: under pipefail, head exiting early can SIGPIPE upstream on huge trees
  echo '```'
  echo
} >> "$TMP"

# ---- 3. source file stats -------------------------------------------------
{
  echo "## 3. Source file stats"
  echo
  echo "| extension | count |"
  echo "|-----------|-------|"
  scan | sed -n 's/.*\.\([A-Za-z0-9]\{1,5\}\)$/\1/p' | sort | uniq -c | sort -rn \
    | head -12 | awk '{printf "| .%s | %s |\n", $2, $1}' || true
  echo
} >> "$TMP"

# ---- 4. apps / libs -------------------------------------------------------
{
  echo "## 4. Apps / packages"
  echo
  for base in apps app src services cmd packages libs internal pkg modules; do
    if [ -d "$base" ]; then
      echo "### \`$base/\`"
      echo
      for d in "$base"/*/; do
        [ -d "$d" ] || continue
        bn="$(basename "$d")"
        case "$bn" in .*|__pycache__|node_modules|target|build) continue;; esac
        echo "- \`$bn\`"
      done
      echo
    fi
  done
} >> "$TMP"

# ---- 5. model / entity-like files ----------------------------------------
{
  echo "## 5. Model / entity-like files"
  echo
  MODELS="$(scan \( -name '*.entity.ts' -o -name '*.model.ts' -o -name 'models.py' \
    -o -name '*_model.py' -o -name 'schemas.py' -o -name '*.go' \) 2>/dev/null \
    | grep -Ei 'entity|model|schema' | sort || true)"
  # Java/Kotlin JPA entities are bare nouns — detect by annotation, not filename
  # shellcheck disable=SC2086
  JPA="$(find $SRC_ROOTS -type f \( -name '*.java' -o -name '*.kt' \) \
    -not -path '*/target/*' -not -path '*/build/*' -not -path '*/.git/*' \
    -exec grep -lE '@Entity|@Table\(' {} + 2>/dev/null | sort || true)"
  # SeaORM entities live in `entity.rs` or any other name — detect by the derive
  SEAORM="$(scan -name '*.rs' | tr '\n' '\0' | xargs -0 grep -l 'DeriveEntityModel' /dev/null 2>/dev/null | sort || true)"
  MODELS="$(printf '%s\n%s\n%s\n' "$MODELS" "$JPA" "$SEAORM" | grep -v '^[[:space:]]*$' | sort -u | head -40 || true)"
  if [ -n "$MODELS" ]; then
    echo '```'
    echo "$MODELS" | sed 's|^\./||'
    echo '```'
  else
    echo "_none detected_"
  fi
  echo
} >> "$TMP"

# ---- 6. config files ------------------------------------------------------
{
  echo "## 6. Config files"
  echo
  for f in tsconfig.json tsconfig.base.json tsconfig.build.json nx.json jest.config.ts jest.config.js \
           vitest.config.ts vitest.config.mts vitest.config.js \
           "$API_ROOT/pyproject.toml" setup.cfg pytest.ini go.mod pom.xml build.gradle \
           .eslintrc.json eslint.config.mjs .oxlintrc.json .env.example Makefile docker-compose.yml \
           docker-compose.local.yml Cargo.toml rust-toolchain.toml rustfmt.toml clippy.toml; do
    [ -f "$f" ] && echo "- \`$f\`"
  done
  # Config that lives inside the manifest has no filename to list, and a reader trusting the list above
  # would conclude the project has none. Name the manifest keys that actually carry configuration.
  for key in jest vitest mocha nyc eslintConfig prettier babel; do
    grep -qs "\"$key\"[[:space:]]*:" package.json 2>/dev/null && echo "- \`package.json\` → \`$key\` (config lives in the manifest)"
  done
  # workspace children (monorepo): tsconfig/jest/eslint usually live in apps/*, packages/*
  for f in $(ls apps/*/tsconfig.json apps/*/tsconfig.build.json apps/*/jest.config.ts \
               apps/*/jest.config.js apps/*/vitest.config.mts apps/*/eslint.config.mjs apps/*/.oxlintrc.json apps/*/.env.example \
               apps/*/Cargo.toml apps/*/rustfmt.toml apps/*/clippy.toml packages/*/tsconfig.json 2>/dev/null); do
    echo "- \`$f\`"
  done
  echo
} >> "$TMP"

# ---- 7. run scripts -------------------------------------------------------
{
  echo "## 7. Run scripts / commands"
  echo
  echo '```'
  if [ -f package.json ] && [ "$LANG" != Python ]; then
    # extract "scripts" entries — root first, then each workspace child (monorepo)
    for m in package.json $(ls apps/*/package.json packages/*/package.json 2>/dev/null); do
      grep -q '"scripts"' "$m" || continue
      echo "# $m"
      sed -n '/"scripts"[[:space:]]*:[[:space:]]*{/,/}/p' "$m" \
        | grep -E '".*":' | grep -v '"scripts"' | sed 's/^[[:space:]]*//; s/,$//' | head -40 || true
    done
  elif [ -f "$API_ROOT/Makefile" ]; then
    grep -E '^[a-zA-Z0-9_.-]+:' "$API_ROOT/Makefile" | sed 's/:.*//' | grep -v '^\.PHONY$' | head -40 || true
  elif [ -f "$API_ROOT/pyproject.toml" ]; then
    sed -n '/\[tool.poetry.scripts\]/,/^\[/p' "$API_ROOT/pyproject.toml" | grep '=' | head -40 || echo "# Python (no [tool.poetry.scripts]); use your runner: pytest | ruff check . | mypy ."
  elif [ -f pom.xml ]; then
    echo "# Maven lifecycle (no named scripts): mvn compile | mvn test | mvn package | mvn spring-boot:run"
  elif [ -f build.gradle ] || [ -f build.gradle.kts ]; then
    echo "# Gradle: ./gradlew build | ./gradlew test | ./gradlew bootRun"
  elif [ -z "$CARGO" ]; then
    echo "(no script runner detected — see README/CI for commands)"
  fi
  # Cargo has fixed subcommands instead of named scripts; they run from the api root
  if [ -n "$CARGO" ]; then
    if [ "$API_ROOT" != . ] && [ -f "$API_ROOT/Makefile" ]; then
      echo "# $API_ROOT/Makefile"
      grep -E '^[a-zA-Z0-9_.-]+:' "$API_ROOT/Makefile" | sed 's/:.*//' | grep -v '^\.PHONY$' | head -40 || true
    fi
    echo "# Cargo (no named scripts$([ "$API_ROOT" = . ] || echo "; run in $API_ROOT")): cargo build | cargo clippy --all-targets -- -D warnings | cargo fmt --check | cargo test"
    [ -f "$API_ROOT/migration/Cargo.toml" ] && echo "# migration crate: cargo run -p migration -- up | cargo run -p migration -- down | sea-orm-cli migrate generate <name>"
  fi
  echo '```'
  echo
} >> "$TMP"

# ---- 8. shared primitives (the reuse baseline) ----------------------------
# The behaviour half of the reuse scan: guards, pipes, interceptors, decorators, filters, base
# classes, shared exceptions, pagination wrappers, utils. A new endpoint that cannot see these
# re-implements one — usually the one that already handles the edge case the ticket forgot.
# `uses` counts files under the repo mentioning the symbol as a whole word, minus its own file.
CAP_PRIM=60; CAP_SYM=12
{
  echo "## 8. Shared primitives (reuse before writing — SKILL.md §5.4 ladder)"
  echo
  echo "> \`uses\` = files mentioning the symbol, excluding its own file. **0 uses is a candidate, not dead"
  echo "> code** — check whether it was written for exactly this job before writing a second one."
  echo
  PRIM="$(scan \( -name '*.guard.ts' -o -name '*.pipe.ts' -o -name '*.interceptor.ts' -o -name '*.decorator.ts' \
      -o -name '*.filter.ts' -o -name '*.middleware.ts' -o -name '*.exception.ts' -o -name '*.exceptions.ts' \
      -o -name 'base*.ts' -o -name '*.base.ts' -o -name '*.util.ts' -o -name '*.utils.ts' -o -name '*.helper.ts' \
      -o -name 'pagination*.ts' -o -name 'deps.py' -o -name 'dependencies.py' -o -name 'exceptions.py' \
      -o -name 'security.py' -o -name 'pagination.py' -o -name 'utils.py' -o -name 'base.py' \
      -o -name 'middleware*.go' -o -name 'errors.go' -o -name 'pagination.go' -o -name 'utils.go' \
      -o -name 'error.rs' -o -name 'errors.rs' -o -name 'pagination.rs' -o -name 'middleware.rs' \
      -o -name 'extract.rs' -o -name 'extractors.rs' -o -name 'auth.rs' -o -name 'utils.rs' -o -name 'state.rs' \) 2>/dev/null \
    | grep -vE '\.(spec|test)\.[a-z]+$|_test\.go$|/test_[^/]*\.py$' | sort || true)"
  # A `*.exception.ts` inside a feature folder is that feature's, not a shared primitive. Keep only what
  # lives in a shared location; otherwise §8 lists per-resource files and the reuse ladder points at them.
  # A Rust file directly under src/ (src/error.rs) is crate-wide by position, so it counts as shared too.
  PRIM="$(printf '%s\n' "$PRIM" | grep -E '/(common|shared|core|lib|utils?|infra|internal|pkg)/|^[^/]*$|(^|/)src/[^/]*\.rs$' || true)"
  SHARED="$(scan \( -name '*.ts' -o -name '*.py' -o -name '*.go' -o -name '*.java' -o -name '*.kt' -o -name '*.rs' \) 2>/dev/null \
    | grep -E '/(common|shared|core|lib|libs|utils|pkg)/' \
    | grep -vE '\.(spec|test)\.[a-z]+$|_test\.go$|/test_[^/]*\.py$|\.d\.ts$' | sort || true)"
  FILES="$(printf '%s\n%s\n' "$PRIM" "$SHARED" | grep -v '^[[:space:]]*$' | sort -u | head -"$CAP_PRIM" || true)"
  if [ -z "$FILES" ]; then
    echo "_none detected — no shared folder (common/shared/core/lib/utils/pkg) and no *.guard / *.pipe / base* /"
    echo "exceptions / pagination files. If this repo keeps its primitives elsewhere, add that folder to section 8"
    echo "of update-skill-context.sh; an empty list here makes the reuse ladder's second rung blind._"
  else
    echo "| file | exported symbols (uses) |"
    echo "|------|-------------------------|"
    # Send declarations first, then read each source file once for all symbol counts.
    {
      printf '%s\n' "$FILES" | while IFS= read -r f; do
        case "$f" in
          *.ts)  syms="$(grep -oE '^export (default )?(abstract )?(class|function|const|interface|type|enum) +[A-Za-z_][A-Za-z0-9_]*' "$f" 2>/dev/null | awk '{print $NF}' || true)";;
          *.py)  syms="$(grep -oE '^(class|def|async def) +[A-Za-z_][A-Za-z0-9_]*' "$f" 2>/dev/null | awk '{print $NF}' | grep -v '^_' || true)";;
          *.go)  syms="$(grep -oE '^(func|type) +(\([^)]*\) +)?[A-Z][A-Za-z0-9_]*' "$f" 2>/dev/null | awk '{print $NF}' || true)";;
          *.rs)  syms="$(grep -oE '^pub(\([a-z]+\))? +(async +)?(fn|struct|enum|trait|type|const|static) +[A-Za-z_][A-Za-z0-9_]*' "$f" 2>/dev/null | awk '{print $NF}' || true)";;
          *)     syms="$(grep -oE '^(public|protected) +(abstract +)?(class|interface|enum|record) +[A-Za-z_][A-Za-z0-9_]*' "$f" 2>/dev/null | awk '{print $NF}' || true)";;
        esac
        [ -z "$syms" ] && continue
        printf '%s\t%s\n' "$f" "$(echo "$syms" | sed -n "1,$CAP_SYM p" | tr '\n' ' ')"
      done
      scan \( -name '*.ts' -o -name '*.py' -o -name '*.go' -o -name '*.java' -o -name '*.kt' -o -name '*.rs' \)
    } | awk -F '\t' '
      NF == 2 {
        file[++n]=$1; names[n]=$2
        count=split($2, symbols, " ")
        for (i=1;i<=count;i++) wanted[symbols[i]]=1
        next
      }
      {
        path=$0
        while ((getline line < path)>0) {
          count=split(line, words, /[^a-zA-Z0-9_]+/)
          for (i=1;i<=count;i++) {
            s=words[i]
            if ((s in wanted) && last[s]!=path) { uses[s]++; last[s]=path }
          }
        }
        close(path)
      }
      END {
        for (k=1;k<=n;k++) {
          sub(/^[.]\//,"",file[k])
          printf "| `%s` | ",file[k]
          count=split(names[k], symbols, " ")
          for (i=1;i<=count;i++) {
            s=symbols[i]
            printf "%s`%s` (%d)", (i==1 ? "" : ", "),s,(uses[s] ? uses[s]-1 : 0)
          }
          print " |"
        }
      }'
  fi
  echo
} >> "$TMP"

# ---- 9. declared dependencies --------------------------------------------
# The "already-installed dependency" rung. A new endpoint that cannot see this list adds a second
# validation, date, or HTTP library the repo already carries. Names only; versions do not change
# the decision.
{
  echo "## 9. Declared dependencies (reuse before adding — SKILL.md §5.4 ladder)"
  echo
  if [ -f package.json ]; then
    # python3 first: a `node -e` here segfaulted once mid-run (node 24, after a long grep loop) and
    # printed nothing; python is on every macOS/Linux box and parses JSON without loading a runtime
    for m in package.json $(ls apps/*/package.json packages/*/package.json 2>/dev/null); do
      if command -v python3 >/dev/null 2>&1; then
        python3 - "$m" <<'PYD' 2>/dev/null || true
import json, sys
p = json.load(open(sys.argv[1]))
for k in ("dependencies", "devDependencies"):
    names = sorted((p.get(k) or {}).keys())
    print(f"- `{sys.argv[1]}` {k}: " + (", ".join(names) or "(none)"))
PYD
      elif command -v node >/dev/null 2>&1; then
        node -e 'const p=require(require("path").resolve(process.argv[1]));
                 for (const k of ["dependencies","devDependencies"]) console.log("- `"+process.argv[1]+"` "+k+": "+(Object.keys(p[k]||{}).sort().join(", ")||"(none)"))' "$m" 2>/dev/null || true
      fi
    done
  fi
  if [ -f "$API_ROOT/pyproject.toml" ]; then
    echo '```'
    awk '
      /^\[/ {poetry=($0=="[tool.poetry.dependencies]"); deps=0; next}
      /^dependencies *= *\[/ {deps=1}
      deps || (poetry && !/^python *=/) {print}
      /\]/ {deps=0}
    ' "$API_ROOT/pyproject.toml" | head -60 || true
    echo '```'
  elif [ -f "$API_ROOT/requirements.txt" ]; then
    echo '```'; grep -vE '^\s*(#|$|-)' "$API_ROOT/requirements.txt" | head -60 || true; echo '```'
  elif [ -f go.mod ]; then
    # direct requires only — `// indirect` lines are transitive and would flood the ladder's rung 4
    sed -n '/^require/,/^)/p' go.mod | grep -vE '^require|^\)|// indirect' | awk '{print "- `"$1"` "$2}' | head -60 || true
  elif [ -f pom.xml ]; then
    grep -oE '<artifactId>[^<]+' pom.xml | sed 's/<artifactId>/- `/; s/$/`/' | sort -u | head -60 || true
  elif [ -f build.gradle ] || [ -f build.gradle.kts ]; then
    grep -hE '^\s*(implementation|api|compileOnly|runtimeOnly|testImplementation)\b' build.gradle build.gradle.kts 2>/dev/null \
      | sed 's/^[[:space:]]*/- /' | head -60 || true
  elif [ -z "$CARGO" ] && [ ! -f package.json ]; then
    echo "_no manifest recognised — list the dependencies by hand in Appendix A if the ladder needs them_"
  fi
  # the api crate plus its workspace members (the migration crate); keys only, from the three tables
  # that declare them. shortcut: `[dependencies.<name>]` sub-tables are not read, add them if a repo uses one
  if [ -n "$CARGO" ]; then
    for m in "$CARGO" $(ls "$API_ROOT"/*/Cargo.toml 2>/dev/null || true); do
      awk -v f="${m#./}" '
        /^\[/ { s = $0; sub(/^\[[[:space:]]*/, "", s); sub(/[[:space:]]*\].*/, "", s); next }
        (s == "dependencies" || s == "dev-dependencies" || s == "workspace.dependencies") && /^[A-Za-z0-9_-]+[[:space:]]*[=.]/ {
          k = $0; sub(/[.=[:space:]].*/, "", k); d[s] = d[s] (d[s] == "" ? "" : ", ") k }
        END { n = split("dependencies dev-dependencies workspace.dependencies", o, " ")
              for (i = 1; i <= n; i++) if (o[i] in d) print "- `" f "` " o[i] ": " d[o[i]] }' "$m"
    done
  fi
  echo
} >> "$TMP"

if [ "$#" -eq 1 ]; then
  cat "$TMP"
elif ! cmp -s "$TMP" "$OUTPUT"; then
  mv "$TMP" "$OUTPUT"
  echo "context written: $OUTPUT"
fi
