"""
lib.printify — vendored POD publish plumbing, ported from mockup-engine
(2026-07-09). Working OAuth/API code: do not rewrite (CLAUDE.md, Layout).

Public surface:
* PrintifyClient — upload print file, resolve variants, create product
* EtsyClient — draft listing + mockup image upload
* ApiClient / TransactionLog — retrying HTTP + append-only JSONL audit log
* ListingMetadata — the payload contract between listing copy and EtsyClient
* errors — typed exception hierarchy (ConfigError, ApiError, SkuNotFoundError, …)

``etsy_oauth.py`` is a standalone one-time script (PKCE flow), run directly.
"""

from .errors import (
    ApiError,
    ConfigError,
    MockupEngineError,
    PublishError,
    SkuNotFoundError,
)
from .etsy_client import EtsyClient
from .net import ApiClient, RetryPolicy, TransactionLog
from .printify_client import PrintifyClient
from .seo import ListingMetadata

__all__ = [
    "ApiClient",
    "ApiError",
    "ConfigError",
    "EtsyClient",
    "ListingMetadata",
    "MockupEngineError",
    "PrintifyClient",
    "PublishError",
    "RetryPolicy",
    "SkuNotFoundError",
    "TransactionLog",
]
