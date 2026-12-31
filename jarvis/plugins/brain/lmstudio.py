"""LM Studio — keyless local brain via LM Studio's OpenAI-compatible endpoint.

Runs whatever models the user has loaded into LM Studio — no API key, no
cloud account, nothing leaves the machine. LM Studio's local server speaks
the OpenAI Chat-Completions format at http://localhost:1234/v1, so this
brain is a thin binding of the shared ``_openai_base`` streamer to the
server root resolved from ``[brain.providers.lmstudio].base_url`` or the
LM Studio default.

Keyless by design (§3 / AP-22): ``lmstudio`` is absent from
``PROVIDER_SECRET_CANDIDATES`` so the resolver treats it as always reachable.
A dead server fast-fails on the 2 s connect timeout so the fallback chain
moves on instead of stalling.
"""

from __future__ import annotations

from ._local_server import LocalServerBrain


class LMStudioBrain(LocalServerBrain):
    name: str = "lmstudio"
    DEFAULT_BASE_URL: str = "http://localhost:1234/v1"
