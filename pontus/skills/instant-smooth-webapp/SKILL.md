---
name: instant-smooth-webapp
description: "Audits and upgrades React/web apps (and Electron/Tauri desktop shells) to feel instant, fluid, and native using Pontus Abrahamsson's (@pontusab) Glass and Midday patterns: skipping React.lazy's 300ms delay, pre-hover route prediction (getPredictedEvents / ForesightJS), Linear-style local sync, zero-render drag gestures, streaming UI speed, Cmd+K/composer UX, and SPA skew protection. Use when making an existing or new web app faster, snappier, smoother, or more responsive."
---

# Instant & Smooth Web App Playbook (`@pontusab` Glass & Midday Craft)

Make software open instantly, keep the UI locked at 60/120fps under load, and eliminate every perceptible pause between user intent and visual response.

Read [references/code-patterns.md](./references/code-patterns.md) for drop-in TypeScript implementations (`preloadable.ts`, `prefetch.ts` with `getPredictedEvents()`, `ForesightJS` nav links, `TanStack DB` + `ElectricSQL` live sync, Hono+R2 skew protection, and Electron native polish).

---

## Step 1 — "Follow the Work" (Trace One Slow Interaction End-to-End)

Before adding libraries or micro-optimizing blindly, trace the target interaction from pointer/keypress to painted frame:
1. **Bytes before usefulness**: What JS/CSS/fonts/data must download before anything renders?
2. **Main-thread contention**: What runs synchronously on the main thread during startup, hydration, typing, or dragging?
3. **Network hops**: How many sequential waterfalls (chunk → component mount → `useEffect` fetch → child chunk) block the view?
4. **Unused work**: What re-rendered, serialized, or loaded that isn't visible on screen?

When profiling a live React app, capture a real trace with React Doctor:
```bash
bun run react-doctor scan "$PREVIEW_URL" --trace-out interaction.json.gz
```

**One-shot initial bundle & LCP audit (`@pontusab` prompt)**:
> Do a production build and record the gzipped initial JS and LCP. Find the biggest dependencies and routes, then lazy-load anything not needed on first paint and prefetch it on hover. Verify nothing breaks, then show a before/after table.

**One-shot asset weight & LCP audit (`@pontusab` prompt)**:
> Find every image, font, and video we ship and record the total asset weight and LCP. Convert images to WebP or AVIF at the right sizes with srcset, lazy-load anything below the fold, preload the LCP image, and subset fonts. Verify nothing looks worse, then show a before/after table.

---

## Step 2 — Eliminate Loading & Navigation Latency

### 1. Replace `React.lazy` with `preloadable()` (`300ms → ~2ms`)
`React.lazy` waits up to ~300ms through Suspense microtasks/throttling even when the chunk is already in memory. Cache the resolved default export synchronously and only call React 19's `use()` when still pending (see `preloadable.ts` in [references/code-patterns.md](./references/code-patterns.md)):
- Trigger `Component.preload()` on `onMouseEnter`, `onFocus`, or `onPointerDown`.
- When clicked, `Loaded` is already populated and renders synchronously in `~2ms` with zero Suspense flash.

### 2. Prefetch *Before* Hover & *Before* Click
Layer intent signals from earliest to latest:
- **Pointer trajectory prediction (before hover)**:
  - Zero-dependency browser API: use `PointerEvent.getPredictedEvents()` inside a passive `pointermove` listener + `document.elementFromPoint(next.clientX, next.clientY)` to preload `[data-prefetch]` routes before the cursor enters the link. Always honor `navigator.connection?.saveData` and bound the seen-route Set (`LIMIT = 64`).
  - Or with TanStack Router: pair `@foresightjs/react` (`useForesight`) with `router.preloadRoute({ to })` for velocity prediction + viewport + keyboard Tab support.
- **Parallel Route Loader + Chunk**: Start `queryClient.ensureQueryData(options)` inside the route `loader`—never inside `useEffect` after mount—so data and code travel in parallel.
- **Peek Cards**: On hover previews (spaces, issues, profiles), show summary metadata while prefetching full route data and lazy chunks in the background.

### 3. Local-First Sync & Optimistic Writes
- For collaborative or high-frequency CRUD surfaces (tasks, issues, inbox), use `TanStack DB` + `ElectricSQL` + `useLiveQuery` (~15 lines) or optimistic `TanStack Query` mutations so writes reflect in `< 1ms` and roll back automatically if the server rejects.
- Store filter, sort, tab, and modal selection state in the URL with `nuqs` so deep links, back/forward navigation, and refreshes stay instant and stateless.

---

## Step 3 — Protect Frame Rate & Physical Feel

### 1. Native-Feeling Drag, Drawer & Sidebar Physics
- **Zero React renders while dragging**: Mutate element `style.transform` / `style.opacity` directly from pointer handlers or motion values—never call `setState` on every `pointermove` frame, and avoid mutating inherited CSS variables on deep container trees.
- **Composite-only properties**: Animate strictly `transform` and `opacity`.
- **Velocity preservation**: Release continues at the finger's velocity; pausing or reversing before lift springs smoothly back.
- **Close first, reconcile second**: Start the close/dismiss animation on the current frame and let React unmount/reconcile state a frame later.
- **Tactile polish**: Rubber-band sidebars at scroll/drag boundaries; trigger light trackpad/device haptics on drag-to-reorder boundaries; blend imperfect state crossfades with subtle `opacity` + `filter: blur(2px)`; use understated `border-beam` for active AI/processing states.

### 2. Keep Typing & Streaming at 120fps
- **Fast input + heavy list**: Wrap filter/search terms in `useDeferredValue(query)` so input keystrokes never wait on list filtering or chart re-renders.
- **Streaming Markdown & Generative UI**:
  - Prefer `Words` over heavier streaming markdown renderers (`1.7ms` vs `9.2ms` render cost, `65%` smaller bundle, near-zero dropped frames).
  - For generative UI, consider `OpenUI` (React components + Zod props composed in a tiny DSL; `~50%` fewer output tokens than A2UI/JSON-render, with streamed instant patches).
- **Heavy Artifact / Document Viewers**: Load viewer bundles on idle (`requestIdleCallback`), virtualize off-screen pages/rows, and push parsing/highlighting/diffing into **Web Workers**.

---

## Step 4 — Keyboard-First & Composer Ergonomics

- **Input Hotkeys (`react-hotkeys-hook`)**:
  - `⌘S` (or `/`) → focus search input immediately
  - `⌘F` → toggle filter bar
  - `Esc` → clear active input / close overlay and return focus cleanly
- **`Cmd+K` Command Palette**:
  - Prefetch palette index and tab content by default after idle; keep fresh via SSE or lightweight polling.
  - Extend `Cmd+K` with tabs and contextual content, URL-based deep links (from chats/notifications), and context-aware placeholder text so everything is one click away.
  - Scope top actions contextually to the current page/selection.
  - Open with zero/minimal animation on keyboard shortcut and subtle background blur.
- **Rich Composer (Chat / Comments / Docs)**:
  - Prefetch @mention / slash-command catalogs ahead of time; Tiptap under the hood; persist drafts per thread/route in `localStorage` on idle; clean HTML/image paste handling.
- **Inline `:` Emoji / Slash Picker**:
  - Preload catalog on the first `:`, open menu only after **2 characters at a word boundary**, rank `exact > prefix > word > substring`, render one row per item, and keep caret inside the editor.

---

## Step 5 — Production & Desktop Shell Polish

- **SPA Skew Protection**: Serve previous builds' hashed `/assets/*` from object storage (e.g., 20-line Hono + Cloudflare R2 fallback with `immutable` caching) so long-lived tabs never crash on lazy imports after a deploy.
- **Electron / Tauri Desktop Apps** (when applicable):
  - Bundle Electron main process into a single file, `preconnect` before BrowserWindow creation, ship only runtime deps (`~77%` smaller archive), and lazy-load post-launch modules (`45%` faster cold launch).
  - Apply native desktop CSS/window rules from [references/code-patterns.md](./references/code-patterns.md) (`cursor: default`, `user-select: none` on UI chrome, `show: false` + `ready-to-show` + `backgroundColor`, `titleBarStyle: "hiddenInset"`, `vibrancy: "sidebar"`, `13–14px system-ui`, no UI spellcheck).

---

## Review Output Format

When auditing an existing app, report findings ordered by user-felt latency impact:

| Surface / File | Bottleneck | Fix | Expected Gain |
| :--- | :--- | :--- | :--- |
| `SettingsModal.tsx` | `React.lazy` on click (`~250ms` stall) | Switch to `preloadable()` + `onMouseEnter={Settings.preload}` | `~2ms` instant open |
