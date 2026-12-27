# Sub-1-Minute CI Specification, Shard Balancer & Hook Configs (`@pontusab`)

## 1. Verbatim `@pontusab` Sub-1-Minute CI Prompt

> Make this repo's CI as fast as possible without letting it lie. Target: a PR gets its result in under 1 minute at the median and under 2 at p95.
>
> **Three rules outrank speed:**
> - The full suite runs before anything reaches `main`, in a merge queue. Selection only narrows PR feedback.
> - Never hide failures. No retries, wider timeouts or skipped tests. A check that needs a retry has a bug; find it.
> - Never check less. Lint rules and required checks only stay or grow. Never delete tests for authorization, privacy, migrations or concurrency.
>
> **First, audit.** Pull the last 150 runs and split every job into waiting, setup and running, at p50 and p95. Fix the biggest bucket first.
>
> **Then hit these budgets:**
> - **Waiting, under 5 seconds**: move every job off GitHub's hosted runners to Blacksmith and keep machines warm. Cancel a branch's in-progress run when a new commit lands.
> - **Setup, under 15 seconds**: bake the toolchain into the runner image. Get PR cache hits above 95% by seeding caches from `main`, and cache `node_modules` itself. Use a blobless clone (`filter: blob:none`).
> - **Slowest job, under 35 seconds**. No required job waits on another.
> - **Lint, under 1 second**: `bun lint`. It reads the existing `.oxlintrc.json`. Turn on every rule you can.
> - **Format, under 1 second**: `bun fmt`.
> - **Typecheck, under 5 seconds**: `bun check` on TypeScript 7 (fall back to `tsrs --fast` locally if needed).
> - **Tests, under 30 seconds per shard**: `bun test`. Test files keep their `vitest` imports. Isolate modules, not processes, reset state after every file, and run in random order to flush out leaks.
> - **Install and scripts**: `bun`. Delete `npm`, `yarn`, `pnpm`, `Prettier`, `ESLint`, `oxlint`, `Vitest` and `Jest`. If a tool only exists in a canary, pin that exact canary.
> - **Shards**: buy cores before shards, match workers to cores, and give each shard its own throwaway database. Split any test file over 20 seconds. Balance shards from file times that `main` records on every full run, and prove the shards together ran every file.
> - **Fewer tests, on evidence**: for two weeks, log every test failure you fix as a caught regression or a change detector. Delete the files that only detect change and ban their patterns in `AGENTS.md`.
> - **Shape**: run lint, typecheck, build and tests in parallel. Fold the small checks into one job that lists every failure.
> - **Selection**: on PRs, run only the tests the diff can reach (`bun test --changed=<base>`), and list the inputs that rerun everything. Then hide a real change from it on purpose and confirm CI goes red.
> - **Local, under 9 seconds**: `hk` or `lefthook` hooks. Pre-commit formats and lints staged files; pre-push runs the same check as CI. A hook, not a line in `AGENTS.md`, because agents skip steps.
> - **Keep it fast**: fail any job that exceeds its budget.

---

## 2. Time-Balanced Test Sharding (`TimeSequencer` / LPT Bin Packing)

Your CI is only as fast as its slowest shard. Balance shards by recorded file execution duration (falling back to `fileSize * 0.05` ms for new test files):

```ts
// time-sequencer.ts (works as a Vitest BaseSequencer or standalone shard-list generator for bun test)
import { readFileSync, statSync, writeFileSync, existsSync } from "node:fs";
import { relative } from "node:path";

const TIMINGS_FILE = "timings.json";
const timings: Record<string, number> = existsSync(TIMINGS_FILE)
  ? JSON.parse(readFileSync(TIMINGS_FILE, "utf8"))
  : {};

const key = (p: string) => relative(process.cwd(), p);
const guess = (p: string) => statSync(p).size * 0.05;
const weigh = (p: string) => timings[key(p)] ?? guess(p);

export function assignShard(files: string[], shardIndex1Based: number, shardCount: number): string[] {
  const sorted = [...files].sort((a, b) => weigh(b) - weigh(a) || a.localeCompare(b));
  const loads = Array<number>(shardCount).fill(0);
  const mine: string[] = [];

  for (const file of sorted) {
    const lightest = loads.indexOf(Math.min(...loads));
    loads[lightest] += weigh(file);
    if (lightest === shardIndex1Based - 1) mine.push(file);
  }
  return mine;
}

// On main after merging shard JSON reports, smooth timings with EMA:
export function updateTimingsFromReports(reportFiles: string[]) {
  for (const report of reportFiles) {
    const parsed = JSON.parse(readFileSync(report, "utf8"));
    for (const file of parsed.testResults ?? []) {
      const name = key(file.name);
      const duration = (file.assertionResults ?? []).reduce(
        (ms: number, t: { duration?: number }) => ms + (t.duration ?? 0),
        0,
      );
      const old = timings[name];
      timings[name] = old !== undefined ? (old + duration) / 2 : duration;
    }
  }
  writeFileSync(TIMINGS_FILE, JSON.stringify(timings, null, 2));
}
```

---

## 3. `bunfig.toml` & `lefthook.yml`

### `bunfig.toml`
```toml
[install]
linker = "isolated"
globalStore = true
```

### `lefthook.yml`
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
      glob: "{src,apps,packages}/**/*.{ts,tsx}"
      run: npx -y react-doctor@latest . --staged --scope changed --blocking error --no-score --yes
```

---

## 4. GitHub Actions Parallel Sub-1-Minute Workflow Skeleton

```yaml
name: CI
on:
  pull_request:
  push:
    branches: [main]

concurrency:
  group: ${{ github.workflow }}-${{ github.head_ref || github.run_id }}
  cancel-in-progress: ${{ github.ref != 'refs/heads/main' }}

jobs:
  checks:
    runs-on: ubuntu-latest # Replace with blacksmith-4vcpu-ubuntu-2404 when available
    timeout-minutes: 2
    steps:
      - uses: actions/checkout@v4
        with:
          filter: blob:none
      - uses: oven-sh/setup-bun@v2
      - run: bun install --frozen-lockfile
      - name: Format, Lint & Typecheck (parallel report)
        run: |
          fail=0
          bun fmt --check || fail=1
          bun lint || fail=1
          bun check || fail=1
          exit $fail

  test:
    runs-on: ubuntu-latest
    timeout-minutes: 2
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
          filter: blob:none
      - uses: oven-sh/setup-bun@v2
      - run: bun install --frozen-lockfile
      - name: Run impacted tests on PR or full suite on main
        run: |
          if [ "${{ github.event_name }}" = "pull_request" ]; then
            BASE=$(git merge-base HEAD origin/${{ github.base_ref }})
            bun test --parallel --isolate=modules --changed="$BASE" --pass-with-no-tests --randomize
          else
            bun test --parallel --isolate=modules --randomize
          fi
```

---

## 5. Companion Cleanup Prompts & Real-World Benchmarks (`@pontusab`)

### Dead-Weight Pruning Prompt (2026-12-06)
> Delete everything in this codebase that isn't pulling its weight (dead code, unused dependencies, finished feature flags, duplicate helpers) without changing behavior, then show me the before/after.

### Low-Value Test Deletion Prompt (2026-12-06)
> Delete low-value tests. Don't rewrite them, delete them.
>
> Targets: snapshots, "renders without crashing", copy and class name checks, "was it called" assertions, over-mocked tests, tests of trivial code, and duplicates of the same path.
>
> For each remaining test, name the specific bug it would catch. If you can't, delete it.
>
> Show me the before/after test count and runtime.

### Vitest 5.1 Affected-Test Fallback
If a repository cannot switch off Vitest immediately, Vitest 5.1+ adds `vitest run --since-last-run`, which tracks dependency file `mtime`s since the previous run without requiring Git and keeps re-running previously failed test files until they pass.

### Measured Benchmarks Shared by `@pontusab` (Nov–Dec 2026)
- **Glass production CI** (`glass.ramp.com/news/how-we-made-our-ci-3x-faster`):
  - Full CI `6m → 1m50s` (`~70` hours eliminated across `745` PRs); frontend `fmt + lint + check + build` `47s`, whole frontend answer `~50s`.
  - Repo-wide checks: `oxfmt 1.75s → bun fmt --check . 0.17s`; `oxlint 1.25s → bun lint --deny-warnings . 0.45s` (caught 83 + 4 extra issues); `tsc 4.8s → bun check -p tsconfig.json 1.1s`.
  - Full 4,600-test frontend suite: Vitest `1:50` × 9 machines → `bun test --parallel --isolate=modules` `0:42` × 4 machines (`4:48 → 3:17 → 2:37` on 17-core after `jsdom` `getComputedStyle` selector indexing patch; `72m → 34m` CPU).
- **OSS repo comparisons**:
  - `oxlint` vs ESLint: `~270×` (`@triggerdotdev`), `~132×` (`@t3dotcodes`), `~100×` (`@cap`), `~60×` (`@dubdotco`)
  - `bun check` vs `tsc`: `~90×` (`@t3dotcodes`)
  - `bun fmt` vs Prettier: `~130×` (`@supabase`)
  - Full check vs ESLint + Prettier + `tsc`: `~230×` (`@twentycrm`)
