#!/usr/bin/env python3
"""
loops/report.py — the runner's deterministic bookkeeping brain.

Called by run.sh; never by the LLM. Owns every Supabase write, the ledger
append, cost parsing, dual-write verification, sidecar upload, and the cost
guard. Python 3.9 stdlib only (urllib, json) — no SDK, no jq, no deps.

Subcommands:
  flush                              retry spooled Supabase rows
  start   <loop> <run_id> <model> <triggered_by>
  finish  <loop> <run_id> <model> <note_path> <result_json> <out_dir>
  paused  <loop> <run_id> <model>

Env (exported by run.sh): SUPABASE_URL, SUPABASE_SERVICE_KEY (optional — absent
just means spool-and-continue), REPO.
"""
from __future__ import annotations
import json, os, sys, urllib.request, urllib.error, urllib.parse
from datetime import date, datetime, timezone
from pathlib import Path

REPO = Path(os.environ.get("REPO", Path(__file__).resolve().parents[1]))
LEDGER = REPO / "ledger" / "ledger.jsonl"
SPOOL = REPO / "loops" / ".spool"
SUPABASE_URL = os.environ.get("SUPABASE_URL", "").rstrip("/")
SERVICE_KEY = os.environ.get("SUPABASE_SERVICE_KEY", "")

# J0 notification channel (loops/notify.py). Best-effort and firewalled: a
# notification failure — or notify.py being absent entirely — must never affect
# bookkeeping. So the import and every call is wrapped; report.py owns the DB
# row (durable), notify is only the unprompted ping on top of it.
try:
    import notify as _notify
except Exception:  # noqa: BLE001
    _notify = None

def _notify_safe(status: str, loop, title: str, href: str = "/"):
    if _notify is None:
        return
    try:
        _notify.send(status, loop, title, href)
    except Exception as exc:  # noqa: BLE001 — never let a ping break the run record
        print(f"[report] notify failed ({exc})", file=sys.stderr)

def _now() -> str:
    return datetime.now(timezone.utc).isoformat()

# --------------------------------------------------------------------------- #
# Supabase (PostgREST) with offline spool
# --------------------------------------------------------------------------- #

def _spool(table: str, row: dict, method: str = "POST", match: dict | None = None):
    SPOOL.mkdir(parents=True, exist_ok=True)
    with (SPOOL / f"{table}.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"method": method, "match": match, "row": row}) + "\n")

def _request(table: str, row: dict, method: str = "POST", match: dict | None = None) -> bool:
    """One PostgREST call. Returns True on success; on any failure, spools + False."""
    if not (SUPABASE_URL and SERVICE_KEY):
        _spool(table, row, method, match)
        return False
    url = f"{SUPABASE_URL}/rest/v1/{table}"
    if method == "PATCH" and match:
        q = "&".join(f"{k}=eq.{urllib.parse.quote(str(v))}" for k, v in match.items())
        url += f"?{q}"
    body = json.dumps(row).encode("utf-8")
    req = urllib.request.Request(url, data=body, method=method)
    req.add_header("apikey", SERVICE_KEY)
    req.add_header("Authorization", f"Bearer {SERVICE_KEY}")
    req.add_header("Content-Type", "application/json")
    req.add_header("Prefer", "return=minimal,resolution=merge-duplicates")
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return 200 <= resp.status < 300
    except Exception as exc:  # noqa: BLE001 — any failure spools, never crashes the loop
        print(f"[report] {table} {method} failed ({exc}); spooled", file=sys.stderr)
        _spool(table, row, method, match)
        return False

def cmd_flush():
    if not SPOOL.exists():
        return
    # FK-dependency order: parents (runs, jobs) before children that reference
    # them (costs, metrics, approvals all FK -> runs.run_id). Alphabetical order
    # inserts children first and PostgREST returns 409 on the FK violation.
    order = {"runs": 0, "jobs": 0, "costs": 1, "metrics": 1, "approvals": 1}
    files = sorted(SPOOL.glob("*.jsonl"), key=lambda p: (order.get(p.stem, 2), p.stem))
    for f in files:
        table = f.stem
        lines = f.read_text(encoding="utf-8").splitlines()
        f.unlink()  # re-spooled by _request on repeat failure
        for line in lines:
            if not line.strip():
                continue
            e = json.loads(line)
            _request(table, e["row"], e.get("method", "POST"), e.get("match"))

# --------------------------------------------------------------------------- #
# Ledger (append-only, offline-safe source of truth for the cost guard)
# --------------------------------------------------------------------------- #

def _ledger_append(entry: dict):
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    with LEDGER.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry) + "\n")

def _trailing_avg_cost(loop: str, n: int = 5) -> float | None:
    """Trailing average of actual $ spend on prior ok runs. Cost — not raw token
    counts, which cache reads inflate wildly — is the honest 'spend' measure."""
    if not LEDGER.exists():
        return None
    costs = []
    for line in LEDGER.read_text(encoding="utf-8").splitlines():
        try:
            e = json.loads(line)
        except Exception:
            continue
        if e.get("loop") == loop and e.get("outcome") == "ok":
            costs.append(e.get("cost_usd", 0) or 0)
    costs = costs[-n:]
    return sum(costs) / len(costs) if costs else None

# --------------------------------------------------------------------------- #
# Subcommands
# --------------------------------------------------------------------------- #

def cmd_start(loop, run_id, model, triggered_by, job_id=""):
    row = {"run_id": run_id, "loop": loop, "model": model,
           "triggered_by": triggered_by, "started_at": _now()}
    if job_id:  # dashboard-triggered runs link back to their jobs row (uuid FK);
        row["job_id"] = job_id  # omit when empty — the column is a uuid, not ''
    _request("runs", row)

def cmd_paused(loop, run_id, model):
    _request("runs", {"run_id": run_id, "loop": loop, "model": model,
                      "triggered_by": "scheduled", "started_at": _now(),
                      "finished_at": _now(), "outcome": "paused",
                      "tokens_in": 0, "tokens_out": 0, "cost_usd": 0,
                      "summary": "skipped — loop is paused (.paused present)"})
    _ledger_append({"ts": _now(), "run_id": run_id, "loop": loop, "model": model,
                    "tokens_in": 0, "tokens_out": 0, "cost_usd": 0,
                    "outcome": "paused", "notes": "paused"})

def _upload_sidecar(out_dir: Path, name: str, table: str, run_id: str, loop: str):
    """Upload a sidecar's rows; return the list of rows (callers use it to notify
    on approval rows — the count is just len())."""
    f = out_dir / name
    if not f.exists():
        return []
    rows = []
    for line in f.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        row.setdefault("run_id", run_id)
        row.setdefault("loop", loop)
        _request(table, row)
        rows.append(row)
    return rows

def cmd_finish(loop, run_id, model, note_path, result_json, out_dir, started_epoch="0"):
    note = Path(note_path)
    out = Path(out_dir)
    try:
        started = float(started_epoch)
    except (TypeError, ValueError):
        started = 0.0
    # parse claude -p --output-format json
    try:
        data = json.loads(Path(result_json).read_text(encoding="utf-8"))
    except Exception as exc:
        data = {"is_error": True, "result": f"unparseable result json: {exc}"}
    usage = data.get("usage", {}) or {}
    tin = (usage.get("input_tokens", 0) or 0) + (usage.get("cache_read_input_tokens", 0) or 0) \
        + (usage.get("cache_creation_input_tokens", 0) or 0)
    tout = usage.get("output_tokens", 0) or 0
    cost = data.get("total_cost_usd", 0) or 0
    dur = data.get("duration_ms", 0) or 0
    claude_err = bool(data.get("is_error"))

    # dual-write verification (Prime rule 1): the prose note must exist, be
    # non-empty, AND be FRESH — modified after this run started. Freshness
    # matters: a stale note from a prior run would otherwise pass while the LLM
    # wrote its real note to some other (improvised) filename.
    exists = note.exists() and note.stat().st_size > 0
    fresh = exists and (started <= 0 or note.stat().st_mtime >= started - 2)
    prose_ok = exists and fresh
    if claude_err:
        outcome, err = "error", str(data.get("result", ""))[:500]
    elif not exists:
        outcome, err = "error", f"dual-write failed: vault note missing/empty ({note})"
    elif not fresh:
        outcome, err = "error", f"dual-write failed: note not written this run ({note}); LLM wrote elsewhere?"
    else:
        outcome, err = "ok", None

    # fill the note's `tokens: PENDING` frontmatter (LLM can't count its own tokens)
    if prose_ok:
        try:
            txt = note.read_text(encoding="utf-8")
            if "tokens: PENDING" in txt:
                note.write_text(txt.replace("tokens: PENDING", f"tokens: {tin + tout}"), encoding="utf-8")
        except Exception:
            pass

    vault_rel = str(note).replace(str(Path(os.environ.get("VAULT_PATH", ""))).rstrip("/") + "/", "") \
        if os.environ.get("VAULT_PATH") else str(note)

    _request("runs", {"finished_at": _now(), "outcome": outcome,
                      "tokens_in": tin, "tokens_out": tout, "cost_usd": round(cost, 4),
                      "duration_ms": dur, "vault_note": vault_rel, "error": err},
             method="PATCH", match={"run_id": run_id})
    _request("costs", {"ts": _now(), "run_id": run_id, "loop": loop, "model": model,
                       "tokens_in": tin, "tokens_out": tout, "cost_usd": round(cost, 4),
                       "outcome": outcome, "source": "loop"})

    # cost guard baseline: trailing avg $ of PRIOR ok runs — computed BEFORE this
    # run is appended, so a spike can't inflate its own baseline.
    avg = _trailing_avg_cost(loop)

    _ledger_append({"ts": _now(), "run_id": run_id, "loop": loop, "model": model,
                    "tokens_in": tin, "tokens_out": tout, "cost_usd": round(cost, 4),
                    "outcome": outcome, "notes": err or ""})

    if outcome == "ok":
        _upload_sidecar(out, "metrics.jsonl", "metrics", run_id, loop)
        # Each uploaded approval is a human gate → a J0 flagged notification.
        # The row's own `title` is the one-liner; if its payload carries a price
        # we append it (decision C: a publish push should carry the number you'd
        # act on). Defensive on payload keys — missing just means title-only.
        for r in _upload_sidecar(out, "approvals.jsonl", "approvals", run_id, loop):
            payload = r.get("payload") or {}
            price = payload.get("price_usd") or payload.get("price")
            title = r.get("title", "approval needed")
            if price:
                title = f"{title} · ${price}"
            _notify_safe("flagged", r.get("loop", loop), title, "/approvals")

    # cost guard (Prime rule 5): >2x trailing-average $ spend → pause + approval.
    # $0.10 floor so trivial run-to-run noise can't pause a cheap loop.
    if outcome == "ok" and avg and cost > 2 * avg and cost > 0.10:
        (REPO / "loops" / loop / ".paused").write_text(
            f"auto-paused {run_id}: ${cost:.4f} > 2x trailing avg ${avg:.4f}\n")
        _request("approvals", {"run_id": run_id, "loop": loop, "kind": "cost_anomaly",
                               "title": f"{loop} paused — cost spike (${cost:.4f} vs ~${avg:.4f} avg)",
                               "payload": {"run_id": run_id, "cost_usd": round(cost, 4),
                                           "trailing_avg_usd": round(avg, 4),
                                           "tokens_in": tin, "tokens_out": tout},
                               "status": "pending"})
        print(f"[report] COST GUARD tripped for {loop}: ${cost:.4f} > 2x ${avg:.4f}; paused", file=sys.stderr)
        _notify_safe("paused", loop,
                     f"Cost spike (${cost:.4f} vs ~${avg:.4f} avg) — paused, resume?",
                     "/approvals")

    # A failed run is the other J0 trigger — a silent 3-day failure is exactly
    # the gap this channel closes. The DB row + ledger are written above, so the
    # /runs link resolves to a real record.
    if outcome == "error":
        _notify_safe("error", loop, (err or "run failed")[:160], "/runs")

    print(f"[report] {run_id} {outcome} tokens={tin + tout} cost=${cost:.4f}")
    return 0 if outcome == "ok" else 1

def main():
    if len(sys.argv) < 2:
        sys.exit("usage: report.py <flush|start|finish|paused> ...")
    cmd, a = sys.argv[1], sys.argv[2:]
    cmd_flush()  # every invocation flushes the spool first
    if cmd == "flush":
        return 0
    if cmd == "start":
        cmd_start(*a[:5]); return 0
    if cmd == "paused":
        cmd_paused(*a[:3]); return 0
    if cmd == "finish":
        return cmd_finish(*a[:7])
    sys.exit(f"unknown subcommand: {cmd}")

if __name__ == "__main__":
    sys.exit(main())
