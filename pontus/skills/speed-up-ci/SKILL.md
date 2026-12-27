---
name: speed-up-ci
description: "Speeds up slow CI pipelines, test suites, and local git hooks to finish in under 1 minute without weakening checks, using Pontus Abrahamsson's (@pontusab) playbook: pruning low-value tests and dead code, diff-based test selection, time-balanced sharding, warm runners, and migrating JS/TS repos to native Bun tooling (bun test, bun check, bun lint, bun fmt, bunfig.toml, and native Bun APIs). Use when speeding up CI, cutting test runtime, deleting low-value tests or dead code, sharding tests, adding fast pre-commit hooks, or migrating from npm/pnpm/yarn/Vitest/Jest/ESLint/Prettier/tsc to Bun."
---

# Speed Up CI & Native Bun Toolchain (`@pontusab` Sub-1-Minute Playbook)

Make a repository's local workflow and CI pipeline as fast as possible (**< 1 min median, < 2 min p95** on PRs; **< 9s** locally) **without letting CI lie**.

Read [references/sub-1min-ci-prompt.md](./references/sub-1min-ci-prompt.md) for Pontus's verbatim CI restructure specification, `TimeSequencer` shard balancer, and `lefthook.yml` template.

---

## Binding Guardrails (Outrank Speed)

1. **Full suite gates `main`**: Diff-based test selection (`bun test --changed`) only narrows PR feedback. The full test suite must run in a merge queue or `main` gate before code lands.
2. **Never hide failures**: No automatic retries, no wider timeouts, no `.skip`ped tests. A flaky test has a bug (shared state, race condition, clock leak) — find and fix it.
3. **Never check less**: Lint rules and required checks only stay equal or grow stricter. Never delete tests covering authorization, privacy/tenant isolation, migrations, or concurrency.
4. **Side-by-side verification before switching tools**: Before deleting an old tool (`eslint`, `prettier`, `tsc`, `vitest`), run the old and new tool side-by-side once, surface any gap the new tool misses, and record measured before/after wall-clock times.

---

## Workflow

### Phase 1 — Measure First (No Blind Edits)
1. Inspect `package.json`, lockfiles, `.github/workflows/*` (or Buildkite/CI configs), git hooks, and test configs.
2. If CI history is accessible (`gh run list --limit 150 --json ...`), split every job into **waiting**, **setup**, and **running** at p50 and p95. Attack the largest time bucket first (a 5-second lint job queued for 6 minutes on cold runners is a 6-minute problem, not a lint problem).
3. Benchmark current local baseline timings for `install`, `fmt`, `lint`, `typecheck`, `test`, and `build`.

### Phase 2 — Migrate to Native Bun Tooling
Apply each swap in isolated, verifiable steps:

| Legacy Tool / Package | Native Bun Replacement | Target Budget / Notes |
| :--- | :--- | :--- |
| `npm` / `yarn` / `pnpm` | `bun install` + `bun.lock` | Add `linker = "isolated"` & `globalStore = true` in `bunfig.toml` (`3×` faster install) |
| `prettier` / `oxfmt` | `bun fmt` (`bun fmt --check`) | **< 1s** (`100×` faster than Prettier: `0.07s` vs `7.0s`) |
| `eslint` / standalone `oxlint` | `bun lint` (reads `.oxlintrc.json`) | **< 1s** (`0.21s` vs `5.21s`); turn on every applicable rule |
| `tsc --noEmit` | `bun check` (TS 7) or `tsrs --fast` | **< 5s** (`~0.5s` on 2,000 files vs `16.7s` on legacy `tsc`) |
| `vitest` / `jest` | `bun test --parallel --isolate=modules` | **< 30s/shard** (`12×` faster; test files keep `vitest` imports; built-in `--shard` & `--timings` flags; on Vitest 5.1+ before migration, `vitest run --since-last-run` runs dependency-affected tests without Git) |
| `jsdom` | `turbo-dom` (or `happy-dom`) | `4.8×` faster DOM boot (`0.22s` vs `jsdom`) |
| `Playwright` (where drop-in fits) | `Flashwright` or sharded Playwright | `3×` faster E2E execution |
| `husky` + `lint-staged` | `hk` (Rust) or `lefthook` (Go) | **< 9s** total local hook budget |
| `tsx` / `ts-node` / `nodemon` | `bun` / `bun --watch` / `bun --hot` | Zero transpiler wrapper overhead |
| Bloated runtime deps (when touching backend) | Native Bun APIs | `pg`/`mysql2` → `Bun.sql`, `better-sqlite3` → `bun:sqlite`, `ioredis` → `Bun.redis`, `@aws-sdk/client-s3` → `Bun.s3`, `bcrypt` → `Bun.password`, `dotenv` → built-in, `fast-glob` → `Bun.Glob`, `execa` → `Bun.$`, `ws`/`express` → `Bun.serve`, `js-yaml` → `Bun.YAML`, `marked` → `Bun.markdown`, `tar` → `Bun.Archive` |

Delete superseded packages and config bloat once parity is verified. If a required test or lint feature is only in a Bun canary/pre-release, keep installs and builds on stable Bun and pin the exact pre-release build in the lockfile only for `test`/`lint` (3 files to drop when stable catches up).

**Prune dead weight before optimizing further** (`@pontusab` cleanup pass):
> Delete everything in this codebase that isn't pulling its weight (dead code, unused dependencies, finished feature flags, duplicate helpers) without changing behavior, then show the before/after.

**Delete low-value tests (`@pontusab` CI cleanup pass; keep Binding Guardrail #3 intact)**:
> Delete low-value tests. Don't rewrite them, delete them. Targets: snapshots, "renders without crashing", copy and class name checks, "was it called" assertions, over-mocked tests, tests of trivial code, and duplicates of the same path. For each remaining test, name the specific bug it would catch. If you can't, delete it. Show me the before/after test count and runtime.

Or do it on evidence over two weeks: log every test failure fixed as a **caught regression** vs **change detector**, delete change-detector files, and ban their patterns in `AGENTS.md`.

**Measured real-world benchmarks (`@pontusab` Glass CI + OSS)**:
- **Glass CI (`6m → 1m50s` full; `50s` frontend)**:
  - `oxfmt` (`1.75s`) → `bun fmt --check .` (`0.17s`)
  - `oxlint` (`1.25s`) → `bun lint --deny-warnings .` (`0.45s` — caught all 83 issues + 4 more)
  - `tsc` (`4.8s`) → `bun check -p tsconfig.json` (`1.1s`)
  - Vitest (`1:50` × 9 machines) → `bun test --parallel --isolate=modules` (`0:42` × 4 machines; 17-core `4:48 → 3:17`, then `2:37` / `72m → 34m` CPU after patching `jsdom` `getComputedStyle` ancestor-selector scanning)
  - Frontend `fmt + lint + check + build`: `47s` (`~50s` total PR feedback; `~70h` saved across 745 PRs).
- **OSS repo speedups**: `oxlint` `~270×` vs ESLint (`@triggerdotdev`), `~132×` (`@t3dotcodes`), `~100×` (`@cap`), `~60×` (`@dubdotco`); `bun check` `~90×` vs `tsc` (`@t3dotcodes`); `bun fmt` `~130×` vs Prettier (`@supabase`); full check `~230×` vs ESLint + Prettier + `tsc` (`@twentycrm`).
- **Python / backend suite bottleneck**: Build the app/router once per process instead of rebuilding routes & schemas per test; split heavy modules test-by-test across shards.

### Phase 3 — Restructure CI for Sub-1-Minute Feedback
Hit these explicit per-stage budgets:
1. **Waiting (< 5s)**: Cancel superseded in-progress runs on new branch commits (`concurrency.cancel-in-progress: true`). Recommend warm runners (e.g., Blacksmith / Buildkite) on the escalation list if GitHub-hosted runner queue time exceeds 5s.
2. **Setup (< 15s)**:
   - Use blobless checkout (`filter: blob:none`).
   - Seed dependency caches from `main` (`>95%` PR cache hit rate) and cache `node_modules` directly alongside the Bun global store, or bake the toolchain into the runner image.
3. **Parallel Topology (< 35s slowest job)**:
   - Never chain `lint → typecheck → test → build` sequentially. Run `checks` (folded `fmt --check` + `lint` + `check` reporting all failures at once), `build`, and `test` shards **in parallel**.
4. **PR Diff Test Selection + Red-Test Proof**:
   - On PRs, run only reachable tests via `bun test --changed="$BASE" --pass-with-no-tests` (or `turbo run test --affected`; or `vitest run --since-last-run` in Vitest 5.1+ for git-independent mtime/dependency-graph selection in local/agent loops), explicitly listing global inputs (`bun.lock`, `tsconfig*`, patches, generated API clients, CI workflow, shared test setup) that trigger a full run.
   - **Mandatory verification**: Temporarily hide/introduce a real breaking change in a transitive module, run the diff-selected test command, confirm CI **fails red**, then revert the test bug.
5. **Time-Balanced Shards & Zero-Reload Test Hygiene**:
   - Isolate modules (`--isolate=modules`) rather than restarting the whole app process per file; reset state in `afterEach`/`afterAll` and run in random order (`--randomize`) to expose leaks. Note: check `jsdom` versions carefully (`getComputedStyle` ancestor matching can consume ~50% of frontend test CPU, and newer `jsdom` treats the viewport as hover-capable and hides hover-only controls).
   - Split any test file taking `> 20–35s` along feature lines.
   - Balance shards using Bun's built-in `--shard` + `--timings` flags (or the `TimeSequencer` LPT longest-first script in [references/sub-1min-ci-prompt.md](./references/sub-1min-ci-prompt.md)): `main` updates weights halfway (EMA) on every full run, every shard reads the same pinned snapshot, and CI asserts the union of shards ran 100% of test files.
   - Buy CPU cores before multiplying shards; match worker concurrency to core count; give each DB-backed shard an isolated throwaway schema/database.

### Phase 4 — Install Fast Local Hooks (< 9s)
Configure `hk` or `lefthook.yml`:
- **Pre-commit**: `bun fmt --no-script {staged_files}` (`stage_fixed: true`) + `bunx oxlint --deny-warnings {staged_files}` + `react-doctor --staged --scope changed --blocking error` on frontend TS/TSX.
- **Pre-push**: Fast local check mirroring CI (`bun check` + `bun test --changed=origin/main`).

---

## Output Format

Deliver incremental, reviewable changes (or one PR per step when requested) and conclude with a measured summary table:

| Stage / Command | Before | After | Budget | Status |
| :--- | :--- | :--- | :--- | :--- |
| Install (`bun install`) | ... | ... | — | ... |
| Format + Lint + Typecheck | ... | ... | `< 7s` combined | ... |
| Test Shard (max) | ... | ... | `< 30s` | ... |
| End-to-End PR CI (p50 / p95) | ... | ... | `< 60s` / `< 120s` | ... |

Separate any items requiring paid accounts, secrets, or runner billing (e.g., Blacksmith warm runners) into a single escalation list with estimated monthly cost.
