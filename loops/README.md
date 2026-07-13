# loops/ — runner architecture (designed 2026-07-12, Fable session)

A loop = **launchd firing a dumb, deterministic runner script** that wraps one
headless `claude -p` call. No custom orchestration (Standing decision 4). This
file is the implementation spec: `run.sh`, the plists, and the per-loop prompt
files are written FROM this contract (Opus session).

## The one architectural decision that matters

**Bookkeeping is the runner's job, never the LLM's.** The Claude session inside
a loop only reads/writes *files* (its vault note, optional sidecar JSONL). The
runner — plain bash — owns every Supabase write, the ledger append, cost
parsing, and the cost guard. Why: `claude -p --output-format json` already
returns exact usage/cost deterministically; prompting an LLM to curl its own
telemetry is the unreliable version of a solved problem. Rules 1 and 5 become
infrastructure, not instruction-following.

## Anatomy of a loop

```
loops/<name>/
├── prompt.md      # versioned prompt, {{PLACEHOLDER}} substitution (never inline in plist)
├── model          # one line, e.g. claude-haiku-4-5-20251001 — Prime rule 4
├── com.chris.aios.<name>.plist   # symlinked/copied into ~/Library/LaunchAgents
├── README.md      # cadence · pinned model · budget ceiling
├── logs/          # launchd StandardOut/ErrPath (gitignored)
└── out/<RUN_ID>/  # sidecars written by the Claude session (gitignored)
```

Prompt placeholders the runner substitutes (python3 string replace, no envsubst
dependency): `{{RUN_ID}}`, `{{NOTE_PATH}}`, `{{VAULT_PATH}}`, `{{OUT_DIR}}`,
`{{TODAY}}`.

## run.sh contract (generic: `run.sh <loop-name>`)

1. Source `loops/env.sh` (repo, non-secret: `REPO`, `VAULT_PATH`,
   `SUPABASE_URL`) then `~/.config/aios/env` (chmod 600, secret:
   `SUPABASE_SERVICE_KEY`). Missing key ⇒ log locally and continue — a network
   problem must never stop the vault write.
2. **Flush spool** (below) — retry any rows that failed to upload previously.
3. **Pause check:** if `loops/<name>/.paused` exists ⇒ insert a `runs` row with
   `outcome='paused'`, zero tokens, exit 0. (Un-pausing = human deletes the
   file / approves the `cost_anomaly` approval.)
4. Compute `RUN_ID=$(date +%F)-<name>-NN` (NN = per-day sequence from ledger),
   `NOTE_PATH="$VAULT_PATH/aios/<name>/$(date +%F)-<name>.md"` (CLAUDE.md
   naming; same-day rerun appends to the same note).
5. Insert `runs` row (started, outcome NULL). Render prompt → temp file.
6. Invoke, from `$REPO` so project CLAUDE.md loads:
   `claude -p "$(cat rendered)" --model "$(cat loops/<name>/model)"
   --output-format json --max-turns <per-loop cap> --permission-mode bypassPermissions`
   *(bypass is a v1 decision: single-user Mac, narrow prompts, budget-capped by
   max-turns. Revisit if a loop ever takes untrusted input.)*
7. Parse JSON result with python3 (stock 3.9 — **no jq dependency**; bash 3.2 —
   **no associative arrays**): tokens in/out, `total_cost_usd`, `duration_ms`,
   `is_error`.
8. **Verify the dual write:** `NOTE_PATH` must exist ⇒ else outcome=`error`
   ("prose missing"). Then update `runs`, insert `costs`, append
   `ledger/ledger.jsonl` (same fields as ledger README).
9. **Upload sidecars** `out/<RUN_ID>/metrics.jsonl` and `approvals.jsonl` if the
   loop produced them (one JSON object per line, matching table columns; runner
   stamps `run_id`). This is how loop-specific structure (review KPIs, publish
   requests) reaches Supabase without the LLM touching the network.
10. **Cost guard (Prime rule 5):** compare this run's **`cost_usd`** to the
    trailing-average $ of the last 5 `ok` runs (from ledger.jsonl —
    offline-safe). Cost, not raw tokens: cache-read tokens inflate the token
    total wildly (one index-maintainer run logged 860k "tokens" for $0.15), so
    dollars are the honest "spend" measure. If >2× **and** > $0.10 (a floor so
    cheap-loop noise can't pause it): `touch .paused` + insert `approvals` row
    (`kind='cost_anomaly'`). Flagged and paused, never silently continued.

**Spool:** any failed Supabase POST appends the row to
`loops/.spool/<table>.jsonl`; step 2 retries on every subsequent run. Loops
stay functional fully offline — Supabase is eventually-consistent UI state,
the vault is the memory.

**Supabase writes:** plain `curl` to PostgREST
(`$SUPABASE_URL/rest/v1/<table>`, service key header, `Prefer:
return=minimal`). No SDK, no daemon.

## launchd conventions

- Label `com.chris.aios.<name>`; plist lives in the loop dir, installed to
  `~/Library/LaunchAgents/` (copy, then `launchctl load`).
- `ProgramArguments`: `/bin/bash`, `-lc`, `cd <REPO> && loops/run.sh <name>`.
- `StartCalendarInterval` for cadence; `RunAtLoad` false;
  `StandardOutPath`/`StandardErrorPath` → `loops/<name>/logs/`.
- The plist never contains a prompt or a model — those live in versioned files.

## The three v1 loops (per PLAN + model policy)

| Loop | Cadence | Model (pinned) | Budget note |
|---|---|---|---|
| `index-maintainer` | nightly 02:30 | `claude-haiku-4-5-20251001` | runs 365×/yr — cost dominates; regenerate stale `_index.md` files only |
| `shop-performance-review` | weekly Mon 07:00 | `claude-opus-4-8` | wraps the existing skill; CSV/screenshots must be in the drop folder |
| `listing-pipeline` | on-demand (`run.sh listing-pipeline`), scheduled later | `claude-sonnet-5` | drafts only; publish goes to `approvals` — **never publishes itself** (Prime rule 6) |

Effort stays default in every loop; never `max` in a scheduled job (model
policy). Every prompt ends with the close-the-loop self-eval (Prime rule 3):
append it to the vault note; propose skill edits as an `approvals` sidecar row,
never self-apply.
