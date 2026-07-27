// Small presentation helpers shared across pages.

export function relTime(iso: string | null): string {
  if (!iso) return "—";
  const then = new Date(iso).getTime();
  const s = Math.floor((Date.now() - then) / 1000);
  if (s < 0) return "just now";
  if (s < 60) return `${s}s ago`;
  const m = Math.floor(s / 60);
  if (m < 60) return `${m}m ago`;
  const h = Math.floor(m / 60);
  if (h < 24) return `${h}h ago`;
  const d = Math.floor(h / 24);
  if (d < 30) return `${d}d ago`;
  return new Date(iso).toLocaleDateString();
}

export function usd(n: number | null | undefined): string {
  if (n == null) return "—";
  return `$${Number(n).toFixed(n < 1 ? 4 : 2)}`;
}

export function shortDate(iso: string | null): string {
  if (!iso) return "—";
  return new Date(iso).toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
  });
}

// outcome -> status-dot class (see globals.css)
export function outcomeClass(outcome: string | null): string {
  switch (outcome) {
    case "ok":
      return "ok";
    case "error":
      return "err";
    case "paused":
      return "paused";
    case null:
    case undefined:
      return "run"; // in flight
    default:
      return "idle";
  }
}
