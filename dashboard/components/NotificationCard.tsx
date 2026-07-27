import Link from "next/link";
import { relTime } from "@/lib/format";
import type { ActivityEvent } from "@/lib/activity";

// The notification-card template. Renders the SAME ActivityEvent the Agent Log
// consumes, using the SAME shared tokens (globals.css) — so a J0 push and its
// dashboard row read as one system at a glance (J1's "done when"). This is the
// visual contract for the Phase J0 channel; the channel itself isn't wired yet.
export default function NotificationCard({ event }: { event: ActivityEvent }) {
  const pulseClass =
    event.status === "err" ? "err" : event.status === "ok" ? "ok" : "";
  return (
    <div className="ncard">
      <div className="ncard-head">
        <span className="ncard-brand">
          <span className={`pulse ${pulseClass}`} aria-hidden />
          aios
        </span>
        <span className="ncard-time">{relTime(event.at)}</span>
      </div>
      <div className="ncard-body">
        <div className="ncard-title">
          {event.label}
          {event.loop ? ` · ${event.loop}` : ""}
        </div>
        {event.message && <div className="ncard-line">{event.message}</div>}
      </div>
      <div className="ncard-foot">
        <Link className="ncard-cta" href={event.href ?? "/"}>
          Open in dashboard →
        </Link>
        <span className="ncard-meta">{event.source}</span>
      </div>
    </div>
  );
}
