# dashboard/ — L3 architecture (designed 2026-07-13, Fable session)

Visibility and control, not new capability (PLAN Phase 4). Nothing in the
dashboard that isn't already in Supabase — if a widget needs new data, that's a
loop change first.

> **Status 2026-07-14: BUILT + running. LOCAL-ONLY — Vercel dropped.**
> Served by `com.chris.aios.dashboard` (launchd, KeepAlive, production build) at
> **http://localhost:3001**, bound to `127.0.0.1`. The diagram below still
> describes the real topology — the dashboard and the runner still meet only at
> Supabase — but the left box is now `localhost`, not Vercel. Auth + RLS stay
> exactly as specced: they guard the internet-facing Supabase API, which is
> exposed regardless of where the UI runs. Rationale: CLAUDE.md 2026-07-14.
>
> Start/stop: `loops/install.sh load dashboard` / `unload dashboard`.
> After changing dashboard code: `npm run build` then
> `launchctl kickstart -k gui/$(id -u)/com.chris.aios.dashboard`.

## The one architectural decision that matters

**The dashboard and the Mac never talk to each other.** Supabase is the sole
rendezvous: dashboard buttons insert `jobs` rows and flip `approvals` status;
a local poller consumes both and performs every side effect. This extends
Phase 3's proven rule (the runner owns all side effects, the LLM/UI owns none)
across the network boundary. Rejected alternative — a locally-run Next API
route executing loops — would put Etsy publishing inside the UI layer and fork
the deployment story.

```
┌─────────────── Vercel ───────────────┐        ┌──────────────── Mac ────────────────┐
│  Next.js dashboard                   │        │  launchd                            │
│  (publishable key + Supabase Auth)   │        │   ├─ 3 loop plists (unchanged)      │
│                                      │        │   └─ com.chris.aios.poller (60s)    │
│  reads: runs costs metrics approvals │        │        └─ loops/poller.py           │
│  writes: jobs INSERT                 │        │            (service key, stdlib)    │
│          decide_approval() RPC       │        │            ├─ claims jobs → run.sh  │
└──────────────┬───────────────────────┘        │            └─ actions approvals     │
               │                                └──────────────┬──────────────────────┘
               └──────────► Supabase (the only meeting point) ◄┘
```

## loops/poller.py (the local half)

Python 3.9 stdlib only, same idiom as `report.py`. Fired by
`com.chris.aios.poller.plist` — `StartInterval` 60, `RunAtLoad` false, logs to
`loops/poller-logs/`. launchd serializes per-label, so overlap protection is
free: no lockfiles, no PID files, a crash self-heals next tick. Also runnable
by hand during the manual period: `python3 loops/poller.py --once`.

Each tick:

1. **Flush spool** (`report.py flush` semantics — reuse, don't duplicate).
2. **Claim jobs:** POST `rpc/claim_next_job` (service key) in a loop until
   empty. Per job: mark `running` → exec `loops/run.sh <loop> dashboard <job_id>`
   → mark `done`/`error` (+ `finished_at`, `error`). Unknown loop name ⇒
   `error`, never guessed.
3. **Action approvals:** SELECT `status=approved AND actioned_at IS NULL`,
   dispatch by `kind`:

| kind | action | then |
|---|---|---|
| `publish_listing` | publish via `lib/printify` from `payload` | mark `actioned` + `action_result` |
| `cost_anomaly` | approve = resume: delete `loops/<loop>/.paused` | mark `actioned` |
| `skill_edit` | **not auto-applied in v1** — dashboard shows "apply manually" | skip (stays approved) |
| anything else | skip + log once | — |

`rejected` is terminal — the poller never touches rejected rows
(`cost_anomaly` rejected = loop stays paused, which is the point).

**Validate-first (Prime rule 2) on the riskiest path:** before the
`publish_listing` action is codified, do ONE manual publish via `lib/printify`
in a live session — the pending husky-hat approval is the validation case —
confirm the listing on Etsy, then convert that session into the action code.

## run.sh tweak (only loop-side change)

Grow two optional args: `run.sh <loop> [triggered_by] [job_id]` (defaults
`scheduled`, none). Passed through to `report.py start` so dashboard-triggered
runs are labeled honestly (`runs.triggered_by`, `runs.job_id` — columns exist
since 0001). Existing plists keep calling `run.sh <loop>` unchanged.

## Migration 0002 — dashboard access (the policies 0001 promised)

Supabase Auth, **one user, signups disabled** (Chris creates the account in
the Supabase dashboard: Authentication → disable signups, add user
email+password — chosen 2026-07-13).

| Surface | `authenticated` gets |
|---|---|
| `runs` `costs` `metrics` `jobs` `approvals` | SELECT |
| `jobs` | INSERT, WITH CHECK `status='queued' AND requested_by='dashboard'` |
| approval decisions | no UPDATE policy — SECURITY DEFINER RPC `decide_approval(id uuid, decision text, note text)`: enforces `pending → approved\|rejected` only, stamps `decided_at`; EXECUTE granted to `authenticated` only |
| `claim_next_job()` | **REVOKE from `anon`/`authenticated`** — Postgres default-grants EXECUTE to PUBLIC; currently harmless only because zero policies block its inner UPDATE. Close it before policies exist. Runner/poller-only. |

`anon` gets nothing. The secret key never leaves `~/.config/aios/env`
(CLAUDE.md credential boundary, 2026-07-13). Vercel env carries ONLY
`NEXT_PUBLIC_SUPABASE_URL` + the publishable key — safe to expose *by design*
because Auth+RLS is the actual wall. No `NEXT_PUBLIC_` secret, ever.

## The app

Next.js App Router + `@supabase/ssr` (cookie sessions), server components,
**polling revalidation — no Realtime in v1** (30s-stale is fine for a personal
dashboard; Realtime is a later toggle, not a rewrite). Middleware guards every
route behind the single Auth user.

Design language: **MainLoop OS process-table metaphor** (chosen 2026-07-13;
already validated). Build the UI with the `frontend-design` skill.

| Page | Contents |
|---|---|
| `/` | the process table: one row per loop — last run, outcome, cost, paused badge — per-loop **Trigger** button (inserts `jobs`), pending-approvals count |
| `/approvals` | the inbox (killer feature): payload-aware cards — listing preview for `publish_listing`, spike-vs-average for `cost_anomaly` — Approve/Reject + note via `decide_approval` |
| `/runs` | history table; each row shows its `vault_note` pointer (dual-write twin) |
| `/costs` | daily spend by loop + trailing averages (the cost guard's own view) |
| `/kpis` | long-format `metrics` charted per metric; per-listing ROAS table (`scope='listing'`) |

## Running it locally — read before `npm run dev`

The launchd service (`com.chris.aios.dashboard`) runs **`next start`**, which
serves a *prebuilt* bundle from `.next/`. `next dev` writes to that **same
`.next/` directory**. So starting a dev server against this repo silently
clobbers the build the always-on service depends on.

Two things bite, and both did (2026-07-29):

1. **The service keeps serving stale code, then can't restart.** The running
   process holds its build in memory, so `:3001` looks fine — but `.next/BUILD_ID`
   is gone, and `next start` requires it. With `KeepAlive` in the plist, the next
   reboot or crash is a restart loop, not a recovery. A dev server left running
   on 2026-07-17 meant `:3001` served pre-J1 code for 11 days while looking healthy.
2. **`next dev` binds `0.0.0.0`.** That re-opens exactly the LAN exposure the
   `--hostname 127.0.0.1` flag was added to close (see CLAUDE.md, 2026-07-14).
   Auth still gates it, but that's defence-in-depth holding, not the design.

**After any `npm run dev` session:**

```bash
# stop the dev server, then restore the production build the service needs
npm run build
~/Projects/agentic-os/loops/install.sh unload dashboard
~/Projects/agentic-os/loops/install.sh load dashboard
```

Verify with: `test -f .next/BUILD_ID && echo ok`, and confirm the LAN IP refuses
on 3001 (`curl -m 5 http://$(ipconfig getifaddr en0):3001/` should return nothing).

## Done-when trace (PLAN Phase 4 exit criteria)

- Approve husky hat on `/approvals` → `decide_approval` → poller publishes via
  `lib/printify` → `actioned` + listing live on Etsy. ✓
- Trigger button on `/` → `jobs` row → poller claims → `run.sh` → `costs` row
  → visible on `/costs`. ✓

## Build order (Opus 4.8 session — switch models, this doc is the handoff)

1. Migration 0002 (+ Chris: create the Auth user, disable signups).
2. `run.sh` optional args (`triggered_by`, `job_id`).
3. `loops/poller.py` + `com.chris.aios.poller.plist` (jobs path first —
   testable end-to-end with `--once` before any UI exists).
4. Manual husky-hat publish via `lib/printify` (validate-first), then codify
   as the `publish_listing` action.
5. Next.js scaffold + auth middleware + the five pages (frontend-design skill).
6. Vercel deploy (env: URL + publishable key only).
7. Wire + verify both done-when traces.
