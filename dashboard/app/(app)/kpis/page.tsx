import { createClient } from "@/lib/supabase/server";
import { shortDate } from "@/lib/format";

export const dynamic = "force-dynamic";

type Metric = {
  recorded_at: string;
  period_start: string | null;
  period_end: string | null;
  scope: string;
  scope_id: string | null;
  metric: string;
  value: number | null;
  unit: string | null;
  estimated: boolean;
};

function fmtValue(m: Metric): string {
  if (m.value == null) return "—";
  const v = m.value;
  if (m.unit === "usd") return `$${v.toFixed(2)}`;
  if (m.unit === "pct") return `${v.toFixed(1)}%`;
  if (m.unit === "ratio") return `${v.toFixed(2)}×`;
  return `${v}`;
}

export default async function KpisPage() {
  const supabase = await createClient();
  const { data } = await supabase
    .from("metrics")
    .select(
      "recorded_at,period_start,period_end,scope,scope_id,metric,value,unit,estimated",
    )
    .order("period_end", { ascending: false, nullsFirst: false })
    .limit(200);

  const metrics = (data ?? []) as Metric[];
  const shop = metrics.filter((m) => m.scope === "shop");
  const listing = metrics.filter((m) => m.scope === "listing");

  // latest value per shop metric
  const latestShop = new Map<string, Metric>();
  for (const m of shop) if (!latestShop.has(m.metric)) latestShop.set(m.metric, m);

  return (
    <>
      <div className="page-head">
        <h1>Shop KPIs</h1>
        <p>
          From the weekly performance review. Long-format metrics — new KPIs
          never need a migration. ⚑ = honest estimate.
        </p>
      </div>

      {metrics.length === 0 ? (
        <div className="card">
          <div className="empty">
            no metrics yet — they land when shop-performance-review ingests a CSV
            drop
          </div>
        </div>
      ) : (
        <>
          <div className="tiles">
            {[...latestShop.values()].map((m) => (
              <div key={m.metric} className="tile">
                <div className="label">
                  {m.metric.replace(/_/g, " ")}
                  {m.estimated ? " ⚑" : ""}
                </div>
                <div className="value sm">{fmtValue(m)}</div>
                <div className="faint mono" style={{ fontSize: 10, marginTop: 4 }}>
                  {shortDate(m.period_start)} – {shortDate(m.period_end)}
                </div>
              </div>
            ))}
          </div>

          {listing.length > 0 && (
            <div className="card">
              <div className="card-head">per-listing</div>
              <table className="table">
                <thead>
                  <tr>
                    <th>listing</th>
                    <th>metric</th>
                    <th className="num">value</th>
                    <th>period</th>
                  </tr>
                </thead>
                <tbody>
                  {listing.map((m, i) => (
                    <tr key={i}>
                      <td className="t-name">{m.scope_id ?? "—"}</td>
                      <td className="t-dim">
                        {m.metric.replace(/_/g, " ")}
                        {m.estimated ? " ⚑" : ""}
                      </td>
                      <td className="num t-dim">{fmtValue(m)}</td>
                      <td className="faint">{shortDate(m.period_end)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}
    </>
  );
}
