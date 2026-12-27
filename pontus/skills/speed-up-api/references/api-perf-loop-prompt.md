# API Performance Loop & DB Query Prompts (`@pontusab`)

## 1. Honest API Speed Loop (`2026-12-20`)

```text
# Make this API as fast as it can honestly go

API: <URL or start command>
Hot endpoints: <list, or "find them">
p99 target: <ms, or "none">
Pre-approved: <e.g. "Redis and CDN caching with up to 60s staleness on public reads", or "none">

Make the hot endpoints much faster without changing what they return. A faster
endpoint that returns something different, even to one user, is a failure. Score by
p99 and p95, never averages.

## Before touching code
- Build a load test: k6, fixed arrival rate, a production build, realistic data, and
  many different paths per endpoint so a cache can't win by repetition. Report p50,
  p95, p99 and errors per endpoint, and for all endpoints running together. Never
  load-test production or anything that writes, charges or emails.
- Build a contract lock: snapshot the status, key headers and body of every path,
  plus the same path as a second user, without auth and with bad input. Record it once
  and never re-record. If it fails, your change is wrong.
- Run the load test twice. The gap between runs is your noise floor.
- Read the official performance docs for the exact versions in the stack.
- Trace every hot endpoint and write down where each millisecond of its p99 goes.

## Structural changes
Before the loop, write a ranked list of structural changes with the p99 you expect
from each:
- Edge caching, a shared cache, read replicas, precomputed tables, background jobs.
- Running closer to users: API and database in one region, edge or multi-region with
  regional replicas.
- HTTP/2 or HTTP/3 and TLS 1.3 with session resumption at the edge.
- Load shedding, hedged requests to slow dependencies, a runtime upgrade, spare
  capacity for spikes.

Do the pre-approved ones first, biggest expected gain first. Ask me before anything
else on the list, and before any migration, new timeout or retry.

## Loop
1. Take the endpoint with the worst p99 and the biggest item in its trace. Slow p50
   means too much work. Fine p50 with a bad p99 means waiting: pools, locks, GC.
2. Write down the fix and the p99 you predict.
3. Apply that one fix. Run the tests and the contract lock, also under load.
4. Measure again. Keep the fix only if p99 improved by more than 5% and more than
   the noise floor, and nothing else got worse. Otherwise revert.
5. If your prediction was far off, go back to the trace.

## Order of attack
1. **Don't do it:** N+1 queries, unused columns, repeated auth lookups (cache
   signing keys and token checks), blocking logging on the request path.
2. **Do it cheaper:** covering and partial indexes, fresh table statistics, keyset
   seeks in place of deep `OFFSET`, plain SQL on hot reads where the ORM is the cost,
   a schema-based serializer, prepared statements, keep-alive, compression.
3. **Do it together:** independent queries and calls in parallel, several queries in
   one round trip.
4. **Do it once:** caches keyed per user, invalidated on write.
5. **Stop waiting:** pool sizing, and warm connections and caches before a new
   deploy takes traffic.

## Finish
Stop when the target is hit or everything left needs my decision. Then:
- Add the load test and contract lock to CI so a pull request fails if p99 regresses
  beyond the noise floor.
- Write `PERF.md`: before and after per endpoint, each kept fix with its predicted
  and actual gain, what failed, and the structural changes still waiting for my
  approval with their expected gains.
- List API design changes you'd recommend but did not make, because they change
  responses: batch or expand endpoints, field selection, smaller default pages,
  streaming.
```

---

## 2. Slowest Page & Endpoint `100x` Benchmark Prompt (`2026-12-07`)

> Make our slowest page and endpoint 100x faster. Write a benchmark first, keep behavior identical, and don't game the metric. Report the real before/after, including where you fell short.

---

## 3. Database Query & Index Audit (`optimize-api-database-queries`)

> Go through my API routes and trace every database query they run. Find the tables that are missing indexes, any N+1 queries and anything that does a full table scan, then add the right indexes so the slow endpoints get faster.

---

## 4. Next.js 16.5+ `experimental.goRoutes` Migration Prompt (`2026-12-11`)

> Migrate this app to Next.js 16.5+ and enable `experimental.goRoutes`. Port `route.ts` handlers to `route.go` and `proxy.ts` to `proxy.go`. Move server logic into Go, keep React pages working, and optimize hot paths. Benchmark p99 latency and requests/sec before and after.
