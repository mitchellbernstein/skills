---
name: speed-up-api
description: "Optimizes backend APIs and builds ultra-fast Bun-native endpoints using Pontus Abrahamsson's (@pontusab) playbooks: k6 load testing + contract lock + trace-driven p99 optimization loop, N+1/index/keyset/pool attack order, Hyper (source-in-repo Bun AOT API framework), and Next.js 16.5+ experimental.goRoutes. Use when speeding up slow API endpoints, cutting p99 latency, auditing database queries and indexes, adding CI p99 regression gates, or scaffolding a Bun-native Hyper API."
---

# Speed Up API & Bun Native Backend (`@pontusab`)

Make API endpoints as fast as they can honestly go — scored by **p99 and p95 latency (never averages)**, gated by an **immutable response contract lock**, and backed by **Bun-native routing and AOT binaries** when starting or rewriting a service.

Read [references/api-perf-loop-prompt.md](./references/api-perf-loop-prompt.md) for `@pontusab`'s verbatim `# Make this API as fast as it can honestly go`, `100x faster`, and `optimize-api-database-queries` prompts.

---

## Mode 1 — Optimize an Existing Slow API (Honest p99 Loop)

A faster endpoint that returns different data — even to one user — is a failure.

### Phase 1 — Measure & Lock Before Touching Code
1. **Load test (`k6`)**: Use fixed arrival rate against a **production build** with realistic data and varied path/query inputs (never repeat one URL so caches don't fake wins). Report `p50`, `p95`, `p99`, and error rate per endpoint and combined. Never load-test production or mutating/billing/email endpoints.
2. **Establish noise floor**: Run the load test twice unchanged; the delta between runs is your noise floor.
3. **Immutable contract lock**: Snapshot status, key headers, and response body for every tested path, plus cross-user access, unauthenticated requests, and invalid input. Record once and **never re-record** — any failure invalidates the optimization.
4. **Trace hot endpoints**: Read official performance docs for exact lockfile versions, then trace where every millisecond of `p99` goes:
   - Slow `p50` → doing too much work per request.
   - Fine `p50` + bad `p99` → waiting on connection pools, locks, or GC.

### Phase 2 — Rank Structural Changes First
Before micro-optimizing code, write a ranked list of structural wins with expected `p99` impact (execute pre-approved ones first; ask before migrations, new timeouts/retries, or infra changes):
- Edge caching, shared Redis cache, read replicas, precomputed tables, background jobs
- Co-locating API and database in one region, or multi-region with regional replicas
- HTTP/2 or HTTP/3 + TLS 1.3 with session resumption at the edge
- Load shedding, hedged requests to slow dependencies, runtime upgrade, spare spike capacity

### Phase 3 — One-Fix-at-a-Time Optimization Loop
Pick the worst `p99` endpoint and the largest item in its trace:
1. Write down the fix and the predicted `p99`.
2. Apply that single change; run tests and the contract lock **under load**.
3. Keep the fix **only if `p99` improved by `> 5%` AND `> noise floor`** with zero regressions; otherwise revert. If prediction was far off, re-trace.

### Order of Attack
1. **Don't do it**: Eliminate N+1 queries, unused columns (`SELECT *`), repeated auth lookups (cache signing keys and token checks), and synchronous/blocking logging on the request path.
2. **Do it cheaper**: Add covering and partial indexes, refresh table statistics, replace deep `OFFSET` with keyset pagination, use plain SQL on hot reads where the ORM is the bottleneck, switch to schema-based serializers, prepared statements, HTTP keep-alive, and compression.
3. **Do it together**: Run independent queries and upstream calls in parallel; batch multiple queries into one round trip.
4. **Do it once**: Cache per-user reads and invalidate on write.
5. **Stop waiting**: Right-size DB/HTTP connection pools and warm connections and caches before a new deploy takes traffic.

### Phase 4 — Lock In & Report (`PERF.md`)
- Wire the `k6` load test and contract lock into CI so PRs fail if `p99` regresses past the noise floor.
- Write `PERF.md` with before/after `p50`/`p95`/`p99` per endpoint, each kept fix (predicted vs. actual gain), rejected attempts, and pending structural approvals.
- List breaking/non-compatible API design recommendations separately without applying them (batch/expand endpoints, field selection, smaller default page sizes, streaming).

---

## Mode 2 — Build or Rewrite a Bun-Native API with `Hyper` (`hyperjs.ai`)

When deploying on Bun, **Hyper** (`@pontusab`) keeps framework code inside git (`src/hyper/`) instead of `node_modules` — zero external dependencies, direct `Bun.serve({ routes })` mounting, prebaked response headers, Standard Schema validation (`valibot`, `zod`, `arktype`), and single-file AOT binaries (`524,374 req/s` plain text on M4 / Bun 1.5.0, `~30 MB` RAM, `~29 KB` bundle, `12.7 ms` startup).

### Setup & Agent Conventions
```bash
bun create hyper my-api          # Scaffold new Hyper API
bunx hyper add agent-rules       # Drops AGENTS.md at repo root
hyper add <pkg>                  # Copies component source into src/hyper/<pkg>/
# Registry MCP: https://hyperjs.ai/mcp | Full docs: https://hyperjs.ai/llms-full.txt
```
- **Check cost before adding**: Every Hyper package (`effect`, `better-auth`, `sentry`, `polar`, `openapi`, `mcp`, `evlog`, `rate-limiting`, etc.) surfaces exact **`µs/req` overhead and `KB` delta** in CLI/MCP before installation.
- **Do not call `.listen()` in `src/app.ts`**: Export `export default new Hyper()` so Bun auto-serves and `bun test` can import `app` and test in-process via `app.fetch(new Request(...))` without binding ports.
- **Use response helpers & Standard Schema**: Return `ok()`, `created()`, `notFound()`, `noContent()`, or `createError()` and validate `params`/`query`/`body`/`headers` so OpenAPI 3.1, typed clients, `llms.txt`, and MCP tools stay in sync.
- **Verify**: Run `bun check && bun test && hyper routes`.

---

## Mode 3 — Next.js 16.5+ Go Routes (`experimental.goRoutes`)

For Next.js 16.5+ apps whose `route.ts` API handlers or `proxy.ts` middleware are hot CPU/latency bottlenecks, enable `experimental.goRoutes` in `next.config.*` and port hot endpoints to Go (`route.go` using `net/http` `GET`/`POST`, `proxy.go`) while keeping React pages working. Always benchmark `p99` and `req/s` before and after.
