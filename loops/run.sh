#!/bin/bash
# loops/run.sh <loop-name> — the launchd entrypoint. Orchestrates one loop:
# env -> pause check -> RUN_ID/NOTE_PATH -> render prompt -> claude -p ->
# hand result to report.py (which owns ALL bookkeeping). Bash 3.2 safe.
set -u

NAME="${1:-}"
[ -n "$NAME" ] || { echo "usage: run.sh <loop-name> [triggered_by] [job_id]" >&2; exit 2; }
# how this run was triggered (runs.triggered_by ∈ scheduled/manual/dashboard).
# Default scheduled so existing plists (run.sh <name>) are unchanged; the Phase-4
# poller passes `dashboard <job_id>` when a dashboard button queued the run.
TRIGGERED_BY="${2:-scheduled}"
JOB_ID="${3:-}"
case "$TRIGGERED_BY" in
  scheduled|manual|dashboard) ;;
  *) echo "triggered_by must be scheduled|manual|dashboard, got: $TRIGGERED_BY" >&2; exit 2;;
esac

HERE="$(cd "$(dirname "$0")" && pwd)"
. "$HERE/env.sh"
# secret env is optional — its absence just means report.py spools + continues
[ -f "$HOME/.config/aios/env" ] && . "$HOME/.config/aios/env"

# BILLING GUARD: loops must draw from the Max subscription, NOT the metered API
# account (PLAN model policy assumes the plan). ANTHROPIC_API_KEY is exported in
# ~/.bashrc (for the separate loop-engineering project) and would route claude -p
# to pay-per-token billing. Unset it here so claude falls back to the logged-in
# subscription (OAuth). If a loop ever legitimately needs the API key, scope it
# to that loop, don't re-export it globally.
unset ANTHROPIC_API_KEY ANTHROPIC_AUTH_TOKEN

# Resolve the claude binary explicitly — launchd's login shell often lacks
# ~/.local/bin on PATH, so `claude` alone would not be found.
CLAUDE_BIN="${CLAUDE_BIN:-}"
if [ -z "$CLAUDE_BIN" ]; then
  CLAUDE_BIN="$(command -v claude 2>/dev/null || true)"
fi
for c in "$HOME/.local/bin/claude" "$HOME/.claude/local/claude"; do
  [ -n "$CLAUDE_BIN" ] && break
  [ -x "$c" ] && CLAUDE_BIN="$c"
done
[ -n "$CLAUDE_BIN" ] || { echo "claude CLI not found (set CLAUDE_BIN)" >&2; exit 2; }

LOOP_DIR="$HERE/$NAME"
[ -d "$LOOP_DIR" ] || { echo "no such loop: $NAME" >&2; exit 2; }
MODEL="$(tr -d '[:space:]' < "$LOOP_DIR/model")"
[ -n "$MODEL" ] || { echo "no pinned model in $LOOP_DIR/model" >&2; exit 2; }  # Prime rule 4

TODAY="$(date +%F)"
mkdir -p "$LOOP_DIR/logs"

# --- pause gate (cost guard / human) --------------------------------------
if [ -f "$LOOP_DIR/.paused" ]; then
  RUN_ID="$TODAY-$NAME-paused"
  python3 "$HERE/report.py" paused "$NAME" "$RUN_ID" "$MODEL"
  echo "[run] $NAME is paused (.paused present); skipped" >&2
  exit 0
fi

# --- RUN_ID (per-day sequence from ledger) + NOTE_PATH ---------------------
SEQ="$(grep -c "\"$TODAY-$NAME-" "$REPO/ledger/ledger.jsonl" 2>/dev/null)"
SEQ=$(( ${SEQ:-0} + 1 ))
RUN_ID="$TODAY-$NAME-$(printf '%02d' "$SEQ")"
NOTE_DIR="$VAULT_PATH/aios/$NAME"
NOTE_PATH="$NOTE_DIR/$TODAY-$NAME.md"
OUT_DIR="$LOOP_DIR/out/$RUN_ID"
mkdir -p "$NOTE_DIR" "$OUT_DIR"

# --- render prompt (placeholder substitution, no envsubst dependency) ------
RENDERED="$(mktemp)"; trap 'rm -f "$RENDERED" "$RESULT"' EXIT
RUN_ID="$RUN_ID" NOTE_PATH="$NOTE_PATH" VAULT_PATH="$VAULT_PATH" \
OUT_DIR="$OUT_DIR" TODAY="$TODAY" ETSY_DROP_PATH="${ETSY_DROP_PATH:-}" \
python3 - "$LOOP_DIR/prompt.md" "$RENDERED" <<'PY'
import os, sys
src, dst = sys.argv[1], sys.argv[2]
t = open(src, encoding="utf-8").read()
for k in ("RUN_ID","NOTE_PATH","VAULT_PATH","OUT_DIR","TODAY","ETSY_DROP_PATH"):
    t = t.replace("{{%s}}" % k, os.environ[k])
open(dst, "w", encoding="utf-8").write(t)
PY

# --- record the start, then invoke Claude ---------------------------------
python3 "$HERE/report.py" start "$NAME" "$RUN_ID" "$MODEL" "$TRIGGERED_BY" "$JOB_ID"
START_TS="$(date +%s)"   # for the note-freshness dual-write check

RESULT="$(mktemp)"
MAX_TURNS="$(cat "$LOOP_DIR/max_turns" 2>/dev/null || echo 40)"
cd "$REPO" || exit 1
"$CLAUDE_BIN" -p "$(cat "$RENDERED")" \
  --model "$MODEL" \
  --output-format json \
  --max-turns "$MAX_TURNS" \
  --permission-mode bypassPermissions \
  > "$RESULT" 2>>"$LOOP_DIR/logs/claude.err"

# --- hand everything to the bookkeeping brain ------------------------------
python3 "$HERE/report.py" finish "$NAME" "$RUN_ID" "$MODEL" "$NOTE_PATH" "$RESULT" "$OUT_DIR" "$START_TS"
