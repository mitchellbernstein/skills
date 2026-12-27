# pontus

> **Distilled adaptation — credit to the original author.** `pontus` packages engineering playbooks, prompts, benchmarks, and code patterns shared publicly by **Pontus Abrahamsson ([@pontusab](https://x.com/pontusab))** across X, [Midday](https://github.com/midday-ai/midday), Ramp Labs, and [prompts.one-time-use.com](https://prompts.one-time-use.com) into reusable agent skills for kicking off new projects or speeding up existing ones. Not affiliated with or endorsed by Pontus Abrahamsson or Ramp.

## One-liner installs

### Whole `pontus` pack (all 5 skills)

```sh
# Skills CLI (auto-detects Antigravity, Claude Code, Cursor, Codex):
npx skills add https://github.com/mitchellbernstein/skills/tree/main/pontus -g -y

# Zero-Node curl | sh (sparse-fetches only pontus/):
curl -fsSL https://raw.githubusercontent.com/mitchellbernstein/skills/main/install.sh | sh -s -- pontus

# Claude Code plugin marketplace:
claude plugin marketplace add mitchellbernstein/skills && claude plugin install pontus@mitchell-skills
```

### Individual skills (cherry-pick only what you want)

| Skill | Use it for | One-liner (`npx skills`) |
| --- | --- | --- |
| [`pontus-kickoff`](skills/pontus-kickoff/SKILL.md) | Kick off a fast client React SPA (*Vite + Rolldown + TanStack + StyleX + Redact + CI byte budgets*) or a *Bun + Turborepo + Next.js / Hyper* monorepo | `npx skills add https://github.com/mitchellbernstein/skills/tree/main/pontus --skill pontus-kickoff -g -y` |
| [`speed-up-ci`](skills/speed-up-ci/SKILL.md) | Speed up CI to `< 1 min` & hooks to `< 9s`: prune low-value tests & dead code, diff-based selection, sharding & native Bun tooling (`bun test/check/lint/fmt`) | `npx skills add https://github.com/mitchellbernstein/skills/tree/main/pontus --skill speed-up-ci -g -y` |
| [`speed-up-api`](skills/speed-up-api/SKILL.md) | Cut API p99 latency with `k6` + contract locks, N+1/index/pool optimization, `Hyper` source-owned Bun AOT APIs & Next.js `experimental.goRoutes` | `npx skills add https://github.com/mitchellbernstein/skills/tree/main/pontus --skill speed-up-api -g -y` |
| [`instant-smooth-webapp`](skills/instant-smooth-webapp/SKILL.md) | Make web & Electron/Tauri apps feel instant: `preloadable()` (`~2ms` vs `React.lazy` 300ms), `getPredictedEvents()` & `ForesightJS`, `TanStack DB` + `ElectricSQL`, 0-render drag, `Words`, Hono+R2 skew protection | `npx skills add https://github.com/mitchellbernstein/skills/tree/main/pontus --skill instant-smooth-webapp -g -y` |
| [`nextjs-pagespeed`](skills/nextjs-pagespeed/SKILL.md) | Audit and optimize Next.js App Router sites on Vercel for a real 100 Google PageSpeed score with Playwright visual design lock | `npx skills add https://github.com/mitchellbernstein/skills/tree/main/pontus --skill nextjs-pagespeed -g -y` |

Or via `curl | sh` for any single skill (or list of skills) and specific harness (`--agent claude|codex|cursor|agents|antigravity-plugin`):

```sh
curl -fsSL https://raw.githubusercontent.com/mitchellbernstein/skills/main/install.sh | sh -s -- speed-up-ci
curl -fsSL https://raw.githubusercontent.com/mitchellbernstein/skills/main/install.sh | sh -s -- --agent cursor pontus-kickoff instant-smooth-webapp
```

## Credits

| Upstream source | Author | License |
| --- | --- | --- |
| Posts, threads, code snippets & X Articles ([`@pontusab`](https://x.com/pontusab)) | Pontus Abrahamsson ([@pontusab](https://x.com/pontusab)) | MIT |
| `optimize-ci-speed`, `build-fast-client-react-app`, `optimize-api-database-queries` ([prompts.one-time-use.com](https://prompts.one-time-use.com)) | Pontus Abrahamsson ([@pontusab](https://x.com/pontusab)) | MIT |

Tracked weekly against `@pontusab`'s latest posts; see [`UPSTREAM.md`](UPSTREAM.md).
