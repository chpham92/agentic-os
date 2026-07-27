// The canonical loop roster (mirrors loops/<name>/ on the Mac). On-demand loops
// that have never run still need a process-table row, so the list is declared
// here rather than derived from the runs table.
export const LOOPS = [
  {
    name: "index-maintainer",
    cadence: "nightly · 02:30",
    model: "haiku-4.5",
    blurb: "regenerates stale _index.md files",
  },
  {
    name: "shop-performance-review",
    cadence: "weekly · Mon 07:00",
    model: "opus-4.8",
    blurb: "P&L + per-listing ROAS triage from the CSV drop",
  },
  {
    name: "listing-pipeline",
    cadence: "on-demand",
    model: "sonnet-5",
    blurb: "drafts a listing → publish approval (never self-publishes)",
  },
] as const;

export type LoopName = (typeof LOOPS)[number]["name"];
