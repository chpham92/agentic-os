"""
lib.printify.seo
================
Interface shim: :class:`ListingMetadata` copied verbatim from
``mockup-engine/engine/seo.py`` so the vendored ``etsy_client`` imports
unchanged. The full SEO generator (title/tag synthesis, validation gate)
stays in mockup-engine — listing copy is Phase 2's ``listing-writer`` skill,
not this library's job.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


@dataclass(frozen=True)
class ListingMetadata:
    title: str
    description: str
    tags: List[str] = field(default_factory=list)
    source: str = "offline"   # "anthropic" | "offline"
