"""llama.cpp server — keyless local brain via llama-server's OpenAI-compatible endpoint.

Runs whatever models the user has loaded into llama.cpp's ``llama-server``
— no API key, no cloud account, nothing leaves the machine. llama-server
speaks the OpenAI Chat-Completions format at http://localhost:8080/v1, so
this brain is a thin binding of the shared ``_openai_base`` streamer to the
server root resolved from ``[brain.providers.llamacpp].base_url`` or the
llama.cpp default.

Keyless by design (§3 / AP-22): ``llamacpp`` is absent from
``PROVIDER_SECRET_CANDIDATES`` so the resolver treats it as always reachable.
A dead server fast-fails on the 2 s connect timeout so the fallback chain
moves on instead of stalling.
"""

from __future__ import annotations

from ._local_server import LocalServerBrain


class LlamaCppBrain(LocalServerBrain):
    name: str = "llamacpp"
    DEFAULT_BASE_URL: str = "http://localhost:8080/v1"
