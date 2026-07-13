-- =============================================================================
-- agentic-os core schema (0001) — the dual-write UI-state side.
-- Dashboard reads ONLY these tables; prose lives in the vault
-- ("$VAULT_PATH/aios/<loop>/…"). Designed 2026-07-12 (Fable session);
-- formalizes the five tables CLAUDE.md named from day one:
-- runs, costs, metrics, jobs, approvals.
-- =============================================================================

-- jobs — dashboard → local-runner bridge. Phase 4 consumes this (buttons insert
-- rows; a local process claims + executes). Schema-ready now so nothing else
-- has to migrate later; idle during Phase 3 (launchd fires loops directly).
create table public.jobs (
  id uuid primary key default gen_random_uuid(),
  created_at timestamptz not null default now(),
  requested_by text not null default 'dashboard',
  loop text not null,
  params jsonb not null default '{}'::jsonb,
  status text not null default 'queued'
    check (status in ('queued','claimed','running','done','error','cancelled')),
  claimed_at timestamptz,
  finished_at timestamptz,
  error text
);
create index jobs_status_created_idx on public.jobs (status, created_at);

-- runs — one row per loop execution. Runner inserts at start (outcome null =
-- in flight), updates at finish. run_id matches the vault note's frontmatter,
-- so every row points back at its prose twin.
create table public.runs (
  id uuid primary key default gen_random_uuid(),
  run_id text not null unique,           -- YYYY-MM-DD-<loop>-NN
  loop text not null,
  model text not null,                   -- pinned model (Prime rule 4)
  triggered_by text not null default 'scheduled'
    check (triggered_by in ('scheduled','manual','dashboard')),
  job_id uuid references public.jobs(id),
  started_at timestamptz not null default now(),
  finished_at timestamptz,
  outcome text check (outcome in ('ok','error','paused')),
  tokens_in bigint,
  tokens_out bigint,
  cost_usd numeric(10,4),
  duration_ms bigint,
  vault_note text,                       -- vault-relative path (dual-write pointer)
  summary text,                          -- one-liner for dashboard list views
  error text
);
create index runs_loop_started_idx on public.runs (loop, started_at desc);

-- costs — append-only money ledger. Mirrors ledger/ledger.jsonl (Prime rule 5).
-- run_id is nullable: manual sessions doing loop-type work log here too.
create table public.costs (
  id uuid primary key default gen_random_uuid(),
  ts timestamptz not null default now(),
  run_id text references public.runs(run_id),
  loop text,
  model text not null,
  tokens_in bigint not null default 0,
  tokens_out bigint not null default 0,
  cost_usd numeric(10,4) not null,
  outcome text,
  source text not null default 'loop' check (source in ('loop','manual')),
  notes text
);
create index costs_loop_ts_idx on public.costs (loop, ts desc);

-- metrics — long-format KPI observations (one row per metric per period).
-- Long format so dashboard charts are "select where metric = X order by
-- period_end" instead of a migration every time a new KPI appears.
create table public.metrics (
  id uuid primary key default gen_random_uuid(),
  recorded_at timestamptz not null default now(),
  run_id text references public.runs(run_id),
  period_start date,
  period_end date,
  scope text not null default 'shop' check (scope in ('shop','listing')),
  scope_id text,                         -- listing name/sku when scope='listing'
  metric text not null,                  -- 'visits','orders','net_profit_usd','roas',…
  value numeric,
  unit text,                             -- 'count','usd','pct','ratio'
  estimated boolean not null default false,  -- honest-estimate flag (e.g. COGS-based)
  meta jsonb not null default '{}'::jsonb
);
create index metrics_metric_period_idx on public.metrics (metric, period_end desc);
create index metrics_scope_idx on public.metrics (scope, scope_id);

-- approvals — the human-gate inbox (the dashboard's killer feature).
-- Two-step lifecycle on purpose: approved ≠ actioned. The dashboard only
-- flips status to approved/rejected; the LOCAL runner performs the action
-- (publish via lib/printify, apply skill edit) and marks it actioned.
-- Cost anomalies (2× trailing-average guard) land here too: pausing a loop
-- IS a pending approval to resume it.
create table public.approvals (
  id uuid primary key default gen_random_uuid(),
  created_at timestamptz not null default now(),
  run_id text references public.runs(run_id),
  loop text,
  kind text not null check (kind in
    ('publish_listing','skill_edit','ad_change','cost_anomaly','other')),
  title text not null,                   -- e.g. 'Publish: Husky Embroidered Dad Hat'
  payload jsonb not null default '{}'::jsonb,  -- everything needed to act
  status text not null default 'pending'
    check (status in ('pending','approved','rejected','expired','actioned')),
  decided_at timestamptz,
  decision_note text,
  actioned_at timestamptz,
  action_result text
);
create index approvals_status_created_idx on public.approvals (status, created_at desc);

-- Phase 4 forward-provisioning: atomic claim for a polling local runner.
-- (Runner shape — daemon vs local API route — is deliberately undecided until
-- Phase 4; this function works for the polling option and costs nothing now.)
create or replace function public.claim_next_job()
returns setof public.jobs
language sql
as $$
  update public.jobs
     set status = 'claimed', claimed_at = now()
   where id = (
     select id from public.jobs
      where status = 'queued'
      order by created_at
      limit 1
      for update skip locked)
  returning *;
$$;

-- RLS: enabled everywhere with ZERO policies in v1 — anon/authenticated are
-- fully blocked. The local runner uses the service_role key (bypasses RLS).
-- Phase 4 adds narrow policies for the dashboard (read on runs/costs/metrics,
-- read+decide on approvals, insert on jobs).
alter table public.jobs enable row level security;
alter table public.runs enable row level security;
alter table public.costs enable row level security;
alter table public.metrics enable row level security;
alter table public.approvals enable row level security;
