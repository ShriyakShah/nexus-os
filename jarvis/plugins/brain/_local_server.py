"""Shared base for keyless local OpenAI-compatible servers.

LM Studio, LocalAI, vLLM and llama.cpp-server all speak the OpenAI
Chat-Completions format on ``/v1/chat/completions`` and enumerate models on
``/v1/models``. They need no API key, no cloud account, nothing leaves the
machine. Each dedicated card is a thin subclass with its own provider id and
default server URL; the generic ``local-openai`` card covers custom endpoints.

Keyless by design (§3 / AP-22): these providers are deliberately ABSENT from
``PROVIDER_SECRET_CANDIDATES`` so the key-aware resolver treats them as always
reachable and a dead server fast-fails across families instead of stalling.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator
from typing import Any

import httpx

from jarvis.core import config as cfg
from jarvis.core.protocols import BrainDelta, BrainRequest

from ._openai_base import stream_complete
from .ollama import normalize_server_root

log = logging.getLogger(__name__)

# Fast connect so a dead local server does not stall the fallback chain; wide
# read so a large local model can legitimately stream for minutes.
CLIENT_TIMEOUT = httpx.Timeout(connect=2.0, read=120.0, write=30.0, pool=30.0)


def _no_base_url_help(name: str, default: str) -> str:
    return (
        f"The {name} provider needs a server URL — set it on the provider card "
        f'(or [brain.providers."{name}"].base_url). Example: {default}.'
    )


class LocalServerBrain:
    """Base class for keyless local OpenAI-compatible servers.

    Subclasses set ``name`` (the provider id / plugin entry-point name) and
    ``DEFAULT_BASE_URL`` (the placeholder URL shown on the card).
    """

    name: str
    DEFAULT_BASE_URL: str
    # Conservative floor — the real window depends on the served model.
    context_window: int = 32_768
    supports_tools: bool = True
    supports_vision: bool = False

    def __init__(self, model: str | None = None) -> None:
        self._model = (model or "").strip()
        self._client: Any = None
        self._server_root: str | None = None

    def can_call_tools(self) -> bool:
        return self.supports_tools

    def _resolve_root(self) -> str:
        if self._server_root is None:
            ep = cfg.resolve_provider_endpoint(
                self.name, vendor_default_base_url=self.DEFAULT_BASE_URL
            )
            if not ep.base_url:
                raise RuntimeError(_no_base_url_help(self.name, self.DEFAULT_BASE_URL))
            self._server_root = normalize_server_root(ep.base_url)
        return self._server_root

    def _ensure_client(self) -> Any:
        if self._client is None:
            root = self._resolve_root()
            from openai import AsyncOpenAI

            self._client = AsyncOpenAI(
                api_key="local",
                base_url=f"{root}/v1",
                timeout=CLIENT_TIMEOUT,
                max_retries=0,
            )
        return self._client

    async def _resolve_model(self) -> str:
        if self._model:
            return self._model
        root = self._resolve_root()
        try:
            async with httpx.AsyncClient(timeout=CLIENT_TIMEOUT) as client:
                resp = await client.get(f"{root}/v1/models")
                resp.raise_for_status()
                data = resp.json().get("data") or []
        except Exception as exc:
            raise RuntimeError(
                f"{self.name} server not reachable at {root} — is it running? "
                "Start the local server, then retry."
            ) from exc
        names = [str(m.get("id") or "").strip() for m in data]
        names = [n for n in names if n]
        if not names:
            raise RuntimeError(
                f"The {self.name} server at {root} lists no models (/v1/models is empty) — "
                "load a model in the server, or set one explicitly on the card."
            )
        self._model = names[0]
        log.info("%s: no model configured — using first served: %s", self.name, self._model)
        return self._model

    async def complete(self, req: BrainRequest) -> AsyncIterator[BrainDelta]:
        client = self._client
        if client is None:
            client = await asyncio.to_thread(self._ensure_client)
        model = await self._resolve_model()
        async for delta in stream_complete(client, model, req):
            yield delta

    def estimate_cost(self, req: BrainRequest) -> float:
        # Local inference has no per-token bill.
        return 0.0
