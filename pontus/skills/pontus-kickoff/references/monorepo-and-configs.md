# Ultimate Bun Monorepo & Core Config Templates (`@pontusab`)

## 1. Monorepo Directory Structure
```text
repo/
|-- apps/                        # Independently deployable applications
|   |-- web/
|   |   |-- src/
|   |   |-- package.json
|   |   |-- tsconfig.json
|   |   |-- turbo.json           # Optional app-specific outputs and env
|   |   `-- .env.example
|   `-- api/
|       |-- src/
|       |-- test/
|       |-- package.json
|       |-- tsconfig.json
|       `-- .env.example
|-- packages/                    # Shared code with explicit public exports
|   |-- core/
|   |   |-- src/
|   |   |   `-- index.ts
|   |   |-- package.json
|   |   `-- tsconfig.json
|   `-- ui/
|       |-- src/
|       |-- package.json
|       `-- tsconfig.json
|-- .github/
|   `-- workflows/
|       `-- ci.yml
|-- .gitignore
|-- .oxlintrc.json               # Strict lint rules read by bun lint / oxlint
|-- bun.lock                     # Single committed lockfile
|-- bunfig.toml                  # Fast isolated install & formatter settings
|-- lefthook.yml                 # Fast local git hooks (< 9s)
|-- package.json                 # Tool pins, workspace globs, root scripts
|-- tsconfig.base.json           # Shared strict compiler rules
`-- turbo.json                   # Task graph and cache defaults
```

## 2. `bunfig.toml` (3× Faster Installs: `2.5s → 0.8s`)
```toml
[install]
linker = "isolated"
globalStore = true
```

## 3. Root `package.json` Skeleton
```json
{
  "name": "repo",
  "private": true,
  "packageManager": "bun@1.4.5",
  "workspaces": ["apps/*", "packages/*"],
  "scripts": {
    "dev": "turbo run dev",
    "build": "turbo run build",
    "check": "bun check",
    "lint": "bun lint",
    "fmt": "bun fmt",
    "fmt:check": "bun fmt --check",
    "test": "bun test"
  }
}
```

## 4. `lefthook.yml` (Fast Pre-Commit & Pre-Push Hooks)
```yaml
pre-commit:
  piped: true
  jobs:
    - name: bun fmt
      glob: "*.{ts,tsx,js,jsx,mjs,cjs,json,css,md,yml,yaml}"
      run: bun fmt --no-script {staged_files}
      stage_fixed: true
    - name: oxlint
      glob: "*.{ts,tsx,js,jsx,mjs,cjs}"
      run: bunx oxlint --deny-warnings {staged_files}
    - name: react doctor
      glob: "apps/web/src/**/*.{ts,tsx}"
      run: bunx react-doctor apps/web --staged --scope changed --blocking error --no-score --yes
```

## 5. `.oxlintrc.json` Baseline
```json
{
  "$schema": "./node_modules/oxlint/configuration_schema.json",
  "plugins": ["typescript", "react", "unicorn", "import", "jsx-a11y"],
  "categories": {
    "correctness": "error",
    "suspicious": "warn",
    "perf": "warn"
  }
}
```

## 6. 20-Line SPA Skew Protection (`Hono` + Cloudflare `R2`)
Copy every build's hashed `/assets/*` into an R2 bucket (`BUILD_CACHE`) during CI deploy so open tabs from previous deployments never fail lazy chunk imports:
```ts
import { Hono } from "hono";

type Env = { ASSETS: Fetcher; BUILD_CACHE: R2Bucket };

const app = new Hono<{ Bindings: Env }>();

// CI copies every build's hashed /assets/* into R2.
// A tab still on yesterday's build keeps lazy-loading its own chunks.
app.get("/assets/*", async (c) => {
  const current = await c.env.ASSETS.fetch(c.req.raw);
  if (current.status !== 404) return current;

  const key = new URL(c.req.url).pathname.slice(1);
  const old = await c.env.BUILD_CACHE.get(key);
  if (!old) return c.notFound();

  const headers = new Headers();
  old.writeHttpMetadata(headers);
  headers.set("ETag", old.httpEtag);
  headers.set("Cache-Control", "public, max-age=31536000, immutable");
  return new Response(old.body, { headers });
});

// Everything else is the SPA shell.
app.get("*", (c) => c.env.ASSETS.fetch(new URL("/index.html", c.req.url)));

export default app;
```

## 7. API Versioning, DB Query Audit & `og:video` Details
- **API Versioning**: Prefix external routes (`/v1/...`) or pin client-to-API deploys by commit SHA (`https://api.example.com/${GITHUB_SHA}/users`) so rolling deploys never mismatch payloads.
- **API Database Query & Index Audit (`@pontusab` `optimize-api-database-queries` prompt)**:
  > Go through my API routes and trace every database query they run. Find the tables that are missing indexes, any N+1 queries and anything that does a full table scan, then add the right indexes so the slow endpoints get faster.
- **`og:video` Social Cards**: Point `<meta property="og:video" content="https://.../demo.mp4" />` to an MP4 served with `Content-Type: video/mp4` and `206 Partial Content` byte-range support so iMessage and X autoplay inline.
