import { createClient } from "@/lib/supabase/server";
import { usd, shortDate } from "@/lib/format";

export const dynamic = "force-dynamic";

type Cost = {
  ts: string;
  loop: string | null;
  model: string;
  cost_usd: number;
  outcome: string | null;
};

export default async function CostsPage() {
  const supabase = await createClient();
  const { data } = await supabase
    .from("costs")
    .select("ts,loop,model,cost_usd,outcome")
    .order("ts", { ascending: false })
    .limit(400);

  const costs = (data ?? []) as Cost[];
  const total = costs.reduce((s, c) => s + (c.cost_usd ?? 0), 0);

  // by day
  const byDay = new Map<string, number>();
  for (const c of costs) {
    const d = c.ts.slice(0, 10);
    byDay.set(d, (byDay.get(d) ?? 0) + (c.cost_usd ?? 0));
  }
  const days = [...byDay.entries()].sort((a, b) => (a[0] < b[0] ? 1 : -1)).slice(0, 14);
  const maxDay = Math.max(0.0001, ...days.map((d) => d[1]));

  // trailing avg per loop (last 5 ok runs) — mirrors the runner's cost guard
  const byLoop = new Map<string, number[]>();
  for (const c of [...costs].reverse()) {
    if (c.outcome !== "ok" || !c.loop) continue;
    const arr = byLoop.get(c.loop) ?? [];
    arr.push(c.cost_usd);
    byLoop.set(c.loop, arr);
  }

  return (
    <>
      <div className="page-head">
        <h1>Cost ledger</h1>
        <p>Mirror of ledger.jsonl. The cost guard pauses any run &gt; 2× a loop&apos;s trailing average.</p>
      </div>

      <div className="tiles">
        <div className="tile">
          <div className="label">total logged</div>
          <div className="value">{usd(total)}</div>
        </div>
        <div className="tile">
          <div className="label">events</div>
          <div className="value">{costs.length}</div>
        </div>
        <div className="tile">
          <div className="label">today</div>
          <div className="value sm">
            {usd(byDay.get(new Date().toISOString().slice(0, 10)) ?? 0)}
          </div>
        </div>
      </div>

      <div className="card">
        <div className="card-head">daily spend · last 14 days</div>
        {days.length === 0 ? (
          <div className="empty">no cost events yet</div>
        ) : (
          <table className="table">
            <tbody>
              {days.map(([day, amt]) => (
                <tr key={day}>
                  <td className="t-dim" style={{ width: 90 }}>
                    {shortDate(day)}
                  </td>
                  <td style={{ width: "60%" }}>
                    <div className="bar-track">
                      <div
                        className="bar-fill"
                        style={{ width: `${(amt / maxDay) * 100}%` }}
                      />
                    </div>
                  </td>
                  <td className="num t-name">{usd(amt)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      <div className="card">
        <div className="card-head">trailing average by loop (last 5 ok)</div>
        <table className="table">
          <tbody>
            {[...byLoop.entries()].map(([loop, arr]) => {
              const last5 = arr.slice(-5);
              const avg = last5.reduce((s, n) => s + n, 0) / last5.length;
              return (
                <tr key={loop}>
                  <td className="t-name">{loop}</td>
                  <td className="t-dim">{last5.length} runs</td>
                  <td className="num t-dim">avg {usd(avg)}</td>
                  <td className="num faint">guard @ {usd(avg * 2)}</td>
                </tr>
              );
            })}
            {byLoop.size === 0 && (
              <tr>
                <td>
                  <div className="empty" style={{ padding: 20 }}>
                    no ok runs yet
                  </div>
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </>
  );
}
