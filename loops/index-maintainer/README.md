# index-maintainer

- **Cadence:** nightly 02:30 (launchd `StartCalendarInterval`).
- **Model:** `claude-haiku-4-5-20251001` (pinned in `model`) — runs 365×/yr, cost dominates.
- **Budget:** `max_turns` 30. Mechanical; flagged/paused at 2× trailing-token avg.
- **Job:** sync every existing `_index.md` in the vault to the files actually present. Touches ONLY `_index.md` files (its designated scope; the one loop allowed to write index files vault-wide) — never content notes.
- **Run manually:** `loops/run.sh index-maintainer`.
