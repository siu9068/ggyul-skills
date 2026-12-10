# Phase 3 · Build config (§15.1, §15.2, §2.8, §15.4)

All paths relative to `WEB_ROOT`.

## `tsconfig.json`

`create-next-app` generates most of this. Patch rather than replace — it keeps
whatever the current Next version considers required.

```jsonc
{
  // monorepo with a root tsconfig.base.json: "extends": "../../tsconfig.base.json"
  "compilerOptions": {
    "strict": true,
    "module": "esnext",
    "moduleResolution": "bundler",
    "jsx": "react-jsx",       // Next 16 rewrites this on every build — don't set "preserve"
    "lib": ["DOM", "DOM.Iterable", "ES2022"],
    "noEmit": true,
    "allowJs": true,
    "incremental": true,
    "isolatedModules": true,
    "esModuleInterop": true,
    "skipLibCheck": true,
    "resolveJsonModule": true,
    "plugins": [{ "name": "next" }],
    "paths": { "@/*": ["./src/*"] }
  },
  "include": [
    "src/types/svg.d.ts",      // ← must precede next-env.d.ts
    "next-env.d.ts",
    "src/**/*",
    ".next/types/**/*.ts"
  ],
  "exclude": ["node_modules"]
}
```

`jsx` is not a free choice here: Next 16 normalizes it to `react-jsx` in
`writeConfigurationDefaults` on every build, so writing `"preserve"` just means
the file changes under you and the diff churns. Take the generated value.

The `include` order is the part people get wrong. Next's own `next-env.d.ts`
declares `*.svg` as `any` (it assumes a URL string). Our declaration has to be
seen first or every `<ChevronRight />` is an implicit-any lint error. Same
reason `next-env.d.ts` is never hand-edited: Next rewrites it on each build.

`@/*` is the only alias. Deep relative imports (`../../../api/api-client`) are
what it exists to prevent, so don't add a second alias family.

## `src/types/svg.d.ts`

```ts
import type { FC, SVGProps } from "react";

declare module "*.svg" {
  /** SVGR default export — <Icon className="…" /> */
  const ReactComponent: FC<SVGProps<SVGSVGElement>>;
  export default ReactComponent;
}

declare module "*.svg?url" {
  const src: string;
  export default src;
}
```

React 19 does not ship `.svg` module types, and SVGR is a build-time transform,
so this ambient declaration is a type contract — not a lint workaround. It stays
even after React upgrades.

## `next.config.ts`

```ts
import { resolve } from "node:path";
import type { NextConfig } from "next";

// Monorepo only: Next reads .env* from WEB_ROOT and never looks at a parent, so the
// repo-root .env (api-layer.md) has to be pulled in by hand. process.loadEnvFile is
// built into Node (20.12+) — no dotenv dependency. It throws when the file is absent, which
// is the normal case in CI and in a prod build that gets real env vars instead.
// Already-set variables win over the file, so compose's `environment:` still overrides.
try {
  process.loadEnvFile(resolve(__dirname, "../../.env"));
} catch {
  // no root .env — running on injected environment variables
}

const nextConfig: NextConfig = {
  reactStrictMode: true,
  output: "standalone",   // required by the Docker prod stage (infra.md) — emits .next/standalone
  // typedRoutes: true,   // top-level in Next 16 (not experimental) — enable when routes stabilize
  turbopack: {
    rules: {
      // Tailwind v4 — create-next-app 16.4 wires it through this loader, with no postcss.config
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
      "*.svg": {
        loaders: [{ loader: "@svgr/webpack", options: { icon: true } }],
        as: "*.js",
      },
    },
  },
};

export default nextConfig;
```

This has to be `next.config.ts` and not, say, an import in `layout.tsx`: it is the
only module Next evaluates before it inlines `NEXT_PUBLIC_*` into the client bundle.
Load the file any later and the build has already baked in the `??` fallbacks.

Standalone mode drops the whole `loadEnvFile` block — `WEB_ROOT` *is* the repo root, so
Next finds `.env` on its own.

Keep the `*.css` rule when replacing the generated file. Without it nothing compiles
Tailwind: `next build` fails with `Can't resolve 'tw-animate-css'` and a run of
`Parsing CSS source code failed` warnings (measured 2026-11-30, Next 16.4.6).

Turbopack is the default builder in Next 16, and it **ignores** a legacy
`webpack()` SVGR block — worse, leaving `webpack()` in place can fail the
default build. If some tool genuinely needs webpack, opt out explicitly with
`next build --webpack` rather than keeping both configs.

## ESLint + Prettier

`create-next-app` writes `eslint.config.mjs` (flat config, `eslint-config-next`
with core-web-vitals). Append Prettier's off-switch so the two don't fight:

```js
// eslint.config.mjs — after the next config entries
import prettier from "eslint-config-prettier";
export default [/* …generated entries… */, prettier];
```

```jsonc
// .prettierrc
{ "semi": true, "singleQuote": false, "trailingComma": "all", "printWidth": 100 }
```

```gitignore
# .prettierignore — the shadcn kit stays exactly as `shadcn add` writes it (no semicolons);
# formatting it would make every re-add a whole-file diff
src/atomics/ui/
```

`next lint` was removed in Next 16 — call the `eslint` CLI directly everywhere
(scripts, CI, docs).

## `package.json` scripts

```jsonc
{
  "scripts": {
    "dev": "next dev -p $(node --env-file-if-exists=../../.env -p 'process.env.WEB_PORT || 3000')",
    "build": "next build",
    "start": "next start -p $(node --env-file-if-exists=../../.env -p 'process.env.WEB_PORT || 3000')",
    "lint": "eslint .",
    "format": "prettier --write .",
    "typecheck": "next typegen && tsc --noEmit",
    "test": "vitest run --passWithNoTests",
    "test:watch": "vitest"
  }
}
```

`dev` and `start` take their port from `WEB_PORT` in the root `.env` (api-layer.md),
because the API's `CORS_ORIGINS` names that origin and a dev server on any other port
fails every API call. The CLI picks its port from `-p` or a bare `PORT` before it loads
`next.config.ts`, so the `loadEnvFile` there is too late for this: a plain `next dev`
binds 3000 with `WEB_PORT=3088` in the file. The inline `node` call reads the file
itself and prints `WEB_PORT`, or 3000 when neither the file nor the shell sets it. A
`WEB_PORT` already in the environment (compose's `env_file`, a one-off
`WEB_PORT=3077 pnpm dev`) wins over the file, and `-p` also beats a stray `PORT`.
Standalone mode reads `.env` instead of `../../.env`. Measured 2026-11-30 on Next 16.4.6:
host `pnpm --filter web dev` on 3088 from the file, 3000 with no `.env`, 3077 from the
shell; `next start` on 3088; the compose dev container on 3088. `--env-file-if-exists`
ran on Node 20.20, 22.23, 24.15 and 26.14 and prints its "not found" notice to stderr, so the
substitution stays a bare number. No dotenv dependency, and no `PORT` in the shared file.

`next typegen` in front of `tsc` is not decoration: Next 16 generates route types
(`LayoutProps`, `PageProps`, …) into `.next/types`, and `.next` is gitignored. A
plain `tsc --noEmit` therefore passes on your machine — where a build already
ran — and fails on a fresh clone or in CI. Generating first makes the two agree.

## Gate

In monorepo mode, `next.config.ts` loads the repo-root `.env` — verify by changing
`NEXT_PUBLIC_API_BASE_URL` there and confirming a rebuilt page calls the new host, not
the `??` fallback. This fails silently, so file-presence is not a check. The same run
must print `Local: http://localhost:<WEB_PORT>`, not 3000.

`pnpm --filter web typecheck` exits 0. Unlike a backend scaffold there
is already real code here (`create-next-app --empty` emits a valid layout and
page), so this gate is meaningful now rather than deferred to the end.

If it fails on `Cannot find module '*.svg'`, the `include` order is wrong. If it
fails on missing `LayoutProps`/`PageProps`, `next typegen` didn't run.
