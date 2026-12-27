# Lighthouse 100 + Visual Design Lock Prompt (`@pontusab`)

Verbatim workflow from `@pontusab` (`2026-12-19`) for taking any production Next.js or web site to **Lighthouse Performance 100** (mobile and desktop medians) with zero visual regressions (e.g., `ramp.design`: Performance `40 → 100`, LCP `3.7s → 0.5s`, TBT `27,870ms → 30ms`, CLS `0`).

---

## Prompt Template

```text
# Get this site to Lighthouse Performance 100 without changing how it looks

Site: <deployed URL, or build + serve commands>
Key pages: <paths>
Interactions that must keep working: <e.g. nav menu, signup form, checkout>

The goal is a Lighthouse Performance score of 100 on both mobile and desktop, as the
median of 3 runs against a production build or the deployed URL (dev-server numbers
are meaningless). The design is signed off, so the site must look and behave exactly
as it does now: a faster site that looks different is a failure. Accessibility, Best
Practices and SEO scores must not drop. Keep going until both medians are 100 or
everything left needs my decision.
```

---

## 1. Setup: 3-Run Median Speed Check (`lh.sh`)

Needs Node, `jq`, and Chrome:

```bash
#!/usr/bin/env bash
set -e; URL=$1; mkdir -p .lh
for f in mobile desktop; do
  for i in 1 2 3; do
    npx -y lighthouse@latest "$URL" --only-categories=performance --quiet \
      --chrome-flags="--headless=new" --output=json --output-path=.lh/$f-$i.json \
      $([ $f = desktop ] && echo --preset=desktop)
  done
  echo "$f median: $(for i in 1 2 3; do jq '.categories.performance.score*100|round' .lh/$f-$i.json; done | sort -n | sed -n 2p)"
done
echo "--- mobile fixes, biggest first ---"
jq -r '[.audits[] | select(.score!=null and .score<1 and .metricSavings!=null)]
  | sort_by(-((.metricSavings.LCP//0)+(.metricSavings.FCP//0)+(.metricSavings.TBT//0)))
  | .[] | "\(.id) \(.metricSavings) \(.title)"' .lh/mobile-3.json
```

---

## 2. Setup: Visual Design Lock (`design-lock.spec.ts`)

Install Playwright (`npm i -D @playwright/test && npx playwright install chromium`) and put every key page in `PAGES`:

```ts
import { test, expect } from "@playwright/test";

test.use({ baseURL: process.env.URL });
const PAGES = ["/"];
const VIEWPORTS = [
  { width: 390, height: 844 },
  { width: 1440, height: 900 },
];

for (const path of PAGES) {
  for (const vp of VIEWPORTS) {
    test(`${path} @ ${vp.width}`, async ({ page }) => {
      await page.setViewportSize(vp);
      await page.goto(path, { waitUntil: "networkidle" });
      // Scroll to trigger lazy content, then wait for fonts and images.
      await page.evaluate(async () => {
        for (let y = 0; y < document.body.scrollHeight; y += 400) {
          window.scrollTo(0, y);
          await new Promise((r) => setTimeout(r, 100));
        }
        window.scrollTo(0, 0);
        await document.fonts.ready;
        await Promise.all(
          [...document.images].map((i) =>
            i.complete ? 0 : new Promise((r) => { i.onload = i.onerror = r; }),
          ),
        );
      });
      await expect(page).toHaveScreenshot({
        fullPage: true,
        animations: "disabled",
        maxDiffPixelRatio: 0.001,
      });
    });
  }
}
```

### Before Changing Anything
- Record baseline: `URL=<url> npx playwright test design-lock.spec.ts --update-snapshots`, then re-run without the flag. If it fails on the unchanged site, mask only non-deterministic elements (carousel, video, date), note it, and re-record.
- Commit the baseline. From here on it is fixed: never update, loosen, or delete it. A failing lock means your change altered the design.
- Run one full Lighthouse report (all categories) and `./lh.sh <url>`, and save both results at the top of `PERF.md`.

---

## 3. Research, Loop & Constraints

- **Research the stack**: Inspect exact framework/platform versions from the lockfile/config, read official performance docs for that exact version, and note what applies in `PERF.md` with links. Prefer built-in framework options over hand-written workarounds.
- **One-fix-at-a-time loop**:
  1. Run `./lh.sh <url>`, take the top item, and read its `details` in `.lh/mobile-3.json`.
  2. Apply **one fix** and rebuild.
  3. Run `design-lock.spec.ts` and check the listed interactive flows. If either fails, fix or revert.
  4. Run `./lh.sh` again. Keep the fix if the median score or targeted metric improved and nothing regressed; commit as `perf: <fix> (mobile 74->88)`. Otherwise revert. Log every attempt in `PERF.md`.
  5. If **three fixes in a row fail**, stop guessing: record a trace, read `lcp-phases-insight`, re-check official docs, and change approach.
- **Constraints**:
  - Zero visible changes (fonts, colors, spacing, copy, images, animations, features stay identical).
  - Self-hosting, subsetting, and preloading the same fonts is allowed with fallback metric overrides so nothing shifts.
  - Recompressing images to AVIF/WebP at the same displayed size is allowed if the design lock passes.
  - Never detect Lighthouse user-agent or hold content back until after measurement.
  - Ask the user before delaying third-party scripts if it changes what analytics/consent records, and before major-version upgrades.
- **Finish**:
  - Verify live PageSpeed API for both strategies when deployed:
    ```bash
    curl -s "https://www.googleapis.com/pagespeedonline/v5/runPagespeed?url=$URL&strategy=mobile" | jq '.lighthouseResult.categories.performance.score'
    ```
  - End `PERF.md` with before/after scores, every kept fix and its gain, anything masked in the design lock, and any open blockers.
