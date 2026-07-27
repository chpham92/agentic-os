#!/usr/bin/env python3
"""
loops/poller.py — the Phase-4 local half (designed 2026-07-13, dashboard/README.md).

The dashboard (on Vercel) and this Mac never talk directly: Supabase is the sole
rendezvous. The dashboard only *inserts* `jobs` rows and *decides* `approvals`
(pending->approved via the decide_approval RPC). This poller — running locally
with the service key — is the only actor that performs side effects:

  • claims queued jobs (atomic claim_next_job RPC) and runs them via run.sh
  • actions approved-but-unactioned approvals by kind (resume paused loops, etc.)

One cycle per invocation, then exit. launchd fires it on StartInterval (60s) and
serializes per-label, so overlap protection is free — no lockfile, and a crash
just self-heals next tick. Run by hand during the manual period:
`python3 loops/poller.py --once` (identical single-cycle behavior).

Python 3.9 stdlib only; reuses report.py for all table writes (spool included).
"""
from __future__ import annotations
import json, os, re, subprocess, sys, urllib.request, urllib.parse
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent

def _load_env():
    """Populate os.environ from env.sh + ~/.config/aios/env so the poller behaves
    identically under launchd and a bare `python3 loops/poller.py`. Already-set
    env wins — we never override an explicitly-exported var."""
    for f in (HERE / "env.sh", Path.home() / ".config" / "aios" / "env"):
        if not f.exists():
            continue
        for line in f.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("export "):
                line = line[7:]
            if "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

_load_env()
import report  # noqa: E402 — must follow _load_env so its module consts see the env
import publish_listing  # noqa: E402 — reads PRINTIFY_* from the env loaded above

SUPABASE_URL = os.environ.get("SUPABASE_URL", "").rstrip("/")
SERVICE_KEY = os.environ.get("SUPABASE_SERVICE_KEY", "")

# --------------------------------------------------------------------------- #
# Supabase reads/RPC (writes go through report._request for spool-on-failure)
# --------------------------------------------------------------------------- #

def _api(method: str, path: str, body=None, prefer: str | None = None):
    """One PostgREST/RPC call with the service key. Raises on transport error;
    callers wrap so one failed cycle-section doesn't abort the whole tick."""
    url = f"{SUPABASE_URL}/rest/v1/{path}"
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("apikey", SERVICE_KEY)
    req.add_header("Authorization", f"Bearer {SERVICE_KEY}")
    req.add_header("Content-Type", "application/json")
    if prefer:
        req.add_header("Prefer", prefer)
    with urllib.request.urlopen(req, timeout=20) as resp:
        raw = resp.read().decode("utf-8")
        return json.loads(raw) if raw.strip() else None

# --------------------------------------------------------------------------- #
# Jobs: claim -> run.sh -> mark done/error
# --------------------------------------------------------------------------- #

def _valid_loop(loop: str) -> bool:
    # the jobs INSERT policy pins status+requested_by but NOT the free-text loop
    # column, so validate here before shelling out: a real, direct loop dir only.
    return bool(re.fullmatch(r"[a-z][a-z0-9-]*", loop or "")) and (HERE / loop).is_dir()

def _mark_job(job_id: str, **fields):
    report._request("jobs", fields, "PATCH", {"id": job_id})

def _run_job(job: dict):
    job_id, loop = job["id"], (job.get("loop") or "")
    if not _valid_loop(loop):  # never guess a loop name
        _mark_job(job_id, status="error", finished_at=report._now(),
                  error=f"unknown/invalid loop: {loop!r}")
        print(f"[poller] job {job_id}: invalid loop {loop!r}", file=sys.stderr)
        return
    _mark_job(job_id, status="running")
    rc = subprocess.call(["bash", str(HERE / "run.sh"), loop, "dashboard", job_id],
                         cwd=str(REPO))
    if rc == 0:
        _mark_job(job_id, status="done", finished_at=report._now())
    else:
        _mark_job(job_id, status="error", finished_at=report._now(),
                  error=f"run.sh exited {rc}")
    print(f"[poller] job {job_id} ({loop}) -> rc={rc}", file=sys.stderr)

def _drain_jobs() -> int:
    """Claim + run queued jobs until the queue is empty. The atomic RPC (not the
    status PATCHes) is what guarantees a job runs once."""
    n = 0
    while True:
        rows = _api("POST", "rpc/claim_next_job", body={}, prefer="return=representation")
        if not rows:
            break
        n += 1
        _run_job(rows[0])
    return n

# --------------------------------------------------------------------------- #
# Approvals: action the approved-but-unactioned ones (approved != actioned)
# --------------------------------------------------------------------------- #

def _mark_actioned(ap_id: str, result: str):
    report._request("approvals",
                    {"status": "actioned", "actioned_at": report._now(),
                     "action_result": result[:500]},
                    "PATCH", {"id": ap_id})

def _action_one(ap: dict):
    kind, ap_id = ap.get("kind"), ap["id"]
    if kind == "cost_anomaly":
        # approving a cost anomaly IS the decision to resume: drop the .paused flag.
        loop = ap.get("loop") or ""
        paused = HERE / loop / ".paused"
        if paused.exists():
            paused.unlink()
            _mark_actioned(ap_id, f"resumed {loop}: removed .paused")
        else:
            _mark_actioned(ap_id, f"{loop}: no .paused present (already resumed?)")
        print(f"[poller] cost_anomaly {ap_id}: resumed {loop}", file=sys.stderr)
    elif kind == "publish_listing":
        # Enabled 2026-07-14 after the validate-first manual publish (Prime rule 2)
        # — husky dad hat, Etsy 4538085504. See publish_listing.py for what that
        # live run taught. This is the only action that touches the live shop.
        try:
            result = publish_listing.publish(ap.get("payload") or {})
            _mark_actioned(ap_id, result)
            print(f"[poller] publish_listing {ap_id}: {result}", file=sys.stderr)
        except publish_listing.PublishError as exc:
            # Leave it approved-but-unactioned: it stays visible on /approvals and
            # a human decides. Never mark actioned on a failure — that would hide
            # a half-published listing. Never auto-retry: a retry after a timeout
            # could double-publish.
            report._request("approvals", {"action_result": f"FAILED: {exc}"[:500]},
                            "PATCH", {"id": ap_id})
            print(f"[poller] publish_listing {ap_id} FAILED: {exc}", file=sys.stderr)
    elif kind == "skill_edit":
        # never auto-applied in v1 (Prime rule 3): the human merges, then marks it.
        print(f"[poller] skill_edit {ap_id} approved; apply manually (not auto-applied)",
              file=sys.stderr)
    else:
        print(f"[poller] approval {ap_id} kind={kind!r}: no handler; skipping",
              file=sys.stderr)

def _action_approvals() -> int:
    rows = _api("GET", "approvals?select=*&status=eq.approved&actioned_at=is.null"
                       "&order=created_at.asc") or []
    for ap in rows:
        _action_one(ap)
    return len(rows)

# --------------------------------------------------------------------------- #

def cycle():
    report.cmd_flush()  # retry any spooled rows first
    jobs = approvals = 0
    try:
        jobs = _drain_jobs()
    except Exception as exc:  # noqa: BLE001 — a bad tick must not kill the poller
        print(f"[poller] jobs cycle failed: {exc}", file=sys.stderr)
    try:
        approvals = _action_approvals()
    except Exception as exc:  # noqa: BLE001
        print(f"[poller] approvals cycle failed: {exc}", file=sys.stderr)
    if jobs or approvals:
        print(f"[poller] cycle: {jobs} job(s), {approvals} approval(s)", file=sys.stderr)

def main() -> int:
    if not (SUPABASE_URL and SERVICE_KEY):
        print("[poller] SUPABASE_URL / SUPABASE_SERVICE_KEY missing "
              "(~/.config/aios/env); nothing to poll", file=sys.stderr)
        return 1
    cycle()  # one cycle, then exit; launchd StartInterval provides the cadence
    return 0

if __name__ == "__main__":
    sys.exit(main())
