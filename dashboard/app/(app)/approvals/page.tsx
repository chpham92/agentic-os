import { createClient } from "@/lib/supabase/server";
import { relTime, usd } from "@/lib/format";
import { decideApproval } from "@/app/actions";
import SubmitButton from "@/components/SubmitButton";

export const dynamic = "force-dynamic";

type Approval = {
  id: string;
  created_at: string;
  run_id: string | null;
  loop: string | null;
  kind: string;
  title: string;
  payload: Record<string, unknown>;
  status: string;
  decided_at: string | null;
  decision_note: string | null;
  actioned_at: string | null;
  action_result: string | null;
};

function PublishPayload({ p }: { p: Record<string, unknown> }) {
  const colors = (p.offered_colors as string[]) ?? [];
  const tags = (p.tags as string[]) ?? [];
  return (
    <div className="stack" style={{ gap: 8, marginTop: 10 }}>
      <div className="mono" style={{ fontSize: 12.5 }}>
        {String(p.title ?? "")}
      </div>
      <div className="wrap">
        <span className="badge">{usd(p.price as number)}</span>
        {colors.map((c) => (
          <span key={c} className="badge">
            {c}
          </span>
        ))}
      </div>
      {tags.length > 0 && (
        <div className="faint mono" style={{ fontSize: 11 }}>
          {tags.length} tags · {tags.join(" · ")}
        </div>
      )}
    </div>
  );
}

function CostAnomalyPayload({ p }: { p: Record<string, unknown> }) {
  return (
    <div className="wrap" style={{ marginTop: 10 }}>
      <span className="badge err">this run {usd(p.cost_usd as number)}</span>
      <span className="badge">avg {usd(p.trailing_avg_usd as number)}</span>
      <span className="badge">
        {Number(p.tokens_in ?? 0) + Number(p.tokens_out ?? 0)} tokens
      </span>
    </div>
  );
}

function Payload({ a }: { a: Approval }) {
  if (a.kind === "publish_listing") return <PublishPayload p={a.payload} />;
  if (a.kind === "cost_anomaly") return <CostAnomalyPayload p={a.payload} />;
  return (
    <pre
      className="faint mono"
      style={{ fontSize: 11, marginTop: 10, whiteSpace: "pre-wrap" }}
    >
      {JSON.stringify(a.payload, null, 2)}
    </pre>
  );
}

function DecisionCard({ a }: { a: Approval }) {
  return (
    <div className="card">
      <div
        className="card-head"
        style={{ display: "flex", justifyContent: "space-between" }}
      >
        <span>
          {a.kind} · {a.loop ?? "—"}
        </span>
        <span className="faint">{relTime(a.created_at)}</span>
      </div>
      <div style={{ padding: 16 }}>
        <div className="t-name mono" style={{ fontSize: 13 }}>
          {a.title}
        </div>
        <Payload a={a} />
        <form action={decideApproval} style={{ marginTop: 14 }}>
          <input type="hidden" name="id" value={a.id} />
          <textarea
            className="note-input"
            name="note"
            rows={2}
            placeholder="decision note (optional)"
          />
          <div className="wrap" style={{ marginTop: 10 }}>
            <button
              className="btn ok"
              type="submit"
              name="decision"
              value="approved"
            >
              ✓ approve
            </button>
            <button
              className="btn danger"
              type="submit"
              name="decision"
              value="rejected"
            >
              ✗ reject
            </button>
            <span className="faint mono" style={{ fontSize: 11, alignSelf: "center" }}>
              {a.kind === "publish_listing"
                ? "approve → poller publishes via Printify"
                : a.kind === "cost_anomaly"
                  ? "approve → poller resumes the loop"
                  : "approve → marked for manual apply"}
            </span>
          </div>
        </form>
      </div>
    </div>
  );
}

export default async function ApprovalsPage() {
  const supabase = await createClient();
  const { data } = await supabase
    .from("approvals")
    .select("*")
    .order("created_at", { ascending: false })
    .limit(50);

  const all = (data ?? []) as Approval[];
  const pending = all.filter((a) => a.status === "pending");
  const awaiting = all.filter(
    (a) => a.status === "approved" && !a.actioned_at,
  );
  const history = all.filter(
    (a) => a.status === "actioned" || a.status === "rejected" || a.status === "expired",
  );

  return (
    <>
      <div className="page-head">
        <h1>Approvals</h1>
        <p>
          Human gates. Deciding here only flips the flag — the local poller
          performs the actual side effect. Approved ≠ actioned.
        </p>
      </div>

      {pending.length === 0 ? (
        <div className="card">
          <div className="empty">✓ nothing waiting on you</div>
        </div>
      ) : (
        pending.map((a) => <DecisionCard key={a.id} a={a} />)
      )}

      {awaiting.length > 0 && (
        <div className="card">
          <div className="card-head">approved · awaiting the poller</div>
          <table className="table">
            <tbody>
              {awaiting.map((a) => (
                <tr key={a.id}>
                  <td>
                    <span className="badge approved">approved</span>
                  </td>
                  <td className="t-name">{a.title}</td>
                  <td className="t-dim">{a.kind}</td>
                  <td className="faint right">{relTime(a.decided_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {history.length > 0 && (
        <div className="card">
          <div className="card-head">history</div>
          <table className="table">
            <tbody>
              {history.map((a) => (
                <tr key={a.id}>
                  <td>
                    <span className={`badge ${a.status}`}>{a.status}</span>
                  </td>
                  <td className="t-name">{a.title}</td>
                  <td className="t-dim">{a.kind}</td>
                  <td className="faint">
                    {a.action_result ?? a.decision_note ?? ""}
                  </td>
                  <td className="faint right">
                    {relTime(a.actioned_at ?? a.decided_at)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}
