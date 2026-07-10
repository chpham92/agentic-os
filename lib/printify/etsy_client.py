"""
engine.etsy_client
==================
Async Etsy Open API v3 wrapper (Subsystem 3, requirement 1b).

Creates a **draft** listing carrying the Phase-1 editorial mockups as the
listing images (rank 1 = primary photo), with the SEO title/description/tags
from :mod:`engine.seo`.

Auth (Etsy v3 requires both):
* ``ETSY_API_KEY``     — your app's keystring (x-api-key header)
* ``ETSY_OAUTH_TOKEN`` — an OAuth2 access token with ``listings_w`` scope
* ``ETSY_SHOP_ID``     — numeric shop id

Reference: https://developers.etsy.com/documentation — note Etsy requires app
approval ("commercial" access) before non-owner traffic, and OAuth tokens
expire (refresh flow is intentionally out of scope here; wire your token
refresher around :class:`EtsyClient` construction).

One-time ids you must supply in ``config/templates.yaml`` (settings.publish.etsy):
``taxonomy_id`` (GET /application/seller-taxonomy/nodes) and
``shipping_profile_id`` (GET /application/shops/{shop_id}/shipping-profiles).
"""

from __future__ import annotations

import logging
import mimetypes
import os
from pathlib import Path
from typing import Any, Dict, Optional, Sequence

from .errors import ConfigError
from .net import ApiClient, TransactionLog
from .seo import ListingMetadata

log = logging.getLogger("mockup.etsy")

BASE_URL = "https://openapi.etsy.com/v3/application"


class EtsyClient:
    def __init__(
        self,
        txn: Optional[TransactionLog] = None,
        api_key: Optional[str] = None,
        oauth_token: Optional[str] = None,
        shop_id: Optional[str] = None,
    ):
        self.api_key = api_key or os.environ.get("ETSY_API_KEY")
        self.oauth_token = oauth_token or os.environ.get("ETSY_OAUTH_TOKEN")
        self.shop_id = shop_id or os.environ.get("ETSY_SHOP_ID")
        if not (self.api_key and self.oauth_token and self.shop_id):
            raise ConfigError(
                "Etsy credentials missing — set ETSY_API_KEY, ETSY_OAUTH_TOKEN and ETSY_SHOP_ID."
            )
        self.api = ApiClient(
            "etsy", BASE_URL,
            headers={"x-api-key": self.api_key,
                     "Authorization": f"Bearer {self.oauth_token}"},
            txn=txn,
        )

    async def aclose(self) -> None:
        await self.api.aclose()

    # ------------------------------------------------------------------ #

    @staticmethod
    def build_draft_payload(
        meta: ListingMetadata,
        *,
        price: float,
        quantity: int,
        taxonomy_id: int,
        shipping_profile_id: int,
        who_made: str = "i_did",
        when_made: str = "made_to_order",
    ) -> Dict[str, Any]:
        """Form payload for POST /shops/{shop_id}/listings (drafts by default)."""
        return {
            "quantity": int(quantity),
            "title": meta.title,
            "description": meta.description,
            "price": f"{float(price):.2f}",
            "who_made": who_made,
            "when_made": when_made,
            "taxonomy_id": int(taxonomy_id),
            "shipping_profile_id": int(shipping_profile_id),
            "type": "physical",
            # Etsy v3 accepts tags as a comma-separated string on this form endpoint.
            "tags": ",".join(meta.tags),
        }

    async def create_draft_listing(self, payload: Dict[str, Any]) -> int:
        data = await self.api.request(
            "POST", f"/shops/{self.shop_id}/listings",
            action="create_draft_listing", data=payload,
        )
        listing_id = int(data["listing_id"])
        log.info("Created Etsy draft listing %s (%s)", listing_id, payload["title"][:50])
        return listing_id

    async def upload_listing_image(self, listing_id: int, image_path: Path | str, rank: int) -> Dict[str, Any]:
        """Upload one mockup; rank 1 becomes the primary listing photo."""
        image_path = Path(image_path)
        mime = mimetypes.guess_type(image_path.name)[0] or "image/png"
        data = await self.api.request(
            "POST", f"/shops/{self.shop_id}/listings/{listing_id}/images",
            action=f"upload_listing_image_r{rank}",
            data={"rank": str(rank)},
            files={"image": (image_path.name, image_path.read_bytes(), mime)},
        )
        log.info("Listing %s image rank %d <- %s", listing_id, rank, image_path.name)
        return data

    async def attach_mockups(self, listing_id: int, mockup_paths: Sequence[Path | str]) -> None:
        for rank, p in enumerate(mockup_paths, start=1):
            await self.upload_listing_image(listing_id, p, rank)
