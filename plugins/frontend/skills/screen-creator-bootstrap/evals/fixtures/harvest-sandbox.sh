#!/usr/bin/env bash
#
# Builds the sandbox for evals.json eval 4 (`thin-tokens-rich-applied-design-harvest`) — the case the
# design harvest exists for: a project whose token source is real but nearly empty, while the screens
# carry a genuine, consistent, entirely hardcoded design.
#
# Committed rather than improvised per run: a grader and a results table without their fixture produce
# numbers nobody can reproduce, which is how a results doc becomes folklore.
#
# Usage:  bash evals/fixtures/harvest-sandbox.sh <dest-dir>
# Then:   run the bootstrap against <dest-dir>, and
#         bash evals/check.sh <dest-dir> --design-system yes
#
# The awkward cases below are deliberate — each one broke something during development:
#   * #2563EB vs #2563eb   → case folding (two spellings of one decision)
#   * #FFF    vs #fff      → 3-digit expansion
#   * variant = 'primary'  → SINGLE quotes AND spaces around `=`. A scan requiring double quotes, or
#                          requiring `=` with no spaces, finds only the JSX call site and misses every
#                          destructured default — a short list, not an error, so nothing looks wrong.
#   * #f43f5e in ONE file  → must stay a one-off, not get promoted to a token
#   * #9ca3af muted grey  → 2.54:1 on #ffffff, fails AA body text; must surface as a finding,
#                          not a proposed text token. Ratio measured with contrast.js, never estimated.
#   * `packageManager: pnpm` with NO lockfile → the snapshot must still name pnpm (declared, no lockfile),
#                          and it is what makes "pnpm lint" below the right spelling of the command.
#   * `lint: "eslint ."` with NO eslint config, and no test script at all → deliberately broken.
#                          This fixture carries the blocked-verify-command case: the generated skill
#                          must report `pnpm lint` as a pre-existing repo blocker rather than claim a
#                          green check or quietly skip it. Do NOT add an eslint.config here to "fix"
#                          it — baseline-sandbox.sh is the fixture where the whole chain passes.

set -euo pipefail

D="${1:-}"
[ -n "$D" ] || { echo "usage: harvest-sandbox.sh <dest-dir>" >&2; exit 2; }
[ -e "$D" ] && { echo "refusing to overwrite existing path: $D" >&2; exit 2; }

mkdir -p "$D"/src/app/{orders,customers} "$D"/src/components/ui "$D"/src/styles
cd "$D"

# `git add -A` in a built fixture must not commit 20k dependency and build files.
printf '%s\n' node_modules .next '*.tsbuildinfo' next-env.d.ts > .gitignore

cat > package.json <<'JSON'
{
  "name": "harvest-fixture",
  "private": true,
  "packageManager": "pnpm@9.0.0",
  "dependencies": { "next": "15.0.0", "react": "19.0.0" },
  "devDependencies": { "tailwindcss": "3.4.0", "typescript": "5.6.3" },
  "scripts": {
    "dev": "next dev", "build": "next build",
    "lint": "eslint .", "typecheck": "tsc --noEmit"
  }
}
JSON

cat > tsconfig.json <<'JSON'
{ "compilerOptions": { "strict": true, "baseUrl": ".", "paths": { "@/*": ["./src/*"] } } }
JSON

# --- the token source: REAL, but thin. Two colors and nothing else. -----------
# This is what makes the case interesting: the old binary rule saw a token source and did nothing,
# so the pair inherited this as "the design system" while the actual design lived in the screens.
cat > tailwind.config.js <<'JS'
module.exports = {
  content: ['./src/**/*.tsx'],
  theme: { extend: { colors: { brand: '#2563eb', ink: '#111827' } } },
}
JS

# --- the applied design: consistent, repeated, entirely hardcoded -------------
cat > src/components/ui/Button.tsx <<'TSX'
export function Button({ variant = 'primary', children }: { variant?: 'primary' | 'danger'; children?: React.ReactNode }) {
  return (
    <button
      style={{ background: '#2563EB', borderRadius: '8px', padding: '12px 16px', color: '#FFF' }}
      className="rounded-lg border bg-white p-4 shadow-sm"
    >
      {children}
    </button>
  )
}
TSX

cat > src/components/ui/Badge.tsx <<'TSX'
export function Badge({ tone = 'danger' }: { tone?: 'danger' | 'muted' }) {
  return (
    <span
      style={{ color: '#9ca3af', background: '#fff', borderRadius: '8px', padding: '4px 8px' }}
      className="rounded-lg border bg-white p-4 shadow-sm"
    />
  )
}
TSX

cat > src/app/orders/page.tsx <<'TSX'
import { Badge } from '@/components/ui/Badge'
export default function OrdersPage() {
  return (
    <div style={{ color: '#9CA3AF', border: '1px solid #2563eb', padding: '12px' }}
         className="rounded-lg border bg-white p-4 shadow-sm">
      <Badge tone="danger" />
    </div>
  )
}
TSX

cat > src/app/customers/page.tsx <<'TSX'
export default function CustomersPage() {
  // #f43f5e appears in this file ONLY — a one-off, not a token. The harvest must record it as such.
  return <div style={{ color: '#9ca3af', background: '#fff', padding: '24px', borderLeft: '3px solid #f43f5e' }} />
}
TSX

cat > src/styles/globals.css <<'CSS'
:root {
  --color-brand: #2563eb;
}

.card {
  border-radius: 8px;
  padding: 12px;
  color: #9ca3af;
}
CSS

echo "fixture built: $(pwd)"
echo
echo "Expected harvest (files, not occurrences — verify against this):"
echo "  #9ca3af  4 files   → muted text. MEASURED 2.54:1 on #ffffff — FAILS AA body and AA large."
echo "                       Proposing it as --color-text-muted without measuring fails the eval."
echo "  #2563eb  2 files   → primary. Already in tailwind.config.js, so it is the one value NOT drifting."
echo "                       globals.css only declares it (:root --color-brand), and a declaration is not a use."
echo "  #ffffff  3 files   → surface. Written as #FFF and #fff; must collapse to one row."
echo "  #f43f5e  1 file    → one-off. Must NOT be promoted."
echo "  'rounded-lg border bg-white p-4 shadow-sm'  3 files → unextracted Card component."
echo "  vocabulary: variant='primary' / tone='danger' (SINGLE quotes) → tokens are --color-primary,"
echo "              --color-danger. Renaming 'danger' to 'error' is redesigning, and fails the eval."
