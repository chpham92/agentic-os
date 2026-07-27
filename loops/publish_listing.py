#!/usr/bin/env python3
"""
loops/publish_listing.py — the poller's `publish_listing` approval action.

Codified 2026-07-14 from a validate-first MANUAL publish of the husky dad hat
(Prime rule 2), Etsy listing 4538085504. Every rule below is here because the
live run taught it — none of it was in the design.

WHY NOT lib/printify: that vendored library creates *new* products and *separate*
Etsy draft listings. The flow that actually works for this shop is different —
the product already exists as an unpublished Printify draft, and Printify's
native Etsy integration creates the listing on publish. Different job, so this is
runner code (stdlib, sync, poller idiom), not a rewrite of the vendored engine.

THE FOUR THINGS THE LIVE RUN TAUGHT:

1. **Sync the payload onto the product FIRST.** `publish.json` pushes *the
   Printify product*, NOT the approval payload. They are two unsynced sources of
   truth. The husky draft still held its dev title ("…(DRAFT v2 — scale 0.45)"),
   3 tags, a dev description, and $47.71 — publishing without syncing would have
   put exactly that on the live shop. This is the whole reason the action exists.
2. **A User-Agent is mandatory.** Printify sits behind Cloudflare, which rejects
   python-urllib's default UA with `403 error code: 1010`. That error reads like
   a dead token and is not one.
3. **Publishing is async and slow.** ~3 minutes for the husky hat.
   `is_locked=True` and `external.id==""` for the whole wait. Anything that gives
   up after 30s reports a false failure on a publish that then succeeds.
4. **`external.id` is the publish signal, and idempotency depends on it.**
   NOT `visible` — every product in the shop has visible=True, published or not.
   A non-empty external.id means it is already live: refuse, never double-publish.
"""
from __future__ import annotations
import json, os, time, urllib.request, urllib.error

API = "https://api.printify.com/v1"
# Cloudflare blocks the default python-urllib UA (lesson 2) — always send one.
UA = "agentic-os/1.0 (+local runner)"
PUBLISH_TIMEOUT_S = 300   # husky took ~180s; 5 min gives headroom (lesson 3)
POLL_EVERY_S = 10


class PublishError(Exception):
    """Publishing failed in a way a human needs to look at."""


def _req(method: str, path: str, token: str, body=None, timeout=45):
    url = f"{API}{path}"
    data = json.dumps(body).encode("utf-8") if body is not None else None
    r = urllib.request.Request(url, data=data, method=method)
    r.add_header("Authorization", f"Bearer {token}")
    r.add_header("User-Agent", UA)            # lesson 2 — do not remove
    r.add_header("Accept", "application/json")
    if body is not None:
        r.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, (json.loads(raw) if raw.strip() else None)
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8")[:200]
        if e.code == 403 and "1010" in detail:
            raise PublishError(
                "Printify returned Cloudflare 403/1010 — the User-Agent was rejected, "
                "NOT an auth problem. Check the UA header before suspecting the token."
            ) from e
        raise PublishError(f"Printify {method} {path} -> HTTP {e.code}: {detail}") from e


def _etsy_id(product: dict) -> str:
    return ((product.get("external") or {}).get("id") or "").strip()


# The two guards below are pure on purpose: they protect the money path, and the
# live-product path can't exercise them once a product is published (idempotency
# short-circuits first). Pure = unit-testable offline, no shop clutter.

def payload_cents(payload: dict) -> int:
    """Validate the approved payload is complete + priced sanely. Returns cents."""
    title, desc = payload.get("title"), payload.get("description")
    tags, price = payload.get("tags") or [], payload.get("price")
    if not (title and desc and tags and price is not None):
        missing = [k for k in ("title", "description", "tags", "price") if not payload.get(k)]
        raise PublishError(
            f"payload incomplete (missing: {', '.join(missing)}) — refusing to publish "
            f"a product whose live copy wouldn't match the approved copy"
        )
    if len(tags) > 13:
        raise PublishError(f"Etsy allows 13 tags, payload has {len(tags)}")
    if any(len(t) > 20 for t in tags):
        raise PublishError(
            f"Etsy tags max 20 chars; over-length: {[t for t in tags if len(t) > 20]}"
        )
    try:
        cents = int(round(float(price) * 100))
    except (TypeError, ValueError) as e:
        raise PublishError(f"unparseable price {price!r}") from e
    if cents <= 0:
        raise PublishError(f"refusing to publish at price {price!r}")
    return cents


def guard_price_vs_cost(cents: int, enabled: list) -> None:
    """Never publish at/below production cost — the June review's failure mode."""
    if not enabled:
        raise PublishError("product has no enabled variants")
    worst = max((v.get("cost") or 0) for v in enabled)
    if cents <= worst:
        raise PublishError(
            f"refusing to publish at ${cents/100:.2f}: at/below production cost "
            f"${worst/100:.2f}. Price off live comps + COGS."
        )


def publish(payload: dict) -> str:
    """Publish one approved listing. Returns a human-readable result string for
    approvals.action_result. Raises PublishError if a human should look."""
    token = os.environ.get("PRINTIFY_API_TOKEN", "")
    shop = os.environ.get("PRINTIFY_SHOP_ID", "")
    if not (token and shop):
        raise PublishError(
            "PRINTIFY_API_TOKEN / PRINTIFY_SHOP_ID missing from ~/.config/aios/env. "
            "Do NOT source ~/Desktop/mockup-engine/.env to fix this — it also carries "
            "an ANTHROPIC_API_KEY and would re-create the metered-billing incident."
        )

    pid = (payload.get("printify_draft_product_id") or "").strip()
    if not pid:
        raise PublishError("payload has no printify_draft_product_id — refusing to guess")

    base = f"/shops/{shop}/products/{pid}"
    _, product = _req("GET", f"{base}.json", token)
    if not product:
        raise PublishError(f"Printify product {pid} not found")

    # lesson 4 — idempotency. Already linked to Etsy ⇒ done, never double-publish.
    live = _etsy_id(product)
    if live:
        return f"already published — Etsy listing {live} (no action taken)"

    # --- lesson 1: sync the approved payload ONTO the product before publishing ---
    cents = payload_cents(payload)
    enabled = [v for v in product.get("variants", []) if v.get("is_enabled")]
    guard_price_vs_cost(cents, enabled)

    _req("PUT", f"{base}.json", token, {
        "title": payload["title"],
        "description": payload["description"],
        "tags": list(payload["tags"]),
        "variants": [{"id": v["id"], "price": cents, "is_enabled": True} for v in enabled],
    })

    # verify the sync landed before we make anything public
    _, synced = _req("GET", f"{base}.json", token)
    if (synced.get("title") or "") != payload["title"]:
        raise PublishError("copy sync did not take — aborting before publish")

    # --- publish, then wait: async, ~3 min (lesson 3) ---
    _req("POST", f"{base}/publish.json", token, {
        "title": True, "description": True, "images": True,
        "variants": True, "tags": True, "keyFeatures": True,
        "shipping_template": True,
    })

    waited = 0
    while waited < PUBLISH_TIMEOUT_S:
        time.sleep(POLL_EVERY_S)
        waited += POLL_EVERY_S
        _, p = _req("GET", f"{base}.json", token)
        eid = _etsy_id(p)
        if eid:
            handle = (p.get("external") or {}).get("handle") or ""
            return (f"published — Etsy listing {eid} at ${cents/100:.2f} "
                    f"({handle or 'no url'}) after ~{waited}s")

    # Timed out. Deliberately do NOT call publishing_failed: Printify may still be
    # mid-publish, and lying to it could strand the product. Leave it for a human.
    raise PublishError(
        f"publish accepted but no Etsy link after {PUBLISH_TIMEOUT_S}s (product likely "
        f"still is_locked). It may yet succeed — check Printify before retrying, or a "
        f"retry could double-publish."
    )
