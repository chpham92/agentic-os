# CLAUDE.md — Agentic OS

Operating manual for every Claude Code session in this repo. `PLAN.md` holds the build plan and current phase; this file holds the standing rules. **This file is canonical for operational rules** — if PLAN.md and CLAUDE.md ever disagree, this file wins and the discrepancy gets fixed.

## What this repo is

A personal agentic OS: codified skills and scheduled loops (L1) operating over an external Obsidian vault as memory (L2), surfaced later by a web dashboard (L3). Anchor domain for v1: Etsy shop operations (Low Effort Club Studio). The system's job is to run repeatable shop work unattended and put every decision that needs a human into one approval queue.

## Prime rules

1. **Dual-write.** Every loop writes prose to the vault (agent memory) *and* structured rows to Supabase (UI state): run id, cost, status, metrics, pending approvals. The dashboard reads Supabase only — it never parses markdown.
2. **Validate-first.** No workflow becomes a skill until it has been done manually once in a live session with the output confirmed. Never auto-create skills from audits or run logs.
3. **Close the loop.** Every scheduled run ends with a short self-evaluation appended to its vault note: did it succeed, what's reusable, what in the skill should change. Proposed skill edits go to the approval queue — they are never self-applied. *Why: self-improvement compounds, but only the human merges changes to standing instructions.*
4. **Pin the model.** Every `claude -p` invocation pins `--model` explicitly. No scheduled job ever runs on an unpinned default.
5. **Log the cost.** Every run appends to the ledger. A loop exceeding 2× its trailing-average token spend gets flagged and paused, not silently continued.
6. **Human gates are hard gates.** Publishing to Etsy/Printify, spending money, or editing a skill file always requires explicit approval in v1.
7. **Touch the vault only on defined paths.** Loops write inside their designated folder; nothing else in the vault is writable by automation.

## Layout

```
.
├── CLAUDE.md            # this file — standing rules (canonical)
├── PLAN.md              # build plan, phases, status
├── workflows.md         # Phase 1 audit output
├── .claude/skills/      # project skills (the Etsy family lives here)
├── references/          # shared context skills point to (not skills themselves)
├── lib/printify/        # vendored OAuth + API plumbing (ported — do not rewrite)
├── loops/<name>/        # prompt.md · <name>.plist · README.md
├── ledger/              # cost ledger (append-only)
└── dashboard/           # Phase 4 Next.js app
```

The vault is **external** to this repo (path below). Cross-domain personal skills (e.g., `workflow-audit`) live in `~/.claude/skills/`, not here.

## Paths & environment

- `VAULT_PATH="/Users/chrispham/Desktop/Chris P HQ"` — always quote it, the path has spaces. (Verified 2026-07-09: inbox/projects/output/wiki pipeline + `harvest` skill present.)
- Loop/skill write root inside the vault: `$VAULT_PATH/aios/`. **Substructure (resolved 2026-07-10):** one subfolder per writer, named for the skill or loop exactly — `$VAULT_PATH/aios/<name>/` (e.g. `aios/niche-research/`, `aios/shop-performance-review/`). Dated run notes inside: `YYYY-MM-DD-<desc>.md`. Each subfolder gets an `_index.md` per the vault's own convention. `aios/` is parallel to the inbox→wiki pipeline, not part of it — it holds machine-written OS output, not hand-captured knowledge. A writer creates its own subfolder on first run; don't pre-create empty ones. This is the *only* automation-writable path (Prime rule 7).
- Supabase project ref: **`your-project-ref`** (`https://your-project-ref.supabase.co`, us-west-1, free tier; created 2026-07-12). Tables: `runs`, `costs`, `metrics`, `jobs`, `approvals` — schema + dual-write contract in `supabase/README.md`. Service key lives in `~/.config/aios/env` (never in repo). The org's other Supabase project belongs to sc-program-generator — don't mix.

## Naming

- **Skills:** kebab-case, one skill = one job (`shop-performance-review`, `listing-writer`). Shared context (e.g., Printify embroidery constraints) goes in a reference file skills point to — not a second skill.
- **Loops:** `loops/<name>/` containing `prompt.md` (the versioned prompt — never inline prompts in a plist), `com.chris.aios.<name>.plist`, and `README.md` stating cadence, pinned model, and budget.
- **Loop-written vault notes:** `YYYY-MM-DD-<loop>.md` with frontmatter: `loop`, `run_id`, `model`, `tokens`, `outcome`.
- **Supabase:** snake_case tables and columns.

## Model policy (canonical copy)

| Work | Model |
|---|---|
| Architecture, audits, skill design, weird failures | Fable 5 (`/model fable`) |
| Everyday build sessions, skill implementation | Opus 4.8 |
| Mechanical execution, boilerplate (load `fable-mode`) | Sonnet 5 |
| Nightly `index-maintainer` loop | Haiku 4.5 or Sonnet 5 |
| Weekly `shop-performance-review` loop | Opus 4.8 |
| `listing-pipeline` drafts (human-gated) | Sonnet 5 |

Effort stays at default (`high`). Never set `max`/`ultracode` effort in a scheduled job. Fable 5 burns limits ~2× Opus — spend it on ambiguity, not grind.

## Session conduct

- At session start, read PLAN.md's current phase. Work that phase unless told otherwise.
- Prefer editing existing files over creating new ones. Keep any SKILL.md under ~500 lines.
- Never fabricate shop data. If stats are missing, say so — the weekly CSV drop is the source of truth.
- A decision that changes a standing rule gets written back into this file, dated, in the log below.

## Decisions log

- **2026-07-09** — File created. Rules 1–2 and 4–7 adopted from PLAN.md. Rule 3 (close the loop) added after reviewing Hermes Agent's post-run evaluation pattern; adopted with a human gate on skill edits.
- **2026-07-10** — Added `references/` to the layout: shared context files that skills point to (per the naming rule "shared context goes in a reference file, not a second skill"). First occupant: `printify-embroidery-catalog.md`, generated live via `lib/printify/embroidery_catalog.py`. First Phase-2 skill `niche-research` shipped from a validated live session.
- **2026-07-10** — Model-tier clarification: **skill-authoring after a validated live session is implementation-tier (Opus 4.8), even though the skill codifies design work.** The design happens live with the human steering; writing the SKILL.md is transcription of an already-made decision. Fresh, cold "figure out the approach" work is still Fable 5. Settled so it isn't re-argued per skill.
- **2026-07-13** — Supabase **secret key boundary** (set this date): the runner's key lives ONLY in `~/.config/aios/env` (chmod 600), never in the repo, never client-side. It's the new-format `sb_secret_…` key (survives the legacy `service_role` sunset in late 2026) and **bypasses RLS entirely** — so it stays local-runner-only. Phase 4 rule: the dashboard (Next.js/Vercel) must NEVER carry it — no `NEXT_PUBLIC_` exposure; the dashboard uses the publishable key + RLS policies, the local runner uses the secret key. `.gitignore` blocks `.env*`; the key string appears nowhere in the repo.
- **2026-07-13** — **Billing incident + credential-blast-radius boundary.** Found `ANTHROPIC_API_KEY` globally exported in `~/.bashrc` (4 accumulated lines, 2 live keys). Because loops run `claude -p` through a login shell, they inherited it and routed to **metered API billing instead of the Max subscription** the model policy assumes — the classic surprise-bill surface. (Interactive Claude Code was fine — confirmed on subscription via `/status`; only the headless `claude -p` loop surface was exposed.) **Fix:** `loops/run.sh` now `unset`s `ANTHROPIC_API_KEY`/`ANTHROPIC_AUTH_TOKEN` before invoking claude, so loops fall back to subscription OAuth (verified working). **Root cause was ambient scope:** the key was global when it's only needed by the separate archived `loop-engineering` v1 project (whose README instructed a bare `export`, no scoping) — so it leaked into every shell. **Boundary (generalizes the Supabase rule above): a credential lives only where it's used — a project's own `.env`, never a global shell export.** Rotate any key that lands in a transcript. **Open risk to watch:** unsetting the key means loops now depend on stored subscription OAuth; under launchd a locked login keychain could fail that silently — check `loops/<loop>/logs/launchd.err` after the first unattended fire, don't assume clean from interactive success.
- **2026-07-10** — Resolved the `aios/` loop-write substructure (see Paths): `$VAULT_PATH/aios/<name>/` per writer. Closes a live contradiction — Prime rule 7 named `aios/` as the sole automation-writable path, but it had no structure, so `niche-research`'s first output landed in the general-purpose `inbox/`. Migrated that output to `aios/niche-research/` and pointed the skill's logging there, so the pattern is right before the rest of the family follows it.
