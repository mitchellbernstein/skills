# pontus

> **Distilled adaptation — credit to the original author.** `pontus` packages engineering playbooks, prompts, benchmarks, and code patterns shared publicly by **Pontus Abrahamsson ([@pontusab](https://x.com/pontusab))** across X, [Midday](https://github.com/midday-ai/midday), Ramp Labs, and [prompts.one-time-use.com](https://prompts.one-time-use.com) into reusable agent skills for kicking off new projects or speeding up existing ones. Not affiliated with or endorsed by Pontus Abrahamsson or Ramp.

## Included skills

| Skill | Use it for |
| --- | --- |
| [`pontus-kickoff`](skills/pontus-kickoff/SKILL.md) | Kick off a fast client-rendered React SPA (*Vite + Rolldown + TanStack Router/Query + StyleX + Redact + Brotli CI byte budgets*) or a full-stack *Bun + Turborepo + Next.js* monorepo with `bunfig.toml`, `lefthook`, and `AGENTS.md` guardrails. |
| [`bun-fast-ci`](skills/bun-fast-ci/SKILL.md) | Migrate JS/TS repos to native Bun (`bun test`, `bun check`, `bun lint`, `bun fmt`, isolated `bunfig.toml`, 30+ npm package replacements), `TimeSequencer` shard balancing, `bun test --changed`, and `< 9s` git hooks for sub-1-minute CI. |
| [`instant-smooth-webapp`](skills/instant-smooth-webapp/SKILL.md) | Make web and Electron/Tauri apps feel instant and fluid: `preloadable()` skipping `React.lazy`'s 300ms delay, `getPredictedEvents()` & `ForesightJS` pre-hover route preloading, `TanStack DB` + `ElectricSQL` live optimistic sync, zero-render drag gestures, `Words` streaming markdown, `Cmd+K`/composer/hotkey UX, and 20-line Hono+R2 skew protection. |
| [`nextjs-pagespeed`](skills/nextjs-pagespeed/SKILL.md) | Audit and optimize Next.js App Router sites on Vercel for a real 100 Google PageSpeed score without sacrificing visual design. |

## Install

### Claude Code / Claude app

```sh
claude plugin marketplace add mitchellbernstein/skills
claude plugin install pontus@mitchell-skills
```

### Codex, Cursor, Antigravity, or `~/.agents/skills`

Sparse-checkout only `pontus/` and copy its skills into your agent's skill directory:

```sh
git clone --filter=blob:none --sparse https://github.com/mitchellbernstein/skills.git
cd skills
git sparse-checkout set pontus
cp -R pontus/skills/* ~/.agents/skills/
# or ~/.codex/skills/ , ~/.cursor/skills/ , ~/.claude/skills/
```

For Antigravity as a single toggleable plugin bundle:

```sh
cp -R pontus ~/.gemini/config/plugins/pontus
```

## Credits

| Upstream source | Author | License |
| --- | --- | --- |
| Posts, threads, code snippets & X Articles ([`@pontusab`](https://x.com/pontusab)) | Pontus Abrahamsson ([@pontusab](https://x.com/pontusab)) | MIT |
| `optimize-ci-speed` & `build-fast-client-react-app` ([prompts.one-time-use.com](https://prompts.one-time-use.com)) | Pontus Abrahamsson ([@pontusab](https://x.com/pontusab)) | MIT |

Tracked weekly against `@pontusab`'s latest posts; see [`UPSTREAM.md`](UPSTREAM.md).
