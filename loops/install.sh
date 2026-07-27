#!/bin/bash
# install.sh — (un)load aios launchd services: the scheduled loops, the Phase-4
# poller, and the local-only dashboard.
#
# Usage: install.sh [load|unload] [service...]
#   service ∈ index-maintainer | shop-performance-review | poller | dashboard | all
#   (default: all)
#
# Selective on purpose: during the manual period you may want the dashboard and
# poller running while the nightly loop SCHEDULES stay disarmed. e.g.
#   install.sh load dashboard          # just the UI on localhost:3001
#   install.sh load dashboard poller   # UI + the jobs/approvals bridge
#   install.sh load                    # everything, including the schedules
set -eu

ACTION="${1:-load}"
[ $# -gt 0 ] && shift
WANT="${*:-all}"

HERE="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$HERE/.." && pwd)"
DASH="$REPO_ROOT/dashboard"
LA="$HOME/Library/LaunchAgents"
mkdir -p "$LA"

SCHEDULED="index-maintainer shop-performance-review"   # listing-pipeline is on-demand, no plist

want() {  # is service $1 selected?
  case " $WANT " in
    *" all "*|*" $1 "*) return 0;;
    *) return 1;;
  esac
}

install_one() {  # $1 = label, $2 = source plist, $3 = logs dir to pre-create
  local label="$1" plist="$2" logdir="$3" dest="$LA/$1.plist"
  mkdir -p "$logdir"   # launchd's StandardOut/ErrPath dirs must pre-exist
  if [ "$ACTION" = "unload" ]; then
    launchctl unload "$dest" 2>/dev/null || true
    rm -f "$dest"
    echo "unloaded $label"
  else
    cp "$plist" "$dest"
    launchctl unload "$dest" 2>/dev/null || true   # idempotent reload
    launchctl load "$dest"
    echo "loaded $label"
  fi
}

for name in $SCHEDULED; do
  want "$name" || continue
  install_one "com.chris.aios.$name" \
    "$HERE/$name/com.chris.aios.$name.plist" "$HERE/$name/logs"
done

# the Phase-4 poller (jobs + approvals bridge) lives at loops/ root, not in a
# loop dir — 60s StartInterval, logs to loops/poller-logs/.
if want poller; then
  install_one "com.chris.aios.poller" \
    "$HERE/com.chris.aios.poller.plist" "$HERE/poller-logs"
fi

# the dashboard — local-only always-on service on localhost:3001 (never
# deployed; see dashboard/README.md). `next start` serves a production build,
# so build before loading.
if want dashboard; then
  if [ "$ACTION" != "unload" ]; then
    echo "building dashboard (npm start serves the production build)…"
    ( cd "$DASH" && npm run build >/dev/null 2>&1 ) \
      || { echo "dashboard build FAILED — run 'cd dashboard && npm run build' to see why" >&2; exit 1; }
  fi
  install_one "com.chris.aios.dashboard" \
    "$DASH/com.chris.aios.dashboard.plist" "$DASH/logs"
fi

echo "done. Inspect: launchctl list | grep aios"
if [ "$ACTION" != "unload" ] && want dashboard; then
  echo "dashboard: http://localhost:3001"
fi
