# shop-performance-review

- **Cadence:** weekly Monday 07:00 (launchd).
- **Model:** `claude-opus-4-8` (pinned) — real judgment, 52×/yr.
- **Budget:** `max_turns` 50.
- **Job:** wraps the `shop-performance-review` skill. Reads the newest Etsy drop (`~/Desktop/Etsy/`), writes the review note + `metrics.jsonl` + `approvals.jsonl` sidecars. Reports & flags only — never changes ads/prices/listings.
- **Precondition:** Chris drops the week's CSV + Stats/Ads screenshots in `~/Desktop/Etsy/`; if no new data, the loop writes "no new drop; skipped" and exits ok.
- **Run manually:** `loops/run.sh shop-performance-review`.
