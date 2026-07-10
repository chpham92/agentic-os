"""
engine.net
==========
Shared plumbing for Subsystem 3 (the API & SEO Automator):

* :class:`TransactionLog` — append-only JSONL audit trail of every external
  action (uploads, product creation, listings, retries, failures). This is
  the "transaction logging" requirement: if a publish run dies halfway, the
  log tells you exactly what already exists remotely.
* :class:`ApiClient` — a thin wrapper over ``httpx.AsyncClient`` providing
  exponential backoff with jitter on 429/5xx and transport errors, honouring
  ``Retry-After``, and raising a typed :class:`~engine.errors.ApiError` after
  the final attempt.
"""

from __future__ import annotations

import asyncio
import json
import logging
import random
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from .errors import ApiError

log = logging.getLogger("mockup.net")


class TransactionLog:
    """Append-only JSONL log of every external side effect."""

    def __init__(self, path: Path | str):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def record(self, subsystem: str, action: str, status: str, **detail: Any) -> Dict[str, Any]:
        entry = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "subsystem": subsystem,
            "action": action,
            "status": status,
            "detail": detail,
        }
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, default=str) + "\n")
        log.info("txn %-9s %-22s -> %s", subsystem, action, status)
        return entry


@dataclass(frozen=True)
class RetryPolicy:
    max_attempts: int = 5
    base_delay: float = 1.0      # seconds; doubles each attempt
    max_delay: float = 30.0
    retry_statuses: Tuple[int, ...] = (429, 500, 502, 503, 504)


class ApiClient:
    """Async HTTP client with exponential backoff and transaction logging."""

    def __init__(
        self,
        name: str,
        base_url: str,
        headers: Optional[Dict[str, str]] = None,
        txn: Optional[TransactionLog] = None,
        policy: RetryPolicy = RetryPolicy(),
        timeout: float = 60.0,
    ):
        import httpx  # local import keeps Phase 1 free of network deps

        self._httpx = httpx
        self.name = name
        self.txn = txn
        self.policy = policy
        self._client = httpx.AsyncClient(base_url=base_url, headers=headers or {}, timeout=timeout)

    # ------------------------------------------------------------------ #

    def _delay(self, attempt: int, retry_after: Optional[str]) -> float:
        if retry_after:
            try:
                return min(float(retry_after), self.policy.max_delay)
            except ValueError:
                pass
        backoff = min(self.policy.max_delay, self.policy.base_delay * (2 ** (attempt - 1)))
        return backoff * (1.0 + random.uniform(0.0, 0.25))  # jitter

    async def request(
        self,
        method: str,
        path: str,
        *,
        action: str,
        json_body: Optional[Dict[str, Any]] = None,
        data: Optional[Dict[str, Any]] = None,
        files: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
    ) -> Any:
        """Issue a request with retries; return parsed JSON (or raw bytes)."""
        last_exc: Optional[Exception] = None
        for attempt in range(1, self.policy.max_attempts + 1):
            try:
                resp = await self._client.request(
                    method, path, json=json_body, data=data, files=files, params=params
                )
            except self._httpx.TransportError as exc:  # DNS, timeout, conn reset...
                last_exc = exc
                if attempt == self.policy.max_attempts:
                    break
                delay = self._delay(attempt, None)
                log.warning("%s %s transport error (%s) — retry %d/%d in %.1fs",
                            self.name, action, exc, attempt, self.policy.max_attempts, delay)
                await asyncio.sleep(delay)
                continue

            if resp.status_code in self.policy.retry_statuses and attempt < self.policy.max_attempts:
                delay = self._delay(attempt, resp.headers.get("Retry-After"))
                if self.txn:
                    self.txn.record(self.name, action, "retry",
                                    status_code=resp.status_code, attempt=attempt, delay=round(delay, 1))
                log.warning("%s %s got %d — retry %d/%d in %.1fs",
                            self.name, action, resp.status_code, attempt,
                            self.policy.max_attempts, delay)
                await asyncio.sleep(delay)
                continue

            if resp.is_success:
                if self.txn:
                    self.txn.record(self.name, action, "ok", status_code=resp.status_code)
                ctype = resp.headers.get("content-type", "")
                return resp.json() if "json" in ctype else resp.content

            body = resp.text[:400]
            if self.txn:
                self.txn.record(self.name, action, "error",
                                status_code=resp.status_code, body=body)
            raise ApiError(f"{self.name}:{action} failed [{resp.status_code}]: {body}",
                           status=resp.status_code)

        if self.txn:
            self.txn.record(self.name, action, "error", transport=str(last_exc))
        raise ApiError(f"{self.name}:{action} transport failure after "
                       f"{self.policy.max_attempts} attempts: {last_exc}")

    async def aclose(self) -> None:
        await self._client.aclose()
