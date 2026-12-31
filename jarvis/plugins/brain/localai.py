"""LocalAI — keyless local brain via LocalAI's OpenAI-compatible endpoint.

Runs whatever models the user has loaded into LocalAI — no API key, no cloud
account, nothing leaves the machine. LocalAI's server speaks the OpenAI
Chat-Completions format at http://localhost:8080/v1, so this brain is a thin
binding of the shared ``_openai_base`` streamer to the server root resolved
from ``[brain.providers.localai].base_url`` or the LocalAI default.

Keyless by design (§3 / AP-22): ``localai`` is absent from
``PROVIDER_SECRET_CANDIDATES`` so the resolver treats it as always reachable.
A dead server fast-fails on the 2 s connect timeout so the fallback chain
moves on instead of stalling.
"""

from __future__ import annotations

from ._local_server import LocalServerBrain


class LocalAIBrain(LocalServerBrain):
    name: str = "localai"
    DEFAULT_BASE_URL: str = "http://localhost:8080/v1"
