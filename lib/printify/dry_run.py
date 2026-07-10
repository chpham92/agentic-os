"""
lib.printify.dry_run — Phase 0 smoke test for the vendored plumbing.

Offline checks always run (httpx is imported lazily by ApiClient, so none of
these touch it):

1. package imports resolve
2. TransactionLog appends parseable JSONL
3. resolve_variant_ids maps colour/size titles and raises SkuNotFoundError
4. build_product_payload / build_draft_payload produce the expected shape
5. missing-credential ConfigError guards fire on both clients

Live check runs only when PRINTIFY_API_TOKEN and PRINTIFY_SHOP_ID are set:

6. GET /v1/shops.json (read-only) and confirm the configured shop id exists.

Usage:
    uv run --with httpx python -m lib.printify.dry_run
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Callable, List
from unittest.mock import patch

from .errors import ConfigError, SkuNotFoundError
from .etsy_client import EtsyClient
from .net import TransactionLog
from .printify_client import PrintifyClient
from .seo import ListingMetadata

VARIANT_FIXTURE = [
    {"title": "Sand / L", "id": 101},
    {"title": "Sand / XL", "id": 102},
    {"title": "Black / L", "id": 103},
]


def check_txn_log() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        log_path = Path(tmp) / "txn.jsonl"
        txn = TransactionLog(log_path)
        txn.record("printify", "dry_run", "ok", note="phase-0 smoke")
        lines = log_path.read_text().strip().splitlines()
        assert len(lines) == 1
        entry = json.loads(lines[0])
        assert entry["subsystem"] == "printify" and entry["status"] == "ok"


def check_variant_resolution() -> None:
    ids = PrintifyClient.resolve_variant_ids(VARIANT_FIXTURE, ["Sand"], ["L", "XL"])
    assert ids == [101, 102], f"unexpected variant ids: {ids}"
    try:
        PrintifyClient.resolve_variant_ids(VARIANT_FIXTURE, ["Neon"], ["L"])
    except SkuNotFoundError:
        return
    raise AssertionError("SkuNotFoundError not raised for missing variant")


def check_payload_builders() -> None:
    product = PrintifyClient.build_product_payload(
        title="Dry Run Tee",
        description="Never published — payload shape check only.",
        tags=["dry-run"],
        blueprint_id=6,
        print_provider_id=99,
        variant_ids=[101, 102],
        upload_id="fake-upload-id",
        price_cents=2499,
    )
    assert {v["id"] for v in product["variants"]} == {101, 102}
    assert all(v["price"] == 2499 and v["is_enabled"] for v in product["variants"])
    assert product["print_areas"][0]["placeholders"][0]["images"][0]["id"] == "fake-upload-id"

    draft = EtsyClient.build_draft_payload(
        ListingMetadata(title="Dry Run Tee", description="Shape check.", tags=["a", "b"]),
        price=24.99, quantity=10, taxonomy_id=1, shipping_profile_id=1,
    )
    assert draft["price"] == "24.99" and draft["tags"] == "a,b"


def check_config_guards() -> None:
    with patch.dict(os.environ, {}, clear=True):
        for ctor in (PrintifyClient, EtsyClient):
            try:
                ctor()
            except ConfigError:
                continue
            raise AssertionError(f"{ctor.__name__} missing-credential guard did not fire")


def check_live_shops() -> None:
    async def go() -> None:
        client = PrintifyClient()
        try:
            data = await client.api.request("GET", "/shops.json", action="dry_run_list_shops")
        finally:
            await client.aclose()
        shops = {str(s.get("id")): s.get("title") for s in data}
        sid = str(client.shop_id)
        assert sid in shops, f"configured PRINTIFY_SHOP_ID {sid} not among shops {list(shops)}"
        print(f"         shop {sid} = {shops[sid]!r}")

    asyncio.run(go())


def run(name: str, fn: Callable[[], None], results: List[bool]) -> None:
    try:
        fn()
    except Exception as exc:  # noqa: BLE001 — a smoke test reports, never hides
        results.append(False)
        print(f"FAIL     {name}: {exc}")
    else:
        results.append(True)
        print(f"ok       {name}")


def main() -> int:
    results: List[bool] = []
    print("lib.printify dry run — offline checks")
    run("imports + ListingMetadata contract", lambda: ListingMetadata("t", "d"), results)
    run("TransactionLog appends valid JSONL", check_txn_log, results)
    run("variant resolution + SkuNotFoundError guard", check_variant_resolution, results)
    run("product/draft payload builders", check_payload_builders, results)
    run("missing-credential ConfigError guards", check_config_guards, results)

    if os.environ.get("PRINTIFY_API_TOKEN") and os.environ.get("PRINTIFY_SHOP_ID"):
        print("live check — read-only GET /v1/shops.json")
        run("Printify token + shop id verified", check_live_shops, results)
    else:
        print("skip     live shops check (PRINTIFY_API_TOKEN / PRINTIFY_SHOP_ID not set)")

    failed = results.count(False)
    print(f"\n{len(results) - failed}/{len(results)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
