"""
engine.printify_client
======================
Async Printify wrapper (Subsystem 3, requirement 1a).

Covers the publish path the blueprint specifies:
upload the clean print file → resolve colour/size variants for a specific
blueprint + print provider (with explicit :class:`SkuNotFoundError` when a
requested SKU doesn't exist) → structure and create the product payload.

Auth: a Personal Access Token from Printify → My Profile → Connections,
passed via ``PRINTIFY_API_TOKEN``; the shop id via ``PRINTIFY_SHOP_ID``
(``GET /v1/shops.json`` lists yours). API reference:
https://developers.printify.com

Design note: products are created **unpublished**. The Etsy draft listing is
created directly by :mod:`engine.etsy_client` so *our* editorial mockups are
the listing images, not Printify's generated ones — that's the entire point
of this engine.
"""

from __future__ import annotations

import base64
import logging
import os
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence

from .errors import ConfigError, SkuNotFoundError
from .net import ApiClient, TransactionLog

log = logging.getLogger("mockup.printify")

BASE_URL = "https://api.printify.com/v1"


class PrintifyClient:
    def __init__(
        self,
        txn: Optional[TransactionLog] = None,
        api_token: Optional[str] = None,
        shop_id: Optional[str] = None,
    ):
        self.api_token = api_token or os.environ.get("PRINTIFY_API_TOKEN")
        self.shop_id = shop_id or os.environ.get("PRINTIFY_SHOP_ID")
        if not self.api_token or not self.shop_id:
            raise ConfigError(
                "Printify credentials missing — set PRINTIFY_API_TOKEN and PRINTIFY_SHOP_ID "
                "(token: printify.com → My Profile → Connections; shop id: GET /v1/shops.json)."
            )
        self.api = ApiClient(
            "printify", BASE_URL,
            headers={"Authorization": f"Bearer {self.api_token}",
                     "Content-Type": "application/json"},
            txn=txn,
        )

    async def aclose(self) -> None:
        await self.api.aclose()

    # ------------------------------------------------------------------ #
    # Uploads
    # ------------------------------------------------------------------ #

    async def upload_print_file(self, path: Path | str) -> str:
        """Upload the clean print PNG; returns the Printify image id."""
        path = Path(path)
        contents = base64.b64encode(path.read_bytes()).decode("ascii")
        data = await self.api.request(
            "POST", "/uploads/images.json",
            action="upload_print_file",
            json_body={"file_name": path.name, "contents": contents},
        )
        log.info("Uploaded print file %s -> id %s", path.name, data.get("id"))
        return str(data["id"])

    # ------------------------------------------------------------------ #
    # Catalog / SKU resolution
    # ------------------------------------------------------------------ #

    async def get_variants(self, blueprint_id: int, print_provider_id: int) -> List[Dict[str, Any]]:
        data = await self.api.request(
            "GET",
            f"/catalog/blueprints/{blueprint_id}/print_providers/{print_provider_id}/variants.json",
            action="get_variants",
        )
        return list(data.get("variants", []))

    @staticmethod
    def resolve_variant_ids(
        variants: Sequence[Dict[str, Any]],
        colors: Iterable[str],
        sizes: Iterable[str],
    ) -> List[int]:
        """Map requested colour/size names to variant ids.

        Printify variant titles look like ``"Sand / L"``. Raises
        :class:`SkuNotFoundError` listing what *is* available whenever a
        requested combination is missing — the explicit missing-SKU guard.
        """
        wanted_colors = [c.strip().lower() for c in colors]
        wanted_sizes = [s.strip().lower() for s in sizes]
        by_title = {str(v.get("title", "")).lower(): int(v["id"]) for v in variants}

        ids: List[int] = []
        missing: List[str] = []
        for c in wanted_colors:
            for s in wanted_sizes:
                vid = by_title.get(f"{c} / {s}")
                if vid is None:
                    missing.append(f"{c} / {s}")
                else:
                    ids.append(vid)
        if missing:
            available = sorted(by_title)[:25]
            raise SkuNotFoundError(
                f"Variants not found for this blueprint/provider: {missing}. "
                f"Available titles include: {available}"
            )
        return ids

    # ------------------------------------------------------------------ #
    # Product creation
    # ------------------------------------------------------------------ #

    @staticmethod
    def build_product_payload(
        *,
        title: str,
        description: str,
        tags: Sequence[str],
        blueprint_id: int,
        print_provider_id: int,
        variant_ids: Sequence[int],
        upload_id: str,
        price_cents: int,
        print_scale: float = 0.9,
        position: str = "front",
    ) -> Dict[str, Any]:
        return {
            "title": title,
            "description": description,
            "tags": list(tags),
            "blueprint_id": int(blueprint_id),
            "print_provider_id": int(print_provider_id),
            "variants": [
                {"id": int(v), "price": int(price_cents), "is_enabled": True}
                for v in variant_ids
            ],
            "print_areas": [
                {
                    "variant_ids": [int(v) for v in variant_ids],
                    "placeholders": [
                        {
                            "position": position,
                            "images": [
                                {"id": upload_id, "x": 0.5, "y": 0.5,
                                 "scale": float(print_scale), "angle": 0}
                            ],
                        }
                    ],
                }
            ],
        }

    async def create_product(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        data = await self.api.request(
            "POST", f"/shops/{self.shop_id}/products.json",
            action="create_product", json_body=payload,
        )
        log.info("Created Printify product %s (%s)", data.get("id"), payload.get("title", "")[:50])
        return data
