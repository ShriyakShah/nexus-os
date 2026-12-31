"""Groq brain — ultra-fast OpenAI-compatible inference on Groq hardware.

One API key (``groq_api_key``, starts with ``gsk_`` from console.groq.com)
reaches Groq's hosted models (Llama, DeepSeek, Qwen, …) over the OpenAI
Chat-Completions format at https://api.groq.com/openai/v1.

Capability-gated, never provider-name-gated (AP-21): a missing key raises a
clean error so the fallback chain crosses to whatever the user actually has.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from typing import Any

from jarvis.core import config as cfg
from jarvis.core.protocols import BrainDelta, BrainRequest

from ._openai_base import CLIENT_TIMEOUT, stream_complete

BASE_URL = "https://api.groq.com/openai/v1"
DEFAULT_MODEL = "llama-3.3-70b-versatile"


class GroqBrain:
    """Tool-capable Grok-capable brain backed by the user's Groq API key."""

    name: str = "groq"
    context_window: int = 128_000
    supports_tools: bool = True
    supports_vision: bool = False

    def __init__(self, model: str | None = None) -> None:
        self._model = model or DEFAULT_MODEL
        self._client: Any = None

    def can_call_tools(self) -> bool:
        return self.supports_tools

    def _ensure_client(self) -> Any:
        if self._client is None:
            ep = cfg.resolve_provider_endpoint("groq", vendor_default_base_url=BASE_URL)
            if not ep.credential:
                raise RuntimeError(
                    "No Groq API key found (groq_api_key / GROQ_API_KEY). "
                    "Get one at https://console.groq.com/keys."
                )
            from openai import AsyncOpenAI

            self._client = AsyncOpenAI(
                api_key=ep.credential,
                base_url=ep.base_url,
                timeout=CLIENT_TIMEOUT,
                max_retries=0,
            )
        return self._client

    async def complete(self, req: BrainRequest) -> AsyncIterator[BrainDelta]:
        client = self._client
        if client is None:
            client = await asyncio.to_thread(self._ensure_client)
        async for delta in stream_complete(
            client, self._model, req, supports_vision=self.supports_vision
        ):
            yield delta

    def estimate_cost(self, req: BrainRequest) -> float:
        # Groq's published per-token pricing (input / output), USD per 1M tokens.
        in_tokens = sum(len(str(m.content)) for m in req.messages) // 4
        return (in_tokens * 0.59 + req.max_tokens * 0.79) / 1_000_000
