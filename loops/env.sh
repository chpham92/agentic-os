#!/bin/bash
# loops/env.sh — non-secret runner env (committed). Sourced by run.sh.
# The secret (SUPABASE_SERVICE_KEY) lives in ~/.config/aios/env, chmod 600.
export REPO="/Users/chrispham/Projects/agentic-os"
export VAULT_PATH="/Users/chrispham/Desktop/Chris P HQ"
export SUPABASE_URL="https://your-project-ref.supabase.co"
# J0 notification deep-link base. Local-only by decision (2026-07-17): the link
# resolves on the Mac, is inert on the phone (intended). If a tailnet is ever
# added for phone access, change THIS ONE LINE — notification formats already
# use it. (The Telegram bot token/chat id are secret — ~/.config/aios/env.)
export DASHBOARD_BASE_URL="http://localhost:3001"
