# Fast Client-Rendered React App Blueprint (`@pontusab`)

Adapted from Pontus Abrahamsson's greenfield specification on `prompts.one-time-use.com`.

## Goal
Scaffold and configure a client-rendered React app whose defining requirement is speed: built, measured, and gated against explicit byte and interaction budgets from the first commit.

## 1. Reference Stack
- **Bundler & Compiler**: Vite (with Rolldown), React 19 + React DOM 19, `babel-plugin-react-compiler` (`reactCompilerPreset()`), strict TypeScript 7+.
- **Routing & Server Data**: `@tanstack/react-router` with `@tanstack/router-plugin` (`autoCodeSplitting: true`, file-based routes) + `@tanstack/react-query`.
- **Styling**: `@stylexjs/stylex` (`runtimeInjection: false` — static build-time CSS extraction) or zero-runtime Tailwind v4 when Tailwind is explicitly requested.
- **Renderer (Optional High-Speed Mode)**: `@tanstack/redact` (`redact()` Vite plugin) as synchronous browser renderer, keeping standard `react` imports and an env switch (`USE_REACT_DOM=1`) to build against standard `react-dom`.
- **Runtime & CI**: Bun (`bunfig.toml` with `linker = "isolated"` and `globalStore = true`).

## 2. Vite Plugin Order
Register plugins in this exact order so code-splitting and static CSS extraction see clean ASTs:
1. `TanStackRouterVite({ autoCodeSplitting: true })`
2. StyleX plugin with `runtimeInjection: false`
3. `react()` with Babel `reactCompilerPreset()`
4. `redact()` (gated behind build switch so `react-dom` builds remain one flag away)

## 3. Load on Intent
- **Parallel Route Data + Code**: Start critical queries inside each route's `loader` (`queryClient.ensureQueryData(options)` / `queryClient.query(options)`) while the route chunk downloads. Share one `QueryClient` and one `queryOptions()` factory per resource. Read required data via `useSuspenseQuery` and isolate secondary panels in their own `<Suspense>` boundaries.
- **Router Preloading**:
  ```tsx
  const router = createRouter({
    routeTree,
    context: { queryClient },
    defaultPreload: "intent",
    defaultPreloadDelay: 50,
    defaultPreloadStaleTime: 0,
  });
  ```
  Warm likely destinations on hover, focus, touchstart, or pointer trajectory; set `preload={false}` on low-value links (logout, legal footers, destructive actions).
- **Heavy Features (Editors, Charts, Whiteboards)**: Warm the dynamic `import()` on deliberate hover/focus/press using `preloadable()` (React 19 `use()` + cached `Loaded` component) rather than `React.lazy`. Load rarely used tools strictly on demand.

## 4. Hard First-View Brotli Budgets (Enforced in CI)
Write a `scripts/check-budgets.ts` script run in CI via `bun scripts/check-budgets.ts` that inspects the Vite build manifest and compresses emitted entry chunks with `zlib.brotliCompressSync`:
- **Total cold-entry JS**: `≤ 150 kB` Brotli
- **Route-specific startup JS**: `≤ 50 kB` Brotli
- **First-view CSS**: `≤ 20 kB` Brotli

Count each asset once across shell, matched layouts, route chunks, and modulepreloads. Make any LCP image discoverable in initial HTML with explicit `width` and `height`.

## 5. Ship on Measured Results
- **CI commands**: `bun install --frozen-lockfile`, `bun fmt --check`, `bun lint`, `bun check`, `bun test`, `bun run build`, and `bun scripts/check-budgets.ts`.
- **Interaction profiling**:
  ```bash
  bun run react-doctor scan "$PREVIEW_URL" --trace-out interaction.json.gz
  ```
- **Renderer Gate (if evaluating TanStack Redact vs React DOM)**: Compare both renderers on the exact same commit across cold entry, forms, portals, Suspense navigation, and input latency while filtering the largest realistic list. Ship Redact only if cold entry improves AND interactive flows hold baseline without regressions; otherwise flip the build switch to React DOM.
- **Field Targets (`web-vitals/attribution`)**:
  - p75 `LCP ≤ 2.5 s`
  - p75 `INP ≤ 200 ms`
  - p75 `CLS ≤ 0.1`
  - Cached route navigation to visible content `≤ 200 ms`
