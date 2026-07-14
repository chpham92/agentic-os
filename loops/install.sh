#!/bin/bash
# loops/install.sh — (un)load the scheduled loop plists into launchd.
# Usage: install.sh [load|unload]   (default: load)
set -eu
ACTION="${1:-load}"
HERE="$(cd "$(dirname "$0")" && pwd)"
LA="$HOME/Library/LaunchAgents"
mkdir -p "$LA"
SCHEDULED="index-maintainer shop-performance-review"   # listing-pipeline is on-demand, no plist

for name in $SCHEDULED; do
  plist="$HERE/$name/com.chris.aios.$name.plist"
  dest="$LA/com.chris.aios.$name.plist"
  label="com.chris.aios.$name"
  mkdir -p "$HERE/$name/logs"   # launchd's StandardOut/ErrPath dirs must pre-exist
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
done
echo "done. Inspect: launchctl list | grep aios"
