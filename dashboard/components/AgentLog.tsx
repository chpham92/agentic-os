import Link from "next/link";
import { relTime } from "@/lib/format";
import type { ActivityEvent } from "@/lib/activity";

// The Agent Log — a live, scrolling record of recent OS activity. The one
// genuinely new piece of IA adopted from the reference (not just skin): it
// surfaces the run + approval stream that previously only lived in the cost
// ledger and vault self-eval notes. Presentational; the page feeds it events.

function Row({ e }: { e: ActivityEvent }) {
  const inner = (
    <>
      <span className={`feed-ic ${e.status}`} aria-hidden />
      <span className="feed-main">
        {e.loop && <span className="feed-loop">{e.loop}</span>}
        <span className="feed-msg">
          {e.loop && <span className="sep">·</span>}
          {e.label}
          {e.message && (
            <>
              <span className="sep">·</span>
              {e.message}
            </>
          )}
          {e.source === "notification" && <span className="feed-src">notify</span>}
        </span>
      </span>
      <span className="feed-time">{relTime(e.at)}</span>
    </>
  );
  return e.href ? (
    <Link href={e.href} className="feed-row">
      {inner}
    </Link>
  ) : (
    <div className="feed-row">{inner}</div>
  );
}

export default function AgentLog({
  events,
  limit = 50,
}: {
  events: ActivityEvent[];
  limit?: number;
}) {
  const rows = events.slice(0, limit);
  return (
    <div className="card">
      <div
        className="card-head"
        style={{ display: "flex", justifyContent: "space-between" }}
      >
        <span>agent log</span>
        <span className="faint">last {rows.length}</span>
      </div>
      <div className="feed">
        {rows.length === 0 ? (
          <div className="empty">No activity yet.</div>
        ) : (
          rows.map((e) => <Row key={e.id} e={e} />)
        )}
      </div>
    </div>
  );
}
