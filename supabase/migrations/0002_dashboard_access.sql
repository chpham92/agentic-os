-- =============================================================================
-- agentic-os dashboard access (0002) — the RLS policies 0001 promised.
-- Designed 2026-07-13 (Fable Phase-4 session; contract in dashboard/README.md).
--
-- Access model: ONE Supabase Auth user (signups disabled; Chris creates the
-- account in the dashboard). The `authenticated` role is that single human.
--   • reads everything (dashboard is a viewer)
--   • inserts jobs (the Trigger buttons) — nothing else
--   • decides approvals ONLY through decide_approval() — never a raw UPDATE,
--     so "approved ≠ actioned" can't be bypassed from the client
-- `anon` gets nothing. The local runner/poller keep using the service_role key
-- (bypasses RLS) and stay the only actor that performs side effects.
-- =============================================================================

-- --- read: the dashboard is a viewer over all five tables --------------------
create policy "authenticated read" on public.runs
  for select to authenticated using (true);
create policy "authenticated read" on public.costs
  for select to authenticated using (true);
create policy "authenticated read" on public.metrics
  for select to authenticated using (true);
create policy "authenticated read" on public.jobs
  for select to authenticated using (true);
create policy "authenticated read" on public.approvals
  for select to authenticated using (true);

-- --- write: the ONLY client-side insert is a queued dashboard job -----------
-- A button inserts a 'queued' job; the poller (service key) claims + runs it.
-- WITH CHECK pins both columns so the client can't forge a claimed/running row
-- or spoof a different requester.
create policy "authenticated queue job" on public.jobs
  for insert to authenticated
  with check (status = 'queued' and requested_by = 'dashboard');

-- --- decide approvals: RPC only, never a raw UPDATE --------------------------
-- SECURITY DEFINER so it runs as owner and can update approvals despite the
-- table having no UPDATE policy. It enforces the ONLY legal client transition:
-- pending -> approved|rejected, stamping the decision. It deliberately CANNOT
-- set 'actioned' — only the local poller does that, after performing the real
-- side effect (publish via lib/printify, resume a paused loop). That keeps
-- Prime rule 6 (human gates) intact end-to-end.
create or replace function public.decide_approval(
  p_id uuid, p_decision text, p_note text default null)
returns public.approvals
language plpgsql
security definer
set search_path = public
as $$
declare
  updated public.approvals;
begin
  if p_decision not in ('approved', 'rejected') then
    raise exception 'decision must be approved or rejected, got %', p_decision;
  end if;
  update public.approvals
     set status = p_decision, decided_at = now(), decision_note = p_note
   where id = p_id and status = 'pending'
  returning * into updated;
  if not found then
    raise exception 'approval % is not pending (already decided, or not found)', p_id;
  end if;
  return updated;
end;
$$;

-- lock the RPC down to the signed-in human. Two grant sources to strip:
-- Postgres default-grants PUBLIC, and Supabase's `alter default privileges`
-- auto-grants EXECUTE to anon+authenticated on every new public function — so
-- `revoke from public` alone leaves anon's explicit grant intact (advisor
-- caught this). Revoke both public and anon; keep authenticated.
revoke execute on function public.decide_approval(uuid, text, text) from public, anon;
grant execute on function public.decide_approval(uuid, text, text) to authenticated;

-- --- close the claim_next_job() hole 0001 left open -------------------------
-- Postgres default-grants EXECUTE to PUBLIC on every new function. In 0001 that
-- was harmless only because zero policies blocked the inner UPDATE; now that
-- policies exist, revoke it so no client role can drain the job queue. The
-- poller runs it with the service_role key (which retains its own grant).
revoke execute on function public.claim_next_job() from public, anon, authenticated;
-- pin its search_path too (0001 created it without one — linter WARN).
alter function public.claim_next_job() set search_path = public;
