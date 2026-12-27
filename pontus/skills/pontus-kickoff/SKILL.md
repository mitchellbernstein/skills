---
name: pontus-kickoff
description: "Scaffolds new high-speed web apps and Bun monorepos using Pontus Abrahamsson's (@pontusab) opinionated stacks, directory layouts, bunfig.toml, strict linting/hooks, and CI byte budgets. Use when kicking off a new web project, choosing a modern React/Next.js/Bun stack, setting up a Turborepo + Bun monorepo, scaffolding a fast client-rendered SPA, or initializing project rules and guardrails from commit one."
---

# Pontus Kickoff (`@pontusab` Project Blueprint)

Scaffold new projects so speed, smoothness, type safety, and sub-minute CI are enforced from the first commit rather than bolted on later.

## Step 1 — Pick the Architecture Track

Choose the track that matches the product before creating files (ask the user in one line only if genuinely ambiguous):

| Track | Best For | Core Stack |
| :--- | :--- | :--- |
| **Track A: Fast Client SPA ("Glass" Stack)** | Authenticated workspaces, real-time apps, desktop-feel web tools | Bun + Vite (Rolldown) + React 19 (Compiler) + TanStack Router & Query + StyleX + optional TanStack Redact / ElectricSQL |
| **Track B: Full-Stack Monorepo ("Midday" / SaaS Stack)** | Marketing + SaaS apps, multi-surface products (web + API + CLI + MCP) | Bun Workspaces + Turborepo + Next.js (App Router, RSC default) + Hyper (Bun-native) or Hono/tRPC + Drizzle/Supabase + shadcn/ui + Tailwind + nuqs |

Read the matching reference before generating files:
- For **Track A**, read [references/fast-client-react-prompt.md](./references/fast-client-react-prompt.md).
- For **Track B** (or monorepo layout, `bunfig.toml`, hooks, skew protection, and API versioning), read [references/monorepo-and-configs.md](./references/monorepo-and-configs.md).

---

## Step 2 — Non-Negotiable Foundation (Both Tracks)

1. **Bun-only runtime & package manager** (`bun.lock` committed; never mix `npm`, `yarn`, or `pnpm`):
   - Always create `bunfig.toml` at the repo root for 3× faster installs:
     ```toml
     [install]
     linker = "isolated"
     globalStore = true
     ```
2. **Native speed toolchain from commit #1**:
   - Format: `bun fmt` (`bun fmt --check` in CI).
   - Lint: `bun lint` backed by `.oxlintrc.json` with maximum strict rules (`--deny-warnings`).
   - Typecheck: `bun check` (or strict TypeScript 7 `tsconfig.base.json`).
   - Tests: `bun test` (keep standard `vitest` imports if preferred; never add Jest).
   - React health: `react-doctor` on changed frontend files.
3. **Real Git Hooks (`hk` or `lefthook`), not `AGENTS.md` reminders**:
   - Agents skip prose instructions; hooks run unconditionally. Wire pre-commit (`bun fmt`, `oxlint`, `react-doctor` in `< 9s`) and pre-push (parallel check matching CI).
4. **Concise, Glob-Scoped `AGENTS.md` / Rules**:
   - Keep root `AGENTS.md` short and specific to the repo's exact dependencies.
   - Enforce micro-conventions explicitly:
     - Use Tailwind `size-*` instead of `w-* h-*` when width and height match.
     - Use `nuqs` for URL search/filter state instead of mirroring URL state in `useState`.
     - Use `zod` + `react-hook-form` for forms, `@t3-oss/env-nextjs` (or typed Zod env) for env vars.
     - Never animate keyboard-triggered high-frequency actions; animate only `transform` and `opacity`.

---

## Step 3 — Track-Specific Scaffolding Rules

### Track A: Fast Client SPA ("Glass" Stack)
1. **Vite plugin order**: Register `TanStackRouterVite({ autoCodeSplitting: true })` **first**, then `styleX({ runtimeInjection: false })`, `react()` with `reactCompilerPreset()`, and (if enabled) `redact()` from `@tanstack/redact/vite` with an env switch to fall back to `react-dom`.
2. **Intent-driven loading**:
   - Start critical `queryClient.query(options)` inside the route `loader` in parallel with chunk download; read via `useSuspenseQuery` with separate `<Suspense>` boundaries for secondary panels.
   - Configure router with `defaultPreload: 'intent'`, `defaultPreloadDelay: 50`, `defaultPreloadStaleTime: 0`. Disable preloading on low-value links (`preload={false}`).
   - Use `preloadable()` (React 19 `use()` + synchronous module cache) instead of raw `React.lazy` for heavy modals/editors/charts so preloaded views open in `~2ms` instead of `300ms`.
3. **Hard Brotli CI Byte Budgets (fail CI if exceeded)**:
   - Cold-entry total JS: **`≤ 150 kB`** Brotli
   - Route-specific startup JS: **`≤ 50 kB`** Brotli
   - First-view extracted CSS: **`≤ 20 kB`** Brotli
4. **Optional Local-First Sync**: When instant Linear-style collaborative feel is needed, wire `TanStack DB` + `ElectricSQL` + `useLiveQuery` (~15 lines) for sub-ms live queries and optimistic writes with automatic rollback.
5. **SPA Skew Protection**: When deploying to Cloudflare/edge, include the 20-line Hono + R2 `/assets/*` fallback so tabs open on yesterday's deploy keep lazy-loading their chunks without `ChunkLoadError`.

### Track B: Full-Stack Monorepo ("Midday" / SaaS Stack)
1. **Directory structure**:
   - `apps/web` (Next.js App Router — Server Components by default; `"use client"` pushed to smallest interactive leaf)
   - `apps/api` (Hyper via `bun create hyper` for Bun-native source-in-repo AOT APIs, Hono for edge/multi-runtime, or tRPC — independently deployable with its own `test/`)
   - `packages/core` (shared domain logic, Drizzle schemas, Zod validators — explicit public exports in `package.json`)
   - `packages/ui` (shared `shadcn/ui` primitives + Tailwind tokens)
2. **Preferred library defaults** (only install what the app needs now):
   - Validation & forms: `zod` + `react-hook-form`
   - Data & RPC: `Hyper` (`bun create hyper` + `hyper add agent-rules` + `https://hyperjs.ai/mcp`, `0` deps, `src/hyper/` owned in git, `524k req/s` AOT binary, per-package `µs/req` & `KB` delta) for Bun APIs; `tRPC` + `@tanstack/react-query` (prefetch in RSC, hydrate on client) or `Hono` typed RPC for edge/Next-coupled apps; Next.js 16.5+ `experimental.goRoutes` (`route.go`/`proxy.go`) when Next.js routes need Go throughput
   - URL state: `nuqs`
   - Tables & charts: `@tanstack/react-table`, `recharts`, `@number-flow/react`
   - Client state & hotkeys: `zustand`, `react-hotkeys-hook` (`⌘S` search, `⌘F` filters, `Esc` clear)
   - AI / Agents (when applicable): Vercel `ai` SDK + `toolpick` (BM25/embedding per-step ~5 tool selector) + `ai-sdk-heal` (message array sanitizer) + `evlog` structured logging.
3. **API Versioning, DB Query Hygiene & Rich Social Previews**:
   - Version external/public APIs from day one (`/v1/...` or commit-pinned `/${GITHUB_SHA}/...` for skew-free internal deploys).
   - Index foreign keys and hot filter/sort columns in Drizzle/SQL schemas from commit one; trace API route queries to eliminate N+1 loops and full table scans (see `optimize-api-database-queries` prompt in [references/monorepo-and-configs.md](./references/monorepo-and-configs.md)).
   - If shipping a landing page with product demos, support `og:video` (`Content-Type: video/mp4` + `206 Partial Content` byte-range support).

---

## Step 4 — Verification Gate Before Finishing

Run all checks in parallel or chained before handing off the scaffold:
```bash
bun install && bun fmt --check && bun lint && bun check && bun test && bun run build
```
Confirm:
- Lockfile is `bun.lock` only; `bunfig.toml` and git hooks are active.
- Build succeeds and (on Track A) prints exact Brotli cold-entry JS, route JS, and CSS sizes against the `150 kB / 50 kB / 20 kB` budgets.
