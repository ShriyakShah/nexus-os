"""vLLM — keyless local brain via vLLM's OpenAI-compatible endpoint.

Runs whatever models the user has loaded into vLLM — no API key, no cloud
account, nothing leaves the machine. vLLM's OpenAI-compatible server speaks
the Chat-Completions format at http://localhost:8000/v1, so this brain is a
thin binding of the shared ``_openai_base`` streamer to the server root
resolved from ``[brain.providers.vllm].base_url`` or the vLLM default.

Keyless by design (§3 / AP-22): ``vllm`` is absent from
``PROVIDER_SECRET_CANDIDATES`` so the resolver treats it as always reachable.
A dead server fast-fails on the 2 s connect timeout so the fallback chain
moves on instead of stalling.
"""

from __future__ import annotations

from ._local_server import LocalServerBrain


class VLLMBrain(LocalServerBrain):
    name: str = "vllm"
    DEFAULT_BASE_URL: str = "http://localhost:8000/v1"
