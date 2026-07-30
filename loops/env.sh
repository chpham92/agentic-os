#!/bin/bash
# loops/env.sh — non-secret runner env (committed). Sourced by run.sh.
# REPO/VAULT_PATH/SUPABASE_URL are per-machine, not secrets — set them in
# ~/.config/aios/env (sourced after this file, so it overrides these
# placeholders) rather than editing this file with your real paths.
# The secret (SUPABASE_SERVICE_KEY) lives in the same local file, chmod 600.
export REPO="${REPO:-/absolute/path/to/agentic-os}"
export VAULT_PATH="${VAULT_PATH:-/absolute/path/to/your/vault}"
export SUPABASE_URL="${SUPABASE_URL:-https://your-project-ref.supabase.co}"
# J0 notification deep-link base. Local-only by decision (2026-07-17): the link
# resolves on the Mac, is inert on the phone (intended). If a tailnet is ever
# added for phone access, change THIS ONE LINE — notification formats already
# use it. (The Telegram bot token/chat id are secret — ~/.config/aios/env.)
export DASHBOARD_BASE_URL="http://localhost:3001"
