import { LOOPS } from "@/lib/loops";
import { createClient } from "@/lib/supabase/server";
import { relTime, usd, outcomeClass } from "@/lib/format";
import { triggerJob } from "@/app/actions";
import SubmitButton from "@/components/SubmitButton";
import AgentLog from "@/components/AgentLog";
import AutoRefresh from "@/components/AutoRefresh";
import {
  eventsFromRuns,
  eventsFromApprovals,
  mergeActivity,
  type RunRow,
  type ApprovalRow,
} from "@/lib/activity";

export const dynamic = "force-dynamic";

type Run = {
  run_id: string;
  loop: string;
  model: string;
  outcome: string | null;
  cost_usd: number | null;
  summary: string | null;
  started_at: string;
  finished_at: string | null;
};
type Approval = { loop: string | null; kind: string };
type Job = { loop: string; status: string };

export default async function ProcessTable() {
  const supabase = await createClient();
  const [{ data: runs }, { data: pend }, { data: jobs }, { data: recentApprovals }] =
    await Promise.all([
      supabase
        .from("runs")
        .select(
          "run_id,loop,model,outcome,cost_usd,summary,started_at,finished_at",
        )
        .order("started_at", { ascending: false })
        .limit(80),
      supabase.from("approvals").select("loop,kind").eq("status", "pending"),
      supabase
        .from("jobs")
        .select("loop,status")
        .in("status", ["queued", "claimed", "running"]),
      // Feed source: recent approvals of ANY status (the pending-only query
      // above drives the table's paused logic and can't be reused here).
      supabase
        .from("approvals")
        .select("id,created_at,decided_at,actioned_at,loop,kind,title,status")
        .order("created_at", { ascending: false })
        .limit(40),
    ]);

  const allRuns = (runs ?? []) as Run[];
  const pending = (pend ?? []) as Approval[];
  const active = (jobs ?? []) as Job[];

  // Unified activity stream for the Agent Log (runs + approval lifecycle).
  const activity = mergeActivity([
    eventsFromRuns(allRuns as RunRow[]),
    eventsFromApprovals((recentApprovals ?? []) as ApprovalRow[]),
  ]);

  const rows = LOOPS.map((loop) => {
    const last = allRuns.find((r) => r.loop === loop.name) ?? null;
    const loopPending = pending.filter((p) => p.loop === loop.name);
    const paused = loopPending.some((p) => p.kind === "cost_anomaly");
    const job = active.find((j) => j.loop === loop.name) ?? null;
    return { loop, last, pendingCount: loopPending.length, paused, job };
  });

  const totalCost = allRuns
    .filter((r) => r.outcome === "ok")
    .reduce((s, r) => s + (r.cost_usd ?? 0), 0);

  return (
    <>
      <AutoRefresh seconds={20} />
      <div className="page-head">
        <div className="kicker">command center</div>
        <h1>Process table</h1>
        <p>
          {LOOPS.length} loops · {allRuns.length} runs on record ·{" "}
          {usd(totalCost)} total spend
        </p>
      </div>

      <div className="card">
        <table className="table">
          <thead>
            <tr>
              <th style={{ width: "32%" }}>loop</th>
              <th>status</th>
              <th>last run</th>
              <th className="num">cost</th>
              <th>model</th>
              <th>cadence</th>
              <th className="right">trigger</th>
            </tr>
          </thead>
          <tbody>
            {rows.map(({ loop, last, pendingCount, paused, job }) => {
              const dotClass = paused
                ? "paused"
                : job
                  ? "run"
                  : outcomeClass(last?.outcome ?? "idle");
              const statusLabel = paused
                ? "paused"
                : job
                  ? job.status
                  : (last?.outcome ?? "never run");
              return (
                <tr key={loop.name}>
                  <td>
                    <div className="stack">
                      <span className="t-name">{loop.name}</span>
                      <span className="t-sub">{loop.blurb}</span>
                    </div>
                  </td>
                  <td>
                    <span className={`dot ${dotClass}`} />
                    <span className="t-dim">{statusLabel}</span>
                    {pendingCount > 0 && (
                      <span
                        className={`badge ${paused ? "paused" : "pending"}`}
                        style={{ marginLeft: 8 }}
                      >
                        {pendingCount} pending
                      </span>
                    )}
                  </td>
                  <td className="t-dim">{relTime(last?.started_at ?? null)}</td>
                  <td className="num t-dim">{usd(last?.cost_usd)}</td>
                  <td className="t-dim">{loop.model}</td>
                  <td className="faint">{loop.cadence}</td>
                  <td className="right">
                    <form action={triggerJob}>
                      <input type="hidden" name="loop" value={loop.name} />
                      <SubmitButton pendingLabel="queuing…" className="btn sm">
                        ▸ run
                      </SubmitButton>
                    </form>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <p className="faint mono" style={{ marginTop: 14, fontSize: 11.5 }}>
        Triggering queues a job in Supabase; the local poller on the Mac claims
        and runs it. Status refreshes on reload.
      </p>

      <div style={{ marginTop: 18 }}>
        <AgentLog events={activity} />
      </div>
    </>
  );
}
