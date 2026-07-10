"""
engine.errors
=============
Explicit exception hierarchy for the mockup engine. Downstream subsystems
(the Phase 2 publisher, Phase 3 cleanser) catch these instead of bare
``Exception`` so failures are routed and logged precisely.
"""

from __future__ import annotations


class MockupEngineError(Exception):
    """Base class for every error raised by the engine."""


class ConfigError(MockupEngineError):
    """templates.yaml is missing, malformed, or internally inconsistent."""


class AssetError(MockupEngineError):
    """An input image (graphic, blank, backdrop) is missing or unreadable."""


class RenderError(MockupEngineError):
    """The render pipeline hit an unrecoverable geometric/numeric problem."""


class ValidationError(MockupEngineError):
    """Reserved for the Phase 3 pre-processing gate (resolution/DPI checks)."""


class ApiError(MockupEngineError):
    """An external API call (Printify, Etsy, Anthropic) failed after retries."""

    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


class SkuNotFoundError(ApiError):
    """A requested colour/size variant does not exist for the chosen blueprint."""


class PublishError(MockupEngineError):
    """The publish orchestration failed partway; see the transaction log."""
