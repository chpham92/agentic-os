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

Current source of truth: `~/Desktop/mockup-engine/.env` (gitignored there and here).

## Smoke test

```sh
set -a; source ~/Desktop/mockup-engine/.env; set +a
uv run --with httpx python -m lib.printify.dry_run
```

Offline checks run regardless (httpx is lazily imported); the live check is a
read-only `GET /v1/shops.json`. Nothing here publishes — product creation is
unpublished by design, Etsy listings are drafts, and publishing is a hard human
gate (CLAUDE.md, Prime rule 6).
