#!/usr/bin/env bash
#
# Frontend context snapshot for the screen-creator skill.
# Detects the web app root, then prints the route tree, the SHARED COMPONENT
# INVENTORY WITH IMPORT COUNTS (the reuse baseline), design tokens, hooks/stores,
# and run scripts — so screen-creator works without re-exploring the whole tree.
# Idempotent; safe to re-run.
#
# Every listing here is capped. When a cap bites, the output says so ("…and N
# more") — a silently truncated inventory reads as complete and quietly breaks
# the reuse scan that depends on it. Raise a CAP_* value below if one bites.
#
# Usage: bash .claude/skills/screen-creator/scripts/update-skill-context.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# scripts/ -> screen-creator/ -> skills/ -> .claude/ -> project root
PRINT_ONLY=false
if [ "${1:-}" = --stdout ]; then PRINT_ONLY=true; fi
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../../../.." && pwd -P)"
OUTPUT="$SCRIPT_DIR/../assets/codebase-context.md"

cd "$PROJECT_ROOT"

TMP="$(mktemp)"
trap 'rm -f "$TMP"' EXIT

# ---- caps (raise any of these if the "…and N more" notice bites) ------------
CAP_ROUTES=120; CAP_GROUPS=20; CAP_COMPONENTS=80; CAP_ROUTE_LOCAL=40
# CAP_TOKENS is deliberately generous: the token list is the reuse baseline that stops a new
# screen hardcoding a hex value, and a real design system runs well past 100 custom properties.
CAP_TOKEN_FILES=6; CAP_TOKENS=150; CAP_HOOKS=50; CAP_TESTS=30; CAP_SCRIPTS=30
# Exported symbols listed per hook/store/lib file. This is the behaviour half of the reuse
# baseline: a screen's correctness usually lives in a helper (a teardown, a guard, a formatter),
# and a scan that sees only filenames re-implements one that already exists — badly.
CAP_SYMBOLS=14
# Applied (as opposed to declared) color values — the drift baseline. Frequency-sorted, so the cap
# trims the tail of one-offs and keeps every value that cleared the shared-decision bar.
CAP_APPLIED=40

# cap <n> — print at most n lines of stdin, then say how many were withheld.
# Buffers rather than piping into `head` so a closed pipe can't SIGPIPE under -e.
cap() {
  local n="$1" all total
  all="$(cat)"
  [ -z "$all" ] && return 0
  total="$(printf '%s\n' "$all" | wc -l | tr -d ' ')"
  printf '%s\n' "$all" | sed -n "1,${n}p"
  if [ "$total" -gt "$n" ]; then
    echo "…and $((total - n)) more (cap $n — raise CAP_* in update-skill-context.sh)"
  fi
  return 0
}

# ---- 0. locate the web app -------------------------------------------------
# Single-app repo → "."; monorepo → the workspace child whose manifest has a web
# framework. Every candidate is recorded: picking one of several silently is how
# a pair gets generated against apps/admin when the user meant apps/web.
WEB_DEPS='"next"|"vite"|"@remix-run/react"|"react-scripts"|"@tanstack/react-start"|"@tanstack/start"'
WEB_ROOT="."
WEB_CANDIDATES=""
if ! grep -qsE "$WEB_DEPS" package.json; then
  for m in apps/*/package.json packages/*/package.json; do
    [ -f "$m" ] || continue
    if grep -qsE "$WEB_DEPS" "$m"; then
      WEB_CANDIDATES="$WEB_CANDIDATES $(dirname "$m")"
    fi
  done
  # shellcheck disable=SC2086
  set -- $WEB_CANDIDATES
  [ $# -gt 0 ] && WEB_ROOT="$1"
fi
# src/ layout is the Next.js default for this convention; fall back to app/ at root
SRC="$WEB_ROOT/src"
[ -d "$SRC" ] || SRC="$WEB_ROOT"

# find helper that skips the usual noise
scan() { find "$SRC" -type f "$@" \
  -not -path '*/node_modules/*' -not -path '*/.next/*' -not -path '*/.git/*' \
  -not -path '*/dist/*' -not -path '*/build/*' -not -path '*/coverage/*' \
  2>/dev/null; }

# ---- header ---------------------------------------------------------------
{
  echo "# Frontend context (auto-generated — do not edit by hand)"
  echo
  echo "> This context replaces L0 (route + component inventory), so no full-repo exploration is needed."
  echo "> Project root: \`.\`  ·  web app: \`$WEB_ROOT\`  ·  source: \`$SRC\`"
  echo
  echo "> **This file is the authority on counts.** Any number written into a skill's Appendix A —"
  echo "> inventory, capability, \"the largest file is N lines\" — was measured when that skill was"
  echo "> generated. Where it disagrees with the SCALE line below, **this file wins and that line is"
  echo "> void**: re-derive rather than trusting it, and never read a stale \"not applicable yet\" as"
  echo "> permission to skip a check."
  echo
  # shellcheck disable=SC2086
  set -- $WEB_CANDIDATES
  if [ $# -gt 1 ]; then
    echo "> ⚠️ **$# web apps found in this workspace:** $(echo $WEB_CANDIDATES | sed 's/ /, /g')."
    echo "> This snapshot describes \`$WEB_ROOT\` only. If that is the wrong one, the whole recipe is wrong —"
    echo "> confirm the target app before generating, and re-run pointed at the right root."
    echo
  fi
  echo "---"
  echo
} > "$TMP"

# ---- 1. stack detection ---------------------------------------------------
{
  echo "## 1. Stack"
  echo
  MANIFEST="$WEB_ROOT/package.json"
  NEXT_V="unknown"; REACT_V="unknown"; MANAGER="unknown"; ROUTER="unknown"; FRAMEWORK="unknown"
  if [ -f "$MANIFEST" ]; then
    NEXT_V="$(sed -n 's/.*"next"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' "$MANIFEST" | head -1)"
    REACT_V="$(sed -n 's/.*"react"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' "$MANIFEST" | head -1)"
    # order matters: the more specific meta-framework wins over the bundler under it
    grep -qs '"vite"' "$MANIFEST" && FRAMEWORK="Vite SPA"
    grep -qs '"react-scripts"' "$MANIFEST" && FRAMEWORK="Create React App"
    grep -qs '"react-router"' "$MANIFEST" && FRAMEWORK="React Router"
    grep -qsE '"@tanstack/(react-)?start"' "$MANIFEST" && FRAMEWORK="TanStack Start"
    grep -qs '"@remix-run/react"' "$MANIFEST" && FRAMEWORK="Remix"
    grep -qs '"next"' "$MANIFEST" && FRAMEWORK="Next.js"
  fi
  [ -f pnpm-lock.yaml ] && MANAGER="pnpm"
  [ -f yarn.lock ] && MANAGER="yarn"
  [ -f package-lock.json ] && MANAGER="npm"
  [ -f bun.lockb ] && MANAGER="bun"
  # No lockfile is normal on a fresh clone; the manifest still names the manager. Reporting "unknown"
  # here while Appendix A says pnpm leaves the two authorities the skill reconciles in permanent conflict.
  if [ "$MANAGER" = unknown ] && [ -f "$MANIFEST" ]; then
    MANAGER="$(sed -n 's/.*"packageManager"[^"]*"\([^@"]*\).*/\1/p' "$MANIFEST" | head -1)"
    [ -n "$MANAGER" ] && MANAGER="$MANAGER (declared, no lockfile)" || MANAGER="unknown"
  fi
  if [ "$FRAMEWORK" = "Next.js" ]; then
    [ -d "$SRC/app" ] && ROUTER="App Router"
    [ -d "$SRC/pages" ] && ROUTER="Pages Router"
    [ -d "$SRC/app" ] && [ -d "$SRC/pages" ] && ROUTER="mixed (App + Pages)"
  else
    ROUTER="n/a — no file-system router (routes are declared in code)"
  fi
  MONO="none"
  [ -f turbo.json ] && MONO="Turborepo"
  [ -f nx.json ] && MONO="Nx"
  [ -f pnpm-workspace.yaml ] && [ "$MONO" = none ] && MONO="pnpm workspaces"
  echo "| item | value |"
  echo "|------|-------|"
  echo "| framework | $FRAMEWORK |"
  echo "| next | ${NEXT_V:-unknown} |"
  echo "| react | ${REACT_V:-unknown} |"
  echo "| router | $ROUTER |"
  echo "| package manager | $MANAGER |"
  echo "| monorepo | $MONO |"
  # styling / state / form / test libs — presence only, one grep per family
  for pair in "tailwindcss:Tailwind" "@tanstack/react-query:TanStack Query" "zustand:Zustand" \
              "jotai:Jotai" "react-hook-form:React Hook Form" "zod:zod" "next-intl:next-intl" \
              "vitest:Vitest" "jest:Jest" "@testing-library/react:Testing Library" \
              "@playwright/test:Playwright" "class-variance-authority:cva" \
              "react-router-dom:React Router (in-code routes)"; do
    dep="${pair%%:*}"; label="${pair#*:}"
    grep -qs "\"$dep\"" "$MANIFEST" && echo "| $label | present |"
  done
  echo
  if [ "$FRAMEWORK" != "Next.js" ]; then
    # This wording is regenerated on every snapshot, so it is what future agents actually read —
    # keep it in step with the discovery table in the bootstrap's own SKILL.md. The three affected fields
    # fail in three different ways; saying "no evidence, go interview" overstates all three.
    echo "> ⚠️ **Not a Next.js project ($FRAMEWORK).** Routes are declared in code, so section 2 points at"
    echo "> the router setup instead of listing a tree. What that does and does not cost:"
    echo ">"
    echo "> - **Routes/shells — relocated, not lost.** The route table is a better source than a folder"
    echo ">   scan. Read it; write the conventions in its vocabulary."
    echo "> - **Runtime boundary — N/A, not uncertain.** One runtime, so there is no fork to decide."
    echo ">   \`\"use client\"\`, \`server-only\`, and RSC do nothing here. Never make this a question."
    echo "> - **Screen states — no \`loading.tsx\`/\`error.tsx\`, but the ladder usually exists inline.**"
    echo ">   Read how one screen gates pending/error/empty and record that."
    echo
  fi
} >> "$TMP"

# ---- 2. route tree --------------------------------------------------------
# SCREENS_N feeds section 9. It counts SCREENS only (page files) — never layouts, loading/error files
# or API handlers. An Appendix A expiry line keyed on "N routes" against a metric that counted layouts
# voided itself on day one; the label in section 9 says exactly what this counts, so quote it verbatim.
SCREENS_N="n/a — routes are declared in code, count them from the router setup file"
{
  echo "## 2. Routes"
  echo
  if [ "$FRAMEWORK" != "Next.js" ]; then
    # `src/pages/` is a plain folder convention in most React SPAs. Reading it as a Pages Router
    # tree lists hooks and view components as screens, which is worse than saying nothing.
    echo "_Routes are declared in code, not by file path ($FRAMEWORK). \`app/\` and \`pages/\` here are"
    echo "ordinary folders — do not read them as a route tree._"
    echo
    echo "Router setup candidates — read one of these to get the real route table:"
    echo
    ROUTER_FILES="$(scan \( -name '*.ts' -o -name '*.tsx' \) 2>/dev/null | while read -r c; do
        grep -qsE 'createBrowserRouter|createHashRouter|createRootRoute|<Routes|useRoutes|RouterProvider' \
          "$c" 2>/dev/null && echo "- \`${c#./}\`"; done || true)"
    if [ -n "$ROUTER_FILES" ]; then printf '%s\n' "$ROUTER_FILES" | cap "$CAP_ROUTES"; else echo "- (none found — ask which file declares the routes)"; fi
  elif [ -d "$SRC/app" ]; then
    SCREENS_N="$(find "$SRC/app" -type f \( -name 'page.tsx' -o -name 'page.ts' -o -name 'page.jsx' -o -name 'page.js' \) \
      2>/dev/null | grep -c . || true)"
    echo '```'
    find "$SRC/app" -type f \( -name 'page.tsx' -o -name 'page.ts' -o -name 'layout.tsx' \
      -o -name 'error.tsx' -o -name 'loading.tsx' -o -name 'not-found.tsx' -o -name 'route.ts' \) \
      2>/dev/null | sed "s|^$SRC/app||" | sort | cap "$CAP_ROUTES" || true
    echo '```'
    echo
    echo "Route groups (shells):"
    echo
    find "$SRC/app" -type d -name '(*)' 2>/dev/null | sed "s|^$SRC/app/||" | sort \
      | sed 's/^/- /' | cap "$CAP_GROUPS" || true
  elif [ -d "$SRC/pages" ]; then
    # Pages Router: three different kinds of file live under pages/ and only one
    # of them is a screen. Listing them together makes _app read like a route.
    PAGES_ALL="$(find "$SRC/pages" -type f \( -name '*.tsx' -o -name '*.ts' \) 2>/dev/null \
      | sed "s|^$SRC/pages||" | sort || true)"
    SCREENS_N="$(printf '%s\n' "$PAGES_ALL" | grep -vE '^/api/|^/_(app|document|error)\.' | grep -c . || true)"
    echo "Screens:"
    echo
    echo '```'
    printf '%s\n' "$PAGES_ALL" | grep -vE '^/api/|^/_(app|document|error)\.' | grep -v '^$' \
      | cap "$CAP_ROUTES" || true
    echo '```'
    echo
    echo "App shell (these are not screens — they wrap every page):"
    echo
    echo '```'
    printf '%s\n' "$PAGES_ALL" | grep -E '^/_(app|document|error)\.' || echo "(none)"
    echo '```'
    echo
    echo "API routes (backend handlers, not screens):"
    echo
    echo '```'
    printf '%s\n' "$PAGES_ALL" | grep -E '^/api/' | cap "$CAP_ROUTES" || echo "(none)"
    echo '```'
    echo
    echo "_This router has no route groups, no \`loading.tsx\`/\`error.tsx\` special files, and no"
    echo "server/client component split — the whole tree hydrates on the client._"
  else
    SCREENS_N="0 (no app/ or pages/ directory found)"
    echo '```'
    echo "(no app/ or pages/ directory found under $SRC — routes are probably declared in code;"
    echo " find the router setup file and read it during discovery)"
    echo '```'
  fi
  echo
} >> "$TMP"

# ---- 3. shared component inventory (the reuse baseline) -------------------
{
  echo "## 3. Shared components (reuse baseline)"
  echo
  echo "> \`uses\` counts files that **import or render** the component: a \`<Name\` JSX tag, a direct"
  echo "> path import ending \`/Name\`, or a single-line named import. Comments and same-named strings do"
  echo "> not count. Three known blind spots: a component pulled in only through a barrel"
  echo "> (\`from \"@/components/ui\"\`) across a multi-line import reads low; a multi-line named import"
  echo "> is missed; and matching is by **name**, so two same-named files at different paths"
  echo "> (\`components/Icon.tsx\` vs \`components/landing/Icon.tsx\`) each report the merged count —"
  echo "> re-measure by import path before trusting a specific component's number."
  echo "> 1 = consider route-local; ≥2 = genuinely shared."
  echo
  # A copy-in kit (shadcn and friends) lives in the shared folder because that is where it installs,
  # not because anything earned a call site. Flagging it here stops the audit proposing to demote the
  # design system on its first pass.
  VENDORED=""
  if [ -f "$WEB_ROOT/components.json" ]; then
    VENDORED="$(sed -n 's/.*"ui"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' "$WEB_ROOT/components.json" | head -1)"
    echo "> ⚠️ \`components.json\` present — this project vendors a UI kit${VENDORED:+ into \`$VENDORED\`}."
    echo "> Kit components are upstream's: exempt from the promotion/demotion threshold, not consolidation"
    echo "> candidates, and not this audit's to edit. Count them, do not judge them."
    echo
  fi
  echo "| component | path | uses |"
  echo "|-----------|------|------|"
  COMPONENT_FILES=""
  # lib/ui is a real convention (house rules that forbid a top-level components/ folder promote
  # into lib/ui/ instead) — a scan list without it reports "0 shared" right after the first promotion.
  # atomics/ is the same trap from the other direction: nextjs-bootstrap scaffolds every shared thing
  # under src/atomics/ (ui/ for the vendored kit, components/ for house) and deliberately never creates
  # src/components/, so without this entry a freshly bootstrapped repo reports "0 shared" for a tree
  # that is entirely shared components.
  bases=("$SRC/components" "$SRC/ui" "$SRC/atomics" "$SRC/lib/ui" "$SRC/lib/components")
  if [ "$WEB_ROOT" != . ]; then bases+=("packages/ui/src"); fi
  for base in "${bases[@]}"; do
    [ -d "$base" ] || continue
    FOUND="$(find "$base" -type f \( -name '*.tsx' -o -name '*.ts' \) \
      -not -name '*.test.*' -not -name '*.spec.*' -not -name 'index.ts' \
      2>/dev/null | sort || true)"
    [ -n "$FOUND" ] && COMPONENT_FILES="$COMPONENT_FILES$FOUND"$'\n'
  done
  # An empty table and a table of zeros mean opposite things — no shared folder (legitimate on a repo
  # that promotes at the second call site) versus extraction that matched nothing (the reuse baseline
  # is worthless). Emit a marker so a reader and `check.sh` can tell them apart without guessing.
  if [ -z "$(printf '%s' "$COMPONENT_FILES" | grep -v '^$' || true)" ]; then
    echo "<!-- inventory: empty -->"
    echo "| _(no shared components)_ | — | — |"
  fi
  printf '%s' "$COMPONENT_FILES" | grep -v '^$' | cap "$CAP_COMPONENTS" | while read -r f; do
    # the cap notice has to stay inside the table or it breaks the markdown
    case "$f" in "…and "*) echo "| _${f}_ | | |"; continue ;; esac
    # -E: BSD sed has no \? in BRE, so the extension would survive and the count below would be 0
    name="$(basename "$f" | sed -E 's/\.[jt]sx?$//')"
    # A kebab-case file (shadcn's `button.tsx`, `alert-dialog.tsx`) renders as <Button>/<AlertDialog>.
    # Matching the file name itself counts native <button>/<input>/<label> tags as call sites, so the
    # JSX tag and the named import use the PascalCase name; the path import keeps the file name.
    tag="$(printf '%s' "$name" | awk -F- '{for(i=1;i<=NF;i++) printf "%s%s", toupper(substr($i,1,1)), substr($i,2)}')"
    # An import/render site, not a mention. A whole-word grep counts comments and
    # strings too, and `Button`/`Card` over-count badly on a real repo — the
    # promotion threshold ("shared at ≥2 call sites") rests on this number.
    uses="$(grep -rlE --include='*.tsx' --include='*.ts' \
      --exclude='*.test.*' --exclude='*.spec.*' \
      "(<${tag}[[:space:]/>]|from[[:space:]]*[\"'][^\"']*/${name}[\"']|import[^;]*[^A-Za-z0-9_]${tag}[^A-Za-z0-9_][^;]*from)" \
      "$SRC" 2>/dev/null | grep -vx "$f" | wc -l | tr -d ' ')"
    echo "| \`$name\` | ${f#./} | $uses |"
  done || true
  echo
  # The promotion threshold ("shared at >=2 call sites") is a rule about a distribution, so state the
  # distribution. When nothing clears the bar the rule is forward-looking, not a check against
  # existing duplication — and component-checker has nothing to find yet. Say so rather than letting
  # a reader infer that the scan failed.
  TOTAL_C="$(printf '%s' "$COMPONENT_FILES" | grep -c . || true)"
  if [ "${TOTAL_C:-0}" -gt 0 ]; then
    SHARED_C="$(awk -F'|' '/^\| `/ { gsub(/ /,"",$4); if ($4+0 >= 2) n++ } END { print n+0 }' "$TMP")"
    if [ "$TOTAL_C" -gt "$CAP_COMPONENTS" ]; then
      echo "**$SHARED_C of the first $CAP_COMPONENTS** have 2+ call sites ($TOTAL_C components total)."
    else
      echo "**$SHARED_C of $TOTAL_C** shared components have 2+ call sites today."
      [ "$SHARED_C" -eq 0 ] && echo "> Nothing clears the promotion bar yet."
    fi
    echo
  fi
} >> "$TMP"

# ---- 4. route-local components -------------------------------------------
{
  echo "## 4. Route-local components"
  echo
  echo "> A role a new screen needs that already exists below in ANOTHER route is a **promote**"
  echo "> candidate (screen-creator §5.4), not a rebuild — cross-route duplication starts as a"
  echo "> route-local file the shared inventory (§3) cannot see, which is why files are listed here,"
  echo "> not just folders."
  echo
  echo "Files:"
  echo
  echo '```'
  # -path '*/app/*' (not '*app*') — in a monorepo, apps/web/src/components would otherwise match
  ROUTE_LOCAL="$(find "$SRC" -type f \( -name '*.tsx' -o -name '*.ts' \) \
    \( -path '*/app/*' -o -path '*/pages/*' \) \
    \( -path '*/_components/*' -o -path '*/components/*' \) \
    -not -name '*.test.*' -not -name '*.spec.*' 2>/dev/null | sed "s|^$SRC/||" | sort || true)"
  if [ -n "$ROUTE_LOCAL" ]; then
    printf '%s\n' "$ROUTE_LOCAL" | cap "$CAP_ROUTE_LOCAL"
  else
    echo "(none)"
  fi
  echo '```'
  echo
  # Plenty of projects colocate components as bare files beside the route entry and never create a
  # folder. Scanning only for `_components/` reports "(none)" on those and the recipe then claims the
  # project has no route-local convention when it demonstrably does.
  echo "Colocated beside a route entry (no folder):"
  echo
  echo '```'
  COLOCATED="$(find "$SRC" -type f -name '*.tsx' \( -path '*/app/*' -o -path '*/pages/*' \) \
    -not -name 'page.tsx' -not -name 'layout.tsx' -not -name 'loading.tsx' -not -name 'error.tsx' \
    -not -name 'not-found.tsx' -not -name 'template.tsx' -not -name 'default.tsx' \
    -not -name 'global-error.tsx' -not -name 'forbidden.tsx' -not -name 'unauthorized.tsx' \
    -not -name '_app.tsx' -not -name '_document.tsx' -not -name '*.test.*' -not -name '*.spec.*' \
    -not -path '*/_components/*' -not -path '*/components/*' 2>/dev/null \
    | sed "s|^$SRC/||" | sort || true)"
  if [ -n "$COLOCATED" ]; then
    printf '%s\n' "$COLOCATED" | cap "$CAP_ROUTE_LOCAL"
  else
    echo "(none)"
  fi
  echo '```'
  echo
} >> "$TMP"

# ---- 5. design tokens -----------------------------------------------------
{
  echo "## 5. Design tokens"
  echo
  # grep each candidate directly — piping into xargs with an empty list makes grep read stdin and hang
  TOKEN_FILES="$(scan \( -name '*.css' -o -name '*.scss' \) 2>/dev/null \
    | while read -r c; do grep -qs -e '@theme' -e '^[[:space:]]*--[a-z]' "$c" 2>/dev/null && echo "$c"; done \
    | sort | cap "$CAP_TOKEN_FILES" || true)"
  printf '%s\n' "$TOKEN_FILES" | grep '^…and ' || true
  TOKEN_FILES="$(printf '%s\n' "$TOKEN_FILES" | grep -v '^…and ' || true)"
  CONFIGS="$(ls "$WEB_ROOT"/tailwind.config.* "$WEB_ROOT"/components.json 2>/dev/null || true)"
  # Only files that DECLARE tokens are sources. docs/design-system/*.md documents them and used to be
  # listed here too, which read as "the docs are a token source" — they are not; Appendix A points at them.
  if [ -n "$TOKEN_FILES$CONFIGS" ]; then
    echo "Sources:"
    echo
    printf '%s\n' "$TOKEN_FILES" "$CONFIGS" | while IFS= read -r f; do
      [ -z "$f" ] || echo "- \`${f#./}\`"
    done
    echo
    echo "Custom properties defined:"
    echo
    echo '```'
    printf '%s\n' "$TOKEN_FILES" | while IFS= read -r f; do
      # Match *declarations* only: `--name:` at a line/block/statement start. A bare
      # `--[a-zA-Z0-9-]*` also matches CSS comment rules (`/* ---- Brand ---- */`) and names
      # merely mentioned in prose comments, which land in the list as `----` and `--brand-`.
      # `----` separators are common enough that this fired on the first real repo tried.
      grep -hoE '(^|[{;])[[:space:]]*--[a-zA-Z][a-zA-Z0-9-]*[[:space:]]*:' "$f" 2>/dev/null \
        | sed -E 's/^[{;]?[[:space:]]*//; s/[[:space:]]*:$//' || true
    done | sort -u | cap "$CAP_TOKENS" || true
    echo '```'
  else
    echo "_no design tokens detected — see the design-system docs named in Appendix A_"
  fi
  echo

  # Applied values: what the screens actually render, whether or not a token source exists.
  # This is the drift baseline. It runs even when tokens ARE declared, because the gap between
  # "declared" and "used" is the finding — a token file nobody references drifts silently.
  # Counted per FILE, not per occurrence: ten uses inside one component is one decision made once,
  # two files sharing a value is a shared decision, which is what a token is for.
  echo "### Applied color values (files using each, top $CAP_APPLIED)"
  echo
  echo '```'
  scan \( -name '*.tsx' -o -name '*.ts' -o -name '*.css' -o -name '*.scss' \) 2>/dev/null \
    | while read -r f; do
        # a token declaration (`--brand: #2563eb` in @theme / :root) is declared, not applied
        sed -E 's/(^|[{;])[[:space:]]*--[a-zA-Z][a-zA-Z0-9-]*[[:space:]]*:[^;}]*/\1/g' "$f" 2>/dev/null \
          | grep -oE '#[0-9a-fA-F]{3}\b|#[0-9a-fA-F]{6}\b|rgba?\([^)]*\)' \
          | tr 'A-F' 'a-f' | sed -E 's/^#(.)(.)(.)$/#\1\1\2\2\3\3/' | sort -u
      done | sort | uniq -c | sort -rn | cap "$CAP_APPLIED" || true
  echo '```'
  echo
  echo "_A value in 2+ files is a de-facto token — the same bar the pair uses to promote a component_"
  echo "_at its second call site. Values here that are absent from the token list above are drift;_"
  # A backlog may be relocated (the generated skill records its path), so look for any migration.md, not
  # only the default path, and say the neutral thing when there is none instead of naming a file that
  # was never written.
  if [ -n "$(find docs -name 'migration.md' -o -name '*DRIFT*.md' 2>/dev/null | head -1)" ]; then
    echo "_The drift backlog is where they get named (Appendix A has its path), and_"
    echo "_\`component-checker\` is what applies it._"
  else
    echo "_No drift backlog is written in this project, so \`component-checker\` scans fresh;_"
    echo "_Appendix A names where one would land if it is ever created._"
  fi
  echo
} >> "$TMP"

# ---- 6. hooks / stores / lib ----------------------------------------------
# Files AND their exported symbols. Filenames alone are not a reuse baseline: the
# component inventory above covers UI roles, but the behaviour a screen needs
# (teardown, guard, formatter, converter) lives in these exports, and that is
# exactly where an unnoticed duplicate causes a real bug rather than duplication.
{
  echo "## 6. Hooks, stores, lib — exported behaviour"
  echo
  echo "> Read this before writing ANY helper. The reuse scan covers UI roles via the component"
  echo "> inventory; this section is its behaviour half. An existing export already handles this"
  echo "> project's edge cases — a fresh one written from the request will miss them silently."
  echo "> Only value/function/class exports are listed (types are omitted)."
  echo
  echo '```'
  HOOKS=""
  # api/ and helper/ are where nextjs-bootstrap puts the API client and utils (`src/api/<domain>`,
  # `src/helper/utils.ts`); without them the behaviour half of the reuse baseline misses apiClient.
  for d in hooks store stores lib providers types i18n contexts api helper; do
    [ -d "$SRC/$d" ] || continue
    FOUND="$(find "$SRC/$d" -type f \( -name '*.ts' -o -name '*.tsx' \) \
      -not -name '*.test.*' 2>/dev/null | sed "s|^$SRC/||" | sort || true)"
    [ -n "$FOUND" ] && HOOKS="$HOOKS$FOUND"$'\n'
  done
  if [ -n "$HOOKS" ]; then
    printf '%s' "$HOOKS" | grep -v '^$' | cap "$CAP_HOOKS" | while IFS= read -r f; do
      # The cap notice is a line of prose, not a path — pass it through untouched.
      case "$f" in "…and "*) echo "$f"; continue ;; esac
      SYMS="$(grep -hoE '^export (async )?(function|const|class) [A-Za-z_$][A-Za-z0-9_$]*' \
        "$SRC/$f" 2>/dev/null | awk '{print $NF}' | sort -u \
        | awk -v n="$CAP_SYMBOLS" '{a[NR]=$0} END{for(i=1;i<=NR&&i<=n;i++) printf "%s%s",(i>1?", ":""),a[i]; if(NR>n) printf ", +%d more",NR-n}' || true)"
      if [ -n "$SYMS" ]; then echo "$f — $SYMS"; else echo "$f"; fi
    done
  else
    echo "(none)"
  fi
  echo '```'
  echo
} >> "$TMP"

# ---- 7. tests -------------------------------------------------------------
{
  echo "## 7. Tests"
  echo
  TESTS="$(scan \( -name '*.test.tsx' -o -name '*.test.ts' -o -name '*.spec.tsx' -o -name '*.spec.ts' \) \
    2>/dev/null | sed "s|^$SRC/||" | sort || true)"
  if [ -n "$TESTS" ]; then
    echo '```'
    printf '%s\n' "$TESTS" | cap "$CAP_TESTS"
    echo '```'
  else
    echo "_no component tests found_"
  fi
  echo
} >> "$TMP"

# ---- 8. config & run scripts ----------------------------------------------
{
  echo "## 8. Config & run scripts"
  echo
  if [ "$WEB_ROOT" != . ] && [ -f .env.example ]; then echo '- `.env.example`'; fi
  for f in next.config.mjs next.config.js next.config.ts vite.config.ts vite.config.js \
           remix.config.js react-router.config.ts tsconfig.json vitest.config.ts vitest.config.mts \
           playwright.config.ts eslint.config.mjs .eslintrc.json biome.json .env.example; do
    [ -f "$WEB_ROOT/$f" ] && echo "- \`$WEB_ROOT/$f\`"
  done
  echo
  echo '```'
  if [ -f "$WEB_ROOT/package.json" ]; then
    if command -v node >/dev/null 2>&1; then
      # node is always present in a JS repo; parsing beats a sed line-range, which spills into
      # the next key whenever package.json is compact rather than pretty-printed
      node -e 'const s=require(require("path").resolve(process.argv[1])).scripts||{};
               for (const k of Object.keys(s)) console.log(`"${k}": "${s[k]}"`)' \
        "$WEB_ROOT/package.json" 2>/dev/null | cap "$CAP_SCRIPTS" || true
    else
      sed -n '/"scripts"[[:space:]]*:[[:space:]]*{/,/^[[:space:]]*}/p' "$WEB_ROOT/package.json" \
        | grep -E '^[[:space:]]*"[^"]+"[[:space:]]*:' | grep -v '"scripts"' \
        | sed 's/^[[:space:]]*//; s/,$//' | cap "$CAP_SCRIPTS" || true
    fi
  fi
  echo '```'
  echo
  # Declared dependencies — the "already-installed" rung of the reuse ladder. A screen that reaches
  # for a new package without this list in front of it installs a second date library or a modal
  # kit the repo already has. Names only; versions do not change the decision.
  if [ -f "$WEB_ROOT/package.json" ] && command -v node >/dev/null 2>&1; then
    echo "### Declared dependencies (reuse before adding — SKILL.md §5.4 ladder)"
    echo
    node -e 'const p=require(require("path").resolve(process.argv[1]));
             const d=Object.keys(p.dependencies||{}).sort(), v=Object.keys(p.devDependencies||{}).sort();
             console.log("- dependencies: "+(d.join(", ")||"(none)"));
             console.log("- devDependencies: "+(v.join(", ")||"(none)"))' "$WEB_ROOT/package.json" 2>/dev/null || true
    echo
  fi
} >> "$TMP"

# ---- 9. scale (the expiry condition for every recorded measurement) --------
# A generated Appendix A records counts as of its generation date. These are the numbers a skill
# compares against to decide whether that record still holds.
{
  echo "## 9. Scale"
  echo
  BIGGEST="$(scan \( -name '*.tsx' -o -name '*.ts' \) -not -name '*.test.*' 2>/dev/null \
    | while read -r f; do echo "$(wc -l < "$f" | tr -d ' ') ${f#./}"; done | sort -rn | head -1 || true)"
  echo "| metric | value |"
  echo "|--------|-------|"
  echo "| shared components | $TOTAL_C |"
  echo "| screens (page files only — layouts, loading/error files and API handlers are not counted) | $SCREENS_N |"
  echo "| largest source file | ${BIGGEST:-unknown} |"
  echo "| source files | $(scan \( -name '*.ts' -o -name '*.tsx' \) 2>/dev/null | grep -c . || true) |"
  echo
  echo "_Compare these to the counts a skill's Appendix A recorded at generation time. If they differ,"
  echo "that appendix's measured lines — inventory, capability, \"not applicable yet\" verdicts — are"
  echo "stale and must be re-derived from this file. An Appendix A expiry line quotes a row's label"
  echo "verbatim — \"screens\" here means page files, so a line written against \"routes\" is not comparing"
  echo "the same thing._"
  echo
} >> "$TMP"

if "$PRINT_ONLY"; then
  cat "$TMP"
  exit 0
fi
mkdir -p "$(dirname "$OUTPUT")"
mv "$TMP" "$OUTPUT"
echo "✅ context written: $OUTPUT ($(wc -l < "$OUTPUT" | tr -d ' ') lines)"
