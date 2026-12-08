# Upstream tracking (`@pontusab`)

`pontus` tracks public engineering posts, threads, X Articles, code snippets, and prompts by **Pontus Abrahamsson ([@pontusab](https://x.com/pontusab))**.

- **Primary feed**: https://x.com/pontusab
- **Prompt catalog**: https://prompts.one-time-use.com (`tmih06/one-time-use-prompts`)
- **Last synced tweet ID**: `2129704784974524611`
- **Last synced tweet timestamp**: `2026-12-06T22:29:23.000Z`
- **Last synced `one-time-use-prompts` slugs**: `optimize-ci-speed`, `build-fast-client-react-app`, `optimize-api-database-queries`
- **Last checked**: `2026-12-08`

## Current skills in pack

- `pontus-kickoff` — Greenfield SPA & Bun/Turborepo/Next.js monorepo kickoff
- `speed-up-ci` — Sub-1-minute CI, low-value test & dead-code pruning, local git hooks & native Bun toolchain migration
- `instant-smooth-webapp` — Perceived zero-latency loading, predictive prefetch, local sync, 0-render gestures & desktop feel
- `nextjs-pagespeed` — Next.js App Router + Vercel 100 PageSpeed optimization

## Weekly sync procedure

1. Pull latest `main` in `/Users/mitchellbernstein/.gemini/antigravity/scratch/mitchellbernstein-skills`.
2. Run `python3 scripts/scan-pontus-tweets.py` to collect tweets/threads/articles newer than `Last synced tweet ID` plus any new `@pontusab` entries on `tmih06/one-time-use-prompts`.
3. Filter strictly for concrete, reusable engineering guidance (Bun, build/CI speed, React/Next.js/Vite/TanStack patterns, UI smoothness/latency, agent workflows, prompts, or config snippets). Ignore casual replies, hiring/launch promos without technical takeaways, or duplicates.
4. If actionable updates exist:
   - Fold incremental tips/benchmarks/snippets into the matching skill under `pontus/skills/<skill>/` (updating `SKILL.md` or `references/`), **or** author a new focused skill `pontus/skills/<new-skill>/SKILL.md` when `@pontusab` covers a distinct new topic.
   - Always wrap YAML frontmatter `description: "..."` in double quotes (so colons never break `npx skills add`), and validate all skills with `python3 scripts/package-claude-app-skills.py pontus /tmp/pontus-validate` (must exit 0).
   - Update `Last synced tweet ID`, `Last synced tweet timestamp`, `Last checked`, and the changelog below (and `pontus/README.md`, root `README.md`, and `catalog.yaml` if a new skill was added).
   - Commit and push cleanly to `origin main`.
   - Run `python3 scripts/install-pontus-local.py --pull` to pull `origin/main` and install into Antigravity (`~/.gemini/config/plugins/pontus`) and `~/.agents/skills/`.
5. If no new actionable engineering posts appeared since `Last synced tweet ID`, make no noisy empty commits; simply report that the pack is already up to date.

## Sync changelog

- **2026-12-08** (`2129704784974524611`): Renamed `bun-fast-ci` → `speed-up-ci` and broadened frontmatter triggers to cover CI speedup, low-value test deletion, dead-code pruning, sharding, and Bun migration.
- **2026-12-08** (`2129704784974524611`): Added two image-only `@pontusab` prompts recovered from screenshots: low-value test deletion (`2129704784974524611`) into `bun-fast-ci` and media/font/video asset weight + LCP audit (`2128423711384703020`) into `nextjs-pagespeed` and `instant-smooth-webapp`.
- **2026-12-06** (`2129704784974524611`): Weekly sync across 24 new `@pontusab` posts and 1 new `one-time-use.com` prompt (`optimize-api-database-queries`). Folded Glass (`6m30s → 50s` frontend CI) & OSS `oxlint`/`bun check`/`bun fmt` benchmarks, dead-weight pruning prompt, and Vitest 5.1 `--since-last-run` fallback into `bun-fast-ci`; added initial JS + LCP lazy-load/hover-prefetch audit prompt to `instant-smooth-webapp` and `nextjs-pagespeed`; added DB query/index audit guidance to `pontus-kickoff`.
- **2026-11-28** (`2126319519157084564`): Initial `pontus` pack (`pontus-kickoff`, `bun-fast-ci`, `instant-smooth-webapp`, `nextjs-pagespeed`) distilled from 223 timeline posts, 25 threads/code screenshots, 2 X Articles, and 2 `one-time-use.com` prompts.
