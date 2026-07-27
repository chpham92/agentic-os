import { createClient } from "@/lib/supabase/server";
import NotificationCard from "@/components/NotificationCard";
import {
  eventsFromRuns,
  eventsFromApprovals,
  mergeActivity,
  type RunRow,
  type ApprovalRow,
} from "@/lib/activity";

export const dynamic = "force-dynamic";

// Notification-template preview. Shows what a J0 push will look like, built from
// the SAME rows J0 is specced to notify on — approval-flagged items and runs
// with outcome=error — using the SAME shared tokens as the dashboard. This is a
// design surface proving visual coherence (J1); the J0 channel isn't wired yet,
// so nothing here actually sends.
export default async function NotificationsPreview() {
  const supabase = await createClient();
  const [{ data: appr }, { data: errRuns }] = await Promise.all([
    supabase
      .from("approvals")
      .select("id,created_at,decided_at,actioned_at,loop,kind,title,status")
      .eq("status", "pending")
      .order("created_at", { ascending: false })
      .limit(12),
    supabase
      .from("runs")
      .select("run_id,loop,outcome,cost_usd,summary,started_at,finished_at")
      .eq("outcome", "error")
      .order("started_at", { ascending: false })
      .limit(12),
  ]);

  const events = mergeActivity(
    [
      eventsFromApprovals((appr ?? []) as ApprovalRow[]),
      eventsFromRuns((errRuns ?? []) as RunRow[]),
    ],
    24,
  );

  return (
    <>
      <div className="page-head">
        <div className="kicker">notification channel</div>
        <h1>Notification template</h1>
        <p>
          What a push looks like when a run is flagged or errors — same tokens as
          the dashboard. Preview only: the J0 channel isn&apos;t wired yet, so
          nothing here sends.
        </p>
      </div>

      {events.length === 0 ? (
        <div className="card">
          <div className="empty">
            No flaggable activity right now — no pending approvals or errored
            runs to preview. Cards render here when there are.
          </div>
        </div>
      ) : (
        <div className="ncard-grid">
          {events.map((e) => (
            <NotificationCard key={e.id} event={e} />
          ))}
        </div>
      )}

      <p className="faint mono" style={{ marginTop: 18, fontSize: 11.5 }}>
        Contract (J0): notify only when a row is approval-flagged or a run status
        is error — routine ok runs stay silent.
      </p>
    </>
  );
}
