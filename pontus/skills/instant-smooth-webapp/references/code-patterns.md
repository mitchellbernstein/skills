# Drop-In Instant & Smooth Web App Code Patterns (`@pontusab`)

## 1. `preloadable.ts` — Skip `React.lazy`'s 300ms Delay (`~2ms` Render)

```tsx
import { use, type ComponentType } from "react";

export function preloadable<P extends object>(
  load: () => Promise<{ default: ComponentType<P> }>,
) {
  let Loaded: ComponentType<P> | undefined;
  let pending: Promise<ComponentType<P>> | undefined;

  const preload = () => (pending ??= load().then((m) => (Loaded = m.default)));

  function Component(props: P) {
    const C = Loaded ?? use(preload()); // suspends only if not loaded yet
    return <C {...props} />;
  }

  return Object.assign(Component, { preload });
}

// Usage:
// const Settings = preloadable(() => import("./settings"));
// <button onMouseEnter={Settings.preload} onFocus={Settings.preload}>Settings</button>
```

---

## 2. `prefetch.ts` — Pre-Hover Route Prefetching via Native `getPredictedEvents()`

```ts
type Intent = "focus" | "hover" | "prediction";
type Preload = (route: string, intent: Intent) => unknown;

const LINK = "a[data-prefetch][href]:not([download])";
const LIMIT = 64;

export function prefetchOnIntent(preload: Preload) {
  const controller = new AbortController();
  const { signal } = controller;
  const seen = new Set<string>();

  const prefetch = (target: EventTarget | null, intent: Intent) => {
    const route = routeOf(target);
    if (!route || seen.has(route)) return;
    if (seen.size === LIMIT) seen.delete(seen.values().next().value!);
    seen.add(route);

    Promise.resolve()
      .then(() => signal.aborted || preload(route, intent))
      .catch(() => seen.delete(route));
  };

  const on = <K extends keyof DocumentEventMap>(
    type: K,
    listener: (event: DocumentEventMap[K]) => void,
  ) => document.addEventListener(type, listener, { passive: true, signal });

  on("focusin", (e) => prefetch(e.target, "focus"));
  on("pointerover", (e) => hovering(e) && prefetch(e.target, "hover"));
  on("pointermove", (e) => {
    const next = hovering(e) && e.getPredictedEvents?.().at(-1);
    if (!next) return;
    prefetch(document.elementFromPoint(next.clientX, next.clientY), "prediction");
  });

  return () => controller.abort();
}

const hovering = (e: PointerEvent) => e.pointerType === "mouse" && !e.buttons;

function routeOf(target: EventTarget | null) {
  const conn = (navigator as Navigator & { connection?: { saveData?: boolean } }).connection;
  if (!(target instanceof Element) || conn?.saveData) return;

  const link = target.closest<HTMLAnchorElement>(LINK);
  if (!link || (link.target && link.target !== "_self")) return;
  if (link.origin !== location.origin || !/^https?:$/.test(link.protocol)) return;

  const route = link.pathname + link.search;
  if (route !== location.pathname + location.search) return route;
}
```

---

## 3. `navigation.tsx` — Pointer-Velocity Prediction with `ForesightJS` + `TanStack Router`

```tsx
import { useForesight } from "@foresightjs/react";
import { Link, useRouter } from "@tanstack/react-router";
import type { ReactNode } from "react";

export function NavLink({ to, children }: { to: string; children: ReactNode }) {
  const router = useRouter();
  const { elementRef } = useForesight<HTMLAnchorElement>({
    callback: () => router.preloadRoute({ to }),
  });

  return (
    <Link ref={elementRef} to={to}>
      {children}
    </Link>
  );
}
```

---

## 4. `sync.tsx` — Linear-Style Local Sync Engine in ~15 Lines (`TanStack DB` + `ElectricSQL`)

```tsx
// 1. Sync a Postgres table to the client
const issues = createCollection(
  electricCollectionOptions({
    id: "issues",
    getKey: (i) => i.id,
    shapeOptions: { url: "/api/shape", params: { table: "issues" } },
    onUpdate: ({ transaction }) => api.save(transaction),
  }),
);

// 2. Query locally in sub-ms; re-renders automatically when data changes
const { data } = useLiveQuery({
  query: (q) =>
    q
      .from({ i: issues })
      .where(({ i }) => ilike(i.title, `%${search}%`))
      .orderBy(({ i }) => i.priority, "desc"),
});

// 3. Optimistic write (< 1ms); rolls back automatically if server rejects
issues.update(id, (d) => {
  d.status = "done";
});
```

---

## 5. `skew-worker.ts` — 20-Line SPA Skew Protection (`Hono` + Cloudflare `R2`)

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

app.get("*", (c) => c.env.ASSETS.fetch(new URL("/index.html", c.req.url)));

export default app;
```

---

## 6. Native-Feeling Desktop Shell Checklist (Electron / Tauri)

### Cold Launch Speed (45% Faster)
- Bundle Electron's main process into **one single file** (zero `node_modules` stat storms at boot).
- Fire network `preconnect` before the `BrowserWindow` even exists.
- Ship only runtime dependencies in the packaged archive (`~77%` smaller `.asar` / app bundle).
- Lazy-load non-launch features (updaters, secondary trays, heavy integrations) after first paint.
- For lightweight utilities/dashboards (~20MB on disk), consider **Tauri (Rust window + OS keychain + minisign updates) + a `bun build --compile` sidecar**.

### Native UI Feel
- `cursor: default` everywhere (never pointer-hand on standard desktop buttons/menus).
- `user-select: none` on all interface chrome (allow selection only in user content/code/inputs).
- Configure `BrowserWindow` with `show: false`, matching `backgroundColor`, and reveal on `ready-to-show` (zero white flash).
- `titleBarStyle: "hiddenInset"` with explicit `-webkit-app-region: drag` regions (and `no-drag` on interactive controls).
- `vibrancy: "sidebar"` on macOS sidebars.
- `system-ui` typography at `13–14px` for dense desktop chrome; fewer web-style hover effects.
- Wire real OS native application menus and global shortcuts; follow system dark mode & accent color.
- Never steal window focus in background updates; persist and restore window bounds across launches; disable `spellcheck` on UI inputs outside prose editors.
