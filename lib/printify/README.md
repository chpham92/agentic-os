# lib/printify — vendored POD publish plumbing

Ported verbatim from `~/Desktop/mockup-engine` on 2026-07-09. **Do not rewrite**
(CLAUDE.md, Layout) — this is working OAuth/API code; rebuilding it teaches nothing.

| File | From | Job |
|---|---|---|
| `printify_client.py` | `engine/printify_client.py` | Upload print file → resolve variants → create (unpublished) product |
| `etsy_client.py` | `engine/etsy_client.py` | Create **draft** listing, attach mockup images |
| `net.py` | `engine/net.py` | `ApiClient` (retry/backoff) + `TransactionLog` (append-only JSONL audit) |
| `errors.py` | `engine/errors.py` | Typed exception hierarchy |
| `etsy_oauth.py` | `scripts/etsy_oauth.py` | Standalone one-time OAuth2/PKCE flow → Etsy tokens |
| `seo.py` | shim | `ListingMetadata` dataclass only — the full SEO generator stays in mockup-engine |
| `dry_run.py` | new | Phase 0 smoke test (offline checks + read-only live shops check) |

## Credentials (env, never committed)

- `PRINTIFY_API_TOKEN`, `PRINTIFY_SHOP_ID` — Printify PAT (printify.com → My Profile → Connections)
- `ETSY_API_KEY`, `ETSY_OAUTH_TOKEN`, `ETSY_SHOP_ID` — Etsy v3; token from `etsy_oauth.py` (~1 h lifetime, refresh token is long-lived)

Current source of truth: **`~/.config/aios/env`** (chmod 600, outside the repo).

> **Never source `~/Desktop/mockup-engine/.env`.** It was the original home of these
> credentials, but it *also* carries an `ANTHROPIC_API_KEY` — sourcing it exports that
> key into the shell and routes any `claude -p` run to metered API billing instead of
> the subscription. That is the 2026-07-13 billing incident; see CLAUDE.md.

**Not yet migrated:** `~/.config/aios/env` currently holds `PRINTIFY_API_TOKEN` and
`PRINTIFY_SHOP_ID` only. The `ETSY_*` values still live in the old file, so the smoke
test below runs its offline checks and the live Printify shops call, then **skips the
Etsy live check** until you copy `ETSY_API_KEY`, `ETSY_OAUTH_TOKEN`, and `ETSY_SHOP_ID`
across (`chmod 600`, same as the rest). Copy them — do not source the old file to get them.

## Smoke test

```sh
set -a; source ~/.config/aios/env; set +a
uv run --with httpx python -m lib.printify.dry_run
```

Offline checks run regardless (httpx is lazily imported); the live check is a
read-only `GET /v1/shops.json`. Nothing here publishes — product creation is
unpublished by design, Etsy listings are drafts, and publishing is a hard human
gate (CLAUDE.md, Prime rule 6).
