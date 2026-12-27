---
name: nextjs-pagespeed
description: "Audits and optimizes Next.js App Router sites (especially on Vercel) to achieve a 100 Google PageSpeed Insights score without killing visual design, based on Pontus Abrahamsson's (@pontusab) Ramp Labs PageSpeed SKILL.md and Lighthouse design-lock loop. Use when investigating or fixing PageSpeed scores, Core Web Vitals, LCP, INP, CLS, render-blocking CSS/fonts, next/image sizing, RSC client boundaries, experimental.goRoutes, or caching."
---

# Next.js 100 PageSpeed — Without Killing Your Design (`@pontusab`)

Improve real-user speed and reach 100 PageSpeed on rich Next.js App Router pages (heroes, custom fonts, animations, charts, MDX, 3D scenes) without stripping away visual craft (e.g., `ramp.design`: Performance `40 → 100`, LCP `3.7s → 0.5s`, TBT `27,870ms → 30ms`, CLS `0`).

Read [references/lighthouse-design-lock.md](./references/lighthouse-design-lock.md) for `@pontusab`'s automated 3-run median `lh.sh` harness, Playwright `design-lock.spec.ts` visual regression lock (`maxDiffPixelRatio: 0.001` at `390×844` and `1440×900`), and `PERF.md` one-fix-at-a-time loop.

---

## Workflow

1. **Establish baseline + visual lock**: Record the exact route, production/preview URL (never dev-server numbers), mobile vs. desktop **3-run median** scores (`lh.sh`), gzipped/Brotli initial JS, Core Web Vitals (`LCP`, `INP`, `CLS`, `FCP`, `TTFB`), and failing audits into `PERF.md`. Snapshot key viewports with Playwright `design-lock.spec.ts` before editing so any visual drift fails immediately.
2. **Distinguish lab vs. field**: Separate single-run Lighthouse lab variance from field CrUX data; compare medians across 3 runs when verifying.
3. **Inspect the route before editing**:
   - Server vs. `"use client"` component boundaries (what ships in the client JS graph?)
   - Biggest client dependencies and non-first-paint routes/modals that can be lazy-loaded (`next/dynamic`) and prefetched on hover/intent
   - Exact LCP element and its request/render chain (is it gated behind hydration or `opacity: 0`?)
   - `next/image` `sizes`, intermediate `deviceSizes`, quality, and `priority` usage
   - Font files, weights, and `next/font` preloads
   - Render-blocking CSS and third-party scripts
   - Synchronous layout reads or scroll listeners during startup/hydration
   - Explicit dimensions and layout-shift (`CLS`) culprits
4. **Prioritize by real user impact**: Sort audits by `metricSavings.LCP + FCP + TBT` (`LCP` → `INP` → `CLS` → transferred JS/image/font bytes → cache headers).
5. **One fix at a time + design lock**: Apply one surgical change, rebuild, run `design-lock.spec.ts` and key interactions, and re-run `lh.sh`. Keep only fixes that clearly move the median or target metric without visual/functional regression; if 3 fixes fail in a row, stop guessing, inspect `lcp-phases-insight` in a trace, and re-check official framework docs.
6. **Verify build & lint**: Run `bun run build` (or `npm run build`) and `bun lint` / `npm run lint`, inspecting route First Load JS sizes in the Next.js build output.
7. **Retest the live deployment** with `pagespeedonline/v5/runPagespeed` for both `mobile` and `desktop` and record before/after medians in `PERF.md`.

**One-shot asset weight & LCP audit (`@pontusab` prompt)**:
> Find every image, font, and video we ship and record the total asset weight and LCP. Convert images to WebP or AVIF at the right sizes with srcset, lazy-load anything below the fold, preload the LCP image, and subset fonts. Verify nothing looks worse, then show a before/after table.

---

## Core Optimization Patterns

### 1. Server Components by Default
- Render landing pages, heroes, navigation shells, FAQs, MDX docs, and static diagrams on the server.
- Push `"use client"` down to the **smallest interactive leaf** (e.g., the mobile menu toggle button, not the entire `<Header />`).

### 2. Ship Native HTML & Server SVG Over Client JS
- Replace JS accordion libraries with native `<details>` and `<summary>` (zero hydration, zero bundle, built-in keyboard accessibility).
- Render static charts, sparklines, and diagrams as server-rendered `<svg>` instead of shipping a full client charting runtime when hover/zoom interactivity isn't needed.
- Use inline SVG or CSS/inline SVG data URLs for grain/grid textures to avoid extra network requests.

### 3. Protect the Hero & LCP Paint
- Never hide the hero headline or LCP element behind client hydration or start its entrance animation at `opacity: 0` (start partially visible or animate decorative surroundings separately so LCP registers on initial HTML paint).
- Decouple headline paint from heavy 3D/canvas/decorative scenes.

### 4. Configure Intermediate `next/image` Device Sizes & Qualities
Without intermediate breakpoints, a ~1,300px container often downloads a 1,920px image. Configure `next.config.ts`:
```ts
const nextConfig = {
  images: {
    qualities: [60, 75, 90],
    deviceSizes: [640, 750, 828, 960, 1080, 1200, 1280, 1440, 1600, 1920],
  },
};
```
- Pass accurate `sizes`, `width`, and `height` on every `<Image />`.
- Use higher quality (`90`) for full-bleed photography, lower (`60–75`) for thumbnails, SVG for logos/icons/diagrams, and `priority` **exclusively** on genuine above-the-fold LCP images. Downsize oversized raw source assets in `public/`.

### 5. Cut Font Cost to One Preloaded Local WOFF2
- Load fonts via `next/font/local` (or `next/font/google`), strip unused weights, and preload **only the single primary WOFF2 weight** needed above the fold (`font-display: swap` + metric-adjusted fallback to prevent CLS).

### 6. Inline Critical CSS & Modernize `browserslist`
- Enable critical CSS inlining in `next.config.ts` to remove render-blocking stylesheet round-trips on first paint (re-verify visual fidelity after Next.js version upgrades):
  ```ts
  const nextConfig = {
    experimental: {
      inlineCss: true,
    },
  };
  ```
- Align `browserslist` with your actual supported modern browsers so Next.js doesn't ship unnecessary legacy transforms/polyfills to every visitor.

### 7. Protect the Main Thread During Hydration
- In scroll-aware headers and sticky elements:
  - Attach scroll listeners with `{ passive: true }`.
  - Batch updates inside `requestAnimationFrame`, reading layout geometry **before** writing styles.
  - Defer initial geometry measurement until after initial paint.
- Isolate expensive 3D (`three.js`), editors, maps, and interactive charts to the exact route or click interaction that needs them via `next/dynamic(..., { ssr: false })`.

### 8. ISR + Immutable Asset Caching
- Serve shared marketing/content HTML from the CDN edge with Incremental Static Regeneration when freshness allows:
  ```ts
  export const revalidate = 300;
  ```
- Serve versioned static assets (fonts, images, icons, hashed bundles) with:
  ```text
  Cache-Control: public, max-age=31536000, immutable
  ```
  *(Always rename or content-hash any file served with `immutable` when its bytes change.)*
- Ensure semantic landmarks, accessible chart labels, contrast ratios, explicit media dimensions, and `@media (prefers-reduced-motion: reduce)` are intact.

### 9. Hot API / Proxy Paths in Next.js 16.5+ (`experimental.goRoutes`)
- When Next.js API routes (`route.ts`) or middleware (`proxy.ts`) become a TTFB or throughput bottleneck alongside React RSC pages, Next.js 16.5+ supports `experimental.goRoutes`: port hot handlers to `route.go` (standard `net/http` `GET`/`POST` handlers) and `proxy.go` while keeping React pages untouched, benchmarking p99 latency and req/s before/after.

---

## Guardrails

- Never claim a 100 PageSpeed score without running PageSpeed against the real deployed URL and profile.
- Never chase a lab number by breaking visual design, SEO, accessibility, or real-user INP/CLS.
- Never lazy-load above-the-fold content or the LCP image.
- Never preload non-critical assets or sprinkle permanent `will-change` across elements.
- Treat `experimental.inlineCss` and internal bundler aliases as upgrade-sensitive—document them clearly.

---

## Report Format

1. **Baseline**: URL, profile (mobile/desktop), scores, CWV metrics, and failing audits
2. **Root causes**: Backed by exact `file:line` or network/trace evidence
3. **Changes applied**: Ordered by expected impact, with files modified and trade-offs
4. **Verification**: Build/lint status + Next.js route bundle delta + before/after PageSpeed results (clearly separating measured runs from estimates before deploy)
