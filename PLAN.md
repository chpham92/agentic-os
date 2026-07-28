# Agentic OS — Build Plan (v1)

- **Owner:** Chris
- **Date:** 2026-07-09
- **Status:** Phases 0–3 complete (2026-07-13). The OS runs end-to-end from the terminal: 5 validated Etsy skills + 3 scheduled loops over the vault + Supabase, dual-writing (service key set, dual-write verified live). Phase 4 architecture designed 2026-07-13 (Fable) — contract in `dashboard/README.md`; implementation next (Opus 4.8). Pending arming step: `loops/install.sh load` (Chris running manual for now).
- **Source concept:** [Agentic OS setup (Chase AI summary)](https://github.com/tim-kaa-py/ai-wiki/blob/main/summaries/2026-06-25_chase-ai_agentic-os-setup-10x-claude-code.md)

---

## What this is

A ground-up rebuild of a personal agentic OS on Claude Code, in four levels: **L1** codified skills + loops, **L2** a navigable memory structure (the existing Obsidian vault, retrofitted), **L3** a web dashboard, **L4** distribution. v1 ships through L3. Levels 1–2 carry ~90% of the value; the dashboard is the reward for building them properly, not the starting point.

Everything is rebuilt fresh **except the Obsidian vault**, which is retrofitted in place.

## Standing decisions

1. **Fresh rebuild, one exception.** New repo, new skills, new loop architecture. The Printify OAuth/API plumbing from `mockup-engine` is ported as a vendored library — rebuilding working OAuth teaches nothing.
2. **Vault stays, gains a read path.** The four-stage pipeline and `harvest` command already handle raw→wiki synthesis (the write path). Retrofit: vault-root `CLAUDE.md` with conventions and navigation patterns, `index.md` in every folder, structure proposed by Claude after reading the vault. Don't cargo-cult the reference folder names — the map and index files are what matter. A clear map is a token-cost lever, not tidiness.
3. **Etsy shop ops is the anchor domain** for the first workflow audit and skill family.
4. **Loop architecture is boring on purpose.** No custom orchestration, no local-LLM routing. A loop = a schedule (launchd) firing headless `claude -p` with a skill, the vault as state. v1 of loop-engineering proved the concept; v2 deletes the machinery.
5. **Dual-write rule (the integration contract).** Every loop writes prose to the vault (agent memory) *and* structured rows to Supabase (UI state): run id, cost, status, metrics, pending approvals. The dashboard reads Supabase only — it never parses markdown.
6. **Stack:** Next.js + Supabase, deployed on Vercel. Loop execution stays local (Mac + launchd) in v1.
7. **Cost ledger from day one.** Carried over from loop-engineering v1 — the one component that fully earned its keep.
8. **L4 (distribution) is parked** for v1.

## Model policy (Claude Code)

Fable 5 consumes plan limits roughly 2× as fast as Opus 4.8, so spend it where ambiguity and architecture live and route grind work down. Pin the model explicitly in every scheduled command — a loop must never silently run at Fable burn rates.

| Work | Model | Why |
|---|---|---|
| Architecture, audits, skill *design*, debugging weird failures | Fable 5 (`/model fable`) | Investigates before acting, verifies its own work; where the 2× cost pays for itself |
| Everyday build sessions, skill *implementation* | Opus 4.8 (default) | One-shots well-scoped work at half the burn |
| Mechanical execution, boilerplate, file grinds | Sonnet 5 | Routine work; load `fable-mode` skill to keep working discipline |
| Nightly index-maintainer loop | Haiku 4.5 or Sonnet 5 | Mechanical; runs 365×/yr, cost dominates |
| Weekly shop-performance-review loop | Opus 4.8 | Real judgment, but only 52×/yr |
| Listing-pipeline loop | Sonnet 5 draft → human gate | Output is human-reviewed anyway |

Effort stays at the default (`high`) for scheduled jobs; never stack `max`/`ultracode` effort on grind or loop work. `opusplan` is the built-in hybrid alias (Opus plans, Sonnet executes) if auto-switching is ever wanted mid-session.

---

## Phase 0 — Repo & ground rules (half a day)

**Goal:** a clean home with the OS's own operating manual.

- [x] Create repo (`agentic-os` or similar) with `PLAN.md` (this file) at root. *(2026-07-09: `~/Projects/agentic-os`)*
- [x] Write root `CLAUDE.md`: naming conventions, directory layout, where outputs go, budget rules, the dual-write rule, the model policy table above. *(VAULT_PATH resolved to `~/Desktop/Chris P HQ`; Supabase ref still TODO by design)*
- [x] Set up the cost ledger (append-only file or Supabase table; loops write to it). *(file: `ledger/ledger.jsonl`, schema in `ledger/README.md`)*
- [x] Vendor Printify OAuth plumbing from `mockup-engine` into `lib/printify/`. Smoke-test with a dry run. *(6/6 checks incl. live read-only shops call — shop 26220914 verified)*
- [x] Install `workflow-audit` skill (personal scope: `~/.claude/skills/workflow-audit/` — it will be reused for other domains). *(from `~/Downloads/workflow-audit.skill`)*

**Done when:** a fresh Claude Code session in the repo can explain the OS's rules from `CLAUDE.md` alone, and a Printify dry-run passes.

## Phase 1 — Workflow audit, Etsy anchor (2–3 days)

**Goal:** a scored, evidence-based queue of what to codify — plus the vault retrofit.

- [x] Run the `workflow-audit` skill on the Etsy domain (all three passes: session mining of the last 10–20 sessions, brain-dump interview, calendar walk). Output: `workflows.md` at repo root. *(2026-07-10: session mining came up empty — no real Etsy session history exists on this machine, the research/design work happens in claude.ai's browser, not Claude Code. Interview + calendar walk carried the audit.)*
- [x] Expected pipeline to be confirmed by evidence, not assumed: niche/breed research → design brief under Printify embroidery constraints → mockups → listing copy → publish → Pinterest → weekly performance review. *(Confirmed with two corrections: Pinterest is automated via Alura, not a manual step; and the "30-day protocol" this line originally referenced was a phantom — struck 2026-07-11, Chris didn't recognize it. See workflows.md Conflicts.)*
- [x] Decide the shop-stats data source. *(2026-07-10: hybrid weekly drop, not a single CSV. Etsy's native free export — Shop Manager → Settings → Options → Download Data → Orders — gives structured Orders/Order Items CSVs for sales/revenue; no Alura upgrade needed. Etsy's Stats page (visits/views/conversion rate) has no CSV export at any subscription tier, so that half stays a screenshot into the same watched-folder drop, same motion as the existing Alura habit. `shop-performance-review` reads the CSV structurally and the screenshot for traffic. Etsy API remains parked as a future upgrade.)*
- [x] Vault retrofit: have Claude read the vault and propose the structure; add vault-root `CLAUDE.md`; generate `index.md` per folder. *(2026-07-10: existing inbox/projects/output/wiki pipeline confirmed sound, kept as-is — no cargo-cult folder changes needed. Refreshed all `_index.md` contents lists (they said "(empty)" despite real files), added a missing one for `Clippings/`, added a Navigation patterns section to the vault-root `CLAUDE.md`. Also caught and fixed a stale project note: `projects/hybrid-loop-engineering.md` still described "design phase" when that project had actually shipped and been superseded — moved it to `output/` with corrected status, added `projects/agentic-os.md` as the current active-project note.)*

**Done when:** `workflows.md` has a ranked queue of 3–5 candidates with validate-first steps, and Claude Code can answer "where do I find X in the vault?" by walking indexes instead of grepping blind.

## Phase 2 — Skill family, rebuilt (1–2 weeks)

**Goal:** a coherent set of Etsy skills with shared conventions and explicit I/O contracts, so loops can chain them.

- [ ] For each queued candidate, follow validate-first: do the task manually once with Claude in a session, confirm the output, then convert that session into the skill.
- [ ] Expected set (adjust to audit results): `niche-research` ✅, `design-brief-generation` ✅ (embroidery constraints codified as the governing standard), `mockup-generation` ✅, `shop-performance-review` ✅, `listing-writer` v2 (last remaining).
  - [x] **`niche-research`** — built 2026-07-10 from a validated live session (`.claude/skills/niche-research/`). Crosses Alura demand data against the live Printify embroidery catalog (`references/printify-embroidery-catalog.md`, generated by `lib/printify/embroidery_catalog.py`). Validated: surfaced husky-hat (a Tier-1 win the old breed→shirt process missed), flagged shih-tzu softening, killed a quarter-zip guess on the data. Build order: niche-research → design-brief → shop-performance-review → mockup → listing-publish.
  - [x] **`design-brief-generation`** — built 2026-07-10 from a validated live session (`.claude/skills/design-brief-generation/`). Codified the embroidery constraints as a shared governing standard (`references/embroidery-constraints.md`, from the Printify Embroidery Guidelines PDF: 15-color palette, ≤6/design, bold/flat/transparent). Produces an embroidery-safe concept + a Nano Banana/Firefly prompt. Validated: husky-hat design came out embroidery-safe first try. Baked in the three real iteration-killers Chris named — model ignoring the color spec (verify output), cartoony vs realistic (breed-accurate palette up front, e.g. corgi orange→old gold), and wanting other angles (offer 2–3 concepts) — plus the sticker-border prompt fix.
  - [x] **`mockup-generation`** — built 2026-07-11 from a validated live session (`.claude/skills/mockup-generation/`). Scoped as prompt-and-checklist partner, NOT a compositor (an engine-composite approach using `mockup-engine/render.py` was tried and rejected — zero distortion but looked pasted-on; `mockup-engine` not vendored). The validated method: make the thread-textured `emb.png` once, then feed it as a *reference image* with a *placement* prompt ("add this embroidery to the center, don't make it too big") — reframes redraw→place, keeping the design faithful. Codified Chris's prompt library (`references/mockup-prompt-library.md`), placement rules (hats centered / shirts left-chest), the offered-colors-only rule (pull real variants from `lib/printify`, never render an unsold color), and a 6-mockup coverage checklist. Optional batch mode via the image MCP (`nano_banana_pro`, same Nano Banana model) with `emb.png` as reference — validated on black + khaki dad hats, batched two at once; degrades to plain Gemini when credits run out.
  - [x] **`shop-performance-review`** — built 2026-07-11 from a validated live session (`.claude/skills/shop-performance-review/`). Stitches Orders CSV + Stats screenshot + Ads screenshots into the picture no single dashboard shows: integrated P&L and per-listing ad ROAS triage. Validated on real June data — surfaced that June was ~break-even/loss after discounts (6/6 orders ~21% off) + ad spend ($127.69 @ ROAS 1.4) + fees + est. COGS, and that the America-250 hat ate 54% of the ad budget at ROAS 1.06 while the ROAS-8 Corgi hat was starved. Encoded the CSV↔Stats reconciliation rule (Etsy "Revenue" = Σ(value−discount), never ties to CSV counts), COGS-from-Printify (`lib/printify`, estimate+flag if unmapped), and report-and-flag (money is a human gate). First review: `aios/shop-performance-review/2026-06-review.md`. The "30-day protocol" the plan referenced was struck as a phantom (Chris didn't recognize it).
  - [x] **`listing-writer`** — built 2026-07-11 from a validated live session (`.claude/skills/listing-writer/`). Paste-ready Etsy copy (title/description/13 tags) in Chris's voice. The v1 defect (tags >20 chars) is fixed by making the 13-tag/≤20-char rule a **mechanical count**, not an instruction the model self-checks — validated: husky-hat tags passed a real character gate. Learned from Chris's real listings: don't list colors in the description (color-chart image handles it), no sizing text (size-chart image handles it), and the "6 photos" are ~4 mockups + 2 charts (noted in `mockup-generation` too). Copy: `aios/listing-writer/2026-07-11-husky-hat.md`.
- [x] Every skill logs each run to the vault — established `aios/<skill>/` per-skill folders with `_index.md`; all four validated runs logged there (husky-hat threads through niche→design→mockup→listing; June review).
- [~] Retire the old `etsy-listing-writer` user skill once v2 works. New `listing-writer` declares itself the replacement and is project-scoped. **Pending Chris action:** the old one is a bundled `anthropic-skills:etsy-listing-writer` (can't be force-deleted from the repo) — disable it in the skills/plugin UI to fully remove the trigger collision.

**Done when:** each skill runs clean end-to-end from a one-line trigger, and a second skill can consume the first skill's output without manual glue. **✅ Met 2026-07-11** — the husky hat flowed niche-research → design-brief → mockup → listing-writer, each consuming the prior's output (breed×blueprint → design+emb.png → mockups → copy). Phase 2 complete; only the v1 skill-disable is a pending manual step.

## Phase 3 — Automations → loops (1 week)

**Goal:** the promotion path — skill → scheduled automation → self-improving loop — running unattended.

**Model split for this phase (2026-07-12, from Chris's planning chat) — ⚠️ REMIND CHRIS TO SWITCH MODELS AT EACH TRANSITION, he asked not to be allowed to forget:**
1. ✅ Schema + runner *architecture* → **Fable 5** (done 2026-07-12: Supabase project `your-project-ref` live with the five tables applied; runner contract in `loops/README.md`; schema contract in `supabase/README.md`).
2. ⏭️ `run.sh`, plists, loop prompt files → **Opus 4.8** (mechanical, implement from `loops/README.md`).
3. The loops themselves run on their own pinned models per the policy table (Haiku nightly / Opus weekly / Sonnet listing-pipeline) — pinned in `loops/<name>/model` files, so no session switching involved (Prime rule 4).

- [x] Runner pattern: launchd plists firing `claude -p "<task>" --model <pinned>` in the repo. Keep each job's prompt in a versioned file, not inline in the plist. *(Designed 2026-07-12 (Fable), implemented + validated 2026-07-12 (Opus). `loops/run.sh` (bash orchestrator) + `loops/report.py` (python3 stdlib bookkeeping brain). Real index-maintainer runs against the live vault caught 4 bugs — SEQ, cost-guard-on-cache-inflated-tokens (→ cost_usd + $0.10 floor), a NameError, and a dual-write integrity hole (now verifies the note is FRESH, not just present). Prompts in versioned `prompt.md`, models in `model` files (Prime rule 4).)*
- [x] Loop 1 — **index-maintainer** (nightly 02:30, Haiku): regenerate stale `_index.md` files; log run + cost. *(Built + validated live — its first real run even caught+removed a duplicate entry in `aios/_index.md`. Scoped to touch ONLY `_index.md` files. ~$0.11–0.15/run.)*
- [x] Loop 2 — **shop-performance-review** (weekly Mon 07:00, Opus 4.8): ingest the CSV drop → write review note → flag decisions → metrics rows to Supabase. *(Built + validated live 2026-07-13. Wraps the validated skill, reads `~/Desktop/Etsy/`. Its run correctly wrote "no new drop; skipped" — only already-reviewed June data present — proving both the drop-path fix and the no-fabrication rule holding autonomously. Fixed a prompt path bug (`../../Etsy` → absolute) found in this run.)*
- [x] Loop 3 — **listing-pipeline** (on-demand, Sonnet 5): draft listing from a queued design → *human gate* → publish via Printify lib. *(Built + validated live 2026-07-13 on the husky hat: drafted via listing-writer, wrote a `publish_listing` approval (13 tags all ≤20 chars, 101-char title), and PUBLISHED NOTHING — the human gate held (Prime rule 6). Publish-on-approval is wired in Phase 4.)*
- [x] Enforce the dual-write rule in all three; verify rows land in Supabase and prose lands in the vault. *(Vault + ledger verified live on all three. Supabase side spools offline until the service key is set — **pending Chris: copy service_role key into `~/.config/aios/env`**, then any run's `report.py flush` uploads the backlog.)*

**Done when:** all three loops have run unattended at least once, costs appear in the ledger, and the OS is fully usable from the terminal with no dashboard. **✅ MET 2026-07-13** — all three ran `ok` (index-maintainer ×3, listing-pipeline, shop-performance-review), costs in the ledger, OS fully usable from the terminal. Two arming steps remain for Chris: add the Supabase service key, and `loops/install.sh load` to start the launchd schedules. Phase 3 complete.

## Phase 4 — Web dashboard (2–3 weeks)

**Goal:** the L3 wrapper — visibility and control, not new capability.

**Model split for this phase (same pattern as Phase 3) — ⚠️ REMIND CHRIS TO SWITCH MODELS AT EACH TRANSITION, he asked not to be allowed to forget:**
1. ✅ Architecture → **Fable 5** (done 2026-07-13: full contract in `dashboard/README.md` — poller shape, migration 0002 policy spec, page map, build order).
2. ⏭️ Implementation (migration 0002, `poller.py`, `run.sh` args, Next.js scaffold + pages, Vercel deploy) → **Opus 4.8**, working from `dashboard/README.md`. UI grind can drop to Sonnet 5 with `fable-mode` loaded.

- [x] ~~Design language decision~~ + architecture: MainLoop OS process-table metaphor (Chris chose 2026-07-13); Next.js + Supabase on Vercel; `frontend-design` skill for the UI. *(Contract: `dashboard/README.md`.)*
- [x] The architectural wrinkle resolved: `claude -p` lives on the Mac, not Vercel → **launchd-interval poller** (`loops/poller.py`, 60s tick, `--once` for manual mode), NOT a resident daemon or local API route. Dashboard buttons insert `jobs`; poller claims via `claim_next_job()` and actions approved approvals. Dashboard and Mac never talk directly — Supabase is the sole rendezvous.
- [x] Migration 0002: narrow RLS policies + `decide_approval()` RPC + revoke `claim_next_job()` from client roles. *(Applied 2026-07-13; advisor-clean except the by-design "authenticated can call decide_approval" WARN. Also caught: Supabase default-privileges auto-grants anon EXECUTE, so `revoke from public` needed an explicit anon revoke too.)* **Chris still to do:** create the single Auth user + disable signups (Authentication → Providers/settings) — account creation stays on his side.
- [x] `loops/poller.py` + `com.chris.aios.poller.plist` (60s StartInterval; installed by `install.sh`) + `run.sh <loop> [triggered_by] [job_id]`. **Jobs path verified live end-to-end** (dashboard job → claim RPC → run.sh → dual-write trace with `triggered_by=dashboard`).
- [x] `publish_listing` action — **validate-first manual publish done 2026-07-14** (husky dad hat → Etsy 4538085504, $34.99), then codified as `loops/publish_listing.py` + wired into the poller. It caught a live-shop bug the design never anticipated: `publish.json` pushes the *Printify product*, not the approval payload, and the two were unsynced — a spec-built action would have published "…(DRAFT v2 — scale 0.45)" at $47.71 with 3 tags. Note this path does NOT use `lib/printify` (that library creates *new* products + standalone Etsy drafts; the real flow updates an existing draft and publishes via Printify's native Etsy link). Details: CLAUDE.md 2026-07-14.
- [x] v1 scope built: `/` process table + trigger buttons · `/approvals` inbox · `/runs` history · `/costs` chart · `/kpis`. Next.js App Router + `@supabase/ssr`, single-user auth middleware, process-table aesthetic. `next build` green; login + middleware-guard verified in-browser. *(Authenticated-page visual QA pending the Auth user.)*
- [x] Nothing in the dashboard that isn't already in Supabase — every page reads the five tables only.
- [x] ~~**Deploy:** Vercel~~ — **dropped 2026-07-14, deliberately.** The dashboard is local-only: `com.chris.aios.dashboard` (launchd, KeepAlive) serving the production build at http://localhost:3001, bound to `127.0.0.1`. Vercel only bought access from away-from-the-Mac (the poller has to be local anyway); Chris doesn't want that, so it was public surface for zero gain. Auth+RLS stay — they protect the internet-facing Supabase API, not the UI. See CLAUDE.md 2026-07-14.
- [x] **Done-when trace #2 verified live 2026-07-14:** clicked ▸ run in the dashboard → RLS-checked `jobs` insert → poller claimed via RPC → `run.sh` → `2026-07-14-index-maintainer-01` `ok` $0.1163 in 80s → cost visible on `/costs`. The full loop, browser click to `claude -p` to ledger.
- [x] **Done-when trace #1 — met 2026-07-14** (manually, as validate-first requires): husky hat approved → published → Etsy listing 4538085504 live → approval `actioned`. The poller now performs this same sequence automatically for the *next* listing; the guards are unit-tested and the idempotency check was verified live against the published hat (refused to double-publish).

**✅ Phase 4 complete 2026-07-14.** Both done-when traces met. The OS runs end-to-end: local dashboard → Supabase → poller → loops → vault + ledger, with the human gate holding on the one action that touches the live shop.

**Done when:** approving a queued listing from the dashboard publishes it, and a triggered run's cost shows in the chart.

---

## Out of scope for v1

- L4 distribution (sharing the OS with others).
- Etsy API integration (CSV drop suffices).
- Mobile anything.
- Migrating old loop-engineering runs/history — v1 archives read-only.

## Failure modes

1. **Dashboard-first.** The dashboard is smoke and mirrors without Phases 1–3 underneath. If tempted, re-read the 90% allocation.
2. **Skipping validate-first.** Codifying unvalidated workflows bakes guesses into permanent instructions.
3. **Loop cost creep.** A mispinned model or `max` effort in a nightly job compounds fast. The ledger exists to catch this in days, not months.
4. **Vault rot.** If the index-maintainer loop dies silently, L2 degrades and every other run gets more expensive. Its own status belongs on the dashboard.

## Open questions

- ~~Local runner shape for Phase 4: daemon polling Supabase vs. locally-run Next API route.~~ Resolved 2026-07-13 (Phase 4 architecture session): launchd-interval poller (`loops/poller.py`) — launchd's per-label serialization gives overlap protection free, a crash self-heals next tick, and `--once` fits the manual period. The Next-API-route option was rejected for putting Etsy publishing inside the UI layer. See `dashboard/README.md`.
- launchd vs. Claude Desktop routines for scheduling. v1 default: launchd (inspectable, versionable).
- ~~Whether `shop-performance-review` should propose 30-day-protocol adjustments or only report.~~ Resolved 2026-07-11: the "30-day protocol" was a phantom (struck). The review reports KPIs + integrated profit and flags decisions; the human decides. No mythical protocol to measure against.

## Pacing

Phase 0 (0.5d) → Phase 1 (2–3d) → Phase 2 (1–2w) → Phase 3 (1w) → Phase 4 (2–3w). **Total: 6–8 weeks part-time**, alongside work, morning training, and the live 30-day Etsy protocol. Natural checkpoint after Phase 3: the OS works end-to-end from the terminal; everything after is upside.
