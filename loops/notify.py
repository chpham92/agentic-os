#!/usr/bin/env python3
"""
loops/notify.py — J0 notification channel (Telegram). The dual-write's THIRD
write: it fires ONLY when a row is approval-flagged or a run status is `error`,
so a loop's result reaches Chris unprompted instead of only sitting in the
dashboard. Routine `ok` runs stay silent — that silence is load-bearing (J0
failure mode: a channel that pings on every run trains you to ignore it).

Called by report.py (the one deterministic writer) and runnable standalone for
setup/testing. Python 3.9 stdlib only (urllib) — mirrors report.py, no SDK.

A notification is BEST-EFFORT: any failure logs to stderr and returns False. It
never raises, never crashes the loop, and is never spooled/retried — a stale
alert is worthless, and the Supabase row is the durable record. Absent creds =>
silent no-op, so the whole system runs fine before J0 is wired.

Reachability decision (2026-07-17, logged in CLAUDE.md): the dashboard is
local-only by choice, so the link is intended to resolve on the Mac and be inert
on the phone. The push therefore carries enough to UNDERSTAND (loop, status,
title) without opening anything; the link is for acting once you're back at the
machine. If a tailnet is ever added, change DASHBOARD_BASE_URL — one line — and
every notification format is already correct (href stays relative in the model).

Credentials (in ~/.config/aios/env, chmod 600 — the runner's own store, per the
credential-blast-radius boundary; NEVER a global shell export, NEVER the
dashboard, NEVER NEXT_PUBLIC_):
  TELEGRAM_BOT_TOKEN   from @BotFather
  TELEGRAM_CHAT_ID     your numeric chat id  (`python3 notify.py chatid` finds it)
Non-secret (in loops/env.sh, committed):
  DASHBOARD_BASE_URL   default http://localhost:3001
"""
from __future__ import annotations
import json, os, sys, urllib.request, urllib.parse

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")
BASE_URL = os.environ.get("DASHBOARD_BASE_URL", "http://localhost:3001").rstrip("/")
API = "https://api.telegram.org"

# The status glyph carries the dashboard's color language (red error / amber
# flagged / purple paused) into the one surface globals.css can't reach — a chat
# message. Telegram is a text channel, so a single leading glyph is an
# affordance, not decorative UI iconography.
_GLYPH = {"error": "🔴", "flagged": "🟡", "paused": "🟣", "ok": "🟢"}


def _api(method: str, payload: dict) -> bool:
    if not (TOKEN and CHAT_ID):
        print("[notify] no TELEGRAM_BOT_TOKEN/CHAT_ID set; skipped", file=sys.stderr)
        return False
    url = f"{API}/bot{TOKEN}/{method}"
    body = urllib.parse.urlencode(payload).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            if 200 <= resp.status < 300:
                return True
            print(f"[notify] {method} http {resp.status}", file=sys.stderr)
            return False
    except Exception as exc:  # noqa: BLE001 — best-effort; never crash the caller
        print(f"[notify] {method} failed ({exc})", file=sys.stderr)
        return False


def send(status: str, loop: str | None, title: str, href: str = "/") -> bool:
    """One notification. status ∈ error|flagged|paused. Returns True if sent."""
    glyph = _GLYPH.get(status, "•")
    head = f"{glyph} {status}" + (f" · {loop}" if loop else "")
    rel = href if href.startswith("/") else "/" + href
    text = f"{head}\n{title}\n{BASE_URL}{rel}"
    return _api("sendMessage", {
        "chat_id": CHAT_ID,
        "text": text,
        "disable_web_page_preview": "true",  # no ugly preview card for a localhost link
    })


def cmd_chatid() -> int:
    """Print chat ids from getUpdates so Chris can find TELEGRAM_CHAT_ID.
    Send your new bot any message first (e.g. 'hi'), then run this."""
    if not TOKEN:
        sys.exit("set TELEGRAM_BOT_TOKEN in ~/.config/aios/env and source it first")
    with urllib.request.urlopen(f"{API}/bot{TOKEN}/getUpdates", timeout=10) as resp:
        data = json.loads(resp.read())
    seen: dict = {}
    for u in data.get("result", []):
        chat = (u.get("message") or u.get("channel_post") or {}).get("chat", {})
        if chat.get("id"):
            seen[chat["id"]] = chat.get("username") or chat.get("first_name") or chat.get("title", "")
    if not seen:
        print("No chats yet — send your bot a message in Telegram, then re-run.")
        return 1
    print("Add one of these to ~/.config/aios/env:")
    for cid, who in seen.items():
        print(f"  export TELEGRAM_CHAT_ID={cid}   # {who}")
    return 0


def main() -> int:
    args = sys.argv[1:]
    if not args:
        sys.exit("usage: notify.py <test|chatid|preview|send> ...")
    cmd = args[0]
    if cmd == "chatid":
        return cmd_chatid()
    if cmd == "preview":
        # print the exact text for each status without sending (no creds needed)
        for st, loop, title, href in [
            ("flagged", "listing-pipeline", "Publish: Husky Embroidered Dad Hat · $34.99", "/approvals"),
            ("error", "shop-performance-review", "dual-write failed: vault note missing", "/runs"),
            ("paused", "listing-pipeline", "Cost spike ($0.42 vs ~$0.09 avg) — resume?", "/approvals"),
        ]:
            glyph = _GLYPH.get(st, "•")
            print(f"--- {st} ---\n{glyph} {st} · {loop}\n{title}\n{BASE_URL}{href}\n")
        return 0
    if cmd == "test":
        ok = send("flagged", "listing-pipeline",
                  "J0 test — if you can read this, the channel works.", "/approvals")
        print("sent ✓" if ok else "not sent (see stderr)")
        return 0 if ok else 1
    if cmd == "send":  # send <status> <loop> <title> [href]
        if len(args) < 4:
            sys.exit("usage: notify.py send <status> <loop> <title> [href]")
        loop = args[2] or None
        href = args[4] if len(args) > 4 else "/"
        return 0 if send(args[1], loop, args[3], href) else 1
    sys.exit(f"unknown subcommand: {cmd}")


if __name__ == "__main__":
    sys.exit(main())
