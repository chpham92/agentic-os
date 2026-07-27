import { createClient } from "@/lib/supabase/server";
import { relTime, usd, outcomeClass } from "@/lib/format";

export const dynamic = "force-dynamic";

type Run = {
  run_id: string;
  loop: string;
  model: string;
  triggered_by: string;
  outcome: string | null;
  cost_usd: number | null;
  duration_ms: number | null;
  started_at: string;
  vault_note: string | null;
};

export default async function RunsPage() {
  const supabase = await createClient();
  const { data } = await supabase
    .from("runs")
    .select(
      "run_id,loop,model,triggered_by,outcome,cost_usd,duration_ms,started_at,vault_note",
    )
    .order("started_at", { ascending: false })
    .limit(100);

  const runs = (data ?? []) as Run[];

  return (
    <>
      <div className="page-head">
        <h1>Run history</h1>
        <p>{runs.length} most recent executions. Each links its vault note twin.</p>
      </div>

      <div className="card">
        {runs.length === 0 ? (
          <div className="empty">no runs yet</div>
        ) : (
          <table className="table">
            <thead>
              <tr>
                <th></th>
                <th>run_id</th>
                <th>loop</th>
                <th>trigger</th>
                <th className="num">cost</th>
                <th className="num">dur</th>
                <th>when</th>
                <th>vault note</th>
              </tr>
            </thead>
            <tbody>
              {runs.map((r) => (
                <tr key={r.run_id}>
                  <td>
                    <span className={`dot ${outcomeClass(r.outcome)}`} />
                  </td>
                  <td className="t-name">{r.run_id}</td>
                  <td className="t-dim">{r.loop}</td>
                  <td className="faint">{r.triggered_by}</td>
                  <td className="num t-dim">{usd(r.cost_usd)}</td>
                  <td className="num faint">
                    {r.duration_ms ? `${(r.duration_ms / 1000).toFixed(1)}s` : "—"}
                  </td>
                  <td className="t-dim">{relTime(r.started_at)}</td>
                  <td className="faint" style={{ maxWidth: 220, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                    {r.vault_note ?? "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </>
  );
}
