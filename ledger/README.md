# ledger — append-only run cost log

`ledger.jsonl` — one JSON object per line, one line per run. Append only; never
edit or rewrite history (CLAUDE.md, Prime rule 5).

```json
{"ts": "2026-07-09T21:30:00", "run_id": "2026-07-09-index-maintainer-01",
 "loop": "index-maintainer", "model": "claude-haiku-4-5", "tokens_in": 12000,
 "tokens_out": 3500, "cost_usd": 0.021, "outcome": "ok", "notes": ""}
```

- `run_id` matches the vault note's frontmatter `run_id`; the note's `tokens` is `tokens_in + tokens_out`.
- `outcome`: `ok` | `error` | `paused`.
- Manual sessions doing loop-type work may append rows too; loops must.
- Budget rule: a loop exceeding 2× its trailing-average token spend gets flagged
  and paused, not silently continued. Until the dashboard exists, the check is
  part of each loop's prompt (read your own trailing runs before writing).
