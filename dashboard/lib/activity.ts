// Unified activity model — the single event shape the Agent Log feed and the
// notification-card template both render. Derived from Supabase rows the runner
// already writes (runs + approvals). The `source` field is deliberately open so
// a future J0 `notifications` table folds in here without a rebuild, per the
// J1 sequencing note (build the feed to accept notification-sourced rows before
// J0 exists).

import { usd } from "./format";

export type ActivitySource = "run" | "approval" | "notification";

// Maps 1:1 onto the status-dot / glow classes in globals.css.
export type ActivityStatus = "ok" | "err" | "run" | "paused" | "accent" | "idle";

export type ActivityEvent = {
  id: string;
  at: string; // ISO timestamp used for ordering + relTime()
  loop: string | null;
  status: ActivityStatus;
  label: string; // short kind, e.g. "ok", "error", "flagged", "published"
  message: string; // one-line detail
  source: ActivitySource;
  href?: string; // deep link into the dashboard (the notification's "open" target)
};

// ---- row shapes (subset of the columns each caller selects) ----

export type RunRow = {
  run_id: string;
  loop: string;
  outcome: string | null;
  cost_usd: number | null;
  summary: string | null;
  started_at: string;
  finished_at: string | null;
};

export type ApprovalRow = {
  id: string;
  created_at: string;
  decided_at: string | null;
  actioned_at: string | null;
  loop: string | null;
  kind: string;
  title: string;
  status: string;
};

// ---- builders ----

const joinParts = (...parts: (string | null | undefined | false)[]) =>
  parts.filter(Boolean).join(" · ");

export function eventsFromRuns(runs: RunRow[]): ActivityEvent[] {
  return runs.map((r) => {
    const inFlight = r.finished_at == null && r.outcome == null;
    const status: ActivityStatus = inFlight
      ? "run"
      : r.outcome === "ok"
        ? "ok"
        : r.outcome === "error"
          ? "err"
          : r.outcome === "paused"
            ? "paused"
            : "idle";
    const label = inFlight ? "running" : (r.outcome ?? "unknown");
    const cost = r.cost_usd != null ? usd(r.cost_usd) : null;
    return {
      id: `run:${r.run_id}`,
      at: r.finished_at ?? r.started_at,
      loop: r.loop,
      status,
      label,
      message: joinParts(r.summary, !inFlight && cost),
      source: "run",
      href: "/runs",
    };
  });
}

// Approval lifecycle → one event at its most recent transition. Pending items
// are amber ("run" glow) because a pending approval is the thing that needs a
// human — exactly what J0 will push a notification for.
export function eventsFromApprovals(approvals: ApprovalRow[]): ActivityEvent[] {
  return approvals.map((a) => {
    const status: ActivityStatus =
      a.status === "pending"
        ? a.kind === "cost_anomaly"
          ? "paused"
          : "run"
        : a.status === "approved"
          ? "accent"
          : a.status === "actioned"
            ? "ok"
            : "idle"; // rejected / expired
    const label =
      a.status === "pending"
        ? a.kind === "cost_anomaly"
          ? "paused · needs resume"
          : "flagged"
        : a.status;
    const at = a.actioned_at ?? a.decided_at ?? a.created_at;
    return {
      id: `approval:${a.id}`,
      at,
      loop: a.loop,
      status,
      label,
      message: a.title,
      source: "approval",
      href: "/approvals",
    };
  });
}

// Merge any number of event lists, newest first, capped.
export function mergeActivity(
  lists: ActivityEvent[][],
  limit = 50,
): ActivityEvent[] {
  return lists
    .flat()
    .sort((a, b) => (a.at < b.at ? 1 : a.at > b.at ? -1 : 0))
    .slice(0, limit);
}
