# listing-pipeline

- **Cadence:** on-demand in v1 (no plist yet — "scheduled later" per PLAN). Run with `loops/run.sh listing-pipeline`.
- **Model:** `claude-sonnet-5` (pinned) — output is human-reviewed anyway.
- **Budget:** `max_turns` 40.
- **Job:** takes the oldest design from `$VAULT_PATH/aios/_listing-queue/`, drafts the listing via `listing-writer` (tag gate enforced), confirms the Printify draft product, and writes a `publish_listing` **approval** — then STOPS. **Never publishes** (Prime rule 6); the publish action happens on approval, elsewhere (Phase 4 wires the dashboard→runner publish step).
- **Queue an item:** drop a `.md` in `aios/_listing-queue/` describing the design (breed, product, blueprint id, offered colors, mockup/design paths).
