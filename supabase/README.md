# supabase/ — UI-state schema (the dual-write's structured half)

- **Project ref/URL:** set via `SUPABASE_URL` in `~/.config/aios/env` (see `loops/env.sh`) · us-west-1 · free tier ($0/mo)
- Created 2026-07-12 (Fable design session). The org's other project belongs to
  the S&C program generator — do not mix.
- Migrations live here (`migrations/`) and are applied via the Supabase MCP.
  The repo copy is canonical history; never edit the DB outside a migration.

## The contract (Prime rule 1)

Every loop run dual-writes: **prose to the vault** (`$VAULT_PATH/aios/<loop>/`),
**rows to these five tables**. The dashboard reads Supabase only — it never
parses markdown. `runs.vault_note` + `runs.run_id` (= vault frontmatter
`run_id`) tie each row to its prose twin.

**Who writes what:** the *runner* (`loops/run.sh`, deterministic shell) owns all
Supabase writes — the LLM inside a loop only writes files (vault note +
sidecars). See `loops/README.md` for why.

## Tables

| Table | One row per | Notes |
|---|---|---|
| `runs` | loop execution | inserted at start (outcome NULL = in flight), updated at finish; `triggered_by` ∈ scheduled/manual/dashboard |
| `costs` | spend event | append-only mirror of `ledger/ledger.jsonl` (Prime rule 5); `run_id` nullable so manual sessions can log |
| `metrics` | KPI observation | **long format** (`metric`,`value`,`period_*`) so new KPIs never need a migration; `estimated` flag = the review skill's honest-estimate rule; `scope`/`scope_id` for per-listing rows |
| `jobs` | dashboard-requested task | **idle until Phase 4** (launchd fires loops directly in Phase 3); `claim_next_job()` RPC pre-provisioned for the polling-runner option, which stays undecided until Phase 4 per PLAN |
| `approvals` | human-gate item | the approval inbox. Lifecycle is deliberately two-step: **approved ≠ actioned** — the dashboard only flips pending→approved/rejected; the LOCAL runner performs the action (publish via `lib/printify`, apply skill edit) and marks `actioned`. Cost anomalies land here too: **a paused loop IS a pending approval to resume it** (`kind='cost_anomaly'`) |

## Keys & security posture (v1)

- RLS enabled on all five tables with **zero policies** → anon/authenticated
  fully blocked. Phase 4 adds narrow dashboard policies.
- The runner uses the **service_role key**, kept OUTSIDE the repo in
  `~/.config/aios/env` (chmod 600). Manual step: copy it from the Supabase
  dashboard (Settings → API) into that file — the MCP can't read service keys.
- Nothing in this repo ever contains a key; `.gitignore` blocks `.env*` anyway.
